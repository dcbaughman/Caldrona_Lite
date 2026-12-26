"""Slice the 4x4 RGBA jewel-lacquer Keepers' Tomb sprite sheet into crisp multi-pose battle atlases.

Source: media_1798319878567_2bbbc5a3.png (1254x1254, true transparent RGBA alpha!)
  Row 0: Cinder Scarab (crimson/bronze)  - idle, split-core windup, flared strike, rear recoil
  Row 1: Votive (amethyst/gold)          - idle, sway windup, horizontal solar flare, tilt recoil + SHAKE & YELLOW DUST frames!
  Row 2: Gravehand (jade-patina/gold)    - idle, raised claw, flat slap, clenched recoil + CREEPY FINGER-DRUM frames!
  Row 3: Sepulcher Hound (indigo/bone)   - idle, snarl crouch, stretched leap, rearing recoil

Outputs (overwriting the four roaming monsters in assets/battle/, native pixels shown at 2x):
  cinder-scarab.png, cinder-scarab-stride.png   (3 action frames + 2 core-pulse idle frames -> 5 atlas frames)
  votive.png, votive-stride.png                 (3 action frames + 4 shake & falling yellow dust frames -> 7 atlas frames)
  gravehand.png, gravehand-stride.png           (3 action frames + 4 sequential finger-wave frames -> 7 atlas frames)
  sepulcher-hound.png, sepulcher-hound-stride.png (3 action frames + 2 prowl pulse frames -> 5 atlas frames)

Also writes scratch/tomb_variants_atlas_preview.png showing EVERY frame on tomb-glow + checkerboard!
"""
from pathlib import Path
import pygame

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "assets" / "battle"
ART = Path(r"C:\Users\dcbau\.gemini\antigravity\brain\71768b53-ec38-4c96-ad98-f46d9c4dafb7")
SRC = ART / ".user_uploaded" / "media_1798319878567_2bbbc5a3.png"
INK = (14, 13, 18, 255)

ROW_BANDS = ((68, 262), (335, 601), (655, 887), (957, 1192))
COL_BANDS = (
    ((35, 284), (353, 607), (656, 921), (976, 1219)),   # Scarab
    ((92, 225), (403, 538), (693, 873), (1012, 1192)),  # Votive
    ((46, 293), (352, 592), (638, 929), (972, 1208)),   # Gravehand
    ((24, 286), (334, 598), (635, 931), (978, 1230)),   # Hound
)


def quantize_color(r, g, b):
    step = 10
    return (
        min(255, int(round(r / step) * step)),
        min(255, int(round(g / step) * step)),
        min(255, int(round(b / step) * step)),
    )


def downscale_rgba_crisp(sheet, rect, scale, canvas_w, canvas_h, bottom_pad=2, add_ink=True):
    """Nearest-majority RGBA downsample preserving crisp ink lines, ivory teeth & orange solar cores."""
    x0, y0, x1, y1 = rect
    sw, sh = x1 - x0, y1 - y0
    tw = max(1, min(canvas_w - 2, int(round(sw * scale))))
    th = max(1, min(canvas_h - 2, int(round(sh * scale))))
    ox = (canvas_w - tw) // 2
    oy = canvas_h - bottom_pad - th if bottom_pad is not None else (canvas_h - th) // 2

    out = pygame.Surface((canvas_w, canvas_h), pygame.SRCALPHA)
    out.fill((0, 0, 0, 0))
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
                    c = sheet.get_at((sx, sy))
                    total += 1
                    if c.a >= 120:
                        rgb = (c.r, c.g, c.b)
                        opaque.append(rgb)
                        if c.r + c.g + c.b < 96:
                            darks.append(rgb)
                        elif c.r > 205 and c.g > 110 and c.b < 140:
                            sparks.append(rgb)
            if len(opaque) < total * 0.42:
                continue
            if len(sparks) >= 2 and len(sparks) >= len(opaque) * 0.34:
                chosen = max(sparks, key=lambda p: p[0] + p[1])
            elif len(darks) >= len(opaque) * 0.52:
                chosen = min(darks, key=lambda p: p[0] + p[1] + p[2])
            else:
                mid = len(opaque) // 2
                chosen = (
                    sorted(p[0] for p in opaque)[mid],
                    sorted(p[1] for p in opaque)[mid],
                    sorted(p[2] for p in opaque)[mid],
                )
            r, g, b = quantize_color(*chosen)
            out.set_at((ox + dx, oy + dy), (r, g, b, 255))

    if add_ink:
        ink_pts = []
        for y in range(canvas_h):
            for x in range(canvas_w):
                if out.get_at((x, y)).a > 0:
                    continue
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < canvas_w and 0 <= ny < canvas_h and out.get_at((nx, ny)).a > 0:
                        ink_pts.append((x, y))
                        break
        for x, y in ink_pts:
            out.set_at((x, y), INK)
    return out


def pulse_core(surf, boost=0.0, dx=0, dy=0):
    w, h = surf.get_size()
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    out.fill((0, 0, 0, 0))
    for y in range(h):
        for x in range(w):
            c = surf.get_at((x, y))
            if c.a == 0:
                continue
            r, g, b = c.r, c.g, c.b
            if r >= 185 and g >= 85 and b <= 135 and (r - b) >= 85:
                r = max(0, min(255, int(r + (255 - r) * boost if boost > 0 else r * (1.0 + boost * 0.4))))
                g = max(0, min(255, int(g + (244 - g) * boost * 0.85 if boost > 0 else g * (1.0 + boost * 0.5))))
                b = max(0, min(255, int(b + (175 - b) * boost * 0.65 if boost > 0 else b * (1.0 + boost * 0.55))))
            tx, ty = x + dx, y + dy
            if 0 <= tx < w and 0 <= ty < h:
                out.set_at((tx, ty), (r, g, b, 255))
    return out


def add_gold_dust(surf, motes):
    out = surf.copy()
    w, h = out.get_size()
    for mx, my, col, big in motes:
        for oy in range(2 if big else 1):
            for ox in range(2 if big else 1):
                if 0 <= mx + ox < w and 0 <= my + oy < h and out.get_at((mx + ox, my + oy)).a == 0:
                    out.set_at((mx + ox, my + oy), (*col, 255))
    return out


def make_votive_dust_frames(base):
    """4 crisp shake & falling yellow-gold dust cascade frames off BOTH sides of the Votive lantern."""
    Y0 = (255, 248, 178)
    Y1 = (255, 214, 62)
    Y2 = (228, 152, 30)
    f4 = add_gold_dust(pulse_core(base, boost=0.60, dx=-2, dy=0), (
        (10, 19, Y0, True), (13, 25, Y1, False), (41, 20, Y0, True), (40, 27, Y1, False),
        (8, 28, Y2, False), (44, 24, Y2, False),
    ))
    f5 = add_gold_dust(pulse_core(base, boost=0.85, dx=2, dy=-1), (
        (9, 26, Y1, True), (12, 34, Y0, False), (42, 28, Y1, True), (39, 35, Y0, False),
        (13, 21, Y0, False), (40, 20, Y1, False), (8, 36, Y2, False), (45, 34, Y2, False),
    ))
    f6 = add_gold_dust(pulse_core(base, boost=0.40, dx=-1, dy=0), (
        (10, 36, Y1, True), (8, 44, Y2, False), (13, 42, Y0, False), (41, 38, Y1, True),
        (44, 46, Y2, False), (39, 43, Y1, False), (12, 31, Y2, False), (43, 32, Y2, False),
    ))
    f7 = add_gold_dust(pulse_core(base, boost=-0.18, dx=0, dy=0), (
        (9, 48, Y1, False), (12, 55, Y2, True), (42, 50, Y1, False), (40, 56, Y2, True),
        (11, 42, Y2, False), (44, 44, Y2, False),
    ))
    return (f4, f5, f6, f7)


def find_gravehand_fingers(base):
    """Detect separate splayed stone finger columns strictly near the bottom edge of gravehand.png."""
    w, h = base.get_size()
    # Scan a horizontal slice just above the fingertips (where all splayed digits are cleanly separated!)
    slice_y = h - 14
    occ = [any(base.get_at((x, y)).a > 0 for y in range(slice_y, h - 4)) for x in range(w)]
    spans, st = [], None
    for x, v in enumerate(occ):
        if v and st is None:
            st = x
        elif not v and st is not None:
            if x - st >= 3:
                spans.append((st, x))
            st = None
    if st is not None and w - st >= 3:
        spans.append((st, w))
    return spans


def shift_finger_slice(surf, x0, x1, y_top, dy):
    """Cleanly lift or curl ONE individual stone finger tip while sealing dark joint seam & ink outline."""
    w, h = surf.get_size()
    out = surf.copy()
    # Copy finger slice into temp buffer first
    buf = {}
    for y in range(y_top, h):
        for x in range(max(0, x0), min(w, x1)):
            c = surf.get_at((x, y))
            if c.a > 0:
                buf[(x, y)] = (c.r, c.g, c.b, c.a)
                out.set_at((x, y), (0, 0, 0, 0))
    # Paste shifted cleanly
    for (x, y), col in buf.items():
        ny = y + dy
        if 0 <= ny < h:
            out.set_at((x, ny), col)
    # Bridge tiny 1-2px gap if finger lifted/dropped away from knuckle joint using dark shadow stone
    if dy > 0:
        for x in range(max(0, x0), min(w, x1)):
            if out.get_at((x, y_top - 1)).a > 0:
                for gy in range(y_top, min(h, y_top + dy)):
                    if out.get_at((x, gy)).a == 0:
                        out.set_at((x, gy), (26, 36, 32, 255))
    # Re-ink any exposed finger contour cleanly
    ink_pts = []
    for y in range(max(0, y_top - 2), h):
        for x in range(max(0, x0 - 1), min(w, x1 + 1)):
            if out.get_at((x, y)).a > 0:
                continue
            for dx, dy2 in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nx, ny = x + dx, y + dy2
                if 0 <= nx < w and 0 <= ny < h and out.get_at((nx, ny)).a > 0:
                    ink_pts.append((x, y))
                    break
    for x, y in ink_pts:
        out.set_at((x, y), INK)
    return out


def make_gravehand_drum_frames(base):
    """4 creepy sequential finger-wave frames drumming across the 4 exact sculpted stone digit spans!"""
    # Exact digit columns read from ASCII map of gravehand.png (64x52)
    digits = ((6, 18, 37), (19, 31, 39), (33, 46, 39), (46, 59, 37))

    def build(lifts, boost=0.0):
        fr = pulse_core(base, boost=boost)
        for (fx0, fx1, y_top), dy in zip(digits, lifts):
            if dy != 0:
                fr = shift_finger_slice(fr, fx0, fx1, y_top, dy)
        return fr

    # Creepy spider-like drum wave walking smoothly from thumb -> index -> middle -> pinky!
    f4 = build([-3, 1, 0, 0], boost=0.22)
    f5 = build([1, -3, 1, 0], boost=0.35)
    f6 = build([0, 1, -3, 1], boost=0.45)
    f7 = build([0, 0, 1, -3], boost=0.22)
    return (f4, f5, f6, f7)


def make_atlas(frames):
    w, h = frames[0].get_size()
    atlas = pygame.Surface((w * len(frames), h), pygame.SRCALPHA)
    atlas.fill((0, 0, 0, 0))
    for i, fr in enumerate(frames):
        atlas.blit(fr, (i * w, 0))
    return atlas


def save_png(surf, name):
    pygame.image.save(surf, str(OUT / name))
    print(f"Saved {name:28s} {surf.get_width():4d}x{surf.get_height():<4d}")


def build_row(row_idx, name, canvas_w, canvas_h, target_h_max, bottom_pad=2):
    sheet = pygame.image.load(str(SRC))
    y0, y1 = ROW_BANDS[row_idx]
    cols = COL_BANDS[row_idx]
    # Use the idle pose height & max pose width to lock a SINGLE uniform scale across all 4 poses!
    max_w = max(cx1 - cx0 for cx0, cx1 in cols)
    max_h = y1 - y0
    scale = min((canvas_w - 4) / max_w, target_h_max / max_h)
    frames = [downscale_rgba_crisp(sheet, (cx0, y0, cx1, y1), scale, canvas_w, canvas_h, bottom_pad=bottom_pad)
              for cx0, cx1 in cols]
    return frames


def build_all():
    OUT.mkdir(parents=True, exist_ok=True)
    # Row 0: Cinder Scarab (crimson/bronze)
    sc = build_row(0, "cinder-scarab", 64, 48, 44, bottom_pad=1)
    save_png(sc[0], "cinder-scarab.png")
    sc_extra = (pulse_core(sc[0], boost=0.60, dy=-1), pulse_core(sc[0], boost=-0.25, dx=1))
    save_png(make_atlas((sc[1], sc[2], sc[3], *sc_extra)), "cinder-scarab-stride.png")

    # Row 1: Votive (amethyst/gold) + shake & falling yellow dust!
    vo = build_row(1, "votive", 54, 64, 58, bottom_pad=3)
    save_png(vo[0], "votive.png")
    vo_dust = make_votive_dust_frames(vo[0])
    save_png(make_atlas((vo[1], vo[2], vo[3], *vo_dust)), "votive-stride.png")

    # Row 2: Gravehand (jade-patina) + creepy individual finger-drumming!
    gh = build_row(2, "gravehand", 64, 52, 48, bottom_pad=1)
    save_png(gh[0], "gravehand.png")
    gh_drum = make_gravehand_drum_frames(gh[0])
    save_png(make_atlas((gh[1], gh[2], gh[3], *gh_drum)), "gravehand-stride.png")

    # Row 3: Sepulcher Hound (indigo/bone)
    sh = build_row(3, "sepulcher-hound", 80, 56, 50, bottom_pad=1)
    save_png(sh[0], "sepulcher-hound.png")
    sh_extra = (pulse_core(sh[0], boost=0.65, dx=1), pulse_core(sh[0], boost=-0.28, dy=1))
    save_png(make_atlas((sh[1], sh[2], sh[3], *sh_extra)), "sepulcher-hound-stride.png")

    # Verification preview sheet showing EVERY frame (base + stride/action/dust/finger-drum!) on dark tomb slate!
    rows_info = (
        ("cinder-scarab", sc[0], (sc[1], sc[2], sc[3], *sc_extra)),
        ("votive", vo[0], (vo[1], vo[2], vo[3], *vo_dust)),
        ("gravehand", gh[0], (gh[1], gh[2], gh[3], *gh_drum)),
        ("sepulcher-hound", sh[0], (sh[1], sh[2], sh[3], *sh_extra)),
    )
    prev = pygame.Surface((1320, 580), pygame.SRCALPHA)
    prev.fill((22, 28, 38, 255))
    for r_i, (nm, base, extras) in enumerate(rows_info):
        all_fr = (base, *extras)
        row_y = r_i * 145 + 132
        for c_i, fr in enumerate(all_fr):
            fr2 = pygame.transform.scale(fr, (fr.get_width() * 2, fr.get_height() * 2))
            cx = c_i * 162 + 80
            prev.blit(fr2, (cx - fr2.get_width() // 2, row_y - fr2.get_height()))
    out_p = ART / "scratch" / "tomb_variants_atlas_preview.png"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(prev, str(out_p))
    print("Wrote preview:", out_p)


if __name__ == "__main__":
    pygame.init()
    build_all()
