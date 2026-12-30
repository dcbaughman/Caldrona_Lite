"""Persistent music and sound-effect volume preferences."""
from __future__ import annotations

from contextlib import suppress
from dataclasses import dataclass
import json
import math
from pathlib import Path
import tempfile


@dataclass(frozen=True)
class AudioSettings:
    music: float = 1.0
    effects: float = 1.0

    def __post_init__(self) -> None:
        for value in (self.music, self.effects):
            if (isinstance(value, bool) or not isinstance(value, (int, float))
                    or not 0 <= value <= 1 or not math.isfinite(value)):
                raise ValueError("Audio volumes must be between 0 and 1")


def load_audio_settings(path: Path) -> AudioSettings:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return AudioSettings()
        return AudioSettings(data["music"], data["effects"])
    except (OSError, ValueError, KeyError, TypeError):
        return AudioSettings()


def save_audio_settings(path: Path, settings: AudioSettings) -> None:
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=f".{path.stem}-", suffix=".tmp", delete=False) as stream:
            temporary_path = Path(stream.name)
            json.dump({"music": settings.music, "effects": settings.effects}, stream, indent=2)
            stream.write("\n")
        temporary_path.replace(path)
    except OSError:
        if temporary_path is not None:
            with suppress(OSError):
                temporary_path.unlink(missing_ok=True)
        raise