import re
import csv
import time
import requests
from bs4 import BeautifulSoup

# -------------------------------
# CONFIGURATION
# -------------------------------
BITCOINTALK_BOARD = "https://bitcointalk.org/index.php?board=67."
ARCHIVE_SEARCH_URL = "https://web.archive.org/web/*/https://bitcointalk.org/index.php?*brainwallet*"
OUTPUT_FILE = "brainwallet_leads_v3.csv"
MAX_PAGES = 200  # number of Bitcointalk pages to crawl

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
}

BTC_REGEX = re.compile(r"[13][a-km-zA-HJ-NP-Z1-9]{25,34}")

# -------------------------------
# FUNCTION: Scrape a Bitcointalk page
# -------------------------------
def scrape_bitcointalk_page(page):
    url = BITCOINTALK_BOARD + str(page)
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(resp.text, "html.parser")
        topic_links = []
        for a in soup.find_all("a", href=True):
            if "topic=" in a['href'] and "brainwallet" in a.text.lower():
                full_link = "https://bitcointalk.org/" + a['href'].replace("./", "")
                topic_links.append(full_link)
        return topic_links
    except Exception as e:
        print(f"[!] Error fetching page {page}: {e}")
        return []

# -------------------------------
# FUNCTION: Extract leads from URL
# -------------------------------
def extract_leads(url):
    leads = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        text = resp.text
        addresses = BTC_REGEX.findall(text)
        soup = BeautifulSoup(text, "html.parser")
        content = soup.get_text(separator=" ").strip()
        snippet = " ".join(content.split()[:1000])[:1000]
        if "brainwallet" in content.lower() or addresses:
            leads.append({
                "url": url,
                "addresses": ", ".join(set(addresses)) if addresses else "No address found",
                "context": snippet
            })
    except Exception as e:
        print(f"[!] Error fetching {url}: {e}")
    return leads

# -------------------------------
# MAIN SCRIPT
# -------------------------------
all_leads = []

print("[+] Starting Bitcointalk deep crawl...")

for page in range(0, MAX_PAGES, 40):  # increments of 40 pages
    print(f"[+] Crawling page {page}")
    links = scrape_bitcointalk_page(page)
    for link in links:
        print(f"   -> Scanning {link}")
        results = extract_leads(link)
        if results:
            all_leads.extend(results)
        time.sleep(1)

print("[+] Checking Archive.org snapshots for historic posts...")

try:
    resp = requests.get(ARCHIVE_SEARCH_URL, headers=HEADERS, timeout=15)
    soup = BeautifulSoup(resp.text, "html.parser")
    for a in soup.find_all("a", href=True):
        if "https://web.archive.org" in a['href'] and "brainwallet" in a['href']:
            archived_url = a['href']
            print(f"   -> Scanning archive {archived_url}")
            results = extract_leads(archived_url)
            if results:
                all_leads.extend(results)
            time.sleep(1)
except Exception as e:
    print(f"[!] Archive.org search failed: {e}")

# -------------------------------
# SAVE RESULTS
# -------------------------------
with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as csvfile:
    fieldnames = ["url", "addresses", "context"]
    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
    writer.writeheader()
    for lead in all_leads:
        writer.writerow(lead)

print(f"\n[✓] Scan complete. Leads saved to {OUTPUT_FILE}")
print(f"[i] Total leads found: {len(all_leads)}")
