"""Optional OpenAI-compatible transition suggestions (Ollama by default)."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, Callable, Dict, Optional

from .analysis import SetlistAnalysis, analyze, format_duration
from .models import Setlist

DEFAULT_BASE_URL = "http://localhost:11434/v1"
DEFAULT_MODEL = "llama3.2"
DEFAULT_TIMEOUT = 60.0

SYSTEM_PROMPT = (
    "You are a pragmatic live-music setlist planner for cover bands. "
    "Suggest short, practical transitions or resequencing moves. "
    "Respect the supplied keys, energies, and timings. "
    "Do not invent songs outside the list unless clearly labeled as an option. "
    "Answer as a concise numbered list with a one-line reason for each idea."
)

Transport = Callable[[str, Dict[str, Any], Dict[str, str], float], str]


class SuggestError(RuntimeError):
    """Raised when the optional suggestion endpoint fails."""


def build_prompt(setlist: Setlist, analysis: Optional[SetlistAnalysis] = None) -> str:
    """Build the user prompt sent to the suggestion model."""

    report = analysis or analyze(setlist)
    lines = [
        f"Setlist: {setlist.name}",
        f"Songs: {report.song_count}",
        f"Music time: {format_duration(report.music_seconds)}",
        (
            f"Estimated set length: {report.estimated_length} "
            f"({setlist.transition_seconds}s between songs)"
        ),
        "",
        "Order:",
    ]
    for position, song in enumerate(report.songs, start=1):
        line = (
            f"{position}. {song.title} | key {song.key} | energy {song.energy}/5 | "
            f"{format_duration(song.duration)}"
        )
        if song.notes:
            line += f" | notes: {song.notes}"
        lines.append(line)

    lines.extend(["", "Pacing warnings:"])
    if report.warnings:
        lines.extend(f"- {warning.message}" for warning in report.warnings)
    else:
        lines.append("- None.")

    lines.extend(
        [
            "",
            (
                "Give 3 to 5 specific suggestions to improve flow. "
                "Mention which songs to reorder or which transition to talk over, "
                "and keep the total set length close to the current estimate."
            ),
        ]
    )
    return "\n".join(lines)


def _urllib_transport(
    url: str,
    payload: Dict[str, Any],
    headers: Dict[str, str],
    timeout: float,
) -> str:
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        raise SuggestError(f"endpoint returned HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise SuggestError(f"could not reach {url}: {exc.reason}") from exc
    except OSError as exc:
        raise SuggestError(f"could not reach {url}: {exc}") from exc


def request_suggestion(
    prompt: str,
    *,
    base_url: str = DEFAULT_BASE_URL,
    model: str = DEFAULT_MODEL,
    api_key: Optional[str] = None,
    timeout: float = DEFAULT_TIMEOUT,
    transport: Optional[Transport] = None,
) -> str:
    """Call an OpenAI-compatible chat endpoint and return the reply text."""

    if not base_url or not base_url.strip():
        raise SuggestError("base URL cannot be empty")
    if not model or not model.strip():
        raise SuggestError("model cannot be empty")
    if timeout <= 0:
        raise SuggestError("timeout must be greater than zero")

    url = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.4,
        "stream": False,
    }
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    sender = transport or _urllib_transport
    try:
        raw = sender(url, payload, headers, timeout)
    except SuggestError:
        raise
    except Exception as exc:  # pragma: no cover - defensive around custom transports
        raise SuggestError(f"request failed: {exc}") from exc

    try:
        data = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        raise SuggestError("endpoint returned invalid JSON") from exc

    if not isinstance(data, dict):
        raise SuggestError("endpoint returned an unexpected response shape")
    choices = data.get("choices")
    if not isinstance(choices, list) or not choices:
        raise SuggestError("endpoint response has no choices")
    first = choices[0]
    message = first.get("message") if isinstance(first, dict) else None
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str) or not content.strip():
        raise SuggestError("endpoint response has no message content")
    return content.strip()
