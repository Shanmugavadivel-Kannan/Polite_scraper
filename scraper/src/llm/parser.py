import json
import re

from pydantic import ValidationError

from src.llm.schema import EnrichResponse


def extract_json(text: str) -> dict:
    text = text.strip()

    try:
        parsed = json.loads(text)

        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    fenced_match = re.search(
        r"```(?:json)?\s*(\{.*?\})\s*```",
        text,
        re.DOTALL | re.IGNORECASE,
    )

    if fenced_match:
        parsed = json.loads(fenced_match.group(1))

        if isinstance(parsed, dict):
            return parsed

    start = text.find("{")
    end = text.rfind("}")

    if start != -1 and end > start:
        parsed = json.loads(text[start : end + 1])

        if isinstance(parsed, dict):
            return parsed

    raise ValueError("No valid JSON object found in LLM response.")


def parse_and_validate(text: str) -> EnrichResponse:
    data = extract_json(text)

    try:
        return EnrichResponse.model_validate(data)
    except ValidationError as exc:
        raise ValueError(
            f"LLM response failed schema validation: {exc}"
        ) from exc