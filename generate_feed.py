from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator

URL = "https://xhamster.com/search/step?sort=newest&date=yearly&min-duration=10&exclude=indian"
BASE_URL = "https://xhamster.com"

with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=True,
        args=["--disable-blink-features=AutomationControlled"]
    )
    context = browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        viewport={"width": 1280, "height": 1000}
    )
    page = context.new_page()
    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(4000)

    # Scorre la pagina verso il basso per caricare tutti i video
    for _ in range(6):
        page.evaluate("window.scrollBy(0, 1500)")
        page.wait_for_timeout(1500)

    html = page.content()
    title_page = page.title()
    browser.close()

print(f"Titolo pagina caricata: {title_page}")

soup = BeautifulSoup(html, "html.parser")
fg = FeedGenerator()
fg.title("xHamster - Step (Newest, 10m+)")
fg.link(href=URL, rel="alternate")
fg.description("Feed RSS automatico")

seen = set()
count = 0

for a in soup.find_all("a", href=True):
    href = a.get("href", "")
    if "/videos/" not in href:
        continue

    clean_href = href.split("?")[0]
    full_link = clean_href if clean_href.startswith("http") else BASE_URL + clean_href
    if full_link in seen:
        continue

    # Cerca il titolo nel testo, nell'attributo title o nell'immagine interna
    title = a.get_text(strip=True) or a.get("title", "").strip()
    if not title:
        img = a.find("img", alt=True)
        if img:
            title = img.get("alt", "").strip()

    if len(title) < 5:
        continue

    seen.add(full_link)
    fe = fg.add_entry()
    fe.title(title)
    fe.link(href=full_link)
    fe.guid(full_link)
    count += 1

print(f"Video trovati: {count}")

# Aggiorna feed.xml solo se ha trovato video (così non svuota il feed se un server USA viene bloccato)
if count > 0:
    fg.rss_file("feed.xml")
    print("File feed.xml generato con successo.")
else:
    print("Nessun video trovato (probabile blocco geografico temporaneo), mantengo il vecchio feed.")
