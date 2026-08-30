from datetime import datetime, timezone
from pathlib import Path
import json
import re
import time
import hashlib
from time import perf_counter
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from pydantic import BaseModel, ConfigDict, HttpUrl, ValidationError


BASE_URL = "https://books.toscrape.com/"
CACHE_DIR = Path("cache")
OUTPUT_DIR = Path("output")

USER_AGENT = "FlyRankInternshipA9/1.0"
TIMEOUT = 10
REQUEST_DELAY = 0.5


class BookRecord(BaseModel):
    """
    Schema for a validated book record.
    """

    model_config = ConfigDict(extra="forbid")

    title: str
    product_url: HttpUrl
    price_text: str
    price_gbp: float
    availability_text: str
    rating_text: str | None
    description: str | None
    source_page: HttpUrl
    fetched_at: datetime





def fetch_page(
    url: str,
    cache_file: Path | None = None,
    stats: dict | None = None,
) -> str:
    """
    Fetch a page from the website or read it from cache.

    A timeout or 5xx error is retried once.
    403 and 404 are never retried.
    """

    if cache_file and cache_file.exists():
        html = cache_file.read_text(
            encoding="utf-8"
        )

        print(f"CACHE HIT: {url}")
        print(
            f"response_size="
            f"{len(html.encode('utf-8'))} bytes"
        )

        if stats is not None:
            stats["cache_hits"] += 1

        return html

    headers = {
        "User-Agent": USER_AGENT
    }

    max_attempts = 2

    for attempt in range(1, max_attempts + 1):

        print(
            f"FETCH: {url} "
            f"(attempt {attempt}/{max_attempts})"
        )

        try:
            if stats is not None:
                stats["pages_fetched"] += 1

            response = requests.get(
                url,
                headers=headers,
                timeout=TIMEOUT,
            )

            status = response.status_code

            if status == 200:
                html = response.text

                if cache_file:
                    cache_file.parent.mkdir(
                        parents=True,
                        exist_ok=True,
                    )

                    cache_file.write_text(
                        html,
                        encoding="utf-8",
                    )

                print(
                    f"response_size="
                    f"{len(response.content)} bytes"
                )

                return html

            # Never retry these.
            if status in (403, 404):
                raise RuntimeError(
                    f"HTTP {status} — "
                    f"not retrying"
                )

            # Retry server errors once.
            if 500 <= status <= 599:

                if attempt < max_attempts:
                    print(
                        f"HTTP {status}; "
                        f"retrying once..."
                    )

                    time.sleep(1)

                    continue

                raise RuntimeError(
                    f"HTTP {status} "
                    f"after retry"
                )

            # Other non-200 responses
            raise RuntimeError(
                f"HTTP {status}"
            )

        except requests.Timeout:

            if attempt < max_attempts:
                print(
                    "TIMEOUT; retrying once..."
                )

                time.sleep(1)

                continue

            raise RuntimeError(
                "Request timed out after retry"
            )

        except requests.RequestException as error:

            if attempt < max_attempts:
                print(
                    f"Request error: {error}; "
                    f"retrying once..."
                )

                time.sleep(1)

                continue

            raise RuntimeError(
                f"Request failed: {error}"
            )

    raise RuntimeError(
        f"Failed to fetch {url}"
    )


def get_catalogue_cache_file(page_number: int) -> Path:
    """
    Return the cache filename for a catalogue page.
    """

    return CACHE_DIR / f"catalogue-page-{page_number}.html"


def discover_book_urls(stats: dict):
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

        if not cache_file.exists():
            if catalogue_pages > 1:
                time.sleep(REQUEST_DELAY)

        html = fetch_page(
            current_url,
            cache_file,
            stats,
        )

        soup = BeautifulSoup(
            html,
            "html.parser",
        )

        books = soup.select(
            "article.product_pod h3 a"
        )

        for book in books:
            href = book.get("href")

            if href:
                absolute_url = urljoin(
                    current_url,
                    href,
                )

                discovered_urls.append(
                    absolute_url
                )

        next_link = soup.select_one(
            "li.next a"
        )

        if next_link:
            next_href = next_link.get("href")

            if next_href:
                current_url = urljoin(
                    current_url,
                    next_href,
                )
            else:
                current_url = None
        else:
            current_url = None

    unique_urls = list(
        dict.fromkeys(discovered_urls)
    )

    print(
        f"\ncatalogue_pages={catalogue_pages}"
    )
    print(
        f"discovered={len(discovered_urls)}"
    )
    print(
        f"unique_urls={len(unique_urls)}"
    )

    return unique_urls


def get_book_cache_file(product_url: str) -> Path:
    """
    Generate a unique and stable cache filename
    from the complete product URL.
    """

    url_hash = hashlib.sha256(
        product_url.encode("utf-8")
    ).hexdigest()[:16]

    return CACHE_DIR / f"book-{url_hash}.html"


def extract_book_record(
    html: str,
    product_url: str,
    source_page: str,
) -> dict:
    """
    Extract the required raw fields from one book detail page.
    """

    soup = BeautifulSoup(
        html,
        "html.parser",
    )

    product_main = soup.select_one(
        "div.product_main"
    )

    if product_main is None:
        raise ValueError(
            "Product information area not found"
        )

    title_element = product_main.select_one(
        "h1"
    )

    if title_element is None:
        raise ValueError(
            "Title not found"
        )

    title = title_element.get_text(
        strip=True
    )

    price_element = product_main.select_one(
        ".price_color"
    )

    if price_element is None:
        raise ValueError(
            "Price not found"
        )

    price_text = price_element.get_text(
        strip=True
    )
    if "Â£" in price_text:
         price_text = price_text.replace("Â£", "£")

    availability_element = product_main.select_one(
        ".availability"
    )

    if availability_element is None:
        raise ValueError(
            "Availability not found"
        )

    availability_text = (
        availability_element.get_text(
            " ",
            strip=True,
        )
    )

    rating_element = product_main.select_one(
        "p.star-rating"
    )

    if rating_element is None:
        rating_text = None
    else:
        classes = rating_element.get(
            "class",
            [],
        )

        rating_text = next(
            (
                class_name
                for class_name in classes
                if class_name != "star-rating"
            ),
            None,
        )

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

    fetched_at = datetime.now(
        timezone.utc
    ).isoformat()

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


def normalize_price(price_text: str) -> float:
    """
    Convert a price such as '£51.77' or an
    incorrectly decoded equivalent into a float.
    """

    match = re.search(
        r"(\d+(?:\.\d{1,2})?)",
        price_text,
    )

    if not match:
        raise ValueError(
            f"Could not normalize price: {price_text!r}"
        )

    return float(match.group(1))


def normalize_record(raw_record: dict) -> dict:
    """
    Normalize a raw scraped record.
    """

    normalized = raw_record.copy()

    normalized["price_gbp"] = normalize_price(
        raw_record["price_text"]
    )

    return normalized


def validate_record(
    normalized_record: dict,
) -> tuple[BookRecord | None, str | None]:
    """
    Validate one normalized record with Pydantic.
    """

    try:
        record = BookRecord.model_validate(
            normalized_record
        )

        return record, None

    except ValidationError as error:
        return None, str(error)

    except Exception as error:
        return None, str(error)


def extract_all_books(
    book_urls: list[str],
    stats: dict,
) -> tuple[list[dict], list[dict]]:
    """
    Fetch, cache, extract, normalize, and validate
    every book detail page.
    """

    valid_records = []
    errors = []

    for index, product_url in enumerate(
        book_urls,
        start=1,
    ):

        print(
            f"\nBook {index}/{len(book_urls)}: "
            f"{product_url}"
        )

        cache_file = get_book_cache_file(
            product_url
        )

        try:
            if not cache_file.exists():
                time.sleep(REQUEST_DELAY)

            html = fetch_page(
                product_url,
                cache_file,
                stats,
            )

            source_page_number = (
                (index - 1) // 20
            ) + 1

            if source_page_number == 1:
                source_page = BASE_URL
            else:
                source_page = (
                    f"{BASE_URL}catalogue/"
                    f"page-{source_page_number}.html"
                )

            raw_record = extract_book_record(
                html=html,
                product_url=product_url,
                source_page=source_page,
            )

            normalized_record = normalize_record(
                raw_record
            )

            validated_record, error = (
                validate_record(
                    normalized_record
                )
            )

            if validated_record is None:
                errors.append(
                    {
                        "product_url": product_url,
                        "reason": error,
                    }
                )
                stats["invalid_records"] +=1

                print(
                    f"INVALID: {product_url}"
                )

                continue

            valid_records.append(
                validated_record.model_dump(
                    mode="json"
                )
            )
            stats["valid_records"] += 1

        except Exception as error:
            errors.append(
                {
                    "product_url": product_url,
                    "reason": str(error),
                }
            )
            stats["failed_pages"] += 1

            print(
                f"FAILED: {product_url} — {error}"
            )

    return valid_records, errors


def save_json(
    path: Path,
    data,
) -> None:
    """
    Save data as formatted JSON.
    """

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        json.dumps(
            data,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def save_outputs(
    valid_records: list[dict],
    errors: list[dict],
) -> None:
    """
    Store validated records and validation errors.
    """

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Use product_url as the unique identity.
    unique_records = {}

    for record in valid_records:
        unique_records[
            record["product_url"]
        ] = record

    final_records = list(
        unique_records.values()
    )

    save_json(
        OUTPUT_DIR / "books.json",
        final_records,
    )

    save_json(
        OUTPUT_DIR / "errors.json",
        errors,
    )

    print(
        f"\nvalid_records={len(final_records)}"
    )
    print(
        f"errors_logged={len(errors)}"
    )

def save_run_report(
    stats: dict,
    start_time: str,
    duration_seconds: float,
) -> None:
    """
    Save an honest report about the scraper run.
    """

    report = {
        "start_time": start_time,
        "duration_seconds": round(
            duration_seconds,
            3,
        ),
        "pages_fetched": stats[
            "pages_fetched"
        ],
        "cache_hits": stats[
            "cache_hits"
        ],
        "valid_records": stats[
            "valid_records"
        ],
        "invalid_records": stats[
            "invalid_records"
        ],
        "failed_pages": stats[
            "failed_pages"
        ],
    }

    save_json(
        OUTPUT_DIR / "run-report.json",
        report,
    )

    print("\nRun report:")
    print(
        json.dumps(
            report,
            indent=2,
        )
    )

def main():
    print(
        "FlyRank Internship - Assignment A9"
    )
    print(
        "The Polite Scraper"
    )

    start_timestamp = datetime.now(
        timezone.utc
    ).isoformat()

    start_counter = perf_counter()

    stats = {
        "pages_fetched": 0,
        "cache_hits": 0,
        "valid_records": 0,
        "invalid_records": 0,
        "failed_pages": 0,
    }

    book_urls = discover_book_urls(stats)
   

    valid_records, errors = (
        extract_all_books(
            book_urls,
            stats,
        )
    )

    save_outputs(
        valid_records,
        errors,
    )

    duration = (
        perf_counter()
        - start_counter
    )

    save_run_report(
        stats=stats,
        start_time=start_timestamp,
        duration_seconds=duration,
    )
    


if __name__ == "__main__":
    main()