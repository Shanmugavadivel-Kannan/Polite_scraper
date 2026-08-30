from src.llm.client import enrich_book, repair_book_response
from src.llm.parser import parse_and_validate
from src.llm.schema import EnrichResponse


class EnrichmentError(Exception):
    """Raised when LLM output cannot be safely validated."""


def enrich_with_validation(
    title: str,
    description: str,
) -> tuple[EnrichResponse, int]:
    raw_response, retry_count  = enrich_book(
        title,
        description,
    )

    try:
        result = parse_and_validate(raw_response)
        return result, retry_count

    except ValueError:
        repaired_response, repair_retry_count  = repair_book_response(
            raw_response
        )

        total_retry_count = retry_count + repair_retry_count

        try:
            result = parse_and_validate(repaired_response)
            return result, total_retry_count

        except ValueError as second_error:
            raise EnrichmentError(
                "LLM response failed validation after one repair attempt."
            ) from second_error