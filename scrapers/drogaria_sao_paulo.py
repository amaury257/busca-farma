from .base import PharmacyScraper, Product
from playwright.async_api import async_playwright
import re

class DrogariaSaoPauloScraper(PharmacyScraper):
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
            
            try:
                print(f"[DrogariaSP] Navigating to search: {query}")
                encoded_query = query.replace(" ", "+")
                url = f"https://www.drogariasaopaulo.com.br/pesquisa?q={encoded_query}"
                
                await page.goto(url, timeout=60000)
                await page.wait_for_load_state("domcontentloaded")
                try:
                    await page.wait_for_selector('div[class*="shelf"], div[class*="product"]', timeout=12000)
                except: pass

                # Scroll to load items
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight/2)")
                await page.wait_for_timeout(2000)

                content = await page.content()
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(content, 'html.parser')
                
                await page.screenshot(path="debug_drogariasp_view.png")

                # Robust "Reverse Search" Strategy
                # Find all prices, then look up for the container
                import re
                
                # Find elements that strictly contain price patterns
                # This matches R$ 10,00 or 10,00
                price_elements = soup.find_all(string=re.compile(r'R\$\s*[\d\.,]+'))
                
                print(f"[DrogariaSP] Found {len(price_elements)} price candidates")
                
                found_containers = []
                for p_el in price_elements:
                    # Traverse up to find a container that has a link and an image
                    parent = p_el.find_parent()
                    for _ in range(5): # Go up 5 levels max
                        if not parent: break
                        
                        # Check if this parent looks like a product card
                        # It should have an <img> and an <a>
                        has_img = parent.find('img')
                        has_link = parent.find('a', href=True)
                        
                        if has_img and has_link:
                            if parent not in found_containers:
                                found_containers.append(parent)
                                break
                        parent = parent.find_parent()
                
                print(f"[DrogariaSP] Identified {len(found_containers)} unique product cards")
                
                for item in found_containers[:8]:
                    try:
                        # Extract Name
                        # Look for header or title attribute
                        name = "Produto sem nome"
                        name_tag = item.find(['h3', 'h2', 'h4', 'span'], class_=lambda x: x and ('name' in x.lower() or 'title' in x.lower()))
                        if not name_tag:
                             # Try link title
                             link_tag = item.find('a', title=True)
                             if link_tag: name = link_tag['title']
                        else:
                             name = name_tag.get_text(strip=True)
                        
                        # Extract Price
                        # Using a robust regex that handles spaces around the comma/dot: "R$ 7 , 46"
                        # Advanced Price Analysis
                        # We need to distinguish between:
                        # 1. Main Price (R$ 180,00)
                        # 2. Installment Price (3x de R$ 60,00) - Preceded by "x"
                        # 3. Unit Price (R$ 2,00 / Tira) - Followed by "/"
                        
                        all_text = item.get_text(separator=" ", strip=True)
                        
                        # Find all prices with their surrounding context (10 chars before and after)
                        # We iterate to find matches and check context
                        price_matches = list(re.finditer(r'R\$\s*(\d+(?:\.\d{3})*(?:\s*,\s*\d{2})?)', all_text))
                        
                        valid_prices = []
                        
                        for match in price_matches:
                            price_str = match.group(1)
                            start, end = match.span()
                            
                            # Context check
                            prefix = all_text[max(0, start-10):start].lower()
                            suffix = all_text[end:min(len(all_text), end+10)].lower()
                            
                            is_installment = 'x' in prefix or 'de' in prefix[-3:] # "3x de" or just "x"
                            is_unit = '/' in suffix or 'cada' in suffix # "/ tira", "/ un"
                            
                            try:
                                clean_str = price_str.replace(' ', '').replace('\xa0', '')
                                val = float(clean_str.replace('.', '').replace(',', '.'))
                                
                                if not is_installment and not is_unit:
                                    valid_prices.append(val)
                                else:
                                    print(f"  [DrogariaSP] Ignored price {val} (Inst: {is_installment}, Unit: {is_unit})")
                            except: pass

                        best_price = 0.0
                        if valid_prices:
                            # Even after filtering, we might have "De: 200" and "Por: 180".
                            # "De" is usually higher. We want the minimum of the VALID prices.
                            best_price = min(valid_prices)
                            
                        # Fallback: If we filtered everything (e.g. only installments found?), take max of installments? 
                        # No, usually main price is present. If only unit prices found, maybe our filter was too strict?
                        # If no valid_prices but we had matches, let's look at the raw values logic again
                        if not valid_prices and price_matches:
                             # Try to salvage: usually unit price is extremely small (< 5) compared to others.
                             # This is risky for cheap meds. Let's stick to the context filter for now.
                             pass

                        # Extract Link
                        link = ""
                        link_tag = item.find('a', href=True)
                        if link_tag:
                            link = link_tag['href']
                            if not link.startswith('http'):
                                link = f"https://www.drogariasaopaulo.com.br{link}"
                        
                        # Extract Image
                        image = ""
                        img_tag = item.find('img', src=True)
                        if img_tag:
                            image = img_tag['src']

                        if best_price > 0:
                            products.append(Product(name, best_price, link, "Drogaria São Paulo", image))
                            
                    except Exception as e:
                        print(f"Error parsing item in DrogariaSP: {e}")
                        continue
                        
            except Exception as e:
                print(f"[DrogariaSP] Critical Error: {e}")
                await page.screenshot(path="debug_drogariasp_error.png")
            finally:
                await browser.close()
                
        return products
                        

