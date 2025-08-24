import os
import re
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from PIL import Image

def slugify(text):
    # Crea uno slug sicuro per il filesystem
    text = re.sub(r"https?://", "", text)
    text = re.sub(r"[^a-zA-Z0-9-_]", "_", text)
    return text[:60]

def generate_screenshots(
    pages,
    output_dir,
    user_agent="Mozilla/5.0 (compatible; WebExtractor/1.0)",
    wait_selector="body",
    preloader_selectors=None,
    preloader_timeout=20,
    viewport_width=1920,
    viewport_height=1000,
    scroll_step=1000
):
    """
    Genera screenshot PNG full-page per ogni pagina usando tecnica scroll & stitch.
    Salva i file in output_dir/screenshots/ con nome basato su url o titolo.
    Salva anche la page source HTML per debugging.
    Attende la scomparsa del preloader se presente.
    """
    import time

    screenshots_dir = os.path.join(output_dir, "screenshots")
    os.makedirs(screenshots_dir, exist_ok=True)

    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument(f"user-agent={user_agent}")
    chrome_options.add_argument(f"--window-size={viewport_width},{viewport_height}")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)

    # Lista di selettori da provare per siti dinamici/WordPress
    selectors = [wait_selector, ".site-content", "#main", "main", "body"]

    # Lista di selettori comuni di preloader
    preloader_selectors = preloader_selectors or [
        ".preloader", "#preloader", ".loader", "#loader", ".loading", "#loading", ".lds-spinner", ".spinner", ".ajax-loader"
    ]

    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC

    for page in pages:
        url = page["url"]
        title = page.get("title") or url
        filename = slugify(title) + ".png"
        filepath = os.path.join(screenshots_dir, filename)
        htmlpath = os.path.join(screenshots_dir, slugify(title) + ".html")
        temp_images = []
        try:
            driver.get(url)
            # Attendi che almeno uno dei selettori sia presente
            found = False
            for sel in selectors:
                try:
                    WebDriverWait(driver, 15).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, sel))
                    )
                    found = True
                    break
                except Exception:
                    continue
            if not found:
                time.sleep(3)
            # Attendi la scomparsa del preloader (invisibilità o rimozione dal DOM)
            for preloader_sel in preloader_selectors:
                try:
                    WebDriverWait(driver, preloader_timeout).until(
                        EC.invisibility_of_element_located((By.CSS_SELECTOR, preloader_sel))
                    )
                except Exception:
                    continue
            # Calcola altezza pagina per screenshot completo
            scroll_height = driver.execute_script("return document.body.scrollHeight")
            driver.set_window_size(viewport_width, viewport_height)
            n_steps = (scroll_height + scroll_step - 1) // scroll_step
            for i in range(n_steps):
                scroll_y = i * scroll_step
                driver.execute_script(f"window.scrollTo(0, {scroll_y});")
                time.sleep(0.3)  # Attendi caricamento dinamico
                temp_path = os.path.join(screenshots_dir, f"__temp_{i}.png")
                driver.save_screenshot(temp_path)
                temp_images.append(temp_path)
            # Unisci le immagini verticalmente
            images = [Image.open(p) for p in temp_images]
            total_height = 0
            for idx, img in enumerate(images):
                if idx == n_steps - 1:
                    # Ultima immagine: potrebbe essere più corta
                    last_height = scroll_height - scroll_step * (n_steps - 1)
                    if last_height < viewport_height:
                        img = img.crop((0, viewport_height - last_height, viewport_width, viewport_height))
                        images[idx] = img
                total_height += images[idx].height
            stitched = Image.new("RGB", (viewport_width, total_height))
            y = 0
            for img in images:
                stitched.paste(img, (0, y))
                y += img.height
            stitched.save(filepath)
            # Salva anche la page source HTML per debug
            with open(htmlpath, "w", encoding="utf-8") as f:
                f.write(driver.page_source)
        except Exception as e:
            print(f"Errore screenshot {url}: {e}")
        finally:
            # Rimuovi immagini temporanee
            for p in temp_images:
                try:
                    os.remove(p)
                except Exception:
                    pass
    driver.quit()

def generate_screenshots_gallery(output_dir):
    """
    Genera un file screenshots.html che mostra solo l'elenco testuale e linkato delle immagini PNG.
    """
    screenshots_dir = os.path.join(output_dir, "screenshots")
    gallery_path = os.path.join(output_dir, "screenshots.html")
    images = [f for f in os.listdir(screenshots_dir) if f.lower().endswith(".png")]
    images.sort()
    html = """<!DOCTYPE html>
<html lang="it">
<head>
    <meta charset="utf-8">
    <title>Elenco Screenshots</title>
    <style>
        body { font-family: Arial, sans-serif; background: #f8f9fa; color: #222; }
        h1 { color: #0d6efd; }
        ul { font-size: 1.1em; }
        li { margin-bottom: 10px; }
        a { color: #0d6efd; text-decoration: underline; }
    </style>
</head>
<body>
    <h1>Elenco Screenshots</h1>
    <ul>
"""
    for img in images:
        # Link tramite route Flask per compatibilità cross-platform
        html += f'<li><a href="/view_screenshot/{os.path.basename(output_dir)}/{img}" target="_blank">{img}</a></li>\n'
    html += """
    </ul>
</body>
</html>
"""
    with open(gallery_path, "w", encoding="utf-8") as f:
        f.write(html)
