import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "src"),
)

from main import validate_record


def valid_record():
    return {
        "title": "Test Book",
        "product_url": (
            "https://books.toscrape.com/"
            "catalogue/test-book_1/index.html"
        ),
        "price_text": "£25.50",
        "price_gbp": 25.50,
        "availability_text": "In stock (10 available)",
        "rating_text": "Four",
        "description": "A test description.",
        "source_page": "https://books.toscrape.com/",
        "fetched_at": "2026-08-30T00:00:00+00:00",
    }


def test_valid_record_passes():
    record, error = validate_record(
        valid_record()
    )

    assert record is not None
    assert error is None


def test_missing_title_fails():
    record_data = valid_record()

    del record_data["title"]

    record, error = validate_record(
        record_data
    )

    assert record is None
    assert error is not None