from pathlib import Path

import requests


BASE_URL = "https://books.toscrape.com/"
CACHE_DIR = Path("cache")
CACHE_FILE = CACHE_DIR / "catalogue-page-1.html"

USER_AGENT = "FlyRankInternshipA9/1.0"
TIMEOUT = 10


def fetch_catalogue_page():
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    # Use cached HTML if it already exists
    if CACHE_FILE.exists():
        html = CACHE_FILE.read_text(encoding="utf-8")

        print("CACHE HIT")
        print(f"response_size={len(html.encode('utf-8'))} bytes")

        return html

    headers = {
        "User-Agent": USER_AGENT
    }

    print("FETCH")

    response = requests.get(
        BASE_URL,
        headers=headers,
        timeout=TIMEOUT,
    )

    # Only HTTP 200 is accepted
    if response.status_code != 200:
        raise RuntimeError(
            f"Failed to fetch page: HTTP {response.status_code}"
        )

    html = response.text

    CACHE_FILE.write_text(
        html,
        encoding="utf-8",
    )

    print(f"response_size={len(response.content)} bytes")

    return html


def main():
    print("FlyRank Internship - Assignment A9")
    print("The Polite Scraper")

    fetch_catalogue_page()


if __name__ == "__main__":
    main()