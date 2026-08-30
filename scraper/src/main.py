from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://books.toscrape.com/"
CACHE_DIR = Path("cache")
CACHE_FILE = CACHE_DIR / "catalogue-page-1.html"

USER_AGENT = "FlyRankInternshipA9/1.0"
TIMEOUT = 10
REQUEST_DELAY = 0.5


def fetch_page(url: str, cache_file: Path | None = None) -> str:
    """
    Fetch a page from the website or read it from cache.
    """

    if cache_file and cache_file.exists():
        html = cache_file.read_text(encoding="utf-8")

        print("CACHE HIT")
        print(f"response_size={len(html.encode('utf-8'))} bytes")

        return html

    headers = {
        "User-Agent": USER_AGENT
    }

    print("FETCH")

    response = requests.get(
        url,
        headers=headers,
        timeout=TIMEOUT,
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Failed to fetch page: HTTP {response.status_code}"
        )

    html = response.text

    if cache_file:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(
            html,
            encoding="utf-8",
        )

    print(f"response_size={len(response.content)} bytes")

    return html


def discover_book_urls():
    """
    Discover all book URLs from the first three catalogue pages.
    """

    current_url = BASE_URL
    discovered_urls = []
    catalogue_pages = 0

    while current_url and catalogue_pages < 3:
        catalogue_pages += 1

        print(f"Processing catalogue page {catalogue_pages}: {current_url}")

        # Page 1 already has a cache from Stage 1.
        if catalogue_pages == 1:
            html = fetch_page(
                current_url,
                CACHE_FILE,
            )
        else:
            html = fetch_page(current_url)

        soup = BeautifulSoup(html, "html.parser")

        # Find every book link on this catalogue page.
        books = soup.select("article.product_pod h3 a")

        for book in books:
            href = book.get("href")

            if href:
                absolute_url = urljoin(current_url, href)
                discovered_urls.append(absolute_url)

        # Find the catalogue's own "next" link.
        next_link = soup.select_one("li.next a")

        if next_link:
            next_href = next_link.get("href")

            if next_href:
                current_url = urljoin(current_url, next_href)
            else:
                current_url = None
        else:
            current_url = None

    unique_urls = list(dict.fromkeys(discovered_urls))

    print(f"catalogue_pages={catalogue_pages}")
    print(f"discovered={len(discovered_urls)}")
    print(f"unique_urls={len(unique_urls)}")

    return unique_urls


def main():
    print("FlyRank Internship - Assignment A9")
    print("The Polite Scraper")

    discover_book_urls()


if __name__ == "__main__":
    main()