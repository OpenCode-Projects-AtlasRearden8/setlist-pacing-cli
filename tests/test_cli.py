import json
import os
import subprocess
import sys
from pathlib import Path

from setlist_pacing import cli
from setlist_pacing.suggest import SuggestError

SRC = Path(__file__).resolve().parents[1] / "src"


def write_setlist(tmp_path, name="CLI Set"):
    path = tmp_path / "setlist.json"
    path.write_text(
        json.dumps(
            {
                "name": name,
                "transition_seconds": 20,
                "songs": [
                    {"title": "One", "duration": "3:20", "key": "C", "energy": 4},
                    {"title": "Two", "duration": "3:00", "key": "G", "energy": 5},
                ],
            }
        ),
        encoding="utf-8",
    )
    return path


def test_analyze_prints_estimate_and_clean_bill(tmp_path, capsys):
    path = write_setlist(tmp_path)
    assert cli.main(["analyze", str(path)]) == 0
    output = capsys.readouterr().out
    assert "Setlist: CLI Set" in output
    assert "Music: 6:20" in output
    assert "Transitions: 0:20 (20s between songs)" in output
    assert "Estimated set length: 6:40" in output
    assert "Pacing warnings: none" in output


def test_analyze_prints_warnings(tmp_path, capsys):
    path = tmp_path / "warn.json"
    path.write_text(
        json.dumps(
            {
                "name": "Warn Set",
                "songs": [
                    {"title": "One", "duration": 200, "key": "C", "energy": 2},
                    {"title": "Two", "duration": 200, "key": "B", "energy": 2},
                ],
            }
        ),
        encoding="utf-8",
    )
    assert cli.main(["analyze", str(path)]) == 0
    output = capsys.readouterr().out
    assert "Pacing warnings (2):" in output
    assert "Awkward key jump" in output
    assert "Back-to-back ballads" in output


def test_export_markdown_to_stdout(tmp_path, capsys):
    path = write_setlist(tmp_path)
    assert cli.main(["export", str(path)]) == 0
    output = capsys.readouterr().out
    assert "# CLI Set" in output
    assert "| 1 | One | C | 4/5 | 3:20 |" in output


def test_export_json_to_file(tmp_path, capsys):
    path = write_setlist(tmp_path)
    output_path = tmp_path / "setlist.json.out"
    assert cli.main(["export", str(path), "--format", "json", "-o", str(output_path)]) == 0
    assert f"Wrote {output_path}" in capsys.readouterr().out
    payload = json.loads(output_path.read_text(encoding="utf-8"))
    assert payload["name"] == "CLI Set"
    assert payload["song_count"] == 2
    assert payload["estimated_length"] == "6:40"


def test_export_reports_unwritable_output(tmp_path, capsys):
    path = write_setlist(tmp_path)
    output_path = tmp_path / "missing-dir" / "setlist.md"
    assert cli.main(["export", str(path), "-o", str(output_path)]) == 1
    assert "could not write" in capsys.readouterr().err


def test_missing_setlist_reports_error(tmp_path, capsys):
    assert cli.main(["analyze", str(tmp_path / "nope.json")]) == 1
    assert "not found" in capsys.readouterr().err


def test_suggest_print_prompt_does_not_call_endpoint(tmp_path, capsys):
    path = write_setlist(tmp_path)
    assert cli.main(["suggest", str(path), "--print-prompt"]) == 0
    output = capsys.readouterr().out
    assert "Setlist: CLI Set" in output
    assert "1. One | key C | energy 4/5 | 3:20" in output


def test_suggest_reports_endpoint_failure(tmp_path, capsys, monkeypatch):
    path = write_setlist(tmp_path)

    def boom(*args, **kwargs):
        raise SuggestError("no endpoint here")

    monkeypatch.setattr(cli, "request_suggestion", boom)
    assert cli.main(["suggest", str(path)]) == 1
    assert "no endpoint here" in capsys.readouterr().err


def test_module_entrypoint_runs():
    env = dict(os.environ)
    env["PYTHONPATH"] = str(SRC)
    result = subprocess.run(
        [sys.executable, "-m", "setlist_pacing", "--version"],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert result.returncode == 0
    assert "setlist-pacing 0.1.0" in result.stdout
