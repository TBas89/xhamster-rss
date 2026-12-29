import re
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator

URL = "https://xhamster.com/search/step?sort=newest&date=yearly&min-duration=10&exclude=indian"
BASE_URL = "https://xhamster.com"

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

    if full_link not in videos:
        videos[full_link] = {"title": "", "img": ""}

    # Estrae l'immagine di anteprima (gestendo anche il lazy-loading)
    img = a.find("img")
    if img and not videos[full_link]["img"]:
        img_url = img.get("src") or img.get("data-src") or ""
        if img_url.startswith("//"):
            img_url = "https:" + img_url
        if img_url.startswith("http"):
            videos[full_link]["img"] = img_url

    # Raccoglie i candidati per il titolo
    candidates = [
        a.get_text(" ", strip=True),
        a.get("title", "").strip(),
    ]
    if img and img.get("alt"):
        candidates.append(img.get("alt", "").strip())

    for cand in candidates:
        cleaned = re.sub(r"\b(HD|4K|VR)\b", "", cand).strip()
        if len(cleaned) < 6 or DURATION_RE.match(cleaned):
            continue
        if len(cand) > len(videos[full_link]["title"]):
            videos[full_link]["title"] = cand

# Tiene solo i video con un titolo valido
valid_videos = {k: v for k, v in videos.items() if v["title"]}

fg = FeedGenerator()
fg.title("xHamster - Step (Newest, 10m+)")
fg.link(href=URL, rel="alternate")
fg.description("Feed RSS automatico")

for link, data in valid_videos.items():
    fe = fg.add_entry()
    fe.title(data["title"])
    fe.link(href=link)
    fe.guid(link)
    if data["img"]:
        fe.description(f'<img src="{data["img"]}" alt="{data["title"]}" />')
        fe.enclosure(data["img"], 0, "image/jpeg")

print(f"Video trovati: {len(valid_videos)}")

if len(valid_videos) > 0:
    fg.rss_file("feed.xml")
    print("File feed.xml generato con successo.")
else:
    print("Nessun video trovato (probabile blocco geografico temporaneo), mantengo il vecchio feed.")
