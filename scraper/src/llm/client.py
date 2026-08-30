import json
import os
import time
from pathlib import Path
import logging

from dotenv import load_dotenv


logger = logging.getLogger(__name__)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


PROMPT_PATH = PROJECT_ROOT / "prompts" / "enrich-v1.md"
MAX_RETRIES = 2
BACKOFF_SECONDS = 0.5

from openai import (
    APIConnectionError,
    APITimeoutError,
    InternalServerError,
    OpenAI,
)


def load_prompt() -> str:
    return PROMPT_PATH.read_text(encoding="utf-8")


def create_client() -> OpenAI:
    timeout = float(os.getenv("LLM_TIMEOUT", "10"))

    return OpenAI(
        base_url=os.environ["LLM_BASE_URL"],
        api_key=os.environ["LLM_API_KEY"],
        timeout=timeout,
    )



def call_with_retry(client: OpenAI, **kwargs):
    retry_count = 0

    for attempt in range(MAX_RETRIES + 1):
        try:
            response = client.chat.completions.create(**kwargs)

            usage = extract_usage(response)

            if usage:
                logger.info(
                    "llm_usage",
                    extra={
                        "extra_fields": usage,
                    },
                )

            return response, retry_count

        except (
            APITimeoutError,
            APIConnectionError,
            InternalServerError,
        ):
            if attempt == MAX_RETRIES:
                raise

            retry_count += 1

            delay = BACKOFF_SECONDS * (2**attempt)
            time.sleep(delay)


def extract_usage(response) -> dict:
    usage = getattr(response, "usage", None)

    if usage is None:
        return {}

    result = {}

    prompt_tokens = getattr(usage, "prompt_tokens", None)
    completion_tokens = getattr(usage, "completion_tokens", None)
    total_tokens = getattr(usage, "total_tokens", None)

    if prompt_tokens is not None:
        result["prompt_tokens"] = prompt_tokens

    if completion_tokens is not None:
        result["completion_tokens"] = completion_tokens

    if total_tokens is not None:
        result["total_tokens"] = total_tokens

    return result



def enrich_book(title: str, description: str) -> str:
    client = create_client()
    system_prompt = load_prompt()

    user_data = {
        "title": title,
        "description": description,
    }

    response, retry_count = call_with_retry(
        client,
        model=os.environ["LLM_MODEL"],
        messages=[
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": json.dumps(user_data, ensure_ascii=False),
            },
        ],
    )
    print("RAW LLM RESPONSE:")
    print(response.choices[0].message.content)

    return response.choices[0].message.content or "", retry_count

def repair_book_response(raw_response: str) -> str:
    client = create_client()

    repair_prompt = """Repair the following LLM response so that it is valid JSON.

Return exactly one JSON object with these fields:
- category: exactly one of fiction, non-fiction, other
- summary: one short sentence
- confidence: number between 0.0 and 1.0
- quality_flags: list of strings

Do not add any other fields.
Do not use Markdown.
Do not include explanatory text.

Invalid response:
"""

    response, retry_count = call_with_retry(
        client,
        model=os.environ["LLM_MODEL"],
        messages=[
            {
                "role": "system",
                "content": repair_prompt,
            },
            {
                "role": "user",
                "content": raw_response,
            },
        ],
    )
    print("RAW REPAIR RESPONSE:")
    print(response.choices[0].message.content)

    return response.choices[0].message.content or "", retry_count




