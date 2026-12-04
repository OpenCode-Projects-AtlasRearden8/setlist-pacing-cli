import pytest

from setlist_pacing.music import (
    InvalidKey,
    describe_interval,
    is_awkward_key_jump,
    parse_key,
    semitone_distance,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("C", "C"),
        ("c", "C"),
        ("F#m", "F#m"),
        ("Bbm", "Bbm"),
        ("A minor", "Am"),
        ("D MIN", "Dm"),
        ("E major", "E"),
        ("  G  ", "G"),
    ],
)
def test_parse_key_accepts_common_forms(value, expected):
    assert str(parse_key(value)) == expected


@pytest.mark.parametrize("value", ["", "H", "C##", "C7", "Cmaj7", "minor", None, 3])
def test_parse_key_rejects_invalid_forms(value):
    with pytest.raises(InvalidKey):
        parse_key(value)


def test_parse_key_handles_enharmonic_tonics():
    assert parse_key("C#").pitch_class == parse_key("Db").pitch_class
    assert parse_key("F#").pitch_class == parse_key("Gb").pitch_class


@pytest.mark.parametrize(
    ("first", "second", "expected"),
    [
        ("C", "C", 0),
        ("C", "Db", 1),
        ("C", "D", 2),
        ("C", "Eb", 3),
        ("C", "E", 4),
        ("C", "F", 5),
        ("C", "F#", 6),
        ("C", "G", 5),
        ("C", "B", 1),
        ("C#", "Db", 0),
    ],
)
def test_semitone_distance(first, second, expected):
    assert semitone_distance(parse_key(first), parse_key(second)) == expected


def test_is_awkward_key_jump_flags_minor_second_and_tritone():
    assert is_awkward_key_jump(parse_key("C"), parse_key("B"))
    assert is_awkward_key_jump(parse_key("C"), parse_key("F#"))
    assert not is_awkward_key_jump(parse_key("C"), parse_key("G"))
    assert not is_awkward_key_jump(parse_key("C"), parse_key("D"))
    assert not is_awkward_key_jump(parse_key("C"), parse_key("C"))


def test_describe_interval():
    assert describe_interval(1) == "minor second"
    assert describe_interval(6) == "tritone"
    assert describe_interval(5) == "perfect fourth"
    assert describe_interval(9) == "9 semitones"
