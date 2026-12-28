import re
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator

URL = "https://xhamster.com/search/step?sort=newest&date=yearly&min-duration=10&exclude=indian"
BASE_URL = "https://xhamster.com"

# Riconosce durate tipo 10:12 o 1:05:30
DURATION_RE = re.compile(r"^\d{1,2}:\d{2}(:\d{2})?$")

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

    for _ in range(6):
        page.evaluate("window.scrollBy(0, 1500)")
        page.wait_for_timeout(1500)

    html = page.content()
    title_page = page.title()
    browser.close()

print(f"Titolo pagina caricata: {title_page}")

soup = BeautifulSoup(html, "html.parser")
videos = {}

for a in soup.find_all("a", href=True):
    href = a.get("href", "")
    if "/videos/" not in href:
        continue

    clean_href = href.split("?")[0]
    full_link = clean_href if clean_href.startswith("http") else BASE_URL + clean_href

    # Raccoglie i possibili candidati per il titolo
    candidates = [
        a.get_text(" ", strip=True),
        a.get("title", "").strip(),
    ]
    img = a.find("img", alt=True)
    if img:
        candidates.append(img.get("alt", "").strip())

    for cand in candidates:
        # Scarta stringhe corte o che sono solo durate (es. "10:12" o "HD 10:12")
        cleaned = re.sub(r"\b(HD|4K|VR)\b", "", cand).strip()
        if len(cleaned) < 6 or DURATION_RE.match(cleaned):
            continue
        # Conserva il titolo più lungo trovato per questo URL
        if full_link not in videos or len(cand) > len(videos[full_link]):
            videos[full_link] = cand

fg = FeedGenerator()
fg.title("xHamster - Step (Newest, 10m+)")
fg.link(href=URL, rel="alternate")
fg.description("Feed RSS automatico")

for link, title in videos.items():
    fe = fg.add_entry()
    fe.title(title)
    fe.link(href=link)
    fe.guid(link)

print(f"Video trovati: {len(videos)}")

if len(videos) > 0:
    fg.rss_file("feed.xml")
    print("File feed.xml generato con successo.")
else:
    print("Nessun video trovato (probabile blocco geografico temporaneo), mantengo il vecchio feed.")
