"""Custom retro SNES pixel-art FX cues for Keepers' Tomb & Velakanta enemies and bosses.

Plays left-to-right (enemy -> party) directly on the live battlefield using Bayer-dithered
cached textures from ability_textures/crescendo_textures plus crisp pixel-grid geometry.
Shared by BattleScene and the T-menu EnemyMoveLab.
"""
from dataclasses import dataclass
from math import cos, sin, tau
from typing import Callable

from ability_textures import (
    mini_ash_plume,
    mini_boulder_rise,
    mini_ember_wave,
    mini_gale_blade,
    mini_hex_seal,
    mini_mist_puff,
    mini_sigil_ring,
    mini_stone_crack,
    mini_venom_fang,
    pixel_slash_arc,
    pixel_spell_bolt,
    silk_strand_lash,
    water_splash_burst,
)
import drover_fx
from crescendo_art import Art, between, clamp, ease, offset
from crescendo_textures import plasma_ring, shockwave_dust, white_flare


@dataclass(frozen=True)
class EnemySkillCue:
    draw: Callable[[Art], None]
    duration_ms: int
    contact_ms: int
    palette: tuple[str, str, str, str]
    shake: int = 0
    lunge: bool = True
    self_cast: bool = False          # True for windups/staggers centered on the caster
    atmosphere: bool = False         # True for subtle dithered room tint on boss ultimates
    name: str = ""


# Palettes matching Keepers' Tomb (ivory/amber/solar/ash) & Velakanta (bronze/cyan/silt/Red Night)
_SOLAR_PAL = ("#4c180c", "#c84a18", "#ffae3e", "#fff6cc")
_IVORY_PAL = ("#3e3428", "#9c8a6c", "#e6d8b8", "#fffcf0")
_ASH_PAL = ("#221c22", "#625856", "#c4a878", "#ffcf76")
_JADE_PAL = ("#123228", "#2d7e64", "#7ee0b4", "#e8fff2")
_HOUND_PAL = ("#242034", "#5c5070", "#d4b068", "#fff4cc")
_CHOIR_PAL = ("#1a1030", "#583494", "#c888f8", "#fff0ff")
_BELL_PAL = ("#26342c", "#7c7244", "#5ce2ff", "#e8fbff")
_CYAN_PAL = ("#103048", "#247ca8", "#62dcff", "#ebfcff")
_SILT_PAL = ("#1c241e", "#4e5638", "#8e8858", "#d8d6a8")
_VENOM_CYAN = ("#103436", "#2a8c7e", "#76f2d4", "#f0fffb")
_STEEL_TIDE = ("#1e2e40", "#527898", "#a8e6ff", "#ffffff")
_RED_NIGHT = ("#3a0a10", "#b82422", "#ff7c36", "#fff4cc")
# And the climb to the Headwaters: river stone, a lamp with nothing in it, and the river in flood.
_RIVER_PAL = ("#24303e", "#5a6c7a", "#a8b8b4", "#eef4ea")
_EMBERLESS = ("#1a1626", "#46405c", "#8a86a4", "#e8582e")
_SPATE_PAL = ("#123c62", "#2e7aa0", "#8ed0d6", "#f4fcf6")


# ── Small pixel helpers (crisp 2px grid aligned, zero smooth anti-aliasing) ──

def _ring_ticks(a, center, rx, ry, count, color, size=4, phase=0.0):
    cx, cy = round(center[0]), round(center[1])
    for i in range(count):
        ang = (i / count) * tau + phase
        px = round((cx + cos(ang) * rx) / 2) * 2
        py = round((cy + sin(ang) * ry) / 2) * 2
        a.box((px, py), size, max(2, size - 2), color)


def _solar_disc(a, center, radius, c_out, c_mid, c_core, stipple="gray50"):
    """True stepped retro pixel solar orb (zero smooth vector ovals!) with corona spikes."""
    cx, cy = round(center[0] / 2) * 2, round(center[1] / 2) * 2
    r = max(6, round(radius / 4) * 4)
    c = a.canvas
    # Octagonal/stepped Bayer-dithered pixel discs built from horizontal pixel bands (step = 4 px).
    for layer_r, col, stp in ((r, c_out, stipple), (round(r * 0.72), c_mid, "gray75"), (round(r * 0.42), c_core, "")):
        if layer_r < 4:
            continue
        for dy in range(-layer_r, layer_r + 1, 4):
            half = int((max(0, layer_r * layer_r - dy * dy) ** 0.5) / 4) * 4
            if half > 0:
                c.create_rectangle(cx - half, cy + dy - 2, cx + half, cy + dy + 2,
                                   fill=col, stipple=stp, outline="", tags=a.tags)
    # Crisp 4-way & diagonal pixel corona flare rays.
    arm = round(r * 1.45)
    c.create_rectangle(cx - arm, cy - 2, cx + arm, cy + 2, fill=c_mid, stipple="gray75", outline="", tags=a.tags)
    c.create_rectangle(cx - 2, cy - arm, cx + 2, cy + arm, fill=c_mid, stipple="gray75", outline="", tags=a.tags)
    c.create_rectangle(cx - round(arm * 0.65), cy - 2, cx + round(arm * 0.65), cy + 2, fill=c_core, outline="", tags=a.tags)
    c.create_rectangle(cx - 2, cy - round(arm * 0.65), cx + 2, cy + round(arm * 0.65), fill=c_core, outline="", tags=a.tags)


def _wave_wall(a, x_front, y_mid, height, c_dark, c_mid, c_foam):
    """Jagged cresting retro SNES pixel flood wave (stepped horizontal bands + foam curls)."""
    x = round(x_front / 4) * 4
    top = round((y_mid - height // 2) / 4) * 4
    c = a.canvas
    rows = max(4, round(height / 8))
    for k in range(rows):
        ry = top + k * 8
        # Curve forward near the curling crest and flare gently along the floor trough.
        t = k / max(1, rows - 1)
        crest = round((sin(t * tau * 0.5) * 20 + (1.0 - t) * 18) / 4) * 4
        trail = 56 + (k % 3) * 14
        rx = x + crest
        c.create_rectangle(rx - trail, ry, rx, ry + 8, fill=c_dark, stipple="gray50", outline="", tags=a.tags)
        c.create_rectangle(rx - trail // 2, ry + 2, rx + 4, ry + 8, fill=c_mid, stipple="gray75", outline="", tags=a.tags)
        c.create_rectangle(rx - 4, ry, rx + 10, ry + 6, fill=c_foam, outline="", tags=a.tags)
        if k % 2 == 0:
            a.box((rx + 14 + (k % 4) * 4, ry + 2), 6, 4, c_foam)


# ── Keepers' Tomb Mobs (8 moves) ──

def _solar_carapace(a):
    src, dst = a.caster, a.targets[0]
    if not a.landed:
        _solar_disc(a, offset(src, 4, -4), 10 + 18 * ease(a.w), "#c84a18", "#ffae3e", "#fff6cc")
        for i in range(3):
            t = clamp((a.w - 0.22 - i * 0.12) / 0.55)
            if 0 < t < 1:
                arc = -24 * (1 - i) * sin(t * tau * 0.5)
                pt = offset(between(src, dst, ease(t)), 0, arc)
                a.pixel_streak(between(src, dst, max(0.0, t - 0.28)), pt, "#fff6cc", "#ffae3e", "#b83a14", dots=5)
                a.box(pt, 6, 6, "#fff6cc")
    else:
        if a.r < 0.45:
            a.sprite(dst, white_flare(a.canvas, a.textures, int(a.r * 6) % 3, 46, theme="fire"))
        if a.r < 0.78:
            a.bg.sprite(offset(dst, 0, 26), plasma_ring(a.canvas, a.textures, int(a.r * 6) % 3,
                                                        round(30 + 54 * ease(a.r / 0.78)), 13, theme="fire"))
        a.pixel_burst(dst, a.r, 94, 20, gravity=14, seed=101)


def _rending_horn(a):
    dst = a.targets[0]
    if not a.landed:
        a.bg.sprite(offset(a.caster, 12, 24), shockwave_dust(a.canvas, a.textures, 0, 32, 10, theme="gold"))
        a.pixel_streak(offset(a.caster, 16, 4), offset(dst, -12, 0), "#fff2cc", "#c89448", "#624020", dots=6)
    else:
        st = 1 if a.r < 0.44 else 2
        a.sprite(offset(dst, -4, -4), pixel_slash_arc(a.canvas, a.textures, "gold", angle=0, stage=st))
        a.sprite(offset(dst, 2, 6), pixel_slash_arc(a.canvas, a.textures, "amber", angle=1, stage=st))
        if a.r < 0.32:
            a.sprite(dst, white_flare(a.canvas, a.textures, 0, 40, theme="gold"))
        a.pixel_burst(dst, a.r, 88, 16, gravity=20, seed=103)


def _buried_flame(a):
    src, dst = a.caster, a.targets[0]
    if not a.landed:
        _solar_disc(a, src, 8 + 14 * a.w, "#8c2810", "#ff8428", "#fff0aa")
        for i in range(4):
            t = clamp((a.w - i * 0.14) / 0.56)
            if 0 < t < 1:
                sway = round(sin(t * tau + i) * 14)
                pt = offset(between(src, dst, ease(t)), 0, sway)
                a.sprite(pt, pixel_spell_bolt(a.canvas, a.textures, "ember", frame=(i + int(a.w * 8)) % 2))
    else:
        st = min(3, int(a.r * 4))
        a.bg.sprite(offset(dst, 0, -6), mini_ash_plume(a.canvas, a.textures, "ash", stage=st))
        a.sprite(dst, mini_ember_wave(a.canvas, a.textures, stage=st))
        a.pixel_burst(dst, a.r, 82, 18, gravity=-6, seed=107)


def _cold_lamp(a):
    """A lamp with nothing in it, held up: the light goes the other way."""
    src, dst = offset(a.caster, 26, -8), a.targets[0]
    if not a.landed:
        _solar_disc(a, src, 6 + 16 * a.w, "#1a1626", "#2c2744", "#0c0a14")
        for i in range(4):
            t = clamp((a.w - i * 0.14) / 0.56)
            if 0 < t < 1:                                     # out of whoever it is held up at, and into the lamp
                a.sprite(offset(between(dst, src, ease(t)), 0, round(sin(t * tau + i) * 14)),
                         pixel_spell_bolt(a.canvas, a.textures, "violet", frame=(i + int(a.w * 8)) % 2))
    else:
        st = min(3, int(a.r * 4))
        a.bg.sprite(offset(dst, 0, -6), mini_ash_plume(a.canvas, a.textures, "onyx", stage=st))
        a.sprite(offset(dst, 0, -4), mini_hex_seal(a.canvas, a.textures, "violet", stage=st))
        a.pixel_burst(dst, a.r, 78, 16, gravity=8, seed=131)


def _wick_lash(a):
    src, dst = a.caster, a.targets[0]
    if not a.landed:
        tip = between(offset(src, 10, -4), dst, ease(a.w))
        a.pixel_streak(offset(src, 10, -4), tip, "#fffef0", "#ffd466", "#b8641c", dots=9)
        a.box(tip, 8, 6, "#fff8d8")
    else:
        a.sprite(offset(dst, 0, -4), mini_hex_seal(a.canvas, a.textures, "gold", stage=min(3, int(a.r * 4))))
        if a.r < 0.36:
            a.sprite(dst, white_flare(a.canvas, a.textures, 0, 42, theme="gold"))
        a.pixel_burst(dst, a.r, 76, 14, gravity=10, seed=109)


def _knuckle_crush(a):
    dst = a.targets[0]
    if not a.landed:
        y = round(-76 * (1.0 - ease(a.w)))
        a.sprite(offset(dst, 0, y), mini_boulder_rise(a.canvas, a.textures, stage=0 if a.w < 0.6 else 1))
        a.box(offset(dst, 0, 26), round(22 + 24 * a.w), 6, "#282018")
    else:
        a.sprite(offset(dst, 0, 22), mini_stone_crack(a.canvas, a.textures, stage=min(3, int(a.r * 4))))
        if a.r < 0.72:
            a.bg.sprite(offset(dst, 0, 26), shockwave_dust(a.canvas, a.textures, int(a.r * 5) % 3,
                                                           round(40 + 68 * ease(a.r / 0.72)), 15, theme="gold"))
        if a.r < 0.34:
            a.sprite(dst, white_flare(a.canvas, a.textures, 0, 48, theme="gold"))
        a.pixel_burst(dst, a.r, 108, 22, gravity=24, seed=113)


def _seal_grip(a):
    dst = a.targets[0]
    if not a.landed:
        r_now = round(64 - 28 * ease(a.w))
        _ring_ticks(a, offset(dst, 0, 24), r_now, round(r_now * 0.36), 14, "#7ee0b4", size=4, phase=a.w * 1.4)
        a.sprite(offset(dst, 0, -2), mini_hex_seal(a.canvas, a.textures, "sage", stage=min(2, int(a.w * 3))))
    else:
        st = min(3, 1 + int(a.r * 3))
        a.sprite(offset(dst, 0, -2), silk_strand_lash(a.canvas, a.textures, "sage", stage=min(2, st - 1)))
        a.sprite(offset(dst, 0, -2), mini_hex_seal(a.canvas, a.textures, "sage", stage=st))
        a.bg.sprite(offset(dst, 0, 26), plasma_ring(a.canvas, a.textures, 1, 34, 11, theme="tide"))


def _tomb_fang(a):
    dst = a.targets[0]
    if not a.landed:
        p = between(offset(a.caster, 14, -4), dst, ease(a.w))
        a.pixel_streak(offset(a.caster, 14, -4), p, "#fff4cc", "#d4b068", "#483a54", dots=5)
        a.sprite(offset(dst, 0, -6), mini_venom_fang(a.canvas, a.textures, stage=0))
    else:
        st = 1 if a.r < 0.45 else 2
        a.sprite(offset(dst, 0, -2), mini_venom_fang(a.canvas, a.textures, stage=st))
        a.bg.sprite(offset(dst, 0, 4), mini_ash_plume(a.canvas, a.textures, "ash", stage=min(3, int(a.r * 4))))
        if a.r < 0.30:
            a.sprite(dst, white_flare(a.canvas, a.textures, 0, 38, theme="gold"))
        a.pixel_burst(dst, a.r, 84, 16, gravity=16, seed=127)


def _gilded_pounce(a):
    src, dst = a.caster, a.targets[0]
    if not a.landed:
        arc = round(-42 * sin(a.w * tau * 0.5))
        cur = offset(between(src, dst, ease(a.w)), 0, arc)
        a.pixel_streak(offset(src, 10, 0), cur, "#fff4cc", "#d8aa4a", "#583c1c", dots=7)
        a.sprite(cur, pixel_slash_arc(a.canvas, a.textures, "gold", angle=0, stage=0))
    else:
        a.sprite(offset(dst, 0, -4), pixel_slash_arc(a.canvas, a.textures, "gold", angle=0, stage=1 if a.r < 0.42 else 2))
        a.sprite(offset(dst, -6, 6), pixel_slash_arc(a.canvas, a.textures, "amber", angle=1, stage=1 if a.r < 0.50 else 2))
        if a.r < 0.32:
            a.sprite(dst, white_flare(a.canvas, a.textures, 0, 44, theme="gold"))
        a.pixel_burst(dst, a.r, 98, 18, gravity=20, seed=131)


# ── The Pallbearer Boss (6 moves) ──

def _stone_slam(a):
    dst = a.targets[0]
    if not a.landed:
        y = round(-90 * (1.0 - ease(a.w)))
        a.sprite(offset(dst, 0, y), mini_boulder_rise(a.canvas, a.textures, stage=0))
    else:
        a.sprite(offset(dst, 0, 22), mini_stone_crack(a.canvas, a.textures, stage=min(3, int(a.r * 4))))
        a.bg.sprite(offset(dst, 0, 26), shockwave_dust(a.canvas, a.textures, int(a.r * 5) % 3,
                                                       round(46 + 76 * ease(a.r)), 16, theme="gold"))
        if a.r < 0.36:
            a.sprite(dst, white_flare(a.canvas, a.textures, 0, 52, theme="gold"))
        a.pixel_burst(dst, a.r, 114, 24, gravity=22, seed=137)


def _ash_censer(a):
    src = a.caster
    for n, dst in enumerate(a.targets):
        if not a.landed:
            t = clamp((a.w - n * 0.08) / 0.85)
            if t > 0:
                pt = offset(between(offset(src, 18, -6), dst, ease(t)), 0, round(sin(t * 7 + n) * 10))
                a.sprite(pt, mini_ash_plume(a.canvas, a.textures, "ash", stage=min(2, int(t * 3))))
        else:
            st = min(3, int(a.r * 4))
            a.sprite(offset(dst, -6, 0), mini_ash_plume(a.canvas, a.textures, "ash", stage=st))
            if a.r < 0.38:
                a.sprite(dst, white_flare(a.canvas, a.textures, n % 3, 36, theme="fire"))
            a.pixel_burst(dst, a.r, 76, 14, gravity=-4, seed=139 + n * 5)


def _solar_seal(a):
    src = a.caster
    t = clamp(a.w * 0.5 + a.r * 0.5)
    rad = round(84 * (1.0 - ease(t) * 0.65))
    _ring_ticks(a, src, rad, round(rad * 0.72), 16, "#ffae3e" if t < 0.65 else "#fff6cc", size=6, phase=t * 2.2)
    _solar_disc(a, src, 8 + 26 * ease(t), "#9c2e12", "#ff962e", "#fff6cc")
    a.canvas.create_rectangle(round(src[0]) - 6, 0, round(src[0]) + 6, round(src[1] + 24),
                              fill="#ffae3e", stipple="gray25", outline="", tags=a.tags)


def _buried_sun(a):
    src = a.caster
    if not a.landed:
        # Splitting solar nova builds right inside the sarcophagus seam.
        grow = ease(a.w)
        _solar_disc(a, src, 16 + 78 * grow, "#a82e12", "#ff962e", "#fff8d4", stipple="gray50")
        for i in range(12):
            ang = (i / 12) * tau + a.w * 0.8
            tip = offset(src, cos(ang) * (36 + 110 * grow), sin(ang) * (36 + 110 * grow))
            a.pixel_streak(src, tip, "#fff8d4", "#ffaa38", "#9c2810", dots=6)
    else:
        # Massive solar flare floods every party member!
        fade = 1.0 - a.r
        if a.r < 0.72:
            _solar_disc(a, src, 62 + 88 * ease(a.r / 0.72), "#c83812", "#ffa83e", "#fff8dc",
                        stipple="gray50" if a.r < 0.35 else "gray25")
            for i in range(10):
                ang = (i / 10) * tau + a.r * 1.1
                tip = offset(src, cos(ang) * (90 + 180 * ease(a.r)), sin(ang) * (60 + 110 * ease(a.r)))
                a.pixel_streak(src, tip, "#fffef0", "#ffc448", "#c83e14", dots=8)
        for n, dst in enumerate(a.targets):
            if a.r < 0.55:
                a.pixel_streak(src, dst, "#fffef0", "#ffc448", "#c83e14", dots=12)
                a.sprite(dst, white_flare(a.canvas, a.textures, n % 3, round(58 * fade + 16), theme="fire"))
            if a.r < 0.84:
                a.bg.sprite(offset(dst, 0, 26), plasma_ring(a.canvas, a.textures, n % 3,
                                                            round(38 + 66 * ease(a.r / 0.84)), 14, theme="fire"))
            a.pixel_burst(dst, a.r, 118, 22, gravity=12, seed=149 + n * 7)


def _twin_crush(a):
    dst = a.targets[0]
    if not a.landed:
        gap = round(74 * (1.0 - ease(a.w)))
        a.sprite(offset(dst, -gap - 12, -2), mini_boulder_rise(a.canvas, a.textures, stage=0))
        a.sprite(offset(dst, gap + 12, -2), mini_boulder_rise(a.canvas, a.textures, stage=0))
    else:
        st = 1 if a.r < 0.45 else 2
        a.sprite(offset(dst, -12, -2), pixel_slash_arc(a.canvas, a.textures, "amber", angle=0, stage=st))
        a.sprite(offset(dst, 12, -2), pixel_slash_arc(a.canvas, a.textures, "gold", angle=1, stage=st))
        if a.r < 0.42:
            a.sprite(dst, white_flare(a.canvas, a.textures, 0, 58, theme="gold"))
        a.bg.sprite(offset(dst, 0, 26), shockwave_dust(a.canvas, a.textures, int(a.r * 5) % 3,
                                                       round(52 + 80 * ease(a.r)), 16, theme="gold"))
        a.pixel_burst(dst, a.r, 128, 26, gravity=22, seed=151)


def _choir_hush(a):
    src, dst = a.caster, a.targets[0]
    if not a.landed:
        for i in range(3):
            t = clamp((a.w - i * 0.16) / 0.65)
            if 0 < t < 1:
                pt = between(offset(src, 14, -10), dst, ease(t))
                _ring_ticks(a, pt, 12 + 12 * t, 18 + 14 * t, 10, "#c888f8", size=4, phase=t * 2.0)
    else:
        st = min(3, int(a.r * 4))
        _ring_ticks(a, between(offset(src, 14, -10), dst, 0.55), round(38 + 34 * ease(a.r)), round(44 + 28 * ease(a.r)),
                    16, "#b468ec", size=4, phase=a.r * 1.4)
        a.sprite(offset(dst, 0, -4), mini_hex_seal(a.canvas, a.textures, "violet", stage=st))
        _ring_ticks(a, dst, round(18 + 44 * ease(a.r)), round(22 + 44 * ease(a.r)), 14, "#e6c8ff", size=4)
        a.pixel_burst(dst, a.r, 68, 12, gravity=-4, seed=157)


# ── Velakanta Mobs (8 moves) ──

def _sunken_toll(a):
    src, dst = a.caster, a.targets[0]
    if not a.landed:
        for i in range(3):
            t = clamp((a.w - i * 0.16) / 0.62)
            if 0 < t < 1:
                pt = between(offset(src, 10, 4), dst, ease(t))
                _ring_ticks(a, pt, 10 + 18 * t, 18 + 20 * t, 12, "#5ce2ff" if i % 2 == 0 else "#d4c068", size=4)
    else:
        a.sprite(offset(dst, 0, -4), mini_hex_seal(a.canvas, a.textures, "tide", stage=min(3, int(a.r * 4))))
        a.bg.sprite(offset(dst, 0, 24), plasma_ring(a.canvas, a.textures, int(a.r * 6) % 3,
                                                    round(32 + 54 * ease(a.r)), 12, theme="tide"))
        a.pixel_burst(dst, a.r, 78, 14, gravity=8, seed=163)


def _cold_echo(a):
    src, dst = a.caster, a.targets[0]
    if not a.landed:
        for i in range(2):
            t = clamp((a.w - i * 0.20) / 0.72)
            if 0 < t < 1:
                pt = offset(between(src, dst, ease(t)), 0, -14 + i * 24)
                a.sprite(pt, mini_gale_blade(a.canvas, a.textures, "tide", stage=i % 2))
    else:
        if a.r < 0.40:
            a.sprite(dst, white_flare(a.canvas, a.textures, 0, 46, theme="star"))
        a.sprite(dst, water_splash_burst(a.canvas, a.textures, "mist", stage=min(3, int(a.r * 4))))
        a.pixel_burst(dst, a.r, 86, 16, gravity=10, seed=167)


def _amphora_slam(a):
    dst = a.targets[0]
    if not a.landed:
        arc = round(-54 * sin(a.w * tau * 0.5))
        cur = offset(between(offset(a.caster, 12, -8), dst, ease(a.w)), 0, arc)
        a.box(cur, 14, 14, "#a6522e")
        a.box(offset(cur, -2, -2), 8, 6, "#e89856")
    else:
        st = min(3, int(a.r * 4))
        a.sprite(offset(dst, 0, 12), water_splash_burst(a.canvas, a.textures, "tide", stage=st))
        a.sprite(offset(dst, 0, 22), mini_stone_crack(a.canvas, a.textures, stage=st))
        a.bg.sprite(offset(dst, 0, 26), shockwave_dust(a.canvas, a.textures, 1, round(36 + 58 * ease(a.r)), 14, theme="gold"))
        a.pixel_burst(dst, a.r, 100, 20, gravity=24, seed=173)


def _silt_surge(a):
    src, dst = a.caster, a.targets[0]
    if not a.landed:
        wx = between(offset(src, 18, 12), dst, ease(a.w))[0]
        _wave_wall(a, wx, dst[1] + 6, 46, "#1c241e", "#4e5638", "#9eb298")
    else:
        st = min(3, int(a.r * 4))
        a.sprite(offset(dst, 0, 8), mini_mist_puff(a.canvas, a.textures, "mist", stage=st))
        a.bg.sprite(offset(dst, 0, 26), plasma_ring(a.canvas, a.textures, 0, round(34 + 54 * ease(a.r)), 12, theme="tide"))
        a.pixel_burst(dst, a.r, 82, 16, gravity=16, seed=179)


def _quay_lash(a):
    dst = a.targets[0]
    st = 0 if not a.landed else (1 if a.r < 0.45 else 2)
    a.sprite(offset(dst, -6, -2), silk_strand_lash(a.canvas, a.textures, "venom", stage=st))
    if a.landed:
        if a.r < 0.34:
            a.sprite(dst, white_flare(a.canvas, a.textures, 0, 40, theme="tide"))
        a.sprite(offset(dst, 0, 6), water_splash_burst(a.canvas, a.textures, "tide", stage=min(3, int(a.r * 4))))
        a.pixel_burst(dst, a.r, 90, 18, gravity=18, seed=181)


def _lamp_lure(a):
    src, dst = a.caster, a.targets[0]
    if not a.landed:
        pt = offset(between(offset(src, 16, -8), dst, ease(a.w)), 0, round(-18 * sin(a.w * tau)))
        _solar_disc(a, pt, 8 + 10 * abs(sin(a.w * 6)), "#1c5a82", "#62dcff", "#ebfcff")
    else:
        if a.r < 0.45:
            a.sprite(dst, white_flare(a.canvas, a.textures, 0, 52, theme="tide"))
        _ring_ticks(a, dst, round(16 + 44 * ease(a.r)), round(16 + 32 * ease(a.r)), 12, "#62dcff", size=4)
        a.bg.sprite(offset(dst, 0, 26), plasma_ring(a.canvas, a.textures, 1, round(30 + 48 * ease(a.r)), 12, theme="onyx"))


def _boat_hook_thrust(a):
    src, dst = a.caster, a.targets[0]
    if not a.landed:
        tip = between(offset(src, 18, -4), dst, ease(a.w))
        a.pixel_streak(offset(src, 18, -4), tip, "#ffffff", "#a8e6ff", "#385c78", dots=10)
        a.box(tip, 10, 4, "#e8fbff")
    else:
        a.sprite(offset(dst, -6, -2), pixel_slash_arc(a.canvas, a.textures, "steel", angle=0, stage=1 if a.r < 0.42 else 2))
        if a.r < 0.34:
            a.sprite(dst, white_flare(a.canvas, a.textures, 0, 44, theme="tide"))
        a.pixel_burst(dst, a.r, 98, 18, gravity=16, seed=191)


def _undertow_sweep(a):
    dst = a.targets[0]
    if not a.landed:
        r_now = round(68 - 30 * ease(a.w))
        a.bg.sprite(offset(dst, 0, 26), plasma_ring(a.canvas, a.textures, int(a.w * 6) % 3, r_now, 14, theme="tide"))
    else:
        st = min(3, int(a.r * 4))
        a.sprite(offset(dst, 0, -4), water_splash_burst(a.canvas, a.textures, "tide", stage=st))
        if a.r < 0.36:
            a.sprite(dst, white_flare(a.canvas, a.textures, 0, 44, theme="tide"))
        a.pixel_burst(dst, a.r, 92, 18, gravity=18, seed=193)


# ── The Drowned Colossus Boss (5 moves + staggered) ──

def _gauntlet_slam(a):
    dst = a.targets[0]
    if not a.landed:
        y = round(-98 * (1.0 - ease(a.w)))
        a.sprite(offset(dst, 0, y), mini_boulder_rise(a.canvas, a.textures, stage=0))
        a.box(offset(dst, 0, 26), round(34 + 34 * a.w), 8, "#18242e")
    else:
        st = min(3, int(a.r * 4))
        a.sprite(offset(dst, 0, 20), mini_stone_crack(a.canvas, a.textures, stage=st))
        a.sprite(offset(dst, 0, 4), water_splash_burst(a.canvas, a.textures, "tide", stage=st))
        a.bg.sprite(offset(dst, 0, 26), shockwave_dust(a.canvas, a.textures, int(a.r * 5) % 3,
                                                       round(58 + 90 * ease(a.r)), 18, theme="radiance"))
        if a.r < 0.36:
            a.sprite(dst, white_flare(a.canvas, a.textures, 0, 60, theme="gold"))
        a.pixel_burst(dst, a.r, 134, 28, gravity=24, seed=197)


def _colossus_toll(a):
    src = a.caster
    if not a.landed:
        for i in range(3):
            t = clamp((a.w - i * 0.14) / 0.75)
            if t > 0:
                rx = round(42 + 410 * ease(t))
                ry = round(26 + 96 * ease(t))
                _ring_ticks(a, src, rx, ry, 28, "#5ce2ff" if i % 2 == 0 else "#e0c46c", size=6, phase=t * 0.4)
    else:
        for i in range(2):
            rx = round(140 + (i * 110 + 180) * ease(a.r))
            ry = round(54 + (i * 34 + 62) * ease(a.r))
            _ring_ticks(a, src, rx, ry, 28, "#5ce2ff" if i == 0 else "#e0c46c", size=6, phase=a.r * 0.6)
        for n, dst in enumerate(a.targets):
            a.sprite(offset(dst, 0, -4), mini_hex_seal(a.canvas, a.textures, "tide", stage=min(3, int(a.r * 4))))
            if a.r < 0.42:
                a.sprite(dst, white_flare(a.canvas, a.textures, n % 3, 44, theme="tide"))
            a.bg.sprite(offset(dst, 0, 26), plasma_ring(a.canvas, a.textures, n % 3,
                                                        round(36 + 64 * ease(a.r)), 14, theme="tide"))
            a.pixel_burst(dst, a.r, 90, 16, gravity=8, seed=199 + n * 7)


def _censer_deluge(a):
    src = a.caster
    x_min = min(p[0] for p in a.targets)
    x_max = max(p[0] for p in a.targets)
    y_mid = sum(p[1] for p in a.targets) / len(a.targets)
    if not a.landed:
        wx = between((src[0] + 60, y_mid), (x_min - 24, y_mid), ease(a.w))[0]
        _wave_wall(a, wx, y_mid, 128, "#164462", "#2c92be", "#dcffff")
    else:
        wx = x_min + (x_max - x_min + 90) * ease(min(1.0, a.r * 1.35))
        if a.r < 0.72:
            _wave_wall(a, wx, y_mid, 120, "#164462", "#34a4cf", "#ebfcff")
        for n, dst in enumerate(a.targets):
            st = min(3, int(a.r * 4))
            a.sprite(offset(dst, 0, -2), water_splash_burst(a.canvas, a.textures, "tide", stage=st))
            a.bg.sprite(offset(dst, -6, 6), mini_mist_puff(a.canvas, a.textures, "mist", stage=st))
            a.pixel_burst(dst, a.r, 98, 20, gravity=18, seed=211 + n * 5)


def _red_windup(a):
    src = a.caster
    t = clamp(a.w * 0.5 + a.r * 0.5)
    rad = round(108 * (1.0 - ease(t) * 0.62))
    _ring_ticks(a, src, rad, round(rad * 0.70), 20, "#ff483a" if t > 0.35 else "#ffae3e", size=6, phase=-t * 2.4)
    _solar_disc(a, src, 12 + 30 * ease(t), "#8c1a18", "#ff6832", "#fff4c8")
    for n in range(4):
        ang = t * 4.5 + n * (tau / 4)
        a.box(offset(src, cos(ang) * rad, sin(ang) * rad * 0.70), 6, 6, "#fff4c8")


def _red_surge(a):
    src = a.caster
    x_min = min(p[0] for p in a.targets)
    x_max = max(p[0] for p in a.targets)
    y_mid = sum(p[1] for p in a.targets) / len(a.targets)
    if not a.landed:
        grow = ease(a.w)
        _solar_disc(a, offset(src, 0, 12), 20 + 68 * grow, "#a81e1a", "#ff722c", "#fff4c8")
        wx = between((src[0] + 64, y_mid), (x_min - 18, y_mid), grow)[0]
        _wave_wall(a, wx, y_mid, 146, "#4a0c12", "#d83424", "#fff0be")
    else:
        wx = x_min - 36 + (x_max - x_min + 130) * ease(min(1.0, a.r * 1.15))
        if a.r < 0.78:
            _wave_wall(a, wx, y_mid, 146, "#580e14", "#ff6428", "#fff6cc")
        for n, dst in enumerate(a.targets):
            if a.r < 0.56:
                cw = round(34 - a.r * 40)
                if cw > 4:
                    # Seamless roaring SNES pixel flame pillar tapering smoothly upward.
                    dx_p = round(dst[0])
                    base_y = round(dst[1] + 28)
                    for step in range(26):
                        sy = base_y - step * 8
                        tw = max(4, round(cw * (1.0 - step * 0.028)))
                        jitter = round(sin(a.r * 18 + step * 0.55 + n) * 2) * 2
                        a.canvas.create_rectangle(dx_p + jitter - tw, sy - 8, dx_p + jitter + tw, sy,
                                                  fill="#d82820" if step > 10 else "#ff6828",
                                                  stipple="gray50" if step > 16 else "gray75", outline="", tags=a.tags)
                        if tw >= 8:
                            a.canvas.create_rectangle(dx_p + jitter - tw // 2, sy - 8, dx_p + jitter + tw // 2, sy,
                                                      fill="#fff4c8", stipple="gray75" if step > 14 else "", outline="", tags=a.tags)
                a.sprite(dst, white_flare(a.canvas, a.textures, n % 3, 56, theme="fire"))
            if a.r < 0.84:
                a.bg.sprite(offset(dst, 0, 26), plasma_ring(a.canvas, a.textures, n % 3,
                                                            round(42 + 72 * ease(a.r / 0.84)), 15, theme="fire"))
            a.pixel_burst(dst, a.r, 128, 26, gravity=12, seed=223 + n * 11)


def _staggered(a):
    src = a.caster
    st = min(3, int((a.w * 0.4 + a.r * 0.6) * 4))
    a.sprite(offset(src, 0, 12), water_splash_burst(a.canvas, a.textures, "mist", stage=st))
    a.bg.sprite(offset(src, 0, 32), shockwave_dust(a.canvas, a.textures, st % 3, round(54 + 62 * ease(a.r)), 14, theme="tide"))
    a.pixel_burst(src, a.r, 88, 16, gravity=20, seed=229)


_ROPE_PAL = ("#211522", "#a8601f", "#e8a04c", "#fff0cc")
_DUST_PAL = ("#4a3a28", "#8d7850", "#dccb9c", "#fff6dc")

ENEMY_SKILL_CUES: dict[str, EnemySkillCue] = {
    # The Drovers' Road: a Rustler, and the Drover (drover_fx.py)
    "trip_rope": EnemySkillCue(drover_fx.trip_rope, 820, 340, _ROPE_PAL, shake=6, lunge=False, name="Trip Rope"),
    "long_lash": EnemySkillCue(drover_fx.long_lash, 840, 420, _ROPE_PAL, shake=8, lunge=False, name="Long Lash"),
    "lasso": EnemySkillCue(drover_fx.lasso, 1500, 980, _ROPE_PAL, shake=5, lunge=False, name="Lasso"),
    "haul": EnemySkillCue(drover_fx.haul, 1080, 380, _ROPE_PAL, shake=11, lunge=False, name="Haul In"),
    "loose_rope": EnemySkillCue(drover_fx.loose_rope, 900, 300, _ROPE_PAL, lunge=False, self_cast=True, name="Loose Rope"),
    "round_up": EnemySkillCue(drover_fx.round_up, 1300, 650, _DUST_PAL, lunge=False, self_cast=True, name="Round Up"),
    "stampede": EnemySkillCue(drover_fx.stampede, 1700, 720, _DUST_PAL, shake=14, lunge=False, name="Stampede"),
    "scattered": EnemySkillCue(drover_fx.scattered, 1200, 300, _DUST_PAL, lunge=False, self_cast=True, name="Birds Scatter"),
    "whistle": EnemySkillCue(drover_fx.whistle, 1700, 500, _DUST_PAL, lunge=False, self_cast=True, name="Whistle"),
    "wrench_off": EnemySkillCue(drover_fx.wrench_off, 1000, 500, _ROPE_PAL, lunge=False, self_cast=True, name="Take a Wheel Off"),
    "cart_wheel": EnemySkillCue(drover_fx.cart_wheel, 1250, 620, _DUST_PAL, shake=13, lunge=False, name="Cart Wheel"),
    # Keepers' Tomb mobs (8)
    "solar_carapace": EnemySkillCue(_solar_carapace, 920, 440, _SOLAR_PAL, shake=8, name="Solar Carapace"),
    "rending_horn": EnemySkillCue(_rending_horn, 760, 300, _IVORY_PAL, shake=9, name="Rending Horn"),
    "buried_flame": EnemySkillCue(_buried_flame, 900, 420, _SOLAR_PAL, shake=7, name="Buried Flame"),
    "wick_lash": EnemySkillCue(_wick_lash, 800, 340, _IVORY_PAL, shake=6, name="Wick Lash"),
    "knuckle_crush": EnemySkillCue(_knuckle_crush, 860, 380, _IVORY_PAL, shake=12, name="Knuckle Crush"),
    "seal_grip": EnemySkillCue(_seal_grip, 840, 360, _JADE_PAL, shake=5, name="Seal Grip"),
    "tomb_fang": EnemySkillCue(_tomb_fang, 760, 300, _HOUND_PAL, shake=8, name="Tomb Fang"),
    "gilded_pounce": EnemySkillCue(_gilded_pounce, 780, 310, _HOUND_PAL, shake=9, name="Gilded Pounce"),
    # The Pallbearer boss (6)
    "stone_slam": EnemySkillCue(_stone_slam, 880, 380, _IVORY_PAL, shake=12, name="Stone Slam"),
    "ash_censer": EnemySkillCue(_ash_censer, 940, 420, _ASH_PAL, shake=6, atmosphere=True, name="Ash Censer"),
    "solar_seal": EnemySkillCue(_solar_seal, 960, 480, _SOLAR_PAL, shake=5, lunge=False, self_cast=True, name="Solar Split"),
    "buried_sun": EnemySkillCue(_buried_sun, 1280, 560, _SOLAR_PAL, shake=18, lunge=False, atmosphere=True, name="Buried Sun"),
    "twin_crush": EnemySkillCue(_twin_crush, 900, 380, _IVORY_PAL, shake=14, name="Twin Crush"),
    "choir_hush": EnemySkillCue(_choir_hush, 880, 380, _CHOIR_PAL, shake=6, lunge=False, name="Choir Hush"),
    # Velakanta mobs (8)
    "sunken_toll": EnemySkillCue(_sunken_toll, 880, 390, _BELL_PAL, shake=6, lunge=False, name="Sunken Toll"),
    "cold_echo": EnemySkillCue(_cold_echo, 840, 360, _CYAN_PAL, shake=6, name="Cold Echo"),
    "amphora_slam": EnemySkillCue(_amphora_slam, 860, 380, _SILT_PAL, shake=12, name="Amphora Slam"),
    "silt_surge": EnemySkillCue(_silt_surge, 860, 380, _SILT_PAL, shake=7, name="Silt Surge"),
    "quay_lash": EnemySkillCue(_quay_lash, 780, 300, _VENOM_CYAN, shake=8, name="Quay Lash"),
    "lamp_lure": EnemySkillCue(_lamp_lure, 860, 390, _CYAN_PAL, shake=5, lunge=False, name="Lamp Lure"),
    "boat_hook_thrust": EnemySkillCue(_boat_hook_thrust, 760, 300, _STEEL_TIDE, shake=10, name="Boat-Hook Thrust"),
    "undertow_sweep": EnemySkillCue(_undertow_sweep, 860, 360, _CYAN_PAL, shake=8, name="Undertow Sweep"),
    # The climb to the Headwaters (8): the same strokes, in river stone and snow water
    "true_up": EnemySkillCue(_knuckle_crush, 880, 380, _RIVER_PAL, shake=13, name="True Up"),
    "stone_dust": EnemySkillCue(_silt_surge, 860, 380, _RIVER_PAL, shake=5, name="Stone Dust"),
    "cold_lamp": EnemySkillCue(_cold_lamp, 900, 420, _EMBERLESS, shake=5, name="Cold Lamp"),
    "crook": EnemySkillCue(_boat_hook_thrust, 760, 300, _RIVER_PAL, shake=9, name="Crook"),
    "hush": EnemySkillCue(_sunken_toll, 880, 390, _SPATE_PAL, shake=5, lunge=False, name="Hush"),
    "rivers_part": EnemySkillCue(_cold_echo, 840, 360, _SPATE_PAL, shake=6, lunge=False, name="The River's Part"),
    "break_over": EnemySkillCue(_undertow_sweep, 860, 360, _SPATE_PAL, shake=10, name="Break Over"),
    "snowmelt": EnemySkillCue(_seal_grip, 860, 380, _SPATE_PAL, shake=6, name="Snowmelt"),
    # The Drowned Colossus boss (5 + staggered)
    "gauntlet_slam": EnemySkillCue(_gauntlet_slam, 920, 400, _IVORY_PAL, shake=16, name="Bell-Gauntlet Slam"),
    "colossus_toll": EnemySkillCue(_colossus_toll, 1080, 480, _BELL_PAL, shake=10, lunge=False, atmosphere=True, name="Sunken Toll"),
    "censer_deluge": EnemySkillCue(_censer_deluge, 1060, 460, _CYAN_PAL, shake=12, lunge=False, atmosphere=True, name="Censer Deluge"),
    "red_windup": EnemySkillCue(_red_windup, 980, 490, _RED_NIGHT, shake=6, lunge=False, self_cast=True, name="Red Night Gather"),
    "red_surge": EnemySkillCue(_red_surge, 1340, 560, _RED_NIGHT, shake=20, lunge=False, atmosphere=True, name="Red Night Surge"),
    "staggered": EnemySkillCue(_staggered, 820, 320, _CYAN_PAL, shake=8, lunge=False, self_cast=True, name="Staggered"),
}


class EnemySkillFX:
    TAG = "enemy_skill_fx_layer"

    def __init__(self, canvas):
        self.canvas = canvas
        self.cue: EnemySkillCue | None = None
        self.fx_id: str | None = None
        self.textures: dict = {}
        self.attacker = 0
        self.targets: tuple[int, ...] = ()

    @property
    def active(self):
        return self.cue is not None

    @property
    def duration_ms(self):
        return self.cue.duration_ms if self.cue else 0

    @property
    def contact_ms(self):
        return self.cue.contact_ms if self.cue else 0

    def start(self, fx_id, attacker, targets):
        cue = ENEMY_SKILL_CUES.get(fx_id)
        if cue is None:
            self.cue = self.fx_id = None
            return False
        self.fx_id = fx_id
        self.cue = cue
        self.attacker = attacker
        self.targets = tuple(targets)
        return True

    def clear(self):
        self.canvas.delete(self.TAG)
        self.cue = self.fx_id = None
        self.targets = ()

    def draw(self, scene, elapsed):
        cue = self.cue
        if cue is None:
            return
        elapsed_ms = elapsed * 1000.0
        c = self.canvas
        c.delete(self.TAG)
        windup = clamp(elapsed_ms / cue.contact_ms) if cue.contact_ms else 1.0
        hit_ms = elapsed_ms - cue.contact_ms
        release = clamp(hit_ms / max(1, cue.duration_ms - cue.contact_ms))
        landed = hit_ms >= 0

        recoil = cue.shake * (1.0 - clamp(hit_ms / 240.0)) if landed and cue.shake else 0.0
        dx = round(sin(hit_ms * 0.09) * recoil)
        dy = round(cos(hit_ms * 0.11) * recoil * 0.5)
        scene._position_battlefield(dx, dy)

        caster = offset(scene.enemy_positions[self.attacker], dx, dy)
        if cue.self_cast:
            pts = [caster]
        else:
            pts = [offset(scene._party_position(i), dx, dy) for i in self.targets if 0 <= i < len(scene.model.party)]
        if not pts:
            return

        tags = (scene.TAG, self.TAG, "battle_fx")
        if cue.atmosphere:
            tint = cue.palette[0] if not landed else (cue.palette[2] if hit_ms < 90 else cue.palette[1])
            c.create_rectangle(0, 0, 960, 318, fill=tint, outline="",
                               stipple="gray50" if (landed and hit_ms < 90) else "gray25",
                               tags=(scene.TAG, self.TAG, "battle_atmosphere"))
        elif landed and cue.shake >= 12 and 0 <= hit_ms < 75:
            c.create_rectangle(0, 0, 960, 318, fill=cue.palette[2], outline="",
                               stipple="gray25", tags=(scene.TAG, self.TAG, "battle_atmosphere"))
        art = Art(c, tags, cue.palette, caster, pts, windup, release, landed,
                  bg=None, textures=self.textures, clamp_y=(0, 321), caster_home=caster)
        art.bg = art
        cue.draw(art)
        c.tag_raise("battle_ui")


def draw_preview(canvas, tag, fx_id, elapsed_ms, caster, targets, textures, *, clamp_y=(149, 405), box_x=(223, 737)):
    """Render an enemy signature FX cue inside the T-menu EnemyMoveLab viewport (or full-width sims)."""
    cue = ENEMY_SKILL_CUES.get(fx_id)
    if cue is None:
        return None
    windup = clamp(elapsed_ms / cue.contact_ms) if cue.contact_ms else 1.0
    hit_ms = elapsed_ms - cue.contact_ms
    release = clamp(hit_ms / max(1, cue.duration_ms - cue.contact_ms))
    landed = hit_ms >= 0
    pts = [caster] if cue.self_cast else list(targets)
    tags = (tag, "lab_enemy_fx")
    if cue.atmosphere:
        tint = cue.palette[0] if not landed else (cue.palette[2] if hit_ms < 90 else cue.palette[1])
        canvas.create_rectangle(box_x[0], clamp_y[0], box_x[1], clamp_y[1], fill=tint, outline="",
                                stipple="gray50" if (landed and hit_ms < 90) else "gray25", tags=tags)
    art = Art(canvas, tags, cue.palette, caster, pts, windup, release, landed,
              bg=None, textures=textures, clamp_y=clamp_y, caster_home=caster)
    art.bg = art
    cue.draw(art)
    return cue
