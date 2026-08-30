import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "src"),
)

from main import discover_book_urls


def test_discover_book_urls():
    stats = {
        "pages_fetched": 0,
        "cache_hits": 0,
        "valid_records": 0,
        "invalid_records": 0,
        "failed_pages": 0,
    }

    urls = discover_book_urls(stats)

    assert len(urls) == 60
    assert len(set(urls)) == 60

    assert all(
        url.startswith("https://")
        for url in urls
    )