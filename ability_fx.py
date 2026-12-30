"""Lightweight Bayer-dithered pixel-art FX cues for regular abilities & magic.

Plays directly on the live battlefield in 680-1000 ms (no blackouts, no solo
party fade, no sky hijack). Shared by BattleScene and the T-menu Abilities tab.
"""
from dataclasses import dataclass
from math import cos, sin, tau
from typing import Callable

from ability_textures import (
    mini_ash_plume,
    mini_astral_wave,
    mini_band_wrap,
    mini_beacon_spark,
    mini_boulder_rise,
    mini_dust_brace,
    mini_ember_wave,
    mini_eye_focus,
    mini_flint_burst,
    mini_fox_wisp,
    mini_gale_blade,
    mini_halo_pillar,
    mini_hex_seal,
    mini_holy_cross,
    mini_ice_spike,
    mini_iron_shield,
    mini_knife_throw,
    mini_lunar_crescent,
    mini_mirror_shard,
    mini_mist_puff,
    mini_oath_ribbon,
    mini_sigil_ring,
    mini_stone_crack,
    mini_sword_drop,
    mini_sword_wheel,
    mini_venom_fang,
    mini_ward_buckler,
    pixel_slash_arc,
    pixel_spell_bolt,
    silk_strand_lash,
    water_splash_burst,
)
from crescendo_art import Art, between, clamp, ease, offset
from crescendo_textures import plasma_ring, shockwave_dust, white_flare


@dataclass(frozen=True)
class AbilityCue:
    draw: Callable[[Art], None]
    duration_ms: int
    contact_ms: int
    palette: tuple[str, str, str, str]
    shake: int = 0
    lunge: int = 0
    job: str = "Seer"
    target_kind: str = "single enemy"  # "single enemy", "all enemies", "single ally", "party"
    name: str = ""


# ── Seer (Ondastela / Blue Stone — 7 moves) ──

def _seer_foretell(a):
    foe = a.targets[0]
    st = min(3, int((a.w * 0.6 + a.r * 0.4) * 4.0))
    if not a.landed:
        a.sprite(offset(foe, 0, -6), mini_sigil_ring(a.canvas, a.textures, "star", stage=min(2, int(a.w * 3))))
    else:
        a.sprite(offset(foe, 0, -6), mini_sigil_ring(a.canvas, a.textures, "star", stage=st))
        if a.r < 0.36:
            a.sprite(offset(foe, 0, -6), white_flare(a.canvas, a.textures, 0, 34, theme="star"))


def _seer_mind_flare(a):
    foe = a.targets[0]
    if not a.landed:
        p = between(offset(a.caster, -18, -6), foe, ease(a.w))
        a.sprite(p, pixel_spell_bolt(a.canvas, a.textures, "violet", frame=int(a.w * 6) % 2))
    else:
        if a.r < 0.42:
            a.sprite(offset(foe, 0, -4), white_flare(a.canvas, a.textures, int(a.r * 6) % 3, 46, theme="onyx"))
        a.pixel_burst(foe, a.r, 82, 16, gravity=10, seed=11)


def _seer_starfall_omen(a):
    foe = a.targets[0]
    if not a.landed:
        a.sprite(offset(foe, 0, -56), mini_sigil_ring(a.canvas, a.textures, "star", stage=min(2, int(a.w * 3))))
        for i in range(3):
            t = clamp((a.w - 0.25 - i * 0.14) / 0.50)
            if 0 < t < 1:
                st_pt = offset(foe, 34 - i * 26, -78)
                cur = between(st_pt, foe, ease(t))
                a.pixel_streak(between(st_pt, foe, max(0.0, t - 0.35)), cur, "#ffffff", "#a8dcff", "#386ad8", dots=5)
                a.box(cur, 6, 6, "#ffffff")
    else:
        if a.r < 0.48:
            a.sprite(offset(foe, 0, -4), white_flare(a.canvas, a.textures, int(a.r * 6) % 3, 52, theme="star"))
        if a.r < 0.78:
            a.bg.sprite(offset(foe, 0, 28), plasma_ring(a.canvas, a.textures, int(a.r * 6) % 3,
                                                        round(34 + 62 * ease(a.r / 0.78)), 13, theme="star"))
        a.pixel_burst(foe, a.r, 98, 22, gravity=14, seed=17)


def _seer_lunar_drop(a):
    foe = a.targets[0]
    if not a.landed:
        y_off = round(-82 * (1.0 - ease(a.w)))
        a.sprite(offset(foe, 0, y_off - 8), mini_lunar_crescent(a.canvas, a.textures, stage=0 if a.w < 0.6 else 1))
    else:
        if a.r < 0.40:
            a.sprite(offset(foe, 0, -2), mini_lunar_crescent(a.canvas, a.textures, stage=2))
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 56, theme="star"))
        if a.r < 0.80:
            a.bg.sprite(offset(foe, 0, 28), plasma_ring(a.canvas, a.textures, int(a.r * 5) % 3,
                                                        round(38 + 72 * ease(a.r / 0.80)), 14, theme="tide"))
        a.pixel_burst(foe, a.r, 108, 22, gravity=16, seed=23)


def _seer_forewarn(a):
    ally = a.targets[0]
    st = 0 if not a.landed else (1 if a.r < 0.55 else 2)
    a.sprite(offset(ally, -18, -2), mini_ward_buckler(a.canvas, a.textures, "star", stage=st))
    if a.landed:
        for i in range(5):
            rise = clamp(a.r * 1.4 - i * 0.12)
            if 0 < rise < 1:
                a.box(offset(ally, -12 + sin(rise * 5 + i) * 14, 18 - rise * 56), 4, 4, "#e8f8ff")


def _seer_twist_of_fate(a):
    foe = a.targets[0]
    if not a.landed:
        a.sprite(offset(foe, 0, -4), mini_sigil_ring(a.canvas, a.textures, "violet", stage=min(2, int(a.w * 3))))
    else:
        st = min(3, 1 + int(a.r * 3))
        a.sprite(offset(foe, 0, -4), mini_sigil_ring(a.canvas, a.textures, "violet", stage=st))
        a.sprite(offset(foe, 0, -4), mini_sigil_ring(a.canvas, a.textures, "star", stage=3 - min(2, int(a.r * 2))))
        a.pixel_burst(foe, a.r, 76, 14, gravity=8, seed=29)


def _seer_prophecy(a):
    foe = a.targets[0]
    if not a.landed:
        a.sprite(offset(foe, 0, -52), mini_sigil_ring(a.canvas, a.textures, "star", stage=min(2, int(a.w * 3))))
    else:
        a.sprite(offset(foe, 0, -52), mini_sigil_ring(a.canvas, a.textures, "star", stage=3 if a.r > 0.5 else 2))
        if a.r < 0.55:
            a.pixel_streak(offset(foe, 0, -52), offset(foe, 0, 18), "#ffffff", "#b8e4ff", "#4476dc", dots=9)
        if a.r < 0.36:
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 48, theme="star"))


# ── Tidecaller (Ondastela / Blue Stone — 7 moves) ──

def _tide_party_wave(a, theme="tide", spring=False):
    st = min(3, int((a.w * 0.4 + a.r * 0.7) * 4.0))
    for n, p in enumerate(a.targets):
        if a.landed:
            a.sprite(offset(p, 0, -4), water_splash_burst(a.canvas, a.textures, theme, stage=st))
            if spring and a.r < 0.34:
                a.sprite(offset(p, 0, -10), white_flare(a.canvas, a.textures, n % 3, 40, theme="tide"))
            if a.r < 0.80:
                a.bg.sprite(offset(p, 0, 28), plasma_ring(a.canvas, a.textures, n % 3,
                                                          round(32 + (56 if spring else 42) * ease(a.r / 0.80)),
                                                          12, theme="tide"))
        else:
            dy = round(-10 * sin(a.w * tau * 0.5))
            a.bg.box(offset(p, 16 - a.w * 28, 22 + dy), 4, 4, "#a8f0ff")


def _tide_rolling_tide(a):
    _tide_party_wave(a, "tide", spring=False)


def _tide_spring_tide(a):
    _tide_party_wave(a, "tide", spring=True)


def _tide_undertow(a):
    foe = a.targets[0]
    if not a.landed:
        r_now = round(68 - 32 * ease(a.w))
        a.bg.sprite(offset(foe, 0, 28), plasma_ring(a.canvas, a.textures, int(a.w * 6) % 3, r_now, 14, theme="tide"))
    else:
        st = min(3, int(a.r * 4))
        a.sprite(offset(foe, 0, -6), water_splash_burst(a.canvas, a.textures, "tide", stage=st))
        if a.r < 0.36:
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 44, theme="tide"))
        a.pixel_burst(foe, a.r, 88, 18, gravity=18, seed=31)


def _tide_rinse(a):
    ally = a.targets[0]
    if not a.landed:
        for i in range(6):
            t = clamp(a.w * 1.3 - i * 0.10)
            if 0 < t < 1:
                a.box(offset(ally, -18 + i * 7, -44 + t * 66), 4, 6, "#c8f4ff")
    else:
        if a.r < 0.44:
            a.sprite(offset(ally, 0, -6), white_flare(a.canvas, a.textures, 0, 38, theme="tide"))
        a.bg.sprite(offset(ally, 0, 28), plasma_ring(a.canvas, a.textures, int(a.r * 5) % 3,
                                                   round(28 + 42 * ease(a.r)), 11, theme="tide"))


def _tide_swell(a):
    for n, p in enumerate(a.targets):
        st = min(3, int((a.w * 0.35 + a.r * 0.65) * 4))
        a.bg.sprite(offset(p, 0, 8), mini_mist_puff(a.canvas, a.textures, "tide", stage=st))
        if a.landed:
            for i in range(4):
                rise = clamp(a.r * 1.35 - i * 0.12)
                if 0 < rise < 1:
                    a.box(offset(p, -12 + i * 8, 22 - rise * 52), 4, 4, "#e6fbff")


def _tide_ebb(a):
    ally = a.targets[0]
    st = min(3, int((a.w * 0.4 + a.r * 0.6) * 4))
    a.sprite(offset(ally, 0, 0), water_splash_burst(a.canvas, a.textures, "mist", stage=st))
    if a.landed:
        a.bg.sprite(offset(ally, 0, 28), plasma_ring(a.canvas, a.textures, 1,
                                                   round(28 + 44 * ease(a.r)), 11, theme="tide"))


def _tide_sea_mist(a):
    st = min(3, int((a.w * 0.4 + a.r * 0.6) * 4))
    for n, p in enumerate(a.targets):
        drift = round(-14 * a.r + n * 6)
        a.bg.sprite(offset(p, drift, 4), mini_mist_puff(a.canvas, a.textures, "mist", stage=st))
        if a.landed:
            for i in range(4):
                a.box(offset(p, -20 + i * 14, -8 + sin(a.r * 6 + i) * 10), 4, 2, "#dff8ff")


# ── Corsair (Ondastela / Blue Stone — 7 moves) ──

def _corsair_cutlass_cut(a):
    foe = a.targets[0]
    if not a.landed:
        a.sprite(offset(foe, 10, -2), pixel_slash_arc(a.canvas, a.textures, "steel", angle=0, stage=0))
    else:
        st = 1 if a.r < 0.42 else 2
        a.sprite(offset(foe, 4, 0), pixel_slash_arc(a.canvas, a.textures, "steel", angle=0, stage=st))
        if a.r < 0.30:
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 38, theme="star"))
        a.pixel_burst(foe, a.r, 78, 14, gravity=18, seed=41)


def _corsair_bearing(a):
    foe = a.targets[0]
    st = min(3, int((a.w * 0.5 + a.r * 0.5) * 4))
    a.sprite(offset(foe, 0, -4), mini_sigil_ring(a.canvas, a.textures, "gold", stage=st))
    if a.landed and a.r < 0.32:
        a.sprite(offset(foe, 0, -4), white_flare(a.canvas, a.textures, 0, 34, theme="gold"))


def _corsair_salt_spark(a):
    foe = a.targets[0]
    if not a.landed:
        p = between(offset(a.caster, -18, -6), foe, ease(a.w))
        a.sprite(p, pixel_spell_bolt(a.canvas, a.textures, "tide", frame=int(a.w * 6) % 2))
    else:
        if a.r < 0.40:
            a.sprite(foe, white_flare(a.canvas, a.textures, 1, 46, theme="tide"))
        a.pixel_burst(foe, a.r, 84, 18, gravity=14, seed=43)


def _corsair_boarding_lunge(a):
    foe = a.targets[0]
    if not a.landed:
        a.pixel_streak(offset(a.caster, -12, 4), offset(foe, 18, 0), "#e8fbff", "#66c2dc", "#1d4e68", dots=7)
        if a.w > 0.55:
            a.sprite(offset(foe, 8, -2), pixel_slash_arc(a.canvas, a.textures, "tide", angle=1, stage=0))
    else:
        st = 1 if a.r < 0.42 else 2
        a.sprite(offset(foe, 4, -4), pixel_slash_arc(a.canvas, a.textures, "tide", angle=1, stage=st))
        if a.r < 0.32:
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 44, theme="tide"))
        a.pixel_burst(foe, a.r, 94, 18, gravity=18, seed=47)


def _corsair_sea_brace(a):
    ally = a.targets[0]
    st = 0 if not a.landed else (1 if a.r < 0.55 else 2)
    a.sprite(offset(ally, -18, -2), mini_ward_buckler(a.canvas, a.textures, "gold", stage=st))
    if a.landed and a.r < 0.36:
        a.sprite(offset(ally, -18, -2), white_flare(a.canvas, a.textures, 0, 32, theme="gold"))


def _corsair_rake(a):
    foe = a.targets[0]
    if not a.landed:
        a.sprite(offset(foe, 8, -2), pixel_slash_arc(a.canvas, a.textures, "steel", angle=0, stage=0))
    else:
        a.sprite(offset(foe, 4, -2), pixel_slash_arc(a.canvas, a.textures, "steel", angle=0, stage=1 if a.r < 0.4 else 2))
        if a.r >= 0.16:
            a.sprite(offset(foe, 4, -2), pixel_slash_arc(a.canvas, a.textures, "gold", angle=1, stage=1 if a.r < 0.58 else 2))
        if a.r < 0.30 or (0.18 <= a.r < 0.36):
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 44, theme="gold"))
        a.pixel_burst(foe, a.r, 102, 20, gravity=18, seed=53)


def _corsair_admirals_cut(a):
    foe = a.targets[0]
    if not a.landed:
        a.sprite(offset(foe, 14, -2), pixel_slash_arc(a.canvas, a.textures, "gold", angle=2, stage=0))
    else:
        st = 1 if a.r < 0.46 else 2
        a.sprite(offset(foe, 4, 0), pixel_slash_arc(a.canvas, a.textures, "gold", angle=2, stage=st))
        if a.r < 0.36:
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 56, theme="gold"))
        if a.r < 0.78:
            a.bg.sprite(offset(foe, 0, 28), shockwave_dust(a.canvas, a.textures, int(a.r * 5) % 3,
                                                           round(48 + 74 * ease(a.r / 0.78)), 16, theme="radiance"))
        a.pixel_burst(foe, a.r, 120, 26, gravity=18, seed=59)


# ── Weaver (Noktakoro / Black Stone — 7 moves) ──

def _weaver_read_the_strand(a):
    foe = a.targets[0]
    if not a.landed:
        a.pixel_streak(offset(a.caster, -14, -8), foe, "#f6eeff", "#b890f0", "#462878", dots=8)
    a.sprite(offset(foe, 0, -4), mini_sigil_ring(a.canvas, a.textures, "onyx", stage=min(3, int((a.w * 0.5 + a.r * 0.5) * 4))))


def _weaver_black_thread(a):
    if len(a.targets) >= 2:
        p0, p1 = a.targets[0], a.targets[-1]
        a.pixel_streak(p0, p1, "#f6eeff", "#a87ce8", "#3a1e68", dots=10)
    for n, foe in enumerate(a.targets):
        a.sprite(offset(foe, 0, -4), silk_strand_lash(a.canvas, a.textures, "onyx", stage=0 if not a.landed else (1 if a.r < 0.5 else 2)))
        if a.landed and a.r < 0.34:
            a.sprite(foe, white_flare(a.canvas, a.textures, n % 3, 38, theme="onyx"))


def _weaver_onyx_lash(a):
    foe = a.targets[0]
    st = 0 if not a.landed else (1 if a.r < 0.45 else 2)
    a.sprite(offset(foe, 4, -2), silk_strand_lash(a.canvas, a.textures, "onyx", stage=st))
    if a.landed:
        if a.r < 0.34:
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 44, theme="onyx"))
        a.pixel_burst(foe, a.r, 92, 18, gravity=12, seed=61)


def _weaver_weft_snare(a):
    foe = a.targets[0]
    if not a.landed:
        a.bg.sprite(offset(foe, 0, 28), plasma_ring(a.canvas, a.textures, int(a.w * 5) % 3,
                                                    round(66 - 30 * ease(a.w)), 14, theme="onyx"))
    a.sprite(offset(foe, 0, -4), silk_strand_lash(a.canvas, a.textures, "violet", stage=0 if not a.landed else (1 if a.r < 0.55 else 2)))
    if a.landed:
        a.bg.sprite(offset(foe, 0, 28), plasma_ring(a.canvas, a.textures, 1, 36, 11, theme="onyx"))


def _weaver_hush(a):
    foe = a.targets[0]
    a.sprite(offset(foe, 0, -4), mini_hex_seal(a.canvas, a.textures, "violet", stage=min(3, int((a.w * 0.45 + a.r * 0.55) * 4))))
    if a.landed and a.r < 0.34:
        a.sprite(foe, white_flare(a.canvas, a.textures, 0, 36, theme="onyx"))


def _weaver_tether_pact(a):
    if len(a.targets) >= 2:
        a.pixel_streak(a.targets[0], a.targets[-1], "#fff4ff", "#d4a8f4", "#5c3498", dots=8)
    for n, p in enumerate(a.targets):
        a.sprite(offset(p, 0, -4), mini_hex_seal(a.canvas, a.textures, "onyx", stage=min(3, int((a.w * 0.4 + a.r * 0.6) * 4))))
        if a.landed and a.r < 0.78:
            a.bg.sprite(offset(p, 0, 28), plasma_ring(a.canvas, a.textures, n % 3, round(30 + 42 * ease(a.r / 0.78)), 11, theme="onyx"))


def _weaver_closing_verse(a):
    for n, foe in enumerate(a.targets):
        if not a.landed:
            a.pixel_streak(offset(foe, -28 + n * 16, -54), foe, "#f8f0ff", "#b884f0", "#3a1e68", dots=6)
            a.sprite(offset(foe, 0, -4), silk_strand_lash(a.canvas, a.textures, "onyx", stage=0))
        else:
            if a.r < 0.40:
                a.sprite(foe, white_flare(a.canvas, a.textures, n % 3, 52, theme="onyx"))
            a.sprite(offset(foe, 0, -2), silk_strand_lash(a.canvas, a.textures, "violet", stage=1 if a.r < 0.45 else 2))
            if a.r < 0.78:
                a.bg.sprite(offset(foe, 0, 28), plasma_ring(a.canvas, a.textures, n % 3, round(36 + 64 * ease(a.r / 0.78)), 13, theme="onyx"))
            a.pixel_burst(foe, a.r, 108, 20, gravity=12, seed=67 + n * 7)


# ── Sollers (Noktakoro / Black Stone — 7 moves) ──

def _sollers_knife_flick(a):
    foe = a.targets[0]
    if not a.landed:
        p = between(offset(a.caster, -16, -4), foe, ease(a.w))
        a.sprite(p, mini_knife_throw(a.canvas, a.textures, "steel", frame=int(a.w * 6) % 2))
    else:
        if a.r < 0.34:
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 36, theme="star"))
        a.pixel_burst(foe, a.r, 72, 12, gravity=16, seed=71)


def _sollers_pilfer(a):
    foe = a.targets[0]
    if not a.landed:
        a.sprite(foe, mini_knife_throw(a.canvas, a.textures, "gold", frame=0))
    else:
        if a.r < 0.36:
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 36, theme="gold"))
        for i in range(4):
            t = clamp(a.r * 1.4 - i * 0.14)
            if 0 < t < 1:
                p = offset(between(foe, a.caster, ease(t)), 0, -24 * sin(t * tau * 0.5))
                a.box(p, 4, 4, "#ffe48c")


def _sollers_smoke_spark(a):
    foe = a.targets[0]
    st = min(3, int((a.w * 0.4 + a.r * 0.6) * 4))
    if not a.landed:
        a.sprite(between(offset(a.caster, -16, -4), foe, ease(a.w)),
                 pixel_spell_bolt(a.canvas, a.textures, "gold", frame=int(a.w * 6) % 2))
    else:
        a.sprite(offset(foe, 0, -4), mini_ash_plume(a.canvas, a.textures, "soot", stage=st))
        if a.r < 0.36:
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 44, theme="gold"))
        a.pixel_burst(foe, a.r, 84, 16, gravity=12, seed=73)


def _sollers_backstab(a):
    foe = a.targets[0]
    if not a.landed:
        a.pixel_streak(offset(a.caster, -12, 4), offset(foe, -22, -4), "#fff0f4", "#a852b8", "#241038", dots=8)
    else:
        a.sprite(offset(foe, -4, -2), pixel_slash_arc(a.canvas, a.textures, "crimson", angle=0, stage=1 if a.r < 0.42 else 2))
        if a.r < 0.34:
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 48, theme="onyx"))
        a.pixel_burst(foe, a.r, 102, 20, gravity=16, seed=79)


def _sollers_smokescreen(a):
    st = min(3, int((a.w * 0.4 + a.r * 0.6) * 4))
    for n, p in enumerate(a.targets):
        a.bg.sprite(offset(p, round(-10 * a.r), 2), mini_ash_plume(a.canvas, a.textures, "soot", stage=st))
        if a.landed:
            a.box(offset(p, -12 + n * 8, -14 - a.r * 24), 4, 4, "#a8f0dc")


def _sollers_venom_edge(a):
    foe = a.targets[0]
    st = 0 if not a.landed else (1 if a.r < 0.45 else 2)
    a.sprite(offset(foe, 0, -4), mini_venom_fang(a.canvas, a.textures, stage=st))
    if a.landed:
        if a.r < 0.32:
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 42, theme="tide"))
        a.pixel_burst(foe, a.r, 90, 18, gravity=22, seed=83)


def _sollers_sleight_of_hand(a):
    foe = a.targets[0]
    if not a.landed:
        for i in range(2):
            t = clamp(a.w * 1.25 - i * 0.25)
            p = offset(between(offset(a.caster, -16, -6), foe, ease(t)), 0, (12 if i else -12) * sin(t * tau * 0.5))
            a.sprite(p, mini_knife_throw(a.canvas, a.textures, "gold", frame=i))
    else:
        a.sprite(offset(foe, 0, -4), mini_sigil_ring(a.canvas, a.textures, "gold", stage=min(3, int(a.r * 4))))


# ── Riqizaurkeis (Noktakoro / Black Stone — 7 moves) ──

def _reliquary_mourners_veil(a):
    ally = a.targets[0]
    st = min(3, int((a.w * 0.4 + a.r * 0.6) * 4))
    a.sprite(offset(ally, -4, -4), mini_hex_seal(a.canvas, a.textures, "ash", stage=st))
    if a.landed:
        for i in range(4):
            a.box(offset(ally, -14 + i * 10, 14 - a.r * 44), 4, 2, "#dfd6ea")


def _reliquary_lid_shut(a):
    for n, p in enumerate(a.targets):
        if a.r < 0.72:
            a.sprite(offset(p, 0, -2), mini_hex_seal(a.canvas, a.textures, "crimson", stage=min(3, int((a.w * 0.4 + a.r * 0.6) * 4))))
        if a.landed and a.r < 0.30:
            a.sprite(offset(p, 0, -2), white_flare(a.canvas, a.textures, n % 3, 32, theme="onyx"))


def _reliquary_retribution(a):
    for n, p in enumerate(a.targets):
        a.sprite(offset(p, 0, -8), mini_hex_seal(a.canvas, a.textures, "crimson", stage=min(3, int((a.w * 0.4 + a.r * 0.6) * 4))))
        if a.landed:
            a.bg.sprite(offset(p, 0, 28), plasma_ring(a.canvas, a.textures, n % 3, round(32 + 52 * ease(a.r)), 12, theme="onyx"))
            for i in range(4):
                a.box(offset(p, -12 + i * 8, 22 - a.r * 58), 4, 4, "#ff8ca8")


def _reliquary_hollow_tithe(a):
    foe = a.targets[0]
    st = min(3, int((a.w * 0.4 + a.r * 0.6) * 4))
    a.sprite(offset(foe, 0, -4), mini_ash_plume(a.canvas, a.textures, "crimson", stage=st))
    if a.landed:
        for i in range(4):
            t = clamp(a.r * 1.35 - i * 0.14)
            if 0 < t < 1:
                a.box(between(foe, a.caster, ease(t)), 4, 4, "#ff7292")


def _reliquary_grave_weight(a):
    foe = a.targets[0]
    y_off = round(-62 * (1.0 - ease(a.w))) if not a.landed else 0
    a.sprite(offset(foe, 0, y_off - 4), mini_hex_seal(a.canvas, a.textures, "ash", stage=min(3, int((a.w * 0.4 + a.r * 0.6) * 4))))
    if a.landed and a.r < 0.78:
        a.bg.sprite(offset(foe, 0, 28), shockwave_dust(a.canvas, a.textures, int(a.r * 5) % 3,
                                                       round(40 + 62 * ease(a.r / 0.78)), 15, theme="onyx"))


def _reliquary_ashen_hush(a):
    st = min(3, int((a.w * 0.4 + a.r * 0.6) * 4))
    for n, foe in enumerate(a.targets):
        a.sprite(offset(foe, 0, -4), mini_ash_plume(a.canvas, a.textures, "ash", stage=st))
        if a.landed and a.r < 0.30:
            a.sprite(offset(foe, 0, -4), white_flare(a.canvas, a.textures, n % 3, 34, theme="onyx"))


def _reliquary_twin_reliquary(a):
    st = min(3, int((a.w * 0.4 + a.r * 0.6) * 4))
    for n, p in enumerate(a.targets):
        a.sprite(offset(p, 0, -4), mini_hex_seal(a.canvas, a.textures, "crimson", stage=st))
        a.sprite(offset(p, 0, -4), mini_hex_seal(a.canvas, a.textures, "onyx", stage=3 - min(2, int(a.r * 2))))
        if a.landed and a.r < 0.78:
            a.bg.sprite(offset(p, 0, 28), plasma_ring(a.canvas, a.textures, n % 3, round(34 + 48 * ease(a.r)), 12, theme="onyx"))


# ── Senbranka (White Stone — 21 moves) ──

# Saint (7)
def _saint_mend(a):
    ally = a.targets[0]
    st = min(3, int((a.w * 0.4 + a.r * 0.6) * 4))
    a.bg.sprite(offset(ally, 0, -24), mini_halo_pillar(a.canvas, a.textures, "gold", stage=st))
    if a.landed and a.r < 0.36:
        a.sprite(offset(ally, 0, -6), mini_holy_cross(a.canvas, a.textures, "ivory", stage=1))


def _saint_vigil_strike(a):
    foe = a.targets[0]
    if not a.landed:
        a.sprite(offset(foe, 10, -2), pixel_slash_arc(a.canvas, a.textures, "gold", angle=0, stage=0))
    else:
        a.sprite(offset(foe, 4, 0), pixel_slash_arc(a.canvas, a.textures, "gold", angle=0, stage=1 if a.r < 0.42 else 2))
        if a.r < 0.32:
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 42, theme="gold"))
        a.pixel_burst(foe, a.r, 86, 16, gravity=16, seed=91)


def _saint_smite(a):
    foe = a.targets[0]
    if not a.landed:
        a.sprite(offset(foe, 0, -48), mini_holy_cross(a.canvas, a.textures, "ivory", stage=0))
    else:
        a.sprite(offset(foe, 0, -4), mini_holy_cross(a.canvas, a.textures, "ivory", stage=min(3, 1 + int(a.r * 3))))
        if a.r < 0.34:
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 52, theme="radiance"))
        if a.r < 0.78:
            a.bg.sprite(offset(foe, 0, 28), plasma_ring(a.canvas, a.textures, 0, round(36 + 64 * ease(a.r / 0.78)), 14, theme="radiance"))
        a.pixel_burst(foe, a.r, 108, 20, gravity=16, seed=97)


def _saint_sanctuary(a):
    ally = a.targets[0]
    st = 0 if not a.landed else (1 if a.r < 0.56 else 2)
    a.bg.sprite(offset(ally, 0, -20), mini_halo_pillar(a.canvas, a.textures, "ivory", stage=st))
    a.sprite(offset(ally, -18, -2), mini_ward_buckler(a.canvas, a.textures, "gold", stage=st))


def _saint_purify(a):
    st = min(3, int((a.w * 0.4 + a.r * 0.6) * 4))
    for n, p in enumerate(a.targets):
        a.sprite(offset(p, 0, -18), mini_holy_cross(a.canvas, a.textures, "ivory", stage=st))
        if a.landed:
            a.box(offset(p, -10 + n * 8, -26 - a.r * 28), 4, 4, "#fffef0")


def _saint_restoration(a):
    ally = a.targets[0]
    st = min(3, int((a.w * 0.4 + a.r * 0.6) * 4))
    a.bg.sprite(offset(ally, 0, -24), mini_halo_pillar(a.canvas, a.textures, "ivory", stage=st))
    if a.landed:
        a.sprite(offset(ally, 0, -10), mini_oath_ribbon(a.canvas, a.textures, "gold", stage=min(2, int(a.r * 3))))
        a.bg.sprite(offset(ally, 0, 28), plasma_ring(a.canvas, a.textures, 1, round(32 + 54 * ease(a.r)), 13, theme="radiance"))


def _saint_benediction(a):
    st = min(3, int((a.w * 0.35 + a.r * 0.65) * 4))
    for n, p in enumerate(a.targets):
        a.bg.sprite(offset(p, 0, -24), mini_halo_pillar(a.canvas, a.textures, "gold", stage=st))
        if a.landed:
            a.sprite(offset(p, 0, -34), mini_holy_cross(a.canvas, a.textures, "ivory", stage=min(3, int(a.r * 4))))
            a.bg.sprite(offset(p, 0, 28), plasma_ring(a.canvas, a.textures, n % 3, round(36 + 56 * ease(a.r)), 13, theme="gold"))


# Ensifer (7)
def _ensifer_drawing_cut(a):
    foe = a.targets[0]
    if not a.landed:
        a.pixel_streak(offset(a.caster, -16, 0), offset(foe, 18, 0), "#ffffff", "#d8ecff", "#486898", dots=8)
    else:
        a.sprite(offset(foe, 4, 0), pixel_slash_arc(a.canvas, a.textures, "steel", angle=2, stage=1 if a.r < 0.42 else 2))
        if a.r < 0.30:
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 40, theme="star"))
        a.pixel_burst(foe, a.r, 82, 14, gravity=16, seed=101)


def _ensifer_sheath_step(a):
    ally = a.targets[0]
    st = 0 if not a.landed else (1 if a.r < 0.55 else 2)
    a.sprite(offset(ally, -12, -2), mini_mirror_shard(a.canvas, a.textures, "ivory", stage=st))
    if a.landed and a.r < 0.65:
        a.bg.sprite(offset(ally, 0, 28), shockwave_dust(a.canvas, a.textures, 0, round(24 + 34 * ease(a.r)), 10, theme="star"))


def _ensifer_edge_mirror(a):
    ally = a.targets[0]
    st = 0 if not a.landed else (1 if a.r < 0.55 else 2)
    a.sprite(offset(ally, -18, -2), mini_mirror_shard(a.canvas, a.textures, "steel", stage=st))
    if a.landed and a.r < 0.36:
        a.sprite(offset(ally, -18, -2), white_flare(a.canvas, a.textures, 0, 34, theme="star"))


def _ensifer_sword_wheel(a):
    foe = a.targets[0]
    st = min(3, int((a.w * 0.45 + a.r * 0.55) * 4))
    a.sprite(offset(foe, 0, -4), mini_sword_wheel(a.canvas, a.textures, stage=st))
    if a.landed:
        if a.r < 0.32:
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 46, theme="star"))
        a.pixel_burst(foe, a.r, 102, 20, gravity=18, seed=107)


def _ensifer_bearers_oath(a):
    ally = a.targets[0]
    st = 0 if not a.landed else (1 if a.r < 0.55 else 2)
    a.sprite(offset(ally, 0, -10), mini_oath_ribbon(a.canvas, a.textures, "gold", stage=st))
    if a.landed and a.r < 0.36:
        a.sprite(offset(ally, 0, -34), white_flare(a.canvas, a.textures, 0, 34, theme="gold"))


def _ensifer_arsenal_fall(a):
    foe = a.targets[0]
    for i in range(3):
        ox = (i - 1) * 18
        if not a.landed:
            t = clamp(a.w * 1.25 - i * 0.16)
            y_off = round(-82 * (1.0 - ease(t)))
            a.sprite(offset(foe, ox, y_off - 8), mini_sword_drop(a.canvas, a.textures, "ivory", frame=i % 2))
        elif a.r < 0.38:
            a.sprite(offset(foe, ox, -6), mini_sword_drop(a.canvas, a.textures, "gold", frame=i % 2))
    if a.landed:
        if a.r < 0.38:
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 52, theme="gold"))
        a.pixel_burst(foe, a.r, 114, 22, gravity=20, seed=109)


def _ensifer_thousand_edges(a):
    for n, foe in enumerate(a.targets):
        for i in range(3):
            ox = (i - 1) * 20
            if not a.landed:
                t = clamp(a.w * 1.3 - (i + n * 0.5) * 0.14)
                y_off = round(-84 * (1.0 - ease(t)))
                a.sprite(offset(foe, ox, y_off - 8),
                         mini_sword_drop(a.canvas, a.textures, "gold" if i == 1 else "ivory", frame=(i + n) % 2))
        if a.landed:
            if a.r < 0.38:
                a.sprite(foe, white_flare(a.canvas, a.textures, n % 3, 52, theme="gold"))
            if a.r < 0.78:
                a.bg.sprite(offset(foe, 0, 28), plasma_ring(a.canvas, a.textures, n % 3, round(36 + 64 * ease(a.r / 0.78)), 13, theme="radiance"))
            a.pixel_burst(foe, a.r, 116, 22, gravity=18, seed=113 + n * 7)


# Warden (7)
def _warden_challenge(a):
    foe = a.targets[0]
    if not a.landed:
        a.pixel_streak(offset(a.caster, -14, -4), foe, "#fff4d0", "#f4aa46", "#7a3812", dots=8)
    a.sprite(offset(foe, 0, -14), mini_beacon_spark(a.canvas, a.textures, "amber", stage=min(3, int((a.w * 0.4 + a.r * 0.6) * 4))))


def _warden_intercept(a):
    ally = a.targets[0]
    st = 0 if not a.landed else (1 if a.r < 0.55 else 2)
    dx_in = round(14 * (1.0 - ease(a.w))) if not a.landed else 0
    a.sprite(offset(ally, -20 + dx_in, 0), mini_iron_shield(a.canvas, a.textures, "amber", stage=st))
    if a.landed and a.r < 0.32:
        a.sprite(offset(ally, -20, -4), white_flare(a.canvas, a.textures, 0, 32, theme="gold"))


def _warden_vigil(a):
    ally = a.targets[0]
    st = 0 if not a.landed else (1 if a.r < 0.55 else 2)
    a.sprite(offset(ally, -18, 0), mini_iron_shield(a.canvas, a.textures, "ivory", stage=st))
    if a.landed and a.r < 0.74:
        a.bg.sprite(offset(ally, 0, 28), plasma_ring(a.canvas, a.textures, 1, round(28 + 42 * ease(a.r)), 11, theme="gold"))


def _warden_reprisal(a):
    foe = a.targets[0]
    if not a.landed:
        a.sprite(offset(foe, 10, -2), pixel_slash_arc(a.canvas, a.textures, "amber", angle=0, stage=0))
    else:
        a.sprite(offset(foe, 4, 0), pixel_slash_arc(a.canvas, a.textures, "amber", angle=0, stage=1 if a.r < 0.42 else 2))
        a.sprite(offset(foe, 0, -10), mini_beacon_spark(a.canvas, a.textures, "amber", stage=min(3, int(a.r * 4))))
        a.pixel_burst(foe, a.r, 98, 18, gravity=16, seed=127)


def _warden_sentrys_call(a):
    st = min(3, int((a.w * 0.4 + a.r * 0.6) * 4))
    cx = sum(p[0] for p in a.targets) / len(a.targets)
    a.bg.sprite((cx, 174), mini_beacon_spark(a.canvas, a.textures, "amber", stage=st))
    for n, p in enumerate(a.targets):
        if a.landed and a.r < 0.78:
            a.bg.sprite(offset(p, 0, 28), plasma_ring(a.canvas, a.textures, n % 3, round(32 + 52 * ease(a.r)), 12, theme="radiance"))


def _warden_vadimon(a):
    st = min(3, int((a.w * 0.4 + a.r * 0.6) * 4))
    for n, p in enumerate(a.targets):
        a.sprite(offset(p, 0, -18), mini_holy_cross(a.canvas, a.textures, "amber", stage=st))
        a.sprite(offset(p, -16, 2), mini_iron_shield(a.canvas, a.textures, "gold", stage=min(2, int((a.w * 0.35 + a.r * 0.65) * 3))))


def _warden_last_watch(a):
    ally = a.targets[0]
    st = 0 if not a.landed else (1 if a.r < 0.55 else 2)
    a.bg.sprite(offset(ally, 0, -10), mini_oath_ribbon(a.canvas, a.textures, "gold", stage=st))
    a.sprite(offset(ally, -18, 2), mini_iron_shield(a.canvas, a.textures, "amber", stage=st))
    if a.landed and a.r < 0.36:
        a.sprite(offset(ally, 0, -28), white_flare(a.canvas, a.textures, 0, 38, theme="gold"))


# ── Unbound (16 starter lessons — steel, flint, stone & hearth) ──

def _unbound_quick_cut(a):
    foe = a.targets[0]
    st = 0 if not a.landed else (1 if a.r < 0.42 else 2)
    a.sprite(offset(foe, 8 if not a.landed else 4, -2), pixel_slash_arc(a.canvas, a.textures, "steel", angle=0, stage=st))
    if a.landed:
        if a.r < 0.28:
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 34, theme="star"))
        a.pixel_burst(foe, a.r, 74, 12, gravity=16, seed=131)


def _unbound_hard_edge(a):
    foe = a.targets[0]
    st = 0 if not a.landed else (1 if a.r < 0.45 else 2)
    a.sprite(offset(foe, 10 if not a.landed else 4, -2), pixel_slash_arc(a.canvas, a.textures, "steel", angle=2, stage=st))
    if a.landed:
        if a.r < 0.34:
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 44, theme="star"))
        if a.r < 0.72:
            a.bg.sprite(offset(foe, 0, 28), shockwave_dust(a.canvas, a.textures, 0, round(38 + 58 * ease(a.r / 0.72)), 14, theme="star"))
        a.pixel_burst(foe, a.r, 94, 16, gravity=18, seed=137)


def _unbound_low_sweep(a):
    foe = a.targets[0]
    st = 0 if not a.landed else (1 if a.r < 0.45 else 2)
    a.sprite(offset(foe, 6, 12), pixel_slash_arc(a.canvas, a.textures, "steel", angle=1, stage=st))
    if a.landed:
        a.bg.sprite(offset(foe, 0, 26), mini_stone_crack(a.canvas, a.textures, stage=min(3, int(a.r * 4))))
        a.pixel_burst(offset(foe, 0, 14), a.r, 88, 16, gravity=22, seed=139)


def _unbound_counter_cut(a):
    foe = a.targets[0]
    if not a.landed:
        a.sprite(offset(a.caster, -14, -4), white_flare(a.canvas, a.textures, 0, 32, theme="gold"))
    else:
        a.sprite(offset(foe, 4, -2), pixel_slash_arc(a.canvas, a.textures, "amber", angle=0, stage=1 if a.r < 0.42 else 2))
        a.sprite(foe, mini_flint_burst(a.canvas, a.textures, "ember", stage=min(3, int(a.r * 4))))
        a.pixel_burst(foe, a.r, 102, 18, gravity=16, seed=149)


def _unbound_last_stand(a):
    foe = a.targets[0]
    if not a.landed:
        a.sprite(offset(foe, 14, 0), mini_ember_wave(a.canvas, a.textures, stage=0))
    else:
        a.sprite(offset(foe, 6, 0), mini_ember_wave(a.canvas, a.textures, stage=min(3, 1 + int(a.r * 3))))
        a.sprite(offset(foe, 2, -2), pixel_slash_arc(a.canvas, a.textures, "amber", angle=2, stage=1 if a.r < 0.45 else 2))
        if a.r < 0.34:
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 56, theme="radiance"))
        if a.r < 0.78:
            a.bg.sprite(offset(foe, 0, 28), shockwave_dust(a.canvas, a.textures, 1, round(46 + 76 * ease(a.r / 0.78)), 16, theme="radiance"))
        a.pixel_burst(foe, a.r, 122, 24, gravity=18, seed=151)


def _unbound_first_aid(a):
    ally = a.targets[0]
    st = 0 if not a.landed else (1 if a.r < 0.52 else 2)
    a.sprite(offset(ally, 0, -10), mini_band_wrap(a.canvas, a.textures, "sage", stage=st))
    if a.landed:
        for i in range(4):
            a.box(offset(ally, -12 + i * 8, 12 - a.r * 46), 4, 4, "#b8f6cc")


def _unbound_field_dress(a):
    ally = a.targets[0]
    st = 0 if not a.landed else (1 if a.r < 0.55 else 2)
    a.sprite(offset(ally, -8, -8), mini_band_wrap(a.canvas, a.textures, "sage", stage=st))
    if a.landed:
        a.sprite(offset(ally, 10, -16), mini_band_wrap(a.canvas, a.textures, "ivory", stage=st))
        a.bg.sprite(offset(ally, 0, 28), plasma_ring(a.canvas, a.textures, 1, round(30 + 48 * ease(a.r)), 12, theme="radiance"))


def _unbound_steady_breath(a):
    ally = a.targets[0]
    a.bg.sprite(offset(ally, 0, 4), mini_mist_puff(a.canvas, a.textures, "mist", stage=min(3, int((a.w * 0.4 + a.r * 0.6) * 4))))
    a.sprite(offset(ally, 0, -12), mini_oath_ribbon(a.canvas, a.textures, "sage", stage=0 if not a.landed else (1 if a.r < 0.55 else 2)))


def _unbound_spark(a):
    foe = a.targets[0]
    if not a.landed:
        a.sprite(between(offset(a.caster, -16, -4), foe, ease(a.w)),
                 pixel_spell_bolt(a.canvas, a.textures, "ember", frame=int(a.w * 6) % 2))
    else:
        a.sprite(foe, mini_flint_burst(a.canvas, a.textures, "ember", stage=min(3, int(a.r * 4))))


def _unbound_flint_burst(a):
    foe = a.targets[0]
    st = min(3, int((a.w * 0.35 + a.r * 0.65) * 4))
    a.sprite(offset(foe, 0, -4), mini_flint_burst(a.canvas, a.textures, "ember", stage=st))
    if a.landed:
        a.pixel_burst(foe, a.r, 94, 18, gravity=16, seed=157)


def _unbound_quarry_echo(a):
    foe = a.targets[0]
    st = min(3, int((a.w * 0.3 + a.r * 0.7) * 4))
    a.bg.sprite(offset(foe, 0, 26), mini_stone_crack(a.canvas, a.textures, stage=st))
    if a.landed:
        if a.r < 0.34 or (0.38 <= a.r < 0.58):
            a.sprite(foe, white_flare(a.canvas, a.textures, 0, 42, theme="radiance"))
        if a.r < 0.78:
            a.bg.sprite(offset(foe, 0, 28), shockwave_dust(a.canvas, a.textures, 0, round(42 + 68 * ease(a.r / 0.78)), 15, theme="radiance"))
        a.pixel_burst(offset(foe, 0, 12), a.r, 108, 22, gravity=24, seed=163)


def _unbound_ember_arc(a):
    foe = a.targets[0]
    st = 0 if not a.landed else min(3, 1 + int(a.r * 3))
    a.sprite(offset(foe, 8 if not a.landed else 4, -2), mini_ember_wave(a.canvas, a.textures, stage=st))
    if a.landed:
        a.sprite(foe, mini_flint_burst(a.canvas, a.textures, "ember", stage=min(3, int(a.r * 4))))
        a.pixel_burst(foe, a.r, 114, 22, gravity=14, seed=167)


def _unbound_cover(a):
    ally = a.targets[0]
    dx_in = round(14 * (1.0 - ease(a.w))) if not a.landed else 0
    st = 0 if not a.landed else (1 if a.r < 0.55 else 2)
    a.sprite(offset(ally, -18 + dx_in, 2), mini_iron_shield(a.canvas, a.textures, "steel", stage=st))
    a.bg.sprite(offset(ally, 0, 20), mini_dust_brace(a.canvas, a.textures, "ivory", stage=st))


def _unbound_read_stance(a):
    foe = a.targets[0]
    if not a.landed:
        a.pixel_streak(offset(a.caster, -14, -4), foe, "#fff8d6", "#ffc656", "#7a3e12", dots=7)
    a.sprite(offset(foe, 0, -6), mini_eye_focus(a.canvas, a.textures, "amber", stage=0 if not a.landed else (1 if a.r < 0.55 else 2)))


def _unbound_hold_line(a):
    ally = a.targets[0]
    st = 0 if not a.landed else (1 if a.r < 0.55 else 2)
    a.bg.sprite(offset(ally, 0, 20), mini_dust_brace(a.canvas, a.textures, "amber", stage=st))
    a.sprite(offset(ally, -18, 0), mini_iron_shield(a.canvas, a.textures, "ivory", stage=st))


def _unbound_sleepers_ward(a):
    ally = a.targets[0]
    st = 0 if not a.landed else (1 if a.r < 0.55 else 2)
    a.bg.sprite(offset(ally, 0, 20), mini_dust_brace(a.canvas, a.textures, "ash", stage=st))
    a.sprite(offset(ally, 0, -6), mini_hex_seal(a.canvas, a.textures, "ash", stage=min(3, int((a.w * 0.4 + a.r * 0.6) * 4))))


# ── Legacy / Elemental / Archived Lessons (29 moves — 108/108 complete!) ──

def _seer_glimpse(a):
    foe = a.targets[0]
    a.sprite(offset(foe, 0, -4), mini_eye_focus(a.canvas, a.textures, "star", stage=0 if not a.landed else (1 if a.r < 0.5 else 2)))


def _seer_farseal(a):
    ally = a.targets[0]
    a.sprite(offset(ally, 0, -4), mini_sigil_ring(a.canvas, a.textures, "star", stage=min(3, int((a.w * 0.4 + a.r * 0.6) * 4))))


def _seer_echo_glass(a):
    foe = a.targets[0]
    st = 0 if not a.landed else (1 if a.r < 0.5 else 2)
    a.sprite(offset(foe, 0, -4), mini_mirror_shard(a.canvas, a.textures, "star", stage=st))
    if a.landed:
        a.pixel_burst(foe, a.r, 94, 16, gravity=12, seed=173)


def _seer_premonition(a):
    ally = a.targets[0]
    st = 0 if not a.landed else (1 if a.r < 0.55 else 2)
    a.sprite(offset(ally, -14, -4), mini_mirror_shard(a.canvas, a.textures, "violet", stage=st))
    if a.landed:
        a.bg.sprite(offset(ally, 0, 28), plasma_ring(a.canvas, a.textures, 0, round(28 + 40 * ease(a.r)), 11, theme="star"))


def _seer_star_thread(a):
    foe = a.targets[0]
    if not a.landed:
        a.pixel_streak(offset(a.caster, -14, -6), foe, "#ffffff", "#a8dcff", "#386ad8", dots=8)
    a.sprite(offset(foe, 0, -4), silk_strand_lash(a.canvas, a.textures, "star", stage=0 if not a.landed else (1 if a.r < 0.45 else 2)))
    if a.landed:
        a.pixel_burst(foe, a.r, 92, 16, gravity=10, seed=179)


def _seer_destiny_mark(a):
    foe = a.targets[0]
    a.sprite(offset(foe, 0, -4), mini_sigil_ring(a.canvas, a.textures, "violet", stage=min(3, int((a.w * 0.4 + a.r * 0.6) * 4))))
    if a.landed and a.r < 0.36:
        a.sprite(foe, mini_eye_focus(a.canvas, a.textures, "star", stage=1))


def _seer_moon_pulse(a):
    foe = a.targets[0]
    if not a.landed:
        a.sprite(offset(foe, 0, -14), mini_lunar_crescent(a.canvas, a.textures, stage=0))
    else:
        a.sprite(offset(foe, 0, -4), mini_astral_wave(a.canvas, a.textures, "star", stage=min(3, int(a.r * 4))))
        a.pixel_burst(foe, a.r, 114, 22, gravity=10, seed=181)


def _seer_veil_sight(a):
    ally = a.targets[0]
    st = min(3, int((a.w * 0.4 + a.r * 0.6) * 4))
    a.sprite(offset(ally, 0, -6), mini_astral_wave(a.canvas, a.textures, "violet", stage=st))
    a.sprite(offset(ally, 0, -6), mini_eye_focus(a.canvas, a.textures, "star", stage=min(2, int(a.r * 3))))


def _seer_final_omen(a):
    foe = a.targets[0]
    st = min(3, int((a.w * 0.35 + a.r * 0.65) * 4))
    a.sprite(offset(foe, 0, -6), mini_astral_wave(a.canvas, a.textures, "violet", stage=st))
    if a.landed:
        a.sprite(offset(foe, 0, -6), mini_holy_cross(a.canvas, a.textures, "star", stage=min(3, int(a.r * 4))))
        if a.r < 0.78:
            a.bg.sprite(offset(foe, 0, 28), plasma_ring(a.canvas, a.textures, 0, round(42 + 78 * ease(a.r / 0.78)), 15, theme="star"))
        a.pixel_burst(foe, a.r, 134, 26, gravity=12, seed=191)


def _seer_gale(a):
    foe = a.targets[0]
    a.sprite(offset(foe, 14 if not a.landed else 0, -2), mini_gale_blade(a.canvas, a.textures, "gale", stage=min(3, int((a.w * 0.4 + a.r * 0.6) * 4))))
    if a.landed:
        a.pixel_burst(foe, a.r, 88, 16, gravity=8, seed=193)


def _seer_mist_ray(a):
    foe = a.targets[0]
    if not a.landed:
        a.sprite(between(offset(a.caster, -16, -4), foe, ease(a.w)),
                 pixel_spell_bolt(a.canvas, a.textures, "mist", frame=int(a.w * 6) % 2))
    else:
        a.sprite(offset(foe, 0, -4), mini_mist_puff(a.canvas, a.textures, "mist", stage=min(3, int(a.r * 4))))


def _seer_star_pulse(a):
    foe = a.targets[0]
    a.sprite(offset(foe, 0, -4), mini_astral_wave(a.canvas, a.textures, "star", stage=min(3, int((a.w * 0.4 + a.r * 0.6) * 4))))
    if a.landed:
        a.pixel_burst(foe, a.r, 108, 20, gravity=10, seed=197)


def _seer_dream_tide(a):
    foe = a.targets[0]
    st = min(3, int((a.w * 0.35 + a.r * 0.65) * 4))
    a.sprite(offset(foe, 0, -4), mini_astral_wave(a.canvas, a.textures, "violet", stage=st))
    if a.landed:
        a.sprite(offset(foe, 0, 2), water_splash_burst(a.canvas, a.textures, "violet", stage=min(3, int(a.r * 4))))


def _seer_astral_flood(a):
    foe = a.targets[0]
    st = min(3, int((a.w * 0.35 + a.r * 0.65) * 4))
    a.bg.sprite(offset(foe, 0, -4), mini_astral_wave(a.canvas, a.textures, "star", stage=st))
    if a.landed:
        a.sprite(offset(foe, 0, -2), water_splash_burst(a.canvas, a.textures, "star", stage=min(3, int(a.r * 4))))
        if a.r < 0.78:
            a.bg.sprite(offset(foe, 0, 28), plasma_ring(a.canvas, a.textures, 0, round(44 + 80 * ease(a.r / 0.78)), 16, theme="star"))
        a.pixel_burst(foe, a.r, 132, 26, gravity=12, seed=199)


def _sollers_feint(a):
    foe = a.targets[0]
    a.sprite(offset(foe, 0, -4), mini_eye_focus(a.canvas, a.textures, "gold", stage=0 if not a.landed else (1 if a.r < 0.5 else 2)))


def _sollers_shadowstep(a):
    ally = a.targets[0]
    a.bg.sprite(offset(ally, 0, 4), mini_ash_plume(a.canvas, a.textures, "soot", stage=min(3, int((a.w * 0.4 + a.r * 0.6) * 4))))


def _sollers_cutpurse_mark(a):
    foe = a.targets[0]
    a.sprite(offset(foe, 0, -4), mini_sigil_ring(a.canvas, a.textures, "crimson", stage=min(3, int((a.w * 0.4 + a.r * 0.6) * 4))))


def _sollers_stitch_up(a):
    ally = a.targets[0]
    a.sprite(offset(ally, 0, -10), mini_band_wrap(a.canvas, a.textures, "sage", stage=0 if not a.landed else (1 if a.r < 0.55 else 2)))


def _sollers_fox_fire(a):
    foe = a.targets[0]
    if not a.landed:
        a.sprite(between(offset(a.caster, -16, -4), foe, ease(a.w)), mini_fox_wisp(a.canvas, a.textures, "ember", frame=int(a.w * 6) % 2))
    else:
        a.sprite(offset(foe, 0, -4), mini_fox_wisp(a.canvas, a.textures, "crimson", frame=int(a.r * 6) % 2))
        a.pixel_burst(foe, a.r, 98, 18, gravity=10, seed=211)


def _saint_litany(a):
    ally = a.targets[0]
    st = min(3, int((a.w * 0.4 + a.r * 0.6) * 4))
    a.bg.sprite(offset(ally, 0, -20), mini_halo_pillar(a.canvas, a.textures, "ivory", stage=st))
    a.sprite(offset(ally, 0, -12), mini_oath_ribbon(a.canvas, a.textures, "gold", stage=min(2, int(a.r * 3))))


def _saint_votive_flame(a):
    foe = a.targets[0]
    if not a.landed:
        a.sprite(between(offset(a.caster, -16, -6), foe, ease(a.w)), mini_fox_wisp(a.canvas, a.textures, "gold", frame=int(a.w * 6) % 2))
    else:
        a.sprite(offset(foe, 0, -4), mini_fox_wisp(a.canvas, a.textures, "amber", frame=int(a.r * 6) % 2))
        a.sprite(foe, white_flare(a.canvas, a.textures, 0, 42, theme="gold"))


def _weaver_silkbolt(a):
    foe = a.targets[0]
    if not a.landed:
        a.sprite(between(offset(a.caster, -16, -4), foe, ease(a.w)), pixel_spell_bolt(a.canvas, a.textures, "onyx", frame=int(a.w * 6) % 2))
    else:
        a.sprite(offset(foe, 0, -4), silk_strand_lash(a.canvas, a.textures, "onyx", stage=1 if a.r < 0.45 else 2))


def _weaver_winter_weft(a):
    foe = a.targets[0]
    st = min(3, int((a.w * 0.4 + a.r * 0.6) * 4))
    a.sprite(offset(foe, 0, -4), mini_ice_spike(a.canvas, a.textures, "frost", stage=st))
    if a.landed:
        a.pixel_burst(foe, a.r, 98, 18, gravity=16, seed=223)


def _reliquary_open_grave(a):
    foe = a.targets[0]
    st = min(3, int((a.w * 0.35 + a.r * 0.65) * 4))
    a.bg.sprite(offset(foe, 0, 26), mini_stone_crack(a.canvas, a.textures, stage=st))
    a.sprite(offset(foe, 0, 4), mini_ash_plume(a.canvas, a.textures, "crimson", stage=st))
    if a.landed:
        a.pixel_burst(foe, a.r, 102, 18, gravity=14, seed=227)


def _tidecaller_tide_dart(a):
    foe = a.targets[0]
    if not a.landed:
        a.sprite(between(offset(a.caster, -16, -4), foe, ease(a.w)), pixel_spell_bolt(a.canvas, a.textures, "tide", frame=int(a.w * 6) % 2))
    else:
        a.sprite(offset(foe, 0, -2), water_splash_burst(a.canvas, a.textures, "tide", stage=min(3, int(a.r * 4))))


def _tidecaller_hoarfrost(a):
    foe = a.targets[0]
    st = min(3, int((a.w * 0.35 + a.r * 0.65) * 4))
    a.sprite(offset(foe, 0, -4), mini_ice_spike(a.canvas, a.textures, "frost", stage=st))
    if a.landed:
        a.sprite(foe, white_flare(a.canvas, a.textures, 0, 44, theme="tide"))
        a.pixel_burst(foe, a.r, 102, 20, gravity=16, seed=229)


def _corsair_powder_flash(a):
    foe = a.targets[0]
    if not a.landed:
        a.sprite(offset(foe, 0, -4), mini_fox_wisp(a.canvas, a.textures, "ember", frame=int(a.w * 6) % 2))
    else:
        a.sprite(foe, mini_flint_burst(a.canvas, a.textures, "ember", stage=min(3, int(a.r * 4))))
        a.sprite(offset(foe, 0, -4), mini_ash_plume(a.canvas, a.textures, "soot", stage=min(3, int(a.r * 4))))


def _ensifer_crosswind(a):
    foe = a.targets[0]
    st = min(3, int((a.w * 0.4 + a.r * 0.6) * 4))
    a.sprite(offset(foe, 10 if not a.landed else 0, -2), mini_gale_blade(a.canvas, a.textures, "gale", stage=st))
    if a.landed:
        a.sprite(offset(foe, 4, -2), pixel_slash_arc(a.canvas, a.textures, "steel", angle=0, stage=1 if a.r < 0.42 else 2))


def _warden_bedrock(a):
    foe = a.targets[0]
    st = min(3, int((a.w * 0.35 + a.r * 0.65) * 4))
    a.bg.sprite(offset(foe, 0, 26), mini_stone_crack(a.canvas, a.textures, stage=st))
    a.sprite(offset(foe, 0, 0), mini_boulder_rise(a.canvas, a.textures, stage=st))
    if a.landed:
        a.pixel_burst(offset(foe, 0, 8), a.r, 106, 20, gravity=24, seed=233)


_SEER_PAL = ("#223c7a", "#589ae8", "#b2e6ff", "#ffffff")
_VIOLET_PAL = ("#341c5e", "#8c62d8", "#d4b4ff", "#ffffff")
_TIDE_PAL = ("#12426e", "#38a6d6", "#9ef0fc", "#f6ffff")
_STEEL_PAL = ("#2a4464", "#76b4e4", "#d6f0ff", "#ffffff")
_GOLD_PAL = ("#74441a", "#dca042", "#ffe08c", "#fffff0")
_ONYX_PAL = ("#22123c", "#7e4ac4", "#d4b4ff", "#f8f2ff")
_SOOT_PAL = ("#201d28", "#5c5670", "#b8b0c8", "#ece8f4")
_VENOM_PAL = ("#163c28", "#42aa68", "#9ef4b8", "#f0fff4")
_CRIMSON_PAL = ("#441224", "#a82c54", "#f488a4", "#fff0f4")
_IVORY_PAL = ("#60523e", "#c4b28a", "#f6eed6", "#fffff8")
_AMBER_PAL = ("#582a10", "#c47424", "#ffc656", "#fff8d6")
_EMBER_PAL = ("#4c160e", "#c44418", "#ffa83e", "#fff6c6")
_SAGE_PAL = ("#183e2a", "#48a86c", "#a8f2ba", "#f4fff4")
_FROST_PAL = ("#163a60", "#4eb2e8", "#bcf2ff", "#ffffff")
_GALE_PAL = ("#16443e", "#4ec0a6", "#b2f8e0", "#f6fffa")

ABILITY_CUES: dict[str, AbilityCue] = {
    # Seer (7)
    "seer_foretell": AbilityCue(_seer_foretell, 780, 340, _SEER_PAL, job="Seer", target_kind="single enemy", name="Foretell"),
    "seer_mind_flare": AbilityCue(_seer_mind_flare, 760, 340, _VIOLET_PAL, shake=6, job="Seer", target_kind="single enemy", name="Mind Flare"),
    "seer_starfall_omen": AbilityCue(_seer_starfall_omen, 960, 480, _SEER_PAL, shake=10, job="Seer", target_kind="single enemy", name="Starfall Omen"),
    "seer_lunar_drop": AbilityCue(_seer_lunar_drop, 920, 420, _SEER_PAL, shake=12, job="Seer", target_kind="single enemy", name="Lunar Drop"),
    "seer_forewarn": AbilityCue(_seer_forewarn, 760, 320, _SEER_PAL, job="Seer", target_kind="single ally", name="Forewarn"),
    "seer_twist_of_fate": AbilityCue(_seer_twist_of_fate, 840, 380, _VIOLET_PAL, shake=4, job="Seer", target_kind="single enemy", name="Twist of Fate"),
    "seer_prophecy": AbilityCue(_seer_prophecy, 940, 420, _SEER_PAL, shake=6, job="Seer", target_kind="single enemy", name="Prophecy"),
    # Tidecaller (7)
    "tidecaller_rolling_tide": AbilityCue(_tide_rolling_tide, 920, 420, _TIDE_PAL, job="Tidecaller", target_kind="party", name="Rolling Tide"),
    "tidecaller_undertow": AbilityCue(_tide_undertow, 860, 380, _TIDE_PAL, shake=8, job="Tidecaller", target_kind="single enemy", name="Undertow"),
    "tidecaller_rinse": AbilityCue(_tide_rinse, 760, 340, _TIDE_PAL, job="Tidecaller", target_kind="single ally", name="Rinse"),
    "tidecaller_swell": AbilityCue(_tide_swell, 820, 360, _TIDE_PAL, job="Tidecaller", target_kind="party", name="Swell"),
    "tidecaller_ebb": AbilityCue(_tide_ebb, 780, 340, _TIDE_PAL, job="Tidecaller", target_kind="single ally", name="Ebb"),
    "tidecaller_sea_mist": AbilityCue(_tide_sea_mist, 860, 380, _TIDE_PAL, job="Tidecaller", target_kind="party", name="Sea Mist"),
    "tidecaller_spring_tide": AbilityCue(_tide_spring_tide, 1000, 460, _TIDE_PAL, job="Tidecaller", target_kind="party", name="Spring Tide"),
    # Corsair (7)
    "corsair_cutlass_cut": AbilityCue(_corsair_cutlass_cut, 680, 260, _STEEL_PAL, shake=6, job="Corsair", target_kind="single enemy", name="Cutlass Cut"),
    "corsair_bearing": AbilityCue(_corsair_bearing, 740, 320, _GOLD_PAL, job="Corsair", target_kind="single enemy", name="Bearing"),
    "corsair_salt_spark": AbilityCue(_corsair_salt_spark, 760, 340, _TIDE_PAL, shake=6, job="Corsair", target_kind="single enemy", name="Salt Spark"),
    "corsair_boarding_lunge": AbilityCue(_corsair_boarding_lunge, 800, 340, _TIDE_PAL, shake=10, job="Corsair", target_kind="single enemy", name="Boarding Lunge"),
    "corsair_sea_brace": AbilityCue(_corsair_sea_brace, 760, 320, _GOLD_PAL, job="Corsair", target_kind="single ally", name="Sea Brace"),
    "corsair_rake": AbilityCue(_corsair_rake, 880, 320, _STEEL_PAL, shake=10, job="Corsair", target_kind="single enemy", name="Rake"),
    "corsair_admirals_cut": AbilityCue(_corsair_admirals_cut, 960, 380, _GOLD_PAL, shake=16, job="Corsair", target_kind="single enemy", name="Admiral's Cut"),
    # Weaver (7)
    "weaver_read_the_strand": AbilityCue(_weaver_read_the_strand, 740, 300, _ONYX_PAL, job="Weaver", target_kind="single enemy", name="Read the Strand"),
    "weaver_black_thread": AbilityCue(_weaver_black_thread, 860, 380, _ONYX_PAL, shake=6, job="Weaver", target_kind="all enemies", name="Black Thread"),
    "weaver_onyx_lash": AbilityCue(_weaver_onyx_lash, 760, 320, _ONYX_PAL, shake=8, job="Weaver", target_kind="single enemy", name="Onyx Lash"),
    "weaver_weft_snare": AbilityCue(_weaver_weft_snare, 840, 360, _VIOLET_PAL, shake=6, job="Weaver", target_kind="single enemy", name="Weft Snare"),
    "weaver_hush": AbilityCue(_weaver_hush, 760, 320, _VIOLET_PAL, job="Weaver", target_kind="single enemy", name="Hush"),
    "weaver_tether_pact": AbilityCue(_weaver_tether_pact, 820, 360, _ONYX_PAL, job="Weaver", target_kind="party", name="Tether Pact"),
    "weaver_closing_verse": AbilityCue(_weaver_closing_verse, 980, 440, _ONYX_PAL, shake=14, job="Weaver", target_kind="all enemies", name="Closing Verse"),
    # Sollers (7)
    "sollers_knife_flick": AbilityCue(_sollers_knife_flick, 660, 280, _STEEL_PAL, shake=4, job="Sollers", target_kind="single enemy", name="Knife Flick"),
    "sollers_pilfer": AbilityCue(_sollers_pilfer, 720, 300, _GOLD_PAL, job="Sollers", target_kind="single enemy", name="Steal"),
    "sollers_smoke_spark": AbilityCue(_sollers_smoke_spark, 760, 340, _SOOT_PAL, shake=6, job="Sollers", target_kind="single enemy", name="Smoke Spark"),
    "sollers_backstab": AbilityCue(_sollers_backstab, 800, 320, _CRIMSON_PAL, shake=10, job="Sollers", target_kind="single enemy", name="Backstab"),
    "sollers_smokescreen": AbilityCue(_sollers_smokescreen, 820, 340, _SOOT_PAL, job="Sollers", target_kind="party", name="Smoke Veil"),
    "sollers_venom_edge": AbilityCue(_sollers_venom_edge, 820, 320, _VENOM_PAL, shake=8, job="Sollers", target_kind="single enemy", name="Venom Edge"),
    "sollers_sleight_of_hand": AbilityCue(_sollers_sleight_of_hand, 780, 320, _GOLD_PAL, job="Sollers", target_kind="single enemy", name="Sleight of Hand"),
    # Riqizaurkeis (7)
    "reliquary_mourners_veil": AbilityCue(_reliquary_mourners_veil, 780, 320, _SOOT_PAL, job="Riqizaurkeis", target_kind="single ally", name="Mourner's Veil"),
    "reliquary_lid_shut": AbilityCue(_reliquary_lid_shut, 800, 340, _CRIMSON_PAL, shake=6, job="Riqizaurkeis", target_kind="party", name="Lid Shut"),
    "reliquary_retribution": AbilityCue(_reliquary_retribution, 920, 400, _CRIMSON_PAL, shake=8, job="Riqizaurkeis", target_kind="party", name="Retribution"),
    "reliquary_hollow_tithe": AbilityCue(_reliquary_hollow_tithe, 840, 360, _CRIMSON_PAL, shake=6, job="Riqizaurkeis", target_kind="single enemy", name="Hollow Tithe"),
    "reliquary_grave_weight": AbilityCue(_reliquary_grave_weight, 860, 380, _SOOT_PAL, shake=10, job="Riqizaurkeis", target_kind="single enemy", name="Grave Weight"),
    "reliquary_ashen_hush": AbilityCue(_reliquary_ashen_hush, 900, 380, _SOOT_PAL, job="Riqizaurkeis", target_kind="all enemies", name="Ashen Hush"),
    "reliquary_twin_reliquary": AbilityCue(_reliquary_twin_reliquary, 920, 400, _CRIMSON_PAL, shake=6, job="Riqizaurkeis", target_kind="party", name="Twin Reliquary"),
    # Saint (7)
    "saint_mend": AbilityCue(_saint_mend, 760, 320, _GOLD_PAL, job="Saint", target_kind="single ally", name="Mend"),
    "saint_vigil_strike": AbilityCue(_saint_vigil_strike, 700, 280, _GOLD_PAL, shake=6, job="Saint", target_kind="single enemy", name="Vigil Strike"),
    "saint_smite": AbilityCue(_saint_smite, 840, 360, _IVORY_PAL, shake=10, job="Saint", target_kind="single enemy", name="Smite"),
    "saint_sanctuary": AbilityCue(_saint_sanctuary, 780, 320, _GOLD_PAL, job="Saint", target_kind="single ally", name="Sanctuary"),
    "saint_purify": AbilityCue(_saint_purify, 860, 360, _IVORY_PAL, job="Saint", target_kind="party", name="Purify"),
    "saint_restoration": AbilityCue(_saint_restoration, 860, 360, _IVORY_PAL, job="Saint", target_kind="single ally", name="Restoration"),
    "saint_benediction": AbilityCue(_saint_benediction, 980, 420, _GOLD_PAL, job="Saint", target_kind="party", name="Benediction"),
    # Ensifer (7)
    "ensifer_drawing_cut": AbilityCue(_ensifer_drawing_cut, 680, 260, _STEEL_PAL, shake=6, job="Ensifer", target_kind="single enemy", name="Drawing Cut"),
    "ensifer_sheath_step": AbilityCue(_ensifer_sheath_step, 740, 300, _IVORY_PAL, job="Ensifer", target_kind="single ally", name="Sheath Step"),
    "ensifer_edge_mirror": AbilityCue(_ensifer_edge_mirror, 780, 320, _STEEL_PAL, job="Ensifer", target_kind="single ally", name="Edge Mirror"),
    "ensifer_sword_wheel": AbilityCue(_ensifer_sword_wheel, 860, 360, _STEEL_PAL, shake=10, job="Ensifer", target_kind="single enemy", name="Sword Wheel"),
    "ensifer_bearers_oath": AbilityCue(_ensifer_bearers_oath, 820, 340, _GOLD_PAL, job="Ensifer", target_kind="single ally", name="Bearer's Oath"),
    "ensifer_arsenal_fall": AbilityCue(_ensifer_arsenal_fall, 920, 420, _IVORY_PAL, shake=12, job="Ensifer", target_kind="single enemy", name="Arsenal Fall"),
    "ensifer_thousand_edges": AbilityCue(_ensifer_thousand_edges, 1020, 460, _GOLD_PAL, shake=16, job="Ensifer", target_kind="all enemies", name="Thousand Edges"),
    # Warden (7)
    "warden_challenge": AbilityCue(_warden_challenge, 740, 300, _AMBER_PAL, job="Warden", target_kind="single enemy", name="Challenge"),
    "warden_intercept": AbilityCue(_warden_intercept, 760, 300, _AMBER_PAL, job="Warden", target_kind="single ally", name="Intercept"),
    "warden_vigil": AbilityCue(_warden_vigil, 760, 320, _IVORY_PAL, job="Warden", target_kind="single ally", name="Vigil"),
    "warden_reprisal": AbilityCue(_warden_reprisal, 820, 320, _AMBER_PAL, shake=10, job="Warden", target_kind="single enemy", name="Reprisal"),
    "warden_sentrys_call": AbilityCue(_warden_sentrys_call, 840, 360, _AMBER_PAL, job="Warden", target_kind="party", name="Sentry's Call"),
    "warden_vadimon": AbilityCue(_warden_vadimon, 900, 380, _AMBER_PAL, job="Warden", target_kind="party", name="Vadimon"),
    "warden_last_watch": AbilityCue(_warden_last_watch, 880, 360, _AMBER_PAL, job="Warden", target_kind="single ally", name="Last Watch"),
    # Unbound (16)
    "unbound_quick_cut": AbilityCue(_unbound_quick_cut, 640, 240, _STEEL_PAL, shake=5, job="Unbound", target_kind="single enemy", name="Quick Cut"),
    "unbound_hard_edge": AbilityCue(_unbound_hard_edge, 740, 280, _STEEL_PAL, shake=8, job="Unbound", target_kind="single enemy", name="Hard Edge"),
    "unbound_low_sweep": AbilityCue(_unbound_low_sweep, 780, 300, _STEEL_PAL, shake=8, job="Unbound", target_kind="single enemy", name="Low Sweep"),
    "unbound_counter_cut": AbilityCue(_unbound_counter_cut, 800, 340, _AMBER_PAL, shake=10, job="Unbound", target_kind="single enemy", name="Counter Cut"),
    "unbound_last_stand": AbilityCue(_unbound_last_stand, 920, 380, _EMBER_PAL, shake=16, job="Unbound", target_kind="single enemy", name="Last Stand"),
    "unbound_first_aid": AbilityCue(_unbound_first_aid, 720, 300, _SAGE_PAL, job="Unbound", target_kind="single ally", name="First Aid"),
    "unbound_field_dress": AbilityCue(_unbound_field_dress, 800, 340, _SAGE_PAL, job="Unbound", target_kind="single ally", name="Field Dressing"),
    "unbound_steady_breath": AbilityCue(_unbound_steady_breath, 780, 320, _SAGE_PAL, job="Unbound", target_kind="single ally", name="Steady Breath"),
    "unbound_spark": AbilityCue(_unbound_spark, 700, 300, _EMBER_PAL, shake=4, job="Unbound", target_kind="single enemy", name="Spark"),
    "unbound_flint_burst": AbilityCue(_unbound_flint_burst, 760, 320, _EMBER_PAL, shake=8, job="Unbound", target_kind="single enemy", name="Flint Burst"),
    "unbound_quarry_echo": AbilityCue(_unbound_quarry_echo, 860, 360, _AMBER_PAL, shake=12, job="Unbound", target_kind="single enemy", name="Quarry Echo"),
    "unbound_ember_arc": AbilityCue(_unbound_ember_arc, 900, 360, _EMBER_PAL, shake=12, job="Unbound", target_kind="single enemy", name="Ember Arc"),
    "unbound_cover": AbilityCue(_unbound_cover, 740, 300, _STEEL_PAL, job="Unbound", target_kind="single ally", name="Cover"),
    "unbound_read_stance": AbilityCue(_unbound_read_stance, 720, 300, _AMBER_PAL, job="Unbound", target_kind="single enemy", name="Read Stance"),
    "unbound_hold_line": AbilityCue(_unbound_hold_line, 800, 320, _IVORY_PAL, job="Unbound", target_kind="single ally", name="Hold the Line"),
    "unbound_sleepers_ward": AbilityCue(_unbound_sleepers_ward, 820, 340, _SOOT_PAL, job="Unbound", target_kind="single ally", name="Sleeper's Ward"),
    # Legacy, Elemental & Archived Lessons (29)
    "seer_glimpse": AbilityCue(_seer_glimpse, 700, 280, _SEER_PAL, job="Seer", target_kind="single enemy", name="Glimpse"),
    "seer_farseal": AbilityCue(_seer_farseal, 740, 300, _SEER_PAL, job="Seer", target_kind="single ally", name="Farseal"),
    "seer_echo_glass": AbilityCue(_seer_echo_glass, 780, 320, _SEER_PAL, shake=6, job="Seer", target_kind="single enemy", name="Echo Glass"),
    "seer_premonition": AbilityCue(_seer_premonition, 780, 320, _VIOLET_PAL, job="Seer", target_kind="single ally", name="Premonition"),
    "seer_star_thread": AbilityCue(_seer_star_thread, 800, 340, _SEER_PAL, shake=6, job="Seer", target_kind="single enemy", name="Star Thread"),
    "seer_destiny_mark": AbilityCue(_seer_destiny_mark, 780, 320, _VIOLET_PAL, job="Seer", target_kind="single enemy", name="Destiny Mark"),
    "seer_moon_pulse": AbilityCue(_seer_moon_pulse, 880, 380, _SEER_PAL, shake=10, job="Seer", target_kind="single enemy", name="Moon Pulse"),
    "seer_veil_sight": AbilityCue(_seer_veil_sight, 820, 340, _VIOLET_PAL, job="Seer", target_kind="single ally", name="Veil Sight"),
    "seer_final_omen": AbilityCue(_seer_final_omen, 960, 420, _VIOLET_PAL, shake=14, job="Seer", target_kind="single enemy", name="Final Omen"),
    "seer_gale": AbilityCue(_seer_gale, 760, 320, _GALE_PAL, shake=6, job="Seer", target_kind="single enemy", name="Gale"),
    "seer_mist_ray": AbilityCue(_seer_mist_ray, 740, 320, _TIDE_PAL, shake=4, job="Seer", target_kind="single enemy", name="Mist Ray"),
    "seer_star_pulse": AbilityCue(_seer_star_pulse, 840, 360, _SEER_PAL, shake=8, job="Seer", target_kind="single enemy", name="Star Pulse"),
    "seer_dream_tide": AbilityCue(_seer_dream_tide, 880, 380, _VIOLET_PAL, shake=10, job="Seer", target_kind="single enemy", name="Dream Tide"),
    "seer_astral_flood": AbilityCue(_seer_astral_flood, 960, 420, _SEER_PAL, shake=14, job="Seer", target_kind="single enemy", name="Astral Flood"),
    "sollers_feint": AbilityCue(_sollers_feint, 700, 280, _GOLD_PAL, job="Sollers", target_kind="single enemy", name="Feint"),
    "sollers_shadowstep": AbilityCue(_sollers_shadowstep, 740, 300, _SOOT_PAL, job="Sollers", target_kind="single ally", name="Shadowstep"),
    "sollers_cutpurse_mark": AbilityCue(_sollers_cutpurse_mark, 760, 320, _CRIMSON_PAL, job="Sollers", target_kind="single enemy", name="Sollers' Mark"),
    "sollers_stitch_up": AbilityCue(_sollers_stitch_up, 740, 300, _SAGE_PAL, job="Sollers", target_kind="single ally", name="Stitch Up"),
    "sollers_fox_fire": AbilityCue(_sollers_fox_fire, 820, 340, _EMBER_PAL, shake=8, job="Sollers", target_kind="single enemy", name="Fox Fire"),
    "saint_litany": AbilityCue(_saint_litany, 820, 340, _IVORY_PAL, job="Saint", target_kind="single ally", name="Litany"),
    "saint_votive_flame": AbilityCue(_saint_votive_flame, 800, 340, _AMBER_PAL, shake=6, job="Saint", target_kind="single enemy", name="Votive Flame"),
    "weaver_silkbolt": AbilityCue(_weaver_silkbolt, 720, 300, _ONYX_PAL, shake=4, job="Weaver", target_kind="single enemy", name="Silkbolt"),
    "weaver_winter_weft": AbilityCue(_weaver_winter_weft, 840, 360, _FROST_PAL, shake=8, job="Weaver", target_kind="single enemy", name="Winter Weft"),
    "reliquary_open_grave": AbilityCue(_reliquary_open_grave, 860, 360, _CRIMSON_PAL, shake=10, job="Riqizaurkeis", target_kind="single enemy", name="Open Grave"),
    "tidecaller_tide_dart": AbilityCue(_tidecaller_tide_dart, 720, 300, _TIDE_PAL, shake=4, job="Tidecaller", target_kind="single enemy", name="Tide Dart"),
    "tidecaller_hoarfrost": AbilityCue(_tidecaller_hoarfrost, 840, 360, _FROST_PAL, shake=8, job="Tidecaller", target_kind="single enemy", name="Hoarfrost"),
    "corsair_powder_flash": AbilityCue(_corsair_powder_flash, 780, 320, _EMBER_PAL, shake=8, job="Corsair", target_kind="single enemy", name="Powder Flash"),
    "ensifer_crosswind": AbilityCue(_ensifer_crosswind, 800, 340, _GALE_PAL, shake=8, job="Ensifer", target_kind="single enemy", name="Crosswind"),
    "warden_bedrock": AbilityCue(_warden_bedrock, 860, 360, _AMBER_PAL, shake=12, job="Warden", target_kind="single enemy", name="Bedrock"),
}


class AbilityFX:
    TAG = "ability_fx_layer"

    def __init__(self, canvas):
        self.canvas = canvas
        self.cue: AbilityCue | None = None
        self.move_id: str | None = None
        self.textures = {}
        self.targets = ()
        self.on_enemy = True

    @property
    def duration_ms(self):
        return self.cue.duration_ms if self.cue else 0

    @property
    def contact_ms(self):
        return self.cue.contact_ms if self.cue else 0

    def start(self, move_id, targets, on_enemy=True):
        cue = ABILITY_CUES.get(move_id)
        if cue is None:
            self.cue = self.move_id = None
            return False
        self.move_id = move_id
        self.cue = cue
        self.targets = tuple(targets)
        self.on_enemy = on_enemy
        return True

    def clear(self):
        self.canvas.delete(self.TAG)
        self.cue = self.move_id = None
        self.targets = ()

    def draw(self, scene, elapsed_ms):
        cue = self.cue
        if cue is None:
            return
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

        actor = scene.model.actor
        caster = offset(scene._party_position(actor), dx, dy)
        if self.on_enemy:
            pts = [offset(scene.enemy_positions[i], dx, dy) for i in self.targets if 0 <= i < len(scene.enemy_positions)]
        else:
            pts = [offset(scene._party_position(i), dx, dy) for i in self.targets if 0 <= i < len(scene.model.party)]
        if not pts:
            return

        tags = (scene.TAG, self.TAG, "battle_fx")
        if landed and cue.shake >= 10 and 0 <= hit_ms < 75:
            c.create_rectangle(0, 0, 960, 318, fill=cue.palette[2], outline="",
                               stipple="gray25", tags=(scene.TAG, self.TAG, "battle_atmosphere"))
        art = Art(c, tags, cue.palette, caster, pts, windup, release, landed,
                  bg=None, textures=self.textures, clamp_y=(0, 321), caster_home=caster)
        # Keep bg helpers routed cleanly to the same tagged layer (drawn first so fg sits on top!)
        art.bg = art
        cue.draw(art)
        if landed and getattr(scene.model, "damage", 0) > 0:
            scene._draw_ability_damage(hit_ms / 1000.0)
        if landed:
            scene._draw_healing(hit_ms / 1000.0)
        c.tag_raise("battle_ui")
