import json

from setlist_pacing.export import to_json, to_markdown
from setlist_pacing.models import Setlist, Song


def make_setlist():
    return Setlist(
        name="Export Test",
        transition_seconds=20,
        songs=[
            Song(
                title="Rock | Roll",
                duration=200,
                key="C",
                energy=2,
                notes="line one\nline two",
            ),
            Song(title="Tritone", duration=180, key="F#", energy=2),
        ],
    )


def test_markdown_export_contains_table_totals_and_warnings():
    output = to_markdown(make_setlist())
    assert "# Export Test" in output
    assert "**Songs:** 2" in output
    assert "**Music:** 6:20" in output
    assert "**Transitions:** 0:20" in output
    assert "**Estimated set length:** 6:40" in output
    assert "| # | Song | Key | Energy | Duration | Notes |" in output
    assert "Rock \\| Roll" in output
    assert "line one line two" in output
    assert "## Pacing warnings" in output
    assert "tritone (6 semitones)" in output
    assert "Back-to-back ballads" in output


def test_markdown_export_handles_no_warnings():
    setlist = Setlist(
        name="Clean Set",
        songs=[
            Song(title="One", duration=200, key="C", energy=4),
            Song(title="Two", duration=210, key="G", energy=5),
        ],
    )
    output = to_markdown(setlist)
    assert "No pacing warnings" in output


def test_json_export_round_trips_structured_data():
    output = to_json(make_setlist())
    payload = json.loads(output)
    assert payload["name"] == "Export Test"
    assert payload["song_count"] == 2
    assert payload["music_seconds"] == 380
    assert payload["transition_seconds_between_songs"] == 20
    assert payload["transition_total_seconds"] == 20
    assert payload["total_seconds"] == 400
    assert payload["estimated_length"] == "6:40"
    assert payload["songs"][0] == {
        "position": 1,
        "title": "Rock | Roll",
        "key": "C",
        "energy": 2,
        "duration_seconds": 200,
        "duration": "3:20",
        "notes": "line one\nline two",
    }
    assert payload["warnings"][0]["kind"] == "key-jump"
    assert payload["warnings"][0]["songs"] == ["Rock | Roll", "Tritone"]
