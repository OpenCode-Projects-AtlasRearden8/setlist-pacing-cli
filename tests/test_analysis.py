import pytest

from setlist_pacing.analysis import analyze, format_duration
from setlist_pacing.models import Setlist, Song


def make_setlist(keys, energies, durations=None, gap=20, name="Test Set"):
    if durations is None:
        durations = [200] * len(keys)
    songs = [
        Song(title=f"Song {index + 1}", duration=duration, key=key, energy=energy)
        for index, (key, energy, duration) in enumerate(zip(keys, energies, durations))
    ]
    return Setlist(name=name, songs=songs, transition_seconds=gap)


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [(0, "0:00"), (5, "0:05"), (65, "1:05"), (3600, "1:00:00"), (3723, "1:02:03")],
)
def test_format_duration(seconds, expected):
    assert format_duration(seconds) == expected


def test_format_duration_rejects_bad_input():
    with pytest.raises(ValueError):
        format_duration(-1)
    with pytest.raises(TypeError):
        format_duration(1.5)


def test_analyze_estimates_music_and_transition_time():
    setlist = make_setlist(["C", "G"], [4, 5], durations=[200, 180], gap=30)
    report = analyze(setlist)
    assert report.song_count == 2
    assert report.music_seconds == 380
    assert report.transition_total_seconds == 30
    assert report.total_seconds == 410
    assert report.estimated_length == "6:50"
    assert report.warnings == ()


def test_single_song_has_no_transition_time():
    setlist = make_setlist(["C"], [3], durations=[200], gap=60)
    report = analyze(setlist)
    assert report.transition_total_seconds == 0
    assert report.total_seconds == 200


def test_analyze_flags_awkward_key_jump():
    setlist = make_setlist(["C", "B"], [4, 5])
    report = analyze(setlist)
    assert len(report.warnings) == 1
    warning = report.warnings[0]
    assert warning.kind == "key-jump"
    assert warning.position == 1
    assert warning.songs == ("Song 1", "Song 2")
    assert "minor second (1 semitone)" in warning.message


def test_analyze_flags_tritone_key_jump():
    setlist = make_setlist(["C", "F#"], [4, 5])
    report = analyze(setlist)
    assert len(report.warnings) == 1
    assert "tritone (6 semitones)" in report.warnings[0].message


def test_analyze_flags_back_to_back_ballads_as_one_run():
    setlist = make_setlist(["C", "G", "D"], [2, 1, 2])
    report = analyze(setlist)
    assert len(report.warnings) == 1
    warning = report.warnings[0]
    assert warning.kind == "ballad-run"
    assert warning.position == 1
    assert warning.songs == ("Song 1", "Song 2", "Song 3")
    assert "Back-to-back ballads" in warning.message


def test_non_adjacent_ballads_are_not_flagged():
    setlist = make_setlist(["C", "G", "D"], [2, 3, 2])
    report = analyze(setlist)
    assert report.warnings == ()


def test_warnings_are_sorted_by_position():
    setlist = make_setlist(["C", "B", "G", "D", "C"], [4, 5, 2, 1, 3])
    report = analyze(setlist)
    positions = [warning.position for warning in report.warnings]
    assert positions == sorted(positions)
    assert [warning.kind for warning in report.warnings] == [
        "key-jump",
        "ballad-run",
    ]


def test_analysis_to_dict():
    setlist = make_setlist(["C", "B"], [4, 5])
    report = analyze(setlist)
    payload = report.to_dict()
    assert payload["name"] == "Test Set"
    assert payload["song_count"] == 2
    assert payload["estimated_length"] == "7:00"
    assert payload["warnings"][0]["kind"] == "key-jump"
