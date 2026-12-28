"""Prepare TRUE chunky retro 16-bit SNES Velakanta (Lv 28-34) battle assets & city-glow-0..2.png.

Uses the new chunky ART_NOTES.md-style sprites for Chime Wraith, Kiln-Drowned, and The Drowned Colossus
(plus pixel-exact palette-swapped Phase 2 Red Night!), and chunky 10-12 color curated SNES re-pixelizations
for Sluice Eel and Watch-Husk so EVERY enemy matches spider.png, drain-toad.png, retri.png & temur-v2.png!

Outputs into assets/battle/ (native pixels, shown at 2x in battle):
  chime-wraith.png, chime-wraith-stride.png          (36x36, 3-frame atlas, ~10 flat SNES colors)
  kiln-drowned.png, kiln-drowned-stride.png          (36x34, 3-frame atlas, ~10 flat SNES colors)
  sluice-eel.png, sluice-eel-stride.png              (44x32, 3-frame atlas, ~10 flat SNES colors)
  watch-husk.png, watch-husk-stride.png              (36x38, 3-frame atlas, ~12 flat SNES colors)
  drowned-colossus.png, drowned-colossus-breath.png  (196x148 TRUE native 1x pixels -> 392x296 battle, matching party/mobs!)
  drowned-colossus-red.png, drowned-colossus-flare.png
  city-glow-0.png, city-glow-1.png, city-glow-2.png  (960x320, 2x2-exact 24-color SNES grid, horizon_y=136)
"""
from pathlib import Path
import pygame

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "assets" / "battle"
ART = Path(r"C:\Users\dcbau\.gemini\antigravity\brain\71768b53-ec38-4c96-ad98-f46d9c4dafb7")
INK = (20, 16, 26)


def is_magenta(r, g, b):
    return r >= 122 and b >= 122 and g < min(r, b) - 42


def is_magenta_fringe(r, g, b):
    return r >= 88 and b >= 88 and g < min(r, b) - 18


def chroma_key_magenta(surf):
    w, h = surf.get_size()
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    out.fill((0, 0, 0, 0))
    px = pygame.PixelArray(surf)
    keep = [[False] * w for _ in range(h)]
    raw = [[(0, 0, 0)] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            c = surf.unmap_rgb(px[x, y])
            raw[y][x] = (c.r, c.g, c.b)
            if not is_magenta(c.r, c.g, c.b):
                keep[y][x] = True
    del px
    for _ in range(2):
        kill = []
        for y in range(h):
            for x in range(w):
                if not keep[y][x] or not is_magenta_fringe(*raw[y][x]):
                    continue
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if not (0 <= nx < w and 0 <= ny < h) or not keep[ny][nx]:
                        kill.append((x, y))
                        break
        for x, y in kill:
            keep[y][x] = False
    for y in range(h):
        for x in range(w):
            if not keep[y][x]:
                continue
            r, g, b = raw[y][x]
            if b > 82 and r > 92 and g < min(r, b) - 10:
                if min(r, b) < 126:
                    r, g, b = INK
                else:
                    r, b = min(r, g + 10), min(210, b + 8)
            out.set_at((x, y), (r, g, b, 255))
    return out


def tight_bbox(surf):
    w, h = surf.get_size()
    x0, y0, x1, y1 = w, h, -1, -1
    for y in range(h):
        for x in range(w):
            if surf.get_at((x, y)).a >= 128:
                if x < x0: x0 = x
                if x > x1: x1 = x
                if y < y0: y0 = y
                if y > y1: y1 = y
    return (x0, y0, x1 + 1, y1 + 1) if x1 >= 0 else (0, 0, w, h)


def snap_palette(surf, palette):
    w, h = surf.get_size()
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    out.fill((0, 0, 0, 0))
    for y in range(h):
        for x in range(w):
            c = surf.get_at((x, y))
            if c.a < 128:
                continue
            r, g, b = c.r, c.g, c.b
            if (r + g + b) / 3.0 < 36:
                out.set_at((x, y), (*INK, 255))
            else:
                best = min(palette, key=lambda p: (r - p[0]) ** 2 + (g - p[1]) ** 2 + (b - p[2]) ** 2)
                out.set_at((x, y), (*best, 255))
    return out


def chunky_fit(surf, box_w, box_h, canvas_w, canvas_h, palette, bottom_pad=1, add_ink=False):
    """True nearest-center chunky pixel sampler -> flat limited retro SNES clusters."""
    x0, y0, x1, y1 = tight_bbox(surf)
    sw, sh = x1 - x0, y1 - y0
    scale = min(box_w / sw, box_h / sh)
    tw, th = max(1, int(round(sw * scale))), max(1, int(round(sh * scale)))
    ox = (canvas_w - tw) // 2
    oy = canvas_h - bottom_pad - th

    out = pygame.Surface((canvas_w, canvas_h), pygame.SRCALPHA)
    out.fill((0, 0, 0, 0))
    for dy in range(th):
        sy = min(y1 - 1, y0 + int((dy + 0.5) * sh / th))
        for dx in range(tw):
            sx = min(x1 - 1, x0 + int((dx + 0.5) * sw / tw))
            c = surf.get_at((sx, sy))
            if c.a >= 128:
                out.set_at((ox + dx, oy + dy), (c.r, c.g, c.b, 255))
    out = snap_palette(out, palette)
    if add_ink:
        pts = []
        for y in range(canvas_h):
            for x in range(canvas_w):
                if out.get_at((x, y)).a > 0:
                    continue
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < canvas_w and 0 <= ny < canvas_h and out.get_at((nx, ny)).a > 0:
                        pts.append((x, y))
                        break
        for x, y in pts:
            out.set_at((x, y), (*INK, 255))
    return out


def make_colossus_red_night(cyan_img):
    """100% pixel-exact Phase 2 Red Night swap at native 196x148:
    eyes, chest core, gems, bell runes & lantern blaze crimson-orange!
    Waterfalls & foam waves stay cool blue-white so fire-on-flood pops insanely!
    """
    w, h = cyan_img.get_size()
    out = cyan_img.copy()
    RED_CORE = {
        (220, 252, 255): (255, 246, 176),
        (226, 244, 252): (255, 246, 176),
        (132, 238, 252): (255, 168, 52),
        (168, 212, 228): (255, 168, 52),
        (64, 194, 224):  (214, 62, 34),
        (36, 126, 162):  (142, 30, 28),
    }

    def in_glow_zone(x, y):
        # Exact coordinates for true native 196x148 canvas (zero red bleed onto waterfalls!).
        if 76 <= x <= 116 and 36 <= y <= 56:  return True   # visor eyes
        if 70 <= x <= 108 and 82 <= y <= 124: return True   # chest spectral vortex
        if 50 <= x <= 68 and 58 <= y <= 76:   return True   # right shoulder gem (clear of left waterfall!)
        if 110 <= x <= 128 and 58 <= y <= 76: return True   # left shoulder gem
        if 6 <= x <= 40 and 58 <= y <= 82:    return True   # all 3 bell-gauntlet runes
        if 152 <= x <= 186 and 76 <= y <= 124: return True  # hanging lantern panes
        return False

    for y in range(h):
        for x in range(w):
            c = cyan_img.get_at((x, y))
            if c.a == 0 or not in_glow_zone(x, y):
                continue
            rgb = (c.r, c.g, c.b)
            if rgb in RED_CORE:
                out.set_at((x, y), (*RED_CORE[rgb], 255))
            elif c.b >= 165 and c.g >= 150 and c.b - c.r >= 30:
                if c.r + c.g + c.b > 600:
                    out.set_at((x, y), (255, 246, 176, 255))
                elif c.r + c.g + c.b > 450:
                    out.set_at((x, y), (255, 168, 52, 255))
                else:
                    out.set_at((x, y), (214, 62, 34, 255))
    return out


def clean_colossus_pixels(surf):
    """Subtle retro SNES cleanup on native 196x148: strip isolated 1px JPEG strays & sharpen armor/gem pops."""
    w, h = surf.get_size()
    out = surf.copy()
    # Remove isolated opaque pixels with zero 4-connected opaque neighbors.
    for y in range(h):
        for x in range(w):
            if out.get_at((x, y)).a == 0:
                continue
            nbrs = 0
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and surf.get_at((nx, ny)).a > 0:
                    nbrs += 1
            if nbrs == 0:
                out.set_at((x, y), (0, 0, 0, 0))
    # Smooth lone 1px interior specks surrounded on all 4 sides by the same flat color (keeps crisp rims & rivets!).
    snap = out.copy()
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            c = snap.get_at((x, y))
            if c.a == 0 or c[:3] in (INK, (220, 252, 255), (204, 162, 94)):
                continue
            ring = [snap.get_at((x + dx, y + dy)) for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))]
            if all(n.a > 0 for n in ring):
                rgbs = [n[:3] for n in ring]
                if len(set(rgbs)) == 1 and rgbs[0] != c[:3]:
                    # Don't erase deliberate bright water foam/droplet dots or glow highlights.
                    if c[:3] not in ((226, 244, 252), (132, 238, 252), (64, 194, 224)):
                        out.set_at((x, y), (*rgbs[0], 255))
    return out


def pulse_swap(surf, swap, dx=0, dy=0, extras=()):
    w, h = surf.get_size()
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    out.fill((0, 0, 0, 0))
    for y in range(h):
        for x in range(w):
            c = surf.get_at((x, y))
            if c.a == 0:
                continue
            col = swap.get(c[:3], c[:3])
            tx, ty = x + dx, y + dy
            if 0 <= tx < w and 0 <= ty < h:
                out.set_at((tx, ty), (*col, 255))
    for mx, my, col in extras:
        if 0 <= mx < w and 0 <= my < h and out.get_at((mx, my)).a == 0:
            out.set_at((mx, my), (*col, 255))
    return out


def make_atlas(frames):
    w, h = frames[0].get_size()
    atlas = pygame.Surface((w * len(frames), h), pygame.SRCALPHA)
    atlas.fill((0, 0, 0, 0))
    for i, fr in enumerate(frames):
        atlas.blit(fr, (i * w, 0))
    return atlas


def save_png(surf, name):
    pygame.image.save(surf, str(OUT / name))
    print(f"Saved {name:30s} {surf.get_width():4d}x{surf.get_height():<4d}")


def polish_kiln_drowned(base):
    """Hand-pixelled SNES polish: 4-tone curved clay belly, rounded glossy floats, connected crack & level feet!"""
    w, h = base.get_size()
    out = base.copy()
    CLAY_HI = (232, 152, 86, 255)
    CLAY_MID = (206, 118, 66, 255)
    CLAY_SH = (168, 82, 46, 255)
    CLAY_DK = (118, 56, 34, 255)
    CLAY_DEEP = (68, 34, 24, 255)
    GLASS_DK = (36, 116, 184, 255)
    GLASS_MD = (72, 184, 238, 255)
    GLASS_HI = (196, 246, 255, 255)
    MUD_HI = (158, 146, 84, 255)
    MUD_MD = (108, 100, 56, 255)
    MUD_DK = (68, 64, 38, 255)
    ROPE = (128, 92, 54, 255)
    CYAN_EYE = (196, 246, 255, 255)
    INK_A = (*INK, 255)

    # 1. Replace flat terracotta belly pixels with rich spherical upper-left directional lighting!
    clay_cols = {(206, 118, 66), (168, 82, 46), (118, 56, 34), (68, 34, 24)}
    cx, cy = 15.0, 17.5
    for y in range(9, 27):
        for x in range(7, 26):
            c = out.get_at((x, y))
            if c.a == 0 or c[:3] not in clay_cols:
                continue
            # Rim highlight across the upper jar lip
            if y == 10 and 9 <= x <= 23:
                out.set_at((x, y), CLAY_HI if x < 19 else CLAY_MID)
            elif y == 11 and 10 <= x <= 22:
                out.set_at((x, y), CLAY_MID if x < 18 else CLAY_SH)
            else:
                # Curved lighting value from upper-left (-0.5, -0.6)
                nx = (x - cx) / 8.5
                ny = (y - cy) / 7.5
                lit = -(nx * 0.62 + ny * 0.72) + (0.42 if (nx * nx + ny * ny) < 0.72 else -0.18)
                if lit > 0.52:
                    col = CLAY_HI
                elif lit > 0.14:
                    col = CLAY_MID
                elif lit > -0.22:
                    col = CLAY_SH
                elif lit > -0.58:
                    col = CLAY_DK
                else:
                    col = CLAY_DEEP
                out.set_at((x, y), col)

    # 2. Clean connected diagonal belly crack + warm lit left lip (replaces scattered dots)
    for px, py in ((20, 17), (20, 18), (19, 19), (19, 20), (20, 21), (19, 22)):
        if out.get_at((px, py)).a > 0:
            out.set_at((px, py), INK_A)
            if px - 1 >= 0 and out.get_at((px - 1, py)).a > 0:
                out.set_at((px - 1, py), CLAY_HI if py <= 19 else CLAY_MID)

    # 3. Rounded glossy blue sea-glass floats resting snugly in the rim + hemp rope tie!
    for y in range(4, 10):
        for x in range(10, 22):
            if out.get_at((x, y))[:3] in ((36, 116, 184), (72, 184, 238), (196, 246, 255)):
                out.set_at((x, y), (0, 0, 0, 0))
    for fx, fy in ((13, 7), (19, 7)):
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                px, py = fx + dx, fy + dy
                d2 = dx * dx + dy * dy
                if d2 <= 4:
                    if dx <= -1 and dy <= -1:
                        out.set_at((px, py), GLASS_HI)
                    elif d2 <= 2:
                        out.set_at((px, py), GLASS_MD)
                    else:
                        out.set_at((px, py), GLASS_DK)
                elif d2 == 5 and py < 9:
                    out.set_at((px, py), INK_A)
    # Hemp rope cord binding the floats across the rim!
    for rx in (11, 15, 16, 17, 21):
        if out.get_at((rx, 9)).a > 0:
            out.set_at((rx, 9), ROPE)

    # 4. Crisp 2x1 glowing cyan eyes peering out of the shadow lip + mossy arm specular pops
    for ex, ey in ((14, 14), (15, 14), (19, 14), (20, 14)):
        out.set_at((ex, ey), CYAN_EYE if ex in (14, 19) else GLASS_MD)
    # Punchy rounded mud-fist highlights on left & right arms
    for hx, hy in ((5, 17), (10, 19), (28, 15), (29, 15)):
        if out.get_at((hx, hy)).a > 0:
            out.set_at((hx, hy), MUD_HI)
    for hx, hy in ((7, 22), (8, 22), (26, 21), (27, 20)):
        if out.get_at((hx, hy)).a > 0:
            out.set_at((hx, hy), MUD_DK)

    # 5. Ground BOTH chunky mud feet dead-flush on y=31 (fixes right foot floating 2px above floor!)
    for x in range(18, 24):
        c_top = out.get_at((x, 28))
        if c_top.a > 0:
            out.set_at((x, 29), MUD_MD if 19 <= x <= 22 else INK_A)
            out.set_at((x, 30), MUD_HI if 19 <= x <= 21 else (MUD_DK if x == 22 else INK_A))
            out.set_at((x, 31), INK_A)
    return out


def build_colossus():
    """Rebuild The Drowned Colossus at TRUE native 196x148 (exact 1:1 screen pixel density with party & mobs!)."""
    OUT.mkdir(parents=True, exist_ok=True)
    COL_PAL = (
        INK, (28, 42, 56), (48, 68, 86), (72, 98, 118), (108, 134, 148),
        (68, 48, 30), (112, 82, 48), (160, 122, 68), (204, 162, 94),
        (36, 126, 162), (64, 194, 224), (132, 238, 252), (220, 252, 255),
        (168, 212, 228), (226, 244, 252),
    )
    col_raw = chroma_key_magenta(pygame.image.load(str(ART / "drowned_colossus_phase1_1798329002361.jpg")))
    col1 = clean_colossus_pixels(chunky_fit(col_raw, 192, 144, 196, 148, COL_PAL, bottom_pad=1))
    col2 = make_colossus_red_night(col1)
    flare_sparks = (
        (88, 96, (255, 246, 176)), (89, 96, (255, 246, 176)),
        (98, 88, (255, 246, 176)), (99, 88, (255, 246, 176)),
        (168, 88, (255, 246, 176)), (169, 88, (255, 246, 176)),
        (86, 108, (255, 168, 52)), (102, 104, (255, 168, 52)),
        (164, 82, (255, 168, 52)), (174, 98, (255, 168, 52)),
        (26, 66, (255, 246, 176)), (62, 68, (255, 246, 176)), (118, 66, (255, 246, 176)),
    )
    col_fl = pulse_swap(col2, {
        (214, 62, 34): (255, 168, 52),
        (255, 168, 52): (255, 246, 176),
    }, dy=-1, extras=flare_sparks)

    b1 = pulse_swap(col1, {(220, 252, 255): (132, 238, 252)})
    b2 = pulse_swap(col1, {(132, 238, 252): (220, 252, 255)}, dy=-1)
    b3 = pulse_swap(col1, {(64, 194, 224): (132, 238, 252)}, dy=-1)

    save_png(col1, "drowned-colossus.png")
    save_png(make_atlas((b1, b2, b3)), "drowned-colossus-breath.png")
    save_png(col2, "drowned-colossus-red.png")
    save_png(col_fl, "drowned-colossus-flare.png")


def build_sim():
    bg = pygame.image.load(str(OUT / "city-glow-1.png"))
    sim = pygame.Surface((960, 960))

    def put(surf, fn, cx, cy, sc=2):
        sp = pygame.image.load(str(OUT / fn))
        sp2 = pygame.transform.scale(sp, (sp.get_width() * sc, sp.get_height() * sc))
        surf.blit(sp2, (cx - sp2.get_width() // 2, cy - sp2.get_height() // 2))

    # Panel 1: All 4 chunky roaming Velakanta foes vs Retri & Temur
    sim.blit(bg, (0, 0))
    put(sim, "chime-wraith.png", 175, 162, 2)
    put(sim, "sluice-eel.png", 355, 178, 2)
    put(sim, "kiln-drowned.png", 205, 248, 2)
    put(sim, "watch-husk.png", 375, 248, 2)
    put(sim, "retri.png", 738, 255, 2)
    put(sim, "temur-v2.png", 774, 189, 2)

    # Panel 2: Native 196x148 SNES Drowned Colossus Phase 1 (Cyan) filling the entire arena!
    sim.blit(bg, (0, 320))
    put(sim, "drowned-colossus.png", 278, 320 + 162, 2)
    put(sim, "retri.png", 738, 320 + 255, 2)
    put(sim, "temur-v2.png", 774, 320 + 189, 2)

    # Panel 3: Phase 2 RED NIGHT ENRAGED + Spider / Drain Toad / Shalehorn / Retri comparison!
    sim.blit(bg, (0, 640))
    put(sim, "drowned-colossus-red.png", 278, 640 + 162, 2)
    put(sim, "spider.png", 500, 640 + 250, 2)
    put(sim, "drain-toad.png", 580, 640 + 252, 2)
    put(sim, "shalehorn.png", 685, 640 + 245, 2)
    put(sim, "retri.png", 795, 640 + 255, 2)

    out_p = ART / "scratch" / "velakanta_retro_sim.png"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(sim, str(out_p))
    print("Wrote", out_p)


def build_all():
    OUT.mkdir(parents=True, exist_ok=True)

    # 1. Chime Wraith — TRUE chunky 36x36 SNES bell (~10 flat colors!)
    BELL_PAL = (
        INK, (42, 42, 34), (78, 72, 48), (118, 108, 68), (156, 144, 92), (192, 178, 118),
        (56, 148, 184), (92, 214, 236), (208, 248, 255),
    )
    cw_raw = chroma_key_magenta(pygame.image.load(str(ART / "chime_wraith_1798328986577.jpg")))
    cw = chunky_fit(cw_raw, 34, 34, 36, 36, BELL_PAL, bottom_pad=1)
    save_png(cw, "chime-wraith.png")
    save_png(make_atlas((
        pulse_swap(cw, {(208, 248, 255): (92, 214, 236)}),
        pulse_swap(cw, {(92, 214, 236): (208, 248, 255)}, dx=1, dy=-1,
                   extras=((10, 29, (92, 214, 236)), (26, 29, (92, 214, 236)))),
        pulse_swap(cw, {(56, 148, 184): (92, 214, 236)}, dx=-1, dy=-1,
                   extras=((8, 27, (208, 248, 255)), (28, 27, (208, 248, 255)))),
    )), "chime-wraith-stride.png")

    # 2. Kiln-Drowned — TRUE chunky 36x34 SNES terracotta jar (~10 flat colors!)
    KILN_PAL = (
        INK, (68, 34, 24), (118, 56, 34), (168, 82, 46), (206, 118, 66),
        (68, 64, 38), (108, 100, 56), (146, 134, 74),
        (36, 116, 184), (72, 184, 238), (196, 246, 255),
    )
    kd_raw = chroma_key_magenta(pygame.image.load(str(ART / "kiln_drowned_1798328987084.jpg")))
    kd = polish_kiln_drowned(chunky_fit(kd_raw, 34, 32, 36, 34, KILN_PAL, bottom_pad=1))
    save_png(kd, "kiln-drowned.png")
    save_png(make_atlas((
        pulse_swap(kd, {(196, 246, 255): (72, 184, 238)}),
        pulse_swap(kd, {}, dy=-1, extras=((9, 25, (158, 146, 84)), (27, 22, (158, 146, 84)))),
        pulse_swap(kd, {(72, 184, 238): (196, 246, 255)}, dx=1, dy=0),
    )), "kiln-drowned-stride.png")

    # 3. Sluice Eel — chunky 44x32 SNES re-pixelization (~10 flat clean colors, zero HD noise!)
    EEL_PAL = (
        INK, (24, 48, 62), (40, 82, 98), (64, 126, 138), (118, 174, 172),
        (96, 56, 36), (156, 98, 54), (218, 224, 212),
        (82, 206, 232), (206, 250, 255),
    )
    se_raw = chroma_key_magenta(pygame.image.load(str(ART / "sluice_eel_sprite_1798327862697.jpg")))
    se = chunky_fit(se_raw, 40, 30, 44, 32, EEL_PAL, bottom_pad=1, add_ink=True)
    save_png(se, "sluice-eel.png")
    save_png(make_atlas((
        pulse_swap(se, {(206, 250, 255): (82, 206, 232)}),
        pulse_swap(se, {(82, 206, 232): (206, 250, 255)}, dx=1, dy=-1),
        pulse_swap(se, {(82, 206, 232): (206, 250, 255)}, dx=2, dy=0),
    )), "sluice-eel-stride.png")

    # 4. Watch-Husk — taller imposing 44x48 upright empty-armor automaton (+26% stature over Retri/Temur!)
    HUSK_PAL = (
        INK, (38, 48, 64), (66, 84, 108), (104, 128, 152), (154, 178, 198), (206, 224, 236),
        (88, 62, 36), (146, 108, 56), (196, 158, 86),
        (86, 204, 234), (212, 250, 255),
    )
    wh_raw = chroma_key_magenta(pygame.image.load(str(ART / "watch_husk_sprite_v2_1798327891390.jpg")))
    wh = chunky_fit(wh_raw, 42, 46, 44, 48, HUSK_PAL, bottom_pad=1, add_ink=True)
    # Haunting pale-cyan eyes peering straight out of the hollow visor slit!
    wh.set_at((22, 9), (212, 250, 255, 255))
    wh.set_at((24, 9), (212, 250, 255, 255))
    wh.set_at((22, 10), (86, 204, 234, 255))
    wh.set_at((24, 10), (86, 204, 234, 255))
    save_png(wh, "watch-husk.png")
    save_png(make_atlas((
        pulse_swap(wh, {(212, 250, 255): (86, 204, 234)}, extras=((20, 24, (86, 204, 234)),)),
        pulse_swap(wh, {(86, 204, 234): (212, 250, 255)}, dy=-1, extras=((20, 30, (212, 250, 255)), (12, 36, (86, 204, 234)))),
        pulse_swap(wh, {}, dx=1, extras=((20, 35, (86, 204, 234)), (13, 40, (86, 204, 234)))),
    )), "watch-husk-stride.png")

    build_colossus()
    build_sim()


if __name__ == "__main__":
    import sys
    pygame.init()
    if "--colossus-only" in sys.argv:
        build_colossus()
        build_sim()
    else:
        build_all()
