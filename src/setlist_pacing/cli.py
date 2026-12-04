"""Command-line interface for setlist pacing."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Optional, Sequence

from . import __version__
from .analysis import analyze, format_duration
from .export import to_json, to_markdown
from .models import SetlistError, load_setlist
from .suggest import (
    DEFAULT_BASE_URL,
    DEFAULT_MODEL,
    DEFAULT_TIMEOUT,
    SuggestError,
    build_prompt,
    request_suggestion,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="setlist-pacing",
        description=(
            "Estimate set length and catch awkward key jumps or back-to-back ballads. "
            "Local-first, no account required."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze_parser = subparsers.add_parser(
        "analyze",
        help="estimate set length and print pacing warnings",
    )
    analyze_parser.add_argument("setlist", type=Path, help="path to a setlist JSON file")
    analyze_parser.set_defaults(handler=_handle_analyze)

    export_parser = subparsers.add_parser(
        "export",
        help="export the setlist as Markdown or JSON",
    )
    export_parser.add_argument("setlist", type=Path, help="path to a setlist JSON file")
    export_parser.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="output format (default: markdown)",
    )
    export_parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="write to this file instead of stdout",
    )
    export_parser.set_defaults(handler=_handle_export)

    suggest_parser = subparsers.add_parser(
        "suggest",
        help="ask a local OpenAI-compatible endpoint for transition ideas",
    )
    suggest_parser.add_argument("setlist", type=Path, help="path to a setlist JSON file")
    suggest_parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        help=f"OpenAI-compatible base URL (default: {DEFAULT_BASE_URL})",
    )
    suggest_parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"model name (default: {DEFAULT_MODEL})",
    )
    suggest_parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT,
        help=f"request timeout in seconds (default: {DEFAULT_TIMEOUT:g})",
    )
    suggest_parser.add_argument(
        "--print-prompt",
        action="store_true",
        help="print the prompt and exit without calling the endpoint",
    )
    suggest_parser.set_defaults(handler=_handle_suggest)

    return parser


def _print_error(message: str) -> None:
    print(f"error: {message}", file=sys.stderr)


def _handle_analyze(args: argparse.Namespace) -> int:
    setlist = load_setlist(args.setlist)
    report = analyze(setlist)

    print(f"Setlist: {report.name}")
    print(f"Songs: {report.song_count}")
    print(f"Music: {format_duration(report.music_seconds)}")
    print(
        f"Transitions: {format_duration(report.transition_total_seconds)} "
        f"({setlist.transition_seconds}s between songs)"
    )
    print(f"Estimated set length: {report.estimated_length}")
    print()
    if report.warnings:
        print(f"Pacing warnings ({len(report.warnings)}):")
        for warning in report.warnings:
            print(f"- {warning.message}")
    else:
        print("Pacing warnings: none. Key flow and ballad spacing look clean.")
    return 0


def _handle_export(args: argparse.Namespace) -> int:
    setlist = load_setlist(args.setlist)
    if args.format == "json":
        output = to_json(setlist)
    else:
        output = to_markdown(setlist)

    if args.output:
        try:
            args.output.write_text(output, encoding="utf-8")
        except OSError as exc:
            _print_error(f"could not write {args.output}: {exc}")
            return 1
        print(f"Wrote {args.output}")
    else:
        print(output, end="")
    return 0


def _handle_suggest(args: argparse.Namespace) -> int:
    setlist = load_setlist(args.setlist)
    prompt = build_prompt(setlist)
    if args.print_prompt:
        print(prompt)
        return 0

    api_key = os.environ.get("OPENAI_API_KEY") or None
    try:
        reply = request_suggestion(
            prompt,
            base_url=args.base_url,
            model=args.model,
            api_key=api_key,
            timeout=args.timeout,
        )
    except SuggestError as exc:
        _print_error(str(exc))
        return 1
    print(reply)
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except SetlistError as exc:
        _print_error(str(exc))
        return 1
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
