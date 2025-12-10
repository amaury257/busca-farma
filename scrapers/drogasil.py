from .base import PharmacyScraper, Product
from playwright.async_api import async_playwright
import re

class DrogasilScraper(PharmacyScraper):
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
            
            context = await browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            page = await context.new_page()
            
            await page.set_extra_http_headers({
                'Accept-Language': 'pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7'
            })
            
            try:
                print(f"[Drogasil] Navigating to search: {query}")
                encoded_query = query.replace(" ", "+")
                url = f"https://www.drogasil.com.br/search?w={encoded_query}"
                
                await page.goto(url, timeout=60000)
                await page.wait_for_load_state("domcontentloaded")
                try:
                    await page.wait_for_selector('div[class*="product"], main, article', timeout=10000)
                except: pass
                
                # Scroll to load items
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight/2)")
                await page.wait_for_timeout(2000)

                content = await page.content()
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(content, 'html.parser')
                
                await page.screenshot(path="debug_drogasil_view.png")

                # Robust "Reverse Search" Strategy
                import re
                price_elements = soup.find_all(string=re.compile(r'R\$\s*[\d\.,]+'))
                print(f"[Drogasil] Found {len(price_elements)} price candidates")
                
                found_containers = []
                for p_el in price_elements:
                    parent = p_el.find_parent()
                    for _ in range(6): 
                        if not parent: break
                        has_img = parent.find('img')
                        has_link = parent.find('a', href=True)
                        # Drogasil cards sometimes have link in title inside, or wrapper is a link
                        if (has_img and has_link) or (has_img and parent.name == 'a'):
                            if parent not in found_containers:
                                found_containers.append(parent)
                                break
                        parent = parent.find_parent()
                
                print(f"[Drogasil] Identified {len(found_containers)} unique product cards via Reverse Search")
                
                for item in found_containers[:8]:
                    try:
                        all_text = item.get_text(separator=" ", strip=True)
                        
                        name = ""
                        # Try finding header/link title
                        link_tag = item.find('a', title=True)
                        if link_tag: 
                            name = link_tag['title']
                        else:
                            # Try finding image alt
                            img_tag = item.find('img', alt=True)
                            if img_tag: name = img_tag['alt']
                        
                        if not name:
                            # Heuristic: grab the text that isn't the price
                            pass

                        # Price
                        # Updated regex to handle spaces: "R$ 20 , 90"
                        # Advanced Price Analysis for Drogasil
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

                        if valid_prices:
                            best_price = min(valid_prices)
                        
                        # Link
                        link = ""
                        if item.name == 'a' and item.has_attr('href'):
                            link = item['href']
                        else:
                            link_tag = item.find('a', href=True)
                            if link_tag: link = link_tag['href']
                        
                        if link and not link.startswith('http'):
                            link = f"https://www.drogasil.com.br{link}"
                            
                        # Image
                        image = ""
                        img_tag = item.find('img', src=True)
                        if img_tag: image = img_tag['src']
                        
                        if best_price > 0:
                            products.append(Product(name, best_price, link, "Drogasil", image))
                            
                    except Exception as e:
                        print(f"[Drogasil] Error parsing item: {e}")
                        
            except Exception as e:
                print(f"[Drogasil] Critical Error: {e}")
                await page.screenshot(path="debug_drogasil_error.png")
            finally:
                await browser.close()
                
        return products
