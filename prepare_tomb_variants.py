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


def harmonize_retro(surf):
    """Match Caldrona's moody 16-bit palette: warm plum-slate ink (no dead #000 sticker edge), subtle cool ambient."""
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
            if lum < 30:
                r, g, b = 22, 17, 26
            elif not is_core:
                r = int(r * 0.78 + lum * 0.14 + 14 * 0.08)
                g = int(g * 0.78 + lum * 0.14 + 20 * 0.08)
                b = int(b * 0.80 + lum * 0.13 + 30 * 0.07)
                if r > 224 and g > 214 and b > 198:
                    r, g, b = min(r, 216), min(g, 206), min(b, 188)
                r = max(0, min(255, int(round(r / 14) * 14)))
                g = max(0, min(255, int(round(g / 14) * 14)))
                b = max(0, min(255, int(round(b / 14) * 14)))
            else:
                r = max(0, min(255, int(round(r / 12) * 12)))
                g = max(0, min(255, int(round(g / 12) * 12)))
                b = max(0, min(255, int(round(b / 12) * 12)))
            out.set_at((x, y), (r, g, b, 255))
    return out


def make_votive_dust_frames(base):
    """4 crisp shake & falling yellow-gold dust cascade frames sized for Votive's 40x50 canvas."""
    Y0 = (242, 228, 152)
    Y1 = (228, 188, 62)
    Y2 = (196, 134, 34)
    f4 = add_gold_dust(pulse_core(base, boost=0.55, dx=-1, dy=0), (
        (6, 15, Y0, True), (9, 20, Y1, False), (32, 16, Y0, True), (31, 21, Y1, False),
        (5, 22, Y2, False), (34, 19, Y2, False),
    ))
    f5 = add_gold_dust(pulse_core(base, boost=0.78, dx=1, dy=-1), (
        (5, 21, Y1, True), (8, 27, Y0, False), (33, 22, Y1, True), (30, 28, Y0, False),
        (9, 16, Y0, False), (31, 16, Y1, False), (4, 29, Y2, False), (35, 27, Y2, False),
    ))
    f6 = add_gold_dust(pulse_core(base, boost=0.35, dx=-1, dy=0), (
        (6, 29, Y1, True), (4, 35, Y2, False), (9, 34, Y0, False), (32, 30, Y1, True),
        (34, 36, Y2, False), (30, 34, Y1, False), (8, 24, Y2, False), (33, 25, Y2, False),
    ))
    f7 = add_gold_dust(pulse_core(base, boost=-0.18, dx=0, dy=0), (
        (5, 38, Y1, False), (8, 43, Y2, True), (33, 39, Y1, False), (31, 44, Y2, True),
        (7, 33, Y2, False), (34, 35, Y2, False),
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
    """4 creepy sequential finger-wave frames scaled proportionally to gravehand.png (48x40)!"""
    digits = ((5, 13, 28), (14, 23, 30), (25, 34, 30), (35, 44, 28))

    def build(lifts, boost=0.0):
        fr = pulse_core(base, boost=boost)
        for (fx0, fx1, y_top), dy in zip(digits, lifts):
            if dy != 0:
                fr = shift_finger_slice(fr, fx0, fx1, y_top, dy)
        return fr

    f4 = build([-2, 1, 0, 0], boost=0.22)
    f5 = build([1, -2, 1, 0], boost=0.35)
    f6 = build([0, 1, -2, 1], boost=0.45)
    f7 = build([0, 0, 1, -2], boost=0.22)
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
    frames = [harmonize_retro(downscale_rgba_crisp(sheet, (cx0, y0, cx1, y1), scale, canvas_w, canvas_h,
                                                   bottom_pad=bottom_pad, add_ink=False))
              for cx0, cx1 in cols]
    return frames


def make_hound_ancient_frames(base):
    """4 slow, weighty, weathered-stone breathing frames: dim -> kindle -> ember wisp flare -> exhale dust!"""
    # Subtle antique limestone-dust specks & rising shoulder ember wisps (no robotic snapping!)
    D0 = (168, 162, 148)
    D1 = (118, 114, 108)
    E0 = (242, 214, 118)
    E1 = (224, 148, 42)
    f4 = pulse_core(base, boost=-0.38, dx=0, dy=0)
    f5 = add_gold_dust(pulse_core(base, boost=0.22, dx=0, dy=0), (
        (30, 14, E1, False), (39, 30, D0, False), (16, 33, D1, False),
    ))
    f6 = add_gold_dust(pulse_core(base, boost=0.72, dx=0, dy=-1), (
        (29, 9, E0, False), (32, 12, E1, False), (42, 26, E1, False), (15, 34, D0, False), (45, 33, D1, False),
    ))
    f7 = add_gold_dust(pulse_core(base, boost=0.30, dx=0, dy=0), (
        (28, 7, E1, False), (38, 34, D0, False), (17, 36, D1, False), (46, 36, D1, False),
    ))
    return (f4, f5, f6, f7)


def build_all():
    OUT.mkdir(parents=True, exist_ok=True)
    # Tighter retro-scaled sizes matching Drain Toad (40x30), Murkling (48x36), Shalehorn (72x48)!
    # Row 0: Cinder Scarab (crimson/bronze)
    sc = build_row(0, "cinder-scarab", 48, 36, 34, bottom_pad=1)
    save_png(sc[0], "cinder-scarab.png")
    sc_extra = (pulse_core(sc[0], boost=0.55, dy=-1), pulse_core(sc[0], boost=-0.25, dx=1))
    save_png(make_atlas((sc[1], sc[2], sc[3], *sc_extra)), "cinder-scarab-stride.png")

    # Row 1: Votive (amethyst/gold) + shake & falling yellow dust!
    vo = build_row(1, "votive", 40, 50, 46, bottom_pad=2)
    save_png(vo[0], "votive.png")
    vo_dust = make_votive_dust_frames(vo[0])
    save_png(make_atlas((vo[1], vo[2], vo[3], *vo_dust)), "votive-stride.png")

    # Row 2: Gravehand (jade-patina) + creepy individual finger-drumming!
    gh = build_row(2, "gravehand", 48, 40, 36, bottom_pad=1)
    save_png(gh[0], "gravehand.png")
    gh_drum = make_gravehand_drum_frames(gh[0])
    save_png(make_atlas((gh[1], gh[2], gh[3], *gh_drum)), "gravehand-stride.png")

    # Row 3: Sepulcher Hound (indigo/bone) + slow ancient statue breathing & ember wisps!
    sh = build_row(3, "sepulcher-hound", 58, 40, 37, bottom_pad=1)
    save_png(sh[0], "sepulcher-hound.png")
    sh_extra = make_hound_ancient_frames(sh[0])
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
