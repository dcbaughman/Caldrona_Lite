"""Compact Bayer-dithered 16-bit pixel textures shared by regular abilities & magic.

All sprites stay small (44-76px pre-scale, x2 in battle) so regular moves feel
snappy, readable, and cohesive with the Crescendo art while running well under
1 ms per frame without blacking out or hiding the battlefield.
"""
from math import atan2, cos, sin, sqrt, tau

from crescendo_textures import (
    _BAYER_4,
    _clamp_byte,
    _fbm,
    _hash2,
    _make_photo,
    _stamp_px_line,
    _stamp_star_diamond,
    _vnoise,
)


_PAL = {
    "steel": ((44, 64, 92), (124, 184, 232), (218, 244, 255), (255, 255, 255)),
    "gold": ((124, 72, 28), (222, 162, 68), (255, 224, 134), (255, 254, 240)),
    "tide": ((18, 66, 118), (58, 164, 218), (156, 234, 252), (246, 255, 255)),
    "star": ((34, 62, 148), (94, 164, 244), (192, 232, 255), (255, 255, 255)),
    "violet": ((68, 34, 128), (146, 94, 224), (222, 194, 255), (255, 248, 255)),
    "mist": ((44, 88, 114), (112, 178, 198), (198, 238, 246), (244, 254, 255)),
    "onyx": ((28, 16, 48), (108, 62, 176), (198, 166, 244), (248, 242, 255)),
    "soot": ((26, 24, 34), (72, 68, 86), (154, 148, 168), (228, 224, 236)),
    "ash": ((42, 36, 52), (116, 106, 132), (198, 188, 212), (246, 242, 252)),
    "venom": ((18, 56, 38), (58, 172, 104), (146, 244, 168), (240, 255, 242)),
    "crimson": ((58, 16, 32), (158, 42, 74), (242, 116, 142), (255, 238, 242)),
    "ivory": ((96, 82, 62), (196, 178, 138), (246, 238, 214), (255, 255, 248)),
    "amber": ((88, 42, 16), (196, 116, 36), (255, 198, 86), (255, 248, 214)),
    "ember": ((76, 22, 14), (196, 68, 24), (255, 168, 62), (255, 246, 198)),
    "sage": ((24, 62, 42), (72, 168, 108), (168, 242, 186), (244, 255, 244)),
    "frost": ((22, 58, 96), (78, 178, 232), (188, 242, 255), (255, 255, 255)),
    "gale": ((22, 68, 62), (78, 192, 166), (178, 248, 224), (246, 255, 250)),
}


def _pal(theme):
    return _PAL.get(theme, _PAL["star"])


def pixel_slash_arc(canvas, cache, theme="steel", angle=0, stage=0):
    """Polar-rasterized razor curved cleave (angle: 0=down-left, 1=up-left, 2=wide horizontal)."""
    st = max(0, min(2, int(stage)))
    key = ("ab_slash", theme, angle % 3, st)
    if key in cache:
        return cache[key]
    gw, gh = 60, 60
    cx, cy = gw * 0.50, gh * 0.50
    dark, mid, hi, core = _pal(theme)
    fade = (0.94, 1.00, 0.44)[st]
    outer_r = (21.0, 25.0, 27.0)[st]
    max_t = (7.5, 9.0, 4.5)[st]
    if angle == 0:
        a0, a1 = -0.35, 1.95
        flip_y = False
    elif angle == 1:
        a0, a1 = -0.35, 1.95
        flip_y = True
    else:
        a0, a1 = -1.10, 1.10
        flip_y = False
    span = max(0.01, a1 - a0)
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for y in range(gh):
        dy = (-(y - cy)) if flip_y else (y - cy)
        bayer_y = _BAYER_4[y & 3]
        for x in range(gw):
            dx = -(x - cx)
            r = sqrt(dx * dx + dy * dy)
            if r > outer_r + 2.0 or r < outer_r - max_t - 2.0:
                continue
            ang = atan2(dy, dx)
            if not (a0 <= ang <= a1):
                continue
            t = (ang - a0) / span
            taper = sin(t * tau * 0.5) ** 0.65
            thick = max(1.3, max_t * taper)
            off = r - outer_r
            if off > 1.2 or off < -thick - 0.5:
                continue
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            dn = max(0.0, -off / max(1.0, thick))
            if off >= -0.9:
                col = (core[0], core[1], core[2], _clamp_byte(252 * fade))
            elif dn < 0.42 + bayer * 0.14:
                col = (hi[0], hi[1], hi[2], _clamp_byte(238 * fade))
            elif dn < 0.78 + bayer * 0.14:
                col = (mid[0], mid[1], mid[2], _clamp_byte(196 * fade))
            else:
                col = (dark[0], dark[1], dark[2], _clamp_byte(144 * fade))
            pixels[y][x] = col
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def pixel_spell_bolt(canvas, cache, theme="star", frame=0):
    """Sleek angled pixel projectile pointing LEFT toward enemies."""
    fi = frame % 2
    key = ("ab_bolt", theme, fi)
    if key in cache:
        return cache[key]
    gw, gh = 44, 24
    cy = gh * 0.5
    dark, mid, hi, core = _pal(theme)
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    # Tail x=40 -> blazing diamond head x=10
    for x in range(8, 41):
        t = (40.0 - x) / 32.0  # 0 at tail -> 1 at head
        hw = 0.8 + 4.4 * (t ** 0.75) * (1.0 if t < 0.82 else (1.0 - (t - 0.82) / 0.22))
        ih = int(hw) + 1
        for oy in range(-ih, ih + 1):
            y = round(cy) + oy
            if not (0 <= y < gh):
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            dn = abs(oy) / max(0.6, hw)
            if dn < 0.36:
                col = (core[0], core[1], core[2], _clamp_byte(120 + 135 * t))
            elif dn < 0.76 + bayer * 0.14:
                col = (hi[0], hi[1], hi[2], _clamp_byte(90 + 148 * t))
            elif dn < 1.12:
                col = (mid[0], mid[1], mid[2], _clamp_byte(56 + 128 * t))
            else:
                continue
            pixels[y][x] = col
    for si in range(3):
        sx = 22 + si * 7 + fi * 2
        sy = round(cy + ((_hash2(si, fi, 1301) - 0.5) * 9.0))
        if 0 <= sx < gw and 0 <= sy < gh:
            pixels[sy][sx] = (hi[0], hi[1], hi[2], 224)
    _stamp_star_diamond(pixels, gw, gh, 10.0, cy, 5.2, 5.2, core, hi, dark, alpha=1.0)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_sigil_ring(canvas, cache, theme="star", stage=0):
    """Rotating crisp compass / astrolabe target sigil."""
    st = max(0, min(3, int(stage)))
    key = ("ab_sigil", theme, st)
    if key in cache:
        return cache[key]
    gw, gh = 56, 56
    cx, cy = gw * 0.5, gh * 0.5
    dark, mid, hi, core = _pal(theme)
    rot = st * (tau / 16.0)
    r = (16.0, 21.0, 22.0, 24.0)[st]
    fade = (0.84, 1.00, 0.94, 0.42)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for deg in range(0, 360, 2):
        a = deg * tau / 360.0 + rot
        ix, iy = round(cx + cos(a) * r), round(cy + sin(a) * r)
        if 0 <= ix < gw and 0 <= iy < gh:
            pixels[iy][ix] = (hi[0], hi[1], hi[2], _clamp_byte(240 * fade))
        ix2, iy2 = round(cx + cos(a) * (r * 0.68)), round(cy + sin(a) * (r * 0.68))
        if 0 <= ix2 < gw and 0 <= iy2 < gh:
            pixels[iy2][ix2] = (mid[0], mid[1], mid[2], _clamp_byte(196 * fade))
    pts = []
    for k in range(4):
        a = k * tau / 4.0 + rot
        pts.append((cx + cos(a) * r, cy + sin(a) * r))
        _stamp_star_diamond(pixels, gw, gh, pts[-1][0], pts[-1][1], 3.0, 3.0, core, hi, dark, alpha=fade)
    for k in range(4):
        _stamp_px_line(pixels, gw, gh, pts[k], pts[(k + 1) % 4], hi, alpha=216 * fade)
    _stamp_star_diamond(pixels, gw, gh, cx, cy, 4.4, 4.4, core, hi, dark, alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def water_splash_burst(canvas, cache, theme="tide", stage=0):
    """Crisp arching wave crest & pixel droplet spray."""
    st = max(0, min(3, int(stage)))
    key = ("ab_splash", theme, st)
    if key in cache:
        return cache[key]
    gw, gh = 64, 52
    cx, base_y = gw * 0.5, gh * 0.84
    dark, mid, hi, core = _pal(theme)
    fade = (0.86, 1.00, 0.78, 0.36)[st]
    spread = (0.62, 1.00, 1.12, 1.24)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for y in range(gh):
        v = (base_y - y) / float(gh - 8)
        if v < -0.05 or v > 1.0:
            continue
        bayer_y = _BAYER_4[y & 3]
        hw = (16.0 + 14.0 * sin(v * tau * 0.5)) * spread
        for x in range(gw):
            dx = abs(x - cx)
            if dx > hw + 3:
                continue
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            n = _vnoise(x * 0.22, y * 0.18 + st * 0.6, 1409)
            val = (1.0 - dx / max(1.0, hw)) * sin(max(0.0, v) * tau * 0.5) ** 0.65 * (0.55 + 0.65 * n)
            val += bayer * 0.18
            if val < 0.26:
                continue
            if val > 0.64 or v > 0.76:
                col = (core[0], core[1], core[2], _clamp_byte(232 * fade))
            elif val > 0.44:
                col = (hi[0], hi[1], hi[2], _clamp_byte(212 * fade))
            else:
                col = (mid[0], mid[1], mid[2], _clamp_byte(174 * fade))
            pixels[y][x] = col
    for i in range(9):
        a = -tau * (0.10 + (i / 8.0) * 0.30)
        d = 12.0 + st * 8.0 + (i % 3) * 5.0
        px = round(cx + cos(a) * d * 1.15)
        py = round(base_y - 8.0 + sin(a) * d * 0.88 + st * st * 1.2)
        if 0 <= px < gw and 0 <= py < gh:
            pixels[py][px] = (core[0], core[1], core[2], _clamp_byte(242 * fade))
            if 0 <= px + 1 < gw:
                pixels[py][px + 1] = (hi[0], hi[1], hi[2], _clamp_byte(196 * fade))
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_mist_puff(canvas, cache, theme="mist", stage=0):
    """Billowing translucent Bayer-dithered sea-mist / foam shroud."""
    st = max(0, min(3, int(stage)))
    key = ("ab_mist", theme, st)
    if key in cache:
        return cache[key]
    gw, gh = 76, 44
    cx, cy = gw * 0.5, gh * 0.54
    dark, mid, hi, core = _pal(theme)
    fade = (0.64, 0.90, 0.72, 0.34)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for y in range(gh):
        dy = (y - cy) / (gh * 0.44)
        bayer_y = _BAYER_4[y & 3]
        for x in range(gw):
            dx = (x - cx) / (gw * 0.46)
            d = sqrt(dx * dx + dy * dy)
            if d > 1.05:
                continue
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            n = _fbm(x * 0.10 + st * 0.3, y * 0.14, 1439)
            val = max(0.0, 1.0 - d) * (0.45 + 0.85 * n) + bayer * 0.22
            if val < 0.24:
                continue
            if val > 0.68:
                col = (core[0], core[1], core[2], _clamp_byte(174 * fade))
            elif val > 0.44:
                col = (hi[0], hi[1], hi[2], _clamp_byte(144 * fade))
            else:
                col = (mid[0], mid[1], mid[2], _clamp_byte(104 * fade))
            pixels[y][x] = col
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_lunar_crescent(canvas, cache, stage=0):
    """Crisp silver-blue pixel lunar crescent dropping sharply on lunar_drop."""
    st = max(0, min(2, int(stage)))
    key = ("ab_crescent", st)
    if key in cache:
        return cache[key]
    gw, gh = 48, 48
    cx, cy = gw * 0.5, gh * 0.5
    fade = (0.94, 1.00, 0.48)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for y in range(gh):
        bayer_y = _BAYER_4[y & 3]
        for x in range(gw):
            d_out = sqrt((x - cx) ** 2 + (y - cy) ** 2)
            d_in = sqrt((x - (cx + 7.0)) ** 2 + (y - (cy - 5.0)) ** 2)
            if d_out <= 17.0 and d_in >= 13.0:
                bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
                if d_out > 14.5 or d_in < 14.6:
                    pixels[y][x] = (255, 255, 255, _clamp_byte(248 * fade))
                elif d_out + bayer * 2.0 > 11.5:
                    pixels[y][x] = (182, 228, 255, _clamp_byte(234 * fade))
                else:
                    pixels[y][x] = (92, 152, 232, _clamp_byte(204 * fade))
    _stamp_star_diamond(pixels, gw, gh, cx - 10.0, cy + 8.0, 4.0, 4.0,
                        (255, 255, 255), (186, 234, 255), (68, 128, 224), alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_ward_buckler(canvas, cache, theme="tide", stage=0):
    """Compact curved protective ward arc with crisp brass/aqua sheen."""
    st = max(0, min(2, int(stage)))
    key = ("ab_buckler", theme, st)
    if key in cache:
        return cache[key]
    gw, gh = 52, 52
    cx, cy = gw * 0.52, gh * 0.50
    dark, mid, hi, core = _pal(theme)
    fade = (0.78, 1.00, 0.44)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for y in range(gh):
        dy = (y - cy) / 20.0
        bayer_y = _BAYER_4[y & 3]
        for x in range(gw):
            dx = (x - cx) / 14.0
            if dx > 0.25 or abs(dy) > 1.02:
                continue
            d = sqrt(dx * dx + dy * dy)
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            if 0.80 <= d <= 1.04:
                col = (core[0], core[1], core[2], _clamp_byte(242 * fade)) if d > 0.92 else (hi[0], hi[1], hi[2], _clamp_byte(226 * fade))
                pixels[y][x] = col
            elif 0.52 <= d < 0.80 and bayer > 0.16:
                pixels[y][x] = (mid[0], mid[1], mid[2], _clamp_byte(96 * fade))
    _stamp_star_diamond(pixels, gw, gh, cx - 13.0, cy, 4.0, 4.0, core, hi, dark, alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


# ── Noktakoro (Black Stone) compact pixel textures ──

def silk_strand_lash(canvas, cache, theme="onyx", stage=0):
    """Crisp gossamer whipping silk filament with node glints."""
    st = max(0, min(2, int(stage)))
    key = ("ab_silk_lash", theme, st)
    if key in cache:
        return cache[key]
    gw, gh = 68, 44
    dark, mid, hi, core = _pal(theme)
    fade = (0.86, 1.00, 0.44)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    pts = []
    for i in range(44):
        t = i / 43.0
        x = 4.0 + 60.0 * t
        y = 34.0 - 24.0 * t + sin(t * tau + st * 0.9) * (6.0 - st * 1.4)
        pts.append((x, y))
    for i in range(len(pts) - 1):
        _stamp_px_line(pixels, gw, gh, pts[i], pts[i + 1], mid, alpha=168 * fade, thickness=1.5)
        _stamp_px_line(pixels, gw, gh, pts[i], pts[i + 1], core if i % 4 else hi, alpha=244 * fade)
    for idx in (10, 22, 34):
        _stamp_star_diamond(pixels, gw, gh, pts[idx][0], pts[idx][1], 3.2, 3.2, core, hi, dark, alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_knife_throw(canvas, cache, theme="steel", frame=0):
    """Sleek throwing dagger pointing LEFT with glinting motion streak."""
    fi = frame % 2
    key = ("ab_knife", theme, fi)
    if key in cache:
        return cache[key]
    gw, gh = 40, 20
    cy = gh * 0.5
    dark, mid, hi, core = _pal(theme)
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    # Faint wake
    _stamp_px_line(pixels, gw, gh, (22, cy), (38, cy), mid, alpha=128 if fi == 0 else 164)
    # Tapered steel blade x=6..20, crossguard x=21, hilt x=22..28
    for x in range(6, 21):
        t = (x - 6) / 14.0
        hw = 0.5 + 2.2 * t
        for oy in range(-int(hw), int(hw) + 1):
            y = round(cy) + oy
            if 0 <= y < gh:
                pixels[y][x] = (core[0], core[1], core[2], 255) if oy <= 0 else (hi[0], hi[1], hi[2], 248)
    for oy in range(-4, 5):
        pixels[round(cy) + oy][21] = (dark[0], dark[1], dark[2], 255)
    for x in range(22, 28):
        pixels[round(cy)][x] = (mid[0], mid[1], mid[2], 255)
        pixels[round(cy) + 1][x] = (dark[0], dark[1], dark[2], 255)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_hex_seal(canvas, cache, theme="ash", stage=0):
    """Hollow sharp hexagonal reliquary / funerary ward seal."""
    st = max(0, min(3, int(stage)))
    key = ("ab_hex", theme, st)
    if key in cache:
        return cache[key]
    gw, gh = 56, 56
    cx, cy = gw * 0.5, gh * 0.5
    dark, mid, hi, core = _pal(theme)
    rot = st * (tau / 24.0)
    r = (15.0, 21.0, 22.0, 24.0)[st]
    fade = (0.82, 1.00, 0.90, 0.42)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    outer = [(cx + cos(k * tau / 6.0 + rot) * r, cy + sin(k * tau / 6.0 + rot) * r) for k in range(6)]
    inner = [(cx + cos(k * tau / 6.0 - rot) * (r * 0.62), cy + sin(k * tau / 6.0 - rot) * (r * 0.62)) for k in range(6)]
    for k in range(6):
        _stamp_px_line(pixels, gw, gh, outer[k], outer[(k + 1) % 6], hi, alpha=238 * fade)
        _stamp_px_line(pixels, gw, gh, inner[k], inner[(k + 1) % 6], mid, alpha=184 * fade)
        if k % 2 == 0:
            _stamp_star_diamond(pixels, gw, gh, outer[k][0], outer[k][1], 2.8, 2.8, core, hi, dark, alpha=fade)
    _stamp_star_diamond(pixels, gw, gh, cx, cy, 4.0, 4.0, core, hi, dark, alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_ash_plume(canvas, cache, theme="ash", stage=0):
    """Billowing compact soot / ash / venom smoke puff with pixel flecks."""
    st = max(0, min(3, int(stage)))
    key = ("ab_ash", theme, st)
    if key in cache:
        return cache[key]
    gw, gh = 68, 48
    cx, cy = gw * 0.5, gh * 0.58
    dark, mid, hi, core = _pal(theme)
    fade = (0.76, 0.94, 0.72, 0.34)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for y in range(gh):
        dy = (y - cy) / (gh * 0.44)
        bayer_y = _BAYER_4[y & 3]
        for x in range(gw):
            dx = (x - cx) / (gw * 0.44)
            d = sqrt(dx * dx + dy * dy)
            if d > 1.05:
                continue
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            n = _fbm(x * 0.12 + st * 0.35, y * 0.14, 1511)
            val = max(0.0, 1.0 - d) * (0.48 + 0.85 * n) + bayer * 0.22
            if val < 0.25:
                continue
            if val > 0.68:
                col = (hi[0], hi[1], hi[2], _clamp_byte(188 * fade))
            elif val > 0.44:
                col = (mid[0], mid[1], mid[2], _clamp_byte(164 * fade))
            else:
                col = (dark[0], dark[1], dark[2], _clamp_byte(134 * fade))
            pixels[y][x] = col
    for i in range(6):
        px = round(cx + (_hash2(i, st, 1523) - 0.5) * 42.0)
        py = round(cy + (_hash2(i, st, 1531) - 0.5) * 28.0)
        if 0 <= px < gw and 0 <= py < gh:
            pixels[py][px] = (core[0], core[1], core[2], _clamp_byte(226 * fade))
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_venom_fang(canvas, cache, stage=0):
    """Crossed twin emerald-silver venom glint slashes."""
    st = max(0, min(2, int(stage)))
    key = ("ab_venom", st)
    if key in cache:
        return cache[key]
    gw, gh = 48, 48
    cx, cy = gw * 0.5, gh * 0.5
    fade = (0.90, 1.00, 0.44)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for p0, p1 in (((8, 8), (40, 40)), ((40, 8), (8, 40))):
        _stamp_px_line(pixels, gw, gh, p0, p1, (48, 158, 92), alpha=196 * fade, thickness=1.5)
        _stamp_px_line(pixels, gw, gh, p0, p1, (226, 255, 232), alpha=248 * fade)
    _stamp_star_diamond(pixels, gw, gh, cx, cy, 5.2, 5.2, (255, 255, 255), (144, 244, 168), (36, 128, 72), alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


# ── Senbranka (White Stone) retro 16-bit pixel assets ──

def mini_halo_pillar(canvas, cache, theme="gold", stage=0):
    """Slender vertical sanctuary light-shaft with floating pixel specks."""
    st = max(0, min(3, int(stage)))
    key = ("ab_halo_pillar", theme, st)
    if key in cache:
        return cache[key]
    gw, gh = 48, 76
    cx = gw * 0.5
    dark, mid, hi, core = _pal(theme)
    fade = (0.72, 1.00, 0.80, 0.36)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for y in range(gh):
        v = y / max(1, gh - 1)
        bayer_y = _BAYER_4[y & 3]
        hw = 5.0 + 10.0 * v
        env = sin(v * tau * 0.5) ** 0.45
        for x in range(gw):
            dx = abs(x - cx)
            if dx > hw + 2:
                continue
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            rib = 0.65 + 0.35 * sin((x - cx) * 1.1 + st * 0.9)
            val = max(0.0, 1.0 - dx / hw) * rib * env
            if val + bayer * 0.22 < 0.18:
                continue
            if val > 0.68:
                col = (core[0], core[1], core[2], _clamp_byte(212 * fade))
            elif val > 0.38:
                col = (hi[0], hi[1], hi[2], _clamp_byte(176 * fade))
            else:
                col = (mid[0], mid[1], mid[2], _clamp_byte(132 * fade))
            pixels[y][x] = col
    for i in range(6):
        px = round(cx + (_hash2(i, st, 1601) - 0.5) * 18.0)
        py = (gh - 6 - ((i * 13 + st * 9) % (gh - 12)))
        if 0 <= px < gw and 0 <= py < gh:
            pixels[py][px] = (core[0], core[1], core[2], _clamp_byte(236 * fade))
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_holy_cross(canvas, cache, theme="ivory", stage=0):
    """Crisp cathedral sun-cross flare with subtle diagonal rays."""
    st = max(0, min(3, int(stage)))
    key = ("ab_holy_cross", theme, st)
    if key in cache:
        return cache[key]
    gw, gh = 52, 52
    cx, cy = gw * 0.5, gh * 0.5
    dark, mid, hi, core = _pal(theme)
    fade = (0.86, 1.00, 0.78, 0.38)[st]
    lng = (14.0, 21.0, 23.0, 18.0)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    # Primary vertical & horizontal cross beams
    _stamp_px_line(pixels, gw, gh, (cx, cy - lng), (cx, cy + lng), mid, alpha=198 * fade, thickness=1.5)
    _stamp_px_line(pixels, gw, gh, (cx, cy - lng), (cx, cy + lng), core, alpha=250 * fade)
    _stamp_px_line(pixels, gw, gh, (cx - lng * 0.85, cy - 2), (cx + lng * 0.85, cy - 2), mid, alpha=198 * fade, thickness=1.5)
    _stamp_px_line(pixels, gw, gh, (cx - lng * 0.85, cy - 2), (cx + lng * 0.85, cy - 2), core, alpha=250 * fade)
    # 4 delicate diagonal sunburst needles
    dl = lng * 0.56
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        _stamp_px_line(pixels, gw, gh, (cx, cy - 2), (cx + sx * dl, cy - 2 + sy * dl), hi, alpha=184 * fade)
    _stamp_star_diamond(pixels, gw, gh, cx, cy - 2, 6.0, 6.0, core, hi, dark, alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_sword_drop(canvas, cache, theme="ivory", frame=0):
    """Crisp 16-bit broadsword plunging straight point-down."""
    fi = frame % 2
    key = ("ab_sword_drop", theme, fi)
    if key in cache:
        return cache[key]
    gw, gh = 24, 48
    cx = gw * 0.5
    dark, mid, hi, core = _pal(theme)
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    # Wake streak above pommel
    _stamp_px_line(pixels, gw, gh, (cx, 1), (cx, 10), hi, alpha=130 if fi == 0 else 174)
    # Pommel & grip (y=9..17)
    pixels[9][round(cx)] = (mid[0], mid[1], mid[2], 255)
    for y in range(10, 17):
        pixels[y][round(cx)] = (dark[0], dark[1], dark[2], 255)
    # Crossguard (y=17)
    for ox in range(-5, 6):
        pixels[17][round(cx) + ox] = (hi[0], hi[1], hi[2], 255) if abs(ox) < 4 else (dark[0], dark[1], dark[2], 255)
        pixels[18][round(cx) + ox] = (dark[0], dark[1], dark[2], 255)
    # Steel blade tapering cleanly to razor tip (y=19..43)
    for y in range(19, 44):
        hw = 2 if y < 37 else (1 if y < 42 else 0)
        for ox in range(-hw, hw + 1):
            ix = round(cx) + ox
            if ox == 0:
                col = (core[0], core[1], core[2], 255)
            elif ox < 0:
                col = (hi[0], hi[1], hi[2], 255)
            else:
                col = (mid[0], mid[1], mid[2], 255)
            pixels[y][ix] = col
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_sword_wheel(canvas, cache, stage=0):
    """Spinning 4-blade ring of gleaming silver-ivory pixel swords."""
    st = max(0, min(3, int(stage)))
    key = ("ab_sword_wheel", st)
    if key in cache:
        return cache[key]
    gw, gh = 60, 60
    cx, cy = gw * 0.5, gh * 0.5
    rot = st * (tau / 10.0)
    fade = (0.90, 1.00, 0.88, 0.42)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    # Faint circular motion blur hoop
    for deg in range(0, 360, 2):
        a = deg * tau / 360.0
        ix, iy = round(cx + cos(a) * 20.0), round(cy + sin(a) * 20.0)
        if 0 <= ix < gw and 0 <= iy < gh:
            pixels[iy][ix] = (176, 214, 248, _clamp_byte(144 * fade))
    for k in range(4):
        a = k * tau / 4.0 + rot
        p0 = (cx + cos(a) * 7.0, cy + sin(a) * 7.0)
        p1 = (cx + cos(a) * 26.0, cy + sin(a) * 26.0)
        _stamp_px_line(pixels, gw, gh, p0, p1, (118, 168, 224), alpha=208 * fade, thickness=1.5)
        _stamp_px_line(pixels, gw, gh, p0, p1, (255, 255, 255), alpha=250 * fade)
        # Tiny crossguard
        nx, ny = -sin(a), cos(a)
        gx, gy = cx + cos(a) * 11.0, cy + sin(a) * 11.0
        _stamp_px_line(pixels, gw, gh, (gx - nx * 4, gy - ny * 4), (gx + nx * 4, gy + ny * 4),
                       (238, 206, 128), alpha=244 * fade)
    _stamp_star_diamond(pixels, gw, gh, cx, cy, 4.2, 4.2, (255, 255, 255), (218, 240, 255), (92, 134, 206), alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_mirror_shard(canvas, cache, theme="ivory", stage=0):
    """Shimmering beveled crystal-steel diamond mirror pane."""
    st = max(0, min(2, int(stage)))
    key = ("ab_mirror", theme, st)
    if key in cache:
        return cache[key]
    gw, gh = 44, 52
    cx, cy = gw * 0.5, gh * 0.5
    dark, mid, hi, core = _pal(theme)
    fade = (0.78, 1.00, 0.44)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for y in range(gh):
        dy = abs(y - cy) / 20.0
        if dy > 1.0:
            continue
        hw = max(0.0, (1.0 - dy) * 13.0)
        for x in range(gw):
            dx = abs(x - cx)
            if dx > hw:
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            on_rim = dx >= hw - 1.2 or dy >= 0.90
            on_sheen = abs((y - cy) + (x - cx) * 1.4 - (st * 8 - 8)) < 2.2
            if on_rim:
                pixels[y][x] = (core[0], core[1], core[2], _clamp_byte(242 * fade))
            elif on_sheen:
                pixels[y][x] = (core[0], core[1], core[2], _clamp_byte(196 * fade))
            elif x < cx:
                pixels[y][x] = (hi[0], hi[1], hi[2], _clamp_byte((104 + bayer * 26) * fade))
            else:
                pixels[y][x] = (mid[0], mid[1], mid[2], _clamp_byte((86 + bayer * 24) * fade))
    _stamp_star_diamond(pixels, gw, gh, cx - 5, cy - 8, 3.6, 3.6, core, hi, dark, alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_oath_ribbon(canvas, cache, theme="gold", stage=0):
    """Ascending double-braided golden-ivory oath ribbon."""
    st = max(0, min(2, int(stage)))
    key = ("ab_ribbon", theme, st)
    if key in cache:
        return cache[key]
    gw, gh = 52, 64
    cx = gw * 0.5
    dark, mid, hi, core = _pal(theme)
    fade = (0.76, 1.00, 0.44)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for strand, col in ((0.0, core), (tau * 0.5, hi)):
        for y in range(6, gh - 4):
            v = (gh - 4 - y) / float(gh - 10)
            env = sin(v * tau * 0.5) ** 0.5
            ang = v * tau * 1.45 + strand + st * 0.8
            ix = round(cx + cos(ang) * (14.0 * (0.45 + 0.55 * env)))
            if 0 <= ix < gw:
                pixels[y][ix] = (col[0], col[1], col[2], _clamp_byte(236 * fade * env))
                if 0 <= ix + 1 < gw:
                    pixels[y][ix + 1] = (mid[0], mid[1], mid[2], _clamp_byte(174 * fade * env))
    _stamp_star_diamond(pixels, gw, gh, cx, 10.0, 4.4, 4.4, core, hi, dark, alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_iron_shield(canvas, cache, theme="amber", stage=0):
    """Retro riveted kite/bastion shield with embossed brass rim & cross boss."""
    st = max(0, min(2, int(stage)))
    key = ("ab_shield", theme, st)
    if key in cache:
        return cache[key]
    gw, gh = 48, 52
    cx, base_y = gw * 0.5, gh * 0.84
    dark, mid, hi, core = _pal(theme)
    fade = (0.80, 1.00, 0.50)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    h_tot = 34.0
    for y in range(int(base_y - h_tot), int(base_y) + 1):
        v = (base_y - y) / h_tot
        hw = (2.5 + 13.5 * ((v / 0.56) ** 0.82)) if v < 0.56 else 16.0
        lx, rx = int(cx - hw), int(cx + hw)
        for x in range(lx, rx + 1):
            if not (0 <= x < gw and 0 <= y < gh):
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            rim = (x <= lx + 1) or (x >= rx - 1) or (v > 0.91) or (v < 0.08)
            cross = (abs(x - cx) <= 1.2) or (abs(v - 0.62) <= 0.07)
            if rim:
                pixels[y][x] = (hi[0], hi[1], hi[2], _clamp_byte(246 * fade))
            elif cross:
                pixels[y][x] = (core[0], core[1], core[2], _clamp_byte(216 * fade))
            elif x < cx:
                pixels[y][x] = (mid[0], mid[1], mid[2], _clamp_byte((124 + bayer * 26) * fade))
            else:
                pixels[y][x] = (dark[0], dark[1], dark[2], _clamp_byte((114 + bayer * 24) * fade))
    _stamp_star_diamond(pixels, gw, gh, cx, base_y - h_tot * 0.62, 3.6, 3.6, core, hi, dark, alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_beacon_spark(canvas, cache, theme="amber", stage=0):
    """Stylized rising watch-tower signal flare / amber flame burst."""
    st = max(0, min(3, int(stage)))
    key = ("ab_beacon", theme, st)
    if key in cache:
        return cache[key]
    gw, gh = 52, 60
    cx, base_y = gw * 0.5, gh * 0.84
    dark, mid, hi, core = _pal(theme)
    fade = (0.86, 1.00, 0.78, 0.36)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for y in range(6, int(base_y) + 1):
        v = (base_y - y) / float(base_y - 6)
        bayer_y = _BAYER_4[y & 3]
        hw = (12.0 * (1.0 - v * 0.72)) * (0.85 + 0.25 * st * 0.5)
        for x in range(gw):
            dx = abs(x - cx)
            if dx > hw + 3:
                continue
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            flick = _vnoise(x * 0.26, y * 0.16 - st * 1.1, 1697)
            val = (1.0 - dx / max(1.0, hw)) * (0.55 + 0.68 * flick) * (1.0 - v * 0.35)
            if val + bayer * 0.2 < 0.24:
                continue
            if val > 0.68:
                pixels[y][x] = (core[0], core[1], core[2], _clamp_byte(242 * fade))
            elif val > 0.44:
                pixels[y][x] = (hi[0], hi[1], hi[2], _clamp_byte(218 * fade))
            else:
                pixels[y][x] = (mid[0], mid[1], mid[2], _clamp_byte(174 * fade))
    _stamp_star_diamond(pixels, gw, gh, cx, base_y - 16.0, 5.2, 7.2, core, hi, dark, alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


# ── Unbound retro steel, flint, stone & hearth pixel assets ──

def mini_flint_burst(canvas, cache, theme="ember", stage=0):
    """Jagged radial flint-spark starburst with flying hot cinders."""
    st = max(0, min(3, int(stage)))
    key = ("ab_flint", theme, st)
    if key in cache:
        return cache[key]
    gw, gh = 52, 52
    cx, cy = gw * 0.5, gh * 0.5
    dark, mid, hi, core = _pal(theme)
    fade = (0.94, 1.00, 0.72, 0.34)[st]
    reach = (10.0, 17.0, 22.0, 24.0)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for i in range(8):
        a = i * tau / 8.0 + st * 0.14 + (0.12 if i % 2 else 0.0)
        ln = reach * (1.0 if i % 2 == 0 else 0.68)
        _stamp_px_line(pixels, gw, gh, (cx, cy), (cx + cos(a) * ln, cy + sin(a) * ln), mid, alpha=196 * fade, thickness=1.5)
        _stamp_px_line(pixels, gw, gh, (cx, cy), (cx + cos(a) * ln * 0.85, cy + sin(a) * ln * 0.85), core, alpha=248 * fade)
        px, py = round(cx + cos(a) * (ln + 3.0)), round(cy + sin(a) * (ln + 3.0))
        if 0 <= px < gw and 0 <= py < gh:
            pixels[py][px] = (hi[0], hi[1], hi[2], _clamp_byte(236 * fade))
    _stamp_star_diamond(pixels, gw, gh, cx, cy, 6.2 - st * 0.9, 6.2 - st * 0.9, core, hi, dark, alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_stone_crack(canvas, cache, stage=0):
    """Jagged branching quarry floor fissure with flying rock chips."""
    st = max(0, min(3, int(stage)))
    key = ("ab_crack", st)
    if key in cache:
        return cache[key]
    gw, gh = 68, 40
    cy = gh * 0.56
    fade = (0.90, 1.00, 0.84, 0.42)[st]
    span = (0.48, 0.86, 1.00, 1.00)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    x0 = int(gw * (0.5 - 0.44 * span))
    x1 = int(gw * (0.5 + 0.44 * span))
    pts = [(float(x), cy + (_hash2(x // 5, 9, 1709) - 0.5) * 8.0) for x in range(x0, x1 + 1, 3)]
    for i in range(len(pts) - 1):
        _stamp_px_line(pixels, gw, gh, pts[i], pts[i + 1], (28, 20, 16), alpha=248 * fade, thickness=1.5)
        if st in (1, 2):
            _stamp_px_line(pixels, gw, gh, pts[i], pts[i + 1], (238, 178, 92), alpha=196 * fade)
        _stamp_px_line(pixels, gw, gh, (pts[i][0], pts[i][1] - 1.5), (pts[i + 1][0], pts[i + 1][1] - 1.5),
                       (164, 134, 102), alpha=190 * fade)
        if i % 4 == 0 and 0 < i < len(pts) - 1:
            side = -1.0 if (i // 4) % 2 == 0 else 1.0
            _stamp_px_line(pixels, gw, gh, pts[i], (pts[i][0] + side * 6.0, pts[i][1] + side * 9.0),
                           (36, 26, 20), alpha=232 * fade)
    for i in range(6):
        px = round(gw * 0.5 + (_hash2(i, st, 1721) - 0.5) * 44.0)
        py = round(cy - 6.0 - st * 4.0 - (i % 3) * 4.0)
        if 0 <= px < gw and 0 <= py < gh:
            pixels[py][px] = (176, 138, 98, _clamp_byte(236 * fade))
            if 0 <= px + 1 < gw:
                pixels[py][px + 1] = (86, 66, 52, _clamp_byte(236 * fade))
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_band_wrap(canvas, cache, theme="sage", stage=0):
    """Clean glowing hearth-herb / linen cross-plus with rising mint sparkles."""
    st = max(0, min(2, int(stage)))
    key = ("ab_band", theme, st)
    if key in cache:
        return cache[key]
    gw, gh = 48, 48
    cx, cy = gw * 0.5, gh * 0.52 - st * 3.0
    dark, mid, hi, core = _pal(theme)
    fade = (0.86, 1.00, 0.48)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    # Soft outer pixel cross
    for oy in range(-10, 11):
        for ox in range(-10, 11):
            if abs(ox) <= 3 or abs(oy) <= 3:
                ix, iy = round(cx + ox), round(cy + oy)
                if 0 <= ix < gw and 0 <= iy < gh:
                    if abs(ox) <= 1 or abs(oy) <= 1:
                        pixels[iy][ix] = (core[0], core[1], core[2], _clamp_byte(246 * fade))
                    elif abs(ox) == 3 or abs(oy) == 3:
                        pixels[iy][ix] = (dark[0], dark[1], dark[2], _clamp_byte(208 * fade))
                    else:
                        pixels[iy][ix] = (hi[0], hi[1], hi[2], _clamp_byte(226 * fade))
    for i in range(4):
        px = round(cx + (-12, 12, -8, 10)[i])
        py = round(cy + (-10, -8, 8, 6)[i] - st * 3.0)
        if 0 <= px < gw and 0 <= py < gh:
            pixels[py][px] = (core[0], core[1], core[2], _clamp_byte(228 * fade))
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_ember_wave(canvas, cache, stage=0):
    """Arching molten flame-crescent sweeping violently left across a foe."""
    st = max(0, min(3, int(stage)))
    key = ("ab_ember_wave", st)
    if key in cache:
        return cache[key]
    gw, gh = 68, 48
    cx, cy = gw * 0.56, gh * 0.50
    fade = (0.90, 1.00, 0.78, 0.36)[st]
    outer_r = (19.0, 24.0, 27.0, 29.0)[st]
    max_t = (9.0, 11.0, 8.0, 5.0)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for y in range(gh):
        dy = y - cy
        bayer_y = _BAYER_4[y & 3]
        for x in range(gw):
            dx = -(x - cx)
            r = sqrt(dx * dx + dy * dy)
            if r > outer_r + 2.0 or r < outer_r - max_t - 2.0:
                continue
            ang = atan2(dy, dx)
            if not (-1.25 <= ang <= 1.25):
                continue
            t = (ang + 1.25) / 2.50
            thick = max(1.5, max_t * (sin(t * tau * 0.5) ** 0.6))
            off = r - outer_r
            if off > 1.4 or off < -thick - 0.5:
                continue
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            n = _vnoise(x * 0.25, y * 0.25 + st * 0.8, 1747)
            dn = max(0.0, -off / max(1.0, thick))
            if off >= -1.0:
                col = (255, 248, 206, _clamp_byte(252 * fade))
            elif dn < 0.38 + bayer * 0.14:
                col = (255, 174, 64, _clamp_byte(236 * fade))
            elif dn < 0.76 and n > 0.25:
                col = (204, 66, 26, _clamp_byte(204 * fade))
            else:
                col = (84, 24, 16, _clamp_byte(154 * fade))
            pixels[y][x] = col
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_eye_focus(canvas, cache, theme="amber", stage=0):
    """Sharp horizontal stance-reading diamond eye reticle."""
    st = max(0, min(2, int(stage)))
    key = ("ab_eye", theme, st)
    if key in cache:
        return cache[key]
    gw, gh = 52, 36
    cx, cy = gw * 0.5, gh * 0.5
    dark, mid, hi, core = _pal(theme)
    fade = (0.86, 1.00, 0.44)[st]
    hw = (18.0, 21.0, 23.0)[st]
    hh = (9.0, 11.0, 7.0)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for x in range(int(cx - hw), int(cx + hw) + 1):
        u = (x - cx) / hw
        ey = hh * (1.0 - u * u)
        for sign in (-1.0, 1.0):
            iy = round(cy + sign * ey)
            if 0 <= x < gw and 0 <= iy < gh:
                pixels[iy][x] = (hi[0], hi[1], hi[2], _clamp_byte(242 * fade))
    # Horizontal crosshair ticks
    _stamp_px_line(pixels, gw, gh, (cx - hw - 3, cy), (cx - hw + 5, cy), core, alpha=236 * fade)
    _stamp_px_line(pixels, gw, gh, (cx + hw - 5, cy), (cx + hw + 3, cy), core, alpha=236 * fade)
    _stamp_star_diamond(pixels, gw, gh, cx, cy, 4.6, 5.2, core, hi, dark, alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_dust_brace(canvas, cache, theme="ivory", stage=0):
    """Grounded stone-dust ridge & brass brace brackets hugging an ally's stance."""
    st = max(0, min(2, int(stage)))
    key = ("ab_brace", theme, st)
    if key in cache:
        return cache[key]
    gw, gh = 64, 40
    cx, base_y = gw * 0.5, gh * 0.80
    dark, mid, hi, core = _pal(theme)
    fade = (0.82, 1.00, 0.44)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    # Low beveled earth/brass base line + twin inward vertical corner brackets
    _stamp_px_line(pixels, gw, gh, (10, base_y), (54, base_y), hi, alpha=238 * fade, thickness=1.4)
    _stamp_px_line(pixels, gw, gh, (10, base_y + 2), (54, base_y + 2), dark, alpha=196 * fade)
    for bx in (10, 54):
        _stamp_px_line(pixels, gw, gh, (bx, base_y - 16), (bx, base_y), hi, alpha=224 * fade, thickness=1.3)
        _stamp_star_diamond(pixels, gw, gh, bx, base_y, 2.8, 2.8, core, hi, dark, alpha=fade)
    # Subtle rising dust puffs along the brace
    for y in range(int(base_y - 12), int(base_y)):
        bayer_y = _BAYER_4[y & 3]
        for x in range(14, 50):
            if _vnoise(x * 0.22, y * 0.25 + st * 0.6, 1783) + ((bayer_y[x & 3] + 0.5) / 16.0 - 0.5) * 0.24 > 0.68:
                pixels[y][x] = (mid[0], mid[1], mid[2], _clamp_byte(118 * fade))
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


# ── Elemental & legacy lesson retro pixel assets ──

def mini_ice_spike(canvas, cache, theme="frost", stage=0):
    """Faceted glacial frost crystal spire erupting upward with snowflake glints."""
    st = max(0, min(3, int(stage)))
    key = ("ab_ice", theme, st)
    if key in cache:
        return cache[key]
    gw, gh = 48, 56
    cx, base_y = gw * 0.5, gh * 0.88
    dark, mid, hi, core = _pal(theme)
    fade = (0.86, 1.00, 0.78, 0.36)[st]
    h_tot = (26.0, 42.0, 44.0, 38.0)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    # Primary central spire + 2 angled side crystal shards
    for ox, sc_h, sc_w in ((-10.0, 0.62, 0.68), (10.0, 0.56, 0.65), (0.0, 1.0, 1.0)):
        sh = h_tot * sc_h
        sw = 9.0 * sc_w
        for y in range(int(base_y - sh), int(base_y) + 1):
            v = (base_y - y) / max(1.0, sh)
            hw = sw * (1.0 - v ** 0.92)
            for x in range(int(cx + ox - hw), int(cx + ox + hw) + 1):
                if not (0 <= x < gw and 0 <= y < gh):
                    continue
                if x < cx + ox - 0.5:
                    col = (core[0], core[1], core[2], _clamp_byte(242 * fade)) if abs(x - (cx + ox - hw)) < 1.3 else (hi[0], hi[1], hi[2], _clamp_byte(224 * fade))
                else:
                    col = (mid[0], mid[1], mid[2], _clamp_byte(212 * fade)) if x < cx + ox + hw - 1.2 else (dark[0], dark[1], dark[2], _clamp_byte(224 * fade))
                pixels[y][x] = col
    for i in range(4):
        px = round(cx + (-14, 14, -6, 9)[i])
        py = round(base_y - h_tot + (-2, 4, 14, 18)[i] - st * 2)
        if 0 <= px < gw and 0 <= py < gh:
            _stamp_star_diamond(pixels, gw, gh, px, py, 2.8, 2.8, core, hi, dark, alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_gale_blade(canvas, cache, theme="gale", stage=0):
    """Swirling diagonal wind-shear gust ribbon tearing sharply left."""
    st = max(0, min(3, int(stage)))
    key = ("ab_gale", theme, st)
    if key in cache:
        return cache[key]
    gw, gh = 68, 44
    dark, mid, hi, core = _pal(theme)
    fade = (0.86, 1.00, 0.72, 0.34)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for ri, y_off in enumerate((12.0, 22.0, 32.0)):
        pts = [(6.0 + 56.0 * (i / 35.0), y_off + sin(i * 0.25 + st * 0.9 + ri * 1.4) * 4.5) for i in range(36)]
        for i in range(len(pts) - 1):
            t = i / 34.0
            env = sin(t * tau * 0.5)
            if env < 0.15:
                continue
            _stamp_px_line(pixels, gw, gh, pts[i], pts[i + 1], mid, alpha=168 * fade * env, thickness=1.4)
            _stamp_px_line(pixels, gw, gh, pts[i], pts[i + 1], core if ri == 1 else hi, alpha=232 * fade * env)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_fox_wisp(canvas, cache, theme="ember", frame=0):
    """Sinuous spectral fox-fire / votive flame orb with wispy curling tail."""
    fi = frame % 2
    key = ("ab_wisp", theme, fi)
    if key in cache:
        return cache[key]
    gw, gh = 48, 48
    cx, cy = gw * 0.5, gh * 0.58
    dark, mid, hi, core = _pal(theme)
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for y in range(6, gh - 4):
        v = (gh - 4 - y) / float(gh - 10)  # 0 bottom -> 1 flame tip
        sway = sin(v * tau * 0.85 + fi * 1.8) * (4.0 * v)
        hw = 10.5 * sin(min(1.0, v * 1.15) * tau * 0.5) * (1.0 - v * 0.45)
        bayer_y = _BAYER_4[y & 3]
        for x in range(gw):
            dx = abs(x - (cx + sway))
            if dx > hw + 2:
                continue
            bayer = (bayer_y[x & 3] + 0.5) / 16.0 - 0.5
            d = dx / max(1.0, hw)
            if d < 0.36 and v < 0.65:
                pixels[y][x] = (core[0], core[1], core[2], 252)
            elif d < 0.72 + bayer * 0.14:
                pixels[y][x] = (hi[0], hi[1], hi[2], 232)
            elif d < 1.04:
                pixels[y][x] = (mid[0], mid[1], mid[2], 188)
    _stamp_star_diamond(pixels, gw, gh, cx, cy, 4.6, 4.6, core, hi, dark, alpha=0.95)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_boulder_rise(canvas, cache, stage=0):
    """Jagged erupting granite boulder spire blasting out of cracked earth."""
    st = max(0, min(3, int(stage)))
    key = ("ab_boulder", st)
    if key in cache:
        return cache[key]
    gw, gh = 56, 52
    cx, base_y = gw * 0.5, gh * 0.86
    fade = (0.90, 1.00, 0.82, 0.40)[st]
    h_tot = (22.0, 36.0, 38.0, 30.0)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for y in range(int(base_y - h_tot), int(base_y) + 1):
        v = (base_y - y) / max(1.0, h_tot)
        hw = 17.0 * (1.0 - v * 0.62) + (_hash2(y // 3, 7, 1811) - 0.5) * 4.0
        for x in range(int(cx - hw), int(cx + hw) + 1):
            if not (0 <= x < gw and 0 <= y < gh):
                continue
            bayer = (_BAYER_4[y & 3][x & 3] + 0.5) / 16.0 - 0.5
            rim = (x <= cx - hw + 1.2) or (x >= cx + hw - 1.2) or (v > 0.92)
            if rim:
                pixels[y][x] = (38, 28, 22, _clamp_byte(244 * fade))
            elif x < cx - 1:
                pixels[y][x] = (174, 138, 102, _clamp_byte((232 + bayer * 24) * fade))
            else:
                pixels[y][x] = (96, 72, 56, _clamp_byte((228 + bayer * 24) * fade))
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo


def mini_astral_wave(canvas, cache, theme="star", stage=0):
    """Undulating starlit crescent wave burst for Seer's high-tier cosmic spells."""
    st = max(0, min(3, int(stage)))
    key = ("ab_astral_wave", theme, st)
    if key in cache:
        return cache[key]
    gw, gh = 68, 52
    cx, cy = gw * 0.5, gh * 0.52
    dark, mid, hi, core = _pal(theme)
    fade = (0.86, 1.00, 0.78, 0.36)[st]
    r_base = (12.0, 19.0, 25.0, 29.0)[st]
    pixels = [[(0, 0, 0, 0)] * gw for _ in range(gh)]
    for deg in range(0, 360, 2):
        a = deg * tau / 360.0
        for rr, col, al in ((r_base, core, 244), (r_base - 2.0, hi, 212), (r_base + 2.0, mid, 168)):
            ix = round(cx + cos(a) * rr * 1.15)
            iy = round(cy + sin(a) * rr * 0.76)
            if 0 <= ix < gw and 0 <= iy < gh:
                pixels[iy][ix] = (col[0], col[1], col[2], _clamp_byte(al * fade))
    for k in range(6):
        a = k * tau / 6.0 + st * 0.35
        _stamp_star_diamond(pixels, gw, gh, cx + cos(a) * r_base * 1.15, cy + sin(a) * r_base * 0.76,
                            3.0, 3.0, core, hi, dark, alpha=fade)
    _stamp_star_diamond(pixels, gw, gh, cx, cy, 5.2 - st * 0.6, 5.2 - st * 0.6, core, hi, dark, alpha=fade)
    photo = _make_photo(canvas, gw, gh, pixels, scale=2)
    cache[key] = photo
    return photo
