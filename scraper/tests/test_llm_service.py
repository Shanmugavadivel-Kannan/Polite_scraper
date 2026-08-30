from unittest.mock import patch

from src.llm.schema import Category, EnrichResponse
from src.llm.service import EnrichmentError, enrich_with_validation


def test_valid_response_is_accepted():
    response = EnrichResponse(
        category=Category.FICTION,
        summary="A novel about Jay Gatsby.",
        confidence=0.9,
        quality_flags=[],
    )

    assert response.category == Category.FICTION
    assert 0.0 <= response.confidence <= 1.0


def test_invalid_response_can_be_detected():
    invalid_response = {
        "category": "invalid-category",
        "summary": "Test",
        "confidence": 0.9,
        "quality_flags": [],
    }

    try:
        EnrichResponse.model_validate(invalid_response)
    except Exception:
        assert True
    else:
        raise AssertionError("Invalid category should fail validation")


def test_enrichment_error_exists():
    error = EnrichmentError(
        "LLM response failed validation after one repair attempt."
    )

    assert "one repair attempt" in str(error)


def test_repair_is_attempted_once():
    valid_response = """
    {
      "category": "fiction",
      "summary": "A novel about Jay Gatsby.",
      "confidence": 0.9,
      "quality_flags": []
    }
    """

    with patch(
        "src.llm.service.enrich_book",
        return_value=('{"invalid": "response"}', 0),
    ) as mock_enrich, patch(
        "src.llm.service.repair_book_response",
        return_value=(valid_response, 0),
    ) as mock_repair:

        result, retry_count  = enrich_with_validation(
            "The Great Gatsby",
            "A novel about Jay Gatsby.",
        )

        assert result.category == Category.FICTION
        assert retry_count == 0
        mock_enrich.assert_called_once()
        mock_repair.assert_called_once()


def test_failed_repair_raises_enrichment_error():
    with patch(
        "src.llm.service.enrich_book",
        return_value=('{"invalid": "response"}', 0),
    ) as mock_enrich, patch(
        "src.llm.service.repair_book_response",
        return_value=('{"still": "invalid"}', 0),
    ) as mock_repair:

        try:
            enrich_with_validation(
                "Unknown Book",
                "Unknown description.",
            )
        except EnrichmentError as exc:
            assert "one repair attempt" in str(exc)
        else:
            raise AssertionError(
                "Expected EnrichmentError after failed repair"
            )

        mock_enrich.assert_called_once()
        mock_repair.assert_called_once()