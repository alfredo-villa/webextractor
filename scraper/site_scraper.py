import requests
from bs4 import BeautifulSoup, Tag
from urllib.parse import urljoin, urlparse
import re

# Selenium per scraping dinamico
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

class SiteScraper:
    """
    Scraper avanzato per siti HTML e dinamici (JS).
    Estrae contenuti testuali, struttura heading, link, meta SEO, dati strutturati.
    """

    def __init__(self, base_url, max_depth=3, user_agent=None, use_dynamic=False, wait_selector="body"):
        self.base_url = base_url.rstrip('/')
        self.domain = urlparse(base_url).netloc
        self.visited = set()
        self.max_depth = max_depth
        self.user_agent = user_agent or "Mozilla/5.0 (compatible; WebExtractor/1.0)"
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.user_agent})
        self.pages = []
        self.use_dynamic = use_dynamic
        self.wait_selector = wait_selector

    def scrape(self):
        self._crawl(self.base_url, depth=0)
        return self.pages

    def _crawl(self, url, depth):
        if depth > self.max_depth or url in self.visited:
            return
        if not self._is_internal(url):
            return
        self.visited.add(url)
        try:
            if self.use_dynamic:
                html = self._get_html_dynamic(url)
                if not html:
                    return
                soup = BeautifulSoup(html, "html.parser")
            else:
                resp = self.session.get(url, timeout=10)
                if resp.status_code != 200 or "text/html" not in resp.headers.get("Content-Type", ""):
                    return
                soup = BeautifulSoup(resp.text, "html.parser")
            page_data = self._extract_page_data(url, soup)
            self.pages.append(page_data)
            # Trova tutti i link interni e ricorsivamente li visita
            for link in soup.find_all("a", href=True):
                next_url = urljoin(url, link["href"].split("#")[0])
                if self._is_internal(next_url):
                    self._crawl(next_url, depth + 1)
        except Exception as e:
            print(f"Errore su {url}: {e}")

    def _get_html_dynamic(self, url):
        """
        Usa Selenium per ottenere l'HTML renderizzato dopo JS.
        Attende la presenza di un selettore CSS e simula scroll per SPA/lazy load.
        """
        try:
            chrome_options = Options()
            chrome_options.add_argument("--headless")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument(f"user-agent={self.user_agent}")
            driver = webdriver.Chrome(options=chrome_options)
            driver.get(url)
            # Attendi che il selettore sia presente (default: body)
            selector = self.wait_selector or "body"
            if selector.startswith("#"):
                by = By.ID
                value = selector[1:]
            elif selector.startswith("."):
                by = By.CSS_SELECTOR
                value = selector
            else:
                by = By.TAG_NAME
                value = selector
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((by, value))
            )
            # Simula scroll per forzare il caricamento di contenuti lazy-loaded
            for _ in range(3):
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                WebDriverWait(driver, 2).until(lambda d: True)
            html = driver.page_source
            driver.quit()
            return html
        except Exception as e:
            print(f"Errore Selenium su {url}: {e}")
            return None

    def _is_internal(self, url):
        parsed = urlparse(url)
        return parsed.netloc == self.domain and parsed.scheme in ["http", "https"]

    def _extract_page_data(self, url, soup):
        # SEO meta
        meta = self._extract_meta(soup)
        # Heading structure
        headings = self._extract_headings(soup)
        # All visible and hidden texts (linear order)
        content_blocks = self._extract_content_blocks(soup)
        # Links
        links = self._extract_links(soup)
        # Images alt
        images = self._extract_images(soup)
        # Dati strutturati
        structured_data = self._extract_structured_data(soup)
        return {
            "url": url,
            "title": meta.get("title", ""),
            "meta": meta,
            "headings": headings,
            "content_blocks": content_blocks,
            "links": links,
            "images": images,
            "structured_data": structured_data
        }

    def _extract_meta(self, soup):
        meta = {}
        meta["title"] = soup.title.string.strip() if soup.title and soup.title.string else ""
        for tag in soup.find_all("meta"):
            if tag.get("name"):
                meta[tag["name"].lower()] = tag.get("content", "")
            if tag.get("property"):
                meta[tag["property"].lower()] = tag.get("content", "")
        # Open Graph, Twitter Card, description, keywords
        for key in ["description", "keywords", "og:title", "og:description", "og:image", "twitter:title", "twitter:description", "twitter:image"]:
            if key not in meta:
                meta[key] = ""
        return meta

    def _extract_headings(self, soup):
        # Ritorna lista di tuple (livello, testo)
        headings = []
        for level in range(1, 7):
            for h in soup.find_all(f"h{level}"):
                headings.append((f"H{level}", h.get_text(strip=True)))
        return headings

    def _extract_content_blocks(self, soup):
        # Estrae tutti i blocchi testuali in ordine DOM, visibili e nascosti
        blocks = []
        for el in soup.find_all(True):
            if el.name in ["h1", "h2", "h3", "h4", "h5", "h6"]:
                blocks.append({"sezione": el.name.upper(), "contenuto": el.get_text(strip=True), "note": "Heading"})
            elif el.name in ["p", "li"]:
                blocks.append({"sezione": el.name, "contenuto": el.get_text(strip=True), "note": ""})
            elif el.name in ["button"]:
                blocks.append({"sezione": "button", "contenuto": el.get_text(strip=True), "note": "Pulsante"})
            elif el.name in ["a"]:
                blocks.append({"sezione": "link", "contenuto": el.get_text(strip=True), "note": f"Link a {el.get('href', '')}"})
            elif el.name in ["form"]:
                blocks.append({"sezione": "form", "contenuto": el.get_text(strip=True), "note": "Form"})
            elif el.name in ["nav", "footer", "header"]:
                blocks.append({"sezione": el.name, "contenuto": el.get_text(" ", strip=True), "note": "Sezione layout"})
            # Testi nascosti: alt, title, aria-label, tooltip
            if el.has_attr("alt"):
                blocks.append({"sezione": el.name, "contenuto": el["alt"], "note": "Alt immagine"})
            if el.has_attr("title"):
                blocks.append({"sezione": el.name, "contenuto": el["title"], "note": "Title attributo"})
            if el.has_attr("aria-label"):
                blocks.append({"sezione": el.name, "contenuto": el["aria-label"], "note": "Aria-label"})
            if el.has_attr("data-tooltip"):
                blocks.append({"sezione": el.name, "contenuto": el["data-tooltip"], "note": "Tooltip"})
        return blocks

    def _extract_links(self, soup):
        links = []
        for a in soup.find_all("a", href=True):
            links.append({
                "text": a.get_text(strip=True),
                "href": a["href"],
                "type": "internal" if self._is_internal(urljoin(self.base_url, a["href"])) else "external"
            })
        return links

    def _extract_images(self, soup):
        images = []
        for img in soup.find_all("img"):
            images.append({
                "src": img.get("src", ""),
                "alt": img.get("alt", ""),
                "title": img.get("title", "")
            })
        return images

    def _extract_structured_data(self, soup):
        # Cerca JSON-LD, microdata, schema.org
        structured = []
        for script in soup.find_all("script", type="application/ld+json"):
            structured.append({"type": "json-ld", "content": script.get_text(strip=True)})
        # Microdata e schema.org (semplificato)
        for tag in soup.find_all(attrs={"itemscope": True}):
            itemtype = tag.get("itemtype", "")
            structured.append({"type": "microdata", "itemtype": itemtype, "content": tag.get_text(" ", strip=True)})
        return structured

# Esempio d'uso:
# scraper = SiteScraper("https://esempio.com")
# pages = scraper.scrape()
# print(pages)
