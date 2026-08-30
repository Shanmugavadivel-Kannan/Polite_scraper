from unittest.mock import Mock, patch

import pytest

from openai import APITimeoutError

from src.llm.client import call_with_retry


def test_retry_on_timeout():
    client = Mock()

    client.chat.completions.create.side_effect = [
        APITimeoutError(request=Mock()),
        APITimeoutError(request=Mock()),
        "success",
    ]

    with patch("src.llm.client.time.sleep") as mock_sleep:
        result, retry_count = call_with_retry(
            client,
            model="gemma3:1b",
            messages=[],
        )

    assert result == "success"
    assert retry_count == 2
    assert client.chat.completions.create.call_count == 3
    assert mock_sleep.call_count == 2


def test_retry_stops_after_max_retries():
    client = Mock()

    error = APITimeoutError(request=Mock())

    client.chat.completions.create.side_effect = error

    with patch("src.llm.client.time.sleep") as mock_sleep:
        with pytest.raises(APITimeoutError):
            call_with_retry(
                client,
                model="gemma3:1b",
                messages=[],
            )

    assert client.chat.completions.create.call_count == 3
    assert mock_sleep.call_count == 2