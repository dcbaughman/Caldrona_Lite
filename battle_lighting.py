"""Derive muted and tinted battlefields from the original pixel art."""

import tkinter as tk


def _hex_rgb(color):
    value = color.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def muted_battlefield(canvas, backdrop, cache):
    key = str(backdrop)
    if key not in cache:
        width, height = backdrop.width(), backdrop.height()
        rgb = backdrop.tk.call(backdrop, "data", "-format", "ppm")[-width * height * 3:]
        ramp = [bytes((8 + i*54//100, 9 + i*56//100, 13 + i*60//100)) for i in range(256)]
        gray = b"".join(ramp[(54*r + 183*g + 19*b) >> 8] for r, g, b in zip(rgb[::3], rgb[1::3], rgb[2::3]))
        header = f"P6\n{width} {height}\n255\n".encode()
        cache[key] = tk.PhotoImage(master=canvas, data=header + gray, format="ppm")
    return cache[key]


def tinted_battlefield(canvas, backdrop, cache, tint, shade=0.68):
    """Darken and color-grade the backdrop for dramatic Crescendo lighting."""
    shade_key = max(0, min(100, round(shade * 100)))
    key = (str(backdrop), tint, shade_key)
    if key not in cache:
        tr, tg, tb = _hex_rgb(tint) if isinstance(tint, str) else tint
        width, height = backdrop.width(), backdrop.height()
        rgb = backdrop.tk.call(backdrop, "data", "-format", "ppm")[-width * height * 3:]
        # Keep crisp dark shadows tinted toward the cue color while preserving
        # midtone silhouettes from the original pixel-art arena.
        gain = 0.42 + (100 - shade_key) * 0.0055
        mix = 0.30 + shade_key * 0.0042
        ramp = []
        for i in range(256):
            lit = i * gain
            r = int(min(255, max(0, tr * mix + lit * (1 - mix * 0.55))))
            g = int(min(255, max(0, tg * mix + lit * (1 - mix * 0.55))))
            b = int(min(255, max(0, tb * mix + lit * (1 - mix * 0.55))))
            ramp.append(bytes((r, g, b)))
        graded = b"".join(ramp[(54*r + 183*g + 19*b) >> 8] for r, g, b in zip(rgb[::3], rgb[1::3], rgb[2::3]))
        header = f"P6\n{width} {height}\n255\n".encode()
        cache[key] = tk.PhotoImage(master=canvas, data=header + graded, format="ppm")
    return cache[key]
