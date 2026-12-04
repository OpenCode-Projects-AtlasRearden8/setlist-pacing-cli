"""Musical key parsing and simple key-jump analysis."""

from __future__ import annotations

import re
from dataclasses import dataclass

_NOTE_PITCH = {
    "C": 0,
    "D": 2,
    "E": 4,
    "F": 5,
    "G": 7,
    "A": 9,
    "B": 11,
}

_KEY_RE = re.compile(
    r"^\s*([A-Ga-g])([#b]?)\s*(m|min|minor|maj|major)?\s*$", re.IGNORECASE
)

_INTERVAL_NAMES = {
    0: "same tonic",
    1: "minor second",
    2: "major second",
    3: "minor third",
    4: "major third",
    5: "perfect fourth",
    6: "tritone",
}


class InvalidKey(ValueError):
    """Raised when a key name cannot be parsed."""


@dataclass(frozen=True)
class Key:
    """A musical key with a tonic and a major/minor mode."""

    root: str
    minor: bool
    pitch_class: int

    def __str__(self) -> str:
        return f"{self.root}{'m' if self.minor else ''}"

    @property
    def mode(self) -> str:
        return "minor" if self.minor else "major"


def parse_key(value: str) -> Key:
    """Parse key names such as ``C``, ``F#m``, ``Bb``, or ``A minor``.

    A trailing ``m``, ``min``, or ``minor`` means minor; anything else is
    treated as major. Only one accidental (``#`` or ``b``) is accepted.
    """

    if not isinstance(value, str):
        raise InvalidKey(f"key must be a string, got {type(value).__name__}")

    match = _KEY_RE.match(value)
    if not match:
        raise InvalidKey(
            f"invalid key {value!r}; use names like C, F#m, Bb, or A minor"
        )

    letter, accidental, quality = match.groups()
    letter = letter.upper()
    offset = 1 if accidental == "#" else -1 if accidental == "b" else 0
    pitch_class = (_NOTE_PITCH[letter] + offset) % 12
    minor = bool(quality and quality.lower() in {"m", "min", "minor"})
    return Key(root=f"{letter}{accidental or ''}", minor=minor, pitch_class=pitch_class)


def semitone_distance(first: Key, second: Key) -> int:
    """Return the shortest distance between two tonics, from 0 to 6."""

    raw = abs(first.pitch_class - second.pitch_class)
    return min(raw, 12 - raw)


def describe_interval(distance: int) -> str:
    """Return a friendly name for a semitone distance."""

    return _INTERVAL_NAMES.get(distance, f"{distance} semitones")


def is_awkward_key_jump(first: Key, second: Key) -> bool:
    """Flag the two most jarring tonic moves: a minor second or a tritone."""

    return semitone_distance(first, second) in {1, 6}
