"""Markdown and JSON setlist exports."""

from __future__ import annotations

import json
from typing import Optional

from .analysis import SetlistAnalysis, analyze, format_duration
from .models import Setlist


def _escape_markdown(value: str) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ").strip()


def to_markdown(setlist: Setlist, analysis: Optional[SetlistAnalysis] = None) -> str:
    """Render a printable Markdown setlist with timing and warnings."""

    report = analysis or analyze(setlist)
    lines = [
        f"# {setlist.name}",
        "",
        (
            f"**Songs:** {report.song_count} · "
            f"**Music:** {format_duration(report.music_seconds)} · "
            f"**Transitions:** {format_duration(report.transition_total_seconds)} · "
            f"**Estimated set length:** {report.estimated_length}"
        ),
        "",
        "| # | Song | Key | Energy | Duration | Notes |",
        "|---|------|-----|--------|----------|-------|",
    ]

    for position, song in enumerate(report.songs, start=1):
        lines.append(
            "| {position} | {title} | {key} | {energy}/5 | {duration} | {notes} |".format(
                position=position,
                title=_escape_markdown(song.title),
                key=_escape_markdown(str(song.key)),
                energy=song.energy,
                duration=format_duration(song.duration),
                notes=_escape_markdown(song.notes),
            )
        )

    lines.extend(["", "## Pacing warnings", ""])
    if report.warnings:
        for warning in report.warnings:
            lines.append(f"- {warning.message}")
    else:
        lines.append("No pacing warnings. Key flow and ballad spacing look clean.")
    lines.append("")
    return "\n".join(lines)


def to_json(setlist: Setlist, analysis: Optional[SetlistAnalysis] = None) -> str:
    """Render a machine-readable setlist export."""

    report = analysis or analyze(setlist)
    payload = {
        "name": setlist.name,
        "song_count": report.song_count,
        "music_seconds": report.music_seconds,
        "transition_seconds_between_songs": setlist.transition_seconds,
        "transition_total_seconds": report.transition_total_seconds,
        "total_seconds": report.total_seconds,
        "estimated_length": report.estimated_length,
        "songs": [
            {
                "position": position,
                "title": song.title,
                "key": str(song.key),
                "energy": song.energy,
                "duration_seconds": song.duration,
                "duration": format_duration(song.duration),
                "notes": song.notes,
            }
            for position, song in enumerate(report.songs, start=1)
        ],
        "warnings": [warning.to_dict() for warning in report.warnings],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
