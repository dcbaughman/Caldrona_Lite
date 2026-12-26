"""Cached pure-Python RGBA pixel-art textures for cinematic Crescendos.

All generated textures use native PNG data (supported by Tk 8.6+/9.0) with
Bayer dithering, organic turbulence, and multi-stop alpha halos so every effect
matches the textured retro-modern look of Powder Line's explosion without any
external runtime dependencies.
"""

import base64
from functools import lru_cache
from math import atan2, cos, pi, sin, sqrt, tau
import struct
import tkinter as tk
import zlib


_BAYER_4 = (
    (0, 8, 2, 10),
    (12, 4, 14, 6),
    (3, 11, 1, 9),
    (15, 7, 13, 5),
)


def _hex_rgb(color):
    value = color.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


@lru_cache(maxsize=65536)
def _hash2(x, y, seed=0):
    n = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def _vnoise(x, y, seed=0):
    """Smooth value noise on integer grid for organic plasma/fire/cloud swirls."""
    ix, iy = int(x // 1), int(y // 1)
    fx, fy = x - ix, y - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    a = _hash2(ix, iy, seed)
    b = _hash2(ix + 1, iy, seed)
    c = _hash2(ix, iy + 1, seed)
    d = _hash2(ix + 1, iy + 1, seed)
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def _fbm(x, y, seed=0):
    return (_vnoise(x, y, seed) * 0.56
            + _vnoise(x * 2.03 + 11.7, y * 2.03 - 4.3, seed + 19) * 0.30
            + _vnoise(x * 4.11 - 7.1, y * 4.11 + 9.2, seed + 47) * 0.14)


def _png_chunk(tag, payload):
    return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)


def _snap(value, step, minimum=None):
    snapped = max(step, round(value / step) * step)
    return max(minimum, snapped) if minimum is not None else snapped


def _make_photo(canvas, width, height, pixels, scale=2):
    """Build a nearest-neighbor scaled RGBA tk.PhotoImage from flat rows."""
    out_w, out_h = width * scale, height * scale
    raw = bytearray()
    for y in range(height):
        row = bytearray(b"\x00")
        src = pixels[y]
        for x in range(width):
            px = src[x]
            row.extend(px * scale)
        for _ in range(scale):
            raw.extend(row)
    ihdr = struct.pack(">IIBBBBB", out_w, out_h, 8, 6, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", zlib.compress(bytes(raw), 1)) + _png_chunk(b"IEND", b"")
    return tk.PhotoImage(master=canvas, data=base64.b64encode(data))


def _clamp_byte(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def _sample_ramp(palette, t):
    t = max(0.0, min(1.0, t))
    pos = t * (len(palette) - 1)
    i = int(pos)
    if i >= len(palette) - 1:
        return palette[-1]
    u = pos - i
    a, b = palette[i], palette[i + 1]
    return (
        _clamp_byte(a[0] + (b[0] - a[0]) * u),
        _clamp_byte(a[1] + (b[1] - a[1]) * u),
        _clamp_byte(a[2] + (b[2] - a[2]) * u),
    )


THEMES = {
    "fire": (
        (64, 14, 18),
        (134, 24, 18),
        (208, 62, 22),
        (246, 134, 34),
        (255, 206, 86),
        (255, 248, 204),
    ),
    "gold": (
        (36, 22, 52),
        (106, 70, 42),
        (184, 128, 48),
        (238, 192, 88),
        (255, 234, 152),
        (255, 253, 238),
    ),
    "tide": (
        (8, 22, 54),
        (18, 60, 118),
        (38, 124, 186),
        (98, 194, 236),
        (186, 238, 255),
        (246, 254, 255),
    ),
    "onyx": (
        (14, 10, 26),
        (54, 26, 92),
        (124, 52, 174),
        (192, 118, 238),
        (238, 204, 255),
        (255, 248, 255),
    ),
    "star": (
        (10, 18, 48),
        (34, 62, 148),
        (76, 132, 224),
        (148, 204, 250),
        (220, 244, 255),
        (255, 255, 255),
    ),
    "radiance": (
        (46, 30, 26),
        (142, 86, 44),
        (218, 148, 64),
        (252, 208, 112),
        (255, 240, 186),
        (255, 254, 244),
    ),
}


def crater_moon(canvas, cache, radius=82, scale=1, shimmer=0):
    """High-res pixel-art cratered moon with rich maria & crisp rim (no outer halo)."""
    del shimmer  # Halo removed; all frames share one crisp cached moon image.
    radius = _snap(radius, 8, 32)
    key = ("crater_moon_hi", radius, scale)
    if key in cache:
        return cache[key]
    grid_r = max(24, radius // scale)
    size = grid_r * 2 + 3
    cx = cy = size // 2
    # Layered dark lunar seas (maria) + bright ejecta craters.
    maria = (
        (-0.32, -0.22, 0.36, 0.20),
        (0.18, -0.26, 0.30, 0.16),
        (-0.18, 0.22, 0.34, 0.19),
        (0.32, 0.18, 0.24, 0.15),
        (-0.48, 0.12, 0.20, 0.14),
    )
    craters = (
        (-0.38, -0.30, 0.15, 0.22),
        (0.28, -0.14, 0.13, 0.19),
        (0.06, 0.30, 0.18, 0.22),
        (-0.16, 0.04, 0.11, 0.16),
        (0.42, 0.30, 0.11, 0.18),
        (-0.46, 0.22, 0.09, 0.15),
        (0.04, -0.44, 0.10, 0.16),
        (0.16, 0.08, 0.08, 0.14),
        (-0.28, 0.36, 0.09, 0.14),
        (0.48, -0.02, 0.08, 0.13),
        (-0.04, -0.18, 0.07, 0.12),
    )
    palette = (
        (28, 46, 78),
        (54, 82, 122),
        (88, 122, 162),
        (128, 164, 202),
        (170, 202, 230),
        (206, 228, 246),
        (234, 246, 255),
        (252, 254, 255),
    )
    pixels = []
    for y in range(size):
        row = []
        for x in range(size):
            dx = (x - cx) / grid_r
            dy = (y - cy) / grid_r
            dist = sqrt(dx * dx + dy * dy)
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            if dist <= 1.0:
                nz = sqrt(max(0.0, 1.0 - dist * dist))
                # Soft lunar illumination from upper-left with subtle terminator depth.
                light = 0.56 + (-0.30 * dx - 0.38 * dy + 0.58 * nz) * 0.62
                # High-detail rocky lunar grain via 3-octave fbm.
                rock = (_fbm(dx * 5.2 + 3.1, dy * 5.2 - 1.7, 29) - 0.5) * 0.32
                light += rock
                for mx, my, mr, depth in maria:
                    md = sqrt((dx - mx) ** 2 + (dy - my) ** 2) / mr
                    if md < 1.0:
                        soft = (1.0 - md * md) ** 1.4
                        light -= depth * soft
                for ox, oy, cr, depth in craters:
                    cd = sqrt((dx - ox) ** 2 + (dy - oy) ** 2) / cr
                    if cd < 0.78:
                        light -= depth * (1.0 - cd * cd * 0.35)
                        if dx - ox > 0 and dy - oy > 0 and cd > 0.45:
                            light += depth * 0.72
                    elif cd < 1.08:
                        light += depth * 0.58 * (1.0 - (cd - 0.78) / 0.30)
                # Luminous pearl rim limb.
                if dist > 0.86:
                    light += 0.24 * ((dist - 0.86) / 0.14) ** 1.2
                # Subtle dark-side crescent shading on lower-right.
                cres = dx * 0.55 + dy * 0.48
                if cres > 0.38:
                    light -= (cres - 0.38) * 0.28
                idx = light * (len(palette) - 1) + bayer * 0.78
                ci = max(0, min(len(palette) - 1, round(idx)))
                row.append((*palette[ci], 255))
            else:
                row.append((0, 0, 0, 0))
        pixels.append(row)
    photo = _make_photo(canvas, size, size, pixels, scale=scale)
    cache[key] = photo
    return photo


def fire_dome(canvas, cache, frame=0, radius=46, theme="fire"):
    """FF6 Fire 3-inspired boiling flame dome (keeps Powder Line's signature look)."""
    frame_idx = frame % 3
    radius = _snap(radius, 12, 24)
    key = ("fire_dome", frame_idx, radius, theme)
    if key in cache:
        return cache[key]
    grid_r = max(14, radius // 2)
    pad = 8
    size = (grid_r + pad) * 2 + 1
    cx = cy = size // 2
    palette = THEMES.get(theme, THEMES["fire"])
    outer_rgb = palette[2]
    phase = frame_idx * 2.094
    pixels = []
    for y in range(size):
        row = []
        for x in range(size):
            dx = (x - cx) / grid_r
            dy = (y - cy) / (grid_r * 0.88)
            dist = sqrt(dx * dx + dy * dy)
            ang = 0.0 if (dx == 0 and dy == 0) else (sin(dx * 5.6 + phase) + cos(dy * 5.6 - phase)) * 0.11
            turbulence = (_hash2(x // 2 + frame_idx * 3, y // 2 - frame_idx * 2, 71) - 0.5) * 0.30
            tongue = -dy * 0.16 if dy < 0 else 0.0
            edge = 1.0 + ang + turbulence + tongue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            heat_dist = sqrt(dx * dx + (dy + 0.06) ** 2)
            if dist <= edge:
                heat = 1.04 - (heat_dist / max(0.3, edge)) * 1.18 + turbulence * 0.92
                if 0.72 < dist / edge < 0.88:
                    heat += 0.14
                idx = heat * (len(palette) - 1) + bayer * 0.70
                ci = max(0, min(len(palette) - 1, round(idx)))
                alpha = 255 if dist < edge * 0.90 else 215
                row.append((*palette[ci], alpha))
            elif dist <= edge + 0.28:
                fade = 1.0 - (dist - edge) / 0.28
                alpha = _clamp_byte(fade * 145 + bayer * 30)
                if alpha > 26:
                    row.append((*outer_rgb, alpha))
                else:
                    row.append((0, 0, 0, 0))
            else:
                row.append((0, 0, 0, 0))
        pixels.append(row)
    photo = _make_photo(canvas, size, size, pixels, scale=2)
    cache[key] = photo
    return photo





def energy_orb(canvas, cache, frame=0, radius=62, theme="gold"):
    """Octopath / FFXII-inspired swirling plasma orb with incandescent inner core."""
    frame_idx = frame % 3
    radius = _snap(radius, 20, 30)
    key = ("energy_orb", frame_idx, radius, theme)
    if key in cache:
        return cache[key]
    grid_r = max(18, radius // 2)
    pad = 10
    size = (grid_r + pad) * 2 + 1
    cx = cy = size // 2
    palette = THEMES.get(theme, THEMES["gold"])
    spin = frame_idx * tau / 3.0
    pixels = []
    for y in range(size):
        row = []
        for x in range(size):
            dx = (x - cx) / grid_r
            dy = (y - cy) / grid_r
            dist = sqrt(dx * dx + dy * dy)
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            if dist > 1.32:
                row.append((0, 0, 0, 0))
                continue
            ang = atan2(dy, dx)
            # Spiral domain warp for churning fiery/tidal/astral tendrils!
            swirl = ang + dist * 3.1 - spin
            sx, sy = cos(swirl) * dist * 2.8, sin(swirl) * dist * 2.8
            turb = _fbm(sx + 5.1, sy + 2.3, 61 + frame_idx * 7)
            if dist < 0.42:
                # Incandescent white-hot inner nucleus with electric rim crackle.
                core = 1.0 - (dist / 0.42) ** 2.2
                r, g, b = _sample_ramp(palette, 0.72 + core * 0.28 + bayer * 0.06)
                row.append((r, g, b, 255))
            elif dist < 1.04:
                ring_energy = 1.0 - abs(dist - 0.72) / 0.34
                ring_energy = max(0.0, ring_energy)
                heat = max(0.0, min(1.0, ring_energy * 0.62 + turb * 0.78 - dist * 0.22))
                # Sharp outer plasma edge echoing Octopath energy spheres.
                if 0.88 < dist < 1.00 and turb > 0.42:
                    heat = max(heat, 0.78)
                idx = heat * (len(palette) - 1) + bayer * 0.65
                ci = max(0, min(len(palette) - 1, round(idx)))
                alpha = _clamp_byte(min(1.0, (1.06 - dist) * 3.2 + turb * 0.65) * 255)
                row.append((*palette[ci], alpha if alpha > 24 else 0))
            else:
                # Soft radiating outer corona wisps.
                out = (dist - 1.04) / 0.28
                fade = (1.0 - out) ** 1.8 * (0.45 + turb * 0.85)
                alpha = _clamp_byte(fade * 170 + bayer * 28)
                if alpha > 20:
                    r, g, b = _sample_ramp(palette, 0.35 + fade * 0.45)
                    row.append((r, g, b, alpha))
                else:
                    row.append((0, 0, 0, 0))
        pixels.append(row)
    photo = _make_photo(canvas, size, size, pixels, scale=2)
    cache[key] = photo
    return photo



def plasma_ring(canvas, cache, frame=0, rx=96, ry=28, theme="tide"):
    """FFXII Quickening-style glowing swirling energy ring (zero flat wireframes)."""
    frame_idx = frame % 2
    rx = _snap(rx, 48, 48)
    ry = _snap(ry, 14, 16)
    key = ("plasma_ring", frame_idx, rx, ry, theme)
    if key in cache:
        return cache[key]
    grx, gry = max(20, rx // 2), max(10, ry // 2)
    pad = 10
    w, h = (grx + pad) * 2 + 1, (gry + pad) * 2 + 1
    cx, cy = w // 2, h // 2
    palette = THEMES.get(theme, THEMES["tide"])
    spin = frame_idx * tau / 2.0
    pixels = []
    for y in range(h):
        row = []
        for x in range(w):
            dx = (x - cx) / grx
            dy = (y - cy) / gry
            dist = sqrt(dx * dx + dy * dy)
            ang = atan2(dy, dx)
            # Double braided energy ripples running around the ellipse.
            wave1 = 0.90 + 0.08 * sin(ang * 3.0 - spin)
            wave2 = 0.80 + 0.06 * sin(ang * 5.0 + spin * 1.5)
            d1 = abs(dist - wave1)
            d2 = abs(dist - wave2)
            noise = _vnoise(cos(ang - spin) * 3.0 + 4.0, sin(ang - spin) * 3.0 + 4.0, 91)
            band = max(0.0, 1.0 - d1 / 0.24) + max(0.0, 1.0 - d2 / 0.16) * 0.72
            if band <= 0.06:
                row.append((0, 0, 0, 0))
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            heat = max(0.0, min(1.0, band * 0.70 + noise * 0.36))
            # Back half slightly dimmer for convincing 3D perspective.
            if dy < 0:
                heat *= 0.82
                band *= 0.80
            idx = heat * (len(palette) - 1) + bayer * 0.65
            ci = max(0, min(len(palette) - 1, round(idx)))
            alpha = _clamp_byte(min(1.0, band * 0.92) * 235 + bayer * 24)
            row.append((*palette[ci], alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, w, h, pixels, scale=2)
    cache[key] = photo
    return photo


def aurora_plume(canvas, cache, frame=0, width=72, height=118, theme="gold"):
    """FFX-inspired turbulent rising caster aura wisps (replaces flat cone beams)."""
    frame_idx = frame % 2
    width = _snap(width, 24, 64)
    height = _snap(height, 36, 112)
    key = ("aurora_plume", frame_idx, width, height, theme)
    if key in cache:
        return cache[key]
    gw, gh = max(16, width // 2), max(24, height // 2)
    palette = THEMES.get(theme, THEMES["gold"])
    scroll = frame_idx * 1.1
    pixels = []
    for y in range(gh):
        v = y / max(1, gh - 1)  # 0 at top, 1 at feet
        fade_y = sin(v * 3.14159) ** 0.72 * (0.28 + 0.72 * v)
        row = []
        for x in range(gw):
            u = (x - gw / 2) / (gw / 2)
            width_scale = 0.55 + 0.45 * v
            edge = abs(u) / max(0.2, width_scale)
            if edge >= 1.1:
                row.append((0, 0, 0, 0))
                continue
            wisps = _fbm(u * 3.4 + 2.0, v * 4.8 + scroll, 37)
            streak = (0.5 + 0.5 * sin(u * 10.5 + wisps * 3.2)) ** 1.4
            intensity = max(0.0, (1.0 - edge ** 1.6)) * fade_y * (0.40 + streak * 0.72 + wisps * 0.35)
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            alpha = _clamp_byte(intensity * 220 + bayer * 30)
            if alpha <= 20:
                row.append((0, 0, 0, 0))
            else:
                r, g, b = _sample_ramp(palette, min(1.0, 0.35 + intensity * 0.85))
                row.append((r, g, b, alpha))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo




def energy_pillar(canvas, cache, frame=0, width=96, height=280, theme="gold"):
    """FFXII / Octopath textured vertical beam of light or vortex energy."""
    frame_idx = frame % 2
    width = _snap(width, 64, 96)
    height = _snap(height, 64, 256)
    key = ("energy_pillar", frame_idx, width, height, theme)
    if key in cache:
        return cache[key]
    gw, gh = max(16, width // 2), max(32, height // 2)
    palette = THEMES.get(theme, THEMES["gold"])
    shift = frame_idx * 1.4
    pixels = []
    for y in range(gh):
        v = y / max(1, gh - 1)
        row = []
        for x in range(gw):
            u = (x - gw / 2) / (gw / 2)
            abs_u = abs(u)
            if abs_u > 1.0:
                row.append((0, 0, 0, 0))
                continue
            noise = _fbm(u * 3.2 + 5.0, v * 5.0 - shift, 103)
            # Soft glowing outer column + crisp radiant inner core.
            core = max(0.0, 1.0 - abs_u / 0.34) ** 1.4
            body = max(0.0, 1.0 - abs_u) ** 1.6 * (0.45 + noise * 0.65)
            intensity = min(1.0, body * 0.72 + core * 0.92)
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            alpha = _clamp_byte(intensity * 215 + bayer * 26)
            if alpha <= 20:
                row.append((0, 0, 0, 0))
            else:
                r, g, b = _sample_ramp(palette, min(1.0, 0.25 + intensity * 0.85))
                row.append((r, g, b, alpha))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo




def caster_halo(canvas, cache, color, radius=54):
    """Dithered radial glow aura to make the caster pop against darkened scenes."""
    radius = _snap(radius, 14, 28)
    key = ("caster_halo", color, radius)
    if key in cache:
        return cache[key]
    cr, cg, cb = _hex_rgb(color) if isinstance(color, str) else color
    grid_r = max(12, radius // 2)
    size = grid_r * 2 + 1
    cx = cy = grid_r
    pixels = []
    for y in range(size):
        row = []
        for x in range(size):
            dx = (x - cx) / grid_r
            dy = (y - cy) / (grid_r * 1.15)
            dist = sqrt(dx * dx + dy * dy)
            if dist < 1.0:
                bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
                glow = (1.0 - dist) ** 1.65
                mix = min(1.0, glow * 1.35)
                r = _clamp_byte(cr + (255 - cr) * mix * 0.45)
                g = _clamp_byte(cg + (255 - cg) * mix * 0.45)
                b = _clamp_byte(cb + (255 - cb) * mix * 0.45)
                alpha = _clamp_byte(glow * 205 + bayer * 26)
                row.append((r, g, b, alpha) if alpha > 16 else (0, 0, 0, 0))
            else:
                row.append((0, 0, 0, 0))
        pixels.append(row)
    photo = _make_photo(canvas, size, size, pixels, scale=2)
    cache[key] = photo
    return photo





def sky_band(canvas, cache, width, height, top_color, mid_color, bottom_color):
    """Dithered 3-stop sky gradient with faint animated nebula texture."""
    key = ("sky_band", width, height, top_color, mid_color, bottom_color)
    if key in cache:
        return cache[key]
    gw, gh = max(2, width // 2), max(2, height // 2)
    stops = (_hex_rgb(top_color), _hex_rgb(mid_color), _hex_rgb(bottom_color))
    pixels = []
    for y in range(gh):
        t = y / max(1, gh - 1)
        if t < 0.5:
            u = t * 2.0
            a, b = stops[0], stops[1]
        else:
            u = (t - 0.5) * 2.0
            a, b = stops[1], stops[2]
        row = []
        for x in range(gw):
            d = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            nebula = (_fbm(x / 36.0, y / 22.0, 13) - 0.5) * 0.18
            mix = max(0.0, min(1.0, u + nebula + d * 0.12))
            r = _clamp_byte(a[0] + (b[0] - a[0]) * mix)
            g = _clamp_byte(a[1] + (b[1] - a[1]) * mix)
            bl = _clamp_byte(a[2] + (b[2] - a[2]) * mix)
            row.append((r, g, bl, 255))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo




def animated_starfield(canvas, cache, frame=0, alpha=255):
    """Procedural animated deep-space pixel-art sky (no static image file).

    Generates a crisp 480x160 grid scaled x2 to 960x320 with drifting nebula
    clouds, multi-depth parallax stars, pulsing hero glints, and coarse opacity
    buckets so the battlefield dissolves smoothly with zero frame stutter.
    """
    frame_idx = frame % 3
    alpha_bucket = 112 if alpha < 176 else 255
    key = ("animated_starfield", frame_idx, alpha_bucket)
    if key in cache:
        return cache[key]
    gw, gh = 480, 160
    # Cache the deterministic nebula base once so frame/alpha variants stay fast.
    base_key = ("starfield_base", gw, gh)
    if base_key not in cache:
        # Precompute star catalog: (x, y, kind, color_rgb, phase)
        star_map = {}
        for i in range(260):
            sx = int(_hash2(i, 7, 11) * (gw - 4)) + 2
            sy = int(_hash2(i, 19, 23) * (gh - 4)) + 2
            pick = _hash2(i, 31, 41)
            if pick > 0.92:
                col = (255, 246, 214) if i % 2 else (228, 248, 255)
                kind = 2  # hero cross-twinkle star
            elif pick > 0.65:
                col = (182, 224, 255) if i % 3 else (240, 248, 255)
                kind = 1  # medium crisp star
            else:
                col = (104, 146, 206) if i % 2 else (136, 172, 222)
                kind = 0  # distant faint pixel dust
            star_map[(sx, sy)] = (kind, col, i % 6)
        # Compute smooth night-sky gradient + subtle teal/indigo/violet nebula bands.
        sky_rgb = []
        for y in range(gh):
            t = y / max(1, gh - 1)
            row = []
            for x in range(gw):
                nx = x / 68.0
                ny = y / 38.0
                neb1 = _vnoise(nx, ny, 13) * 0.62 + _vnoise(nx * 2.1 + 3.2, ny * 2.1 - 1.7, 29) * 0.38
                neb2 = _vnoise(nx * 1.4 - 4.5, ny * 1.6 + 2.1, 53)
                # Diagonal milky-way dust lane sweeping subtly behind the moon.
                band = max(0.0, 1.0 - abs((y / gh - 0.56) + (x / gw - 0.5) * 0.38) * 3.4)
                bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
                glow = max(0.0, (neb1 - 0.36) * 1.45) * (0.45 + 0.85 * band)
                violet = max(0.0, (neb2 - 0.52) * 1.2) * band
                r = _clamp_byte(4 + 8 * t + glow * 26 + violet * 34 + bayer * 5)
                g = _clamp_byte(8 + 18 * t + glow * 52 + violet * 14 + bayer * 5)
                b = _clamp_byte(22 + 44 * t + glow * 94 + violet * 56 + bayer * 6)
                row.append((r, g, b))
            sky_rgb.append(row)
        cache[base_key] = (sky_rgb, star_map)

    sky_rgb, star_map = cache[base_key]
    a_val = alpha_bucket
    pixels = [[(r, g, b, a_val) for r, g, b in row] for row in sky_rgb]
    # Overlay softly drifting faint cloud shimmer & twinkling animated stars.
    drift = frame_idx * 3
    for y in range(2, gh - 2, 2):
        # Quick scan for faint milky-way twinkle motes.
        if (y + frame_idx * 4) % 12 == 0:
            for x in range(4, gw - 4, 24):
                sx = (x + drift + (y * 3)) % (gw - 4) + 2
                if _hash2(sx, y, 97) > 0.78:
                    r, g, b, _ = pixels[y][sx]
                    pixels[y][sx] = (_clamp_byte(r + 22), _clamp_byte(g + 32), _clamp_byte(b + 48), a_val)

    for (sx, sy), (kind, col, phase) in star_map.items():
        beat = (frame_idx + phase) % 6
        if kind == 0:
            if beat in (0, 1, 2, 3):
                pixels[sy][sx] = (*col, a_val)
        elif kind == 1:
            pixels[sy][sx] = (*col, a_val)
            if beat in (0, 3) and sx + 1 < gw:
                pixels[sy][sx + 1] = (_clamp_byte(col[0] * 0.72), _clamp_byte(col[1] * 0.76), _clamp_byte(col[2] * 0.85), a_val)
        else:
            # Hero cross-shaped twinkling star pulsing softly across frames.
            bright = 1.0 if beat in (0, 1) else 0.76 if beat in (2, 5) else 0.56
            core = (_clamp_byte(col[0] * bright), _clamp_byte(col[1] * bright), _clamp_byte(col[2] * bright), a_val)
            arm = (_clamp_byte(col[0] * bright * 0.62), _clamp_byte(col[1] * bright * 0.68), _clamp_byte(col[2] * bright * 0.78), a_val)
            pixels[sy][sx] = core
            if beat in (0, 1, 2):
                reach = 2 if beat == 0 else 1
                for d in range(1, reach + 1):
                    if sx - d >= 0:
                        pixels[sy][sx - d] = arm
                    if sx + d < gw:
                        pixels[sy][sx + d] = arm
                    if sy - d >= 0:
                        pixels[sy - d][sx] = arm
                    if sy + d < gh:
                        pixels[sy + d][sx] = arm

    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo




def starfield_slice(canvas, cache, path, offset_y=0, height=321):
    """Slice a crisp 960x`height` band from the game's actual astral starfield.png."""
    oy = max(0, min(540 - height, round(offset_y) // 4 * 4))
    key = ("starfield_slice", str(path), oy, height)
    if key in cache:
        return cache[key]
    src_key = ("starfield_src", str(path))
    if src_key not in cache:
        cache[src_key] = tk.PhotoImage(master=canvas, file=str(path))
    src = cache[src_key]
    sliced = tk.PhotoImage(master=canvas, width=960, height=height)
    sliced.tk.call(sliced, "copy", src, "-from", 0, oy, 960, oy + height)
    cache[key] = sliced
    return sliced


def _capsule_sdf(px, py, ax, ay, bx, by, ra, rb):
    """Signed distance to a tapered capsule between (ax, ay, ra) and (bx, by, rb)."""
    abx, aby = bx - ax, by - ay
    apx, apy = px - ax, py - ay
    denom = abx * abx + aby * aby
    t = 0.0 if denom < 1e-6 else max(0.0, min(1.0, (apx * abx + apy * aby) / denom))
    cx, cy = ax + abx * t, ay + aby * t
    r = ra + (rb - ra) * t
    return sqrt((px - cx) ** 2 + (py - cy) ** 2) - r


def white_beast(canvas, cache, frame=0, pose="dive"):
    """High-craft pixel-art celestial white beast descending or slamming the stage."""
    frame_idx = frame % 2
    key = ("white_beast", pose, frame_idx)
    if key in cache:
        return cache[key]
    # Crisp 2px pixel grid -> 252x216 logical px with sculpted shadow musculature.
    gw, gh = 126, 108
    palette = (
        (30, 38, 66),     # deep midnight ink outline
        (78, 94, 134),    # deep leg/belly shadow separating limbs
        (134, 152, 190),  # cool astral slate midtone
        (192, 206, 232),  # moon silver fur
        (232, 240, 252),  # pearl white body
        (255, 254, 242),  # incandescent crest highlight
    )
    flutter = 0.05 if frame_idx else -0.05
    if pose == "dive":
        # Massive descending winged-wolf entity plunging head/claws-first out of the sky!
        # Separate (far_parts) drawn darker for real anatomical depth, then (near_parts).
        far_parts = (
            (0.06, 0.14, -0.04, 0.56, 0.095, 0.052),   # far plunging foreleg
            (-0.04, 0.56, -0.10, 0.72, 0.058, 0.018),  # far claw tip
            (0.14, -0.26, 0.34, -0.68 - flutter, 0.11, 0.04),  # far hind leg
            (-0.02, -0.18, 0.44, -0.62 + flutter, 0.115, 0.022),  # far mane-wing plume
        )
        near_parts = (
            (0.06, -0.10, -0.10, 0.14, 0.25, 0.21),    # broad ribcage/chest
            (0.18, -0.32, 0.06, -0.10, 0.16, 0.23),    # arched upper back
            (-0.14, 0.10, -0.38, 0.44, 0.105, 0.06),   # near plunging foreleg
            (-0.38, 0.44, -0.50, 0.62, 0.065, 0.022),  # near claw reach
            (-0.16, 0.18, -0.34, 0.30, 0.155, 0.125),  # arched neck & mane ruff
            (-0.34, 0.30, -0.60, 0.36, 0.11, 0.055),   # fierce upper snout
            (-0.34, 0.34, -0.52, 0.46, 0.072, 0.03),   # snarling lower jaw
            (-0.28, 0.22, -0.14, -0.04, 0.058, 0.018), # swept crown ear/horn L
            (-0.20, 0.18, 0.02, -0.10, 0.05, 0.014),   # long crescent horn R
            (0.22, -0.28, 0.46, -0.62 + flutter, 0.13, 0.05),  # near hind leg
            (0.16, -0.06, 0.60, -0.34 - flutter, 0.135, 0.026), # flared spirit mane wing
            (-0.04, 0.00, 0.44, -0.20 + flutter, 0.10, 0.02),   # mid mane ribbon
            (0.28, -0.38, 0.72, -0.70 - flutter, 0.09, 0.018),  # celestial sweeping tail
        )
        eye = (-0.39, 0.27)
        nose = (-0.61, 0.36)
        jaw_gap = (-0.45, 0.39)
    else:
        # Wide grounded stage-smashing slam pose: clear planted limbs, roaring raised wolf head!
        far_parts = (
            (0.06, 0.18, -0.10, 0.56, 0.105, 0.068),   # far planted foreleg
            (-0.10, 0.56, -0.26, 0.62, 0.078, 0.038),  # far paw smashing ground
            (0.42, 0.26, 0.64, 0.58, 0.098, 0.058),    # far hind leg
            (0.02, -0.06, 0.38, -0.44 + flutter, 0.13, 0.025), # far wing-mane crest
        )
        near_parts = (
            (-0.06, 0.08, 0.20, 0.06, 0.25, 0.21),     # massive arched chest/ribs
            (0.20, 0.06, 0.42, 0.26, 0.195, 0.14),     # crouched muscular haunches
            (-0.20, 0.16, -0.48, 0.52, 0.112, 0.072),  # near planted foreleg
            (-0.48, 0.52, -0.66, 0.58, 0.082, 0.042),  # near crushing paw
            (0.28, 0.24, 0.46, 0.58, 0.105, 0.064),    # near braced rear leg
            (0.46, 0.58, 0.34, 0.62, 0.072, 0.036),    # rear paw
            (-0.20, 0.04, -0.40, -0.16, 0.175, 0.135), # thick roaring neck ruff
            (-0.40, -0.16, -0.68, -0.10, 0.112, 0.052),# upper roaring muzzle
            (-0.38, -0.08, -0.58, 0.04, 0.068, 0.028), # lower open jaw
            (-0.34, -0.26, -0.16, -0.54, 0.058, 0.018),# swept crown horn L
            (-0.24, -0.24, 0.04, -0.60, 0.05, 0.014),  # long swept crown horn R
            (0.14, -0.02, 0.58, -0.34 - flutter, 0.13, 0.024), # flared mane ribbon
            (0.32, 0.12, 0.74, -0.14 + flutter, 0.115, 0.02),  # dorsal spirit plume
            (0.46, 0.22, 0.78, -0.42 - flutter, 0.09, 0.018),  # whipping tail arc
        )
        eye = (-0.45, -0.18)
        nose = (-0.69, -0.10)
        jaw_gap = (-0.52, -0.04)

    def _sdf_group(px, py, group):
        d = 9.0
        for ax, ay, bx, by, ra, rb in group:
            cd = _capsule_sdf(px, py, ax, ay, bx, by, ra, rb)
            h = max(0.0, 0.085 - abs(d - cd)) / 0.085
            d = min(d, cd) - h * h * 0.085 * 0.25
        return d

    pixels = []
    for y in range(gh):
        py = (y - gh * 0.50) / (gh * 0.42)
        row = []
        for x in range(gw):
            px = (x - gw * 0.50) / (gw * 0.42)
            wisp = (_fbm(px * 4.6 + frame_idx * 0.4, py * 4.6 - 1.2, 83) - 0.5) * 0.09
            d_near = _sdf_group(px, py, near_parts) + wisp
            d_far = _sdf_group(px, py, far_parts) + wisp
            d_all = min(d_near, d_far)
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            if d_all < 0.0:
                if d_all > -0.025:
                    row.append((*palette[0], 255))
                    continue
                is_far = d_near >= 0.0 and d_far < 0.0
                fur = (_fbm(px * 7.5, py * 7.5 + frame_idx * 0.5, 41) - 0.5) * 0.26
                # Rich overhead moonlight + belly shadow + darker far limbs for 3D clarity.
                belly_shade = 0.22 if py > 0.16 else 0.0
                light = (0.68 - py * 0.36 - px * 0.16 - belly_shade
                         + min(0.22, -d_all * 1.0) + fur)
                if is_far:
                    light -= 0.34
                # Subtle dark seam line separating near torso/legs from far silhouette.
                if not is_far and d_near > -0.022 and d_far < 0.0:
                    row.append((*palette[1], 255))
                    continue
                # Crisp glowing gold eye, dark nose tip & roaring mouth slit.
                ed = sqrt((px - eye[0]) ** 2 + (py - eye[1]) ** 2)
                if not is_far and ed < 0.044:
                    row.append((255, 240, 140, 255) if ed < 0.025 else (246, 184, 52, 255))
                    continue
                if not is_far and sqrt((px - nose[0]) ** 2 + (py - nose[1]) ** 2) < 0.032:
                    row.append((42, 48, 76, 255))
                    continue
                if not is_far and abs(py - jaw_gap[1]) < 0.022 and abs(px - jaw_gap[0]) < 0.095:
                    row.append((38, 44, 70, 255))
                    continue
                idx = light * (len(palette) - 1) + bayer * 0.72
                ci = max(1, min(len(palette) - 1, round(idx)))
                row.append((*palette[ci], 255))
            elif d_all < 0.14:
                fade = (1.0 - d_all / 0.14) ** 1.9
                alpha = _clamp_byte(fade * 140 + bayer * 24)
                if alpha > 24:
                    row.append((216, 234, 255, alpha))
                else:
                    row.append((0, 0, 0, 0))
            else:
                row.append((0, 0, 0, 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo




def wavelength_slash(canvas, cache, frame=0, width=320, height=84, theme="gold"):
    """Glowing sword-swoop holy light propagating as an animated sinusoidal wavelength."""
    frame_idx = frame % 4
    width = _snap(width, 48, 84)
    height = _snap(height, 24, 56)
    key = ("wavelength_slash", frame_idx, width, height, theme)
    if key in cache:
        return cache[key]
    gw, gh = max(40, width // 2), max(20, height // 2)
    palette = THEMES.get(theme, THEMES["gold"])
    phase = frame_idx * tau / 4.0
    pixels = []
    for y in range(gh):
        v = (y - gh / 2) / (gh / 2)
        row = []
        for x in range(gw):
            u = x / max(1, gw - 1)  # 0 at sword/right -> 1 toward target/left (or mirrored)
            env = sin(u * 3.14159) ** 0.55
            # Primary radiant wavelength + harmonic secondary echo wave.
            y1 = sin(u * 14.5 + phase) * 0.44 * env
            y2 = sin(u * 21.0 - phase * 1.3) * 0.24 * env
            # Thin crisp central horizontal beam uniting the wave crests.
            d_main = abs(v - y1)
            d_harm = abs(v - y2)
            d_core = abs(v)
            energy = (max(0.0, 1.0 - d_main / 0.22) * 1.0
                      + max(0.0, 1.0 - d_harm / 0.14) * 0.65
                      + max(0.0, 1.0 - d_core / (0.14 * env + 0.04)) * 0.85)
            energy *= env
            noise = _vnoise(u * 8.0 - phase, v * 4.0, 57)
            energy *= (0.75 + noise * 0.42)
            if energy <= 0.07:
                row.append((0, 0, 0, 0))
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            idx = min(1.0, energy * 0.86) * (len(palette) - 1) + bayer * 0.60
            ci = max(0, min(len(palette) - 1, round(idx)))
            alpha = _clamp_byte(min(1.0, energy * 1.15) * 245 + bayer * 20)
            row.append((*palette[ci], alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo




def slash_ribbon(canvas, cache, width=240, height=180, theme="star"):
    """Razor-sharp diagonal impact slash line suspended across pitch-black emptiness."""
    key = ("slash_ribbon", width, height, theme)
    if key in cache:
        return cache[key]
    gw, gh = max(32, width // 2), max(32, height // 2)
    palette = THEMES.get(theme, THEMES["star"])
    pixels = []
    for y in range(gh):
        py = (y - gh / 2) / (gh / 2)
        row = []
        for x in range(gw):
            px = (x - gw / 2) / (gw / 2)
            # Crisp diagonal slash running top-right -> bottom-left (-0.78 rad feel).
            along = px * 0.78 - py * 0.62
            perp = px * 0.62 + py * 0.78
            if abs(along) > 1.05:
                row.append((0, 0, 0, 0))
                continue
            taper = max(0.0, 1.0 - (along / 1.05) ** 2) ** 0.75
            thick = 0.085 * taper + 0.008
            dist = abs(perp) / max(0.01, thick)
            if dist > 2.4:
                row.append((0, 0, 0, 0))
                continue
            core = max(0.0, 1.0 - dist * 0.75) ** 1.4
            halo = max(0.0, 1.0 - dist / 2.4) ** 2.0 * 0.55
            val = min(1.0, core + halo)
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            idx = val * (len(palette) - 1) + bayer * 0.55
            ci = max(0, min(len(palette) - 1, round(idx)))
            alpha = _clamp_byte(val * 255 + bayer * 18)
            row.append((*palette[ci], alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo




def powder_trail(canvas, cache, frame=0, width=260, height=56, theme="gold"):
    """Bayer-dithered pixelated ignition trail matching Powder Line's blast texture."""
    frame_idx = frame % 3
    width = _snap(width, 36, 36)
    height = _snap(height, 16, 48)
    key = ("powder_trail", frame_idx, width, height, theme)
    if key in cache:
        return cache[key]
    gw, gh = max(24, width // 2), max(16, height // 2)
    palette = THEMES.get(theme, THEMES["gold"])
    shift = frame_idx * 1.9
    pixels = []
    for y in range(gh):
        v = (y - gh * 0.62) / (gh * 0.52)
        row = []
        for x in range(gw):
            u = x / max(1, gw - 1)
            # Jagged turbulent flame strip bubbling upward from the ground seam.
            turb = _fbm(u * 6.5 + shift, v * 3.2 - shift * 0.4, 73)
            ember_h = 0.25 + turb * 0.85
            y_dist = abs(v + 0.10 * sin(u * 12.0 + shift))
            if v < 0:
                heat = max(0.0, 1.0 - y_dist / max(0.18, ember_h))
            else:
                heat = max(0.0, 1.0 - y_dist / 0.46)
            # Hotter head toward left end (burning inward toward the enemy center!).
            head_boost = max(0.0, 1.0 - u * 1.8) * 0.45
            val = heat * (0.65 + turb * 0.58) + head_boost * heat
            if val <= 0.12:
                row.append((0, 0, 0, 0))
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            idx = min(1.0, val) * (len(palette) - 1) + bayer * 0.72
            ci = max(0, min(len(palette) - 1, round(idx)))
            alpha = _clamp_byte(min(1.0, val * 1.45) * 245 + bayer * 26)
            row.append((*palette[ci], alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo




def fuse_curve(u):
    """Shared normalized vertical curve (-1..1) for the snaking dynamite fuse."""
    wobble = (_vnoise(u * 10.5 + 2.1, 1.8, 173) - 0.5) * 0.62
    return sin(u * 8.2 + 0.4) * 0.36 + cos(u * 18.5 - 1.1) * 0.18 + wobble


def tar_trail(canvas, cache, heat=0, width=520, height=48):
    """Razor-thin, amorphous snaking black tar fuse cord (2px core) that glows cherry-red.

    `heat` runs 0..11:
      0      = unlit thin pitch-black tar cord with subtle wet sheen
      1..10  = creeping cherry-red/amber burn advancing right-to-left in lockstep with spark
      11     = full molten-red pre-detonation pulse across the entire thin cord
    """
    heat_idx = max(0, min(11, int(heat)))
    width = _snap(width, 48, 64)
    height = _snap(height, 16, 48)
    key = ("tar_trail", heat_idx, width, height)
    if key in cache:
        return cache[key]
    gw, gh = max(32, width // 2), max(20, height // 2)
    tar_palette = (
        (12, 10, 16),     # pitch tar cord
        (24, 20, 32),     # dark obsidian cord
        (46, 40, 58),     # charcoal cord highlight
        (78, 68, 92),     # tiny wet oil glint
    )
    burn_palette = (
        (68, 14, 18),     # smoldering dark ember
        (142, 20, 22),    # deep crimson cord
        (218, 38, 24),    # cherry dynamite red
        (250, 108, 28),   # hot red-orange
        (255, 204, 70),   # searing gold-amber
        (255, 248, 196),  # white-hot sizzling tip
    )
    burn_front = 1.0 - (heat_idx / 10.0) if heat_idx <= 10 else -0.25
    # Precompute centerline row & cord half-thickness per x column.
    col_curve = []
    for x in range(gw):
        u = x / max(1, gw - 1)
        cy = gh * 0.50 + fuse_curve(u) * (gh * 0.34)
        knot = (_vnoise(u * 26.0 - 3.7, 4.1, 191) - 0.42) * 0.34
        # Thin 1-block (2px logical) cord most of the way, slight 3-4px knot on bends!
        half_rows = max(0.46, min(0.86, 0.56 + knot))
        col_curve.append((u, cy, half_rows))

    pixels = []
    for y in range(gh):
        row = []
        for x in range(gw):
            u, cy, half_rows = col_curve[x]
            dy = y - cy
            abs_dy = abs(dy)
            # Crisp 1-block drop shadow right under the thin cord so it reads sharply on the floor.
            is_core = abs_dy <= half_rows
            is_shadow = (not is_core) and (0.0 < dy <= half_rows + 0.85)
            if not is_core and not is_shadow:
                row.append((0, 0, 0, 0))
                continue

            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            if is_shadow:
                if heat_idx == 11 or (heat_idx > 0 and u > burn_front + 0.03):
                    row.append((58, 12, 16, 220))
                else:
                    row.append((10, 8, 14, 215))
                continue

            mottle = _vnoise(u * 18.0 + 3.1, y * 0.7 - 1.2, 211)
            local_heat = 0.0
            if heat_idx == 11:
                local_heat = 0.78 + (1.0 - abs_dy / half_rows) * 0.24 + (mottle - 0.5) * 0.26
            elif heat_idx > 0:
                behind = u - burn_front
                if behind > -0.05:
                    if -0.02 <= behind < 0.07:
                        local_heat = 0.96 + (mottle - 0.5) * 0.12
                    elif behind >= 0.07:
                        # Thin glowing red ember cord trailing behind the sizzling spark!
                        cool_tail = min(0.24, behind * 0.22)
                        local_heat = 0.58 - cool_tail + (mottle - 0.5) * 0.28
                        if heat_idx >= 9:
                            local_heat += 0.16
                    else:
                        local_heat = max(0.0, (behind + 0.05) / 0.03) * 0.45

            if local_heat > 0.12:
                idx = min(1.0, local_heat) * (len(burn_palette) - 1) + bayer * 0.55
                ci = max(0, min(len(burn_palette) - 1, round(idx)))
                row.append((*burn_palette[ci], 255))
            else:
                sheen = (0.62 if (dy < 0 and mottle > 0.54) else 0.26) + (mottle - 0.5) * 0.34
                idx = max(0.0, min(1.0, sheen)) * (len(tar_palette) - 1) + bayer * 0.55
                ci = max(0, min(len(tar_palette) - 1, round(idx)))
                row.append((*tar_palette[ci], 255))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo




def shockwave_dust(canvas, cache, frame=0, rx=200, ry=48, theme="radiance"):
    """Billowing pixelated blast shockwave knocking wind and dust outward."""
    frame_idx = frame % 2
    rx = _snap(rx, 64, 96)
    ry = _snap(ry, 20, 28)
    key = ("shockwave_dust", frame_idx, rx, ry, theme)
    if key in cache:
        return cache[key]
    grx, gry = max(24, rx // 2), max(14, ry // 2)
    pad = 12
    w, h = (grx + pad) * 2 + 1, (gry + pad) * 2 + 1
    cx, cy = w // 2, h // 2
    palette = THEMES.get(theme, THEMES["radiance"])
    phase = frame_idx * 2.1
    pixels = []
    for y in range(h):
        row = []
        for x in range(w):
            dx = (x - cx) / grx
            dy = (y - cy) / gry
            dist = sqrt(dx * dx + dy * dy)
            ang = atan2(dy, dx)
            billow = (_fbm(cos(ang) * 3.0 + phase, sin(ang) * 3.0 - phase, 67) - 0.5) * 0.36
            ring = 1.0 - abs(dist - (0.86 + billow * 0.5)) / 0.28
            if ring <= 0.05:
                row.append((0, 0, 0, 0))
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            heat = max(0.0, min(1.0, ring * 0.85 + billow * 0.55))
            idx = heat * (len(palette) - 1) + bayer * 0.72
            ci = max(0, min(len(palette) - 1, round(idx)))
            alpha = _clamp_byte(min(1.0, ring * 1.15) * 225 + bayer * 26)
            row.append((*palette[ci], alpha if alpha > 26 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, w, h, pixels, scale=2)
    cache[key] = photo
    return photo


def white_flare(canvas, cache, frame=0, radius=72, theme="star"):
    """Unstable blinding singularity pinpoint with jagged razor star-fracture rays."""
    frame_idx = frame % 3
    radius = _snap(radius, 18, 36)
    key = ("white_flare", frame_idx, radius, theme)
    if key in cache:
        return cache[key]
    grid_r = max(24, radius)
    size = grid_r * 2 + 1
    cx = cy = grid_r
    palette = THEMES.get(theme, THEMES["star"])
    spin = frame_idx * 0.42
    pixels = []
    for y in range(size):
        dy = (y - cy) / grid_r
        row = []
        for x in range(size):
            dx = (x - cx) / grid_r
            dist = sqrt(dx * dx + dy * dy)
            if dist > 1.0:
                row.append((0, 0, 0, 0))
                continue
            ang = atan2(dy, dx) + spin
            # Crisp 4-point primary rays + 8 minor fracture needles.
            cross = max(0.0, abs(cos(ang * 2.0))) ** 10
            minor = max(0.0, abs(sin(ang * 4.0))) ** 14 * 0.75
            ray = max(cross, minor) * (1.0 - dist) ** 1.15
            core = max(0.0, 1.0 - dist / 0.24) ** 1.4
            glow = max(0.0, 1.0 - dist / 0.56) ** 2.4 * 0.65
            val = min(1.0, core + ray * 0.92 + glow)
            if val <= 0.06:
                row.append((0, 0, 0, 0))
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            idx = val * (len(palette) - 1) + bayer * 0.55
            ci = max(0, min(len(palette) - 1, round(idx)))
            alpha = _clamp_byte(val * 255 + bayer * 18)
            row.append((*palette[ci], alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, size, size, pixels, scale=1)
    cache[key] = photo
    return photo


def light_shockwave(canvas, cache, stage=0, width=960, height=321, cx=420, cy=178):
    """Full-screen Bayer-dithered sky-light shockwave expanding outward across the arena."""
    stage_idx = max(0, min(5, int(stage * 6 / 10)))
    key = ("light_shockwave", stage_idx, width, height, cx, cy)
    if key in cache:
        return cache[key]
    gw, gh = width // 4, height // 4
    scx, scy = cx / 4.0, cy / 4.0
    t = stage_idx / 5.0
    # Radius sweeps cleanly past every corner of the 960x321 viewport!
    radius = 18.0 + t * 182.0
    thickness = 16.0 + t * 24.0
    trailing_glow = max(0.0, 1.0 - t * 0.72)
    pixels = []
    for y in range(gh):
        dy = (y - scy) * 1.15
        row = []
        for x in range(gw):
            dx = x - scx
            dist = sqrt(dx * dx + dy * dy)
            diff = dist - radius
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            if abs(diff) <= thickness:
                # Incandescent sweeping wavefront crest + slight shimmering fBm ripple.
                ang = atan2(dy, dx)
                ripple = (_vnoise(cos(ang) * 4.0 + 3.0, sin(ang) * 4.0 + stage_idx * 0.7, 131) - 0.5) * 0.25
                band = max(0.0, 1.0 - abs(diff) / thickness)
                edge = band ** 1.25 + ripple * band * 0.5
                alpha = _clamp_byte(min(1.0, edge * 1.15) * (235 - t * 65) + bayer * 34)
                if alpha > 24:
                    r = _clamp_byte(226 + 29 * band)
                    g = _clamp_byte(234 + 21 * band)
                    b = _clamp_byte(210 + 45 * band)
                    row.append((r, g, b, alpha))
                else:
                    row.append((0, 0, 0, 0))
            elif diff < -thickness and trailing_glow > 0.08:
                # Radiant luminous afterglow sweeping the entire interior of the arena.
                fall = max(0.0, 1.0 + (diff + thickness) / (thickness * 3.8))
                alpha = _clamp_byte(fall * trailing_glow * 120 + bayer * 26)
                if alpha > 20:
                    row.append((255, 246, 206, alpha))
                else:
                    row.append((0, 0, 0, 0))
            else:
                row.append((0, 0, 0, 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo



def load_battle_sprite(canvas, cache, path):
    """Load and cache a crisp PNG battle VFX sprite from assets/battle/crescendo/."""
    key = ("battle_sprite", str(path))
    if key not in cache:
        cache[key] = tk.PhotoImage(master=canvas, file=str(path))
    return cache[key]


def spectral_waves(canvas, cache, frame=0, width=384, height=64, fade_step=0, fade_steps=5):
    """Layered curling spectral ocean waves ebbing beneath the phantom ship."""
    frame_idx = frame % 4
    width = _snap(width, 48, 96)
    height = _snap(height, 16, 48)
    fade_idx = max(0, min(fade_steps, int(fade_step)))
    key = ("spectral_waves", frame_idx, width, height, fade_idx, fade_steps)
    if key in cache:
        return cache[key]
    gw, gh = width // 2, height // 2
    phase = frame_idx * tau / 4.0
    fade_t = fade_idx / float(fade_steps) if fade_steps > 0 else 0.0
    # Three rolling depth layers (back darkest -> front brightest foam crest).
    layers = (
        # (base_y_frac, amp, freq, phase_mult, foam_band, body_rgb, crest_rgb, foam_rgb)
        (0.42, 0.14, 2.3,  1.0, 0.10, (12, 34, 48),  (32, 92, 108),  (118, 212, 216)),
        (0.58, 0.16, 3.1, -1.0, 0.12, (16, 48, 66),  (50, 146, 152), (168, 240, 236)),
        (0.75, 0.14, 4.0,  1.0, 0.13, (22, 66, 82),  (86, 198, 194), (228, 255, 250)),
    )
    pixels = []
    for y in range(gh):
        v = y / max(1, gh - 1)
        row = []
        for x in range(gw):
            u = x / max(1, gw - 1)
            # Soft horizontal fade so the waves ebb organically out of the mist on both ends.
            edge_x = sin(u * 3.14159) ** 0.52
            if edge_x < 0.08:
                row.append((0, 0, 0, 0))
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            out = None
            for li, (base_v, amp, freq, pm, foam_h, body_c, crest_c, foam_c) in enumerate(layers):
                # Subtle asymmetric wave crest curling leftward toward the enemy shore!
                ang = u * tau * freq + phase * pm + li * 1.4
                curl = sin(ang) + 0.32 * sin(ang * 2.0 - 0.6)
                chop = (_vnoise(u * 12.0 + frame_idx * 0.8 + li * 3.0, li * 2.5, 311) - 0.5) * 0.12
                top_v = base_v - (amp * curl * 0.55 + chop) * (0.55 + 0.45 * edge_x)
                bottom_v = min(1.0, base_v + 0.34 - (1.0 - edge_x) * 0.16)
                if top_v <= v <= bottom_v:
                    depth = (v - top_v) / max(0.08, bottom_v - top_v)
                    if v - top_v < foam_h * (0.65 + 0.55 * max(0.0, curl)):
                        col = foam_c if (v - top_v < foam_h * 0.50 or bayer > 0.05) else crest_c
                        alpha = _clamp_byte(edge_x * 238 + bayer * 26)
                    elif depth < 0.46:
                        # Shimmering translucent sea-glass band just below the foam lip.
                        shimmer = _vnoise(u * 14.0 - frame_idx * 0.9, v * 10.0, 337)
                        col = foam_c if (shimmer > 0.72 and depth < 0.24) else crest_c
                        alpha = _clamp_byte(edge_x * 212 + bayer * 28)
                    else:
                        col = body_c if (depth > 0.66 or bayer < -0.04) else crest_c
                        alpha = _clamp_byte(edge_x * (1.0 - (depth - 0.46) * 0.65) * 205 + bayer * 26)
                    if alpha > 24:
                        if fade_idx > 0:
                            erode = ((_BAYER_4[y & 3][x & 3] + 0.5) / 16.0) * 0.54 + _vnoise(x / 6.0, y / 5.0 - fade_t, 353) * 0.46
                            if erode < fade_t * 1.12:
                                continue
                            glow = min(1.0, fade_t * 0.85)
                            col = (
                                _clamp_byte(col[0] + (148 - col[0]) * glow),
                                _clamp_byte(col[1] + (242 - col[1]) * glow),
                                _clamp_byte(col[2] + (236 - col[2]) * glow),
                            )
                            alpha = _clamp_byte(alpha * (1.0 - fade_t * 0.42))
                        out = (*col, alpha)
            row.append(out if out is not None else (0, 0, 0, 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo




def abyssal_trench_water(canvas, cache, frame=0, swell=3, mode="deep"):
    """Full-width 960x148 flooded midnight ocean surface across the entire lower battlefield.

    `swell` 0..3 controls tide rise/ebbing; `mode` in ("deep", "gold", "maelstrom")
    shifts underwater caustics and surface reflections dynamically with the payoff!
    """
    frame_idx = frame % 4
    swell_idx = max(0, min(3, int(swell)))
    mode_key = mode if mode in ("deep", "gold", "maelstrom") else "deep"
    key = ("abyssal_trench_water", frame_idx, swell_idx, mode_key)
    if key in cache:
        return cache[key]
    gw, gh = 240, 37  # scaled x4 -> 960x148 crisp pixel-art ocean floor (ultra-fast 8,880 cells!)
    phase = frame_idx * (tau / 4.0)
    reach = (0.42, 0.72, 0.92, 1.0)[swell_idx]
    top_horizon = (1.0 - reach) * 0.65

    if mode_key == "gold":
        ramp = (
            (10, 20, 36),
            (20, 44, 62),
            (58, 76, 68),
            (138, 118, 56),
            (218, 178, 78),
            (255, 238, 156),
        )
    elif mode_key == "maelstrom":
        ramp = (
            (6, 8, 18),
            (14, 22, 42),
            (24, 46, 70),
            (46, 98, 118),
            (98, 182, 192),
            (188, 246, 244),
        )
    else:
        ramp = (
            (7, 14, 26),
            (13, 30, 48),
            (22, 56, 76),
            (42, 108, 124),
            (96, 186, 192),
            (196, 248, 244),
        )

    pixels = []
    for y in range(gh):
        v = y / max(1, gh - 1)  # 0 at horizon (y~173), 1 at screen bottom (y~321)
        row = []
        for x in range(gw):
            u = x / max(1, gw - 1)
            # Rolling horizon swell silhouette
            hor = top_horizon + 0.045 * sin(u * tau * 3.0 + phase) + 0.025 * cos(u * tau * 5.0 - phase)
            if v < hor:
                row.append((0, 0, 0, 0))
                continue
            depth = (v - hor) / max(0.08, 1.0 - hor)
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5

            # Perspective wave frequency (tighter near horizon, broader near foreground!)
            persp = 0.45 + depth * 1.45
            pull = -phase if mode_key != "maelstrom" else (-phase * 1.5 + abs(u - 0.31) * 8.0)
            w1 = sin(u * 26.0 / persp + v * 19.0 + pull)
            w2 = cos(u * 41.0 / persp - v * 14.0 - phase * 1.2)
            caustic = _vnoise(u * 14.0 + frame_idx * 0.6, v * 8.0 - frame_idx * 0.4, 733)

            crest = max(0.0, (w1 * 0.58 + w2 * 0.42))
            val = 0.14 + (1.0 - depth) * 0.16 + crest * 0.44 + (caustic - 0.5) * 0.24
            # Bright breaking shoreline foam right along the flooded horizon!
            if v - hor < 0.075:
                val += 0.38 * (1.0 - (v - hor) / 0.075)
            # Warm sovereign gold shimmer column on chest/party side in "gold" mode
            if mode_key == "gold" and u > 0.46:
                shimmer_band = max(0.0, 1.0 - abs(u - 0.66) / 0.28)
                val += shimmer_band * (0.20 + crest * 0.26)
            # Dark maelstrom depression on enemy side in "maelstrom" mode
            if mode_key == "maelstrom":
                vd = sqrt(((u - 0.31) * 2.4) ** 2 + ((depth - 0.48) * 1.3) ** 2)
                if vd < 0.75:
                    val -= (0.75 - vd) * 0.36

            idx = max(0.0, min(1.0, val)) * (len(ramp) - 1) + bayer * 0.68
            ci = max(0, min(len(ramp) - 1, round(idx)))
            edge_fade = min(1.0, (v - hor) / 0.09)
            alpha = _clamp_byte((165 + depth * 72) * reach * edge_fade + bayer * 24)
            row.append((*ramp[ci], alpha if alpha > 22 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo



def maelstrom_astrolabe(canvas, cache, frame=0, locked=False):
    """3D perspective-foreshortened Mariner's Astrolabe & Whirlpool on the flooded enemy floor."""
    frame_idx = frame % 4
    lock_flag = bool(locked)
    key = ("maelstrom_astrolabe", frame_idx, lock_flag)
    if key in cache:
        return cache[key]
    gw, gh = 192, 66  # scaled x2 -> 384x132 elliptical floor projection
    cx, cy = gw * 0.5, gh * 0.52
    rx, ry = gw * 0.47, gh * 0.44
    # Needle sweeps wildly across 4 angles, then SNAPS locked along the enemy line!
    needle_ang = -0.18 if lock_flag else (frame_idx * (tau / 4.0) * 0.85 + 0.42)
    c_na, s_na = cos(needle_ang), sin(needle_ang)

    pixels = []
    for y in range(gh):
        dy = (y - cy) / ry
        row = []
        for x in range(gw):
            dx = (x - cx) / rx
            r = sqrt(dx * dx + dy * dy)
            if r > 1.08:
                row.append((0, 0, 0, 0))
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            ang = atan2(dy, dx)

            # 1. Razor-sharp 3D-foreshortened spinning Mariner's Needle!
            along = dx * c_na + dy * s_na
            perp = -dx * s_na + dy * c_na
            needle_w = max(0.012, 0.095 * (1.0 - min(1.0, abs(along) / 0.98)))
            if abs(along) < 0.98 and abs(perp) < needle_w:
                if lock_flag or along > 0:
                    col = (242, 255, 252) if perp >= 0 else (92, 214, 212)
                else:
                    col = (186, 152, 236) if perp >= 0 else (78, 56, 132)
                row.append((*col, 245))
                continue

            # 2. Foreshortened antique-brass & sea-glass astrolabe bezel rings + cardinal rune ticks!
            on_outer = 0.88 <= r <= 0.98
            on_inner = 0.56 <= r <= 0.62
            cardinal_tick = (0.76 <= r <= 0.98) and (abs(cos(ang * 4.0)) > 0.97)
            if on_outer or on_inner or cardinal_tick:
                if cardinal_tick or (lock_flag and on_outer):
                    col = (196, 252, 246) if (dy < 0 or lock_flag) else (98, 206, 202)
                else:
                    # 3D rim shading (front +dy brighter catch-light, back -dy antique tarnished brass)
                    col = (212, 174, 92) if (dy > 0.1 and bayer > -0.1) else (126, 98, 48) if dy > -0.3 else (66, 56, 40)
                row.append((*col, 232))
                continue

            # 3. Churning abyssal whirlpool spiral funnel inside the astrolabe!
            spiral = sin(ang * 3.0 + r * 13.0 - frame_idx * (tau / 4.0))
            turb = _vnoise(dx * 5.0 + frame_idx * 0.7, dy * 5.0 - frame_idx * 0.7, 811)
            funnel = (1.0 - r) * 0.65 + spiral * 0.24 + (turb - 0.5) * 0.24
            if r < 0.14:
                # Deep pitch-black vortex eye with glowing core pinpoint
                col = (224, 255, 252) if r < 0.05 else (8, 10, 22)
                row.append((*col, 235))
            else:
                vortex_ramp = (
                    (8, 10, 24),
                    (20, 26, 54),
                    (36, 62, 92),
                    (64, 134, 152),
                    (146, 232, 228),
                )
                ci = max(0, min(len(vortex_ramp) - 1, round(max(0.0, min(1.0, funnel)) * (len(vortex_ramp) - 1) + bayer * 0.65)))
                alpha = _clamp_byte((1.0 - (r / 1.08) ** 2.2) * 215 + bayer * 26)
                row.append((*vortex_ramp[ci], alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo




def abyssal_waterspout(canvas, cache, frame=0, stage=0):
    """Towering 168x288 FF6-Leviathan-style roaring dark-water & sea-foam geyser column."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))  # 0=surging up, 1=full roaring torrent, 2=shattering spray
    key = ("abyssal_waterspout", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 84, 144
    phase = frame_idx * (tau / 3.0)
    ramp = (
        (10, 16, 34),     # abyssal midnight water core
        (22, 38, 68),     # deep trench indigo
        (32, 78, 108),    # churning pelagial teal
        (68, 146, 168),   # foaming sea-glass torrent
        (152, 228, 234),  # bright aerated spray
        (238, 254, 255),  # blinding whitewater crest
    )
    top_cut = (0.34, 0.02, 0.08)[stage_idx]
    thin = 0.28 if stage_idx == 2 else 0.0

    pixels = []
    for y in range(gh):
        v = y / max(1, gh - 1)  # 0 top, 1 base
        row = []
        for x in range(gw):
            u = (x - gw * 0.5) / (gw * 0.5)  # -1..1
            # Jagged rounded foaming geyser crown on stage 0/2 (never a flat horizontal cut!)
            crown_noise = _vnoise(u * 4.5 + frame_idx * 1.3, 2.0, 863)
            local_top = top_cut + (0.16 * (u * u) + (0.5 - crown_noise) * 0.11 if stage_idx != 1 else 0.0)
            if v < local_top:
                row.append((0, 0, 0, 0))
                continue
            # Hourglass geyser profile: wide roaring base cauldron, tight twisting column, flaring spray crown!
            flare_base = max(0.0, (v - 0.72) / 0.28) ** 1.4 * 0.52
            flare_top = max(0.0, (0.28 - (v - local_top)) / 0.28) ** 1.5 * 0.28
            half_w = 0.38 + flare_base + flare_top
            turb = _fbm(u * 3.8 + phase * 0.4, v * 7.5 + phase * 1.1, 853)
            edge_dist = abs(u + 0.08 * sin(v * 14.0 - phase * 2.0)) / half_w
            density = (1.06 - edge_dist) + (turb - 0.5) * 0.48 - thin
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            if density <= 0.06:
                # Scattered outer pixel water droplets torn off the roaring column!
                if stage_idx >= 1 and -0.22 < density <= 0.06 and _hash2(x + frame_idx * 7, y, 877) > 0.86:
                    row.append((182, 244, 246, 220))
                else:
                    row.append((0, 0, 0, 0))
                continue

            # Helical upward water ribbons wrapping the geyser in 3D!
            helix = sin(u / max(0.2, half_w) * 3.4 + v * 18.0 + phase * 2.0) * 0.5 + 0.5
            foam = (0.30 if v > 0.82 or (v - top_cut) < 0.14 else 0.0)
            shade = 0.18 + helix * 0.46 + turb * 0.28 + foam + (0.16 if edge_dist > 0.72 else 0.0)
            ci = max(0, min(len(ramp) - 1, round(min(1.0, shade) * (len(ramp) - 1) + bayer * 0.68)))
            alpha = _clamp_byte(min(1.0, density * 1.8) * (246 if stage_idx < 2 else 198) + bayer * 28)
            row.append((*ramp[ci], alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo




def treasure_relic(canvas, cache, kind=0, spin=0):
    """Crisp, jewel-scale 16-bit pixel treasure sprites (coins, rubies, emeralds, chalices)."""
    k_idx = kind % 4
    s_idx = spin % 4
    key = ("treasure_relic", k_idx, s_idx)
    if key in cache:
        return cache[key]

    O = (0, 0, 0, 0)
    K = (24, 16, 18, 255)
    if k_idx == 0:
        # Crisp 14x14 (7x7 x2) spinning sovereign gold coin!
        D, M, L, W = (146, 92, 24, 255), (214, 154, 42, 255), (252, 214, 86, 255), (255, 252, 224, 255)
        if s_idx == 0:
            pixels = [
                [O, O, K, K, K, O, O],
                [O, K, W, L, M, K, O],
                [K, W, L, D, L, M, K],
                [K, L, D, L, D, M, K],
                [K, M, L, D, M, D, K],
                [O, K, M, M, D, K, O],
                [O, O, K, K, K, O, O],
            ]
        elif s_idx in (1, 3):
            pixels = [
                [O, O, K, K, K, O, O],
                [O, K, W, L, K, O, O],
                [O, K, L, M, D, K, O],
                [O, K, L, D, D, K, O],
                [O, K, M, M, D, K, O],
                [O, O, K, D, K, O, O],
                [O, O, O, K, O, O, O],
            ]
        else:
            pixels = [
                [O, O, O, K, O, O, O],
                [O, O, K, W, K, O, O],
                [O, O, K, L, K, O, O],
                [O, O, K, L, K, O, O],
                [O, O, K, M, K, O, O],
                [O, O, K, D, K, O, O],
                [O, O, O, K, O, O, O],
            ]
        photo = _make_photo(canvas, 7, 7, pixels, scale=2)
    elif k_idx in (1, 2):
        # Faceted 14x14 ruby or sea-emerald diamond cut gem!
        if k_idx == 1:
            D, M, L, W = (118, 18, 42, 255), (196, 38, 68, 255), (252, 98, 124, 255), (255, 232, 238, 255)
        else:
            D, M, L, W = (18, 92, 84, 255), (38, 168, 148, 255), (108, 238, 212, 255), (232, 255, 248, 255)
        pixels = [
            [O, O, O, K, O, O, O],
            [O, O, K, W, K, O, O],
            [O, K, W, L, M, K, O],
            [K, L, L, M, M, D, K],
            [O, K, M, M, D, K, O],
            [O, O, K, D, K, O, O],
            [O, O, O, K, O, O, O],
        ]
        photo = _make_photo(canvas, 7, 7, pixels, scale=2)
    else:
        # Ornate 16x18 (8x9 x2) golden pirate chalice studded with a ruby!
        D, M, L, W, R = (134, 84, 24, 255), (206, 148, 42, 255), (250, 212, 86, 255), (255, 252, 224, 255), (236, 52, 78, 255)
        pixels = [
            [O, K, K, K, K, K, K, O],
            [K, W, L, M, M, D, K, O],
            [K, L, W, R, L, M, K, O],
            [O, K, L, M, M, K, O, O],
            [O, O, K, W, M, K, O, O],
            [O, O, O, K, M, O, O, O],
            [O, O, K, L, M, K, O, O],
            [O, K, W, L, M, D, K, O],
            [O, K, K, K, K, K, K, O],
        ]
        photo = _make_photo(canvas, 8, 9, pixels, scale=2)

    cache[key] = photo
    return photo


def _read_rgba_png(path):
    """Read raw RGBA pixels from our filter=0 battle PNG sprites."""
    with open(path, "rb") as f:
        data = f.read()
    pos = 8
    idat = bytearray()
    w = h = 0
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        tag = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            w, h = struct.unpack(">II", chunk[:8])
        elif tag == b"IDAT":
            idat.extend(chunk)
    raw = zlib.decompress(bytes(idat))
    stride = w * 4
    rows = []
    for y in range(h):
        off = y * (stride + 1) + 1
        row_bytes = raw[off:off + stride]
        rows.append([(row_bytes[x], row_bytes[x + 1], row_bytes[x + 2], row_bytes[x + 3])
                     for x in range(0, stride, 4)])
    return w, h, rows


def translucent_sprite(canvas, cache, path, opacity=0.72, tint_rgb=None):
    """Cache a spectral translucent tinted copy of a 2px battle PNG sprite."""
    op_bucket = max(0.2, min(1.0, round(opacity * 5) / 5.0))
    key = ("translucent_sprite", str(path), op_bucket, tint_rgb)
    if key in cache:
        return cache[key]
    src_key = ("rgba_src", str(path))
    if src_key not in cache:
        cache[src_key] = _read_rgba_png(path)
    w, h, src_rows = cache[src_key]
    gw, gh = w // 2, h // 2
    pixels = []
    for gy in range(gh):
        sy = gy * 2
        row = []
        for gx in range(gw):
            r, g, b, a = src_rows[sy][gx * 2]
            if a == 0:
                row.append((0, 0, 0, 0))
                continue
            if tint_rgb is not None:
                tr, tg, tb = tint_rgb
                r = _clamp_byte(r * 0.62 + tr * 0.38)
                g = _clamp_byte(g * 0.62 + tg * 0.38)
                b = _clamp_byte(b * 0.62 + tb * 0.38)
            na = _clamp_byte(a * op_bucket)
            row.append((r, g, b, na if na > 20 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo




def dissolved_sprite(canvas, cache, path, step=0, steps=6, tint_rgb=(255, 248, 208)):
    """Gracefully turn a 2px pixel sprite into rising tinted mist or holy light.

    Step 0 returns the original sprite; steps 1..steps erode from outer wisps
    and base upward via Bayer + fBm dithering while shifting remaining pixels
    toward `tint_rgb`.
    """
    idx = max(0, min(steps, int(step)))
    if idx == 0:
        return load_battle_sprite(canvas, cache, path)
    key = ("dissolved_sprite", str(path), idx, steps, tint_rgb)
    if key in cache:
        return cache[key]
    src_key = ("rgba_src", str(path))
    if src_key not in cache:
        cache[src_key] = _read_rgba_png(path)
    w, h, src_rows = cache[src_key]
    tr, tg, tb = tint_rgb
    t = idx / float(steps)
    gw, gh = w // 2, h // 2
    pixels = []
    for gy in range(gh):
        sy = gy * 2
        v = gy / max(1, gh - 1)  # 0 top, 1 base
        row = []
        for gx in range(gw):
            sx = gx * 2
            r, g, b, a = src_rows[sy][sx]
            if a == 0:
                row.append((0, 0, 0, 0))
                continue
            bayer = (_BAYER_4[gy & 3][gx & 3] + 0.5) / 16.0
            drift_noise = _vnoise(gx / 7.5, gy / 7.5 - t * 1.4, 151)
            height_bias = (1.0 - v) * 0.28
            survival = (bayer * 0.52 + drift_noise * 0.48 + height_bias) - t * 1.18
            if survival < 0.0:
                row.append((0, 0, 0, 0))
                continue
            glow = min(1.0, max(0.0, t * 1.12 + (0.22 - survival) * 1.8))
            nr = _clamp_byte(r + (tr - r) * glow)
            ng = _clamp_byte(g + (tg - g) * glow)
            nb = _clamp_byte(b + (tb - b) * glow)
            if survival < 0.16:
                na = _clamp_byte(a * (0.42 + survival / 0.16 * 0.58) * (1.0 - t * 0.35))
            else:
                na = _clamp_byte(a * (1.0 - t * 0.24))
            row.append((nr, ng, nb, na if na > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo




def colossal_explosion(canvas, cache, stage=0):
    """Monumental 520x292 pixel-art inferno covering the entire enemy-side map."""
    stage_idx = max(0, min(3, int(stage)))
    key = ("colossal_explosion", stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 260, 146
    cx, cy = gw * 0.50, gh * 0.60
    palette = (
        (16, 10, 14),     # charred black soot rim
        (48, 14, 18),     # dark ash-crimson
        (122, 22, 18),    # deep blood-red
        (202, 56, 20),    # furnace orange
        (246, 128, 30),   # blazing amber
        (255, 198, 72),   # searing gold
        (255, 244, 178),  # incandescent yellow-white
        (255, 254, 242),  # blinding core
    )
    grow = (0.84, 1.00, 1.06, 1.10)[stage_idx]
    cool = (0.0, 0.05, 0.24, 0.50)[stage_idx]
    phase = stage_idx * 1.7
    # Wide multi-lobe silhouette spanning the full enemy half, unified around ONE central core!
    lobes = (
        (0.00, -0.08, 0.66 * grow, 0.84 * grow),
        (-0.52 * grow, 0.14, 0.52 * grow, 0.56 * grow),
        (0.52 * grow, 0.14, 0.52 * grow, 0.56 * grow),
        (-0.34 * grow, -0.26, 0.48 * grow, 0.56 * grow),
        (0.34 * grow, -0.26, 0.48 * grow, 0.56 * grow),
    )
    pixels = []
    for y in range(gh):
        ny = (y - cy) / (gh * 0.50)
        row = []
        for x in range(gw):
            nx = (x - cx) / (gw * 0.47)
            if ny > 0.76:
                row.append((0, 0, 0, 0))
                continue
            turb = (_vnoise(nx * 5.2 + phase, ny * 5.2 - phase * 0.6, 251) - 0.5) * 0.34
            swirl = (_vnoise(nx * 10.5 - phase, ny * 10.5 + phase, 257) - 0.5) * 0.24
            grit = (_hash2(x // 2 + stage_idx * 5, y // 2 - stage_idx * 3, 263) - 0.5) * 0.22
            best = -1.0
            for lx, ly, rx, ry in lobes:
                dx = (nx - lx) / max(0.1, rx)
                dy = (ny - ly) / max(0.1, ry)
                d = sqrt(dx * dx + dy * dy)
                val = 1.0 - d + turb + grit * 0.5 + (-dy * 0.08 if dy < 0 else 0.0)
                if val > best:
                    best = val
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            if best >= 0.0:
                # Single unified central furnace core + boiling cauliflower flame fissures!
                core_d = sqrt((nx * 0.78) ** 2 + ((ny + 0.04) * 0.92) ** 2)
                heat = (1.14 - core_d * 0.96) + best * 0.24 + turb * 1.10 + swirl * 0.85 + grit * 0.70 - cool
                if 0.06 < best < 0.18 and stage_idx <= 2:
                    heat += 0.15
                heat = max(0.0, min(1.0, heat))
                idx = heat * (len(palette) - 1) + bayer * 0.72
                ci = max(0, min(len(palette) - 1, round(idx)))
                alpha = 255 if best > 0.07 else _clamp_byte(185 + best * 900 + bayer * 28)
                row.append((*palette[ci], alpha))
            elif best > -0.14:
                fade = (best + 0.14) / 0.14
                alpha = _clamp_byte(fade * 140 + bayer * 30)
                if alpha > 26:
                    ember_col = (44, 18, 18) if stage_idx >= 2 else (196, 56, 20)
                    row.append((*ember_col, alpha))
                else:
                    row.append((0, 0, 0, 0))
            else:
                row.append((0, 0, 0, 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo




def billowing_black_smoke(canvas, cache, stage=0, epicenter_x=260, sea_mist=False):
    """Full-screen 960x320 pixel-art smoke billowing out from the blast across the whole screen."""
    stage_idx = max(0, min(7, int(stage)))
    epi_bucket = _snap(epicenter_x, 48, 192)
    key = ("billowing_black_smoke", stage_idx, epi_bucket, bool(sea_mist))
    if key in cache:
        return cache[key]
    gw, gh = 480, 160
    field_key = ("black_smoke_field", epi_bucket)
    if field_key not in cache:
        ex = epi_bucket / 2.0
        ey = 104.0
        field = []
        for y in range(gh):
            dy = (y - ey) / 155.0
            y_norm = y / float(gh - 1)
            row = []
            for x in range(gw):
                dx = (x - ex) / 340.0
                rad = sqrt(dx * dx + dy * dy)
                c1 = _vnoise(x / 26.0, y / 20.0, 401)
                c2 = _vnoise(x / 11.0 + 3.7, y / 9.5 - 2.1, 419)
                c3 = _vnoise(x / 4.5 - 1.3, y / 4.5 + 5.2, 433)
                puff = c1 * 0.50 + c2 * 0.34 + c3 * 0.16
                shade = max(0.0, min(1.0, (1.0 - y_norm) * 0.22 + c2 * 0.52 + c3 * 0.30 - abs(c1 - 0.5) * 0.28))
                row.append((rad, puff, shade, y_norm))
            field.append(row)
        cache[field_key] = field

    field = cache[field_key]
    if sea_mist:
        smoke_palette = (
            (8, 14, 24),
            (14, 28, 42),
            (22, 46, 62),
            (36, 70, 86),
            (54, 102, 114),
            (88, 148, 152),
        )
        ember_palette = (
            (24, 54, 72),
            (46, 102, 118),
            (84, 178, 182),
            (148, 232, 224),
        )
    else:
        smoke_palette = (
            (6, 5, 9),        # abyssal soot crevice
            (13, 11, 17),     # deep pitch tar-smoke
            (22, 19, 27),     # dense black gun-smoke body
            (34, 30, 40),     # rolling dark charcoal billow
            (48, 43, 55),     # dark slate-ash cloud crown
            (65, 57, 69),     # upper smoke rim highlight
        )
        ember_palette = (
            (38, 16, 18),
            (88, 26, 18),
            (152, 50, 20),
            (212, 92, 28),
        )
    expanding = stage_idx <= 4
    front = (0.30, 0.50, 0.74, 1.02, 1.52)[stage_idx] if expanding else 1.55
    thin_base = (0.0, 0.0, 0.0, 0.0, 0.0, 0.78, 0.48, 0.20)[stage_idx]
    drift_x = stage_idx * 3
    pixels = []
    for y in range(gh):
        f_row = field[y]
        row = []
        for x in range(gw):
            sx = x - drift_x if x >= drift_x else 0
            rad, puff, shade, y_norm = f_row[sx]
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            if expanding:
                # Leave a fiery window at the blast center on stage 0 so smoke erupts AROUND the fireball!
                density = front - rad + (puff - 0.5) * 0.36
                if stage_idx == 0 and rad < 0.22:
                    density -= (0.22 - rad) * 1.4
                if density <= 0.0:
                    row.append((0, 0, 0, 0))
                    continue
                edge_alpha = min(1.0, density / 0.14)
                alpha = _clamp_byte(edge_alpha * 252 + bayer * 34)
            else:
                density = thin_base + (puff - 0.5) * 0.64 - y_norm * 0.20
                if density <= 0.04:
                    row.append((0, 0, 0, 0))
                    continue
                alpha = _clamp_byte(min(1.0, density * 1.30) * 246 + bayer * 38)

            if alpha <= 24:
                row.append((0, 0, 0, 0))
                continue

            if stage_idx <= 2 and rad < 0.44 and puff > 0.46:
                e_heat = (1.0 - rad / 0.44) * (0.68 - stage_idx * 0.22) * puff
                if e_heat > 0.16:
                    ei = max(0, min(len(ember_palette) - 1, round(e_heat * (len(ember_palette) - 1) + bayer * 0.6)))
                    row.append((*ember_palette[ei], alpha))
                    continue

            idx = shade * (len(smoke_palette) - 1) + bayer * 0.68
            ci = max(0, min(len(smoke_palette) - 1, round(idx)))
            row.append((*smoke_palette[ci], alpha))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def sumpmaw_holo_lighting(canvas, cache, frame=0, width=960, height=320, cx=250, cy=208):
    """Full-room iridescent Granina holo-prism lighting wash for Sumpmaw's ultimate."""
    frame_idx = frame % 4
    key = ("sumpmaw_holo_lighting", frame_idx, width, height, cx, cy)
    if key in cache:
        return cache[key]
    gw, gh = width // 4, height // 4
    scx, scy = cx / 4.0, cy / 4.0
    phase = frame_idx * (tau / 4.0)
    # Holographic prism spectrum anchored around Granina crimson-ruby!
    holo_ramp = (
        (238, 44, 52),    # Granina ruby-red
        (255, 118, 72),   # fiery coral-amber
        (255, 212, 112),  # warm prism gold
        (114, 242, 224),  # iridescent holo cyan-mint
        (168, 112, 246),  # prism violet-orchid
        (246, 68, 134),   # electric magenta-rose
        (238, 44, 52),    # loop smoothly back to Granina ruby-red!
    )
    pixels = []
    for y in range(gh):
        row = []
        for x in range(gw):
            u = x / max(1, gw - 1)
            v = y / max(1, gh - 1)
            dx = (x - scx) / 60.0
            dy = (y - scy) / 48.0
            dist = sqrt(dx * dx + dy * dy)
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5

            # Sweeping diagonal holographic foil shimmer bands across the entire room!
            band = (u * 2.1 + v * 0.9 - frame_idx * 0.28 + sin(v * 6.0 + phase) * 0.08) % 1.0
            foil = max(0.0, abs(sin((u * 7.5 - v * 4.5) * 1.4 + phase)) ** 3)
            # Radial Granina ruby glow emanating from Sumpmaw's throat & lit spots
            radial = max(0.0, 1.0 - dist / 2.2) ** 1.4
            pulse = 0.55 + 0.45 * foil
            val = max(0.0, min(1.0, (foil * 0.56 + radial * 0.52) * pulse))
            if val < 0.08:
                row.append((0, 0, 0, 0))
                continue
            # Cycle smoothly through the holographic rainbow anchored heavily in crimson/gold!
            spec_t = (band * 0.85 + radial * 0.15) % 1.0
            rgb = _sample_ramp(holo_ramp, spec_t)
            # Blend core right near Sumpmaw warmer toward Granina crimson
            if dist < 0.85:
                mix = (1.0 - dist / 0.85) * 0.55
                rgb = (
                    _clamp_byte(rgb[0] + (255 - rgb[0]) * mix),
                    _clamp_byte(rgb[1] + (64 - rgb[1]) * mix),
                    _clamp_byte(rgb[2] + (56 - rgb[2]) * mix),
                )
            alpha = _clamp_byte((val * 128 + radial * 44) + bayer * 26)
            row.append((*rgb, alpha if alpha > 18 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


def gale_front(canvas, cache, frame=0):
    """Colossal curved wall of raging sea-storm wind (360x288 logical px, moving left)."""
    frame_idx = frame % 4
    key = ("gale_front", frame_idx)
    if key in cache:
        return cache[key]
    gw, gh = 180, 144
    phase = frame_idx * (tau / 4.0)
    wind_ramp = (
        (18, 44, 62),     # deep storm shadow teal
        (36, 94, 114),    # churning gale slate-cyan
        (78, 166, 178),   # brisk wind body
        (146, 224, 228),  # bright rushing sea-air
        (214, 248, 250),  # roaring pressure foam
        (252, 255, 255),  # razor white wind crest
    )
    pixels = []
    for y in range(gh):
        v = y / max(1, gh - 1)  # 0 top, 1 bottom
        vn = (v - 0.52) * 2.0   # -1..1 vertically centered slightly low
        # Bowing crescent wind-wall leading edge (bows forward/left in the middle!)
        bow_x = 0.28 + 0.16 * (vn * vn)
        row = []
        for x in range(gw):
            u = x / max(1, gw - 1)  # 0 left (leading edge), 1 right (trailing tail)
            if u < bow_x - 0.10:
                row.append((0, 0, 0, 0))
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            # Turbulent tattered ribbons tearing rightward behind the bowing front
            shear = _fbm(u * 4.5 + phase * 0.7, v * 8.5 - phase * 0.35, 907)
            curl = sin(v * 20.0 + u * 9.0 + phase) * 0.5 + 0.5
            streak = sin(v * 42.0 + shear * 4.0 - u * 6.0) * 0.5 + 0.5

            dist_lead = u - bow_x
            if dist_lead < 0.0:
                # Sharp feathering leading pressure edge
                edge = max(0.0, 1.0 + dist_lead / 0.10)
                density = edge * (0.72 + curl * 0.35)
                shade = 0.78 + edge * 0.22
            else:
                # Sweeping roaring body tapering into torn wind-ribbons toward trailing right side!
                tail_fade = max(0.0, 1.0 - dist_lead / (0.72 - 0.18 * (vn * vn)))
                rib_mask = 0.38 + streak * 0.42 + shear * 0.38
                density = tail_fade * rib_mask * 1.35
                # Bright pressure crest right behind the leading bow, deeper swirling eddies behind
                shade = (0.86 - min(0.68, dist_lead * 0.95)) + curl * 0.22 + (shear - 0.5) * 0.26

            # Soft vertical edge fade so top/bottom blend naturally into the battlefield borders
            vert_env = min(1.0, min(v, 1.0 - v) / 0.10)
            density *= vert_env
            if density <= 0.14:
                row.append((0, 0, 0, 0))
                continue
            ci = max(0, min(len(wind_ramp) - 1, round(max(0.0, min(1.0, shade)) * (len(wind_ramp) - 1) + bayer * 0.65)))
            alpha = _clamp_byte(min(1.0, density * 1.25) * 238 + bayer * 26)
            row.append((*wind_ramp[ci], alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def wind_shear_band(canvas, cache, frame=0, width=960, height=280):
    """Full-width racing horizontal wind-shear currents (Bayer-dithered retro gale)."""
    frame_idx = frame % 4
    key = ("wind_shear_band", frame_idx, width, height)
    if key in cache:
        return cache[key]
    gw, gh = width // 4, height // 4
    shift = frame_idx * 0.42
    wind_ramp = (
        (24, 58, 76),
        (56, 128, 144),
        (118, 206, 212),
        (204, 244, 246),
        (250, 255, 255),
    )
    pixels = []
    for y in range(gh):
        v = y / max(1, gh - 1)
        row = []
        for x in range(gw):
            u = x / max(1, gw - 1)
            # Multiple overlapping thin wind streams racing fast right-to-left
            w1 = _vnoise(u * 4.2 + shift * 2.2, v * 26.0, 919)
            w2 = _vnoise(u * 7.5 + shift * 3.1 + 3.7, v * 40.0 + 1.9, 929)
            ribbon = max(0.0, w1 - 0.50) * 2.2 + max(0.0, w2 - 0.56) * 2.0
            if ribbon <= 0.14:
                row.append((0, 0, 0, 0))
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            ci = max(0, min(len(wind_ramp) - 1, round(min(1.0, ribbon * 0.85) * (len(wind_ramp) - 1) + bayer * 0.65)))
            alpha = _clamp_byte(min(1.0, ribbon) * 185 + bayer * 26)
            row.append((*wind_ramp[ci], alpha if alpha > 22 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


def flood_tide_sheet(canvas, cache, frame=0, reach=4):
    """Luminous turquoise-jade restorative tide rolling in from behind the party (right -> left).

    `reach` 0..5 smoothly pushes the foaming wave edge across the party side and ebbs it back.
    """
    frame_idx = frame % 4
    reach_idx = max(0, min(5, int(reach)))
    key = ("flood_tide_sheet", frame_idx, reach_idx)
    if key in cache:
        return cache[key]
    gw, gh = 240, 44  # scaled x4 -> 960x176 crisp pixel tide surface
    phase = frame_idx * (tau / 4.0)
    # Leading edge u position (1.0 = far right behind caster, 0.28 = swept generously past party!)
    edge_base = (0.94, 0.80, 0.66, 0.52, 0.40, 0.29)[reach_idx]
    tide_ramp = (
        (12, 46, 74),     # clear deep harbor blue
        (22, 92, 124),    # luminous teal swell
        (46, 156, 174),   # translucent sea-glass turquoise
        (108, 212, 216),  # radiant healing aqua
        (186, 244, 242),  # aerated pearl foam
        (250, 255, 252),  # sunlit sea-spray crest
    )
    pixels = []
    for y in range(gh):
        v = y / max(1, gh - 1)  # 0 horizon, 1 bottom
        # Wave curves naturally forward near the center/bottom of the floor plane
        curve = -0.055 * sin(v * 3.14159)
        row = []
        for x in range(gw):
            u = x / max(1, gw - 1)
            # Organic curling foam tongues along the incoming wave front
            tongue = (sin(v * 14.0 + phase) * 0.028
                      + (_vnoise(v * 8.5, frame_idx * 0.9, 953) - 0.5) * 0.048)
            front_u = edge_base + curve + tongue
            if u < front_u - 0.02:
                row.append((0, 0, 0, 0))
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            # Gentle vertical feather right along the top waterline
            top_fade = min(1.0, v / 0.14)
            dist_front = u - front_u
            if dist_front < 0.048:
                # Bright curling pearl-white breaking foam lip!
                foam_t = 1.0 - max(0.0, dist_front) / 0.048
                val = 0.72 + foam_t * 0.28
                alpha = _clamp_byte((0.78 + 0.22 * foam_t) * 238 * top_fade + bayer * 26)
            else:
                # Perspective healing caustic ripples across the flooded tide sheet
                persp = 0.50 + v * 1.35
                w1 = sin(u * 32.0 / persp + v * 16.0 + phase)
                w2 = cos(u * 22.0 / persp - v * 21.0 - phase * 1.2)
                caustic = _vnoise(u * 13.0 + frame_idx * 0.65, v * 9.0, 967)
                crest = max(0.0, w1 * 0.56 + w2 * 0.44)
                val = 0.22 + (1.0 - v) * 0.12 + crest * 0.42 + (caustic - 0.5) * 0.22
                # Warm luminous shimmer pooling directly around the party zone (u ~ 0.68..0.88)
                if 0.60 < u < 0.92 and caustic > 0.66:
                    val += 0.22
                alpha = _clamp_byte((158 + v * 68) * top_fade + bayer * 24)
            if alpha <= 22:
                row.append((0, 0, 0, 0))
                continue
            ci = max(0, min(len(tide_ramp) - 1, round(max(0.0, min(1.0, val)) * (len(tide_ramp) - 1) + bayer * 0.66)))
            rgb = tide_ramp[ci]
            # Subtle pearl-gold healing sparkle specks on bright crests!
            if val > 0.88 and _hash2(x + frame_idx * 3, y, 977) > 0.92:
                rgb = (255, 250, 206)
            row.append((*rgb, alpha))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


def spinning_water_orb(canvas, cache, frame=0, radius=64):
    """Massive swirling, churning 3D sphere of deep ocean water & white-foam spiral bands."""
    frame_idx = frame % 4
    radius = _snap(radius, 16, 24)
    key = ("spinning_water_orb", frame_idx, radius)
    if key in cache:
        return cache[key]
    grid_r = max(12, radius // 2)
    pad = 5
    size = (grid_r + pad) * 2 + 1
    cx = cy = size // 2
    spin = frame_idx * (tau / 4.0)
    orb_ramp = (
        (8, 22, 54),      # abyssal ocean core
        (16, 56, 114),    # deep swirling cobalt
        (30, 118, 174),   # churning pelagic blue
        (78, 186, 228),   # luminous cyan current
        (168, 236, 252),  # aerated sea-foam spiral
        (246, 254, 255),  # blinding spray crest
    )
    pixels = []
    for y in range(size):
        dy = (y - cy) / grid_r
        row = []
        for x in range(size):
            dx = (x - cx) / grid_r
            dist = sqrt(dx * dx + dy * dy)
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            ang = atan2(dy, dx)
            if dist <= 1.0:
                nz = sqrt(max(0.0, 1.0 - dist * dist))
                # 3D longitude/latitude swirling water vortex currents!
                lon = ang + spin * 1.4 + dist * 4.8
                swirl1 = sin(lon * 3.0 + nz * 5.2 - spin)
                swirl2 = cos(lon * 2.0 - dy * 7.5 + spin * 1.5)
                turb = _fbm(dx * 3.4 + spin * 0.4, dy * 3.4 - spin * 0.3, 983)
                # Rim fresnel brightness + top-left moonlit catchlight
                rim = (1.0 - nz) ** 1.65 * 0.56
                spec = max(0.0, (-0.42 * dx - 0.52 * dy + 0.74 * nz)) ** 5 * 0.58
                val = 0.24 + (swirl1 * 0.30 + swirl2 * 0.22) + (turb - 0.5) * 0.28 + rim + spec
                ci = max(0, min(len(orb_ramp) - 1, round(max(0.0, min(1.0, val)) * (len(orb_ramp) - 1) + bayer * 0.66)))
                # Outer crisp white-cyan water corona rim
                alpha = 255 if dist < 0.90 else _clamp_byte(235 - (dist - 0.90) * 600 + bayer * 24)
                row.append((*orb_ramp[ci], max(180, alpha)))
            elif dist <= 1.24:
                # Whipping torn foam arcs flung radially off the spinning sphere!
                arc = sin(ang * 4.0 + spin * 2.0 - dist * 6.0)
                fade = 1.0 - (dist - 1.0) / 0.24
                if arc > 0.18 and fade > 0.1:
                    alpha = _clamp_byte(fade * (0.45 + arc * 0.55) * 210 + bayer * 28)
                    if alpha > 24:
                        row.append((*orb_ramp[4 if arc > 0.62 else 3], alpha))
                        continue
                row.append((0, 0, 0, 0))
            else:
                row.append((0, 0, 0, 0))
        pixels.append(row)
    photo = _make_photo(canvas, size, size, pixels, scale=2)
    cache[key] = photo
    return photo




def slack_water_pool(canvas, cache, stage=0):
    """Serene dead-calm mirror pool reflecting silver-blue twilight with subtle expanding ripple."""
    stage_idx = max(0, min(5, int(stage)))
    key = ("slack_water_pool", stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 240, 39  # scaled x4 -> 960x156 calm glass-like water plane
    pool_ramp = (
        (14, 28, 48),     # deep still twilight navy
        (24, 52, 82),     # hushed steel-blue mirror
        (46, 94, 132),    # cool reflected skylight
        (96, 158, 192),   # serene slate-cyan sheen
        (168, 222, 240),  # luminous pearl-mist reflection
        (236, 252, 255),  # razor-pure cleansing ripple crest
    )
    # Stages 0..1 fade in; 2..3 expand a pure cleansing ripple across the mirror; 4..5 fade calm.
    fade = (0.52, 0.88, 1.0, 1.0, 0.72, 0.34)[stage_idx]
    ring_r = (0.0, 0.0, 0.28, 0.62, 0.90, 1.12)[stage_idx]
    ring_cx, ring_cy = 0.76, 0.56  # radiates cleanly outward from the Tidecaller!
    pixels = []
    for y in range(gh):
        v = y / max(1, gh - 1)
        row = []
        for x in range(gw):
            u = x / max(1, gw - 1)
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            # Soft glassy horizontal sky reflection streaks (mirror stillness, zero chop!)
            streak = _vnoise(u * 6.0, v * 20.0, 1009)
            base_val = 0.16 + (1.0 - v) * 0.36 + (streak - 0.5) * 0.16
            if v < 0.08:
                base_val += (0.08 - v) / 0.08 * 0.36
            # Single razor-clean expanding concentric cleansing ring!
            if ring_r > 0.0:
                dx = (u - ring_cx) * 1.45
                dy = (v - ring_cy) * 0.52
                dist = sqrt(dx * dx + dy * dy)
                band = max(0.0, 1.0 - abs(dist - ring_r) / 0.06)
                band2 = max(0.0, 1.0 - abs(dist - (ring_r - 0.14)) / 0.035) * 0.6
                base_val = min(1.0, base_val + band * 0.72 + band2 * 0.48)
            edge_y = min(1.0, v / 0.14)
            alpha = _clamp_byte((162 + v * 58) * fade * edge_y + bayer * 22)
            if alpha <= 20:
                row.append((0, 0, 0, 0))
                continue
            ci = max(0, min(len(pool_ramp) - 1, round(max(0.0, min(1.0, base_val)) * (len(pool_ramp) - 1) + bayer * 0.62)))
            row.append((*pool_ramp[ci], alpha))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


def dark_fissure_floor(canvas, cache, stage=0, cx=310):
    """Razor-sharp branching obsidian floor fissures bleeding violet & crimson abyss light."""
    stage_idx = max(0, min(3, int(stage)))
    cx_b = _snap(cx, 48, 192)
    key = ("dark_fissure_floor", stage_idx, cx_b)
    if key in cache:
        return cache[key]
    gw, gh = 240, 34  # scaled x4 -> 960x136 arena floor plane
    scx = cx_b / 4.0
    scy = 19.0
    reach_x = (36.0, 56.0, 118.0, 168.0)[stage_idx]
    reach_y = (8.0, 12.0, 18.0, 22.0)[stage_idx]
    core_power = (0.30, 0.62, 1.00, 0.76)[stage_idx]
    # Primary & secondary angular tectonic crack directions (foreshortened wide on X!)
    rays = (
        (-1.00, 0.04, 1.0), (-0.96, 0.24, 0.85), (-0.84, -0.26, 0.78),
        (-0.56, 0.44, 0.68), (-0.42, -0.42, 0.62), (-0.18, 0.56, 0.52),
        (0.14, -0.46, 0.56), (0.38, 0.48, 0.72), (0.64, -0.32, 0.80),
        (0.86, 0.26, 0.92), (0.98, -0.10, 0.96), (1.00, 0.14, 1.0),
    )
    # Precompute sharp piecewise-linear jagged polylines (true fracture shards, zero bubbles!)
    segments = []
    for ri, (vx, vy, reach_mul) in enumerate(rays):
        vl = max(1e-4, sqrt(vx * vx + vy * vy))
        ux, uy = vx / vl, vy / vl
        px_u, py_u = -uy, ux
        steps = 6
        pts = [(scx, scy)]
        for s in range(1, steps + 1):
            frac = s / steps
            dist_x = ux * reach_x * reach_mul * frac
            dist_y = uy * reach_y * reach_mul * frac * 1.35
            jig = (_hash2(ri * 13 + s, s * 7 + ri, 1061) - 0.5) * (3.6 + frac * 4.5)
            pts.append((scx + dist_x + px_u * jig, scy + dist_y + py_u * jig * 0.45))
        for s in range(len(pts) - 1):
            ax, ay = pts[s]
            bx, by = pts[s + 1]
            # Taper thickness sharply from crater mouth to needle tips!
            taper = (1.0 - (s / steps) * 0.78) * (0.9 + 0.35 * stage_idx)
            segments.append((ax, ay, bx, by, taper))
            # Tiny forked side-fractures on wide impact stages
            if s in (1, 3) and stage_idx >= 1:
                fx_d = (bx - ax) * 0.45 - (by - ay) * (0.55 if (ri + s) % 2 else -0.55)
                fy_d = (by - ay) * 0.45 + (bx - ax) * (0.18 if (ri + s) % 2 else -0.18)
                segments.append((bx, by, bx + fx_d, by + fy_d, taper * 0.58))

    pixels = []
    for y in range(gh):
        row = []
        for x in range(gw):
            # Crater depression check directly beneath the mummy's fist/knees
            cdx = (x - scx) / (11.0 + stage_idx * 4.5)
            cdy = (y - scy) / (4.2 + stage_idx * 1.4)
            crater_d = sqrt(cdx * cdx + cdy * cdy)

            best_ratio = 9.0
            for ax, ay, bx, by, taper in segments:
                # Quick AABB reject for fast generation
                pad = taper * 2.1 + 1.8
                if x < min(ax, bx) - pad or x > max(ax, bx) + pad or y < min(ay, by) - pad or y > max(ay, by) + pad:
                    continue
                sdx, sdy = bx - ax, by - ay
                slen2 = sdx * sdx + sdy * sdy
                if slen2 < 1e-4:
                    continue
                t = max(0.0, min(1.0, ((x - ax) * sdx + (y - ay) * sdy) / slen2))
                cxp, cyp = ax + sdx * t, ay + sdy * t
                dist = sqrt((x - cxp) ** 2 + ((y - cyp) * 1.45) ** 2)
                ratio = dist / max(0.45, taper)
                if ratio < best_ratio:
                    best_ratio = ratio

            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            in_crater = crater_d < 1.0
            if best_ratio > 2.25 and not in_crater:
                row.append((0, 0, 0, 0))
                continue

            if best_ratio < 0.72:
                # Razor-thin incandescent abyss core bleeding up through cracked stone
                if stage_idx >= 2:
                    col = (255, 224, 240) if best_ratio < 0.30 else (228, 44, 72) if (x + y) % 2 else (144, 36, 178)
                elif stage_idx == 1:
                    col = (182, 46, 128) if best_ratio < 0.34 else (74, 24, 96)
                else:
                    col = (44, 18, 62)
                row.append((*col, 248))
            elif best_ratio < 1.48 or crater_d < 0.78:
                # Deep obsidian jagged trench wall + shattered stone rim!
                col = (12, 6, 18) if crater_d > 0.42 else (126, 26, 118 if stage_idx >= 2 else 54)
                alpha = _clamp_byte(242 if best_ratio < 1.2 else 210 + bayer * 30)
                row.append((*col, alpha if alpha > 24 else 0))
            else:
                # Crisp dark rock shadow feathering into arena floor via Bayer dither
                fade = max(0.0, 1.0 - (best_ratio - 1.48) / 0.77) if best_ratio <= 2.25 else max(0.0, 1.0 - crater_d)
                alpha = _clamp_byte(fade * (168 * core_power + 58) + bayer * 36)
                if alpha > 28:
                    col = (68, 20, 74) if stage_idx >= 2 and bayer > 0.1 else (16, 10, 24)
                    row.append((*col, alpha))
                else:
                    row.append((0, 0, 0, 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


def darkness_wave(canvas, cache, stage=0, cx=310, cy=236):
    """Rolling full-screen abyssal darkness wave with turbulent violet & blood-crimson arcs."""
    stage_idx = max(0, min(5, int(stage)))
    cx_b = _snap(cx, 48, 192)
    cy_b = _snap(cy, 32, 128)
    key = ("darkness_wave", stage_idx, cx_b, cy_b)
    if key in cache:
        return cache[key]
    gw, gh = 240, 80  # scaled x4 -> 960x320 full-screen darkness shockwave
    scx, scy = cx_b / 4.0, cy_b / 4.0
    t = stage_idx / 5.0
    rad = 22.0 + t * 224.0
    thick = 22.0 + t * 28.0
    # Moody obsidian -> deep tomb indigo -> royal violet -> blood crimson -> restrained ember crest!
    dark_ramp = (
        (6, 3, 12),       # pitch abyssal void
        (18, 8, 34),      # deep shadow slate
        (46, 16, 76),     # dark tomb violet
        (96, 22, 124),    # royal spectral violet
        (178, 28, 62),    # blood-crimson eye energy
        (242, 86, 104),   # fierce scarlet rim arc (NO flat hot-pink white!)
    )
    fade_out = 1.0 if stage_idx < 4 else (0.70 if stage_idx == 4 else 0.34)
    pixels = []
    for y in range(gh):
        dy = (y - scy) * 1.18
        row = []
        for x in range(gw):
            dx = x - scx
            dist = sqrt(dx * dx + dy * dy)
            ang = atan2(dy, dx)
            # Smooth billowing turbulence along the shockwave rim
            turb = (_fbm(cos(ang) * 4.2 + t * 1.5, sin(ang) * 4.2 - t * 1.1, 1087) - 0.5) * 24.0
            diff = dist - (rad + turb)
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            if abs(diff) <= thick:
                band = max(0.0, 1.0 - abs(diff) / thick)
                # Flowing dark-energy streaks wrapping smoothly around the wave front
                ribbons = _fbm(dx * 0.08 + t * 1.6, dy * 0.09 - t * 1.2, 1093)
                rim_arc = max(0.0, 1.0 - abs(diff - thick * 0.28) / (thick * 0.34))
                # Deep shadow body with razor-bright crimson/violet energy ONLY along the leading crest!
                val = band * 0.34 + max(0.0, ribbons - 0.38) * 0.55 + rim_arc * 0.42
                val = max(0.0, min(1.0, val))
                ci = max(0, min(len(dark_ramp) - 1, round(val * (len(dark_ramp) - 1) + bayer * 0.70)))
                alpha = _clamp_byte(min(1.0, band * 1.4) * 228 * fade_out + bayer * 26)
                row.append((*dark_ramp[ci], alpha if alpha > 24 else 0))
            elif diff < -thick and stage_idx <= 3:
                # Subtle swirling midnight-void wake trailing inside the wave ring
                wake = max(0.0, 1.0 + (diff + thick) / (thick * 3.8))
                mist = _vnoise(dx * 0.11 + t, dy * 0.11 - t, 1099)
                alpha = _clamp_byte(wake * (142 - stage_idx * 22) * (0.65 + 0.55 * mist) + bayer * 24)
                row.append((10, 4, 20, alpha) if alpha > 26 else (0, 0, 0, 0))
            else:
                row.append((0, 0, 0, 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


def eclipse_disc(canvas, cache, frame=0, radius=68):
    """Silent indigo eclipse disc with trembling pale-lavender & silver corona."""
    frame_idx = frame % 3
    rad_b = _snap(radius, 12, 36)
    key = ("eclipse_disc", frame_idx, rad_b)
    if key in cache:
        return cache[key]
    gw = max(48, (rad_b // 2) * 2 + 24)
    gh = gw
    cx = cy = gw * 0.5
    core_r = rad_b / 2.0 * 0.62
    phase = frame_idx * (tau / 3.0)
    pixels = []
    for y in range(gh):
        dy = y - cy
        row = []
        for x in range(gw):
            dx = x - cx
            dist = sqrt(dx * dx + dy * dy)
            ang = atan2(dy, dx)
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            if dist <= core_r * 0.94:
                # Pitch-black moonless eclipse face
                row.append((6, 4, 14, 248))
                continue
            # Razor-thin trembling silver-lavender corona flaring around the rim
            ripple = sin(ang * 7.0 + phase) * 0.14 + cos(ang * 13.0 - phase) * 0.10
            turb = (_vnoise(cos(ang) * 3.5 + frame_idx * 0.8, sin(ang) * 3.5, 1117) - 0.5) * 0.24
            span = (dist - core_r * 0.94) / max(1.0, (gw * 0.5 - core_r * 0.94))
            if span < 0.0:
                row.append((238, 228, 255, 252))
                continue
            corona = max(0.0, 1.0 - span * (1.28 - ripple - turb))
            if corona <= 0.06:
                row.append((0, 0, 0, 0))
                continue
            if span < 0.12:
                col = (242, 232, 255)
            elif span < 0.34:
                col = (164, 126, 218) if bayer < 0.18 else (216, 194, 248)
            else:
                col = (72, 42, 116) if bayer > -0.1 else (34, 18, 62)
            alpha = _clamp_byte(corona * 228 + bayer * 26)
            row.append((*col, alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def resonance_wave_sheet(canvas, cache, stage=0, ox=756):
    """Three concentric gravitational sound-pressure shock rings rippling leftward across the stage."""
    stage_idx = max(0, min(5, int(stage)))
    ox_b = _snap(ox, 48, 528)
    key = ("resonance_wave_sheet", stage_idx, ox_b)
    if key in cache:
        return cache[key]
    gw, gh = 240, 80  # scaled x4 -> 960x320 full-screen standing-wave pressure field
    scx = ox_b / 4.0
    scy = 48.0
    t = stage_idx / 5.0
    # Three staggered gravitational rings radiating outward in eerie harmony!
    radii = (
        28.0 + t * 188.0,
        max(0.0, (t - 0.18) * 196.0),
        max(0.0, (t - 0.36) * 204.0),
    )
    fade = 1.0 if stage_idx < 4 else (0.72 if stage_idx == 4 else 0.38)
    pixels = []
    for y in range(gh):
        dy = (y - scy) * 1.16
        row = []
        for x in range(gw):
            dx = x - scx
            dist = sqrt(dx * dx + dy * dy)
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            # Slight organic ash-warp wobble on each standing pressure wave
            warp = (_vnoise(x * 0.09 + t * 1.4, y * 0.09 - t * 0.8, 1129) - 0.5) * 4.5
            peak = 0.0
            crest = 0.0
            for ri, rad in enumerate(radii):
                if rad <= 4.0:
                    continue
                d = abs(dist + warp - rad)
                band_w = 10.0 - ri * 1.6
                if d < band_w:
                    val = (1.0 - d / band_w) * (1.0 - ri * 0.16)
                    if val > peak:
                        peak = val
                    if d < 2.2:
                        crest = max(crest, 1.0 - d / 2.2)
            if peak <= 0.08:
                row.append((0, 0, 0, 0))
                continue
            if crest > 0.45:
                col = (228, 212, 248) if crest > 0.78 else (162, 130, 212)
            elif peak > 0.52:
                col = (88, 56, 138)
            else:
                col = (28, 16, 48)
            alpha = _clamp_byte(peak * 198 * fade + bayer * 26)
            row.append((*col, alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


def funerary_ash_veil(canvas, cache, stage=0):
    """Layered cool silver-ash & dying-ember twilight ribbons drifting horizontally."""
    stage_idx = max(0, min(5, int(stage)))
    key = ("funerary_ash_veil", stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 240, 44  # scaled x4 -> 960x176 drifting mid-screen funerary haze
    phase = stage_idx * 0.55
    ramp = (
        (24, 22, 34),     # deep charcoal dusk
        (54, 48, 70),     # muted plum-slate
        (98, 92, 118),    # cool silver ash
        (158, 152, 178),  # pale vesper mist
        (218, 212, 232),  # soft highlights
    )
    fade = (0.48, 0.84, 1.0, 1.0, 0.76, 0.36)[stage_idx]
    pixels = []
    for y in range(gh):
        v = y / max(1, gh - 1)
        row = []
        for x in range(gw):
            u = x / max(1, gw - 1)
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            # Flowing horizontal wind-sheared ash bands
            wisp = _fbm(u * 4.5 - phase * 0.9, v * 3.8 + sin(u * tau + phase) * 0.35, 1153)
            env_y = sin(v * tau * 0.5) ** 0.85
            val = wisp * env_y
            if val < 0.16:
                # Sparse drifting dying embers & pale ash specks
                sp = _hash2(x - stage_idx * 5, y + stage_idx * 2, 1163)
                if sp > 0.992 and env_y > 0.2:
                    col = (232, 134, 96) if (x + y) % 3 == 0 else (218, 212, 232)
                    row.append((*col, _clamp_byte(215 * fade)))
                else:
                    row.append((0, 0, 0, 0))
                continue
            ci = max(0, min(len(ramp) - 1, round(min(1.0, (val - 0.12) * 1.45) * (len(ramp) - 1) + bayer * 0.65)))
            alpha = _clamp_byte(min(1.0, (val - 0.14) * 1.8) * 168 * fade + bayer * 26)
            row.append((*ramp[ci], alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


def vesper_ward_hex(canvas, cache, frame=0, stage=0):
    """Crisp hollow hexagonal silver-ash & pale-violet ward barrier hovering softly around an ally."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("vesper_ward_hex", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    size = 72  # scaled x2 -> 144x144 hollow hexagonal sigil
    cx = cy = size * 0.5
    rad = (18.0, 27.0, 29.0)[stage_idx]
    fade = (0.68, 1.0, 0.54)[stage_idx]
    # Regular flat-top hexagon SDF so interior stays clear and never blocks the ally sprite!
    pixels = []
    for y in range(size):
        py = abs(y - cy) * 0.94  # subtle perspective height
        row = []
        for x in range(size):
            px = abs(x - cx)
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            # Exact hexagon distance metric (max of flat edges & angled edges)
            hex_d = max(px * 0.866025 + py * 0.5, py)
            edge_dist = abs(hex_d - rad)
            inner_dist = abs(hex_d - (rad - 6.0))
            on_outer = edge_dist < 1.9
            on_inner = inner_dist < 1.05 and stage_idx >= 1
            # Glowing vertex embers rotating softly around the 6 corners
            ang = atan2(y - cy, x - cx)
            vertex = abs(cos(ang * 3.0)) > 0.96 and abs(hex_d - rad) < 2.6
            if on_outer or on_inner or vertex:
                shimmer = sin(ang * 3.0 + frame_idx * (tau / 3.0)) * 0.5 + 0.5
                if vertex:
                    col = (255, 240, 224) if frame_idx % 2 == 0 else (238, 178, 146)
                elif on_outer and edge_dist < 0.85:
                    col = (232, 226, 248) if shimmer > 0.35 else (178, 162, 212)
                else:
                    col = (122, 108, 152)
                alpha = _clamp_byte((228 if vertex else 196 if on_outer else 128) * fade + bayer * 20)
                row.append((*col, alpha if alpha > 24 else 0))
            elif hex_d < rad and hex_d > rad - 9.0:
                # Faint inner ash haze along the barrier rim, leaving center fully transparent!
                rim_fade = 1.0 - (rad - hex_d) / 9.0
                alpha = _clamp_byte(rim_fade * 58 * fade + bayer * 24)
                row.append((142, 130, 168, alpha) if alpha > 22 else (0, 0, 0, 0))
            else:
                row.append((0, 0, 0, 0))
        pixels.append(row)
    photo = _make_photo(canvas, size, size, pixels, scale=2)
    cache[key] = photo
    return photo


def tomb_seal_fissure(canvas, cache, stage=0, cx=738):
    """Thin silver-violet ancient seal fissure under the party with a pulsing crimson ember-heart."""
    stage_idx = max(0, min(5, int(stage)))
    cx_b = _snap(cx, 32, 544)
    key = ("tomb_seal_fissure", stage_idx, cx_b)
    if key in cache:
        return cache[key]
    gw, gh = 240, 28  # scaled x4 -> 960x112 crisp ground seal strip
    scx = cx_b / 4.0
    scy = 14.0
    half_span = (18.0, 44.0, 78.0, 82.0, 82.0, 82.0)[stage_idx]
    heart_pulse = (0.15, 0.38, 0.65, 1.00, 0.56, 0.92)[stage_idx]
    fade = 0.72 if stage_idx == 5 else 1.0
    # Uneven mystical diamond sigil stations flanking the center (zero railroad ticks!)
    sigils = (18.0, 42.0, 64.0)
    pixels = []
    for y in range(gh):
        dy = y - scy
        row = []
        for x in range(gw):
            dx = x - scx
            adx = abs(dx)
            if adx > half_span + 6.0:
                row.append((0, 0, 0, 0))
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            # Subtle organic stone-seam wave tapering to razor needle points at both ends
            end_ratio = min(1.0, adx / max(1.0, half_span))
            seam_y = sin(dx * 0.14) * 0.7 + (_vnoise(x * 0.22, 3.1, 1181) - 0.5) * 1.4
            line_d = abs(dy - seam_y)
            line_w = max(0.35, 1.15 * (1.0 - end_ratio * 0.65))
            # Check small symmetrical floating diamond sigil pips flanking the seal
            on_sigil = False
            for sg in sigils:
                if sg < half_span - 6.0:
                    sd = abs(adx - sg) * 0.9 + abs(dy) * 1.25
                    if sd < 2.6:
                        on_sigil = True
                        break
            # Deep crimson ember-heart diamond nestled dead-center in the stone seal
            hd = abs(dx) * 0.56 + abs(dy) * 1.32
            heart_r = 4.4 + heart_pulse * 4.8
            if hd < heart_r:
                if hd < heart_r * 0.36 and heart_pulse > 0.5:
                    col = (255, 224, 228)
                elif hd < heart_r * 0.72:
                    col = (232, 34, 62)
                else:
                    col = (128, 18, 46)
                alpha = _clamp_byte((245 if hd < heart_r * 0.75 else 188) * fade)
                row.append((*col, alpha))
            elif on_sigil:
                col = (242, 228, 255) if abs(dy) < 0.9 else (178, 134, 232)
                row.append((*col, _clamp_byte(215 * fade)))
            elif line_d < line_w and adx <= half_span:
                end_fade = min(1.0, (half_span - adx) / 14.0 + 0.08)
                col = (234, 222, 255) if (line_d < 0.45 and end_fade > 0.45) else (156, 118, 214)
                alpha = _clamp_byte(236 * end_fade * fade + bayer * 18)
                row.append((*col, alpha if alpha > 24 else 0))
            elif line_d < 4.2 and adx <= half_span:
                end_fade = min(1.0, (half_span - adx) / 16.0)
                glow = max(0.0, 1.0 - line_d / 4.2) * end_fade
                ember_mix = max(0.0, 1.0 - adx / 24.0) * heart_pulse
                r = _clamp_byte(62 * (1 - ember_mix) + 196 * ember_mix)
                g = _clamp_byte(30 * (1 - ember_mix) + 28 * ember_mix)
                b = _clamp_byte(104 * (1 - ember_mix) + 54 * ember_mix)
                alpha = _clamp_byte(glow * 144 * fade + bayer * 26)
                row.append((r, g, b, alpha if alpha > 22 else 0))
            else:
                row.append((0, 0, 0, 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


def shadow_cradle_shroud(canvas, cache, frame=0, stage=0):
    """Organic obsidian-violet shadow mantle cradling an ally's lower silhouette (zero boxy edges)."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("shadow_cradle_shroud", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 60, 56  # scaled x2 -> 120x112 subtle lower-silhouette mantle
    rise = (0.48, 0.90, 0.68)[stage_idx]
    fade = (0.72, 1.0, 0.56)[stage_idx]
    phase = frame_idx * 1.15
    pixels = []
    for y in range(gh):
        v = y / max(1, gh - 1)  # 0 top, 1 feet
        row = []
        for x in range(gw):
            u = (x - gw * 0.5) / (gw * 0.44)  # slightly inset from image border
            au = abs(u)
            if au >= 1.0:
                row.append((0, 0, 0, 0))
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            # Curved crescent cradle bowl (soft rising side plumes curving inward, rounded base!)
            wisp = (_vnoise(u * 4.5 + phase, v * 3.5 - phase * 0.6, 1217) - 0.5) * 0.16
            arch = (1.0 - au * au)  # smooth parabola falling to zero at left/right edges!
            side_plume = max(0.0, sin(au * 2.7)) * 0.24
            crest_y = 0.90 - rise * (0.16 + side_plume + wisp) * (0.45 + 0.55 * arch)
            base_y = 0.96 - (au * au) * 0.16  # rounded bottom hugging the ground seal!
            if v < crest_y or v > base_y:
                row.append((0, 0, 0, 0))
                continue
            env_x = max(0.0, 1.0 - (au ** 2.4))
            env_y = min(1.0, (base_y - v) / 0.14)
            depth = (v - crest_y) / max(0.12, base_y - crest_y)
            if depth < 0.16:
                col = (212, 184, 246) if (x + y) % 2 == 0 else (138, 92, 198)
            elif v > 0.72 and au < 0.28:
                col = (228, 38, 66) if au < 0.12 else (106, 20, 48)
            else:
                col = (34, 18, 56) if depth < 0.48 else (12, 6, 22)
            alpha = _clamp_byte(env_x * env_y * (156 + depth * 46) * fade + bayer * 26)
            row.append((*col, alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def iron_gate_wall(canvas, cache, frame=0, stage=0):
    """Vertical forged-iron & blazing molten-amber barrier wall rising from a fault-line."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("iron_gate_wall", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 68, 124  # scaled x2 -> 136x248 blazing fault-line barrier wall
    rise = (0.48, 1.00, 0.72)[stage_idx]
    fade = (0.82, 1.00, 0.46)[stage_idx]
    top_y = int(gh * (1.0 - rise))
    phase = frame_idx * 0.9
    pixels = []
    for y in range(gh):
        v = y / max(1, gh - 1)
        row = []
        for x in range(gw):
            u = (x - gw * 0.5) / (gw * 0.5)  # -1..1
            au = abs(u)
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            # Rough molten-amber energy edge surging up slightly unevenly near top
            cap_noise = (_vnoise(x * 0.25 + phase, 2.3, 1259) - 0.5) * 10.0
            if y < top_y + cap_noise:
                row.append((0, 0, 0, 0))
                continue
            # Central forged-iron spine flanked by 3 glowing horizontal amber lock-bolts!
            bolt_row = (abs(y - 34) < 3.5 or abs(y - 64) < 3.5 or abs(y - 94) < 3.5) and au < 0.76
            iron_pillar = au < 0.26
            edge_glow = max(0.0, 1.0 - abs(au - 0.34) / 0.26)
            aura = max(0.0, 1.0 - au / 0.92)
            shimmer = sin(v * 20.0 - phase * 2.5) * 0.14
            if bolt_row:
                col = (255, 240, 190) if abs(y - round(y / 30.0) * 30.0) < 2.0 or au < 0.18 else (238, 152, 54)
                alpha = _clamp_byte(242 * fade)
            elif iron_pillar:
                # Chiseled dark bronze/iron core with subtle vertical seam catch-light
                seam = abs(u) < 0.05
                col = (242, 178, 86) if seam else (98, 70, 42) if u < 0 else (56, 38, 26)
                alpha = _clamp_byte(236 * fade)
            elif edge_glow > 0.20:
                val = edge_glow + shimmer
                col = (255, 232, 162) if val > 0.72 else (236, 138, 42) if val > 0.42 else (142, 68, 24)
                alpha = _clamp_byte(min(1.0, val * 1.15) * 218 * fade + bayer * 26)
            elif aura > 0.12:
                col = (196, 108, 34) if bayer > 0.0 else (106, 52, 22)
                alpha = _clamp_byte(aura * 112 * fade + bayer * 24)
            else:
                row.append((0, 0, 0, 0))
                continue
            row.append((*col, alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def beacon_signal_pillar(canvas, cache, frame=0, stage=0):
    """Towering amber watch-beacon light column punching down through slate-blue dusk."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("beacon_signal_pillar", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 112, 154  # scaled x2 -> 224x308 towering signal shaft
    w_mul = (0.54, 1.00, 0.70)[stage_idx]
    fade = (0.80, 1.00, 0.42)[stage_idx]
    phase = frame_idx * (tau / 3.0)
    ramp = (
        (68, 38, 16),     # warm burnt-amber edge haze
        (164, 92, 28),    # deep watchfire orange
        (232, 158, 52),   # luminous brass gold
        (255, 218, 118),  # blazing amber flame
        (255, 248, 216),  # blinding white-gold signal spine
    )
    pixels = []
    for y in range(gh):
        v = y / max(1, gh - 1)
        row = []
        for x in range(gw):
            u = (x - gw * 0.5) / (gw * 0.5)
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            # Slight downward flare fanning wider as the beacon strikes the party floor!
            beam_w = (0.28 + v * 0.34) * w_mul
            turb = (_vnoise(u * 4.5 + frame_idx * 0.8, v * 8.0 - frame_idx * 1.1, 1291) - 0.5) * 0.22
            d = abs(u) / max(0.08, beam_w)
            val = (1.12 - d) + turb * 0.45 + (sin(v * 22.0 + phase) * 0.08)
            if val <= 0.06:
                row.append((0, 0, 0, 0))
                continue
            ci = max(0, min(len(ramp) - 1, round(max(0.0, min(1.0, val * 0.92)) * (len(ramp) - 1) + bayer * 0.65)))
            alpha = _clamp_byte(min(1.0, val * 1.4) * 232 * fade + bayer * 26)
            row.append((*ramp[ci], alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def bastion_shield_arc(canvas, cache, frame=0, stage=0):
    """Curved interlocking hammered-iron & amber shield-plate arc defending the party line."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("bastion_shield_arc", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 110, 118  # scaled x2 -> 220x236 sweeping defensive arc
    cx, cy = gw * 0.72, gh * 0.50  # curves outward leftward in front of the party!
    rad = (48.0, 62.0, 64.0)[stage_idx]
    fade = (0.76, 1.00, 0.48)[stage_idx]
    phase = frame_idx * (tau / 3.0)
    pixels = []
    for y in range(gh):
        dy = (y - cy) * 0.88
        row = []
        for x in range(gw):
            dx = x - cx
            if dx > 14.0:  # open behind the arc toward the party
                row.append((0, 0, 0, 0))
                continue
            dist = sqrt(dx * dx + dy * dy)
            ang = atan2(dy, dx)
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            # Broad hammered-bronze & glowing amber bastion force-shield curve (no spiky ribs!)
            band_d = abs(dist - rad)
            if band_d > 14.0:
                row.append((0, 0, 0, 0))
                continue
            ripple = sin(ang * 5.0 + phase) * 0.14
            # Soft glowing faceted energy bands curving gently along the arc surface
            facet = 0.5 + 0.5 * cos(ang * 14.0 - phase)
            # Smoothly taper top & bottom horn tips as dx nears the open back edge (no clipped flat cut!)
            tip_fade = max(0.0, min(1.0, (14.0 - dx) / 30.0))
            if band_d < 2.6:
                col = (255, 244, 200) if (dx < -rad * 0.45 or ripple > 0.02) else (238, 168, 62)
                alpha = _clamp_byte(242 * fade * tip_fade)
            elif band_d < 9.2:
                val = (1.0 - band_d / 9.2) * 0.72 + facet * 0.22 + ripple * 0.35
                col = (242, 188, 86) if val > 0.74 else (190, 120, 42) if val > 0.46 else (104, 62, 26)
                alpha = _clamp_byte((158 + (1.0 - band_d / 9.2) * 62) * fade * tip_fade + bayer * 26)
            else:
                fade_r = max(0.0, 1.0 - band_d / 14.0)
                col = (224, 144, 48)
                alpha = _clamp_byte(fade_r * 108 * fade * tip_fade + bayer * 24)
            row.append((*col, alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def trigrams_seal_floor(canvas, cache, frame=0, stage=0, cx=560):
    """Rotating sacred Eight-Trigrams (Bagua) golden floor array beneath the holy colossus."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    cx_b = _snap(cx, 48, 384)
    key = ("trigrams_seal_floor", frame_idx, stage_idx, cx_b)
    if key in cache:
        return cache[key]
    gw, gh = 240, 34  # scaled x4 -> 960x136 wide foreshortened sacred seal
    scx = cx_b / 4.0
    scy = 18.0
    rad = (28.0, 44.0, 50.0)[stage_idx]
    fade = (0.76, 1.00, 0.48)[stage_idx]
    rot = frame_idx * (tau / 24.0)
    # Authentic Eight-Trigrams bit patterns (1=solid yang, 0=broken yin line across 3 bars)
    trigrams = (
        (1, 1, 1), (0, 1, 1), (1, 0, 1), (0, 0, 1),
        (1, 1, 0), (0, 1, 0), (1, 0, 0), (0, 0, 0),
    )
    pixels = []
    for y in range(gh):
        dy = (y - scy) * 2.85  # steep 3D floor foreshortening!
        row = []
        for x in range(gw):
            dx = x - scx
            r = sqrt(dx * dx + dy * dy)
            if r > rad + 6.0:
                row.append((0, 0, 0, 0))
                continue
            ang = (atan2(dy, dx) + rot) % tau
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            # Outer & inner concentric radiant golden rings
            on_outer = abs(r - rad) < 1.6
            on_mid = abs(r - rad * 0.62) < 1.2
            on_core = abs(r - rad * 0.24) < 1.3
            # 8 radial sector spokes framing each Trigram bar!
            sec_f = (ang / tau) * 8.0
            sec_i = int(sec_f) % 8
            sec_u = (sec_f % 1.0) - 0.5  # -0.5..0.5
            on_spoke = abs(sec_u) > 0.44 and rad * 0.24 < r < rad
            # 3 concentric broken/solid trigram bars inside each sector!
            on_bar = False
            if rad * 0.66 < r < rad * 0.94 and abs(sec_u) < 0.30:
                bar_pos = (r - rad * 0.66) / (rad * 0.28) * 3.0
                bar_i = min(2, int(bar_pos))
                if 0.24 < (bar_pos % 1.0) < 0.78:
                    solid = trigrams[sec_i][bar_i]
                    if solid or abs(sec_u) > 0.08:
                        on_bar = True
            if on_outer or on_mid or on_core or on_bar or on_spoke:
                col = (255, 250, 224) if (on_outer or on_bar or on_core) else (238, 178, 72)
                alpha = _clamp_byte((244 if on_bar else 224) * fade)
                row.append((*col, alpha))
            else:
                glow = max(0.0, 1.0 - r / (rad + 4.0))
                alpha = _clamp_byte(glow * 78 * fade + bayer * 22)
                row.append((216, 152, 48, alpha) if alpha > 24 else (0, 0, 0, 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


def spinning_light_beam(canvas, cache, frame=0, stage=0):
    """Diagonal downward-left holy energy beam with triple counter-rotating light helices."""
    frame_idx = frame % 4
    stage_idx = max(0, min(2, int(stage)))  # 0=thin ignition, 1=full roaring beam, 2=fading wake
    key = ("spinning_light_beam", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 192, 100  # scaled x2 -> 384x200 diagonal beam from (+124,-44) to (-148,+24)
    # Exact ray segment aligned with colossus-palm open hand -> enemy torso/ground!
    ax, ay = 158.0, 28.0
    bx, by = 22.0, 62.0
    sdx, sdy = bx - ax, by - ay
    slen = sqrt(sdx * sdx + sdy * sdy)
    ux, uy = sdx / slen, sdy / slen
    nx, ny = -uy, ux  # perpendicular normal
    half_w = (9.0, 22.0, 15.0)[stage_idx]
    fade = (0.94, 1.00, 0.56)[stage_idx]
    phase = frame_idx * (tau / 4.0)
    ramp = (
        (168, 98, 28),    # deep forged-amber outer halo
        (236, 166, 56),   # blazing solar gold ribbon
        (255, 224, 122),  # radiant holy yellow
        (255, 248, 206),  # incandescent ivory flame
        (255, 255, 255),  # blinding pure-white core spine
    )
    pixels = []
    for y in range(gh):
        row = []
        for x in range(gw):
            px, py = x - ax, y - ay
            along = px * ux + py * uy  # 0 at palm -> slen at impact
            if along < -10.0 or along > slen + 14.0:
                row.append((0, 0, 0, 0))
                continue
            perp = px * nx + py * ny
            t_along = max(0.0, min(1.0, along / slen))
            # Beam swells slightly wider as it races toward impact!
            local_hw = half_w * (0.76 + 0.42 * t_along)
            # Smooth rounded energy-lance fade at the far left tip (zero flat perpendicular slice!)
            end_fade = max(0.0, min(1.0, (slen + 14.0 - along) / 26.0))
            if along > slen - 12.0:
                local_hw *= max(0.22, 1.0 - ((along - (slen - 12.0)) / 30.0) ** 1.6)
            if along < 0.0:
                local_hw *= max(0.18, 1.0 + along / 11.0)
            dist_n = abs(perp) / max(1.0, local_hw)
            if dist_n > 1.38:
                row.append((0, 0, 0, 0))
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            # Triple counter-rotating helical ribbons corkscrewing around the beam core!
            p_norm = perp / max(1.0, local_hw)
            h1 = max(0.0, 1.0 - abs(p_norm - sin(t_along * 16.0 - phase * 2.0) * 0.78) / 0.24)
            h2 = max(0.0, 1.0 - abs(p_norm - sin(t_along * 16.0 - phase * 2.0 + tau / 3.0) * 0.78) / 0.22)
            h3 = max(0.0, 1.0 - abs(p_norm + cos(t_along * 13.0 - phase * 1.5) * 0.86) / 0.18)
            helix = max(h1, h2, h3 * 0.85)
            # Crisp concentric spinning pulse-rings riding down the beam shaft
            ring_wave = max(0.0, sin(t_along * 26.0 - phase * 3.0)) ** 6 * max(0.0, 1.0 - dist_n / 1.15)
            turb = (_vnoise(along * 0.18 - frame_idx * 1.3, perp * 0.22, 1327) - 0.5) * 0.20
            # Pure blinding white spine + corkscrewing gold ribbons + soft amber corona
            core = max(0.0, 1.0 - dist_n / 0.54)
            val = max(core * 1.18, helix * 0.88 + ring_wave * 0.55) + (1.0 - min(1.0, dist_n)) * 0.34 + turb
            if val <= 0.14:
                row.append((0, 0, 0, 0))
                continue
            ci = max(0, min(len(ramp) - 1, round(max(0.0, min(1.0, val * 0.90)) * (len(ramp) - 1) + bayer * 0.62)))
            alpha = _clamp_byte(min(1.0, (1.36 - dist_n) * 1.45 + helix * 0.5) * 246 * fade * end_fade + bayer * 26)
            row.append((*ramp[ci], alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def shadow_cross_slash(canvas, cache, frame=0, stage=0):
    """Razor-sharp X-shaped obsidian & antique-brass cross-cut for Sollers Gilded Strike."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("shadow_cross_slash", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    size = 112  # scaled x2 -> 224x224 dramatic cross-cut
    cx = cy = size * 0.5
    reach = (0.58, 1.00, 0.94)[stage_idx]
    fade = (0.92, 1.00, 0.48)[stage_idx]
    # First diagonal slash active on stage 0; full X cross-cut ignites on stage 1..2!
    cut_w = (4.8, 7.2, 4.4)[stage_idx]
    pixels = []
    for y in range(size):
        dy = (y - cy) / (size * 0.46)
        row = []
        for x in range(size):
            dx = (x - cx) / (size * 0.46)
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            # Slash 1: top-left to bottom-right; Slash 2: top-right to bottom-left
            along1 = (dx + dy) * 0.7071
            perp1 = abs(dx - dy) * 0.7071 * (size * 0.46)
            t1 = abs(along1) / max(0.1, reach)
            w1 = cut_w * max(0.0, 1.0 - t1 * t1)
            d1 = perp1 / max(0.2, w1) if t1 < 1.0 else 9.0

            d2 = 9.0
            if stage_idx >= 1:
                along2 = (dx - dy) * 0.7071
                perp2 = abs(dx + dy) * 0.7071 * (size * 0.46)
                t2 = abs(along2) / max(0.1, reach)
                w2 = cut_w * max(0.0, 1.0 - t2 * t2)
                d2 = perp2 / max(0.2, w2) if t2 < 1.0 else 9.0

            d = min(d1, d2)
            if d > 1.85:
                row.append((0, 0, 0, 0))
                continue
            turb = (_vnoise(x * 0.24 + frame_idx * 1.1, y * 0.24 - frame_idx, 1361) - 0.5) * 0.28
            if d < 0.34:
                col = (255, 252, 232)
                alpha = _clamp_byte(250 * fade)
            elif d < 0.78:
                col = (248, 206, 98) if (d + turb) < 0.65 else (206, 136, 46)
                alpha = _clamp_byte(236 * fade + bayer * 18)
            elif d < 1.25:
                col = (94, 42, 136) if (x + y) % 2 == 0 else (38, 16, 62)
                alpha = _clamp_byte(196 * fade + bayer * 24)
            else:
                fall = max(0.0, 1.0 - (d - 1.25) / 0.60)
                col = (22, 10, 34)
                alpha = _clamp_byte(fall * 148 * fade + bayer * 28)
            row.append((*col, alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, size, size, pixels, scale=2)
    cache[key] = photo
    return photo


def soot_breath_aura(canvas, cache, frame=0, stage=0):
    """Rising spiral of soot-teal, shadow-emerald & antique-gold phosphor wisps."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("soot_breath_aura", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 72, 84  # scaled x2 -> 144x168 tall coiling shadow-recovery aura
    phase = frame_idx * (tau / 3.0)
    rise = (0.58, 1.00, 0.78)[stage_idx]
    fade = (0.78, 1.00, 0.46)[stage_idx]
    pixels = []
    for y in range(gh):
        v = y / max(1, gh - 1)  # 0 top, 1 bottom
        row = []
        for x in range(gw):
            u = (x - gw * 0.5) / (gw * 0.44)
            au = abs(u)
            if au >= 1.0:
                row.append((0, 0, 0, 0))
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            # Double helical wisp wrapping smoothly upward around the caster
            w1 = abs(u - sin(v * 9.0 - phase) * 0.52)
            w2 = abs(u + sin(v * 9.0 - phase + 1.0) * 0.52)
            d = min(w1, w2)
            env_y = sin(v * tau * 0.5) ** 0.75 * (1.0 if (1.0 - v) <= rise else max(0.0, 1.0 - ((1.0 - v) - rise) / 0.25))
            if d > 0.28 or env_y < 0.08:
                row.append((0, 0, 0, 0))
                continue
            band = max(0.0, 1.0 - d / 0.28)
            val = band * env_y
            if val > 0.62:
                col = (242, 248, 212) if w1 < w2 else (255, 224, 134)
            elif val > 0.34:
                col = (84, 212, 168) if w1 < w2 else (218, 162, 62)
            else:
                col = (34, 86, 82)
            alpha = _clamp_byte(val * 224 * fade + bayer * 26)
            row.append((*col, alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def crimson_afterimage_arc(canvas, cache, frame=0, stage=0):
    """Velvet-crimson & obsidian crescent slash arc for Sollers Curtain Call (no literal curtain!)."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("crimson_afterimage_arc", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 160, 80  # scaled x2 -> 320x160 sweeping crescent lunge arc
    cx, cy = gw * 0.52, gh * 0.86
    rad = (54.0, 68.0, 72.0)[stage_idx]
    fade = (0.86, 1.00, 0.48)[stage_idx]
    pixels = []
    for y in range(gh):
        dy = (y - cy) * 1.18
        row = []
        for x in range(gw):
            dx = (x - cx) * 0.92
            dist = sqrt(dx * dx + dy * dy)
            ang = atan2(dy, dx)
            # Sweeping upper-half crescent cutting gracefully left-to-right!
            if dy > 4.0 or ang > -0.18 or ang < -2.96:
                row.append((0, 0, 0, 0))
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            arc_t = max(0.0, 1.0 - abs(ang + tau * 0.25) / 1.38)
            thick = (6.0 + 13.0 * arc_t) * (0.85 if stage_idx == 2 else 1.0)
            band_d = abs(dist - rad) / max(1.0, thick)
            if band_d > 1.35:
                row.append((0, 0, 0, 0))
                continue
            turb = (_vnoise(x * 0.14 + frame_idx * 1.2, y * 0.14, 1399) - 0.5) * 0.24
            if band_d < 0.28 and arc_t > 0.22:
                col = (255, 240, 246)
                alpha = _clamp_byte(248 * arc_t * fade)
            elif band_d < 0.68:
                col = (232, 62, 102) if (band_d + turb) < 0.48 else (164, 34, 78)
                alpha = _clamp_byte(226 * (0.4 + 0.6 * arc_t) * fade + bayer * 20)
            else:
                fall = max(0.0, 1.0 - (band_d - 0.68) / 0.67)
                col = (68, 22, 58) if band_d < 1.0 else (20, 8, 28)
                alpha = _clamp_byte(fall * 176 * fade + bayer * 26)
            row.append((*col, alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def violet_dagger_volley(canvas, cache, frame=0, stage=0):
    """Diagonal storm of crisp pixel silver-violet dagger streaks pouring from a plum sky tear."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("violet_dagger_volley", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 220, 128  # scaled x2 -> 440x256 full enemy-side blade rain
    fade = (0.86, 1.00, 0.48)[stage_idx]
    shift = (frame_idx * 18.0 + stage_idx * 10.0) % 128.0
    # 14 angled razor-thin blade streaks rushing down-left across the enemy side!
    blades = tuple(
        (28.0 + (i * 19.0 + (i % 3) * 7.0) % 192.0,
         ((i * 29.0 + shift) % 128.0),
         26.0 + (i % 4) * 9.0)
        for i in range(14)
    )
    pixels = []
    for y in range(gh):
        row = []
        for x in range(gw):
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            best = 0.0
            is_tip = False
            for bx, by, blen in blades:
                # Diagonal direction down-left: (-0.42, 0.91)
                dx = x - bx
                dy = y - by
                along = dx * (-0.42) + dy * 0.91
                if along < -blen or along > 4.0:
                    continue
                perp = abs(dx * 0.91 + dy * 0.42)
                w = 1.65 if along > -6.0 else max(0.55, 1.45 * (1.0 + along / blen))
                if perp < w:
                    val = (1.0 - perp / w) * (0.45 + 0.55 * max(0.0, 1.0 + along / blen))
                    if val > best:
                        best = val
                        is_tip = along > -5.5 and perp < 1.15
            if best <= 0.10:
                row.append((0, 0, 0, 0))
                continue
            if is_tip:
                col = (255, 246, 255)
            elif best > 0.55:
                col = (224, 196, 246)
            elif best > 0.30:
                col = (156, 98, 206)
            else:
                col = (64, 28, 98)
            alpha = _clamp_byte(min(1.0, best * 1.45) * 238 * fade + bayer * 18)
            row.append((*col, alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def amorphous_void_orb(canvas, cache, frame=0, stage=0):
    """Boiling amorphous Noktakoro energy ball: chest spawn -> hurled -> absorbed -> splitting cracks!"""
    frame_idx = frame % 4
    stage_idx = max(0, min(3, int(stage)))
    key = ("amorphous_void_orb", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    # Stage 0=chest core (72px), 1=hurled (104px), 2=swollen absorbed (140px), 3=splitting crack (164px)
    grid = (36, 52, 70, 82)[stage_idx]
    cx = cy = grid * 0.5
    base_r = grid * (0.28, 0.31, 0.33, 0.34)[stage_idx]
    phase = frame_idx * (tau / 4.0)
    ramp = (
        (10, 4, 22),      # pitch abyssal skin
        (54, 18, 92),     # deep violet plasma
        (146, 44, 152),   # volatile orchid-crimson
        (232, 68, 108),   # burning rose-scarlet
        (255, 226, 240),  # unstable white-rose core
        (255, 255, 255),  # blinding fissure split
    )
    # Jagged split cracks radiating across the swollen orb on stage 3!
    split_rays = (
        (-0.96, 0.28), (-0.42, -0.90), (0.58, -0.82), (0.98, 0.16),
        (0.32, 0.94), (-0.64, 0.76),
    )
    pixels = []
    for y in range(grid):
        dy = y - cy
        row = []
        for x in range(grid):
            dx = x - cx
            dist = sqrt(dx * dx + dy * dy)
            ang = atan2(dy, dx)
            # Heavily organic, writhing non-circular silhouette (amorphous tendrils!)
            wobble = (sin(ang * 3.0 + phase * 2.0) * 0.14
                      + cos(ang * 5.0 - phase) * 0.10
                      + (_vnoise(cos(ang) * 2.6 + frame_idx * 0.9, sin(ang) * 2.6 - frame_idx * 0.6, 1423) - 0.5) * 0.32)
            # Slight leftward stretch when hurled (stage 1)
            stretch_x = 0.86 if (stage_idx == 1 and dx > 0) else 1.0
            eff_r = sqrt((dx * stretch_x) ** 2 + dy ** 2) / max(1.0, base_r * (1.0 + wobble))
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5

            # Check bright energy split cracks tearing straight out past the shell on stage 3!
            on_crack = 0.0
            if stage_idx >= 2:
                for ri, (vx, vy) in enumerate(split_rays):
                    proj = dx * vx + dy * vy
                    if proj < 0.0 or proj > base_r * (1.08 if stage_idx == 2 else 1.48):
                        continue
                    perp = abs(-dx * vy + dy * vx)
                    jig = (_vnoise(proj * 0.35 + ri * 4.1, ri * 2.3 + frame_idx * 0.5, 1429) - 0.5) * 5.0
                    cw = (1.3 if stage_idx == 2 else 2.2) * (1.0 - proj / (base_r * 1.6))
                    d_c = abs(perp - jig)
                    if d_c < cw + 1.4:
                        val_c = max(0.0, 1.0 - d_c / (cw + 1.4))
                        if val_c > on_crack:
                            on_crack = val_c

            if on_crack > 0.25:
                col = ramp[5] if on_crack > 0.65 else ramp[3]
                row.append((*col, 252))
                continue
            if eff_r > 1.24:
                row.append((0, 0, 0, 0))
                continue
            swirl = _fbm(dx * 0.14 + cos(phase), dy * 0.14 + sin(phase), 1433)
            # Volatile boiling dark skin rim with blinding unstable interior!
            if eff_r > 0.96:
                fade = max(0.0, 1.0 - (eff_r - 0.96) / 0.28)
                col = ramp[2] if swirl > 0.58 else ramp[1]
                alpha = _clamp_byte(fade * 168 + bayer * 28)
                row.append((*col, alpha if alpha > 24 else 0))
            else:
                heat = (1.0 - eff_r * 0.72) + (swirl - 0.45) * 0.68 + (0.20 if stage_idx >= 2 else 0.0)
                if eff_r > 0.76 and stage_idx == 2 and swirl < 0.42:
                    heat -= 0.34  # dark pulsing shell crust before split!
                ci = max(0, min(len(ramp) - 1, round(max(0.0, min(1.0, heat)) * (len(ramp) - 1) + bayer * 0.64)))
                row.append((*ramp[ci], 250))
        pixels.append(row)
    photo = _make_photo(canvas, grid, grid, pixels, scale=2)
    cache[key] = photo
    return photo


def rift_crack_burst(canvas, cache, stage=0):
    """Explosive branching crimson-rose & obsidian energy shatter from the split void orb."""
    stage_idx = max(0, min(3, int(stage)))
    key = ("rift_crack_burst", stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 210, 140  # scaled x2 -> 420x280 violent shatter rupture
    cx, cy = gw * 0.5, gh * 0.5
    reach = (42.0, 74.0, 96.0, 102.0)[stage_idx]
    fade = (1.00, 1.00, 0.78, 0.42)[stage_idx]
    rays = (
        (-1.00, -0.18), (-0.92, 0.38), (-0.64, -0.76), (-0.32, 0.94),
        (0.06, -0.98), (0.38, 0.92), (0.70, -0.70), (0.98, -0.24),
        (0.94, 0.32), (0.62, 0.78), (-0.72, -0.32), (0.18, 0.96),
    )
    segs = []
    for ri, (vx, vy) in enumerate(rays):
        vl = max(1e-4, sqrt(vx * vx + vy * vy))
        ux, uy = vx / vl, vy / vl
        px_u, py_u = -uy, ux
        pts = [(cx, cy)]
        for s in range(1, 6):
            frac = s / 5.0
            jig = (_hash2(ri * 17 + s, s * 11 + stage_idx, 1451) - 0.5) * (9.0 + frac * 14.0)
            pts.append((cx + ux * reach * frac + px_u * jig, cy + uy * reach * frac * 0.76 + py_u * jig * 0.76))
        for s in range(len(pts) - 1):
            ax, ay = pts[s]
            bx, by = pts[s + 1]
            thick = (1.0 - (s / 5.0) * 0.72) * (2.8 if stage_idx < 2 else 2.0)
            segs.append((ax, ay, bx, by, thick))

    pixels = []
    for y in range(gh):
        row = []
        for x in range(gw):
            best = 9.0
            for ax, ay, bx, by, thick in segs:
                pad = thick * 2.4 + 2.0
                if x < min(ax, bx) - pad or x > max(ax, bx) + pad or y < min(ay, by) - pad or y > max(ay, by) + pad:
                    continue
                sdx, sdy = bx - ax, by - ay
                sl2 = sdx * sdx + sdy * sdy
                if sl2 < 1e-4:
                    continue
                t = max(0.0, min(1.0, ((x - ax) * sdx + (y - ay) * sdy) / sl2))
                d = sqrt((x - (ax + sdx * t)) ** 2 + (y - (ay + sdy * t)) ** 2)
                ratio = d / max(0.5, thick)
                if ratio < best:
                    best = ratio
            if best > 2.1:
                row.append((0, 0, 0, 0))
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            if best < 0.42:
                col = (255, 246, 252)
                alpha = _clamp_byte(252 * fade)
            elif best < 0.96:
                col = (242, 68, 114) if (x + y) % 2 else (178, 52, 184)
                alpha = _clamp_byte(236 * fade)
            elif best < 1.52:
                col = (72, 22, 98)
                alpha = _clamp_byte(196 * fade + bayer * 24)
            else:
                fall = max(0.0, 1.0 - (best - 1.52) / 0.58)
                col = (18, 6, 30)
                alpha = _clamp_byte(fall * 158 * fade + bayer * 26)
            row.append((*col, alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def _stamp_aaa_filament(buf, gw, gh, p0, p1, *, sag=0.0, vib_amp=0.0, vib_phase=0.0,
                        taut=0.5, fade=1.0, glint_t=-1.0, severed=False, seed=0):
    """Rasterize a razor-thin, gossamer AAA pixel-art silk filament without self-accumulation!

    Uses a per-strand stamp mask so sub-steps along ONE strand take `max()` (staying
    razor-thin 1-grid-px core!), while crossings between DIFFERENT strands add a crisp
    specular star-knot only at true intersections!
    """
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    dist = sqrt(dx * dx + dy * dy)
    if dist < 1.0:
        return
    nx, ny = -dy / dist, dx / dist
    steps = max(4, int(dist * 1.8))
    inv_steps = 1.0 / steps
    # Restrained gossamer brightness: soft lilac/cyan during weave, white-hot ONLY at taut=1.0!
    core_boost = 0.56 + 0.48 * (taut ** 1.6)
    halo_r = 1.45 + 0.35 * taut
    strand_best = {}

    for s in range(steps + 1):
        t = s * inv_steps
        if severed and 0.34 < t < 0.68:
            continue
        bx = x0 + dx * t
        by = y0 + dy * t
        if severed:
            if t <= 0.34:
                recoil = ((t / 0.34) ** 2.2)
                curl = sin(recoil * 9.0 + seed) * 5.5 * recoil
                pull_back = -recoil * 5.0
            else:
                recoil = (((1.0 - t) / 0.32) ** 2.2)
                curl = -sin(recoil * 9.0 + seed * 1.3) * 5.5 * recoil
                pull_back = recoil * 5.0
            px = bx + nx * curl + (dx / dist) * pull_back
            py = by + ny * curl + (dy / dist) * pull_back
            end_fade = 1.0 - recoil * 0.38
        else:
            envelope = sin(t * tau * 0.5)
            catenary = sag * (envelope ** 0.85)
            harmonic = vib_amp * sin(t * 9.42477 + vib_phase) * envelope
            px = bx + nx * harmonic
            py = by + catenary + ny * harmonic
            end_fade = 1.0

        local_e = core_boost * fade * end_fade
        ix0, iy0 = int(px), int(py)
        for oy in range(-1, 3):
            yy = iy0 + oy
            if not (0 <= yy < gh):
                continue
            for ox in range(-1, 3):
                xx = ix0 + ox
                if not (0 <= xx < gw):
                    continue
                d = sqrt((xx - px) ** 2 + (yy - py) ** 2)
                if d > halo_r:
                    continue
                if d < 0.48:
                    val = local_e
                elif d < 0.95:
                    val = local_e * 0.54
                else:
                    val = local_e * max(0.0, (halo_r - d) / (halo_r - 0.95)) * 0.24
                k = yy * gw + xx
                prev = strand_best.get(k, 0.0)
                if val > prev:
                    strand_best[k] = val

        # Tiny 1-2px specular dewdrop tension glint riding smoothly down taut strands!
        if not severed and glint_t >= 0.0 and abs(t - glint_t) < inv_steps * 0.9:
            gx, gy = round(px), round(py)
            for oy, ox, b_mul in ((0, 0, 1.32), (-1, 0, 0.88), (1, 0, 0.88), (0, -1, 0.88), (0, 1, 0.88)):
                if 0 <= gx + ox < gw and 0 <= gy + oy < gh:
                    k = (gy + oy) * gw + (gx + ox)
                    strand_best[k] = max(strand_best.get(k, 0.0), b_mul * fade)

    cyan_w = 0.85 if (seed % 2 == 0 or taut > 0.8) else 0.35
    for k, val in strand_best.items():
        yy, xx = divmod(k, gw)
        old_e, old_c = buf[yy][xx]
        # True strand-to-strand intersection creates a tiny gleaming knot!
        knot = min(old_e, val) * 0.45 if (old_e > 0.36 and val > 0.36) else 0.0
        buf[yy][xx] = (min(1.45, max(old_e, val) + knot), max(old_c, cyan_w * taut))


def _shade_aaa_silk_buffer(buf, gw, gh, fade=1.0):
    """Shade razor-thin gossamer Noktakoro silk: plum shadow -> moon-lilac -> cyan sheen -> pearl knot."""
    pixels = []
    for y in range(gh):
        b_row = buf[y]
        bayer_y = _BAYER_4[y & 3]
        out_row = []
        for x in range(gw):
            e, c_bias = b_row[x]
            if e <= 0.08:
                out_row.append((0, 0, 0, 0))
                continue
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            ed = e + bayer * 0.09
            if ed > 1.02:
                # Pure-white breaking tension spine / intersection star-knot!
                col = (255, 250, 255)
                alpha = _clamp_byte(248 * fade)
            elif ed > 0.72:
                # Crisp cold-cyan or pale moon-pearl gossamer core
                col = (168, 232, 252) if c_bias > 0.5 else (228, 206, 255)
                alpha = _clamp_byte(226 * fade)
            elif ed > 0.44:
                # Rich Noktakoro moon-lilac silk thread
                col = (166, 122, 236)
                alpha = _clamp_byte(192 * fade + bayer * 18)
            elif ed > 0.22:
                # Deep plum-indigo translucent aura
                col = (92, 48, 162)
                alpha = _clamp_byte(134 * fade + bayer * 22)
            else:
                col = (34, 16, 66)
                alpha = _clamp_byte(min(1.0, e * 4.0) * 92 * fade + bayer * 22)
            out_row.append((*col, alpha if alpha > 22 else 0))
        pixels.append(out_row)
    return pixels


def silk_web_snare(canvas, cache, frame=0, stage=0):
    """Sleek, delicate 5-chord marionette diamond-cradle binding (keeps enemy sprite clean & readable)."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("silk_web_snare", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 96, 80  # scaled x2 -> 192x160 compact razor-sharp binding prism
    cx, cy = gw * 0.5, gh * 0.5
    fade = (0.88, 1.00, 0.56)[stage_idx]
    scale_r = (1.00, 0.82, 1.06)[stage_idx]
    taut = (0.42, 0.96, 0.68)[stage_idx]
    severed = (stage_idx == 2)
    buf = [[(0.0, 0.0)] * gw for _ in range(gh)]

    rx, ry = 35.0 * scale_r, 28.0 * scale_r
    # 5 sleek asymmetric cat's-cradle chords framing an open window around the target!
    chord_pairs = (
        (22, 162), (162, 298), (298, 56), (56, 206), (206, 338),
    )
    for ci, (d0, d1) in enumerate(chord_pairs):
        a0, a1 = d0 * tau / 360.0, d1 * tau / 360.0
        p0 = (cx + cos(a0) * rx * 1.15, cy + sin(a0) * ry * 1.15)
        p1 = (cx + cos(a1) * rx * 1.15, cy + sin(a1) * ry * 1.15)
        vib = 0.55 if stage_idx == 0 else (0.25 if stage_idx == 1 else 0.0)
        glint = ((frame_idx * 0.33 + ci * 0.21) % 1.0) if stage_idx < 2 else -1.0
        _stamp_aaa_filament(buf, gw, gh, p0, p1,
                            vib_amp=vib, vib_phase=frame_idx * 2.1 + ci,
                            taut=taut, fade=fade, glint_t=glint,
                            severed=severed, seed=ci + 1)

    pixels = _shade_aaa_silk_buffer(buf, gw, gh, fade=1.0)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def shadow_canopy_dome(canvas, cache, frame=0, stage=0):
    """Billowing overhead dome of translucent dark-silk Bayer-dithered diamond mesh."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("shadow_canopy_dome", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 160, 88  # scaled x2 -> 320x176 graceful overhead canopy
    cx, cy = gw * 0.5, gh * 0.92
    rx, ry = (56.0, 74.0, 76.0)[stage_idx], (48.0, 66.0, 68.0)[stage_idx]
    fade = (0.76, 1.00, 0.48)[stage_idx]
    phase = frame_idx * 0.85
    pixels = []
    for y in range(gh):
        dy = (y - cy) / ry
        if dy > 0.02:
            pixels.append([(0, 0, 0, 0)] * gw)
            continue
        row = []
        for x in range(gw):
            dx = (x - cx) / rx
            r = sqrt(dx * dx + dy * dy)
            if r > 1.08 or r < 0.16:
                row.append((0, 0, 0, 0))
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            # Graceful undulating silk lattice dome
            fold = sin(dx * 9.0 + phase) * 0.03
            eff_r = r + fold
            if eff_r > 1.03:
                row.append((0, 0, 0, 0))
                continue
            # Fine diagonal woven diamond silk mesh catching moon-pearl sheen!
            mesh1 = abs(((x + y) % 10) - 5.0) < 0.95
            mesh2 = abs(((x - y) % 10) - 5.0) < 0.95
            # Razor-thin gossamer moon-pearl silk rim (delicate floating dome, not thick igloo wall!)
            on_rim = 0.96 <= eff_r <= 1.01
            if on_rim:
                col = (242, 234, 255) if dy < -0.5 else (178, 146, 228)
                alpha = _clamp_byte(216 * fade * max(0.35, -dy))
            elif mesh1 or mesh2:
                col = (196, 176, 240) if (mesh1 and mesh2) else (128, 94, 186)
                alpha = _clamp_byte((168 if (mesh1 and mesh2) else 124) * fade + bayer * 22)
            else:
                # Subtle sheer twilight silk veil
                sheen = max(0.0, (-dy) * 0.65)
                col = (44, 24, 76) if sheen < 0.45 else (76, 48, 122)
                alpha = _clamp_byte((64 + sheen * 42) * fade + bayer * 28)
            row.append((*col, alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def silken_reprieve_threads(canvas, cache, stage=0):
    """Opalescent pearl-lilac & pale-rose curved threads weaving softly across the party."""
    stage_idx = max(0, min(2, int(stage)))
    key = ("silken_reprieve_threads", stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 160, 84  # scaled x2 -> 320x168 graceful party thread veil
    fade = (0.76, 1.00, 0.46)[stage_idx]
    phase = stage_idx * 0.9
    pixels = []
    for y in range(gh):
        v = y / max(1, gh - 1)
        row = []
        for x in range(gw):
            u = x / max(1, gw - 1)
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            env = sin(u * tau * 0.5) ** 0.7
            # 3 braided luminous silk waves weaving smoothly across the allies
            d1 = abs(v - (0.34 + sin(u * tau * 1.5 + phase) * 0.16))
            d2 = abs(v - (0.52 + cos(u * tau * 1.2 - phase) * 0.14))
            d3 = abs(v - (0.68 - sin(u * tau * 1.8 + phase * 0.6) * 0.13))
            d = min(d1, d2, d3)
            if d > 0.055 or env < 0.12:
                row.append((0, 0, 0, 0))
                continue
            core = max(0.0, 1.0 - d / 0.055)
            if core > 0.64:
                col = (255, 246, 255)
            elif core > 0.34:
                col = (232, 188, 238) if d == d1 else (196, 224, 248) if d == d2 else (246, 206, 222)
            else:
                col = (128, 86, 178)
            alpha = _clamp_byte(core * env * 228 * fade + bayer * 22)
            row.append((*col, alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def obsidian_silk_beam(canvas, cache, frame=0, stage=0):
    """Piercing downward-left jet-black & silver-lilac silk lance spat from The Ancient into the floor."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("obsidian_silk_beam", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 132, 96  # scaled x2 -> 264x192 beam: entry (+96,-68) -> floor impact (-96,+76)
    ax, ay = 114.0, 14.0
    bx, by = 18.0, 86.0
    sdx, sdy = bx - ax, by - ay
    slen = sqrt(sdx * sdx + sdy * sdy)
    ux, uy = sdx / slen, sdy / slen
    nx, ny = -uy, ux
    half_w = (5.5, 9.5, 6.0)[stage_idx]
    fade = (0.94, 1.00, 0.50)[stage_idx]
    phase = frame_idx * (tau / 3.0)
    pixels = []
    for y in range(gh):
        row = []
        for x in range(gw):
            px, py = x - ax, y - ay
            along = px * ux + py * uy
            if along < -4.0 or along > slen + 8.0:
                row.append((0, 0, 0, 0))
                continue
            perp = px * nx + py * ny
            t_along = max(0.0, min(1.0, along / slen))
            local_hw = half_w * (0.68 + 0.52 * t_along)
            dist_n = abs(perp) / max(0.8, local_hw)
            if dist_n > 1.45:
                row.append((0, 0, 0, 0))
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            # Pitch-obsidian razor core wrapped tightly in spiraling silver-lilac silk threads!
            helix = abs((perp / max(1.0, local_hw)) - sin(t_along * 18.0 - phase * 2.0) * 0.72)
            if dist_n < 0.42:
                # Blinding pitch-black void spine with faint razor-lilac shimmer center!
                col = (242, 232, 255) if (abs(perp) < 0.85 and int(along + frame_idx * 4) % 7 < 3) else (10, 5, 18)
                alpha = _clamp_byte(252 * fade)
            elif helix < 0.24 or dist_n < 0.86:
                col = (228, 198, 255) if helix < 0.20 else (138, 78, 206) if (x + y) % 2 else (44, 18, 76)
                alpha = _clamp_byte(236 * fade + bayer * 18)
            else:
                fall = max(0.0, 1.0 - (dist_n - 0.86) / 0.59)
                col = (68, 28, 112)
                alpha = _clamp_byte(fall * 168 * fade + bayer * 26)
            row.append((*col, alpha if alpha > 24 else 0))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def spider_mound(canvas, cache, frame=0, stage=0):
    """Towering lopsided mound of glossy black spiders turning purple with glowing cracks before exploding!"""
    frame_idx = frame % 4
    stage_idx = max(0, min(4, int(stage)))
    # 0=boiling out, 1=tall heap, 2=towering leaning/toppling + violet cracks,
    # 3=blinding purple cracked overcharge, 4=scuttling back into the hole!
    key = ("spider_mound", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 180, 116  # scaled x2 -> 360x232 towering mound nearly enveloping the enemy sky!
    cx, base_y = gw * 0.52, gh - 3
    mound_rx = (56.0, 74.0, 82.0, 86.0, 58.0)[stage_idx]
    mound_h = (34.0, 68.0, 96.0, 102.0, 24.0)[stage_idx]
    # Precarious leftward overhang tilt making stages 2 & 3 look ready to TOPPLE OVER!
    lean = (0.0, -0.10, -0.26, -0.32, 0.0)[stage_idx]
    purple_charge = (0.0, 0.12, 0.68, 1.00, 0.25)[stage_idx]
    fade = 0.82 if stage_idx == 4 else 1.0
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]

    # Precompute sharp internal fracture cracks glowing bright purple/white inside the mound!
    crack_segs = []
    if stage_idx in (2, 3):
        crack_roots = (
            (-0.34, 0.18, -0.68, 0.72), (-0.10, 0.10, -0.24, 0.86),
            (0.08, 0.12, 0.22, 0.82), (0.30, 0.20, 0.58, 0.70),
            (-0.46, 0.44, 0.12, 0.58), (0.42, 0.42, -0.18, 0.54),
        )
        for ci, (u0, v0, u1, v1) in enumerate(crack_roots):
            pts = []
            for s in range(6):
                ft = s / 5.0
                uu = u0 + (u1 - u0) * ft
                vv = v0 + (v1 - v0) * ft
                jig = (_hash2(ci * 11 + s, s * 7 + ci, 1787) - 0.5) * 0.18
                py = base_y - vv * mound_h
                skew_x = (base_y - py) * lean * 0.68
                px = cx + skew_x + (uu + jig) * mound_rx * 0.78
                pts.append((px, py))
            for s in range(len(pts) - 1):
                crack_segs.append((pts[s][0], pts[s][1], pts[s + 1][0], pts[s + 1][1]))

    # 1. Dense churning mound body leaning precariously leftward like it's about to topple!
    for y in range(gh):
        dy = base_y - y
        if dy < 0:
            continue
        # Horizontal skew increases dramatically with height for authentic overhanging topple!
        skew_x = dy * lean * 0.68
        for x in range(gw):
            dx = (x - cx) - skew_x
            nx = dx / max(1.0, mound_rx)
            if abs(nx) > 1.06:
                continue
            bump = ((_vnoise(x * 0.16 + frame_idx * 1.1, y * 0.10 + frame_idx * 0.7, 1709) - 0.5) * 11.0
                    + sin(x * 0.30 - frame_idx * 1.8) * 3.0)
            # Bulging top contour for heavy overhanging spider mass!
            cap = mound_h * (max(0.0, 1.0 - nx * nx) ** 0.58) + bump
            if dy <= cap:
                speck = _hash2(x + frame_idx * 3, y - frame_idx * 2, 1721)
                edge = cap - dy
                # Check glowing purple energy cracks tearing through the dark spider heap!
                crack_d = 9.0
                if crack_segs:
                    for ax, ay, bx, by in crack_segs:
                        pad = 4.5
                        if x < min(ax, bx) - pad or x > max(ax, bx) + pad or y < min(ay, by) - pad or y > max(ay, by) + pad:
                            continue
                        sdx, sdy = bx - ax, by - ay
                        sl2 = sdx * sdx + sdy * sdy
                        if sl2 < 1e-4:
                            continue
                        t = max(0.0, min(1.0, ((x - ax) * sdx + (y - ay) * sdy) / sl2))
                        d = sqrt((x - (ax + sdx * t)) ** 2 + (y - (ay + sdy * t)) ** 2)
                        if d < crack_d:
                            crack_d = d

                crack_w = 1.6 if stage_idx == 2 else 2.5
                if crack_d < crack_w * 0.68:
                    col = (255, 244, 255) if stage_idx == 3 else (238, 178, 255)
                    alpha = _clamp_byte(255 * fade)
                elif crack_d < crack_w * 1.55:
                    col = (186, 72, 248) if (x + y) % 2 == 0 else (142, 42, 212)
                    alpha = _clamp_byte(248 * fade)
                elif edge < 2.6:
                    # Purple-lit rim when overcharging!
                    col = ((188, 114, 246) if (purple_charge > 0.5 and speck > 0.42)
                           else (74, 46, 108) if speck > 0.55 else (14, 8, 22))
                    alpha = _clamp_byte((234 if speck > 0.2 else 174) * fade)
                elif speck > 0.88:
                    col = (206, 134, 255) if purple_charge > 0.4 else (146, 118, 192)
                    alpha = _clamp_byte(248 * fade)
                else:
                    # Shift chitin mass deeply toward vibrant dark royal-purple as energy builds!
                    br = _clamp_byte(10 + purple_charge * 68 + (24 if speck > 0.55 else 0))
                    bg = _clamp_byte(6 + purple_charge * 18 + (16 if speck > 0.55 else 0))
                    bb = _clamp_byte(16 + purple_charge * 108 + (34 if speck > 0.55 else 0))
                    col = (br, bg, bb)
                    alpha = _clamp_byte(255 * fade)
                pixels[y][x] = (*col, alpha)

    # 2. Stamp 44 distinct tiny spiders writhing over the towering overhanging slope!
    count = (22, 36, 44, 46, 20)[stage_idx]
    for si in range(count):
        seed_u = (_hash2(si, 7, 1733) - 0.5) * 1.90
        max_h = max(3.0, mound_h * (max(0.0, 1.0 - (seed_u * 0.84) ** 2) ** 0.58))
        sy = base_y - _hash2(si, 19, 1741) * max_h
        skew_x = (base_y - sy) * lean * 0.68
        sx = cx + skew_x + seed_u * mound_rx * 0.90 + sin(frame_idx * 2.1 + si) * (3.2 if stage_idx != 3 else 4.5)
        ix, iy = round(sx), round(sy)
        if not (4 <= ix < gw - 4 and 4 <= iy < gh - 4):
            continue
        b_col = (56, 22, 92, _clamp_byte(255 * fade)) if purple_charge > 0.5 else (14, 10, 22, _clamp_byte(255 * fade))
        g_col = (212, 148, 255, _clamp_byte(248 * fade)) if purple_charge > 0.4 else (128, 104, 172, _clamp_byte(245 * fade))
        e_col = (255, 224, 255, _clamp_byte(255 * fade)) if stage_idx == 3 else (242, 72, 118, _clamp_byte(255 * fade)) if si % 3 == 0 else (232, 208, 255, _clamp_byte(255 * fade))
        for ox in (-1, 0, 1):
            pixels[iy][ix + ox] = b_col
            if iy + 1 < gh:
                pixels[iy + 1][ix + ox] = b_col
        pixels[iy][ix] = g_col
        if si % 2 == 0:
            pixels[iy + 1][ix - 1] = e_col
        kick = 1 if (frame_idx + si) % 2 else -1
        for lx, ly in ((-2, -1), (2, -1), (-2, 1 + kick // 2), (2, 1 - kick // 2)):
            if 0 <= iy + ly < gh and 0 <= ix + lx < gw:
                pixels[iy + ly][ix + lx] = b_col

    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



# Exact battle-pixel fingertip offsets (relative to 304x264 Loom-Keeper center) for 4 frames x 6 arms x 2 fingers!
_LOOM_KEEPER_TIPS = (
    (((-124, 0), (-131, -2)), ((-82, 66), (-90, 68)), ((-49, 108), (-57, 110)),
     ((110, 10), (102, 12)), ((53, 50), (47, 45)), ((33, 114), (25, 112))),
    (((-83, 25), (-91, 28)), ((-145, -83), (-141, -89)), ((-105, 112), (-113, 109)),
     ((124, -105), (127, -98)), ((112, 69), (104, 72)), ((79, 107), (71, 108))),
    (((-145, -97), (-143, -104)), ((-120, 80), (-128, 78)), ((-33, 82), (-38, 88)),
     ((39, 21), (34, 15)), ((131, -83), (134, -76)), ((17, 115), (10, 112))),
    (((-78, -128), (-72, -125)), ((-142, -88), (-137, -93)), ((-142, -24), (-138, -30)),
     ((47, -124), (54, -128)), ((116, -93), (122, -89)), ((114, -30), (118, -24))),
)


def loom_puppet_threads(canvas, cache, arm_frame=0, stage=0):
    """AAA multi-arm marionette silk rig synced to all 6 moving ball-jointed puppet arms!

    Drawn centered at `offset(lk_pos, 0, 16)` (472x308 battle area).
    - stage=0: unfurling catenary threads dropping from all 12 fingertips
    - stage=1: active alternating arm-pulling & harmonic string plucking across arm_frame 0..2
    - stage=2: blinding bone-straight breaking tension on arm_frame 3
    - stage=3: violent mid-air snap & helical recoil curls back to the 6 raised hands
    """
    af = max(0, min(3, int(arm_frame)))
    st = max(0, min(3, int(stage)))
    key = ("loom_puppet_threads", af, st)
    if key in cache:
        return cache[key]
    gw, gh = 236, 154  # scaled x2 -> 472x308
    # lk_pos maps to grid (cx, cy_lk) since sprite is drawn at offset(lk_pos, 0, 16)
    cx, cy_lk = gw * 0.5, gh * 0.5 - 8.0
    fade = (0.85, 1.00, 1.00, 0.62)[st]
    severed = (st == 3)
    buf = [[(0.0, 0.0)] * gw for _ in range(gh)]

    # Target marionette control harness points below Loom-Keeper (left foe, right foe, cross-bridges)
    # In battle coords relative to lk_pos (foe_cx, 110): enemies sit around dx in [-75..+75], dy in [+95..+128]
    anchors_rel = (
        # Arm 0 (L-upper) -> left foe crown & cross-right shoulder
        ((-72, 98), (48, 108)),
        # Arm 1 (L-mid) -> left foe torso & outer-left pin
        ((-92, 112), (-54, 118)),
        # Arm 2 (L-lower) -> left foe ankle-bind & center-low cross
        ((-66, 132), (-8, 124)),
        # Arm 3 (R-upper) -> right foe crown & cross-left shoulder
        ((72, 106), (-46, 102)),
        # Arm 4 (R-mid) -> right foe torso & outer-right pin
        ((94, 118), (56, 122)),
        # Arm 5 (R-lower) -> right foe ankle-bind & center-low cross
        ((68, 134), (12, 126)),
    )

    # 1. All 12 primary marionette control cords locked pixel-for-pixel onto the 6 moving hands!
    # (No vertical bars blocking the 3-eyed mask — 100% pure fingertip puppetry!)
    tips_frame = _LOOM_KEEPER_TIPS[af]
    for arm_i in range(6):
        for fi in (0, 1):
            tx_b, ty_b = tips_frame[arm_i][fi]
            ax_b, ay_b = anchors_rel[arm_i][fi]
            p_hand = (cx + tx_b * 0.5, cy_lk + ty_b * 0.5)
            p_target = (cx + ax_b * 0.5, cy_lk + ay_b * 0.5)
            if st == 0:
                # Shooting downward to hook the targets (72% extended with graceful slack)
                p_end = (p_hand[0] + (p_target[0] - p_hand[0]) * 0.78,
                         p_hand[1] + (p_target[1] - p_hand[1]) * 0.78)
                _stamp_aaa_filament(buf, gw, gh, p_hand, p_end,
                                    sag=5.5, taut=0.55, fade=fade,
                                    glint_t=0.88, seed=arm_i * 2 + fi)
            elif st == 1:
                # Dynamic per-arm tension! High-hauled hands pull bone-straight & blaze cyan-white!
                is_hauling = (ty_b < -20)
                taut_v = 0.98 if is_hauling else 0.48
                sag_v = 0.0 if is_hauling else 4.2
                vib_v = 1.15 if is_hauling else 0.35
                glint = ((af * 0.31 + arm_i * 0.17 + fi * 0.41) % 1.0) if is_hauling else -1.0
                _stamp_aaa_filament(buf, gw, gh, p_hand, p_target,
                                    sag=sag_v, vib_amp=vib_v, vib_phase=af * 2.2 + arm_i,
                                    taut=taut_v, fade=fade, glint_t=glint,
                                    seed=arm_i * 2 + fi)
            elif st == 2:
                # Maximum breaking tension on Frame 3! Every cord razor-straight & incandescent!
                _stamp_aaa_filament(buf, gw, gh, p_hand, p_target,
                                    sag=0.0, vib_amp=0.25, vib_phase=arm_i,
                                    taut=1.0, fade=1.0, glint_t=0.45 + (fi * 0.22),
                                    seed=arm_i * 2 + fi)
            else:
                # Severed recoil whip!
                _stamp_aaa_filament(buf, gw, gh, p_hand, p_target,
                                    taut=0.85, fade=fade, severed=True,
                                    seed=arm_i * 2 + fi + 5)

    # 3. Horizontal cross-binding tension bridge linking the snared enemies together!
    if st in (1, 2, 3):
        for bi, (p_a, p_b) in enumerate((
            ((cx - 46, cy_lk + 52), (cx + 46, cy_lk + 56)),
            ((cx - 36, cy_lk + 64), (cx + 36, cy_lk + 60)),
        )):
            _stamp_aaa_filament(buf, gw, gh, p_a, p_b,
                                sag=0.0 if st == 2 else 1.8,
                                taut=1.0 if st == 2 else 0.65,
                                fade=fade * 0.88,
                                glint_t=0.5 if st == 2 else -1.0,
                                severed=severed, seed=bi + 41)

    pixels = _shade_aaa_silk_buffer(buf, gw, gh, fade=1.0)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def onyx_sever_threads(canvas, cache, frame=0, stage=0):
    """AAA edge-to-edge converging razor silk filaments for Weaver Onyx Sever."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("onyx_sever_threads", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 196, 116  # scaled x2 -> 392x232 wide converging thread field
    cx, cy = gw * 0.5, gh * 0.5
    fade = (0.88, 1.00, 0.52)[stage_idx]
    taut = (0.58, 1.00, 0.82)[stage_idx]
    severed = (stage_idx == 2)
    buf = [[(0.0, 0.0)] * gw for _ in range(gh)]

    # 7 sleek asymmetric full-span razor cords piercing cleanly across the target!
    angles = (0.18, 0.64, 1.12, 1.68, 2.22, 2.72, -0.42)
    for ai, ang in enumerate(angles):
        off_perp = ((ai % 3) - 1) * 6.5
        ca, sa = cos(ang), sin(ang)
        px_off, py_off = -sa * off_perp, ca * off_perp
        p0 = (cx - ca * 94.0 + px_off, cy - sa * 54.0 + py_off)
        p1 = (cx + ca * 94.0 + px_off, cy + sa * 54.0 + py_off)
        _stamp_aaa_filament(buf, gw, gh, p0, p1,
                            sag=2.0 if stage_idx == 0 else 0.0,
                            vib_amp=0.65 if stage_idx == 0 else (0.25 if stage_idx == 1 else 0.0),
                            vib_phase=frame_idx * 2.1 + ai,
                            taut=0.45 if stage_idx == 0 else (0.98 if stage_idx == 1 else 0.72),
                            fade=fade,
                            glint_t=((frame_idx * 0.31 + ai * 0.19) % 1.0) if stage_idx < 2 else -1.0,
                            severed=severed, seed=ai + 60)

    pixels = _shade_aaa_silk_buffer(buf, gw, gh, fade=1.0)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def fate_thread_curtain(canvas, cache, frame=0, stage=0):
    """Vertical razor-thin silver-lilac fate-threads: 0=taut descending, 1=blinding snap, 2=severed curling."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("fate_thread_curtain", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 200, 128  # scaled x2 -> 400x256 full enemy-side vertical suspension threads
    fade = (0.88, 1.00, 0.46)[stage_idx]
    strands = tuple(14 + (i * 13 + (i % 3) * 5) for i in range(14) if 14 + (i * 13 + (i % 3) * 5) < gw - 10)
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for si, sx in enumerate(strands):
        sway = sin(frame_idx * 2.1 + si * 0.9) * (1.2 if stage_idx == 0 else 0.0)
        for y in range(gh):
            v = y / max(1, gh - 1)
            # Snap gap opens clean across the middle on stage 2 as severed ends recoil & curl!
            if stage_idx == 2 and 0.36 < v < 0.64:
                continue
            if stage_idx == 2:
                curl = sin((v - 0.5) * 14.0 + si) * (6.0 * (1.0 - abs(v - 0.5) * 1.8))
            else:
                curl = sway * sin(v * tau * 0.5)
            ix = round(sx + curl)
            if not (1 <= ix < gw - 1):
                continue
            if stage_idx == 1:
                col = (255, 250, 255, 255)
                pixels[y][ix] = col
                if y % 2 == 0:
                    pixels[y][ix - 1] = (198, 166, 248, 200)
                    pixels[y][ix + 1] = (198, 166, 248, 200)
            else:
                col = (232, 222, 255, _clamp_byte(232 * fade)) if (y + si) % 3 else (152, 118, 218, _clamp_byte(208 * fade))
                pixels[y][ix] = col
                if stage_idx == 0 and y % 4 == 0:
                    pixels[y][ix + 1] = (108, 74, 168, _clamp_byte(128 * fade))
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def silk_cathedral_backdrop(canvas, cache, frame=0):
    """Full-arena abyssal cathedral of faint parallax silk-warp filaments & suspended pearl dust."""
    frame_idx = frame % 3
    key = ("silk_cathedral_backdrop", frame_idx)
    if key in cache:
        return cache[key]
    gw, gh = 240, 80  # scaled x4 -> 960x320 full-stage domain transformation!
    pixels = []
    # Subtle slanted cathedral silk-warp strands fanning from high overhead off both screen edges
    vanish_x, vanish_y = 84.0, -48.0
    for y in range(gh):
        v = y / max(1, gh - 1)
        bayer_y = _BAYER_4[y & 3]
        row = []
        for x in range(gw):
            u = x / max(1, gw - 1)
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            # Deep obsidian-plum cathedral vignette (darker center so Loom-Keeper pops razor-sharp!)
            dx_c = (u - 0.36)
            vig = min(1.0, dx_c * dx_c * 2.1 + (1.0 - v) * 0.25)
            r = _clamp_byte(7 + 16 * (1.0 - v) * 0.65 + bayer * 3)
            g = _clamp_byte(4 + 8 * (1.0 - v) * 0.55 + bayer * 2)
            b = _clamp_byte(15 + 34 * (1.0 - v) * 0.72 + bayer * 5)

            # Diagonal faint parallax silk warps sweeping radially from high ceiling!
            ang = atan2(y - vanish_y, x - vanish_x)
            warp_wave = abs(sin((ang * 26.0) + frame_idx * 0.08))
            warp_lit = max(0.0, 1.0 - warp_wave / 0.09) * (0.28 + 0.52 * vig) * (0.45 + 0.55 * (1.0 - v * 0.5))
            if warp_lit > 0.14:
                r = _clamp_byte(r + 128 * warp_lit)
                g = _clamp_byte(g + 112 * warp_lit)
                b = _clamp_byte(b + 196 * warp_lit)
            # Crisp suspended pearl cathedral dust specks drifting slowly
            sp = _hash2(x + frame_idx * 2, y - frame_idx, 2003)
            if sp > 0.994:
                r, g, b = (212, 232, 255) if (x + y) % 2 else (196, 168, 240)
            row.append((r, g, b, 224))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


def spindle_halo_wheel(canvas, cache, frame=0):
    """Slow-rotating broken antique-silver & icy-cyan occult spindle-wheel hovering behind Loom-Keeper."""
    frame_idx = frame % 4
    key = ("spindle_halo_wheel", frame_idx)
    if key in cache:
        return cache[key]
    gw, gh = 168, 128  # scaled x2 -> 336x256 dramatic occult halo
    cx, cy = gw * 0.5, gh * 0.52
    rot = frame_idx * (tau / 24.0)
    buf = [[(0.0, 0.0)] * gw for _ in range(gh)]

    # 1. Outer broken crescent ring + inner counter-ring
    for deg in range(0, 360, 2):
        # Leave two eerie broken voids on top-right & bottom-left
        if (22 < deg < 58) or (202 < deg < 238):
            continue
        a = (deg * tau / 360.0) + rot
        px = cx + cos(a) * 62.0
        py = cy + sin(a) * 52.0
        ix, iy = round(px), round(py)
        if 0 <= ix < gw and 0 <= iy < gh:
            buf[iy][ix] = (0.92, 0.72)
            if 0 <= iy + 1 < gh:
                buf[iy + 1][ix] = (0.58, 0.6)
    for deg in range(0, 360, 3):
        a = (deg * tau / 360.0) - rot * 1.4
        px = cx + cos(a) * 44.0
        py = cy + sin(a) * 38.0
        ix, iy = round(px), round(py)
        if 0 <= ix < gw and 0 <= iy < gh:
            buf[iy][ix] = (0.76, 0.5)

    # 2. Eight delicate radial needle-spokes extending slightly beyond the outer wheel
    for si in range(8):
        a = (si * tau / 8.0) + rot
        p0 = (cx + cos(a) * 44.0, cy + sin(a) * 38.0)
        p1 = (cx + cos(a) * 74.0, cy + sin(a) * 61.0)
        _stamp_aaa_filament(buf, gw, gh, p0, p1, taut=0.65, fade=0.82, seed=si + 90)

    pixels = _shade_aaa_silk_buffer(buf, gw, gh, fade=0.84)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def world_cut_slashes(canvas, cache, stage=0):
    """5 staggered full-width razor white-cyan dimension-cut silk slashes across the enemy domain!"""
    stage_idx = max(0, min(3, int(stage)))
    key = ("world_cut_slashes", stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 260, 130  # scaled x2 -> 520x260 colossal anime dimension-cut
    fade = (1.00, 1.00, 0.86, 0.44)[stage_idx]
    # Slash list: (p0, p1, appear_stage, width)
    slashes = (
        ((14.0, 26.0), (246.0, 104.0), 0, 4.8),
        ((244.0, 18.0), (16.0, 114.0), 0, 4.4),
        ((6.0, 68.0), (254.0, 62.0), 1, 5.4),
        ((52.0, 6.0), (206.0, 124.0), 1, 3.8),
        ((212.0, 8.0), (46.0, 124.0), 2, 3.8),
    )
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for si, (p0, p1, req_st, base_w) in enumerate(slashes):
        if stage_idx < req_st:
            continue
        x0, y0 = p0
        x1, y1 = p1
        sdx, sdy = x1 - x0, y1 - y0
        slen = sqrt(sdx * sdx + sdy * sdy)
        ux, uy = sdx / slen, sdy / slen
        nx, ny = -uy, ux
        w_scale = 1.0 if stage_idx < 3 else 0.72
        steps = int(slen * 1.4)
        for s in range(steps + 1):
            t = s / steps
            bx, by = x0 + sdx * t, y0 + sdy * t
            taper = sin(t * tau * 0.5) ** 0.55
            hw = base_w * taper * w_scale
            ir = int(hw) + 2
            for off in range(-ir, ir + 1):
                ad = abs(off)
                if ad > hw + 1.2:
                    continue
                ix, iy = round(bx + nx * off), round(by + ny * off)
                if not (0 <= ix < gw and 0 <= iy < gh):
                    continue
                d_n = ad / max(0.5, hw)
                if d_n < 0.34:
                    col = (255, 255, 255, _clamp_byte(255 * fade))
                elif d_n < 0.76:
                    col = (168, 236, 255, _clamp_byte(242 * fade)) if si % 2 == 0 else (228, 198, 255, _clamp_byte(242 * fade))
                else:
                    col = (118, 62, 206, _clamp_byte(178 * fade * max(0.0, 1.0 - (d_n - 0.76) / 0.55)))
                if col[3] > pixels[iy][ix][3]:
                    pixels[iy][ix] = col
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



# ── Seer (Ondastela / Blue Stone) Bayer-dithered celestial textures ──

def _stamp_star_diamond(pixels, gw, gh, cx, cy, rx, ry, core, mid, glow, alpha=1.0):
    """Crisp 4-point anisotropic pixel star with diamond core and Bayer-dithered corona."""
    irx, iry = int(rx) + 2, int(ry) + 2
    for oy in range(-iry, iry + 1):
        iy = round(cy) + oy
        if not (0 <= iy < gh):
            continue
        ay = abs(oy)
        bayer_y = _BAYER_4[iy & 3]
        for ox in range(-irx, irx + 1):
            ix = round(cx) + ox
            if not (0 <= ix < gw):
                continue
            ax = abs(ox)
            # Crisp 4-point concave astroid flare (cross spikes + compact core)
            d_core = (ax / max(0.8, rx * 0.34)) + (ay / max(0.8, ry * 0.34))
            d_spike_h = (ax / max(1.0, rx)) + (ay / 1.35)
            d_spike_v = (ay / max(1.0, ry)) + (ax / 1.35)
            d_min = min(d_core, d_spike_h, d_spike_v)
            if d_min > 1.08:
                continue
            bayer = (bayer_y[ix & 3] + 0.5) / 16.0 - 0.5
            if d_min < 0.42:
                col = (core[0], core[1], core[2], _clamp_byte(255 * alpha))
            elif d_min < 0.78 + bayer * 0.14:
                col = (mid[0], mid[1], mid[2], _clamp_byte(236 * alpha))
            else:
                a_out = _clamp_byte(168 * alpha * max(0.0, 1.0 - (d_min - 0.76) / 0.36))
                col = (glow[0], glow[1], glow[2], a_out)
            if col[3] > pixels[iy][ix][3]:
                pixels[iy][ix] = col


def _stamp_px_line(pixels, gw, gh, p0, p1, rgb, alpha=210, thickness=0.9):
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    steps = max(1, int(max(abs(dx), abs(dy)) * 1.25))
    r, g, b = rgb
    for s in range(steps + 1):
        t = s / steps
        px, py = x0 + dx * t, y0 + dy * t
        ix, iy = round(px), round(py)
        if 0 <= ix < gw and 0 <= iy < gh:
            if alpha > pixels[iy][ix][3]:
                pixels[iy][ix] = (r, g, b, _clamp_byte(alpha))
        if thickness >= 1.3:
            for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = ix + ox, iy + oy
                if 0 <= nx < gw and 0 <= ny < gh:
                    na = _clamp_byte(alpha * 0.52)
                    if na > pixels[ny][nx][3]:
                        pixels[ny][nx] = (r, g, b, na)


def celestial_astrolabe(canvas, cache, frame=0, locked=False):
    """Concentric silver-brass & sapphire armillary rings with degree ticks & diamond nodes."""
    frame_idx = frame % 4
    lock_key = 1 if locked else 0
    key = ("celestial_astrolabe", frame_idx, lock_key)
    if key in cache:
        return cache[key]
    gw, gh = 128, 128  # scaled x2 -> 256x256 precision celestial seal
    cx, cy = gw * 0.5, gh * 0.5
    rot = frame_idx * (tau / 16.0)
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]

    # Soft inner radial sapphire glow (dithered, never a flat disc)
    core_tint = (196, 240, 255) if locked else (74, 140, 232)
    max_r = 56.0
    for y in range(gh):
        bayer_y = _BAYER_4[y & 3]
        dy = y - cy
        for x in range(gw):
            dx = x - cx
            dist = sqrt(dx * dx + dy * dy)
            if dist > max_r:
                continue
            u = 1.0 - dist / max_r
            bayer = (bayer_y[x & 3] + 0.5) / 16.0
            a = u * u * (0.42 if locked else 0.24)
            if a > bayer * 0.55:
                pixels[y][x] = (core_tint[0], core_tint[1], core_tint[2], _clamp_byte(a * 255))

    ring_main = (255, 252, 238) if locked else (218, 224, 242)
    ring_brass = (255, 234, 178) if locked else (186, 170, 126)
    ring_blue = (196, 244, 255) if locked else (92, 168, 244)

    # Outer ecliptic ring + 24 crisp degree ticks (compact radius=45 so seal never clips top bar)
    for deg in range(0, 360, 1):
        a = deg * tau / 360.0 + rot * 0.5
        for rr, col, al in ((45.0, ring_blue, 210), (43.0, ring_main, 245), (33.0, ring_brass, 225)):
            ix, iy = round(cx + cos(a) * rr), round(cy + sin(a) * rr)
            if 0 <= ix < gw and 0 <= iy < gh:
                pixels[iy][ix] = (col[0], col[1], col[2], al)
    for ti in range(24):
        a = ti * tau / 24.0 + rot * 0.5
        r_in = 38.0 if ti % 3 == 0 else 41.0
        _stamp_px_line(pixels, gw, gh,
                       (cx + cos(a) * r_in, cy + sin(a) * r_in),
                       (cx + cos(a) * 48.0, cy + sin(a) * 48.0),
                       ring_brass if ti % 3 == 0 else ring_blue, alpha=230)

    # Two tilted counter-rotating armillary ellipses for rich 3D depth
    for tilt, rx, ry, col, speed in ((0.46 + rot, 42.0, 16.0, ring_main, 1.0),
                                     (-0.62 - rot, 41.0, 19.0, ring_blue, -1.0)):
        ct, st = cos(tilt), sin(tilt)
        for deg in range(0, 360, 2):
            a = deg * tau / 360.0
            lx, ly = cos(a) * rx, sin(a) * ry
            px = cx + lx * ct - ly * st
            py = cy + lx * st + ly * ct
            ix, iy = round(px), round(py)
            if 0 <= ix < gw and 0 <= iy < gh:
                pixels[iy][ix] = (col[0], col[1], col[2], 228)

    # Inner diamond compass frame + cardinal needle points
    card = []
    for k in range(4):
        a = k * tau / 4.0 - rot * 0.5
        card.append((cx + cos(a) * 27.0, cy + sin(a) * 27.0))
        tip = (cx + cos(a) * 51.0, cy + sin(a) * 51.0)
        _stamp_px_line(pixels, gw, gh, (cx + cos(a) * 12.0, cy + sin(a) * 12.0), tip, ring_main, alpha=235)
        _stamp_star_diamond(pixels, gw, gh, cx + cos(a) * 43.0, cy + sin(a) * 43.0,
                            5.6 if locked else 4.2, 5.6 if locked else 4.2,
                            (255, 255, 255), ring_blue, (64, 128, 224), alpha=0.95)
    for k in range(4):
        _stamp_px_line(pixels, gw, gh, card[k], card[(k + 1) % 4], ring_brass, alpha=220)

    # Center singularity star flare
    sr = 18.0 if locked else 11.0
    _stamp_star_diamond(pixels, gw, gh, cx, cy, sr, sr,
                        (255, 255, 255), (176, 232, 255), (68, 128, 234), alpha=1.0)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def meteor_lance_beam(canvas, cache, frame=0, stage=0):
    """Blazing sapphire-white celestial lance plunging straight down into a single target."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("meteor_lance_beam", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 76, 152  # scaled x2 -> 152x304
    cx = gw * 0.5
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    # Vertical spear spans top to tip_y depending on stage (0=descending, 1=pierced, 2=dissipating)
    tip_y = (102.0, 144.0, 144.0)[stage_idx]
    w_scale = (0.85, 1.18, 0.55)[stage_idx]
    for y in range(int(tip_y) + 1):
        v = y / max(1.0, tip_y)
        bayer_y = _BAYER_4[y & 3]
        # Slight widening near head, razor point at tip
        head_env = max(0.0, 1.0 - max(0.0, v - 0.82) / 0.18) ** 0.72
        shaft_w = (4.2 + 5.6 * sin(v * tau * 0.5) + 4.8 * (v > 0.72)) * w_scale * head_env
        corona_w = shaft_w + (8.0 + 4.0 * _vnoise(v * 6.0, frame_idx * 1.9, 311)) * w_scale * head_env
        ir = int(corona_w) + 2
        for ox in range(-ir, ir + 1):
            ix = round(cx) + ox
            if not (0 <= ix < gw):
                continue
            ad = abs(ox)
            n = _fbm(ix * 0.24, y * 0.12 - frame_idx * 1.7, 317)
            bayer = (bayer_y[ix & 3] + 0.5) / 16.0 - 0.5
            # Spiral helical sapphire ribbons wrapping down the shaft
            hel_x = sin(y * 0.16 + frame_idx * 1.1) * (shaft_w + 4.5)
            hel_x2 = -hel_x
            on_helix = (abs(ox - hel_x) < 1.8) or (abs(ox - hel_x2) < 1.6)
            if ad <= shaft_w * 0.42:
                col = (255, 255, 255, _clamp_byte(252 if stage_idx < 2 else 210))
            elif ad <= shaft_w * 0.88 + bayer * 1.4:
                col = (182, 234, 255, _clamp_byte(236 if stage_idx < 2 else 168))
            elif on_helix and stage_idx < 2:
                col = (118, 198, 255, 224)
            elif ad <= corona_w * (0.72 + 0.34 * n):
                fade = max(0.0, 1.0 - (ad - shaft_w * 0.88) / max(1.0, corona_w - shaft_w * 0.88))
                if fade + bayer * 0.35 > 0.22:
                    col = (44, 96, 206, _clamp_byte(168 * fade * (0.6 if stage_idx == 2 else 1.0)))
                else:
                    continue
            else:
                continue
            pixels[y][ix] = col

    # Blazing diamond spearhead flare at tip
    if stage_idx < 2:
        _stamp_star_diamond(pixels, gw, gh, cx, max(8.0, tip_y - 12.0),
                            22.0 * w_scale, 28.0 * w_scale,
                            (255, 255, 255), (174, 232, 255), (56, 118, 228), alpha=1.0)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def prism_nova_shatter(canvas, cache, stage=0, theme="star"):
    """8-ray anisotropic astronomical lens flare & crystalline shatter ring (star or violet)."""
    stage_idx = max(0, min(3, int(stage)))
    key = ("prism_nova_shatter", stage_idx, theme)
    if key in cache:
        return cache[key]
    gw, gh = 140, 112  # scaled x2 -> 280x224
    cx, cy = gw * 0.5, gh * 0.5
    if theme == "violet":
        mid_c, outer_c, shard_c = (224, 186, 255), (126, 68, 214), (242, 224, 255)
    else:
        mid_c, outer_c, shard_c = (168, 226, 255), (54, 118, 228), (220, 248, 255)
    fade = (1.00, 0.94, 0.68, 0.34)[stage_idx]
    ring_r = (16.0, 32.0, 46.0, 56.0)[stage_idx]
    spike_len = (34.0, 58.0, 62.0, 48.0)[stage_idx]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]

    # Broken crystalline shockwave ellipse (thin Bayer-dithered rim, never flat ring)
    for deg in range(0, 360, 1):
        # Leave sharp shattered gaps after stage 0
        if stage_idx >= 1 and ((deg // 28 + stage_idx) % 5 == 0):
            continue
        a = deg * tau / 360.0
        jitter = (_hash2(deg, stage_idx, 409) - 0.5) * (2.0 + stage_idx * 2.2)
        rx = (ring_r + jitter) * 1.12
        ry = (ring_r + jitter) * 0.78
        for dr, col, al in ((0.0, (255, 255, 255), 240), (1.2, mid_c, 210), (-1.2, outer_c, 165)):
            ix = round(cx + cos(a) * (rx + dr))
            iy = round(cy + sin(a) * (ry + dr))
            if 0 <= ix < gw and 0 <= iy < gh:
                na = _clamp_byte(al * fade)
                if na > pixels[iy][ix][3]:
                    pixels[iy][ix] = (col[0], col[1], col[2], na)

    # 4 primary long needle rays + 4 diagonal shorter prism spikes
    for i in range(8):
        a = i * tau / 8.0 + stage_idx * 0.04
        lng = spike_len * (1.0 if i % 2 == 0 else 0.58)
        ex, ey = cx + cos(a) * lng * 1.1, cy + sin(a) * lng * 0.88
        ux, uy = cos(a), sin(a)
        nx, ny = -uy, ux
        steps = int(lng * 1.4)
        for s in range(steps + 1):
            t = s / max(1, steps)
            bx, by = cx + (ex - cx) * t, cy + (ey - cy) * t
            hw = max(0.4, (4.2 if i % 2 == 0 else 2.6) * (1.0 - t) ** 1.25 * fade)
            ir = int(hw) + 1
            for off in range(-ir, ir + 1):
                ix, iy = round(bx + nx * off), round(by + ny * off)
                if not (0 <= ix < gw and 0 <= iy < gh):
                    continue
                d_n = abs(off) / max(0.5, hw)
                if d_n < 0.42:
                    col = (255, 255, 255, _clamp_byte(252 * fade * (1.0 - t * 0.45)))
                elif d_n < 0.92:
                    col = (mid_c[0], mid_c[1], mid_c[2], _clamp_byte(220 * fade * (1.0 - t * 0.5)))
                else:
                    col = (outer_c[0], outer_c[1], outer_c[2], _clamp_byte(140 * fade * (1.0 - t * 0.55)))
                if col[3] > pixels[iy][ix][3]:
                    pixels[iy][ix] = col

    # Flying diamond prism shards bursting radially outward
    for si in range(12):
        a = si * tau / 12.0 + 0.19 * stage_idx
        dist = 14.0 + stage_idx * 15.0 + (si % 3) * 7.0
        sx, sy = cx + cos(a) * dist * 1.1, cy + sin(a) * dist * 0.85
        _stamp_star_diamond(pixels, gw, gh, sx, sy, 3.8, 3.8,
                            (255, 255, 255), shard_c, outer_c, alpha=fade * 0.92)

    if stage_idx <= 2:
        _stamp_star_diamond(pixels, gw, gh, cx, cy, 24.0 - stage_idx * 6.0, 20.0 - stage_idx * 5.0,
                            (255, 255, 255), mid_c, outer_c, alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def storm_veil_parting(canvas, cache, stage=0):
    """Full-arena Bayer-dithered slate cloud veil tearing cleanly open along billowing sky clouds."""
    stage_idx = max(0, min(4, int(stage)))
    key = ("storm_veil_parting", stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 240, 80  # scaled x4 -> 960x320
    rift_half = (0.04, 0.14, 0.30, 0.48, 0.64)[stage_idx]
    fade = (0.94, 0.94, 0.92, 0.80, 0.34)[stage_idx]
    pixels = []
    for y in range(gh):
        v = y / max(1, gh - 1)
        bayer_y = _BAYER_4[y & 3]
        row = []
        for x in range(gw):
            u = x / max(1, gw - 1)
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            # Multi-octave turbulent billowing cloud edge (never a straight diagonal pipe)
            billow = ((_fbm(u * 4.4 + stage_idx * 0.06, v * 3.4, 521) - 0.5) * 0.30
                      + (_vnoise(u * 11.0, v * 7.5, 529) - 0.5) * 0.10)
            rift_dist = abs((u - 0.50) - (v - 0.38) * 0.18) + billow
            if rift_dist < rift_half - 0.06:
                row.append((0, 0, 0, 0))
                continue
            edge = (rift_dist - (rift_half - 0.06)) / 0.18
            if edge < 1.0:
                # Wispy feathered silver-aqua backlit cloud edge dissolving softly into the night sky
                lit = (1.0 - edge) ** 1.35
                wisp = _fbm(u * 9.0, v * 6.0, 541)
                thresh = edge * 0.82 + wisp * 0.36 + bayer * 0.24
                if thresh < 0.38:
                    row.append((0, 0, 0, 0))
                    continue
                r = _clamp_byte(24 + 132 * lit + bayer * 10)
                g = _clamp_byte(38 + 168 * lit + bayer * 10)
                b = _clamp_byte(64 + 158 * lit + bayer * 10)
                a = _clamp_byte((96 + 138 * edge) * fade * min(1.0, (thresh - 0.34) * 1.9))
                row.append((r, g, b, a))
            else:
                cloud = _fbm(u * 5.8, v * 4.2, 533)
                shade = max(0.0, min(1.0, 0.22 + cloud * 0.68 + (1.0 - v) * 0.16 + bayer * 0.12))
                r = _clamp_byte(14 + 34 * shade)
                g = _clamp_byte(22 + 52 * shade)
                b = _clamp_byte(42 + 78 * shade)
                row.append((r, g, b, _clamp_byte(222 * fade * (1.0 - v * 0.22))))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


def aurora_zenith_curtain(canvas, cache, frame=0):
    """Wispy vertical shimmering curtains of translucent aqua, mint & sapphire aurora."""
    frame_idx = frame % 4
    key = ("aurora_zenith_curtain", frame_idx)
    if key in cache:
        return cache[key]
    gw, gh = 240, 56  # scaled x4 -> 960x224 upper sky curtain
    pixels = []
    phase = frame_idx * (tau / 4.0)
    for y in range(gh):
        v = y / max(1, gh - 1)
        bayer_y = _BAYER_4[y & 3]
        row = []
        for x in range(gw):
            u = x / max(1, gw - 1)
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            # Tall soft vertical plasma folds with feathered top AND bottom (zero blocky top ridge!)
            wv1 = 0.42 + 0.12 * sin(u * tau * 1.25 + phase) + 0.05 * sin(u * tau * 2.7 - phase * 0.5)
            wv2 = 0.54 + 0.10 * sin(u * tau * 1.8 - phase * 0.6 + 1.4)
            rays = 0.28 + 0.72 * (_vnoise(u * 46.0 + frame_idx * 0.35, v * 1.4, 607) ** 1.35)
            band = 0.0
            for wv, strength in ((wv1, 0.92), (wv2, 0.68)):
                dv = v - wv
                if dv < 0.0:
                    e = max(0.0, 1.0 + dv / 0.34) ** 1.45
                else:
                    e = max(0.0, 1.0 - dv / 0.28) ** 1.85
                band = max(band, e * strength * rays)
            band *= (sin(u * tau * 0.5) ** 0.55) * min(1.0, v * 3.8)
            val = band + bayer * 0.22
            if val < 0.18:
                row.append((0, 0, 0, 0))
            elif val > 0.66:
                row.append((196, 255, 246, _clamp_byte(band * 158)))
            elif val > 0.38:
                row.append((86, 218, 206, _clamp_byte(band * 134)))
            else:
                row.append((38, 128, 174, _clamp_byte(band * 102)))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


def clarity_mote_column(canvas, cache, frame=0, stage=0):
    """Slender crystalline pillar of aqua-pearl zenith light descending gently onto an ally."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("clarity_mote_column", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 44, 108  # scaled x2 -> 88x216
    cx = gw * 0.5
    fade = (0.72, 1.00, 0.46)[stage_idx]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for y in range(gh):
        v = y / max(1, gh - 1)
        bayer_y = _BAYER_4[y & 3]
        half_w = 5.0 + 11.0 * v
        vert_env = sin(v * tau * 0.5) ** 0.42
        for x in range(gw):
            dx = abs(x - cx)
            if dx > half_w + 3:
                continue
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            rib = 0.65 + 0.35 * sin((x - cx) * 0.9 + frame_idx * 1.1)
            fall = max(0.0, 1.0 - dx / half_w) * rib * vert_env
            if fall + bayer * 0.22 < 0.16:
                continue
            if fall > 0.66:
                col = (240, 255, 255, _clamp_byte(fall * 212 * fade))
            elif fall > 0.36:
                col = (138, 232, 238, _clamp_byte(fall * 178 * fade))
            else:
                col = (64, 152, 188, _clamp_byte(fall * 142 * fade))
            pixels[y][x] = col
    # Descending crystal dew specks
    for i in range(10):
        px = cx + (_hash2(i, frame_idx, 643) - 0.5) * 18.0
        py = ((i * 17 + frame_idx * 13) % (gh - 8)) + 4
        _stamp_star_diamond(pixels, gw, gh, px, py, 2.2, 3.0,
                            (255, 255, 255), (168, 246, 250), (74, 168, 206), alpha=fade * 0.9)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def starlit_meridian_dome(canvas, cache, frame=0, stage=0):
    """Razor-thin gossamer sapphire-cyan astrolabe ward dome with glinting star-nodes."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("starlit_meridian_dome", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 68, 64  # scaled x2 -> 136x128 protective celestial dome
    cx, cy = gw * 0.5, gh * 0.72
    rx, ry = 29.0, 38.0
    fade = (0.72, 1.00, 0.78)[stage_idx]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    rim_col = (196, 242, 255) if stage_idx == 1 else (126, 198, 248)

    # Whisper-thin outer rim (echoing gossamer shadow_canopy thinness: 0.95..1.02)
    for y in range(gh):
        dy = (y - cy) / ry
        if dy > 0.14 or dy < -1.04:
            continue
        bayer_y = _BAYER_4[y & 3]
        for x in range(gw):
            dx = (x - cx) / rx
            d = sqrt(dx * dx + dy * dy)
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            if 0.94 <= d <= 1.02:
                pixels[y][x] = (rim_col[0], rim_col[1], rim_col[2], _clamp_byte(228 * fade))
            elif d < 0.94:
                # Subtle curved meridian lines & faint latitude rings across dome surface
                if abs(dy) < 0.98:
                    # 5 longitudinal meridian ribs curving inward from crown (0, -ry) to base
                    for m in (-0.72, -0.36, 0.0, 0.36, 0.72):
                        arc_x = cx + m * rx * sqrt(max(0.0, 1.0 - dy * dy))
                        if abs(x - arc_x) < 0.62:
                            if (y + frame_idx * 2) % 3 != 0 or stage_idx == 1:
                                pixels[y][x] = (146, 212, 255, _clamp_byte(144 * fade))
                    # 2 delicate curved 3D latitude hoops sagging gently toward viewer
                    sag = 0.08 * (1.0 - dx * dx)
                    for lat in (-0.56, -0.22):
                        if abs(dy - (lat + sag)) < 0.028:
                            pixels[y][x] = (108, 174, 236, _clamp_byte(126 * fade))
                # Very faint gossamer blue-sheen tint inside dome near top rim
                if d > 0.72 and bayer > 0.22:
                    if pixels[y][x][3] == 0:
                        pixels[y][x] = (64, 132, 218, _clamp_byte(44 * fade))

    # Crisp pinpoint star-nodes seated right on curved meridian × latitude intersections
    if stage_idx >= 1:
        for lat in (-0.56, -0.22):
            for m in (-0.72, -0.36, 0.0, 0.36, 0.72):
                curve_lat = lat + 0.08 * (1.0 - m * m)
                sy = cy + curve_lat * ry
                sx = cx + m * rx * sqrt(max(0.0, 1.0 - curve_lat * curve_lat))
                pulse = 1.0 if ((int(abs(m) * 10) + frame_idx) % 2 == 0) else 0.6
                _stamp_star_diamond(pixels, gw, gh, sx, sy, 2.2 * pulse + 1.0, 2.2 * pulse + 1.0,
                                    (255, 255, 255), (178, 236, 255), (68, 136, 224), alpha=fade * 0.92)
    # Blazing zenith keystone star hovering cleanly at the crown
    _stamp_star_diamond(pixels, gw, gh, cx, cy - ry, 5.2, 6.4,
                        (255, 255, 255), (186, 240, 255), (62, 134, 238), alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def zenith_nebula_backdrop(canvas, cache, frame=0):
    """Full-arena royal midnight-indigo & dusty violet-amethyst nebula band sweeping overhead."""
    frame_idx = frame % 3
    key = ("zenith_nebula_backdrop", frame_idx)
    if key in cache:
        return cache[key]
    gw, gh = 240, 80  # scaled x4 -> 960x320
    pixels = []
    for y in range(gh):
        v = y / max(1, gh - 1)
        bayer_y = _BAYER_4[y & 3]
        row = []
        for x in range(gw):
            u = x / max(1, gw - 1)
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            # Diagonal sweeping Milky Way band running bottom-left -> top-right
            band_dist = abs((v - (0.72 - u * 0.52)))
            n = _fbm(u * 6.5 + frame_idx * 0.03, v * 5.2, 709)
            n2 = _fbm(u * 13.0 - 2.1, v * 11.0 + 4.4, 719)
            neb = max(0.0, 1.0 - band_dist / 0.42) * (0.42 + 0.78 * n)
            # Dark dust lane carving organic depth down the bright spine
            dust = max(0.0, 1.0 - abs(band_dist - (n2 - 0.5) * 0.08) / 0.055)
            neb = max(0.0, neb - dust * 0.36)
            lvl = max(0.0, min(1.0, neb + bayer * 0.14))
            r = _clamp_byte(9 + 86 * lvl + (1.0 - v) * 8)
            g = _clamp_byte(7 + 52 * lvl + (1.0 - v) * 10)
            b = _clamp_byte(24 + 138 * lvl + (1.0 - v) * 24)
            # Delicate twinkling micro-stars embedded across the violet sky
            sp = _hash2(x + frame_idx * 3, y, 733)
            if sp > 0.9935:
                r, g, b = (242, 232, 255) if (x + y) % 2 else (196, 224, 255)
            row.append((r, g, b, 222))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


def constellation_web_overlay(canvas, cache, stage=0):
    """9-node geometric constellation bowstring linking razor-crisp star nodes across enemy sky."""
    stage_idx = max(0, min(3, int(stage)))
    key = ("constellation_web_overlay", stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 200, 68  # scaled x2 -> 400x136
    # Star constellation nodes (dramatic asymmetric bow/crown arch over enemy domain)
    nodes = (
        (16.0, 44.0), (42.0, 22.0), (74.0, 38.0),
        (102.0, 12.0), (132.0, 32.0), (160.0, 16.0),
        (184.0, 40.0), (62.0, 56.0), (144.0, 52.0),
    )
    edges = (
        (0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6),
        (0, 7), (7, 2), (4, 8), (8, 6), (2, 4),
    )
    visible_nodes = (3, 6, 9, 9)[stage_idx]
    flash = stage_idx == 3
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    line_col = (255, 248, 255) if flash else (194, 158, 255)
    for a_i, b_i in edges:
        if a_i < visible_nodes and b_i < visible_nodes:
            _stamp_px_line(pixels, gw, gh, nodes[a_i], nodes[b_i], line_col,
                           alpha=245 if flash else 206, thickness=1.4 if flash else 0.9)
    for i in range(visible_nodes):
        nx, ny = nodes[i]
        sr = 7.5 if flash else (5.4 if i in (1, 3, 5) else 4.2)
        _stamp_star_diamond(pixels, gw, gh, nx, ny, sr, sr,
                            (255, 255, 255),
                            (228, 198, 255) if not flash else (255, 242, 255),
                            (124, 68, 220), alpha=1.0)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def starfall_dart(canvas, cache, frame=0):
    """Diagonal comet-spear streaking down-left from constellation stars into enemies."""
    frame_idx = frame % 2
    key = ("starfall_dart", frame_idx)
    if key in cache:
        return cache[key]
    gw, gh = 56, 40  # scaled x2 -> 112x80 diagonal projectile pointing down-left
    # Tail (48, 4) -> glowing arrowhead (10, 32)
    x0, y0 = 48.0, 4.0
    x1, y1 = 10.0, 32.0
    dx, dy = x1 - x0, y1 - y0
    slen = sqrt(dx * dx + dy * dy)
    ux, uy = dx / slen, dy / slen
    nx, ny = -uy, ux
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    steps = int(slen * 1.4)
    for s in range(steps + 1):
        t = s / steps
        bx, by = x0 + dx * t, y0 + dy * t
        hw = 0.6 + 3.4 * (t ** 1.15)
        ir = int(hw) + 2
        for off in range(-ir, ir + 1):
            ix, iy = round(bx + nx * off), round(by + ny * off)
            if not (0 <= ix < gw and 0 <= iy < gh):
                continue
            d_n = abs(off) / max(0.5, hw)
            if d_n < 0.38:
                col = (255, 255, 255, _clamp_byte(120 + 135 * t))
            elif d_n < 0.85:
                col = (224, 190, 255, _clamp_byte(80 + 150 * t))
            elif d_n < 1.25:
                col = (126, 72, 224, _clamp_byte(44 + 112 * t))
            else:
                continue
            if col[3] > pixels[iy][ix][3]:
                pixels[iy][ix] = col
    # Trailing spark specks along wake
    for si in range(4):
        st = 0.14 + si * 0.16 + frame_idx * 0.05
        sx = x0 + dx * st + (_hash2(si, frame_idx, 761) - 0.5) * 6.0
        sy = y0 + dy * st + (_hash2(si, frame_idx, 769) - 0.5) * 6.0
        ix, iy = round(sx), round(sy)
        if 0 <= ix < gw and 0 <= iy < gh:
            pixels[iy][ix] = (232, 212, 255, 230)
    _stamp_star_diamond(pixels, gw, gh, x1, y1, 6.2, 6.2,
                        (255, 255, 255), (232, 206, 255), (124, 68, 224), alpha=1.0)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



# ── Saint (Senbranka / White Stone) Bayer-dithered sacred textures ──

def dawn_horizon_backdrop(canvas, cache, stage=0):
    """Full-arena twilight-indigo dissolving into a warm golden-rose sunrise over wispy clouds."""
    stage_idx = max(0, min(3, int(stage)))
    key = ("dawn_horizon_backdrop", stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 240, 80  # scaled x4 -> 960x320
    sun_power = (0.28, 0.62, 1.00, 0.56)[stage_idx]
    fade = (0.86, 0.92, 0.94, 0.54)[stage_idx]
    sun_x, sun_y = 0.74, 0.72
    pixels = []
    for y in range(gh):
        v = y / max(1, gh - 1)
        bayer_y = _BAYER_4[y & 3]
        row = []
        for x in range(gw):
            u = x / max(1, gw - 1)
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            # Soft radial sunrise warmth centered behind the party right-horizon
            dx = (u - sun_x) * 1.15
            dy = (v - sun_y) * 1.65
            rad = max(0.0, 1.0 - sqrt(dx * dx + dy * dy)) * sun_power
            horiz = max(0.0, (v - 0.25) / 0.75) ** 1.35 * sun_power * 0.72
            glow = max(0.0, min(1.0, max(rad * 1.15, horiz) + bayer * 0.12))
            # Multi-stop sacred dawn gradient: indigo-plum -> warm rose -> honey-gold -> ivory core
            if glow < 0.35:
                t = glow / 0.35
                r = 28 + 98 * t
                g = 22 + 44 * t
                b = 46 + 22 * t
            elif glow < 0.70:
                t = (glow - 0.35) / 0.35
                r = 126 + 96 * t
                g = 66 + 92 * t
                b = 68 + 18 * t
            else:
                t = (glow - 0.70) / 0.30
                r = 222 + 33 * t
                g = 158 + 78 * t
                b = 86 + 108 * t
            # Layered wispy dawn cloud strata backlit warmly from below
            cloud = _fbm(u * 6.2 + stage_idx * 0.05, v * 4.8, 811)
            if 0.18 < v < 0.76 and cloud > 0.52 + abs(v - 0.45) * 0.32:
                ct = min(1.0, (cloud - 0.52) * 2.4)
                r = r * (1.0 - ct * 0.35) + (248 * ct * 0.35)
                g = g * (1.0 - ct * 0.35) + (216 * ct * 0.35)
                b = b * (1.0 - ct * 0.35) + (152 * ct * 0.35)
            row.append((_clamp_byte(r), _clamp_byte(g), _clamp_byte(b), _clamp_byte(226 * fade)))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


def dawn_sun_shaft(canvas, cache, frame=0, stage=0):
    """Slanted warm golden cathedral sun-shaft with vertical shimmer & pollen specks."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("dawn_sun_shaft", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 56, 112  # scaled x2 -> 112x224
    fade = (0.72, 1.00, 0.46)[stage_idx]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for y in range(gh):
        v = y / max(1, gh - 1)
        bayer_y = _BAYER_4[y & 3]
        cx = gw * (0.64 - 0.26 * v)
        hw = 7.0 + 13.0 * v
        vert_env = sin(v * tau * 0.5) ** 0.42
        for x in range(gw):
            dx = abs(x - cx)
            if dx > hw + 3:
                continue
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            rib = 0.62 + 0.38 * sin((x - cx) * 0.85 + frame_idx * 1.1)
            fall = max(0.0, 1.0 - dx / hw) * rib * vert_env
            if fall + bayer * 0.22 < 0.16:
                continue
            if fall > 0.64:
                col = (255, 252, 232, _clamp_byte(fall * 204 * fade))
            elif fall > 0.34:
                col = (252, 214, 128, _clamp_byte(fall * 172 * fade))
            else:
                col = (212, 134, 72, _clamp_byte(fall * 130 * fade))
            pixels[y][x] = col
    for i in range(9):
        py = ((gh - 8) - ((i * 19 + frame_idx * 11) % (gh - 12)))
        v = py / max(1, gh - 1)
        px = gw * (0.64 - 0.26 * v) + (_hash2(i, frame_idx, 829) - 0.5) * 18.0
        _stamp_star_diamond(pixels, gw, gh, px, py, 2.2, 2.6,
                            (255, 255, 244), (255, 224, 136), (218, 146, 64), alpha=fade * 0.9)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def solar_rose_seal(canvas, cache, frame=0, locked=False):
    """Gothic cathedral rose-window solar seal in antique gold & warm ivory (compact r=44)."""
    frame_idx = frame % 4
    lock_key = 1 if locked else 0
    key = ("solar_rose_seal", frame_idx, lock_key)
    if key in cache:
        return cache[key]
    gw, gh = 120, 120  # scaled x2 -> 240x240
    cx, cy = gw * 0.5, gh * 0.5
    rot = frame_idx * (tau / 24.0)
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]

    # Soft Bayer-dithered amber inner sanctuary glow
    glow_c = (255, 248, 212) if locked else (228, 162, 68)
    for y in range(gh):
        bayer_y = _BAYER_4[y & 3]
        dy = y - cy
        for x in range(gw):
            dx = x - cx
            dist = sqrt(dx * dx + dy * dy)
            if dist > 48.0:
                continue
            u = 1.0 - dist / 48.0
            bayer = (bayer_y[x & 3] + 0.5) / 16.0
            a = u * u * (0.48 if locked else 0.28)
            if a > bayer * 0.52:
                pixels[y][x] = (glow_c[0], glow_c[1], glow_c[2], _clamp_byte(a * 255))

    ivory = (255, 255, 244)
    gold = (255, 224, 134) if locked else (226, 174, 78)
    bronze = (176, 114, 48)

    # Outer double concentric gilded ring + inner rose-tracery ring
    for deg in range(0, 360, 1):
        a = deg * tau / 360.0
        for rr, col, al in ((44.0, bronze, 220), (42.0, ivory if locked else gold, 246),
                            (34.0, gold, 226), (18.0, ivory, 232)):
            ix, iy = round(cx + cos(a) * rr), round(cy + sin(a) * rr)
            if 0 <= ix < gw and 0 <= iy < gh:
                pixels[iy][ix] = (col[0], col[1], col[2], al)

    # 12 cathedral lancet petals radiating between inner & outer rose hoops
    for pi in range(12):
        a = pi * tau / 12.0 + rot
        p_in = (cx + cos(a) * 18.0, cy + sin(a) * 18.0)
        p_out = (cx + cos(a) * 42.0, cy + sin(a) * 42.0)
        _stamp_px_line(pixels, gw, gh, p_in, p_out, ivory if pi % 3 == 0 else gold, alpha=232)
        # Small rose-window lancet arch lobe at outer ring
        lobe_cx = cx + cos(a) * 34.0
        lobe_cy = cy + sin(a) * 34.0
        if pi % 2 == 0:
            _stamp_star_diamond(pixels, gw, gh, lobe_cx, lobe_cy, 3.6, 3.6,
                                ivory, gold, bronze, alpha=0.92)
    # 4 cardinal sun-spear tips extending delicately past the brass ring
    for k in range(4):
        a = k * tau / 4.0
        _stamp_px_line(pixels, gw, gh,
                       (cx + cos(a) * 42.0, cy + sin(a) * 42.0),
                       (cx + cos(a) * 53.0, cy + sin(a) * 53.0),
                       ivory, alpha=244, thickness=1.4 if locked else 0.9)
    # Center judgment sun flare
    sr = 18.0 if locked else 11.0
    _stamp_star_diamond(pixels, gw, gh, cx, cy, sr, sr,
                        (255, 255, 255), (255, 232, 146), (208, 128, 44), alpha=1.0)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def judgment_spear_beam(canvas, cache, frame=0, stage=0):
    """Blazing white-gold judgment lance wrapped in helical amber ribbons slamming straight down."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("judgment_spear_beam", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 76, 152  # scaled x2 -> 152x304
    cx = gw * 0.5
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    tip_y = (104.0, 142.0, 142.0)[stage_idx]
    w_scale = (0.86, 1.22, 0.56)[stage_idx]
    for y in range(int(tip_y) + 1):
        v = y / max(1.0, tip_y)
        bayer_y = _BAYER_4[y & 3]
        head_env = max(0.0, 1.0 - max(0.0, v - 0.82) / 0.18) ** 0.72
        shaft_w = (4.8 + 5.8 * sin(v * tau * 0.5) + 4.4 * (v > 0.74)) * w_scale * head_env
        corona_w = shaft_w + (8.2 + 4.0 * _vnoise(v * 6.0, frame_idx * 1.9, 863)) * w_scale * head_env
        ir = int(corona_w) + 2
        for ox in range(-ir, ir + 1):
            ix = round(cx) + ox
            if not (0 <= ix < gw):
                continue
            ad = abs(ox)
            n = _fbm(ix * 0.24, y * 0.12 - frame_idx * 1.7, 877)
            bayer = (bayer_y[ix & 3] + 0.5) / 16.0 - 0.5
            hel_x = sin(y * 0.15 + frame_idx * 1.1) * (shaft_w + 4.5)
            on_helix = (abs(ox - hel_x) < 1.8) or (abs(ox + hel_x) < 1.6)
            if ad <= shaft_w * 0.44:
                col = (255, 255, 248, _clamp_byte(252 if stage_idx < 2 else 208))
            elif ad <= shaft_w * 0.88 + bayer * 1.4:
                col = (255, 224, 134, _clamp_byte(236 if stage_idx < 2 else 166))
            elif on_helix and stage_idx < 2:
                col = (255, 198, 92, 224)
            elif ad <= corona_w * (0.72 + 0.34 * n):
                fade = max(0.0, 1.0 - (ad - shaft_w * 0.88) / max(1.0, corona_w - shaft_w * 0.88))
                if fade + bayer * 0.35 > 0.22:
                    col = (196, 118, 42, _clamp_byte(166 * fade * (0.58 if stage_idx == 2 else 1.0)))
                else:
                    continue
            else:
                continue
            pixels[y][ix] = col
    if stage_idx < 2:
        _stamp_star_diamond(pixels, gw, gh, cx, max(8.0, tip_y - 14.0),
                            22.0 * w_scale, 28.0 * w_scale,
                            (255, 255, 255), (255, 226, 134), (206, 126, 44), alpha=1.0)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def radiant_cross_burst(canvas, cache, stage=0):
    """Sharp 4-arm asymmetric cathedral sun-cross flare & gilded shattering halo."""
    stage_idx = max(0, min(3, int(stage)))
    key = ("radiant_cross_burst", stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 140, 112  # scaled x2 -> 280x224
    cx, cy = gw * 0.5, gh * 0.5
    fade = (1.00, 0.94, 0.68, 0.34)[stage_idx]
    ring_r = (18.0, 34.0, 48.0, 58.0)[stage_idx]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]

    # Broken antique-gold halo ring
    for deg in range(0, 360, 1):
        if stage_idx >= 1 and ((deg // 26 + stage_idx) % 5 == 0):
            continue
        a = deg * tau / 360.0
        jit = (_hash2(deg, stage_idx, 887) - 0.5) * (2.0 + stage_idx * 2.0)
        rx = (ring_r + jit) * 1.12
        ry = (ring_r + jit) * 0.78
        for dr, col, al in ((0.0, (255, 255, 240), 240), (1.2, (255, 214, 118), 210), (-1.2, (192, 118, 44), 160)):
            ix = round(cx + cos(a) * (rx + dr))
            iy = round(cy + sin(a) * (ry + dr))
            if 0 <= ix < gw and 0 <= iy < gh:
                na = _clamp_byte(al * fade)
                if na > pixels[iy][ix][3]:
                    pixels[iy][ix] = (col[0], col[1], col[2], na)

    # Tall vertical & wide horizontal cathedral cross needles + 4 delicate diagonals
    rays = (
        (0.0, 62.0, 4.4), (tau * 0.5, 62.0, 4.4),
        (tau * 0.25, 50.0, 4.0), (tau * 0.75, 50.0, 4.0),
        (tau * 0.125, 34.0, 2.2), (tau * 0.375, 34.0, 2.2),
        (tau * 0.625, 34.0, 2.2), (tau * 0.875, 34.0, 2.2),
    )
    scale_len = (0.72, 1.00, 1.06, 0.82)[stage_idx]
    for a, lng, bw in rays:
        rl = lng * scale_len
        ux, uy = cos(a), sin(a)
        nx, ny = -uy, ux
        steps = int(rl * 1.4)
        for s in range(steps + 1):
            t = s / max(1, steps)
            bx, by = cx + ux * rl * t, cy + uy * rl * t * 0.90
            hw = max(0.4, bw * (1.0 - t) ** 1.2 * fade)
            ir = int(hw) + 1
            for off in range(-ir, ir + 1):
                ix, iy = round(bx + nx * off), round(by + ny * off)
                if not (0 <= ix < gw and 0 <= iy < gh):
                    continue
                d_n = abs(off) / max(0.5, hw)
                if d_n < 0.44:
                    col = (255, 255, 248, _clamp_byte(252 * fade * (1.0 - t * 0.4)))
                elif d_n < 0.92:
                    col = (255, 218, 122, _clamp_byte(222 * fade * (1.0 - t * 0.5)))
                else:
                    col = (196, 118, 42, _clamp_byte(144 * fade * (1.0 - t * 0.55)))
                if col[3] > pixels[iy][ix][3]:
                    pixels[iy][ix] = col

    if stage_idx <= 2:
        _stamp_star_diamond(pixels, gw, gh, cx, cy, 24.0 - stage_idx * 6.0, 22.0 - stage_idx * 5.0,
                            (255, 255, 255), (255, 228, 138), (204, 124, 42), alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def chime_harmonic_wave(canvas, cache, stage=0):
    """Concentric ivory-gold acoustic sanctuary ripples radiating silently overhead (no literal bell)."""
    stage_idx = max(0, min(3, int(stage)))
    key = ("chime_harmonic_wave", stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 180, 96  # scaled x2 -> 360x192
    cx, cy = gw * 0.5, gh * 0.36
    fade = (0.86, 1.00, 0.72, 0.34)[stage_idx]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    base_r = (14.0, 28.0, 44.0, 62.0)[stage_idx]
    for ri, dr in enumerate((0.0, 14.0, 28.0)):
        rr = base_r + dr
        rx = rr * 1.38
        ry = rr * 0.62
        if rx > gw * 0.48:
            continue
        ring_alpha = fade * (1.0 - ri * 0.24)
        for deg in range(0, 360, 1):
            a = deg * tau / 360.0
            for off, col, al in ((0.0, (255, 252, 234), 232), (1.1, (242, 198, 108), 188)):
                ix = round(cx + cos(a) * (rx + off))
                iy = round(cy + sin(a) * (ry + off))
                if 0 <= ix < gw and 0 <= iy < gh:
                    bayer = (_BAYER_4[iy & 3][ix & 3] + 0.5) / 16.0
                    if ring_alpha > bayer * 0.36:
                        na = _clamp_byte(al * ring_alpha)
                        if na > pixels[iy][ix][3]:
                            pixels[iy][ix] = (col[0], col[1], col[2], na)
        # Cardinal harmonic resonance glints
        for k in range(4):
            a = k * tau / 4.0 + stage_idx * 0.2
            _stamp_star_diamond(pixels, gw, gh, cx + cos(a) * rx, cy + sin(a) * ry,
                                3.4, 3.4, (255, 255, 255), (255, 224, 134), (186, 122, 48),
                                alpha=ring_alpha * 0.9)
    _stamp_star_diamond(pixels, gw, gh, cx, cy, 8.0 - stage_idx * 1.2, 8.0 - stage_idx * 1.2,
                        (255, 255, 255), (255, 228, 146), (192, 126, 48), alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def reliquary_glass_ward(canvas, cache, frame=0, stage=0):
    """Razor-thin gothic pointed-arch gilded reliquary glass pavilion framing a standing ally."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("reliquary_glass_ward", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 68, 74  # scaled x2 -> 136x148
    cx, base_y = gw * 0.5, gh * 0.80
    hw, arch_h = 26.0, 48.0
    fade = (0.74, 1.00, 0.68)[stage_idx]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    gold = (255, 232, 154) if stage_idx == 1 else (228, 182, 92)
    ivory = (255, 252, 238)

    # Pointed gothic lancet arch silhouette (vertical pillars curving into pointed crown!)
    for y in range(int(base_y - arch_h), int(base_y) + 1):
        v = (base_y - y) / arch_h  # 0 at base -> 1 at pointed apex
        bayer_y = _BAYER_4[y & 3]
        if v < 0.48:
            cur_hw = hw
        else:
            t = (v - 0.48) / 0.52
            cur_hw = hw * (1.0 - t ** 1.48)
        lx, rx = round(cx - cur_hw), round(cx + cur_hw)
        for ex in (lx, rx):
            if 0 <= ex < gw and 0 <= y < gh:
                pixels[y][ex] = (gold[0], gold[1], gold[2], _clamp_byte(236 * fade))
            if 0 <= ex + (1 if ex == lx else -1) < gw and 0 <= y < gh:
                pixels[y][ex + (1 if ex == lx else -1)] = (ivory[0], ivory[1], ivory[2], _clamp_byte(144 * fade))
        # Subtle diamond-leaded amber stained-glass sheen inside the pavilion
        for x in range(max(0, lx + 2), min(gw, rx - 1)):
            bayer = (bayer_y[x & 3] + 0.5) / 16.0
            on_lead = ((x - int(cx) + y) % 14 == 0) or ((x - int(cx) - y) % 14 == 0)
            if on_lead and (y + frame_idx * 2) % 2 == 0:
                pixels[y][x] = (gold[0], gold[1], gold[2], _clamp_byte(88 * fade))
            elif v > 0.62 and bayer > 0.56:
                pixels[y][x] = (255, 224, 146, _clamp_byte(36 * fade))

    # Thin horizontal altar sill at feet
    _stamp_px_line(pixels, gw, gh, (cx - hw, base_y), (cx + hw, base_y), gold, alpha=216 * fade)
    # Finial diamond cross-spark atop the lancet apex
    apex_y = base_y - arch_h
    _stamp_star_diamond(pixels, gw, gh, cx, apex_y - 2.0,
                        4.8 if stage_idx == 1 else 3.6, 6.2 if stage_idx == 1 else 4.6,
                        (255, 255, 255), gold, (186, 118, 44), alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def ember_twilight_horizon(canvas, cache, stage=0):
    """Deep charcoal-plum dusk with a low smoldering amber-rose ember band rising along the floor."""
    stage_idx = max(0, min(3, int(stage)))
    key = ("ember_twilight_horizon", stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 240, 80  # scaled x4 -> 960x320
    power = (0.28, 0.64, 1.00, 0.52)[stage_idx]
    fade = (0.90, 0.92, 0.94, 0.52)[stage_idx]
    pixels = []
    for y in range(gh):
        v = y / max(1, gh - 1)
        bayer_y = _BAYER_4[y & 3]
        row = []
        for x in range(gw):
            u = x / max(1, gw - 1)
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            # Warm horizon glow hugs lower third (v = 0.60..0.95)
            h_band = max(0.0, 1.0 - abs(v - 0.78) / 0.34)
            wisp = 0.72 + 0.38 * _fbm(u * 5.0, v * 4.0 + stage_idx * 0.08, 919)
            glow = max(0.0, min(1.0, h_band * wisp * power + bayer * 0.12))
            if glow < 0.34:
                t = glow / 0.34
                r = 18 + 64 * t
                g = 14 + 26 * t
                b = 26 + 22 * t
            elif glow < 0.70:
                t = (glow - 0.34) / 0.36
                r = 82 + 122 * t
                g = 40 + 78 * t
                b = 48 + 42 * t
            else:
                t = (glow - 0.70) / 0.30
                r = 204 + 51 * t
                g = 118 + 98 * t
                b = 90 + 82 * t
            row.append((_clamp_byte(r), _clamp_byte(g), _clamp_byte(b), _clamp_byte(228 * fade)))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


def dawn_thread_halo(canvas, cache, frame=0, stage=0):
    """Ascending gold-and-rose silk ribbons cradling an ally beneath a quiet ivory-gold halo."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("dawn_thread_halo", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 64, 88  # scaled x2 -> 128x176
    cx = gw * 0.5
    fade = (0.76, 1.00, 0.48)[stage_idx]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]

    # Twin ascending double-helix light ribbons (gold & pale rose)
    for strand, rgb in ((0.0, (255, 224, 134)), (tau * 0.5, (248, 178, 152))):
        for y in range(18, gh - 4):
            v = (gh - 4 - y) / float(gh - 22)
            env = sin(v * tau * 0.5) ** 0.5
            ang = v * tau * 1.45 + strand + frame_idx * (tau / 6.0)
            px = cx + cos(ang) * (16.0 * (0.45 + 0.55 * env))
            ix = round(px)
            if 0 <= ix < gw:
                a_s = _clamp_byte(224 * fade * env)
                pixels[y][ix] = (rgb[0], rgb[1], rgb[2], a_s)
                if 0 <= ix + 1 < gw:
                    pixels[y][ix + 1] = (255, 250, 232, _clamp_byte(164 * fade * env))

    # Quiet blooming ivory-gold halo ring overhead
    hy = 18.0
    for deg in range(0, 360, 2):
        a = deg * tau / 360.0
        ix = round(cx + cos(a) * 18.0)
        iy = round(hy + sin(a) * 6.0)
        if 0 <= ix < gw and 0 <= iy < gh:
            pixels[iy][ix] = (255, 246, 212, _clamp_byte(236 * fade))
            if 0 <= iy + 1 < gh:
                pixels[iy + 1][ix] = (242, 192, 102, _clamp_byte(174 * fade))
    _stamp_star_diamond(pixels, gw, gh, cx, hy - 1.0, 5.2, 5.2,
                        (255, 255, 255), (255, 228, 146), (226, 142, 92), alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



# ── Unbound Bayer-dithered steel, stone & hearth-wind textures ──

def rising_steel_arc(canvas, cache, frame=0, stage=0):
    """Polar-rasterized forged-steel & icy-blue crescent uppercut arc (zero banding gaps)."""
    frame_idx = frame % 2
    stage_idx = max(0, min(3, int(stage)))
    key = ("rising_steel_arc", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 124, 124  # scaled x2 -> 248x248 aggressive uppercut cleave
    cx, cy = gw * 0.50, gh * 0.56
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    # Sweep from bottom-right (-65°) arcing sharply up past left-zenith (+195°)
    a_start = (-0.36, -0.58, -0.66, -0.44)[stage_idx] * 3.14159265
    a_end = (0.38, 0.88, 1.06, 1.08)[stage_idx] * 3.14159265
    span = max(0.01, a_end - a_start)
    fade = (0.88, 1.00, 0.82, 0.36)[stage_idx]
    outer_r = (42.0, 50.0, 54.0, 56.0)[stage_idx]
    max_thick = (12.0, 18.0, 13.0, 7.0)[stage_idx]
    for y in range(gh):
        dy = -(y - cy)
        bayer_y = _BAYER_4[y & 3]
        for x in range(gw):
            dx = -(x - cx)
            r = sqrt(dx * dx + dy * dy)
            if r > outer_r + 3.0 or r < outer_r - max_thick - 3.0:
                continue
            ang = atan2(dy, dx)
            # Check angle inclusion cleanly against [a_start, a_end]
            if not (a_start <= ang <= a_end):
                continue
            t = (ang - a_start) / span
            taper = sin(t * tau * 0.5) ** 0.62
            thick = max(1.6, max_thick * taper)
            off = r - outer_r  # 0 at razor outer blade edge, negative inward
            if off > 1.6 or off < -thick - 0.5:
                continue
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            dn = max(0.0, -off / max(1.0, thick))
            if off >= -1.2:
                col = (255, 255, 255, _clamp_byte(252 * fade))
            elif dn < 0.36 + bayer * 0.14:
                col = (188, 232, 255, _clamp_byte(238 * fade))
            elif dn < 0.72 + bayer * 0.14:
                col = (84, 152, 214, _clamp_byte(196 * fade))
            else:
                col = (34, 58, 92, _clamp_byte(144 * fade * max(0.0, 1.0 - (dn - 0.72) / 0.34)))
            pixels[y][x] = col
    # Trailing flint sparks shearing crisply off outer blade edge
    for si in range(7):
        st = 0.20 + si * 0.11
        ang = a_start + span * st
        px = cx - cos(ang) * (outer_r + 4.0 + (si % 3) * 3.0)
        py = cy - sin(ang) * (outer_r + 4.0 + (si % 3) * 3.0)
        ix, iy = round(px), round(py)
        if 0 <= ix < gw and 0 <= iy < gh:
            pixels[iy][ix] = (240, 252, 255, _clamp_byte(236 * fade))
            if 0 <= ix + 1 < gw:
                pixels[iy][ix + 1] = (174, 224, 255, _clamp_byte(180 * fade))
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def quarry_fault_floor(canvas, cache, stage=0):
    """Wide perspective-foreshortened floor trench with golden ley-lines & upturned rock slabs."""
    stage_idx = max(0, min(3, int(stage)))
    key = ("quarry_fault_floor_v2", stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 260, 44  # scaled x2 -> 520x88, bottom-centered flush on floor_y!
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    reach = (0.52, 0.96, 1.00, 1.00)[stage_idx]
    fade = (0.96, 1.00, 0.90, 0.50)[stage_idx]
    glow_lit = stage_idx in (0, 1, 2)
    cy = gh * 0.58
    x_min = int(gw * (0.50 - 0.46 * reach))
    x_max = int(gw * (0.50 + 0.46 * reach))

    # Wide perspective dark chasm trench across the enemy footprints
    for x in range(x_min, x_max + 1):
        u = (x - x_min) / max(1.0, x_max - x_min)
        env = sin(pi * u) ** 0.55
        jy = cy + ((_hash2(x // 8, 11, 1009) - 0.5) * 6.0)
        hw = 3.0 + 7.5 * env
        for y in range(max(0, int(jy - hw)), min(gh, int(jy + hw + 1))):
            d = abs(y - jy) / max(1.0, hw)
            if d < 0.72:
                if glow_lit and d < 0.34:
                    pixels[y][x] = (255, 224, 92, _clamp_byte(242 * fade))
                elif glow_lit and d < 0.54:
                    pixels[y][x] = (212, 138, 32, _clamp_byte(232 * fade))
                else:
                    pixels[y][x] = (18, 13, 12, _clamp_byte(250 * fade))
            else:
                # Raised jagged rock bevel rim (lit top edge, shadowed lower edge)
                pixels[y][x] = (138, 114, 86, _clamp_byte(234 * fade)) if y < jy else (52, 40, 32, _clamp_byte(242 * fade))
    # Upturned angular basalt slabs jutting beside the trench
    for si in range(7):
        sx = x_min + int((x_max - x_min) * (0.12 + si * 0.125))
        side = -1 if si % 2 == 0 else 1
        sw = 9 + (si % 3) * 4
        sh = 6 + (si % 2) * 5
        by = int(cy + side * 7)
        for oy in range(-sh, 3):
            span = max(1, int(sw * (1.0 - abs(oy) / (sh + 4.0))))
            for ox in range(-span, span + 1):
                ix, iy = sx + ox, by + oy
                if 0 <= ix < gw and 0 <= iy < gh:
                    lit = ox < -1 and oy < 0
                    pixels[iy][ix] = (156, 134, 104, _clamp_byte(248 * fade)) if lit else (56, 44, 36, _clamp_byte(248 * fade))
    # Branching glowing golden ley-line hairline cracks
    for i in range(6):
        bx0 = x_min + int((x_max - x_min) * (0.15 + i * 0.14))
        side = -1.0 if i % 2 else 1.0
        _stamp_px_line(pixels, gw, gh, (bx0, cy), (bx0 + side * 14, cy + side * 14),
                       (22, 16, 14), alpha=230 * fade, thickness=1.5)
        if glow_lit:
            _stamp_px_line(pixels, gw, gh, (bx0, cy), (bx0 + side * 14, cy + side * 14),
                           (255, 222, 74), alpha=210 * fade, thickness=0.9)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def stone_debris_plume(canvas, cache, frame=0, stage=0):
    """Erupting Bayer-dithered amber-slate dust cloud with flying angular granite shards."""
    frame_idx = frame % 2
    stage_idx = max(0, min(3, int(stage)))
    key = ("stone_debris_plume", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 140, 88  # scaled x2 -> 280x176
    cx, base_y = gw * 0.5, gh * 0.88
    fade = (0.94, 0.92, 0.72, 0.36)[stage_idx]
    spread = (0.58, 0.92, 1.08, 1.18)[stage_idx]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]

    # Turbulent billowing ochre-slate dust column rising off ground fault
    for y in range(gh):
        v = (base_y - y) / float(gh - 8)
        if v < -0.08 or v > 1.05:
            continue
        bayer_y = _BAYER_4[y & 3]
        hw = (22.0 + 36.0 * (max(0.0, v) ** 0.72)) * spread
        for x in range(gw):
            dx = abs(x - cx)
            if dx > hw + 6:
                continue
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            n = _fbm(x * 0.08 + frame_idx * 0.25, y * 0.09 + stage_idx * 0.35, 1031)
            density = (1.0 - dx / max(1.0, hw)) * sin(max(0.0, min(1.0, v)) * tau * 0.5) ** 0.55
            val = density * (0.65 + 0.65 * n) + bayer * 0.16
            if val < 0.26:
                continue
            if val > 0.66 and v < 0.48:
                col = (242, 194, 128, _clamp_byte(212 * fade))
            elif val > 0.44:
                col = (168, 118, 76, _clamp_byte(196 * fade))
            else:
                col = (84, 62, 52, _clamp_byte(162 * fade))
            pixels[y][x] = col

    # Sharp flying granite/slate rock chunks arcing violently outward
    for si in range(12):
        ang = -tau * (0.10 + (si / 11.0) * 0.30) - 0.05
        dist = (14.0 + stage_idx * 16.0 + (si % 3) * 10.0)
        rx = cx + cos(ang) * dist * 1.18
        ry = base_y - 8.0 + sin(ang) * dist * 0.92 + (stage_idx * stage_idx * 2.2)
        sz = 2 if si % 3 else 3
        for oy in range(-sz, sz):
            for ox in range(-sz, sz + 1):
                ix, iy = round(rx + ox), round(ry + oy)
                if 0 <= ix < gw and 0 <= iy < gh:
                    lit = (ox + oy) < 0
                    pixels[iy][ix] = (196, 152, 108, _clamp_byte(242 * fade)) if lit else (66, 48, 42, _clamp_byte(244 * fade))
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def hearth_wind_ribbons(canvas, cache, frame=0, stage=0):
    """Full-arena forest-slate calm crossed by flowing sea-jade & sage-emerald gust ribbons."""
    frame_idx = frame % 3
    stage_idx = max(0, min(3, int(stage)))
    key = ("hearth_wind_ribbons", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 240, 80  # scaled x4 -> 960x320
    strength = (0.48, 0.84, 1.00, 0.44)[stage_idx]
    fade = (0.82, 0.92, 0.94, 0.48)[stage_idx]
    shift = frame_idx * 0.34 + stage_idx * 0.48
    pixels = []
    for y in range(gh):
        v = y / max(1, gh - 1)
        bayer_y = _BAYER_4[y & 3]
        row = []
        for x in range(gw):
            u = x / max(1, gw - 1)
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            # Deep forest-slate calm backdrop gradient
            bg_r = 16 + 18 * v + bayer * 4
            bg_g = 34 + 34 * v + bayer * 5
            bg_b = 38 + 26 * v + bayer * 4
            # Tapered sweeping wind-gust ribbons with moving envelopes (never uniform sine pipes!)
            rib_val = 0.0
            for base_v, amp, freq, ph, center_u, half_u, thick in (
                (0.28, 0.05, 1.4, 0.0, 0.72 - stage_idx * 0.12, 0.34, 0.055),
                (0.50, 0.07, 1.1, 1.6, 0.56 - stage_idx * 0.08, 0.40, 0.068),
                (0.70, 0.04, 1.7, 2.8, 0.80 - stage_idx * 0.14, 0.30, 0.048),
                (0.38, 0.04, 2.0, 4.1, 0.34 + stage_idx * 0.08, 0.26, 0.040),
            ):
                env_u = max(0.0, 1.0 - abs(u - center_u) / half_u) ** 1.45
                if env_u <= 0.01:
                    continue
                wv = base_v + amp * sin(u * tau * freq + shift + ph) - (u - 0.5) * 0.16
                d = abs(v - wv)
                local_t = thick * (0.45 + 0.55 * env_u)
                if d < local_t:
                    wisp = _fbm(u * 10.0 + shift * 1.4, v * 8.0 + ph, 1061)
                    w = ((1.0 - d / local_t) ** 1.55) * env_u * (0.45 + 0.75 * wisp)
                    rib_val = max(rib_val, w * strength)
            val = rib_val + bayer * 0.14
            if val > 0.56:
                r, g, b = (212, 255, 232)
            elif val > 0.30:
                r, g, b = (98, 214, 172)
            elif val > 0.16:
                r, g, b = (42, 128, 108)
            else:
                r, g, b = bg_r, bg_g, bg_b
            row.append((_clamp_byte(r), _clamp_byte(g), _clamp_byte(b), _clamp_byte(218 * fade)))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


def wind_breath_spiral(canvas, cache, frame=0, stage=0):
    """Ascending sea-jade & mint-ivory breeze ribbons spiraling crisply around a standing ally."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("wind_breath_spiral", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 56, 82  # scaled x2 -> 112x164
    cx = gw * 0.5
    fade = (0.76, 1.00, 0.48)[stage_idx]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for strand, rgb in ((0.0, (116, 232, 184)), (tau * 0.5, (218, 255, 232))):
        for y in range(10, gh - 4):
            v = (gh - 4 - y) / float(gh - 14)
            env = sin(v * tau * 0.5) ** 0.52
            ang = v * tau * 1.65 + strand + frame_idx * (tau / 6.0)
            px = cx + cos(ang) * (18.0 * (0.45 + 0.55 * env))
            ix = round(px)
            if 0 <= ix < gw:
                pixels[y][ix] = (rgb[0], rgb[1], rgb[2], _clamp_byte(226 * fade * env))
                if 0 <= ix + 1 < gw:
                    pixels[y][ix + 1] = (242, 255, 246, _clamp_byte(162 * fade * env))
    for i in range(6):
        px = cx + (_hash2(i, frame_idx, 1087) - 0.5) * 32.0
        py = ((gh - 8) - ((i * 15 + frame_idx * 11) % (gh - 16)))
        _stamp_star_diamond(pixels, gw, gh, px, py, 2.4, 2.4,
                            (255, 255, 255), (156, 246, 206), (52, 152, 124), alpha=fade * 0.9)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def iron_chevron_ward(canvas, cache, frame=0, stage=0):
    """Grounded hammered-steel & antique-brass shield-chevron barrier planted in front of an ally."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("iron_chevron_ward", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 68, 60  # scaled x2 -> 136x120
    cx, base_y = gw * 0.5, gh * 0.84
    fade = (0.76, 1.00, 0.58)[stage_idx]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    brass = (246, 212, 146) if stage_idx == 1 else (196, 156, 98)
    steel_hi = (224, 232, 244)
    steel_mid = (118, 128, 144)
    steel_dk = (52, 56, 68)

    # Low grounded heater-shield silhouette with crisp V-chevron band & translucent steel face
    h_tot = 34.0
    for y in range(int(base_y - h_tot), int(base_y) + 1):
        v = (base_y - y) / h_tot  # 0 at bottom point -> 1 at top brow
        if v < 0.56:
            hw = 3.0 + 16.0 * ((v / 0.56) ** 0.80)
        else:
            hw = 19.0
        lx, rx = int(cx - hw), int(cx + hw)
        for x in range(lx, rx + 1):
            if not (0 <= x < gw and 0 <= y < gh):
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            edge = (x <= lx + 1) or (x >= rx - 1) or (v > 0.91) or (v < 0.09)
            # Clean downward martial V-chevron band (no X cross!)
            chev_y = 0.36 + (abs(x - cx) / max(1.0, hw)) * 0.28
            on_chev = abs(v - chev_y) < 0.08
            if edge:
                col = (brass[0], brass[1], brass[2], _clamp_byte(242 * fade))
            elif on_chev:
                col = (steel_hi[0], steel_hi[1], steel_hi[2], _clamp_byte(196 * fade))
            elif x < cx - 2:
                col = (steel_mid[0], steel_mid[1], steel_mid[2], _clamp_byte((102 + bayer * 26) * fade))
            else:
                col = (steel_dk[0], steel_dk[1], steel_dk[2], _clamp_byte((92 + bayer * 24) * fade))
            pixels[y][x] = col

    # Horizontal warm flint sheen sweep across shield face on stage 1
    if stage_idx == 1:
        sy = int(base_y - 10 - frame_idx * 8)
        for x in range(int(cx - 16), int(cx + 17)):
            if 0 <= x < gw and 0 <= sy < gh and pixels[sy][x][3] > 0:
                pixels[sy][x] = (255, 246, 212, _clamp_byte(226 * fade))
    # Riveted bronze central boss spark
    _stamp_star_diamond(pixels, gw, gh, cx, base_y - h_tot * 0.62, 4.0, 4.0,
                        (255, 252, 232), brass, (132, 92, 48), alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def brass_anchor_line(canvas, cache, stage=0):
    """Taut horizontal hammered-brass phalanx floor line with rivet anchor nodes."""
    stage_idx = max(0, min(2, int(stage)))
    key = ("brass_anchor_line", stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 160, 28  # scaled x2 -> 320x56
    cy = gh * 0.5
    fade = (0.78, 1.00, 0.46)[stage_idx]
    span = (0.54, 1.00, 1.00)[stage_idx]
    x0 = int(gw * (0.5 - 0.46 * span))
    x1 = int(gw * (0.5 + 0.46 * span))
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    _stamp_px_line(pixels, gw, gh, (x0, cy), (x1, cy), (242, 206, 134), alpha=232 * fade, thickness=1.4)
    _stamp_px_line(pixels, gw, gh, (x0, cy + 2), (x1, cy + 2), (124, 92, 54), alpha=184 * fade)
    for k in range(5):
        nx = x0 + (x1 - x0) * (k / 4.0)
        _stamp_star_diamond(pixels, gw, gh, nx, cy, 4.0, 4.0,
                            (255, 252, 230), (242, 208, 136), (138, 96, 52), alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def titan_punch_cone(canvas, cache, frame=0, stage=0):
    """Colossal horizontal piercing shockwave cone & molten blast rings driven LEFT through foes."""
    frame_idx = frame % 2
    stage_idx = max(0, min(3, int(stage)))
    key = ("titan_punch_cone", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 220, 96  # scaled x2 -> 440x192 dramatic punch-through blast tunnel
    cy = gh * 0.50
    fade = (0.94, 1.00, 0.78, 0.36)[stage_idx]
    reach = (0.58, 1.00, 1.00, 1.00)[stage_idx]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]

    # Piercing horizontal cone: impact nose on right-center (x=198) blasting LEFT (x -> 0), soft feathered exit
    x_right = 198.0
    x_left = x_right - 196.0 * reach
    for x in range(max(0, int(x_left)), min(gw, int(x_right) + 1)):
        u = (x_right - x) / max(1.0, x_right - x_left)  # 0 at fist impact -> 1 at left blast exit
        tail_fade = max(0.0, min(1.0, (1.0 - u) / 0.22))
        half_h = (10.0 + 40.0 * (u ** 0.72)) * (0.90 + 0.14 * stage_idx)
        ih = int(half_h) + 3
        for oy in range(-ih, ih + 1):
            y = int(cy) + oy
            if not (0 <= y < gh):
                continue
            ad = abs(oy)
            if ad > half_h + 2:
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            n = _fbm(x * 0.08 + frame_idx * 0.4, y * 0.10 + stage_idx * 0.3, 1109)
            dn = ad / max(1.0, half_h)
            tf = tail_fade * fade
            if tf < 0.08:
                continue
            if dn < 0.22 * (1.0 - u * 0.45) and stage_idx <= 1:
                col = (255, 252, 232, _clamp_byte(248 * tf))
            elif dn < 0.50 + bayer * 0.14:
                col = (255, 198, 92, _clamp_byte(216 * tf * (1.0 - u * 0.22)))
            elif dn < 0.84 + bayer * 0.14 and n > 0.30:
                col = (206, 98, 42, _clamp_byte(174 * tf * (1.0 - u * 0.28)))
            elif n > 0.50:
                col = (74, 54, 46, _clamp_byte(142 * tf))
            else:
                continue
            pixels[y][x] = col

    # 3 vertical elliptical sonic Mach pressure rings punched straight across the blast tunnel
    for ri, rx_pos in enumerate((0.20, 0.50, 0.78)):
        cx_r = x_right - (x_right - x_left) * rx_pos
        ry_r = 14.0 + 26.0 * rx_pos
        rx_r = 6.0 + 6.0 * rx_pos
        for deg in range(0, 360, 2):
            a = deg * tau / 360.0
            ix = round(cx_r + cos(a) * rx_r)
            iy = round(cy + sin(a) * ry_r)
            if 0 <= ix < gw and 0 <= iy < gh:
                pixels[iy][ix] = (255, 240, 196, _clamp_byte(226 * fade * (1.0 - ri * 0.16)))
                if 0 <= ix - 1 < gw:
                    pixels[iy][ix - 1] = (242, 162, 68, _clamp_byte(178 * fade * (1.0 - ri * 0.16)))
    # Horizontal molten spark streaks tearing out the left flank
    for si in range(10):
        sx0 = max(6, int(x_left + (si % 4) * 28))
        sy = int(cy + ((_hash2(si, frame_idx, 1117) - 0.5) * 62.0))
        _stamp_px_line(pixels, gw, gh, (sx0, sy), (sx0 + 18, sy), (255, 224, 134), alpha=228 * fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def quarry_ash_backdrop(canvas, cache, frame=0, stage=0):
    """3-band quarry canyon horizon: bruised volcanic sky, mesa rock silhouettes & grounded floor plane (no polka-dots!)."""
    frame_idx = frame % 3
    stage_idx = max(0, min(2, int(stage)))
    key = ("quarry_ash_backdrop_v2", frame_idx, stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 240, 80  # scaled x4 -> 960x320
    heat = (0.38, 0.88, 0.52)[stage_idx]
    pixels = []
    for y in range(gh):
        v = y / max(1, gh - 1)
        bayer_y = _BAYER_4[y & 3]
        row = []
        for x in range(gw):
            u = x / max(1, gw - 1)
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            # Parallax jagged canyon mesa silhouettes rising at v=0.38..0.58
            mesa1 = 0.44 - 0.08 * (_fbm(u * 4.5, 1.2, 701) - 0.3) - 0.05 * max(0.0, abs(u - 0.5) - 0.25)
            mesa2 = 0.54 - 0.06 * (_fbm(u * 7.2 + 2.4, 2.1, 709) - 0.3)
            if v < mesa1:
                # Dark volcanic sky with warm amber bounce glow rising from horizon
                smoke = _fbm(u * 3.8 + frame_idx * 0.06, v * 3.0, 1129)
                hglow = max(0.0, (v - 0.16) / 0.30) ** 1.6 * heat * (0.65 + 0.45 * smoke)
                r = _clamp_byte(16 + 96 * hglow + smoke * 12 + bayer * 5)
                g = _clamp_byte(14 + 54 * hglow + smoke * 10 + bayer * 4)
                b = _clamp_byte(22 + 16 * hglow + smoke * 8 + bayer * 4)
            elif v < mesa2:
                # Distant shadowed quarry mesa cliff layer
                r, g, b = _clamp_byte(28 + 18 * heat + bayer * 4), _clamp_byte(22 + 10 * heat + bayer * 3), _clamp_byte(24 + 6 * heat + bayer * 3)
            elif v < 0.62:
                # Closer rugged basalt crag wall framing the floor edge
                r, g, b = _clamp_byte(40 + 18 * heat + bayer * 4), _clamp_byte(30 + 10 * heat + bayer * 3), _clamp_byte(28 + bayer * 3)
            else:
                # Ground perspective floor plane aligned with battle floor!
                fv = (v - 0.62) / 0.38
                slab = _fbm(u * 9.0, fv * 4.5, 733)
                bounce = max(0.0, 1.0 - abs(u - 0.36) * 1.9) * heat * 0.45
                r = _clamp_byte(42 + 18 * slab + 64 * bounce - 10 * fv + bayer * 5)
                g = _clamp_byte(35 + 14 * slab + 42 * bounce - 8 * fv + bayer * 4)
                b = _clamp_byte(30 + 12 * slab + 12 * bounce - 6 * fv + bayer * 4)
            row.append((r, g, b, 232))
        pixels.append(row)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


def breach_crater_pit(canvas, cache, stage=0):
    """Dark volcanic breach hole & glowing molten back-rim opening in the stone floor."""
    stage_idx = max(0, min(3, int(stage)))
    key = ("breach_crater_pit", stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 160, 56  # scaled x2 -> 320x112 wide floor breach pit
    cx, cy = gw * 0.5, gh * 0.56
    rx = (44.0, 68.0, 72.0, 68.0)[stage_idx]
    ry = (12.0, 20.0, 22.0, 18.0)[stage_idx]
    fade = (0.94, 1.00, 0.92, 0.52)[stage_idx]
    glow_hot = stage_idx in (0, 1, 2)
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]

    for y in range(gh):
        dy = (y - cy) / max(1.0, ry)
        bayer_y = _BAYER_4[y & 3]
        for x in range(gw):
            dx = (x - cx) / max(1.0, rx)
            ang = atan2(dy, dx)
            jit = (_hash2(round(ang * 10), 17, 1201) - 0.5) * 0.22
            d = sqrt(dx * dx + dy * dy) + jit * 0.65
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            if d < 0.88:
                # Deep scorching magma-lit abyss pit
                heat = max(0.0, (d - 0.35) / 0.53) if glow_hot else 0.0
                if heat + bayer * 0.14 > 0.62:
                    pixels[y][x] = (182, 82, 28, _clamp_byte(242 * fade))
                elif heat + bayer * 0.14 > 0.32:
                    pixels[y][x] = (72, 28, 16, _clamp_byte(248 * fade))
                else:
                    pixels[y][x] = (14, 9, 8, _clamp_byte(252 * fade))
            elif d < 1.08:
                # Jagged fractured stone rim with glowing orange lip
                if dy < 0.10 and glow_hot and d < 0.97:
                    pixels[y][x] = (255, 198, 92, _clamp_byte(236 * fade))
                elif d < 1.02:
                    pixels[y][x] = (138, 98, 68, _clamp_byte(246 * fade))
                else:
                    pixels[y][x] = (46, 32, 26, _clamp_byte(236 * fade))
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def breach_crater_lip(canvas, cache, stage=0):
    """Foreground rock edge & shattered granite rim drawn IN FRONT of the climbing Titan."""
    stage_idx = max(0, min(3, int(stage)))
    key = ("breach_crater_lip", stage_idx)
    if key in cache:
        return cache[key]
    gw, gh = 160, 56  # scaled x2 -> 320x112 matching breach_crater_pit exactly!
    cx, cy = gw * 0.5, gh * 0.56
    rx = (44.0, 68.0, 72.0, 68.0)[stage_idx]
    ry = (12.0, 20.0, 22.0, 18.0)[stage_idx]
    fade = (0.94, 1.00, 0.92, 0.52)[stage_idx]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]

    # Draw ONLY the lower front arc (dy > 0.08) + jagged upturned rock slabs hiding the Titan's legs!
    for y in range(int(cy), gh):
        dy = (y - cy) / max(1.0, ry)
        bayer_y = _BAYER_4[y & 3]
        for x in range(gw):
            dx = (x - cx) / max(1.0, rx)
            ang = atan2(dy, dx)
            jit = (_hash2(round(ang * 10), 17, 1201) - 0.5) * 0.22
            d = sqrt(dx * dx + dy * dy) + jit * 0.65
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            if 0.84 <= d <= 1.18 and dy > 0.10:
                if d < 0.92:
                    col = (255, 198, 92, _clamp_byte(230 * fade))
                elif d < 1.04:
                    col = (148, 108, 76, _clamp_byte(248 * fade))
                else:
                    col = (46, 32, 26, _clamp_byte(242 * fade))
                pixels[y][x] = col
            elif d > 1.18 and dy > 0.30 and y < int(cy + ry + 14):
                # Short dark slate ground skirt right beneath the front lip so lower torso clips cleanly!
                if d < 1.38 or bayer > 0.15:
                    pixels[y][x] = (34, 24, 20, _clamp_byte(226 * fade))
    # 5 angular upturned rock teeth jutting sharply along the front lip
    for ti, tx_off in enumerate((-0.72, -0.36, 0.02, 0.38, 0.72)):
        sx = cx + tx_off * rx
        sy = cy + sqrt(max(0.0, 1.0 - tx_off * tx_off)) * ry
        th = 7 + (ti % 2) * 5
        tw = 6 + (ti % 3) * 2
        for oy in range(-th, 5):
            span = max(1, int(tw * (oy + th) / (th + 5)))
            for ox in range(-span, span + 1):
                ix, iy = round(sx + ox), round(sy + oy)
                if 0 <= ix < gw and 0 <= iy < gh:
                    lit = ox < 0 and oy < 0
                    pixels[iy][ix] = (176, 134, 96, _clamp_byte(248 * fade)) if lit else (58, 40, 32, _clamp_byte(248 * fade))
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



# ── High-Altitude Sky-Pan & Return Tide Moon Overhaul Textures ──

def celestial_sky_veil(canvas, cache, theme="night", stage=0, entering=True):
    """Feathered Bayer-dithered sky-pan transition veil covering 0..321 cleanly with zero leak."""
    st = max(0, min(3, int(stage)))
    key = ("celestial_sky_veil", theme, st, bool(entering))
    if key in cache:
        return cache[key]
    gw, gh = 240, 80  # scaled x4 -> 960x320
    palettes = {
        "night": ((4, 8, 22), (14, 30, 62), (96, 152, 212)),
        "violet": ((10, 6, 26), (34, 18, 72), (168, 128, 236)),
        "dawn": ((24, 14, 24), (92, 54, 48), (242, 198, 124)),
    }
    top_rgb, mid_rgb, rim_rgb = palettes.get(theme, palettes["night"])
    reach = (0.34, 0.64, 0.90, 1.15)[st] if entering else (0.90, 0.62, 0.34, 0.14)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for y in range(gh):
        v = y / max(1, gh - 1)
        bayer_y = _BAYER_4[y & 3]
        row = pixels[y]
        for x in range(gw):
            u = x / max(1, gw - 1)
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            wave = (_fbm(u * 5.4 + st * 0.7, 1.3, 41) - 0.5) * 0.16
            edge = reach + wave
            dist = edge - v
            if dist <= -0.06:
                continue
            if dist >= 0.08:
                alpha = 255
                mix = max(0.0, min(1.0, v * 1.15 + bayer * 0.08))
                r = top_rgb[0] + (mid_rgb[0] - top_rgb[0]) * mix
                g = top_rgb[1] + (mid_rgb[1] - top_rgb[1]) * mix
                b = top_rgb[2] + (mid_rgb[2] - top_rgb[2]) * mix
            else:
                t = (dist + 0.06) / 0.14
                if t + bayer * 0.45 < 0.35:
                    continue
                alpha = 255 if t > 0.55 else 188
                rim = 1.0 - abs(t - 0.52) * 1.8
                rim = max(0.0, rim)
                r = mid_rgb[0] + (rim_rgb[0] - mid_rgb[0]) * rim
                g = mid_rgb[1] + (rim_rgb[1] - mid_rgb[1]) * rim
                b = mid_rgb[2] + (rim_rgb[2] - mid_rgb[2]) * rim
            row[x] = (_clamp_byte(r), _clamp_byte(g), _clamp_byte(b), alpha)
    # Crisp vertical wind/parallax speed lines during ascent and descent
    if st < 3:
        for i in range(18):
            lx = int(_hash2(i, st, 73) * (gw - 2)) + 1
            ly0 = int(_hash2(i, 19, st + 11) * max(1, int(gh * min(0.9, reach))))
            llen = 4 + (i % 4) * 3
            for oy in range(llen):
                iy = ly0 + oy
                if 0 <= iy < gh and pixels[iy][lx][3] > 0:
                    pixels[iy][lx] = (
                        _clamp_byte(rim_rgb[0] + 24),
                        _clamp_byte(rim_rgb[1] + 24),
                        _clamp_byte(rim_rgb[2] + 28),
                        255,
                    )
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


def lunar_sea_horizon(canvas, cache, frame=0):
    """Midnight ocean horizon with shimmering silver-cyan moon-path reflection & cresting pixel surf."""
    f = frame % 4
    key = ("lunar_sea_horizon", f)
    if key in cache:
        return cache[key]
    gw, gh = 240, 36  # scaled x4 -> 960x144 (placed at y=248 -> 176..320)
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    phase = f * 1.57
    for y in range(gh):
        v = y / max(1, gh - 1)  # 0 at horizon, 1 at bottom edge
        bayer_y = _BAYER_4[y & 3]
        row = pixels[y]
        for x in range(gw):
            u = x / max(1, gw - 1)
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            # Crisp thin horizon line glinting softly right under the moon disc
            if y == 0:
                if abs(u - 0.5) < 0.14:
                    row[x] = (176, 218, 248, 255)
                elif abs(u - 0.5) < 0.34 and bayer > 0.0:
                    row[x] = (58, 94, 144, 210)
                continue
            # Perspective ripple bands spreading wider near bottom
            freq = 12.0 + 36.0 * (1.0 - v)
            rip = sin(y * 1.35 - phase + sin(u * freq + phase * 0.6) * 0.9)
            wave_n = _fbm(u * 6.5 + f * 0.22, v * 3.8, 67)
            base_r = 6 + 12 * v + (wave_n - 0.45) * 18
            base_g = 16 + 30 * v + (wave_n - 0.45) * 32
            base_b = 38 + 54 * v + (wave_n - 0.45) * 44
            # Shimmering silver moon-path directly underneath the colossal moon (u=0.5)
            path_half = 0.045 + 0.145 * v
            du = abs(u - 0.5)
            moon_glint = 0.0
            if du < path_half:
                falloff = 1.0 - (du / path_half) ** 1.35
                sparkle = max(0.0, rip * 0.55 + 0.45 + bayer * 0.35)
                moon_glint = falloff * sparkle
                if moon_glint > 0.72:
                    row[x] = (242, 250, 255, 255)
                    continue
                elif moon_glint > 0.42:
                    row[x] = (164, 214, 248, 255)
                    continue
            # Organic dithered silver-cyan surf glints broken up by noise (no repeating bars)
            foam_n = _fbm(u * 13.0 - f * 0.18, v * 6.0 + 2.3, 83)
            if v > 0.52 and foam_n > 0.72 and rip > 0.25:
                row[x] = (156, 208, 240, 230) if bayer > 0.0 else (84, 136, 188, 220)
            else:
                r = base_r + moon_glint * 90 + bayer * 7
                g = base_g + moon_glint * 124 + bayer * 8
                b = base_b + moon_glint * 136 + bayer * 9
                row[x] = (_clamp_byte(r), _clamp_byte(g), _clamp_byte(b), 255)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


def lunar_tide_column(canvas, cache, frame=0, stage=0):
    """Crisp vertical silver-cyan moonlight shaft pouring straight down from the Moon."""
    f = frame % 3
    st = max(0, min(2, int(stage)))
    key = ("lunar_tide_column", f, st)
    if key in cache:
        return cache[key]
    gw, gh = 68, 160  # scaled x2 -> 136x320
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    cx = gw / 2.0
    half_base = (10.0, 22.0, 14.0)[st]
    fade = (0.90, 1.00, 0.62)[st]
    for y in range(gh):
        v = y / max(1, gh - 1)
        bayer_y = _BAYER_4[y & 3]
        # Beam flares slightly wider as it meets the sea/party at the bottom
        half_w = half_base * (0.62 + 0.58 * v)
        shimmer = sin(v * 18.0 + f * 2.1) * 1.4
        row = pixels[y]
        for x in range(gw):
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            dx = abs((x - cx - shimmer) / max(1.0, half_w))
            if dx > 1.15:
                continue
            if dx < 0.28 + bayer * 0.14:
                row[x] = (248, 253, 255, _clamp_byte(255 * fade))
            elif dx < 0.62 + bayer * 0.20:
                row[x] = (158, 224, 252, _clamp_byte(226 * fade))
            elif dx < 0.92 + bayer * 0.22:
                row[x] = (68, 148, 214, _clamp_byte(162 * fade))
            elif dx < 1.12 and bayer > 0.10:
                row[x] = (34, 88, 152, _clamp_byte(110 * fade))
    # Crisp upward-drifting lunar tide droplets along beam rails
    for i in range(14):
        side = -1 if i % 2 else 1
        by = (gh - 8 - ((i * 29 + f * 23) % (gh - 12)))
        bx = round(cx + side * (half_base * 0.72 + (i % 3) * 3))
        if 1 <= bx < gw - 1 and 1 <= by < gh - 1:
            pixels[by][bx] = (240, 252, 255, 255)
            pixels[by - 1][bx] = (146, 220, 250, 220)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo



def moonlight_milk_wash(canvas, cache, stage=0):
    """Pearly opalescent cosmic milkiness blooming out from the Moon to fill the screen."""
    st = max(0, min(5, int(stage)))
    key = ("moonlight_milk_wash", st)
    if key in cache:
        return cache[key]
    gw, gh = 240, 80  # scaled x4 -> 960x320
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    cx, cy = 0.5, 0.48
    # Stages 0-2 expand radially from the Moon; 3 fills 100% sky; 4-5 softly dissolve with zero island cutouts.
    max_rad = (0.48, 0.86, 1.24, 1.65, 1.65, 1.65)[st]
    for y in range(gh):
        v = y / max(1, gh - 1)
        bayer_y = _BAYER_4[y & 3]
        row = pixels[y]
        for x in range(gw):
            u = x / max(1, gw - 1)
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            dx = (u - cx) * 2.15
            dy = (v - cy) * 1.0
            dist = sqrt(dx * dx + dy * dy)
            swirl = (_fbm(u * 4.8 + st * 0.35, v * 3.8 - st * 0.25, 109) - 0.5) * 0.11
            d = dist + swirl
            if st < 3 and d > max_rad + 0.10:
                continue
            vein = _fbm(u * 6.8 - 2.1, v * 5.0 + 1.7, 149)
            if st < 3:
                edge = (max_rad + 0.10 - d) / 0.20
                if edge + bayer * 0.44 < 0.28:
                    continue
                core = max(0.0, 1.0 - dist / max(0.1, max_rad))
                a = 255 if edge > 0.58 else 188
            elif st == 3:
                core = max(0.0, 1.0 - dist * 0.52)
                a = 255
            elif st == 4:
                core = max(0.0, 1.0 - dist * 0.48)
                a = _clamp_byte(92 + vein * 48 + bayer * 18)
            else:
                core = max(0.0, 1.0 - dist * 0.48)
                a = _clamp_byte(36 + vein * 34 + bayer * 12)
            # Soft pearlescent moonlight: cream-white core -> opalescent blue-silver nebula mist
            r = 188 + 62 * core + (vein - 0.45) * 38 + bayer * 5
            g = 212 + 40 * core + (vein - 0.45) * 28 + bayer * 5
            b = 240 + 14 * core + (vein - 0.45) * 14 + bayer * 4
            if st == 3 and vein > 0.76 and bayer > 0.04:
                r, g, b = 252, 253, 255
            elif st < 3 and d > max_rad - 0.09:
                r, g, b = 246, 251, 255
            row[x] = (_clamp_byte(r), _clamp_byte(g), _clamp_byte(b), a)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


def lunar_milk_helix(canvas, cache, frame=0, stage=0):
    """Smooth 10-stage morph: cloud blob -> pulsing sphere -> crescent -> twin streams -> spinning 3D helix."""
    st = max(0, min(9, int(stage)))
    f_mod = 4 if st <= 5 else 8
    f = frame % f_mod
    key = ("lunar_milk_helix_v2", f, st)
    if key in cache:
        return cache[key]
    gw, gh = 96, 148  # scaled x2 -> 192x296
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    cx = gw / 2.0
    phase = f * (tau / f_mod)

    def _paint_disc(px_c, py_c, rad, alpha_mul=1.0):
        ir = int(rad) + 3
        for oy in range(-ir, ir + 1):
            iy = round(py_c + oy)
            if not (0 <= iy < gh):
                continue
            bayer_y = _BAYER_4[iy & 3]
            row = pixels[iy]
            for ox in range(-ir, ir + 1):
                ix = round(px_c + ox)
                if not (0 <= ix < gw):
                    continue
                d = sqrt(ox * ox + oy * oy) / max(1.0, rad)
                if d > 1.15:
                    continue
                bayer = (bayer_y[ix & 3] + 0.5) / 16.0 - 0.5
                if d < 0.48 + bayer * 0.16:
                    col = (255, 255, 255, _clamp_byte(255 * alpha_mul))
                elif d < 0.84 + bayer * 0.18:
                    col = (214, 236, 255, _clamp_byte(228 * alpha_mul))
                else:
                    col = (140, 194, 240, _clamp_byte(162 * alpha_mul))
                if col[3] >= row[ix][3]:
                    row[ix] = col

    if st in (0, 1):
        # Stages 0-1: Loose milky cloud blob coalesces into a dense luminous pearl-white amorphous orb
        cy = gh * (0.44 if st == 0 else 0.42)
        rx = 34.0 if st == 0 else 25.0
        ry = 26.0 if st == 0 else 24.0
        wob_amp = 0.14 if st == 0 else 0.08
        alpha_s = 0.88 if st == 0 else 1.00
        for y in range(gh):
            bayer_y = _BAYER_4[y & 3]
            row = pixels[y]
            for x in range(gw):
                bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
                dx = (x - cx) / rx
                dy = (y - cy) / ry
                ang = atan2(dy, dx)
                lobe = wob_amp * sin(ang * 3.0 + phase) + 0.08 * cos(ang * 2.0 - phase * 1.4)
                n = (_fbm(x * 0.09 + f * 0.25, y * 0.09 - f * 0.2, 163) - 0.5) * 0.26
                d = sqrt(dx * dx + dy * dy) - lobe - n
                if d > 1.12:
                    continue
                if d < 0.44 + bayer * 0.16:
                    row[x] = (255, 255, 255, _clamp_byte(255 * alpha_s))
                elif d < 0.78 + bayer * 0.22:
                    row[x] = (224, 240, 255, _clamp_byte(242 * alpha_s))
                elif d < 1.06 + bayer * 0.20:
                    row[x] = (156, 206, 244, _clamp_byte(178 * alpha_s))
    elif st == 2:
        # Stage 2: Blob opens gracefully into a glowing luminous Crescent Moon silhouette!
        cy = gh * 0.40
        outer_r, inner_r = 25.0, 20.5
        cut_cx, cut_cy = cx + 9.0, cy - 4.0
        for y in range(gh):
            bayer_y = _BAYER_4[y & 3]
            row = pixels[y]
            for x in range(gw):
                bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
                do = sqrt((x - cx) ** 2 + (y - cy) ** 2) / outer_r
                di = sqrt((x - cut_cx) ** 2 + (y - cut_cy) ** 2) / inner_r
                if do > 1.10 or di < 0.92:
                    continue
                edge = min(1.10 - do, di - 0.92) * 3.0
                if edge + bayer * 0.35 < 0.18:
                    continue
                if edge > 0.52 + bayer * 0.16:
                    row[x] = (255, 255, 255, 255)
                elif edge > 0.24 + bayer * 0.18:
                    row[x] = (220, 238, 255, 238)
                else:
                    row[x] = (152, 202, 244, 174)
    elif st == 3:
        # Stage 3: Crescent horns melt downward into two flowing luminous white liquid streams!
        cy = gh * 0.36
        for y in range(28, 114):
            v = (y - 28) / 86.0
            bayer_y = _BAYER_4[y & 3]
            row = pixels[y]
            # Arch at top (crescent body), splitting symmetrically downward
            if v < 0.24:
                rad = 14.0 * (1.0 - v * 1.1)
                _paint_disc(cx, cy + (v - 0.12) * 18.0, rad)
            sep = 16.0 * (v ** 0.75) * sin(pi * min(1.0, v * 0.92 + 0.10))
            thick = max(2.2, 8.2 * (1.0 - v * 0.62))
            for s in (-1, 1):
                sx = cx + s * sep + sin(v * tau * 0.6 + phase) * 2.5
                _paint_disc(sx, y, thick)
    else:
        # Stages 4-9: Continuous buttery morph from half-twist (4) -> full tall 3D spinning double-helix (9)!
        t_morph = (st - 4) / 5.0  # 0.0 -> 1.0
        y0 = round(26 - 24 * min(1.0, t_morph * 1.4)) if st < 9 else 24
        y1 = round(108 + 38 * min(1.0, t_morph * 1.25))
        turns = 0.75 + 1.85 * t_morph
        amp = 15.0 + 7.5 * sin(pi * min(1.0, t_morph * 0.85 + 0.15))
        for y in range(y0, y1):
            v = (y - y0) / max(1, y1 - y0)
            bayer_y = _BAYER_4[y & 3]
            row = pixels[y]
            # Stage 9 sharpens top into trailing mist and bottom into a sleek piercing plunge tip
            if st >= 8:
                taper = (v ** 0.36) * ((1.0 - max(0.0, v - 0.82) / 0.18) ** 0.30)
            else:
                taper = 0.38 + 0.62 * (sin(pi * min(1.0, v * 0.94 + 0.03)) ** 0.72)
            angle = v * tau * turns - phase * 1.0
            z0, z1 = cos(angle), -cos(angle)
            order = ((-1, sin(angle), z1), (1, -sin(angle), z0))
            for _, s_sin, depth in sorted(order, key=lambda item: item[2]):
                sx = cx + s_sin * amp * taper
                thick = max(2.2, (5.4 + 2.3 * depth) * (0.72 + 0.34 * taper))
                for x in range(max(0, int(sx - thick - 4)), min(gw, int(sx + thick + 5))):
                    bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
                    d = abs(x - sx) / thick
                    if d > 1.15:
                        continue
                    if d < 0.48 + bayer * 0.16:
                        col = (255, 255, 255, 255) if depth >= -0.1 else (232, 244, 255, 245)
                    elif d < 0.85 + bayer * 0.18:
                        col = (204, 232, 255, 224) if depth >= -0.1 else (154, 198, 238, 196)
                    else:
                        col = (128, 184, 234, 146)
                    if col[3] >= row[x][3]:
                        row[x] = col
            if abs(sin(angle)) < 0.17 and (y % 4 == 0):
                ix = round(cx)
                for oy in range(-1, 2):
                    for ox in range(-2, 3):
                        if abs(ox) + abs(oy) <= 2 and 0 <= ix + ox < gw and 0 <= y + oy < gh:
                            pixels[y + oy][ix + ox] = (255, 255, 255, 255)
    # Orbiting pearl star-beads echoing the morphing energy
    for i in range(10):
        ang = i * tau / 10.0 + phase * 0.9
        rad = 32.0 if st <= 2 else (24.0 + (i % 3) * 6.0)
        bx = round(cx + cos(ang) * rad)
        by = round((gh * 0.42 if st <= 2 else 16 + (i * 13) % (gh - 28)) + sin(ang) * 8.0)
        if 1 <= bx < gw - 1 and 1 <= by < gh - 1:
            pixels[by][bx] = (255, 255, 255, 255)
            if i % 2 == 0:
                pixels[by][bx - 1] = pixels[by][bx + 1] = (212, 236, 255, 220)
                pixels[by - 1][bx] = pixels[by + 1][bx] = (212, 236, 255, 220)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def starry_milk_splash(canvas, cache, stage=0):
    """Smooth 8-stage white-pearl crown splash & 4-point cross-stars popping beneath the players."""
    st = max(0, min(7, int(stage)))
    key = ("starry_milk_splash_v2", st)
    if key in cache:
        return cache[key]
    t = st / 7.0
    gw, gh = 160, 96  # scaled x2 -> 320x192
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    cx, base_y = gw / 2.0, gh - 10
    reach = 0.34 + 0.96 * (t ** 0.72)
    fade = 1.0 if t < 0.45 else max(0.18, 1.0 - (t - 0.45) / 0.55 * 0.82)
    prx = 46.0 * reach + 16.0
    pry = 10.5 * (0.85 + 0.25 * (1.0 - t))
    for y in range(max(0, int(base_y - pry - 4)), min(gh, int(base_y + pry + 4))):
        bayer_y = _BAYER_4[y & 3]
        for x in range(max(0, int(cx - prx - 4)), min(gw, int(cx + prx + 4))):
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            d = sqrt(((x - cx) / prx) ** 2 + ((y - base_y) / max(1.0, pry)) ** 2)
            if d < 1.08:
                if d < 0.48 + bayer * 0.16:
                    pixels[y][x] = (255, 255, 255, _clamp_byte(255 * fade))
                elif d < 0.82 + bayer * 0.18:
                    pixels[y][x] = (218, 240, 255, _clamp_byte(216 * fade))
                elif d < 1.04:
                    pixels[y][x] = (146, 200, 244, _clamp_byte(144 * fade))
    if t < 0.78:
        for i in range(11):
            spread = (i - 5) / 5.0
            h_max = (66.0 - abs(spread) * 26.0) * reach
            x_end = cx + spread * 68.0 * reach
            thick0 = max(1.4, 4.8 * (1.0 - t * 0.78))
            steps = 28
            for s in range(steps + 1):
                u = s / steps
                sx = cx + (x_end - cx) * u
                sy = base_y - (4.0 * u * (1.0 - u * 0.55)) * h_max
                rad = max(0.8, thick0 * (1.0 - u * 0.70))
                for oy in range(-int(rad) - 1, int(rad) + 2):
                    for ox in range(-int(rad) - 1, int(rad) + 2):
                        d = sqrt(ox * ox + oy * oy) / rad
                        if d <= 1.05:
                            ix, iy = round(sx + ox), round(sy + oy)
                            if 0 <= ix < gw and 0 <= iy < gh:
                                col = ((255, 255, 255, _clamp_byte(255 * fade)) if d < 0.55
                                       else (204, 232, 255, _clamp_byte(208 * fade)))
                                if col[3] >= pixels[iy][ix][3]:
                                    pixels[iy][ix] = col
    star_count = 10 + st * 2
    for i in range(star_count):
        ang = -0.15 - (i / max(1, star_count - 1)) * (pi - 0.30)
        dist = (18.0 + (i % 4) * 14.0) * reach
        sx = round(cx + cos(ang) * dist * 1.15)
        sy = round(base_y + sin(ang) * dist * 0.92 - t * 18)
        arm = 4 if (i % 3 == 0 and t < 0.65) else 2
        if 0 <= sx < gw and 0 <= sy < gh:
            pixels[sy][sx] = (255, 255, 255, _clamp_byte(255 * min(1.0, fade + 0.15)))
            for k in range(1, arm + 1):
                c = (255, 255, 255, _clamp_byte(240 * fade)) if k <= 2 else (196, 228, 255, _clamp_byte(190 * fade))
                for ox, oy in ((-k, 0), (k, 0), (0, -k), (0, k)):
                    ix, iy = sx + ox, sy + oy
                    if 0 <= ix < gw and 0 <= iy < gh and c[3] >= pixels[iy][ix][3]:
                        pixels[iy][ix] = c
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def full_screen_moon_helix(canvas, cache, frame=0, stage=0):
    """Edge-to-edge 3D spinning pearl-white helix descending from y=0 all the way to the floor (no cutoff!)."""
    f = frame % 8
    st = max(0, min(5, int(stage)))
    key = ("full_screen_moon_helix", f, st)
    if key in cache:
        return cache[key]
    gw, gh = 96, 160  # scaled x2 -> 192x320 (spans y=0..320 flush to the top border!)
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    cx = gw / 2.0
    phase = f * (tau / 8.0)
    # Stages 0-3 grow straight down from y=0; 4 holds full-height bright; 5 dissolves smoothly from top.
    y_start = 0 if st < 5 else 44
    y_end = (52, 92, 128, gh, gh, gh)[st]
    fade = 1.0 if st <= 4 else 0.72
    amp = 24.0
    turns = 2.65
    for y in range(y_start, y_end):
        v = y / max(1, gh - 1)  # fixed world v so helix doesn't stretch as it shoots down!
        bayer_y = _BAYER_4[y & 3]
        row = pixels[y]
        # Top edge stays full width right off y=0; subtle widening flare at bottom floor strike
        if st == 5:
            top_fade = min(1.0, (y - y_start) / 28.0)
        else:
            top_fade = 1.0
        local_fade = fade * top_fade
        if st < 4 and y > y_end - 18:
            # Sleek tapered leading tip plunging down through air
            tip_t = max(0.0, (y_end - y) / 18.0)
        else:
            tip_t = 1.0
        angle = v * tau * turns - phase
        z0, z1 = cos(angle), -cos(angle)
        order = ((-1, sin(angle), z1), (1, -sin(angle), z0))
        # Subtle glowing vertical moonlight core tying the whole column from top to ground
        core_w = 5.0 * tip_t
        for x in range(max(0, int(cx - core_w - 2)), min(gw, int(cx + core_w + 3))):
            cd = abs(x - cx) / max(1.0, core_w)
            if cd < 1.0:
                bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
                if cd + bayer * 0.25 < 0.75:
                    row[x] = (206, 232, 255, _clamp_byte(92 * local_fade))
        # Back strand then front strand for crisp 3D spiraling double-helix
        for _, s_sin, depth in sorted(order, key=lambda item: item[2]):
            sx = cx + s_sin * amp * tip_t
            thick = max(2.0, (5.8 + 2.4 * depth) * (0.45 + 0.55 * tip_t))
            for x in range(max(0, int(sx - thick - 4)), min(gw, int(sx + thick + 5))):
                bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
                d = abs(x - sx) / thick
                if d > 1.15:
                    continue
                if d < 0.48 + bayer * 0.16:
                    col = (255, 255, 255, _clamp_byte(255 * local_fade)) if depth >= -0.1 else (232, 246, 255, _clamp_byte(242 * local_fade))
                elif d < 0.84 + bayer * 0.18:
                    col = (204, 234, 255, _clamp_byte(226 * local_fade)) if depth >= -0.1 else (154, 200, 240, _clamp_byte(196 * local_fade))
                else:
                    col = (128, 188, 236, _clamp_byte(144 * local_fade))
                if col[3] >= row[x][3]:
                    row[x] = col
        # Diamond cross-spark where the twin spiraling ribbons cross
        if abs(sin(angle)) < 0.15 and (y % 4 == 0):
            ix = round(cx)
            for oy in range(-1, 2):
                for ox in range(-2, 3):
                    if abs(ox) + abs(oy) <= 2 and 0 <= ix + ox < gw and 0 <= y + oy < gh:
                        pixels[y + oy][ix + ox] = (255, 255, 255, _clamp_byte(255 * local_fade))
    # Drifting twinkling star beads along the spiraling column
    for i in range(12):
        by = (i * 29 + f * 17) % max(1, y_end - y_start) + y_start
        ang = i * tau / 12.0 + phase
        bx = round(cx + cos(ang) * (24.0 + (i % 3) * 5.0))
        if 1 <= bx < gw - 1 and 1 <= by < gh - 1:
            pixels[by][bx] = (255, 255, 255, _clamp_byte(255 * fade))
            if i % 2 == 0:
                pixels[by][bx - 1] = pixels[by][bx + 1] = (212, 236, 255, _clamp_byte(210 * fade))
                pixels[by - 1][bx] = pixels[by + 1][bx] = (212, 236, 255, _clamp_byte(210 * fade))
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def moonlight_bright_wash(canvas, cache, stage=0):
    """Luminous top-lit silver-white wash bathing the entire battlefield below the brightened Moon."""
    st = max(0, min(2, int(stage)))
    key = ("moonlight_bright_wash", st)
    if key in cache:
        return cache[key]
    gw, gh = 240, 80  # scaled x4 -> 960x320
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    base = (138, 94, 48)[st]
    for y in range(gh):
        v = y / max(1, gh - 1)
        bayer_y = _BAYER_4[y & 3]
        row = pixels[y]
        # Brighter near top sky spilling gently down onto the whole ground stage
        top_boost = 1.0 - v * 0.34
        for x in range(gw):
            u = x / max(1, gw - 1)
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            # Soft radial silver beam halo centered over the right party half
            dx = (u - 0.72) * 1.15
            rad = max(0.0, 1.0 - dx * dx) * 0.28
            a = _clamp_byte(base * (top_boost + rad) + bayer * 14)
            r = _clamp_byte(214 + 34 * top_boost + bayer * 5)
            g = _clamp_byte(232 + 20 * top_boost + bayer * 4)
            b = _clamp_byte(250 + 5 * top_boost + bayer * 3)
            row[x] = (r, g, b, a)
    photo = _make_photo(canvas, gw, gh, pixels, scale=4)
    cache[key] = photo
    return photo


# ── Arsenal Sky (Ensifer) Epic Aperture, Wind-Wrapped Beam & Ground Rupture ──

def arsenal_sky_sigil(canvas, cache, frame=0, stage=0):
    """Rotating Senbranka sky aperture swelling from a tiny circle (0) into a vast celestial gate (5)."""
    f = frame % 4
    st = max(0, min(5, int(stage)))
    key = ("arsenal_sky_sigil", f, st)
    if key in cache:
        return cache[key]
    gw, gh = 220, 68  # scaled x2 -> 440x136
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    cx, cy = gw / 2.0, gh / 2.0
    rx = (14.0, 34.0, 58.0, 82.0, 98.0, 106.0)[st]
    ry = rx * 0.27
    rot = f * (tau / 16.0)
    # Soft outer golden atmospheric wash inside the expanding ring
    for y in range(gh):
        bayer_y = _BAYER_4[y & 3]
        row = pixels[y]
        dy = (y - cy) / max(1.0, ry)
        for x in range(gw):
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            dx = (x - cx) / max(1.0, rx)
            d = sqrt(dx * dx + dy * dy)
            if d > 1.14:
                continue
            ang = atan2(dy, dx)
            # Core swirling plasma vortex filling inside the aperture once st >= 2
            if d < 0.72 and st >= 1:
                vort = sin(ang * 4.0 + rot * 4.0 - d * 7.0) * 0.5 + 0.5
                core = max(0.0, 1.0 - d / 0.72)
                if core > 0.62:
                    row[x] = (255, 253, 240, _clamp_byte(235 * (0.45 + 0.55 * (st / 5.0))))
                elif core + vort * 0.28 + bayer * 0.20 > 0.56:
                    row[x] = (248, 212, 122, _clamp_byte(204 * (0.35 + 0.65 * (st / 5.0))))
                else:
                    row[x] = (148, 102, 46, _clamp_byte(144 * (0.35 + 0.65 * (st / 5.0))))
            # Main bevelled antique-gold outer ring (sharp even at stage 0!)
            ring_w = 0.22 if st == 0 else (0.14 if st <= 2 else 0.10)
            if abs(d - 0.94) < ring_w:
                if abs(d - 0.94) < ring_w * 0.38:
                    row[x] = (255, 250, 224, 255)
                elif d > 0.94:
                    row[x] = (132, 92, 42, 232)
                else:
                    row[x] = (242, 198, 108, 246)
            # Secondary segmented rotating inner brass track (st >= 2)
            elif st >= 2 and abs(d - 0.64) < 0.075:
                seg = sin((ang + rot * 2.0) * 8.0)
                if seg > -0.25:
                    row[x] = (255, 236, 174, 238) if seg > 0.35 else (188, 140, 68, 210)
            # Cardinal rune-notches & forged outer rim teeth (st >= 3)
            elif st >= 3 and 0.98 < d < 1.13:
                tooth = cos((ang - rot) * 12.0)
                if tooth > 0.62:
                    row[x] = (255, 238, 176, 236) if tooth > 0.80 else (158, 114, 54, 198)
    # Cross-compass radial light bars inside the larger gate
    if st >= 2:
        for k in range(4):
            a_r = k * (tau / 4.0) + rot
            for s in range(18):
                u = s / 17.0
                ix = round(cx + cos(a_r) * rx * 0.92 * u)
                iy = round(cy + sin(a_r) * ry * 0.92 * u)
                if 0 <= ix < gw and 0 <= iy < gh:
                    pixels[iy][ix] = (255, 250, 226, 240) if u < 0.5 else (238, 194, 104, 220)
    # Faint horizontal wind-shear ticks sweeping off the outer rim at full swell
    if st >= 4:
        for i in range(10):
            side = -1 if i % 2 else 1
            ty = round(cy + (i - 5) * 4.2)
            tx = round(cx + side * (rx + 2 + (f * 3 + i * 2) % 8))
            for ox in range(4):
                ix = tx + side * ox
                if 0 <= ix < gw and 0 <= ty < gh:
                    pixels[ty][ix] = (242, 248, 255, 190 - ox * 38)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def tempest_beam_column(canvas, cache, frame=0, stage=0):
    """Colossal vertical golden sky-beam wrapped in 3D spinning wind ribbons & cyclone gale bands."""
    f = frame % 6
    st = max(0, min(4, int(stage)))
    key = ("tempest_beam_column", f, st)
    if key in cache:
        return cache[key]
    gw, gh = 160, 144  # scaled x2 -> 320x288
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    cx = gw / 2.0
    phase = f * (tau / 6.0)
    # Stage 0: razor pilot drop; 1: widening torrent; 2-3: colossal full column; 4: breaking wind aftermath
    y_end = (74, 118, gh, gh, gh)[st]
    half_core = (6.0, 16.0, 28.0, 36.0, 22.0)[st]
    wind_amp = (16.0, 32.0, 52.0, 62.0, 68.0)[st]
    fade = (0.94, 0.98, 1.00, 1.00, 0.68)[st]
    # 1. Rear corkscrew cyclone wind ribbons (drawn BEHIND the solar beam core for true 3D depth!)
    for y in range(0, y_end):
        v = y / max(1, gh - 1)
        bayer_y = _BAYER_4[y & 3]
        row = pixels[y]
        cone = 0.86 + 0.34 * v  # flares dramatically wider near the ground impact!
        for k in range(3):
            ang = v * tau * 2.5 - phase + k * (tau / 3.0)
            depth = cos(ang)
            if depth >= 0.0:
                continue  # front half drawn AFTER core
            rx_p = cx + sin(ang) * wind_amp * cone
            rw = 5.5 + 3.0 * (st >= 2)
            for x in range(max(0, int(rx_p - rw - 2)), min(gw, int(rx_p + rw + 3))):
                d = abs(x - rx_p) / rw
                if d < 1.05:
                    bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
                    if d + bayer * 0.25 < 0.82:
                        row[x] = (128, 112, 88, _clamp_byte(158 * fade)) if k != 1 else (98, 116, 132, _clamp_byte(152 * fade))
    # 2. Blazing molten ivory-white -> honey-gold -> amber vertical beam core
    for y in range(0, y_end):
        v = y / max(1, gh - 1)
        bayer_y = _BAYER_4[y & 3]
        row = pixels[y]
        flare = 0.92 + 0.30 * (v ** 1.6)
        if st < 2 and y > y_end - 18:
            flare *= max(0.18, (y_end - y) / 18.0)
        hc = half_core * flare
        wob = sin(v * 14.0 - phase * 2.0) * 1.8
        for x in range(max(0, int(cx - hc - 8)), min(gw, int(cx + hc + 9))):
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            dx = abs((x - cx - wob) / max(1.0, hc))
            if dx > 1.24:
                continue
            if st == 4 and dx < 0.32 and bayer > 0.0:
                continue  # hollowing center during aftermath wind dissipation!
            if dx < 0.34 + bayer * 0.14:
                col = (255, 254, 246, _clamp_byte(255 * fade))
            elif dx < 0.68 + bayer * 0.20:
                col = (252, 224, 132, _clamp_byte(238 * fade))
            elif dx < 0.98 + bayer * 0.20:
                col = (212, 148, 56, _clamp_byte(192 * fade))
            elif dx < 1.20 and bayer > 0.06:
                col = (132, 86, 36, _clamp_byte(128 * fade))
            else:
                continue
            if col[3] >= row[x][3]:
                row[x] = col
    # 3. Front 3D spiraling gale-wind bands whipping BRIGHT across the front of the beam!
    for y in range(0, y_end):
        v = y / max(1, gh - 1)
        bayer_y = _BAYER_4[y & 3]
        row = pixels[y]
        cone = 0.86 + 0.34 * v
        for k in range(3):
            ang = v * tau * 2.5 - phase + k * (tau / 3.0)
            depth = cos(ang)
            if depth < 0.0:
                continue
            rx_p = cx + sin(ang) * wind_amp * cone
            rw = (4.8 + 3.4 * depth) * (1.25 if st >= 2 else 0.85)
            for x in range(max(0, int(rx_p - rw - 3)), min(gw, int(rx_p + rw + 4))):
                d = abs(x - rx_p) / rw
                if d > 1.12:
                    continue
                bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
                if d < 0.44 + bayer * 0.16:
                    # Alternating bright white-cyan air-shear & pale solar gold wind crests!
                    col = ((246, 252, 255, _clamp_byte(248 * fade)) if k != 1
                           else (255, 240, 178, _clamp_byte(242 * fade)))
                elif d < 0.86 + bayer * 0.18:
                    col = ((192, 224, 242, _clamp_byte(204 * fade)) if k != 1
                           else (232, 190, 102, _clamp_byte(196 * fade)))
                else:
                    continue
                if col[3] >= row[x][3]:
                    row[x] = col
    # 4. Horizontal shearing cyclone halo-rings wrapping around upper, mid & lower thirds (st >= 2)
    if st >= 2:
        for ri, ry_pos in enumerate((34, 78, 122)):
            rrx = half_core * 1.65 + ri * 10.0 + (f % 3) * 3.0
            rry = 7.0 + ri * 2.0
            for y in range(max(0, int(ry_pos - rry - 2)), min(gh, int(ry_pos + rry + 3))):
                for x in range(max(0, int(cx - rrx - 2)), min(gw, int(cx + rrx + 3))):
                    d = sqrt(((x - cx) / rrx) ** 2 + ((y - ry_pos) / rry) ** 2)
                    if 0.82 < d < 1.12 and y >= ry_pos - 1:
                        pixels[y][x] = (244, 250, 255, _clamp_byte(222 * fade)) if (x + f * 3) % 2 == 0 else (255, 226, 138, _clamp_byte(198 * fade))
    # 5. Diagonal whipped sparks & golden debris motes
    for i in range(14):
        sy = (i * 23 + f * 19) % max(1, y_end - 8) + 4
        side = -1 if i % 2 else 1
        sx = round(cx + side * (half_core + 8 + ((i * 11 + f * 7) % 28)))
        if 1 <= sx < gw - 2 and 1 <= sy < gh - 1:
            pixels[sy][sx] = (255, 252, 232, _clamp_byte(255 * fade))
            pixels[sy][sx + side] = (232, 198, 122, _clamp_byte(200 * fade))
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def arsenal_ground_rupture(canvas, cache, stage=0):
    """6-stage epic crater rupture: dark basalt fissures, golden magma veins & Mach wind-dust plumes."""
    st = max(0, min(5, int(stage)))
    key = ("arsenal_ground_rupture", st)
    if key in cache:
        return cache[key]
    gw, gh = 240, 72  # scaled x2 -> 480x144 (bottom centered on ground_y)
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    cx, base_y = gw / 2.0, gh - 18
    reach = (0.42, 0.72, 0.94, 1.06, 1.14, 1.18)[st]
    fade = (1.00, 1.00, 0.96, 0.84, 0.64, 0.36)[st]
    # Scorched concentric crater bed with glowing golden magma cracks
    crx = 82.0 * reach
    cry = 15.0 * (0.75 + 0.25 * min(1.0, reach))
    for y in range(max(0, int(base_y - cry - 4)), min(gh, int(base_y + cry + 4))):
        bayer_y = _BAYER_4[y & 3]
        for x in range(max(0, int(cx - crx - 4)), min(gw, int(cx + crx + 4))):
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            d = sqrt(((x - cx) / crx) ** 2 + ((y - base_y) / max(1.0, cry)) ** 2)
            if d > 1.08:
                continue
            ang = atan2((y - base_y) / max(1.0, cry), (x - cx) / crx)
            crack = abs(sin(ang * 7.0 + d * 3.8))
            if d < 0.34 and st <= 2:
                pixels[y][x] = (255, 250, 224, _clamp_byte(248 * fade))
            elif crack < 0.14 and d < 0.92:
                pixels[y][x] = (255, 206, 98, _clamp_byte(238 * fade)) if d < 0.65 else (216, 128, 42, _clamp_byte(210 * fade))
            elif d < 0.98 + bayer * 0.14:
                pixels[y][x] = (34, 26, 24, _clamp_byte(226 * fade)) if d < 0.78 else (88, 68, 52, _clamp_byte(196 * fade))
    # Symmetrical high-speed Mach wind-dust plumes flaring furiously LEFT and RIGHT!
    for side in (-1, 1):
        for p_i in range(4):
            pr = (10.0 + p_i * 7.0) * reach
            px_c = cx + side * ((24.0 + p_i * 22.0) * reach)
            py_c = base_y - (8.0 + (3 - p_i) * 7.0 + st * 2.5)
            for oy in range(-int(pr) - 2, int(pr) + 3):
                iy = round(py_c + oy * 0.72)
                if not (0 <= iy < gh):
                    continue
                bayer_y = _BAYER_4[iy & 3]
                for ox in range(-int(pr) - 2, int(pr) + 3):
                    ix = round(px_c + ox)
                    if not (0 <= ix < gw):
                        continue
                    bayer = (bayer_y[ix & 3] + 0.5) / 16.0 - 0.5
                    n = (_fbm(ix * 0.10, iy * 0.12 + st * 0.3, 211) - 0.5) * 0.32
                    d = sqrt(ox * ox + oy * oy) / max(1.0, pr) + n
                    if d < 0.98 and iy <= base_y + 6:
                        if d < 0.44 + bayer * 0.18 and st <= 2:
                            col = (248, 242, 224, _clamp_byte(220 * fade))
                        elif oy < -pr * 0.15:
                            col = (204, 186, 156, _clamp_byte(194 * fade))
                        else:
                            col = (118, 98, 78, _clamp_byte(174 * fade))
                        if col[3] >= pixels[iy][ix][3]:
                            pixels[iy][ix] = col
    # Crisp arcing gold-white shock-wind streaks racing off both edges
    if st <= 4:
        for side in (-1, 1):
            sx0 = round(cx + side * 42 * reach)
            for row_i, sy_off in enumerate((-2, -10, -20)):
                sy = round(base_y + sy_off)
                ln = round((28 - row_i * 6) * (0.7 + 0.3 * (st / 4.0)))
                for k in range(ln):
                    ix = sx0 + side * k
                    if 0 <= ix < gw and 0 <= sy < gh:
                        pixels[sy][ix] = (246, 250, 255, _clamp_byte((220 - k * 5) * fade)) if row_i != 1 else (255, 226, 138, _clamp_byte((210 - k * 5) * fade))
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


# ── Articulated Modular Golem Rig Rotator, Nature-Energy Pulse Shader & Shock Burst ──

def _load_raw_rgba_part(path, cache):
    """Read a filter=0 RGBA PNG into (gw, gh, rows) at native 1px grid (downsampled by 2 if 2x scaled)."""
    key = ("_raw_rig_part", str(path))
    if key in cache:
        return cache[key]
    import zlib
    with open(path, "rb") as f:
        data = f.read()
    pos = 8
    idat = bytearray()
    iw = ih = 0
    while pos < len(data):
        ln = struct.unpack(">I", data[pos:pos + 4])[0]
        tag = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if tag == b"IHDR":
            iw, ih = struct.unpack(">II", chunk[:8])
        elif tag == b"IDAT":
            idat.extend(chunk)
    raw = zlib.decompress(bytes(idat))
    stride = iw * 4
    # Our keyed rig assets are 2x nearest-neighbor scaled, so sample step=2 to rotate at native 1px crispness!
    gw, gh = max(1, iw // 2), max(1, ih // 2)
    grid = []
    for gy in range(gh):
        off_y = (gy * 2) * (stride + 1) + 1
        row = []
        for gx in range(gw):
            si = off_y + (gx * 2) * 4
            r, g, b, a = raw[si], raw[si + 1], raw[si + 2], raw[si + 3]
            # Strip any subtle dark-magenta fringe on outer contour pixels
            if a > 0 and (min(r, b) - g) > 12:
                cap = g + 8
                r, b = min(r, cap), min(b, cap + 6)
            row.append((r, g, b, a))
        grid.append(row)
    # Pre-tag edge pixels + glowing orange/amber crack pixels so yellow nature-energy pulses hit fast!
    mask = []
    for gy in range(gh):
        mrow = []
        for gx in range(gw):
            r, g, b, a = grid[gy][gx]
            if a == 0:
                mrow.append(0)
                continue
            is_edge = False
            for ny, nx in ((gy - 1, gx), (gy + 1, gx), (gy, gx - 1), (gy, gx + 1)):
                if not (0 <= nx < gw and 0 <= ny < gh) or grid[ny][nx][3] == 0:
                    is_edge = True
                    break
            lum = (r + g + b) // 3
            # ONLY tag genuine magma/core/eye fissures — NEVER dark stone shadows (keeps dark basalt crisp!)
            is_magma = (r - b > 34 and r > 110)
            is_moss = (g > r + 10 and g > b + 16)
            if is_magma:
                mrow.append(3)
            elif is_edge and lum >= 36:
                mrow.append(2)
            elif is_moss:
                mrow.append(1)
            else:
                mrow.append(0)
        mask.append(mrow)
    res = (gw, gh, grid, mask)
    cache[key] = res
    return res


def rig_part_sprite(canvas, cache, path, angle_deg=0.0, glow=0.0, dark=1.0, flip_x=False,
                    fade=1.0, scale_mul=1.0, silhouette=None):
    """Crisp rotated rig piece with selective magma-vein yellow pulse, optional solid silhouette & punch scale."""
    q_ang = int(round(angle_deg / 6.0)) * 6
    q_glow = 0.0 if glow < 0.18 else (0.45 if glow < 0.72 else 1.0)
    q_dark = 0.66 if dark < 0.85 else 1.0
    q_fade = 1.0 if fade >= 0.90 else (0.64 if fade >= 0.48 else 0.34)
    q_scale = 1.0 if scale_mul < 1.15 else 1.38
    q_sil = tuple(silhouette) if silhouette is not None else None
    key = ("rig_part_sprite_v3", str(path), q_ang, q_glow, q_dark, bool(flip_x), q_fade, q_scale, q_sil)
    if key in cache:
        return cache[key]
    gw, gh, grid, mask = _load_raw_rgba_part(path, cache)
    diag = int(sqrt((gw * q_scale) ** 2 + (gh * q_scale) ** 2)) + 4
    ow = oh = diag if diag % 2 == 0 else diag + 1
    ocx, ocy = ow / 2.0, oh / 2.0
    scx, scy = gw / 2.0, gh / 2.0
    rad = q_ang * (pi / 180.0)
    ca, sa = cos(rad), sin(rad)
    inv_s = 1.0 / q_scale
    out = [[(0, 0, 0, 0)] * ow for _ in range(oh)]
    for dy_i in range(oh):
        py = (dy_i - ocy) * inv_s
        row = out[dy_i]
        for dx_i in range(ow):
            px = (dx_i - ocx) * inv_s
            sx = ca * px + sa * py + scx
            sy = -sa * px + ca * py + scy
            ix, iy = int(round(sx)), int(round(sy))
            if flip_x:
                ix = (gw - 1) - ix
            if not (0 <= ix < gw and 0 <= iy < gh):
                continue
            r, g, b, a = grid[iy][ix]
            if a == 0:
                continue
            if q_sil is not None:
                row[dx_i] = (q_sil[0], q_sil[1], q_sil[2], _clamp_byte(a * q_fade))
                continue
            m = mask[iy][ix]
            if q_dark < 1.0:
                r = int(r * q_dark)
                g = int(g * q_dark)
                b = int(b * (q_dark + 0.04))
            # Selective vein-only solar-yellow energy pulse — stone stays dark & heroic!
            if q_glow > 0.0:
                if m == 3:
                    r = _clamp_byte(r + (255 - r) * min(1.0, q_glow * 1.15))
                    g = _clamp_byte(g + (242 - g) * min(1.0, q_glow * 1.10))
                    b = _clamp_byte(b + (88 - b) * min(1.0, q_glow * 0.85))
                elif m == 2 and q_glow >= 0.85:
                    # Razor 1px solar-gold rim highlight strictly at full overdrive
                    r = _clamp_byte(r + (255 - r) * 0.58)
                    g = _clamp_byte(g + (226 - g) * 0.56)
                    b = _clamp_byte(b + (52 - b) * 0.30)
                elif m == 1:
                    # Deep forest moss hints warm golden-lime without washing out
                    r = _clamp_byte(r + (198 - r) * q_glow * 0.32)
                    g = _clamp_byte(g + (234 - g) * q_glow * 0.34)
            if q_fade < 1.0:
                a = _clamp_byte(a * q_fade)
            row[dx_i] = (r, g, b, a)
    photo = _make_photo(canvas, ow, oh, out, scale=2)
    cache[key] = photo
    return photo


def nature_punch_burst(canvas, cache, frame=0, stage=0):
    """Opaque Metal-Slug/arsenal-style radial gold/rock/smoke punch explosion (zero clipping, zero olive mud!)."""
    f = frame % 3
    st = max(0, min(4, int(stage)))
    key = ("nature_punch_burst_v3", f, st)
    if key in cache:
        return cache[key]
    gw, gh = 220, 140  # scaled x2 -> 440x280 with generous padding!
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    cx, cy = gw * 0.62, gh * 0.52
    if st == 0:
        # 3rd Strike high-contrast contact starburst diamond (opaque ivory + black spikes + gold rim!)
        for y in range(gh):
            row = pixels[y]
            for x in range(gw):
                dx, dy = x - cx, y - cy
                d = sqrt(dx * dx + dy * dy)
                ang = atan2(dy, dx)
                spike = 0.52 + 0.48 * (abs(cos(ang * 4.5 + f * 0.4)) ** 3.2)
                max_r = 62.0 * spike
                if d < max_r:
                    if d < max_r * 0.46:
                        row[x] = (255, 254, 236, 255)
                    elif d < max_r * 0.72:
                        row[x] = (255, 214, 48, 255)
                    else:
                        row[x] = (20, 14, 12, 255)
    else:
        # Stages 1-4: Connected overlapping Metal-Slug soot/gold billows rising organically (no floating donuts!)
        spread = (0.0, 0.44, 0.62, 0.72, 0.80)[st]
        blasts = (
            (-16, 4, 38), (-48, -10, 32), (-38, 16, 30),
            (-78, 2, 28), (-20, -24, 24), (8, -6, 24),
        )
        for bi, (ox, oy, rad0) in enumerate(blasts):
            if st == 4 and bi in (2, 5):
                continue
            bx = cx + ox * spread
            by = cy + oy * spread - (st - 1) * 9.0
            rad_x = rad0 * (0.92 if st == 1 else (1.16 if st == 2 else (1.06 if st == 3 else 0.72)))
            rad_y = rad_x * (0.82 if st >= 3 else 0.94)
            irx, iry = int(rad_x) + 8, int(rad_y) + 8
            for oy_i in range(-iry, iry + 1):
                iy = round(by + oy_i)
                if not (2 <= iy < gh - 2):
                    continue
                bayer_y = _BAYER_4[iy & 3]
                row = pixels[iy]
                for ox_i in range(-irx, irx + 1):
                    ix = round(bx + ox_i)
                    if not (2 <= ix < gw - 2):
                        continue
                    bayer = (bayer_y[ix & 3] + 0.5) / 16.0 - 0.5
                    n = (_fbm(ix * 0.11 + bi * 1.9 + f * 0.35, iy * 0.12, 271) - 0.5) * 0.46
                    dx_n, dy_n = ox_i / max(1.0, rad_x), oy_i / max(1.0, rad_y)
                    d = sqrt(dx_n * dx_n + dy_n * dy_n) + n
                    if d > 1.0:
                        continue
                    if st <= 2:
                        if d < 0.34 + bayer * 0.14:
                            col = (255, 254, 232, 255)
                        elif d < 0.64 + bayer * 0.16:
                            col = (255, 214, 52, 255)
                        elif d < 0.86 + bayer * 0.14:
                            col = (196, 108, 26, 255)
                        else:
                            col = (44, 34, 28, 255)
                    else:
                        # Connected ragged warm-charcoal & amber-lit smoke billows (no isolated tire circles!)
                        top_lit = oy_i < -rad_y * 0.18
                        if st == 3 and bi == 0 and d < 0.38 + bayer * 0.16:
                            col = (224, 152, 42, 255)
                        elif top_lit and d < 0.78 + bayer * 0.16:
                            col = (102, 86, 72, 255)
                        elif d < 0.78 + bayer * 0.14:
                            col = (62, 52, 46, 255)
                        else:
                            col = (34, 28, 26, 255)
                    row[ix] = col
    # Angular flying dark-granite boulders & vibrant chartreuse nature-leaf shards!
    shard_count = 14 if st >= 1 else 8
    for si in range(shard_count):
        ang = pi + (si - (shard_count - 1) / 2.0) * 0.22
        dist = (18.0 + (si % 4) * 18.0) * (0.65 + 0.32 * st)
        sx, sy = round(cx + cos(ang) * dist * 1.15), round(cy + sin(ang) * dist * 0.90)
        sz = 5 if si % 3 == 0 else 3
        is_leaf = (si % 4 == 1)
        for oy_i in range(-sz, sz + 1):
            for ox_i in range(-sz, sz + 1):
                if abs(ox_i) + abs(oy_i) <= sz + 1:
                    ix, iy = sx + ox_i, sy + oy_i
                    if 1 <= ix < gw - 1 and 1 <= iy < gh - 1:
                        edge = abs(ox_i) + abs(oy_i) >= sz
                        if is_leaf:
                            pixels[iy][ix] = (34, 56, 20, 255) if edge else (188, 232, 62, 255)
                        else:
                            pixels[iy][ix] = (24, 18, 16, 255) if edge else ((154, 134, 108, 255) if ox_i < 0 else (92, 76, 62, 255))
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def golem_shoulder_smoke(canvas, cache, frame=0):
    """Billowing dark volcanic smoke plumes streaming diagonally up-right off the Titan's mossy shoulders."""
    f = frame % 4
    key = ("golem_shoulder_smoke", f)
    if key in cache:
        return cache[key]
    gw, gh = 112, 64  # scaled x2 -> 224x128
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    # 5 drifting layered puffs moving smoothly up-right across frame 0..3
    for pi_i in range(6):
        u = (pi_i / 5.5 + f * 0.08) % 1.0
        px = 18.0 + u * 78.0
        py = gh - 10.0 - u * 44.0 + sin(u * tau + f) * 3.5
        rad = 8.0 + u * 15.0
        ir = int(rad) + 3
        fade = 1.0 - max(0.0, u - 0.65) / 0.35 * 0.65
        for oy in range(-ir, ir + 1):
            iy = round(py + oy)
            if not (1 <= iy < gh - 1):
                continue
            bayer_y = _BAYER_4[iy & 3]
            for ox in range(-ir, ir + 1):
                ix = round(px + ox)
                if not (1 <= ix < gw - 1):
                    continue
                bayer = (bayer_y[ix & 3] + 0.5) / 16.0 - 0.5
                n = (_fbm(ix * 0.12 - f * 0.2, iy * 0.12, 313) - 0.5) * 0.32
                d = sqrt(ox * ox + oy * oy) / max(1.0, rad) + n
                if d < 0.96:
                    if oy < -rad * 0.18 and bayer > -0.14:
                        col = (114, 108, 102, _clamp_byte(226 * fade))
                    elif d < 0.66:
                        col = (68, 62, 60, _clamp_byte(236 * fade))
                    else:
                        col = (34, 30, 30, _clamp_byte(224 * fade))
                    if col[3] >= pixels[iy][ix][3]:
                        pixels[iy][ix] = col
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def earth_rune_ring(canvas, cache, frame=0, stage=0):
    """Crisp carved geometric gold-and-moss nature-rune ring orbiting the Titan's supercharged fist."""
    f = frame % 4
    st = max(0, min(2, int(stage)))
    key = ("earth_rune_ring", f, st)
    if key in cache:
        return cache[key]
    size = 64  # scaled x2 -> 128x128
    cx = cy = size / 2.0
    r_out = (14.0, 22.0, 28.0)[st]
    rot = f * (tau / 16.0)
    pixels = [[(0, 0, 0, 0)] * size for _ in range(size)]
    for y in range(size):
        row = pixels[y]
        for x in range(size):
            dx, dy = x - cx, y - cy
            d = sqrt(dx * dx + dy * dy)
            ang = atan2(dy, dx)
            if abs(d - r_out) < 1.3:
                row[x] = (255, 238, 102, 255) if cos((ang + rot) * 6.0) > 0.0 else (178, 212, 62, 240)
            elif st >= 1 and abs(d - r_out * 0.68) < 1.0:
                if sin((ang - rot * 2.0) * 8.0) > -0.1:
                    row[x] = (255, 252, 210, 240)
    if st >= 1:
        # Crisp rotating diamond seal inside the circle
        pts = [(cx + cos(k * tau / 4.0 + rot) * r_out * 0.94,
                cy + sin(k * tau / 4.0 + rot) * r_out * 0.94) for k in range(4)]
        for k in range(4):
            _stamp_px_line(pixels, size, size, pts[k], pts[(k + 1) % 4], (255, 226, 78), alpha=240, thickness=1.0)
    photo = _make_photo(canvas, size, size, pixels, scale=2)
    cache[key] = photo
    return photo


def punch_smear_arc(canvas, cache, frame=0):
    """Sweeping horizontal-downward haymaker kinetic smear wedge driving right-to-left into the fist."""
    f = frame % 2
    key = ("punch_smear_arc_v2", f)
    if key in cache:
        return cache[key]
    gw, gh = 112, 64  # scaled x2 -> 224x128
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    # Curved tapering energy wake sweeping from upper-right shoulder (106, 10) down-left to fist (10, 48)
    for x in range(6, gw - 4):
        u = (x - 6.0) / (gw - 10.0)  # 0 at leading fist tip (left), 1 at trailing tail (right)
        yc = 46.0 - 32.0 * (u ** 1.25) + (f * 2.0 - 1.0) * 1.5
        hw = 13.0 * ((1.0 - u * 0.72) ** 0.75) * (0.45 + 0.55 * min(1.0, u / 0.14))
        for y in range(max(0, int(yc - hw - 2)), min(gh, int(yc + hw + 3))):
            dy = (y - yc) / max(1.0, hw)
            if abs(dy) <= 1.0:
                if u < 0.28 and abs(dy) < 0.58:
                    col = (255, 255, 236, 255)
                elif abs(dy) < 0.62:
                    col = (255, 218, 52, _clamp_byte(245 * (1.0 - u * 0.55)))
                elif (x + y + f) % 2 == 0 or u < 0.5:
                    col = (212, 132, 24, _clamp_byte(210 * (1.0 - u * 0.65)))
                else:
                    continue
                pixels[y][x] = col
    # Crisp kinetic speed teeth slicing left along the punch trajectory
    for ki in range(4):
        ty = 16 + ki * 10 + f * 2
        x0 = 14 + ki * 12
        x1 = 76 + ki * 8
        for x in range(x0, min(gw - 2, x1)):
            pixels[min(gh - 2, ty)][x] = (255, 248, 200, 220) if x < x0 + 24 else (255, 204, 48, 160)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def golem_eyes_overlay(canvas, cache, glow=1.0):
    """Crisp 2x3 vertical spider-eyes blazing bright solar-amber on the Titan's dark stone head."""
    key = ("golem_eyes_overlay", round(glow, 1))
    if key in cache:
        return cache[key]
    gw, gh = 14, 16  # scaled x2 -> 28x32
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    # 2 neat vertical columns x 3 rows matching reference silhouette!
    for rx in (3, 9):
        for ry in (2, 7, 12):
            pixels[ry][rx] = pixels[ry][rx + 1] = (255, 252, 212, 255)
            if ry - 1 >= 0:
                pixels[ry - 1][rx] = (255, 188, 38, 230)
            if ry + 1 < gh:
                pixels[ry + 1][rx] = (255, 188, 38, 230)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo
