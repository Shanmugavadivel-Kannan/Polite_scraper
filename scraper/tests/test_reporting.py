import json
import sys
from pathlib import Path

import pytest

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "src"),
)

import main


def test_save_outputs_writes_books_and_errors(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "OUTPUT_DIR", tmp_path)

    valid_records = [
        {
            "title": "Test Book",
            "product_url": (
                "https://books.toscrape.com/"
                "catalogue/test-book_1/index.html"
            ),
            "price_text": "£25.50",
            "price_gbp": 25.50,
            "availability_text": "In stock",
            "rating_text": "Four",
            "description": "A test book.",
            "source_page": "https://books.toscrape.com/",
            "fetched_at": "2026-08-30T00:00:00+00:00",
        }
    ]

    errors = [
        {
            "product_url": (
                "https://books.toscrape.com/"
                "catalogue/broken-book_2/index.html"
            ),
            "reason": "Title not found",
        }
    ]

    main.save_outputs(valid_records, errors)

    books = json.loads(
        (tmp_path / "books.json").read_text(encoding="utf-8")
    )

    saved_errors = json.loads(
        (tmp_path / "errors.json").read_text(encoding="utf-8")
    )

    assert len(books) == 1
    assert books[0]["title"] == "Test Book"

    assert len(saved_errors) == 1
    assert saved_errors[0]["reason"] == "Title not found"


def test_save_run_report_writes_statistics(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "OUTPUT_DIR", tmp_path)

    stats = {
        "pages_fetched": 10,
        "cache_hits": 3,
        "valid_records": 8,
        "invalid_records": 1,
        "failed_pages": 1,
    }

    main.save_run_report(
        stats=stats,
        start_time="2026-08-30T00:00:00+00:00",
        duration_seconds=12.3456,
    )

    report = json.loads(
        (tmp_path / "run-report.json").read_text(
            encoding="utf-8"
        )
    )

    assert report["pages_fetched"] == 10
    assert report["cache_hits"] == 3
    assert report["valid_records"] == 8
    assert report["invalid_records"] == 1
    assert report["failed_pages"] == 1
    assert report["duration_seconds"] == 12.346


def test_extract_all_books_continues_after_failed_page(
    monkeypatch,
):
    urls = [
        "https://books.toscrape.com/book-1",
        "https://books.toscrape.com/book-2",
    ]

    stats = {
        "pages_fetched": 0,
        "cache_hits": 0,
        "valid_records": 0,
        "invalid_records": 0,
        "failed_pages": 0,
    }

    def fake_fetch_page(url, cache_file, stats):
        if url.endswith("book-1"):
            raise RuntimeError("Simulated page failure")

        return "<html></html>"

    def fake_extract_book_record(
        html,
        product_url,
        source_page,
    ):
        return {
            "title": "Working Book",
            "product_url": product_url,
            "price_text": "£10.00",
            "availability_text": "In stock",
            "rating_text": "Four",
            "description": "A working book.",
            "source_page": source_page,
            "fetched_at": "2026-08-30T00:00:00+00:00",
        }

    monkeypatch.setattr(
        main,
        "fetch_page",
        fake_fetch_page,
    )

    monkeypatch.setattr(
        main,
        "extract_book_record",
        fake_extract_book_record,
    )

    valid_records, errors = main.extract_all_books(
        urls,
        stats,
    )

    assert len(valid_records) == 1
    assert valid_records[0]["title"] == "Working Book"

    assert len(errors) == 1
    assert errors[0]["product_url"] == urls[0]
    assert "Simulated page failure" in errors[0]["reason"]

    assert stats["failed_pages"] == 1
    assert stats["valid_records"] == 1