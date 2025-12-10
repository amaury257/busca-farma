from .base import PharmacyScraper, Product
from playwright.async_api import async_playwright
import re

class PagueMenosScraper(PharmacyScraper):
    async def search(self, query: str):
        products = []
        async with async_playwright() as p:
            # Launch with distinct inputs to simulate human behavior
            browser = await p.chromium.launch(
                channel="chrome",
                headless=True, # User requested no visible windows
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--disable-infobars',
                    '--window-position=0,0',
                    '--ignore-certifcate-errors',
                    '--ignore-certifcate-errors-spki-list',
                ]
            )
            
            context = await browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                locale='pt-BR',
                timezone_id='America/Sao_Paulo'
            )
            
            # Stealth: Permissions and init scripts
            await context.grant_permissions(['geolocation'], origin='https://www.paguemenos.com.br')
            page = await context.new_page()
            
            # Extra headers to look more like a real user
            await page.set_extra_http_headers({
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
                'Accept-Language': 'pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7',
                'Referer': 'https://www.google.com/'
            })
            
            # Stealth scripts
            await page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            

            try:
                print(f"[Pague Menos] Navigating to search: {query}")
                encoded_query = query.replace(" ", "%20")
                # Updated to match user screenshot pattern '?termo='
                search_url = f"https://www.paguemenos.com.br/busca?termo={encoded_query}"
                
                # Navigate
                await page.goto(search_url, timeout=60000, wait_until="commit")
                
                # Robust Wait Logic
                try:
                    # Wait for either products or the "not found" message to be sure page loaded
                    await page.wait_for_selector('div[class*="product"], span, .results-list', timeout=15000)
                except:
                    print("[Pague Menos] Direct load timeout or empty. Trying Search Bar Fallback...")
                    # Fallback: Go to Home and Type (Simulates human exactly)
                    try:
                        await page.goto("https://www.paguemenos.com.br/", timeout=30000)
                        await page.wait_for_load_state("domcontentloaded")
                        # Handle potential popups on home
                        try: await page.click('button[aria-label="Fechar"], .modal-close', timeout=2000)
                        except: pass
                        
                        # Type in search
                        search_input = await page.wait_for_selector('input[type="search"], input[placeholder*="o que você procura"]', timeout=10000)
                        await search_input.fill(query)
                        await page.keyboard.press('Enter')
                        await page.wait_for_selector('div[class*="product"]', timeout=20000)
                    except Exception as e:
                        print(f"[Pague Menos] Fallback search failed: {e}")

                await page.wait_for_load_state("domcontentloaded")
                try: await page.wait_for_load_state("networkidle", timeout=5000)
                except: pass

                # Dismiss potential "Select Region" modal (Persistent check)
                try:
                   await page.click('button[aria-label="Fechar"], .modal-close, button:has-text("Fechar")', timeout=2000)
                except: pass
                
                # Scroll down aggressively to ensure lazy load
                for i in range(3):
                    await page.evaluate(f"window.scrollTo(0, document.body.scrollHeight * {i+1}/4)")
                    await page.wait_for_timeout(800)

                # Capture content for BS4 parsing
                # Capture content for BS4 parsing
                content = await page.content()
                from bs4 import BeautifulSoup
                import json
                soup = BeautifulSoup(content, 'html.parser')
                
                await page.screenshot(path="debug_paguemenos_view.png")

                # Strategy 0: JSON-LD (Structured Data) - The most reliable method
                json_products = []
                scripts = soup.find_all('script', type='application/ld+json')
                
                print(f"[Pague Menos] Found {len(scripts)} JSON-LD scripts")
                
                for script in scripts:
                    try:
                        data = json.loads(script.get_text())
                        
                        # sometimes it's a list or a dictionary with 'itemListElement'
                        items_struct = []
                        if isinstance(data, dict):
                            if data.get('@type') == 'ItemList' and 'itemListElement' in data:
                                items_struct = data['itemListElement']
                            elif data.get('@type') == 'Product':
                                items_struct = [data]
                        elif isinstance(data, list):
                            items_struct = data

                        for item in items_struct:
                            # Extract product data from JSON
                            p_data = item.get('item', item) if 'item' in item else item
                            
                            # Skip if not a product
                            if p_data.get('@type') not in ['Product', 'IndividualProduct']: 
                                continue
                                
                            name = p_data.get('name', 'Produto sem nome')
                            
                            # Price structure varries
                            price = 0.0
                            offers = p_data.get('offers', {})
                            if isinstance(offers, dict):
                                p_str = str(offers.get('price', dict(offers).get('lowPrice', 0)))
                                try: price = float(p_str)
                                except: pass
                                if price == 0:
                                    try: price = float(offers.get('highPrice', 0))
                                    except: pass
                            elif isinstance(offers, list) and offers:
                                # Get lowest price from offers
                                try:
                                    price = min([float(o.get('price', 0)) for o in offers if o.get('price')])
                                except: pass
                            
                            link = p_data.get('url', '')
                            if link and not link.startswith('http'):
                                link = f"https://www.paguemenos.com.br{link}"
                                
                            image = p_data.get('image', '')
                            if isinstance(image, list): image = image[0] if image else ''
                            
                            if price > 0 and name != "Produto sem nome":
                                print(f"  [Pague Menos] Found via JSON-LD: {name} - R$ {price}")
                                products.append(Product(name, price, link, "Pague Menos", image))
                                
                    except Exception as e:
                        print(f"Error parsing JSON-LD: {e}")
                        continue
                
                if products:
                    print(f"[Pague Menos] returning {len(products)} products found via JSON-LD")
                    # DISABLED JSON-LD: User reported semantic errors (installments showing as full price).
                    # We will force fallback to the Visual Scraper which has better filtering logic.
                    # return products
                    products = [] # Reset to ensure visual scraper runs


                # Strategy 1: Robust "Reverse Search" (Backup)
                import re
                # More flexible regex
                price_elements = soup.find_all(string=re.compile(r'R\$\s*[\d\.,]+'))
                print(f"[Pague Menos] Found {len(price_elements)} price candidates")
                
                found_containers = []
                for p_el in price_elements:
                    parent = p_el.find_parent()
                    # Increase traversal depth to catch higher-level containers
                    for _ in range(8): 
                        if not parent: break
                        has_img = parent.find('img')
                        has_link = parent.find('a', href=True)
                        
                        # More permissive check: sometimes the wrapper itself is the link
                        is_link = parent.name == 'a' and parent.has_attr('href')
                        
                        if has_img and (has_link or is_link):
                            if parent not in found_containers:
                                found_containers.append(parent)
                                break
                        parent = parent.find_parent()
                
                print(f"[Pague Menos] Identified {len(found_containers)} unique product cards via Reverse Search")
                
                for item in found_containers[:8]:
                    try:
                        all_text = item.get_text(separator=" ", strip=True)
                        
                        # Attempt to find name usually in H3 or H2 or specific classes
                        name = "Produto sem nome"
                        
                        # Strategy 1: Look for specific product name classes or tags
                        name_tag = item.find(['h3', 'h2', 'div'], class_=lambda x: x and ('productName' in x or 'product-name' in x or 'brand' in x.lower()))
                        if name_tag:
                            name = name_tag.get_text(strip=True)
                        
                        # Strategy 2: Image Alt Text (often reliable)
                        if name == "Produto sem nome" or not name:
                            img_elem = item.find('img', alt=True)
                            if img_elem and len(img_elem['alt']) > 3:
                                name = img_elem['alt']
                        
                        # Strategy 3: Link Title
                        if name == "Produto sem nome" or not name:
                            link_elem = item.find('a', title=True)
                            if link_elem: name = link_elem['title']
                        
                        # Strategy 4: Fallback to any H3/H2 inside
                        if name == "Produto sem nome" or not name:
                            header = item.find(['h3', 'h2'])
                            if header: name = header.get_text(strip=True)

                        print(f"  [Pague Menos] Name Candidate: {name}")
                        
                        if name == "Produto sem nome":
                            # Try finding any text that is likely a name (long string, no R$)
                            pass 

                        # Advanced Price Analysis for Pague Menos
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
                                
                                # Safety Check: Prices under R$ 5.00 for mostly expensive items are suspicious (usually unit prices)
                                if val < 5.0: 
                                    print(f"  [Pague Menos] Ignored suspicious low price: {val}")
                                    continue
                                
                                if not is_installment and not is_unit:
                                    valid_prices.append(val)
                            except: pass

                        best_price = 0.0
                        if valid_prices:
                            best_price = min(valid_prices)

                        # Link
                        link = "https://www.paguemenos.com.br"
                        link_tag = item.find('a', href=True)
                        if link_tag:
                            found_link = link_tag['href']
                        elif item.name == 'a' and item.has_attr('href'):
                            found_link = item['href']
                        else:
                            # Search recursively
                            link_tag = item.find('a', href=True)
                            found_link = link_tag['href'] if link_tag else ""
                            
                        # Validate link
                        if found_link and len(found_link) > 2:
                            if found_link.startswith('http'):
                                link = found_link
                            else:
                                # Ensure no double slash issues
                                clean_path = found_link.lstrip('/')
                                link = f"https://www.paguemenos.com.br/{clean_path}"
                                
                            # Check if it looks like a real product link (usually has 'p' or dashes)
                            if 'paguemenos.com.br' not in link and not link.startswith('/'):
                                # Suspicious link?
                                pass
                        else:
                             # If no link found, this card is invalid
                             print("  [Pague Menos] No valid link found for card, skipping.")
                             continue

                        # Image
                        image = ""
                        img_tag = item.find('img')
                        if img_tag:
                            image = img_tag.get('src') or img_tag.get('data-src') or ""

                        if best_price > 0:
                            products.append(Product(name, best_price, link, "Pague Menos", image))
                    except Exception as e:
                        print(f"[Pague Menos] Error parsing item: {e}")
            
            except Exception as e:
                print(f"[Pague Menos] Critical Error: {e}")
                import traceback
                traceback.print_exc()
                await page.screenshot(path="debug_paguemenos_error.png")
            finally:
                await browser.close()
                
        return products
