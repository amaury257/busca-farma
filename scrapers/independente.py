from .base import PharmacyScraper, Product
from playwright.async_api import async_playwright
import re

class IndependenteScraper(PharmacyScraper):
    async def search(self, query: str):
        products = []
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                channel="chrome",
                headless=True,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--no-sandbox',
                    '--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                ]
            )
            context = await browser.new_context(viewport={'width': 1920, 'height': 1080})
            page = await context.new_page()
            
            try:
                # Add stealth scripts
                await page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
                
                print(f"[Independente] Navigating to search: {query}")
                encoded_query = query.replace(" ", "%20")
                # Direct URL structure for Independente (VTEX based often use /query)
                # But previous attempt /busca?q= failed.
                # Let's try to navigate to a category or general search if possible.
                # Reverting to the most standard /search or /?q= pattern usually works better than complex interactions in headless
                url = f"https://www.farmaciasindependente.com.br/{encoded_query}"
                
                try:
                    await page.goto(url, timeout=45000, wait_until="domcontentloaded")
                except:
                    # Retry with simpler home + search if direct link fails
                    await page.goto("https://www.farmaciasindependente.com.br", timeout=30000)
                    await page.wait_for_selector('input[type="search"]', timeout=10000)
                    await page.type('input[type="search"]', query)
                    await page.press('input[type="search"]', 'Enter')
                    await page.wait_for_timeout(5000)
                
                content = await page.content()
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(content, 'html.parser')
                
                await page.screenshot(path="debug_independente_view.png")

                # Strategy: Robust "Reverse Search"
                import re
                price_elements = soup.find_all(string=re.compile(r'R\$\s*[\d\.,]+'))
                
                print(f"[Independente] Found {len(price_elements)} price candidates")
                
                found_containers = []
                for p_el in price_elements:
                    parent = p_el.find_parent()
                    # Increased depth for Independente structure
                    for _ in range(8):
                        if not parent: break
                        
                        has_img = parent.find('img')
                        # Relaxed link check
                        has_link = parent.find('a') or (parent.name == 'a')
                        
                        if has_img and has_link:
                            if parent not in found_containers:
                                found_containers.append(parent)
                                break
                        parent = parent.find_parent()

                for item in found_containers:
                    try:
                        # Name
                        name = "Produto sem nome"
                        # Strategy 1: Look for specific product name classes or tags
                        name_tag = item.find(['h3', 'h2', 'div', 'span'], class_=lambda x: x and ('name' in x.lower() or 'title' in x.lower()))
                        if name_tag:
                            name = name_tag.get_text(strip=True)
                        
                        # Strategy 2: Image Alt
                        if name == "Produto sem nome":
                            img = item.find('img', alt=True)
                            if img: name = img['alt']
                            
                        # Advanced Price Analysis for Independente
                        all_text = item.get_text(separator=" ", strip=True)
                        price_matches = list(re.finditer(r'R\$\s*(\d+(?:\.\d{3})*(?:\s*,\s*\d{2})?)', all_text))
                        
                        valid_prices = []
                        for match in price_matches:
                            price_str = match.group(1)
                            start, end = match.span()
                            prefix = all_text[max(0, start-10):start].lower()
                            suffix = all_text[end:min(len(all_text), end+10)].lower()
                            
                            is_installment = 'x' in prefix or 'de' in prefix[-3:] 
                            is_unit = '/' in suffix or 'cada' in suffix 
                            
                            try:
                                clean_str = price_str.replace(' ', '').replace('\xa0', '')
                                val = float(clean_str.replace('.', '').replace(',', '.'))
                                if not is_installment and not is_unit:
                                    valid_prices.append(val)
                            except: pass

                        best_price = 0.0
                        if valid_prices:
                            best_price = min(valid_prices)

                        # Link
                        link = ""
                        link_tag = item.find('a', href=True)
                        if link_tag:
                            link = link_tag['href']
                        elif item.name == 'a':
                            link = item['href']
                            
                        if link and not link.startswith('http'):
                            link = f"https://www.farmaciasindependente.com.br{link}"
                            
                        # Image
                        image = ""
                        img_tag = item.find('img')
                        if img_tag:
                            image = img_tag.get('src') or ""

                        if best_price > 0:
                            products.append(Product(name, best_price, link, "Farmácias Independente", image))
                    except Exception as e:
                        print(f"Error parsing item Independente: {e}")
                        continue
            except Exception as e:
                print(f"Error Independente: {e}")
            finally:
                await browser.close()
                
        return products
