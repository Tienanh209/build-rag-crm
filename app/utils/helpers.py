import requests
from bs4 import BeautifulSoup
from typing import Tuple, Optional
from urllib.parse import urlparse

# fetch and extract website data - specify for frappe documentation
def fetch_and_extract(url: str) -> Tuple[str, Optional[str]]:
    r = requests.get(url, timeout=15)
    r.raise_for_status()

    soup = BeautifulSoup(r.text, "html.parser")

    # Extract title safely
    title_tag = soup.find("h1", id="wiki-page-title")
    title = title_tag.get_text(strip=True) if title_tag else None

    full_content = ""

    if title:
        full_content += f"\n# {title}"

    # Extract content safely
    content_div = soup.find("div", id="wiki-content")
    if not content_div:
        return full_content.strip(), title

    for tag in content_div.find_all(["h2", "h3", "p", "li"]):
        text = tag.get_text(separator=" ", strip=True)

        if not text:
            continue

        if tag.name == "h2":
            full_content += f"\n## {text}"
        elif tag.name == "h3":
            full_content += f"\n### {text}"
        elif tag.name == "li":
            full_content += f"\n- {text}"
        else:
            full_content += f"\n{text}"

    return full_content.strip(), title

# Get all urls from sitemap website
def get_urls_from_sitemap(sitemap_url: str, condition: str):
    response = requests.get(sitemap_url)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "xml")

    urls = []

    for loc in soup.find_all('loc'):
        url = loc.text
        if condition in url:
            urls.append(url)
    print(f"Total CRM URLs found: {len(urls)}")
    
    return urls


def generate_document_id(url: str, docs_name: str) -> str:
	path = urlparse(url).path
	slug = path.strip("/").replace("/", "_")
	return f"{docs_name}{slug}"