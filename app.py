import streamlit as st
import asyncio
import pandas as pd
import os
import subprocess

# --- AUTO-SETUP FOR CLOUD DEPLOYMENT ---
# This ensures Playwright browsers are installed on the cloud server
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    subprocess.check_call(["pip", "install", "playwright"])

def install_playwright_browsers():
    try:
        # Check if we can verify installation, or just force install (safe to run multiple times)
        print("Verifying Playwright browsers...")
        subprocess.run(["playwright", "install", "chromium"], check=True)
        print("Playwright browsers installed.")
    except Exception as e:
        print(f"Error installing browsers: {e}")

# Run install only once per session/reboot ideally, but here we run at start
# Using st.cache_resource to ensure it only runs once per server boot
@st.cache_resource
def setup_playwright():
    install_playwright_browsers()

setup_playwright()
# ---------------------------------------

# --- VISUAL SETUP & ASSETS ---
import base64

def get_img_as_base64(file_path):
    try:
        with open(file_path, "rb") as f:
            data = f.read()
        return base64.b64encode(data).decode()
    except: return ""

bg_img = get_img_as_base64("assets/bg.png")
logo_img = get_img_as_base64("assets/logo.png")

# Custom Modern CSS
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap');

/* Global Reset & Font */
html, body, [class*="css"] {{
    font-family: 'Outfit', sans-serif;
    color: #e0e0e0;
}}

/* Background */
.stApp {{
    background-image: linear-gradient(rgba(0, 0, 0, 0.7), rgba(0, 0, 0, 0.9)), url("data:image/png;base64,{bg_img}");
    background-size: cover;
    background-attachment: fixed;
    background-position: center;
}}

/* Hero Section */
.hero-container {{
    display: flex;
    align-items: center;
    justify-content: center;
    flex-direction: column;
    padding: 40px 0;
    margin-bottom: 30px;
    background: rgba(255, 255, 255, 0.05);
    backdrop-filter: blur(10px);
    border-radius: 20px;
    border: 1px solid rgba(255, 255, 255, 0.1);
    box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
}}

.hero-logo {{
    width: 80px;
    height: 80px;
    border-radius: 50%;
    margin-bottom: 15px;
    box-shadow: 0 0 20px rgba(0, 255, 136, 0.5);
}}

.hero-title {{
    font-size: 42px;
    font-weight: 800;
    background: -webkit-linear-gradient(45deg, #00ff88, #00ccff);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 0;
}}

.hero-subtitle {{
    font-size: 18px;
    color: #b0b0b0;
    margin-top: 5px;
}}

/* Inputs Styling */
.stTextInput > div > div > input {{
    background-color: rgba(20, 20, 25, 0.8) !important;
    color: #fff !important;
    border: 1px solid rgba(0, 255, 136, 0.3) !important;
    border-radius: 12px !important;
    height: 50px;
    font-size: 18px;
    padding-left: 15px;
}}
.stTextInput > div > div > input:focus {{
    border-color: #00ff88 !important;
    box-shadow: 0 0 10px rgba(0, 255, 136, 0.2);
}}

/* Button Styling */
.stButton > button {{
    background: linear-gradient(90deg, #00ff88 0%, #00ccff 100%) !important;
    color: #000 !important;
    font-weight: 800 !important;
    border: none !important;
    border-radius: 12px !important;
    height: 50px;
    font-size: 18px !important;
    text-transform: uppercase;
    transition: transform 0.2s, box-shadow 0.2s !important;
}}
.stButton > button:hover {{
    transform: translateY(-2px);
    box-shadow: 0 5px 15px rgba(0, 255, 136, 0.4);
}}

/* Product Card - Glassmorphism */
.product-card {{
    background: rgba(30, 30, 35, 0.7);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 20px;
    padding: 25px;
    margin-bottom: 25px;
    display: flex;
    align-items: center;
    transition: all 0.3s ease;
    position: relative;
    overflow: hidden;
}}

.product-card::before {{
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    width: 4px;
    height: 100%;
    background: linear-gradient(to bottom, #00ff88, #00ccff);
    opacity: 0.7;
}}

.product-card:hover {{
    transform: translateY(-5px) scale(1.01);
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5);
    border-color: rgba(0, 255, 136, 0.3);
}}

.product-img-container {{
    width: 160px;
    height: 160px;
    background: #fff;
    border-radius: 15px;
    padding: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    margin-right: 30px;
    box-shadow: 0 5px 15px rgba(0,0,0,0.2);
}}

.product-img {{
    max-width: 100%;
    max-height: 100%;
    object-fit: contain;
}}

.product-info {{
    flex-grow: 1;
}}

.product-badge {{
    display: inline-block;
    padding: 5px 12px;
    border-radius: 20px;
    background: rgba(255, 255, 255, 0.1);
    border: 1px solid rgba(255, 255, 255, 0.2);
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: #00ccff;
    margin-bottom: 10px;
    font-weight: 600;
}}

.product-title {{
    font-size: 26px;
    font-weight: 600;
    color: #fff;
    margin-bottom: 15px;
    line-height: 1.3;
}}

.product-price-label {{
    font-size: 14px;
    color: #aaa;
    margin-bottom: 2px;
}}

.product-price {{
    font-size: 38px;
    font-weight: 800;
    color: #00ff88;
    text-shadow: 0 0 20px rgba(0, 255, 136, 0.3);
    letter-spacing: -1px;
}}

.buy-button-card {{
    background: transparent;
    color: #00ff88;
    border: 2px solid #00ff88;
    padding: 12px 30px;
    text-decoration: none;
    border-radius: 50px;
    font-size: 18px;
    font-weight: 700;
    transition: all 0.3s;
    display: flex;
    align-items: center;
    gap: 10px;
}}

.buy-button-card:hover {{
    background: #00ff88;
    color: #000;
    box-shadow: 0 0 20px rgba(0, 255, 136, 0.4);
}}

</style>
""", unsafe_allow_html=True)

# --- HEADER LAYOUT ---
st.markdown(f"""
<div class="hero-container">
    <div style="display:flex; align-items:center; gap:20px;">
        <img src="data:image/png;base64,{logo_img}" class="hero-logo">
        <div>
            <h1 class="hero-title">BUSCA FARMA</h1>
            <p class="hero-subtitle">Inteligência Artificial para encontrar o menor preço</p>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# Search Input Section
col1, col2 = st.columns([3, 1])
with col1:
    query = st.text_input("", placeholder="🔍 Digite o nome do medicamento (Ex: Dipirona, Fralda...)", key="search_query")
with col2:
    quantity_query = st.text_input("", placeholder="💊 Filtro (Ex: 30cp, 500mg)", key="qty_query")

st.write("") # Spacer

if st.button("PESQUISAR MELHORES PREÇOS", type="primary"):
    if not query:
        st.warning("⚠️ Por favor, digite o nome de um produto.")
    else:
        # Spinner with style
        with st.spinner('🤖 Inteligência Artificial analisando farmácias...'):
            from scrapers.pague_menos import PagueMenosScraper
            from scrapers.drogasil import DrogasilScraper
            from scrapers.drogaria_sao_paulo import DrogariaSaoPauloScraper
            from scrapers.independente import IndependenteScraper

            async def run_search(query, quantity_query=""):
                scrapers = [
                    PagueMenosScraper(),
                    DrogasilScraper(),
                    DrogariaSaoPauloScraper(),
                    IndependenteScraper()
                ]
                
                tasks = [scraper.search(query) for scraper in scrapers]
                results = await asyncio.gather(*tasks)
                
                flat_results = []
                for r in results:
                    flat_results.extend(r)
                
                # Filter results
                import unicodedata
                import re

                def normalize_clean(text):
                    # Basic cleaning: lowercase, accents
                    text = text.lower()
                    text = unicodedata.normalize('NFKD', text).encode('ASCII', 'ignore').decode('utf-8')
                    return text

                def get_tokens(text):
                    # Split by non-alphanumeric chars to get pure words/tokens
                    return re.findall(r'[a-z0-9]+', normalize_clean(text))

                filtered_results = []
                
                # Identify Critical Size Tokens (P, M, G, XG, XXG, XXXG...)
                size_tokens = {'p', 'm', 'g', 'gg', 'xg', 'xxg', 'xxxg', 'tira', 'tiras'}
                
                main_query_tokens = get_tokens(query)
                required_sizes = [t for t in main_query_tokens if t in size_tokens]
                
                print(f"DEBUG: Required Sizes from Query: {required_sizes}")

                for p in flat_results:
                    # 1. Cleaner
                    if not p.name or "Produto sem nome" in p.name or p.price <= 0.1:
                        continue

                    prod_tokens = set(get_tokens(p.name))
                    
                    # 2. Strict Size Matching
                    size_mismatch = False
                    for size in required_sizes:
                        if size not in prod_tokens:
                            size_mismatch = True
                            break
                    if size_mismatch: continue

                    # 3. Filter
                    if quantity_query:
                        def normalize_units(text):
                            text = normalize_clean(text)
                            text = re.sub(r'(\d+)\s*(capsulas?|caps?|comprimidos?|comp?s?|cp)', r'\1 unit_pill', text)
                            text = re.sub(r'(\d+)\s*(gramas?|gr?s?)', r'\1 g', text)
                            text = re.sub(r'(\d+)\s*(unidades?|und?|un)', r'\1 unit_generic', text)
                            return text

                        q_norm = normalize_units(quantity_query)
                        p_norm = normalize_units(p.name)
                        
                        q_tokens = q_norm.split()
                        p_tokens_set = set(p_norm.split())

                        missing_filter_token = False
                        for t in q_tokens:
                            if t.isdigit():
                                if t not in p_tokens_set:
                                    missing_filter_token = True
                                    break
                            else:
                                if t not in p_norm:
                                    missing_filter_token = True
                                    break
                        
                        if missing_filter_token:
                            if normalize_clean(quantity_query).replace(" ", "") not in normalize_clean(p.name).replace(" ", ""):
                                continue
                    
                    filtered_results.append(p)
                    
                return filtered_results

            try:
                import sys
                if sys.platform == "win32":
                    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
                    
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                all_products = loop.run_until_complete(run_search(query, quantity_query))
                loop.close()
                
                if not all_products:
                    st.error("❌ Nenhum produto encontrado com esses critérios.")
                else:
                    # Sort by price
                    all_products.sort(key=lambda x: x.price)

                    st.markdown(f"<h3 style='text-align:center; color:#fff; margin:20px 0;'>✨ Encontramos {len(all_products)} ofertas para você</h3>", unsafe_allow_html=True)

                    for product in all_products:
                        img_src = product.image_url if product.image_url else "https://via.placeholder.com/150?text=Sem+Foto"
                        
                        st.markdown(f"""
                        <div class="product-card">
                            <div class="product-img-container">
                                <img src="{img_src}" class="product-img">
                            </div>
                            <div class="product-info">
                                <div class="product-badge">{product.pharmacy}</div>
                                <div class="product-title">{product.name}</div>
                                <div class="product-price-label">Melhor Preço</div>
                                <div class="product-price">R$ {product.price:,.2f}</div>
                            </div>
                            <a href="{product.url}" target="_blank" class="buy-button-card">
                                COMPRAR AGORA 🛒
                            </a>
                        </div>
                        """, unsafe_allow_html=True)

                    with st.expander("🛠️ Detalhes Técnicos (Debug)"):
                        st.json([p.to_dict() for p in all_products])

            except Exception as e:
                import traceback
                st.error(f"Erro na execução: {e}")
                st.code(traceback.format_exc())



st.sidebar.header("Sobre")
st.sidebar.info("Este sistema busca preços em tempo real usando automação de navegador.")

st.markdown("""
<style>
/* Hide default Streamlit footer */
footer {visibility: hidden;}

.custom-footer {
    width: 100%;
    text-align: center;
    padding: 20px 0;
    margin-top: 50px;
    border-top: 1px solid rgba(255, 255, 255, 0.1);
    color: #6c757d;
    font-size: 14px;
    font-weight: 400;
    letter-spacing: 1px;
    text-transform: uppercase;
    font-family: 'Outfit', sans-serif;
}
</style>
<div class="custom-footer">
    Developed by Amaury Aguiar
</div>
""", unsafe_allow_html=True)
