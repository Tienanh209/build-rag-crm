from bs4 import BeautifulSoup
import requests
import json

def fetch_and_extract(url: str ):
    r = requests.get(url)
    r.raise_for_status()
    full_content = ""
    soup = BeautifulSoup(r.text, 'html.parser')

    # Extract title
    title = soup.find("h1", id="wiki-page-title").get_text(strip=True)
    full_content += f"\n# {title}"
    # Extract content
    content_div = soup.find("div", id="wiki-content")

    for tag in content_div.find_all(["h2", "h3", "p", "li"]):
        text = tag.get_text(separator=" ", strip=True)
        
        if tag.name.startswith("h"):
            full_content += f"\n## {text}"
        elif tag.name == "li":
            full_content += f"\n- {text}"
        else:
            full_content += f"\n{text}"
    return full_content

# Get all needed site
sitemap_url = "https://docs.frappe.io/sitemap.xml"
response = requests.get(sitemap_url)
response.raise_for_status()
soup = BeautifulSoup(response.text, "xml")

urls = []

for loc in soup.find_all('loc'):
    url = loc.text
    if "/crm/" in url:
        urls.append(url)
print(f"Total CRM URLs found: {len(urls)}")

content = {}

for url in urls:
    content[url] = fetch_and_extract(url)

with open("crm_docs.json", "w", encoding="utf-8") as f:
    json.dump(content, f, ensure_ascii=False, indent=2)

print("Saved to crm_docs.json")