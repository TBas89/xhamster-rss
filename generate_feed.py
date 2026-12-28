from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup

URL = "https://xhamster.com/search/step?sort=newest&date=yearly&min-duration=10&exclude=indian"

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
    page.wait_for_timeout(5000)
    final_url = page.url
    title_page = page.title()
    html = page.content()
    browser.close()

soup = BeautifulSoup(html, "html.parser")
text_sample = " ".join(soup.get_text(" ", strip=True).split())[:300]
links = soup.find_all("a", href=True)

print(f"URL finale: {final_url}")
print(f"Titolo: {title_page}")
print(f"Testo visibile: {text_sample}")
print(f"Link totali: {len(links)}")
for a in links[:15]:
    print("LINK:", a.get("href"), "| TESTO:", a.get_text(strip=True)[:40])
