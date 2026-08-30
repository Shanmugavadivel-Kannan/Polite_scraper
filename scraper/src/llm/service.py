from src.llm.client import enrich_book, repair_book_response
from src.llm.parser import parse_and_validate
from src.llm.schema import EnrichResponse


class EnrichmentError(Exception):
    """Raised when LLM output cannot be safely validated."""


def enrich_with_validation(
    title: str,
    description: str,
) -> EnrichResponse:
    raw_response = enrich_book(title, description)

    try:
        return parse_and_validate(raw_response)
    except ValueError as first_error:
        repaired_response = repair_book_response(raw_response)

        try:
            return parse_and_validate(repaired_response)
        except ValueError as second_error:
            raise EnrichmentError(
                "LLM response failed validation after one repair attempt."
            ) from second_error