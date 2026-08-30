import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


PROMPT_PATH = PROJECT_ROOT / "prompts" / "enrich-v1.md"


def load_prompt() -> str:
    return PROMPT_PATH.read_text(encoding="utf-8")


def create_client() -> OpenAI:
    return OpenAI(
        base_url=os.environ["LLM_BASE_URL"],
        api_key=os.environ["LLM_API_KEY"],
    )


def enrich_book(title: str, description: str) -> str:
    client = create_client()
    system_prompt = load_prompt()

    user_data = {
        "title": title,
        "description": description,
    }

    response = client.chat.completions.create(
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

    return response.choices[0].message.content or ""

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

    response = client.chat.completions.create(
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

    return response.choices[0].message.content or ""



