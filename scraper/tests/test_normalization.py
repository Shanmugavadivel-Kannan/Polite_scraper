import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "src"),
)

from main import normalize_price, normalize_record


def test_normalize_price():
    assert normalize_price("£51.77") == 51.77
    assert normalize_price("Â£51.77") == 51.77


def test_normalize_record_adds_numeric_price():
    raw_record = {
        "title": "Test Book",
        "product_url": (
            "https://books.toscrape.com/"
            "catalogue/test-book_1/index.html"
        ),
        "price_text": "£25.50",
        "availability_text": "In stock (10 available)",
        "rating_text": "Four",
        "description": "A test description.",
        "source_page": "https://books.toscrape.com/",
        "fetched_at": "2026-08-30T00:00:00+00:00",
    }

    result = normalize_record(raw_record)

    assert result["price_text"] == "£25.50"
    assert result["price_gbp"] == 25.50