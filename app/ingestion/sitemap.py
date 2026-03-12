import requests
from bs4 import BeautifulSoup


def get_urls_from_sitemap(sitemap_url: str):

    response = requests.get(sitemap_url)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "xml")

    urls = []

    for loc in soup.find_all("loc"):
        url = loc.text
        # print(f"{url}")
        if "/crm/" in url:
            urls.append(url)

    return urls

