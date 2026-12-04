import json

import pytest

from setlist_pacing.models import (
    Setlist,
    SetlistError,
    Song,
    load_setlist,
    parse_duration,
    parse_energy,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (245, 245),
        ("4:05", 245),
        ("1:02:03", 3723),
        ("245", 245),
        (245.0, 245),
    ],
)
def test_parse_duration_accepts_seconds_and_clock_strings(value, expected):
    assert parse_duration(value) == expected


def test_parse_duration_can_allow_zero_for_transitions():
    assert parse_duration(0, allow_zero=True) == 0
    assert parse_duration("0:00", allow_zero=True) == 0
    with pytest.raises(SetlistError):
        parse_duration(0)


@pytest.mark.parametrize(
    "value",
    [-1, True, 1.5, "4:75", "1:75:00", "abc", None, "1:2:3:4"],
)
def test_parse_duration_rejects_invalid_values(value):
    with pytest.raises(SetlistError):
        parse_duration(value)


@pytest.mark.parametrize("value", [1, 5, "3"])
def test_parse_energy_accepts_one_through_five(value):
    assert 1 <= parse_energy(value) <= 5


@pytest.mark.parametrize("value", [0, 6, True, 2.5, "x", None])
def test_parse_energy_rejects_invalid_values(value):
    with pytest.raises(SetlistError):
        parse_energy(value)


def test_song_normalizes_fields():
    song = Song(title="  Valerie  ", duration="3:55", key="Eb", energy="5", notes="  big chorus  ")
    assert song.title == "Valerie"
    assert song.duration == 235
    assert str(song.key) == "Eb"
    assert song.energy == 5
    assert song.notes == "big chorus"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"title": "", "duration": 200, "key": "C", "energy": 3},
        {"title": "Bad Key", "duration": 200, "key": "H", "energy": 3},
        {"title": "Bad Energy", "duration": 200, "key": "C", "energy": 9},
        {"title": "Bad Duration", "duration": 0, "key": "C", "energy": 3},
    ],
)
def test_song_rejects_invalid_fields(kwargs):
    with pytest.raises(SetlistError):
        Song(**kwargs)


def test_setlist_from_dict_uses_default_transition():
    setlist = Setlist.from_dict(
        {
            "name": "Test Set",
            "songs": [
                {"title": "One", "duration": 200, "key": "C", "energy": 3},
                {"title": "Two", "duration": 210, "key": "G", "energy": 4},
            ],
        }
    )
    assert setlist.name == "Test Set"
    assert setlist.transition_seconds == 20
    assert len(setlist.songs) == 2
    assert str(setlist.songs[0].key) == "C"


@pytest.mark.parametrize(
    "data",
    [
        [],
        {},
        {"name": "No Songs"},
        {"name": "Bad Songs", "songs": "nope"},
        {"name": "Empty", "songs": []},
        {
            "name": "Unknown Top",
            "bpm": 120,
            "songs": [{"title": "One", "duration": 200, "key": "C", "energy": 3}],
        },
        {
            "name": "Unknown Song",
            "songs": [
                {"title": "One", "duration": 200, "key": "C", "energy": 3, "tempo": 120}
            ],
        },
        {
            "name": "Missing Field",
            "songs": [{"title": "One", "duration": 200, "key": "C"}],
        },
        {
            "name": "Bad Song",
            "songs": [{"title": "One", "duration": 200, "key": "H", "energy": 3}],
        },
    ],
)
def test_setlist_from_dict_rejects_malformed_data(data):
    with pytest.raises(SetlistError):
        Setlist.from_dict(data)


def test_load_setlist_reads_valid_json(tmp_path):
    path = tmp_path / "set.json"
    path.write_text(
        json.dumps(
            {
                "name": "Loaded",
                "transition_seconds": 30,
                "songs": [
                    {"title": "One", "duration": "3:20", "key": "Am", "energy": 2}
                ],
            }
        ),
        encoding="utf-8",
    )
    setlist = load_setlist(path)
    assert setlist.name == "Loaded"
    assert setlist.transition_seconds == 30
    assert setlist.songs[0].duration == 200


def test_load_setlist_reports_missing_file(tmp_path):
    with pytest.raises(SetlistError, match="not found"):
        load_setlist(tmp_path / "missing.json")


def test_load_setlist_reports_invalid_json(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(SetlistError, match="invalid JSON"):
        load_setlist(path)


def test_load_setlist_reports_non_utf8_file(tmp_path):
    path = tmp_path / "latin1.json"
    path.write_bytes(b'{"name": "Caf\xe9", "songs": []}')
    with pytest.raises(SetlistError, match="not valid UTF-8"):
        load_setlist(path)
