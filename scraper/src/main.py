from datetime import datetime, timezone
from pathlib import Path
import time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://books.toscrape.com/"
CACHE_DIR = Path("cache")

USER_AGENT = "FlyRankInternshipA9/1.0"
TIMEOUT = 10
REQUEST_DELAY = 0.5


def fetch_page(url: str, cache_file: Path | None = None) -> str:
    """
    Fetch a page from the website or read it from cache.
    """

    if cache_file and cache_file.exists():
        html = cache_file.read_text(encoding="utf-8")

        print(f"CACHE HIT: {url}")
        print(f"response_size={len(html.encode('utf-8'))} bytes")

        return html

    headers = {
        "User-Agent": USER_AGENT
    }

    print(f"FETCH: {url}")

    response = requests.get(
        url,
        headers=headers,
        timeout=TIMEOUT,
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Failed to fetch {url}: HTTP {response.status_code}"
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


def get_catalogue_cache_file(page_number: int) -> Path:
    """
    Return the cache filename for a catalogue page.
    """

    return CACHE_DIR / f"catalogue-page-{page_number}.html"


def discover_book_urls():
    """
    Discover all book URLs from the first three catalogue pages.
    """

    current_url = BASE_URL
    discovered_urls = []
    catalogue_pages = 0

    while current_url and catalogue_pages < 3:
        catalogue_pages += 1

        print(
            f"\nProcessing catalogue page {catalogue_pages}: "
            f"{current_url}"
        )

        cache_file = get_catalogue_cache_file(catalogue_pages)

        if catalogue_pages > 1 and not cache_file.exists():
            time.sleep(REQUEST_DELAY)

        html = fetch_page(
            current_url,
            cache_file,
        )

        soup = BeautifulSoup(html, "html.parser")

        books = soup.select("article.product_pod h3 a")

        for book in books:
            href = book.get("href")

            if href:
                absolute_url = urljoin(current_url, href)
                discovered_urls.append(absolute_url)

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

    print(f"\ncatalogue_pages={catalogue_pages}")
    print(f"discovered={len(discovered_urls)}")
    print(f"unique_urls={len(unique_urls)}")

    return unique_urls


def get_book_cache_file(book_number: int) -> Path:
    """
    Return the cache filename for a book detail page.
    """

    return CACHE_DIR / f"book-{book_number}.html"


def extract_book_record(
    html: str,
    product_url: str,
    source_page: str,
) -> dict:
    """
    Extract the required raw fields from one book detail page.
    """

    soup = BeautifulSoup(html, "html.parser")

    # Product information area
    product_main = soup.select_one("div.product_main")

    if product_main is None:
        raise ValueError("Product information area not found")

    # Title
    title_element = product_main.select_one("h1")

    if title_element is None:
        raise ValueError("Title not found")

    title = title_element.get_text(strip=True)

    # Price
    price_element = product_main.select_one(".price_color")

    if price_element is None:
        raise ValueError("Price not found")

    price_text = price_element.get_text(strip=True)

    # Availability
    availability_element = product_main.select_one(
        ".availability"
    )

    if availability_element is None:
        raise ValueError("Availability not found")

    availability_text = availability_element.get_text(
        " ",
        strip=True,
    )

    # Rating
    rating_element = product_main.select_one(
        "p.star-rating"
    )

    if rating_element is None:
        rating_text = None
    else:
        classes = rating_element.get("class", [])
        rating_text = next(
            (
                class_name
                for class_name in classes
                if class_name != "star-rating"
            ),
            None,
        )

    # Description
    description_element = soup.select_one(
        "#product_description + p"
    )

    if description_element is None:
        description = None
    else:
        description = description_element.get_text(
            " ",
            strip=True,
        )

    # Provenance timestamp
    fetched_at = datetime.now(timezone.utc).isoformat()

    return {
        "title": title,
        "product_url": product_url,
        "price_text": price_text,
        "availability_text": availability_text,
        "rating_text": rating_text,
        "description": description,
        "source_page": source_page,
        "fetched_at": fetched_at,
    }


def extract_all_books(book_urls: list[str]) -> list[dict]:
    """
    Fetch, cache, and extract every book detail page.
    """

    records = []

    for index, product_url in enumerate(book_urls, start=1):

        print(
            f"\nBook {index}/{len(book_urls)}: "
            f"{product_url}"
        )

        cache_file = get_book_cache_file(index)

        try:
            if not cache_file.exists():
                time.sleep(REQUEST_DELAY)

            html = fetch_page(
                product_url,
                cache_file,
            )

            # Determine the catalogue page from the book position.
            source_page_number = ((index - 1) // 20) + 1

            if source_page_number == 1:
                source_page = BASE_URL
            else:
                source_page = (
                    f"{BASE_URL}catalogue/"
                    f"page-{source_page_number}.html"
                )

            record = extract_book_record(
                html=html,
                product_url=product_url,
                source_page=source_page,
            )

            records.append(record)

        except Exception as error:
            print(
                f"FAILED: {product_url} — {error}"
            )

    return records


def main():
    print("FlyRank Internship - Assignment A9")
    print("The Polite Scraper")

    book_urls = discover_book_urls()

    records = extract_all_books(book_urls)

    print(
        f"\ndetail_pages={len(records)}"
    )

    if records:
        print("\nFirst complete raw record:")
        print(records[0])


if __name__ == "__main__":
    main()