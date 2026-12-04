"""Set length estimation and pacing warnings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple, cast

from .models import Setlist, Song
from .music import Key, describe_interval, is_awkward_key_jump, semitone_distance

BALLAD_MAX_ENERGY = 2


@dataclass(frozen=True)
class Warning:
    """A pacing issue worth showing the band before the gig."""

    kind: str
    message: str
    songs: Tuple[str, ...]
    position: int

    def to_dict(self) -> dict:
        return {
            "kind": self.kind,
            "message": self.message,
            "songs": list(self.songs),
            "position": self.position,
        }


@dataclass(frozen=True)
class SetlistAnalysis:
    """Estimated timing plus pacing warnings for one setlist."""

    name: str
    songs: Tuple[Song, ...]
    music_seconds: int
    transition_total_seconds: int
    total_seconds: int
    warnings: Tuple[Warning, ...]

    @property
    def song_count(self) -> int:
        return len(self.songs)

    @property
    def estimated_length(self) -> str:
        return format_duration(self.total_seconds)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "song_count": self.song_count,
            "music_seconds": self.music_seconds,
            "transition_total_seconds": self.transition_total_seconds,
            "total_seconds": self.total_seconds,
            "estimated_length": self.estimated_length,
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


def format_duration(seconds: int) -> str:
    """Format seconds as ``m:ss`` or ``h:mm:ss``."""

    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise TypeError("seconds must be an integer")
    if seconds < 0:
        raise ValueError("seconds cannot be negative")
    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def _key_jump_warnings(songs: Tuple[Song, ...]) -> list:
    warnings: list[Warning] = []
    for index in range(len(songs) - 1):
        first = songs[index]
        second = songs[index + 1]
        first_key = cast(Key, first.key)
        second_key = cast(Key, second.key)
        if not is_awkward_key_jump(first_key, second_key):
            continue
        distance = semitone_distance(first_key, second_key)
        warnings.append(
            Warning(
                kind="key-jump",
                message=(
                    f"Awkward key jump: '{first.title}' ({first.key}) to "
                    f"'{second.title}' ({second.key}) is a "
                    f"{describe_interval(distance)} ({distance} semitone"
                    f"{'' if distance == 1 else 's'})."
                ),
                songs=(first.title, second.title),
                position=index + 1,
            )
        )
    return warnings


def _ballad_run_warnings(songs: Tuple[Song, ...]) -> list:
    warnings: list[Warning] = []
    run_start = None

    def close_run(end_index: int) -> None:
        if run_start is None:
            return
        run = songs[run_start:end_index]
        if len(run) >= 2:
            titles = ", ".join(f"'{song.title}'" for song in run)
            energies = ", ".join(str(song.energy) for song in run)
            warnings.append(
                Warning(
                    kind="ballad-run",
                    message=(
                        f"Back-to-back ballads: {titles} "
                        f"(energy {energies}). Insert an upbeat song or trim one."
                    ),
                    songs=tuple(song.title for song in run),
                    position=run_start + 1,
                )
            )

    for index, song in enumerate(songs):
        if song.energy <= BALLAD_MAX_ENERGY:
            if run_start is None:
                run_start = index
        else:
            close_run(index)
            run_start = None
    close_run(len(songs))
    return warnings


def analyze(setlist: Setlist) -> SetlistAnalysis:
    """Estimate the set length and collect pacing warnings."""

    songs = tuple(setlist.songs)
    music_seconds = sum(song.duration for song in songs)
    transition_total_seconds = setlist.transition_seconds * max(0, len(songs) - 1)
    warnings = _key_jump_warnings(songs) + _ballad_run_warnings(songs)
    warnings.sort(key=lambda warning: warning.position)

    return SetlistAnalysis(
        name=setlist.name,
        songs=songs,
        music_seconds=music_seconds,
        transition_total_seconds=transition_total_seconds,
        total_seconds=music_seconds + transition_total_seconds,
        warnings=tuple(warnings),
    )
