# core/scraper.py (Versão Otimizada com Fallbacks e LXML)

import requests
from bs4 import BeautifulSoup
import re
from typing import Dict, Any, Optional, List

# --- Constantes de Configuração ---
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7"
}
SUPPORTED_DOMAINS = ["mercadolivre.com", "amazon.com"]
REQUEST_TIMEOUT = 10

# --- Funções Auxiliares de Extração ---

def _limpar_e_converter_preco(preco_str: str) -> Optional[float]:
    """Usa RegEx para extrair e converter o preço de forma segura."""
    try:
        match = re.search(r'[\d\.,]+', preco_str)
        if not match: return None
        preco_limpo = match.group(0).replace('.', '').replace(',', '.')
        return float(preco_limpo)
    except (ValueError, TypeError):
        return None

# MODIFICAÇÃO: Nova função auxiliar para testar múltiplos seletores
def _find_element_with_fallbacks(soup: BeautifulSoup, selectors: List[Dict[str, Any]]):
    """
    Tenta encontrar um elemento na `soup` usando uma lista de seletores em ordem.
    Retorna o primeiro elemento encontrado ou None se nenhum funcionar.
    """
    for selector in selectors:
        element = soup.find(selector.get("tag"), selector.get("attrs"))
        if element:
            return element
    return None

def _extrair_dados_mercado_livre(soup: BeautifulSoup) -> Dict[str, Any]:
    """
    Função especialista definitiva para o Mercado Livre.
    Prioriza o preço promocional e captura reais e centavos corretamente.
    """
    title_selectors = [
        {"tag": "h1", "attrs": {"class": "ui-pdp-title"}},
        {"tag": "h1", "attrs": {"class": "item-title__primary"}},
    ]
    elemento_titulo = _find_element_with_fallbacks(soup, title_selectors)
    nome = elemento_titulo.text.strip() if elemento_titulo else None

    # --- LÓGICA DE PREÇO HIERÁRQUICA E DEFINITIVA ---
    preco_str = None

    # 1. PRIMEIRA TENTATIVA: Buscar o contêiner do PREÇO PROMOCIONAL.
    #    Este é o 'div' que contém o preço final que o cliente paga.
    promo_price_container = soup.find("div", class_="ui-pdp-price__second-line")
    
    if promo_price_container:
        # Se encontrou o contêiner da promoção, busca o preço SOMENTE DENTRO DELE.
        reais_element = promo_price_container.find("span", class_="andes-money-amount__fraction")
        centavos_element = promo_price_container.find("span", class_="andes-money-amount__cents")
        
        if reais_element:
            reais = reais_element.text.strip()
            centavos = centavos_element.text.strip() if centavos_element else "00"
            preco_str = f"{reais},{centavos}"

    # 2. SEGUNDA TENTATIVA: Se NÃO encontrou preço promocional, busca pelo PREÇO NORMAL.
    #    Isso só vai rodar se a busca acima falhar.
    if not preco_str:
        # O contêiner de preço normal é mais genérico.
        normal_price_container = soup.find("div", class_="ui-pdp-price")
        if normal_price_container:
            reais_element = normal_price_container.find("span", class_="andes-money-amount__fraction")
            centavos_element = normal_price_container.find("span", class_="andes-money-amount__cents")

            if reais_element:
                reais = reais_element.text.strip()
                centavos = centavos_element.text.strip() if centavos_element else "00"
                preco_str = f"{reais},{centavos}"
    
    return {"nome": nome, "preco_str": preco_str}

def _extrair_dados_amazon(soup: BeautifulSoup) -> Dict[str, Any]:
    """Função especialista para a Amazon, agora com seletores de fallback."""
    title_selectors = [
        {"tag": "span", "attrs": {"id": "productTitle"}},
    ]
    price_selectors = [
        # O seletor da Amazon já era robusto, mas agora formalizado na lista
        {"tag": "span", "attrs": {"class": "a-offscreen"}},
        {"tag": "span", "attrs": {"class": "a-price-whole"}},
    ]

    elemento_titulo = _find_element_with_fallbacks(soup, title_selectors)
    elemento_preco = _find_element_with_fallbacks(soup, price_selectors)
    
    nome = elemento_titulo.text.strip() if elemento_titulo else None
    preco_str = elemento_preco.get_text(strip=True) if elemento_preco else None
    
    return {"nome": nome, "preco_str": preco_str}

PARSERS = {
    "mercadolivre.com": _extrair_dados_mercado_livre,
    "amazon.com": _extrair_dados_amazon
}

# --- Função Principal de Scraping (Refatorada) ---

def obter_dados_do_produto(url: str) -> Dict[str, Any]:
    """Função principal que orquestra o processo de scraping."""
    try:
        domain = next((d for d in SUPPORTED_DOMAINS if d in url), None)
        if not domain:
            return {"sucesso": False, "erro": "Domínio não suportado. Use URLs do Mercado Livre ou Amazon."}

        resposta = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
        resposta.raise_for_status()
        
        # MODIFICAÇÃO: Usa o parser 'lxml' que é mais rápido.
        soup = BeautifulSoup(resposta.content, 'lxml')
        
        parser_func = PARSERS[domain]
        dados_extraidos = parser_func(soup)
        
        nome_produto = dados_extraidos.get("nome")
        preco_str = dados_extraidos.get("preco_str")
        
        if not (nome_produto and preco_str):
            if soup.find(text="Produto indisponível") or soup.find(id="outOfStock"):
                return {"sucesso": False, "erro": "Este produto parece estar indisponível ou fora de estoque."}
            return {"sucesso": False, "erro": "Não foi possível encontrar os dados na página. A estrutura do site pode ter mudado."}

        preco_atual = _limpar_e_converter_preco(preco_str)
        if preco_atual is None:
            return {"sucesso": False, "erro": "O formato do preço encontrado na página é inválido."}

        return {"sucesso": True, "nome": nome_produto, "preco_atual": preco_atual}

    except requests.exceptions.Timeout:
        return {"sucesso": False, "erro": "O site demorou muito para responder (Timeout)."}
    except requests.exceptions.RequestException:
        return {"sucesso": False, "erro": "Erro de conexão. Verifique o link e sua conexão à internet."}