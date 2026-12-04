import json

import pytest

from setlist_pacing.models import Setlist, Song
from setlist_pacing.suggest import (
    SuggestError,
    build_prompt,
    request_suggestion,
)


def make_setlist():
    return Setlist(
        name="Suggest Test",
        transition_seconds=20,
        songs=[
            Song(title="One", duration=200, key="C", energy=2, notes="dedication"),
            Song(title="Two", duration=180, key="B", energy=2),
        ],
    )


def test_build_prompt_includes_songs_timing_and_warnings():
    prompt = build_prompt(make_setlist())
    assert "Setlist: Suggest Test" in prompt
    assert "Songs: 2" in prompt
    assert "Estimated set length: 6:40" in prompt
    assert "1. One | key C | energy 2/5 | 3:20 | notes: dedication" in prompt
    assert "2. Two | key B | energy 2/5 | 3:00" in prompt
    assert "Awkward key jump" in prompt
    assert "Back-to-back ballads" in prompt


def test_build_prompt_marks_missing_warnings():
    setlist = Setlist(
        name="Clean",
        songs=[
            Song(title="One", duration=200, key="C", energy=4),
            Song(title="Two", duration=200, key="G", energy=5),
        ],
    )
    assert "- None." in build_prompt(setlist)


def test_request_suggestion_sends_openai_payload_and_returns_content():
    captured = {}

    def fake_transport(url, payload, headers, timeout):
        captured.update(url=url, payload=payload, headers=headers, timeout=timeout)
        return json.dumps({"choices": [{"message": {"content": "  Try this  "}}]})

    result = request_suggestion(
        "prompt text",
        base_url="http://example.test/v1/",
        model="test-model",
        api_key="dummy-value",
        timeout=12.5,
        transport=fake_transport,
    )

    assert result == "Try this"
    assert captured["url"] == "http://example.test/v1/chat/completions"
    assert captured["payload"]["model"] == "test-model"
    assert captured["payload"]["stream"] is False
    assert captured["payload"]["messages"][0]["role"] == "system"
    assert captured["payload"]["messages"][1] == {"role": "user", "content": "prompt text"}
    assert captured["headers"]["Authorization"] == "Bearer dummy-value"
    assert captured["timeout"] == 12.5


def test_request_suggestion_omits_auth_header_without_key():
    captured = {}

    def fake_transport(url, payload, headers, timeout):
        captured.update(headers=headers)
        return json.dumps({"choices": [{"message": {"content": "ok"}}]})

    request_suggestion("prompt", transport=fake_transport)
    assert "Authorization" not in captured["headers"]


@pytest.mark.parametrize(
    "response",
    [
        "not json",
        "[]",
        "{}",
        '{"choices": []}',
        '{"choices": [{"message": {}}]}',
        '{"choices": [{"message": {"content": "   "}}]}',
    ],
)
def test_request_suggestion_rejects_bad_responses(response):
    def fake_transport(url, payload, headers, timeout):
        return response

    with pytest.raises(SuggestError):
        request_suggestion("prompt", transport=fake_transport)


def test_request_suggestion_wraps_transport_errors():
    def broken_transport(url, payload, headers, timeout):
        raise RuntimeError("boom")

    with pytest.raises(SuggestError, match="request failed"):
        request_suggestion("prompt", transport=broken_transport)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"base_url": ""},
        {"base_url": "   "},
        {"model": ""},
        {"timeout": 0},
    ],
)
def test_request_suggestion_validates_options(kwargs):
    with pytest.raises(SuggestError):
        request_suggestion("prompt", transport=lambda *args: "{}", **kwargs)
