import requests
from bs4 import BeautifulSoup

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
        
        if tag.name == "h2":
            full_content += f"\n## {text}"
        if tag.name == "h3":
            full_content += f"\n### {text}"
        elif tag.name == "li":
            full_content += f"\n- {text}"
        else:
            full_content += f"\n{text}"
    return full_content

def get_urls_from_sitemap(sitemap_url: str):
    response = requests.get(sitemap_url)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "xml")

    urls = []

    for loc in soup.find_all('loc'):
        url = loc.text
        if "/crm/" in url:
            urls.append(url)
    print(f"Total CRM URLs found: {len(urls)}")
    
    return urls