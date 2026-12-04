"""Data models and JSON loading for setlists."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Union

from .music import InvalidKey, Key, parse_key

_DIGITS_RE = re.compile(r"^\d+$")
_SONG_FIELDS = {"title", "duration", "key", "energy", "notes"}
_SETLIST_FIELDS = {"name", "songs", "transition_seconds"}


class SetlistError(ValueError):
    """Raised when setlist data is missing or malformed."""


def parse_duration(
    value: Any,
    *,
    allow_zero: bool = False,
    field_name: str = "duration",
) -> int:
    """Convert seconds or a clock string (``4:05`` / ``1:02:03``) to seconds."""

    if isinstance(value, bool):
        raise SetlistError(f"{field_name} must be seconds or a clock string")

    seconds: int
    if isinstance(value, int):
        seconds = value
    elif isinstance(value, float):
        if not value.is_integer():
            raise SetlistError(f"{field_name} must be a whole number of seconds")
        seconds = int(value)
    elif isinstance(value, str):
        text = value.strip()
        if _DIGITS_RE.match(text):
            seconds = int(text)
        else:
            parts = text.split(":")
            if len(parts) == 2:
                minutes, secs = parts
                if not (_DIGITS_RE.match(minutes) and _DIGITS_RE.match(secs)):
                    raise SetlistError(f"invalid {field_name} {value!r}; use m:ss")
                seconds = int(minutes) * 60 + int(secs)
                if int(secs) >= 60:
                    raise SetlistError(f"invalid {field_name} {value!r}; seconds must be under 60")
            elif len(parts) == 3:
                hours, minutes, secs = parts
                if not all(_DIGITS_RE.match(part) for part in parts):
                    raise SetlistError(f"invalid {field_name} {value!r}; use h:mm:ss")
                seconds = int(hours) * 3600 + int(minutes) * 60 + int(secs)
                if int(minutes) >= 60 or int(secs) >= 60:
                    raise SetlistError(
                        f"invalid {field_name} {value!r}; minutes and seconds must be under 60"
                    )
            else:
                raise SetlistError(
                    f"invalid {field_name} {value!r}; use seconds, m:ss, or h:mm:ss"
                )
    else:
        raise SetlistError(f"{field_name} must be seconds or a clock string")

    if seconds < 0:
        raise SetlistError(f"{field_name} cannot be negative")
    if seconds == 0 and not allow_zero:
        raise SetlistError(f"{field_name} must be greater than zero")
    return seconds


def parse_energy(value: Any, *, field_name: str = "energy") -> int:
    """Validate an energy rating from 1 (ballad) to 5 (peak)."""

    if isinstance(value, bool):
        raise SetlistError(f"{field_name} must be a whole number from 1 to 5")
    if isinstance(value, int):
        energy = value
    elif isinstance(value, str) and _DIGITS_RE.match(value.strip()):
        energy = int(value.strip())
    else:
        raise SetlistError(f"{field_name} must be a whole number from 1 to 5")
    if not 1 <= energy <= 5:
        raise SetlistError(f"{field_name} must be from 1 to 5, got {energy}")
    return energy


def _unknown_fields(data: dict, allowed: set, label: str) -> None:
    extra = sorted(set(data) - allowed)
    if extra:
        joined = ", ".join(extra)
        raise SetlistError(f"unknown {label} field(s): {joined}")


@dataclass
class Song:
    """One song in a setlist."""

    title: str
    duration: int
    key: Union[Key, str]
    energy: int
    notes: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.title, str) or not self.title.strip():
            raise SetlistError("song title must be a non-empty string")
        object.__setattr__(self, "title", self.title.strip())
        object.__setattr__(self, "duration", parse_duration(self.duration, field_name="song duration"))

        if isinstance(self.key, str):
            try:
                key = parse_key(self.key)
            except InvalidKey as exc:
                raise SetlistError(f"song {self.title!r}: {exc}") from exc
            object.__setattr__(self, "key", key)
        elif not isinstance(self.key, Key):
            raise SetlistError(f"song {self.title!r}: key must be a key name or Key")

        object.__setattr__(self, "energy", parse_energy(self.energy))

        if self.notes is None:
            object.__setattr__(self, "notes", "")
        elif not isinstance(self.notes, str):
            raise SetlistError(f"song {self.title!r}: notes must be a string")
        else:
            object.__setattr__(self, "notes", self.notes.strip())


@dataclass
class Setlist:
    """A named, ordered list of songs plus the gap between songs."""

    name: str
    songs: list
    transition_seconds: int = 20

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise SetlistError("setlist name must be a non-empty string")
        object.__setattr__(self, "name", self.name.strip())

        if not isinstance(self.songs, (list, tuple)) or not self.songs:
            raise SetlistError("setlist must contain at least one song")
        for index, song in enumerate(self.songs, start=1):
            if not isinstance(song, Song):
                raise SetlistError(f"song {index} must be a Song")
        object.__setattr__(self, "songs", list(self.songs))

        object.__setattr__(
            self,
            "transition_seconds",
            parse_duration(
                self.transition_seconds,
                allow_zero=True,
                field_name="transition_seconds",
            ),
        )

    @classmethod
    def from_dict(cls, data: Any) -> "Setlist":
        """Build a setlist from already-decoded JSON data."""

        if not isinstance(data, dict):
            raise SetlistError("setlist JSON must be an object")
        _unknown_fields(data, _SETLIST_FIELDS, "setlist")

        if "name" not in data:
            raise SetlistError("setlist is missing required field 'name'")
        if "songs" not in data:
            raise SetlistError("setlist is missing required field 'songs'")
        raw_songs = data["songs"]
        if not isinstance(raw_songs, list):
            raise SetlistError("'songs' must be a list")

        songs = []
        for index, raw_song in enumerate(raw_songs, start=1):
            if not isinstance(raw_song, dict):
                raise SetlistError(f"song {index} must be an object")
            _unknown_fields(raw_song, _SONG_FIELDS, f"song {index}")
            for required in ("title", "duration", "key", "energy"):
                if required not in raw_song:
                    raise SetlistError(f"song {index} is missing required field {required!r}")
            try:
                songs.append(
                    Song(
                        title=raw_song["title"],
                        duration=raw_song["duration"],
                        key=raw_song["key"],
                        energy=raw_song["energy"],
                        notes=raw_song.get("notes", ""),
                    )
                )
            except SetlistError as exc:
                raise SetlistError(f"song {index}: {exc}") from exc

        return cls(
            name=data["name"],
            songs=songs,
            transition_seconds=data.get("transition_seconds", 20),
        )


def load_setlist(path: Union[str, Path]) -> Setlist:
    """Read and validate a setlist JSON file."""

    file_path = Path(path)
    try:
        text = file_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SetlistError(f"setlist file not found: {file_path}") from exc
    except UnicodeDecodeError as exc:
        raise SetlistError(f"{file_path} is not valid UTF-8: {exc}") from exc
    except OSError as exc:
        raise SetlistError(f"could not read {file_path}: {exc}") from exc

    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise SetlistError(
            f"invalid JSON in {file_path} at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc

    return Setlist.from_dict(data)
