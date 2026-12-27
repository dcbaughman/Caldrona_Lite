"""Prepare Keepers' Tomb (Servants of the Buried Sun + The Pallbearer) battle assets.

Sources (saved in conversation artifacts):
  - cinder_scarab_sprite_v2_1798319433895.jpg  (#FF00FF chroma key)
  - votive_sprite_1798319400003.jpg            (#FF00FF chroma key)
  - gravehand_sprite_1798319410091.jpg         (#FF00FF chroma key)
  - sepulcher_hound_sprite_1798319400675.jpg   (#FF00FF chroma key)
  - media_1798319342170_c5f4bb93.jpg           (right column: 1:1 matching Pallbearer Closed & Open)
  - keepers_tomb_battle_backdrop_1798319404561.jpg  (cropped to 960x320, pulsing solar seams)

Outputs into assets/battle/ (native pixels, shown at 2x in battle):
  - cinder-scarab.png, cinder-scarab-stride.png
  - votive.png, votive-stride.png
  - gravehand.png, gravehand-stride.png
  - sepulcher-hound.png, sepulcher-hound-stride.png
  - pallbearer.png, pallbearer-breath.png, pallbearer-open.png, pallbearer-flare.png
  - tomb-glow-0.png, tomb-glow-1.png, tomb-glow-2.png

Run with: .venv-py312\\Scripts\\python.exe prepare_tomb_foes.py
"""
from collections import deque
from pathlib import Path
import sys

import pygame

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "assets" / "battle"
ART = Path(r"C:\Users\dcbau\.gemini\antigravity\brain\71768b53-ec38-4c96-ad98-f46d9c4dafb7")
UPLOAD = ART / ".user_uploaded"
INK = (14, 13, 18, 255)


def is_magenta(r, g, b):
    return r >= 120 and b >= 120 and g < min(r, b) - 42


def is_magenta_fringe(r, g, b):
    return r >= 90 and b >= 90 and g < min(r, b) - 18


def chroma_key_magenta(surf):
    """Remove #FF00FF background (including interior pillar gaps) and kill purple edge bleed."""
    w, h = surf.get_size()
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    out.fill((0, 0, 0, 0))
    px = pygame.PixelArray(surf)
    alpha_mask = [[False] * w for _ in range(h)]
    raw = [[(0, 0, 0)] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            c = surf.unmap_rgb(px[x, y])
            raw[y][x] = (c.r, c.g, c.b)
            if not is_magenta(c.r, c.g, c.b):
                alpha_mask[y][x] = True
    del px
    # Strip 1-2px magenta JPEG fringe adjacent to transparency
    for _ in range(2):
        to_kill = []
        for y in range(h):
            for x in range(w):
                if not alpha_mask[y][x]:
                    continue
                r, g, b = raw[y][x]
                if not is_magenta_fringe(r, g, b):
                    continue
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if not (0 <= nx < w and 0 <= ny < h) or not alpha_mask[ny][nx]:
                        to_kill.append((x, y))
                        break
        for x, y in to_kill:
            alpha_mask[y][x] = False
    # Write opaque pixels, despilling subtle magenta bounce on dark outline pixels
    for y in range(h):
        for x in range(w):
            if not alpha_mask[y][x]:
                continue
            r, g, b = raw[y][x]
            if r > g + 16 and b > g + 16:
                m = min(r, b)
                r = min(r, g + 12)
                b = min(b, g + 12)
                if m < 95:
                    r, g, b = 18, 15, 20
            out.set_at((x, y), (r, g, b, 255))
    return out


def flood_key_dark(surf, rect, thresh=20):
    """Exterior flood-fill dark background removal inside rect (keeps dark interior cavity opaque!)."""
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0
    crop = pygame.Surface((w, h), pygame.SRCALPHA)
    crop.blit(surf, (0, 0), pygame.Rect(x0, y0, w, h))
    # Identify background pixels reachable from border
    bg = [[False] * w for _ in range(h)]
    q = deque()

    def is_bg_col(x, y):
        c = crop.get_at((x, y))
        return c.r <= thresh and c.g <= thresh and c.b <= thresh + 10

    for x in range(w):
        for y in (0, h - 1):
            if is_bg_col(x, y) and not bg[y][x]:
                bg[y][x] = True
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg_col(x, y) and not bg[y][x]:
                bg[y][x] = True
                q.append((x, y))
    while q:
        x, y = q.popleft()
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and not bg[ny][nx] and is_bg_col(nx, ny):
                bg[ny][nx] = True
                q.append((nx, ny))
    # Clear exterior background & any tiny enclosed pure-black gaps between legs/hands (only outside torso)
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(h):
        for x in range(w):
            if not bg[y][x]:
                c = crop.get_at((x, y))
                out.set_at((x, y), (c.r, c.g, c.b, 255))
    return out


def clear_enclosed_bg_under_feet(surf, y_start_frac=0.68, thresh=20):
    """Also clear dark gaps strictly between the four Ionic sarcophagus legs (never the split solar cavity!)."""
    w, h = surf.get_size()
    for y in range(int(h * y_start_frac), h):
        for x in range(w):
            c = surf.get_at((x, y))
            if c.a > 0 and c.r <= thresh and c.g <= thresh and c.b <= thresh + 8:
                surf.set_at((x, y), (0, 0, 0, 0))
    return surf


def tight_bbox(surf, min_alpha=128):
    w, h = surf.get_size()
    x0, y0, x1, y1 = w, h, -1, -1
    for y in range(h):
        for x in range(w):
            if surf.get_at((x, y)).a >= min_alpha:
                if x < x0:
                    x0 = x
                if x > x1:
                    x1 = x
                if y < y0:
                    y0 = y
                if y > y1:
                    y1 = y
    return (x0, y0, x1 + 1, y1 + 1) if x1 >= 0 else (0, 0, w, h)


def quantize_color(r, g, b):
    """Snap subtly noisy JPEG tones into crisp 16-bit palette steps."""
    step = 12
    return (
        min(255, int(round(r / step) * step)),
        min(255, int(round(g / step) * step)),
        min(255, int(round(b / step) * step)),
    )


def crisp_fit(surf, box_w, box_h, canvas_w=None, canvas_h=None, bottom_pad=0, add_ink=True):
    """Box-center-sample down to crisp native pixel dimensions with binary alpha & dark ink contour."""
    x0, y0, x1, y1 = tight_bbox(surf)
    sw, sh = x1 - x0, y1 - y0
    scale = min(box_w / sw, box_h / sh)
    tw, th = max(1, int(round(sw * scale))), max(1, int(round(sh * scale)))
    cw, ch = canvas_w or tw, canvas_h or th
    out = pygame.Surface((cw, ch), pygame.SRCALPHA)
    out.fill((0, 0, 0, 0))
    ox = (cw - tw) // 2
    oy = ch - bottom_pad - th if bottom_pad is not None else (ch - th) // 2

    # Stratified nearest-majority sample per destination pixel preserves crisp dark ink outlines & solar gems!
    for dy in range(th):
        sy0 = y0 + (dy * sh) / th
        sy1 = y0 + ((dy + 1) * sh) / th
        for dx in range(tw):
            sx0 = x0 + (dx * sw) / tw
            sx1 = x0 + ((dx + 1) * sw) / tw
            opaque = []
            darks = []
            sparks = []
            total = 0
            for gy in (0.25, 0.5, 0.75):
                sy = min(y1 - 1, max(y0, int(sy0 + (sy1 - sy0) * gy)))
                for gx in (0.25, 0.5, 0.75):
                    sx = min(x1 - 1, max(x0, int(sx0 + (sx1 - sx0) * gx)))
                    c = surf.get_at((sx, sy))
                    total += 1
                    if c.a >= 128:
                        rgb = (c.r, c.g, c.b)
                        opaque.append(rgb)
                        if c.r + c.g + c.b < 96:
                            darks.append(rgb)
                        elif c.r > 205 and c.g > 110 and c.b < 140:
                            sparks.append(rgb)
            if len(opaque) < total * 0.42:
                continue
            # Keep glowing orange diamond cores & crisp internal ink lines from washing out!
            if len(sparks) >= 2 and len(sparks) >= len(opaque) * 0.35:
                chosen = max(sparks, key=lambda p: p[0] + p[1])
            elif len(darks) >= len(opaque) * 0.55:
                chosen = min(darks, key=lambda p: p[0] + p[1] + p[2])
            else:
                # Center-biased sample inside opaque pixels for sharp hand-placed look
                rs = sorted(p[0] for p in opaque)
                gs = sorted(p[1] for p in opaque)
                bs = sorted(p[2] for p in opaque)
                mid = len(opaque) // 2
                chosen = (rs[mid], gs[mid], bs[mid])
            r, g, b = quantize_color(*chosen)
            out.set_at((ox + dx, oy + dy), (r, g, b, 255))

    if add_ink:
        ink_pts = []
        for y in range(ch):
            for x in range(cw):
                if out.get_at((x, y)).a > 0:
                    continue
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < cw and 0 <= ny < ch and out.get_at((nx, ny)).a > 0:
                        ink_pts.append((x, y))
                        break
        for x, y in ink_pts:
            out.set_at((x, y), INK)
    return out


def is_solar_core(r, g, b):
    return r >= 185 and g >= 85 and b <= 135 and (r - b) >= 85


def solar_shift(surf, boost=0.0, dy_body=0, dx_body=0, core_dy=0, extra_embers=()):
    """Create a crisp animation frame by shifting body pixels and pulsing solar core brightness."""
    w, h = surf.get_size()
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    out.fill((0, 0, 0, 0))
    for y in range(h):
        for x in range(w):
            c = surf.get_at((x, y))
            if c.a == 0:
                continue
            r, g, b = c.r, c.g, c.b
            if is_solar_core(r, g, b) and boost != 0.0:
                r = max(0, min(255, int(r + (255 - r) * boost if boost > 0 else r * (1.0 + boost * 0.45))))
                g = max(0, min(255, int(g + (246 - g) * boost * 0.85 if boost > 0 else g * (1.0 + boost * 0.55))))
                b = max(0, min(255, int(b + (180 - b) * boost * 0.65 if boost > 0 else b * (1.0 + boost * 0.60))))
                tx, ty = x + dx_body, y + dy_body + core_dy
            else:
                tx, ty = x + dx_body, y + dy_body
            if 0 <= tx < w and 0 <= ty < h:
                out.set_at((tx, ty), (r, g, b, 255))
    for ex, ey, col in extra_embers:
        if 0 <= ex < w and 0 <= ey < h and out.get_at((ex, ey)).a == 0:
            out.set_at((ex, ey), (*col, 255))
    return out


def make_atlas(frames):
    w, h = frames[0].get_size()
    atlas = pygame.Surface((w * len(frames), h), pygame.SRCALPHA)
    atlas.fill((0, 0, 0, 0))
    for i, fr in enumerate(frames):
        atlas.blit(fr, (i * w, 0))
    return atlas


def save_png(surf, name):
    path = OUT / name
    pygame.image.save(surf, str(path))
    print(f"Saved {name:28s} {surf.get_width():4d}x{surf.get_height():<4d}")


def build_votive():
    src = pygame.image.load(str(ART / "votive_sprite_1798319400003.jpg"))
    keyed = chroma_key_magenta(src)
    # Fit into 42x62 canvas, keeping crisp chain top & floating gold tassel bottom
    base = crisp_fit(keyed, 38, 58, 42, 62, bottom_pad=2, add_ink=True)
    # Seal the very top chain ring neatly inside the canvas if flat-clipped at top edge
    cx = 21
    for x in range(18, 25):
        if base.get_at((x, 2)).a > 0:
            base.set_at((x, 1), INK)
    save_png(base, "votive.png")
    f1 = solar_shift(base, boost=0.45, dy_body=-1, extra_embers=((9, 22, (255, 198, 72)), (33, 29, (255, 152, 42))))
    f2 = solar_shift(base, boost=-0.32, dy_body=0, extra_embers=((8, 30, (255, 138, 36)), (34, 21, (255, 220, 108))))
    f3 = solar_shift(base, boost=0.72, dy_body=1, extra_embers=((11, 18, (255, 232, 128)), (32, 34, (255, 168, 52))))
    save_png(make_atlas((f1, f2, f3)), "votive-stride.png")


def build_scarab():
    src = pygame.image.load(str(ART / "cinder_scarab_sprite_v2_1798319433895.jpg"))
    keyed = chroma_key_magenta(src)
    base = crisp_fit(keyed, 56, 40, 60, 44, bottom_pad=1, add_ink=True)
    save_png(base, "cinder-scarab.png")
    f1 = solar_shift(base, boost=0.45, dy_body=0, extra_embers=((31, 8, (255, 216, 84)),))
    f2 = solar_shift(base, boost=0.80, dy_body=-1, dx_body=1, extra_embers=((30, 5, (255, 240, 152)), (35, 9, (255, 168, 42))))
    f3 = solar_shift(base, boost=-0.28, dy_body=0, dx_body=-1)
    save_png(make_atlas((f1, f2, f3)), "cinder-scarab-stride.png")


def build_gravehand():
    src = pygame.image.load(str(ART / "gravehand_sprite_1798319410091.jpg"))
    keyed = chroma_key_magenta(src)
    base = crisp_fit(keyed, 50, 46, 54, 50, bottom_pad=1, add_ink=True)
    save_png(base, "gravehand.png")
    f1 = solar_shift(base, boost=0.48, dy_body=-1)
    f2 = solar_shift(base, boost=0.82, dy_body=-2, dx_body=1, extra_embers=((28, 17, (255, 232, 128)),))
    f3 = solar_shift(base, boost=-0.30, dy_body=0, dx_body=1)
    save_png(make_atlas((f1, f2, f3)), "gravehand-stride.png")


def build_hound():
    src = pygame.image.load(str(ART / "sepulcher_hound_sprite_1798319400675.jpg"))
    keyed = chroma_key_magenta(src)
    base = crisp_fit(keyed, 70, 46, 74, 50, bottom_pad=1, add_ink=True)
    save_png(base, "sepulcher-hound.png")
    f1 = solar_shift(base, boost=0.45, dy_body=0, dx_body=1)
    f2 = solar_shift(base, boost=0.82, dy_body=-1, dx_body=1, extra_embers=((41, 14, (255, 236, 132)),))
    f3 = solar_shift(base, boost=-0.32, dy_body=0, dx_body=-1)
    save_png(make_atlas((f1, f2, f3)), "sepulcher-hound-stride.png")


def harmonize_retro(surf):
    """Match Caldrona's moody 16-bit palette: warm plum-slate ink (no pure black), ~20% desat & cool tomb ambient."""
    w, h = surf.get_size()
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    out.fill((0, 0, 0, 0))
    for y in range(h):
        for x in range(w):
            c = surf.get_at((x, y))
            if c.a < 128:
                continue
            r, g, b = c.r, c.g, c.b
            is_core = r >= 185 and g >= 85 and b <= 135 and (r - b) >= 85
            lum = (r + g + b) / 3.0
            if lum < 28:
                # Warm dark plum-slate outline matching spider/shalehorn (never dead #000 sticker ink)
                r, g, b = 22, 17, 26
            elif not is_core:
                # Subtle desaturation + cool tomb slate ambient wash + tame blinding whites
                r = int(r * 0.78 + lum * 0.14 + 14 * 0.08)
                g = int(g * 0.78 + lum * 0.14 + 20 * 0.08)
                b = int(b * 0.80 + lum * 0.13 + 30 * 0.07)
                if r > 224 and g > 214 and b > 198:
                    r, g, b = min(r, 218), min(g, 208), min(b, 190)
                # Snap slightly to cohesive retro steps
                r = max(0, min(255, int(round(r / 12) * 12)))
                g = max(0, min(255, int(round(g / 12) * 12)))
                b = max(0, min(255, int(round(b / 12) * 12)))
            else:
                # Keep solar diamond core warm & legible inside the dim hall
                r = max(0, min(255, int(round(r / 12) * 12)))
                g = max(0, min(255, int(round(g / 12) * 12)))
                b = max(0, min(255, int(round(b / 12) * 12)))
            out.set_at((x, y), (r, g, b, 255))
    return out


def build_pallbearer():
    """Extract 1:1 matching Closed & Split poses from Sheet 2's flat-black right panels, harmonized to Caldrona!"""
    sheet = pygame.image.load(str(UPLOAD / "media_1798319342170_c5f4bb93.jpg"))
    closed_raw = flood_key_dark(sheet, (1260, 46, 1632, 462), thresh=22)
    open_raw = flood_key_dark(sheet, (1260, 486, 1632, 902), thresh=22)
    clear_enclosed_bg_under_feet(closed_raw, y_start_frac=0.72, thresh=22)
    clear_enclosed_bg_under_feet(open_raw, y_start_frac=0.72, thresh=22)

    cb = tight_bbox(closed_raw)
    ob = tight_bbox(open_raw)
    # Tighter 116x94 boss canvas (matches Sumpmaw 134x94 proportions cleanly!)
    common_scale = min(110 / (ob[2] - ob[0]), 88 / (ob[3] - ob[1]))
    cw_c = int(round((cb[2] - cb[0]) * common_scale))
    ch_c = int(round((cb[3] - cb[1]) * common_scale))
    cw_o = int(round((ob[2] - ob[0]) * common_scale))
    ch_o = int(round((ob[3] - ob[1]) * common_scale))

    closed = harmonize_retro(crisp_fit(closed_raw, cw_c, ch_c, 116, 94, bottom_pad=2, add_ink=False))
    opened = harmonize_retro(crisp_fit(open_raw, cw_o, ch_o, 116, 94, bottom_pad=2, add_ink=False))
    flare = solar_shift(opened, boost=1.0, dy_body=-1, extra_embers=(
        (57, 20, (255, 248, 212)), (58, 20, (255, 236, 168)),
        (57, 28, (255, 246, 204)), (58, 34, (255, 228, 140)),
        (57, 50, (255, 224, 128)), (58, 54, (240, 178, 62)),
        (14, 24, (248, 216, 112)), (102, 24, (248, 216, 112)),
    ))
    for yy in range(30, 52):
        for xx in range(48, 68):
            c = flare.get_at((xx, yy))
            if c.a > 0 and is_solar_core(c.r, c.g, c.b):
                flare.set_at((xx, yy), (255, min(255, c.g + 50), min(255, c.b + 110), 255))
    b1 = solar_shift(closed, boost=0.35, dy_body=-1)
    b2 = solar_shift(closed, boost=0.70, dy_body=-1, extra_embers=(
        (58, 28, (248, 184, 56)), (58, 36, (255, 218, 92)), (58, 44, (238, 152, 36)),
    ))
    b3 = solar_shift(closed, boost=-0.25, dy_body=0)

    save_png(closed, "pallbearer.png")
    save_png(make_atlas((b1, b2, b3)), "pallbearer-breath.png")
    save_png(opened, "pallbearer-open.png")
    save_png(flare, "pallbearer-flare.png")


def build_backdrop():
    """Rebuild tomb-glow-0..2.png with exact waterway/depths battle perspective:
    top y=0..126 = Buried Sun colonnade & sunburst arch; bottom y=126..320 = wide open flagstone floor!
    """
    from math import sin
    src = pygame.image.load(str(ART / "keepers_tomb_battle_backdrop_1798319404561.jpg"))
    sw, sh = src.get_size()
    target_w, target_h = 960, 320
    horizon_y = 126

    # Crop upper temple wall + full glowing sunburst arch + dark colonnade (NO low foreground crags!)
    wall_crop = pygame.Surface((sw, int(sh * 0.62)))
    wall_crop.blit(src, (0, 0), pygame.Rect(0, int(sh * 0.02), sw, int(sh * 0.62)))
    wall = pygame.transform.scale(wall_crop, (target_w, horizon_y))

    # Build wide, clean, perspective-receding blue-slate flagstone floor across y=126..320
    # (Matches waterway-glow & depths-cavern so BOTH enemies AND party stand 100% flat & grounded!)
    def _hash2(ix, iy):
        n = (ix * 374761393 + iy * 668265263) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFF) / 255.0

    # Precompute clean base pixels
    base = pygame.Surface((target_w, target_h))
    base.blit(wall, (0, 0))
    # Subtle dark grounding curb across y=124..128 separating wall & floor
    pygame.draw.rect(base, (16, 20, 28), (0, horizon_y - 2, target_w, 5))
    pygame.draw.line(base, (58, 76, 86), (0, horizon_y + 2), (target_w, horizon_y + 2), 1)

    bayer4 = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
    # Subtle, jagged branching stone-joint ember fissures (no wiggly orange sine worms!)
    fissure_hot = set()
    fissure_rim = set()

    def _carve_crack(x0, y0, dx_bias, steps, step_len, seed, width=1):
        cx, cy = float(x0), float(y0)
        for s in range(steps):
            j = (_hash2(s, seed) - 0.5) * 18.0 + dx_bias
            nx = max(20.0, min(target_w - 20.0, cx + j))
            ny = min(target_h - 4.0, cy + step_len)
            sub = max(1, int(max(abs(nx - cx), abs(ny - cy)) / 2))
            for k in range(sub + 1):
                t = k / sub
                px = int(round((cx + (nx - cx) * t) / 2)) * 2
                py = int(round((cy + (ny - cy) * t) / 2)) * 2
                if horizon_y + 2 <= py < target_h:
                    fade = 1.0 - (s / max(1, steps)) * 0.45
                    if fade > 0.3:
                        for ox in range(-width + 1, width):
                            fissure_hot.add((px + ox * 2, py))
                        fissure_rim.add((px - 2, py))
                        fissure_rim.add((px + 2, py))
                        fissure_rim.add((px, py - 2))
                        fissure_rim.add((px, py + 2))
            cx, cy = nx, ny

    # One broken central molten seam down from the sunburst doorway + 2 short side floor fractures
    _carve_crack(480, horizon_y + 3, 0.0, 14, 10, 17, width=1)
    _carve_crack(478, horizon_y + 44, -22.0, 6, 8, 29, width=1)
    _carve_crack(484, horizon_y + 82, 24.0, 5, 7, 43, width=1)
    _carve_crack(186, horizon_y + 36, -16.0, 7, 6, 61, width=1)
    _carve_crack(794, horizon_y + 52, 18.0, 6, 7, 79, width=1)

    # 2x2 pixel clusters so floor reads crisp & unified with Retri/Temur 32x32 retro art!
    for y in range(horizon_y + 2, target_h, 2):
        v = (y - horizon_y) / max(1, target_h - horizon_y)
        row_depth = int((v ** 0.62) * 9.0)
        in_row_seam = abs(((v ** 0.62) * 9.0) % 1.0) < 0.068
        tile_w_persp = 44.0 + 106.0 * v
        by = bayer4[(y // 2) & 3]
        for x in range(0, target_w, 2):
            u = (x - 480.0) / tile_w_persp
            if row_depth % 2 == 1:
                u += 0.5
            col_idx = int(u) if u >= 0 else int(u) - 1
            in_col_seam = abs(u - round(u)) < 0.048
            seam = in_row_seam or in_col_seam
            bv = (by[(x // 2) & 3] + 0.5) / 16.0 - 0.5
            tile_var = (_hash2(col_idx, row_depth) - 0.5) * 14.0
            mottle = (_hash2(x // 10, y // 6) - 0.5) * 8.0
            vignette = 1.0 - min(0.45, ((x - 480.0) / 560.0) ** 2 * 0.48)
            sun_glow = max(0.0, 1.0 - abs(x - 480.0) / (190.0 + v * 200.0)) * (1.0 - v * 0.35) * 0.34
            if seam:
                # Occasional faint ember glow trapped deep in floor joints near the center doorway!
                if abs(x - 480) < 160 and v < 0.55 and _hash2(x // 6, y // 6) > 0.72:
                    r, g, b = 128, 62, 22
                else:
                    r, g, b = 16, 22, 30
            else:
                base_r = (36 + 18 * v + tile_var + mottle) * vignette + 52 * sun_glow + bv * 5
                base_g = (52 + 22 * v + tile_var * 1.1 + mottle) * vignette + 28 * sun_glow + bv * 5
                base_b = (68 + 22 * v + tile_var * 1.1 + mottle) * vignette + 8 * sun_glow + bv * 5
                r = max(16, min(255, int(round(base_r / 6) * 6)))
                g = max(22, min(255, int(round(base_g / 6) * 6)))
                b = max(28, min(255, int(round(base_b / 6) * 6)))
            if (x, y) in fissure_hot:
                r, g, b = 216, 108, 28
            elif (x, y) in fissure_rim and not seam:
                r = min(255, r + 26)
                g = min(255, g + 12)
            pygame.draw.rect(base, (r, g, b), (x, y, 2, 2))

    # Faint side base trim where outer pillars anchor cleanly at the far left & right margins (never blocking units!)
    for px0 in (0, target_w - 64):
        pygame.draw.rect(base, (26, 46, 54), (px0, horizon_y - 2, 64, 18))
        pygame.draw.rect(base, (158, 118, 42), (px0, horizon_y + 10, 64, 4))
        pygame.draw.rect(base, (16, 22, 30), (px0, horizon_y + 14, 64, 4))

    # Pulse ONLY the orange-amber solar fissures & sunburst archway across frames 0..2
    pulses = (0.86, 1.04, 1.24)
    for idx, mul in enumerate(pulses):
        frame = base.copy()
        px = pygame.PixelArray(frame)
        for y in range(target_h):
            for x in range(target_w):
                c = frame.unmap_rgb(px[x, y])
                r, g, b = c.r, c.g, c.b
                if r > 120 and (r - b) > 55 and g > 38:
                    nr = min(255, int(r * mul))
                    ng = min(255, int(g * (0.94 + (mul - 1.0) * 1.15)))
                    nb = min(255, int(b + max(0.0, (mul - 1.0) * 84)))
                    px[x, y] = (nr, ng, nb)
        del px
        save_png(frame, f"tomb-glow-{idx}.png")


def build_preview():
    """Write a crisp 2x verification sheet of every extracted sprite on tomb-glow-1!"""
    bg = pygame.image.load(str(OUT / "tomb-glow-1.png"))
    sheet = pygame.Surface((960, 560))
    sheet.fill((12, 16, 24))
    sheet.blit(bg, (0, 0))
    items = (
        ("cinder-scarab.png", 95, 290),
        ("votive.png", 215, 250),
        ("gravehand.png", 335, 290),
        ("sepulcher-hound.png", 495, 290),
        ("pallbearer.png", 710, 295),
        ("pallbearer-open.png", 860, 295),
    )
    for name, cx, bottom_y in items:
        sp = pygame.image.load(str(OUT / name))
        sp2 = pygame.transform.scale(sp, (sp.get_width() * 2, sp.get_height() * 2))
        sheet.blit(sp2, (cx - sp2.get_width() // 2, bottom_y - sp2.get_height()))
    # Bottom band: checkerboard check on alpha edges + pallbearer flare!
    for y in range(320, 560, 16):
        for x in range(0, 960, 16):
            col = (54, 60, 74) if ((x // 16 + y // 16) % 2 == 0) else (38, 42, 54)
            pygame.draw.rect(sheet, col, (x, y, 16, 16))
    checks = (
        ("cinder-scarab.png", 90, 535),
        ("votive.png", 210, 535),
        ("gravehand.png", 330, 535),
        ("sepulcher-hound.png", 480, 535),
        ("pallbearer-open.png", 680, 545),
        ("pallbearer-flare.png", 860, 545),
    )
    for name, cx, bottom_y in checks:
        sp = pygame.image.load(str(OUT / name))
        sp2 = pygame.transform.scale(sp, (sp.get_width() * 2, sp.get_height() * 2))
        sheet.blit(sp2, (cx - sp2.get_width() // 2, bottom_y - sp2.get_height()))
    out_p = ART / "scratch" / "tomb_assets_preview.png"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(sheet, str(out_p))
    print(f"Wrote preview: {out_p}")


if __name__ == "__main__":
    pygame.init()
    OUT.mkdir(parents=True, exist_ok=True)
    build_scarab()
    build_votive()
    build_gravehand()
    build_hound()
    build_pallbearer()
    build_backdrop()
    build_preview()
