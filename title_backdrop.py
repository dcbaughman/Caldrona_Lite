"""Animated Caldrona title landscape."""
from __future__ import annotations

from collections import OrderedDict
import math
from pathlib import Path
import time
import tkinter as tk

MENU_W, MENU_H = 960, 540
MENU_GOLD = "#d9b873"


class TitleBackdrop:
    """Animated Caldrona title landscape, ported from the main game's TitleScreen.

    Artwork stays on the 960×540 logical canvas. Background frames are 384 wide,
    so they are enlarged with Tk's integer nearest-neighbor zoom (ceil(960/384) = 3).
    """

    DURATION = 12.0
    SIZES = (256, 384, 576, 768, 960)
    WATER = ((181, 155), (191, 159), (194, 166), (199, 174), (209, 183), (217, 193), (220, 200))
    STARS = ((47, 32), (118, 21), (156, 47), (242, 25), (303, 44))

    def __init__(self, root: tk.Misc, art: Path) -> None:
        self.root = root
        self.art = art
        self.menu_age = 0.0
        self.last_tick = time.monotonic()
        self.scaled: OrderedDict[tuple[str, int], tk.PhotoImage] = OrderedDict()
        self.logos: OrderedDict[tuple[int, int], tk.PhotoImage] = OrderedDict()
        self.scale: int | None = None

    def advance(self, now: float) -> None:
        dt = max(0.0, min(0.25, now - self.last_tick))
        self.last_tick = now
        self.menu_age += dt

    def sky(self) -> tuple[str, int]:
        # Home menu: hold each sky, then blend toward the next over the last 1.5s.
        stage = (3 + int(self.menu_age / 10)) % 4
        blend = round(max(0.0, (self.menu_age % 10 - 8.5) / 1.5) * 15)
        return f"sky-{stage}-{min(15, blend)}", stage

    def image(self, name: str, scale: int) -> tk.PhotoImage | None:
        if self.scale != scale:
            self.scaled.clear()
            self.scale = scale
        key = (name, scale)
        if key not in self.scaled:
            path = self.art / f"{name}.png"
            if not path.is_file():
                return None
            source = tk.PhotoImage(master=self.root, file=str(path))
            self.scaled[key] = source.zoom(scale, scale) if scale > 1 else source
            if len(self.scaled) > 24:
                self.scaled.popitem(last=False)
        self.scaled.move_to_end(key)
        return self.scaled[key]

    def logo(self, width: int, alpha: int) -> tk.PhotoImage | None:
        key = (width, alpha)
        if key not in self.logos:
            path = self.art / f"logo-{width}-{alpha}.png"
            if not path.is_file():
                return None
            self.logos[key] = tk.PhotoImage(master=self.root, file=str(path))
            if len(self.logos) > 24:
                self.logos.popitem(last=False)
        self.logos.move_to_end(key)
        return self.logos[key]

    def draw(self, canvas: tk.Canvas, full_logo: bool = True) -> None:
        w, h = MENU_W, MENU_H
        canvas.create_rectangle(0, 0, w, h, fill="#060b19", outline="")
        scale = max(1, math.ceil(w / 384))
        name, stage = self.sky()
        image = self.image(name, scale)
        age = self.DURATION + self.menu_age
        left, top = 0, 0
        if image is not None:
            margin = max(0, (image.width() - w) / 2)
            left = round(-margin + math.sin(age * 0.14) * min(margin, 8 * scale))
            top = (h - image.height()) // 2
            canvas.create_image(left, top, image=image, anchor="nw", tags="title_sky")
            water_color = "#f6bd75" if stage == 3 else "#c0daf4"
            for n, (x, y) in enumerate(self.WATER):
                drift = math.sin(age * 1.3 + n) * 1.2
                if math.sin(age * 2 + n) > 0.15:
                    canvas.create_line(
                        left + (x + drift) * scale, top + y * scale,
                        left + (x + drift + 3) * scale, top + y * scale,
                        fill=water_color, width=max(1, scale), tags="title_water",
                    )
            if stage >= 2:
                for n, (x, y) in enumerate(self.STARS):
                    light = (math.sin(age * 1.5 + n) + 1) / 2
                    if light > 0.55:
                        color = "#ffe0a8" if stage == 3 else "#d8e9ff"
                        canvas.create_rectangle(
                            left + x * scale, top + y * scale,
                            left + (x + 1) * scale, top + (y + 1) * scale,
                            fill=color, outline="", tags="title_star",
                        )
        if not full_logo:
            return
        cap = min(w - 52, h * 0.93)
        width = max(n for n in self.SIZES if n <= cap)
        # Settled home-menu wordmark (the main game uses alpha step 15 after the reveal).
        logo = self.logo(width, 15)
        y = h * 0.21
        if logo is None:
            canvas.create_text(w / 2, y, text="CALDRONA", fill=MENU_GOLD,
                               font=("Press Start 2P", -16), tags="title_logo")
            return
        canvas.create_image(w / 2, y, image=logo, anchor="center", tags="title_logo")
        for n, dx in enumerate((-0.29, -0.12, 0.08, 0.29)):
            twinkle = max(0.0, math.sin(age * 2 + n * 1.7))
            if twinkle > 0.8:
                x = w / 2 + width * dx
                sy = y + logo.height() * 0.36
                r = 2 + twinkle * 2
                canvas.create_line(x - r, sy, x + r, sy, fill="#fff2ba", width=1, tags="title_glint")
                canvas.create_line(x, sy - r, x, sy + r, fill="#fff2ba", width=1, tags="title_glint")