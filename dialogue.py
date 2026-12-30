"""Reusable, queued JRPG dialogue panel for the lite game."""
from __future__ import annotations

import math
from random import Random
import textwrap
import tkinter as tk
from collections import deque
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Callable


@dataclass(frozen=True)
class DialogueLine:
    speaker: str
    text: str
    portrait: Path | None = None
    thought: bool = False
    portrait_region: tuple[int, int, int, int] | None = None
    sound: Callable[[], None] | None = None


def portrait_icon(image, factor):
    """Use the matching small artwork when available, retaining the original fallback."""
    source = getattr(image, "portrait_source", None)
    if source is not None and factor > 1:
        side = math.ceil(image.width() / factor)
        variant = source.with_name(f"{source.stem}-{side}.png")
        if variant.is_file():
            return tk.PhotoImage(master=image, file=str(variant))
    return image.subsample(factor)


def on_papyrus(face):
    """Render a letter as umber ink on woven paper. Leave the speaker's live portrait alone."""
    w, h = face.width(), face.height()
    pixels = face.tk.call(face, "data", "-format", "ppm").split(b"\n", 3)[3]
    rng = Random(719)
    warp = [rng.randrange(-4, 5) for _ in range(w)]
    rows = []
    for y in range(h):
        row = []
        weft = rng.randrange(-5, 6)
        for x in range(w):
            i = 3 * (y*w + x)
            r, g, b = pixels[i:i+3]
            # Branto's flat teal backing becomes blank paper.
            value = 226 if min(g, b) > r + 40 else (r*3 + g*5 + b*2)//10
            edge = min(x, y, w-1-x, h-1-y)
            grain = warp[x] + weft + rng.randrange(-5, 6) - max(0, 8-edge)*5
            if y == h*2//3:
                grain -= 16
            elif y == h*2//3 + 1:
                grain += 11
            tone = min(255, max(0, value + grain))
            ink = (66 + tone*3//4, 36 + tone*73//100, 20 + tone*56//100)
            # Turned corner, with a thin shadow under the fold.
            fold = w-1-x + y
            if fold < 14:
                ink = (36, 33, 129)
            elif x >= w-15 and y <= 14:
                ink = (248, 221, 164) if fold == 14 else (209, 166, 105)
            elif x >= w-16 and y <= 16:
                ink = (120, 77, 42)
            row.append("#%02x%02x%02x" % ink)
        rows.append("{" + " ".join(row) + "}")
    paper = tk.PhotoImage(master=face, width=w, height=h)
    paper.put(" ".join(rows))
    return paper


class DialogueBox:
    TAG = "dialogue"

    def __init__(
        self,
        canvas: tk.Canvas,
        root: tk.Tk,
        font: Callable[[int, bool], tuple[str, int, str]],
    ) -> None:
        self.canvas = canvas
        self.root = root
        self.font = font
        self.lines: deque[DialogueLine] = deque()
        self.active = False
        self.player_initiated = False
        self._on_complete = None
        self.on_speaker = None
        self.play_sfx: Callable[[str], None] | None = None
        self._silent_advance = False
        self.portraits: dict[tuple[Path, tuple[int, int, int, int] | None], tk.PhotoImage] = {}
        self.speaker_portraits: dict[str, tuple[Path, tuple[int, int, int, int] | None]] = {}
        self.letter_speakers = set()
        self.letter_faces = {}

    def register_portrait(self, speaker: str, path: Path, region=None, *, letter=False) -> None:
        self.speaker_portraits[speaker.casefold()] = (path, region)
        if letter:
            self.letter_speakers.add(speaker.casefold())
        else:
            self.letter_speakers.discard(speaker.casefold())

    def show(self, lines: list[DialogueLine], on_complete=None) -> None:
        self.clear()
        self._on_complete = on_complete
        for line in lines:
            if line.portrait is None and line.speaker.casefold() in self.speaker_portraits:
                path, region = self.speaker_portraits[line.speaker.casefold()]
                line = replace(line, portrait=path, portrait_region=region)
            # Keep each page to two lines so the text never reaches the
            # lower border, even when later conversations are longer.
            wrapped = textwrap.wrap(line.text, width=42 if line.portrait else 54) or [""]
            for start in range(0, len(wrapped), 2):
                self.lines.append(DialogueLine(
                    line.speaker, "\n".join(wrapped[start:start + 2]),
                    line.portrait, line.thought, line.portrait_region, line.sound if start == 0 else None,
                ))
        self._silent_advance = True
        try:
            self.advance()
        finally:
            self._silent_advance = False

    @property
    def scripted(self) -> bool:
        """Whether something happens once the last page has been read."""
        return self.active and self._on_complete is not None

    def clear(self) -> None:
        self.lines.clear()
        self.player_initiated = False
        self._on_complete = None
        self.active = False
        self.canvas.delete(self.TAG)

    def advance(self) -> None:
        self.canvas.delete(self.TAG)
        if not self.lines:
            self.active = False
            callback,self._on_complete=self._on_complete,None
            if callback is not None:callback()
            return
        self.active = True
        line = self.lines.popleft()
        if line.sound is not None:
            line.sound()
        elif not self._silent_advance and self.play_sfx is not None:
            self.play_sfx("ui-advance")
        if self.on_speaker is not None:
            self.on_speaker(line.speaker)
        self._draw(line)

    def portrait(
        self, path: Path, region: tuple[int, int, int, int] | None
    ) -> tk.PhotoImage | None:
        key = (path, region)
        if key in self.portraits:
            return self.portraits[key]
        try:
            source = tk.PhotoImage(master=self.root, file=str(path))
        except tk.TclError:
            return None
        if region is None:
            side = min(source.width(), source.height())
            left = (source.width() - side) // 2
            top = (source.height() - side) // 2
        else:
            left, top, right, bottom = region
            side = min(right - left, bottom - top)
        image = tk.PhotoImage(master=self.root, width=side, height=side)
        image.tk.call(image, "copy", source, "-from", left, top,
                      left + side, top + side)
        if side > 128:
            image = image.subsample(math.ceil(side / 128))
        elif side < 56:
            image = image.zoom(max(1, 128 // side))
        if region is None:
            image.portrait_source = Path(path)
        self.portraits[key] = image
        return image

    def _frame(self, x1: int, y1: int, x2: int, y2: int) -> None:
        # Layered grey/white border and indigo inset echo the reference UI.
        c = self.canvas
        tag = self.TAG
        c.create_rectangle(x1 + 5, y1 + 5, x2 + 5, y2 + 5,
                           fill="#08080c", outline="", tags=tag)
        c.create_rectangle(x1, y1, x2, y2, fill="#777b82",
                           outline="#8e9298", width=3, tags=tag)
        c.create_rectangle(x1 + 5, y1 + 5, x2 - 5, y2 - 5,
                           fill="#e7e6dc", outline="#f9f8ed", width=2, tags=tag)
        c.create_rectangle(x1 + 10, y1 + 10, x2 - 10, y2 - 10,
                           fill="#242181", outline="#242181", tags=tag)

    def draw_choice(self, options, selected):
        self.canvas.delete(self.TAG)
        self._frame(288, 409, 672, 505)
        for index, label in enumerate(options):
            y = 432 + index * 42
            cursor = "▶  " if index == selected else "    "
            color = "#f7d58c" if index == selected else "#ffffff"
            self.canvas.create_text(320, y, text=cursor + label, anchor="w",
                                    fill=color, font=self.font(21), tags=self.TAG)
        self.canvas.tag_raise(self.TAG)

    def _draw(self, line: DialogueLine) -> None:
        c = self.canvas
        tag = self.TAG
        has_portrait = line.portrait is not None
        box_left = 179 if has_portrait else 18
        self._frame(box_left, 350, 942, 517)
        if has_portrait:
            self._frame(18, 350, 166, 517)
            image = self.portrait(line.portrait, line.portrait_region)
            if image is not None:
                if line.speaker.casefold() in self.letter_speakers:
                    if image not in self.letter_faces:
                        self.letter_faces[image] = on_papyrus(image)
                    image = self.letter_faces[image]
                c.create_image(92, 433, image=image, anchor="center", tags=tag)

        label = line.speaker.upper() + (" · THOUGHT" if line.thought else "")
        c.create_text(box_left + 30, 380, text=label, anchor="w",
                      fill="#f7d58c", font=self.font(20, True), tags=tag)
        family = self.font(24, False)[0]
        body_font = (family, 24, "italic") if line.thought else self.font(24, False)
        c.create_text(box_left + 30, 398, text=line.text, anchor="nw",
                      fill="#ffffff", font=body_font,
                      width=690 if has_portrait else 815, tags=tag)
        c.create_text(903, 492, text="▼", fill="#ffffff",
                      font=self.font(23, True), tags=tag)
        c.tag_raise(tag)
