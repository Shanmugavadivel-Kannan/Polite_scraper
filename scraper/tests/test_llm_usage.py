from types import SimpleNamespace

from src.llm.client import extract_usage


def test_extract_usage_when_available():
    response = SimpleNamespace(
        usage=SimpleNamespace(
            prompt_tokens=10,
            completion_tokens=5,
            total_tokens=15,
        )
    )

    assert extract_usage(response) == {
        "prompt_tokens": 10,
        "completion_tokens": 5,
        "total_tokens": 15,
    }


def test_extract_usage_when_unavailable():
    response = SimpleNamespace(usage=None)

    assert extract_usage(response) == {}