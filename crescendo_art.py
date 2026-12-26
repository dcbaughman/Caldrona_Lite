"""Pixel geometry, cached textures, and choreography for the Crescendos."""

from dataclasses import dataclass
from math import atan2, cos, pi, sin, tau
from pathlib import Path
from collections.abc import Callable

from crescendo_textures import (
    abyssal_trench_water,
    abyssal_waterspout,
    amorphous_void_orb,
    animated_starfield,
    arsenal_ground_rupture,
    arsenal_sky_sigil,
    aurora_plume,
    aurora_zenith_curtain,
    bastion_shield_arc,
    beacon_signal_pillar,
    billowing_black_smoke,
    brass_anchor_line,
    breach_crater_lip,
    breach_crater_pit,
    caster_halo,
    celestial_astrolabe,
    celestial_sky_veil,
    chime_harmonic_wave,
    clarity_mote_column,
    colossal_explosion,
    constellation_web_overlay,
    crater_moon,
    crimson_afterimage_arc,
    dark_fissure_floor,
    darkness_wave,
    dawn_horizon_backdrop,
    dawn_sun_shaft,
    dawn_thread_halo,
    earth_rune_ring,
    eclipse_disc,
    ember_twilight_horizon,
    energy_orb,
    energy_pillar,
    fate_thread_curtain,
    fire_dome,
    flood_tide_sheet,
    full_screen_moon_helix,
    funerary_ash_veil,
    fuse_curve,
    gale_front,
    golem_eyes_overlay,
    golem_shoulder_smoke,
    hearth_wind_ribbons,
    iron_chevron_ward,
    iron_gate_wall,
    judgment_spear_beam,
    light_shockwave,
    load_battle_sprite,
    dissolved_sprite,
    loom_puppet_threads,
    lunar_milk_helix,
    lunar_sea_horizon,
    lunar_tide_column,
    maelstrom_astrolabe,
    meteor_lance_beam,
    moonlight_bright_wash,
    moonlight_milk_wash,
    nature_punch_burst,
    obsidian_silk_beam,
    onyx_sever_threads,
    plasma_ring,
    powder_trail,
    prism_nova_shatter,
    punch_smear_arc,
    quarry_ash_backdrop,
    quarry_fault_floor,
    radiant_cross_burst,
    reliquary_glass_ward,
    resonance_wave_sheet,
    rift_crack_burst,
    rig_part_sprite,
    rising_steel_arc,
    shadow_canopy_dome,
    shadow_cradle_shroud,
    shadow_cross_slash,
    shockwave_dust,
    silk_cathedral_backdrop,
    silk_web_snare,
    silken_reprieve_threads,
    sky_band,
    slack_water_pool,
    slash_ribbon,
    solar_rose_seal,
    soot_breath_aura,
    spectral_waves,
    spider_mound,
    spindle_halo_wheel,
    spinning_light_beam,
    spinning_water_orb,
    starfall_dart,
    starlit_meridian_dome,
    starry_milk_splash,
    stone_debris_plume,
    storm_veil_parting,
    tar_trail,
    tempest_beam_column,
    titan_punch_cone,
    tomb_seal_fissure,
    translucent_sprite,
    treasure_relic,
    trigrams_seal_floor,
    vesper_ward_hex,
    violet_dagger_volley,
    wavelength_slash,
    white_flare,
    wind_breath_spiral,
    wind_shear_band,
    world_cut_slashes,
    zenith_nebula_backdrop,
)

_CRESCENDO_ASSETS = Path(__file__).resolve().parent / "assets" / "battle" / "crescendo"


def clamp(value):
    return max(0., min(1., value))


def ease(value):
    t = clamp(value)
    return t * t * (3 - 2 * t)


def between(a, b, t):
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def offset(point, dx=0, dy=0):
    return point[0] + dx, point[1] + dy


class Art:
    """Draw on a two-pixel grid with a four-color palette."""

    def __init__(self, canvas, tags, palette, caster, targets, windup, release, landed,
                 *, sky=None, bg=None, textures=None, clamp_y=(16, 303), caster_home=None,
                 outcome=None, enemies=(), stone="first_stone"):
        self.canvas, self.tags = canvas, tags
        self.dark, self.color, self.light, self.white = palette
        self.caster, self.targets = caster, targets
        self.caster_home = caster_home if caster_home is not None else caster
        self.w, self.r, self.landed = windup, release, landed
        self.sky = sky if sky is not None else self
        self.bg = bg if bg is not None else self
        self.textures = textures if textures is not None else {}
        self.clamp_y = clamp_y
        self.outcome = outcome
        self.enemies = enemies
        self.stone = stone

    def coords(self, points):
        lo, hi = self.clamp_y
        return [2 * round(v / 2) for x, y in points for v in (x, max(lo, min(hi, y)))]

    def sprite(self, p, image):
        x, y = 2 * round(p[0] / 2), 2 * round(p[1] / 2)
        self.canvas.create_image(x, y, image=image, tags=self.tags)

    def glow(self, p, color, radius=54):
        self.sprite(p, caster_halo(self.canvas, self.textures, color, radius))

    def circle(self, p, rx, ry, fill, outline="", width=2):
        if rx < 1 or ry < 1:
            return
        x, y = p
        self.canvas.create_oval(*self.coords(((x - rx, y - ry), (x + rx, y + ry))),
                                fill=fill, outline=outline, width=width, tags=self.tags)

    def speedlines(self, center, phase, count, color, width=2, inner=60, outer=620, seed=0):
        for i in range(count):
            angle = i * tau / count + ((i * 37 + seed * 13) % 11) * 0.018 + phase * 0.06
            streak = ((i * 0.37 + phase * 3.1 + seed) % 1.0)
            r0 = inner + streak * 160
            r1 = min(outer, r0 + 130 + (i % 4) * 95)
            p0 = offset(center, cos(angle) * r0, sin(angle) * r0)
            p1 = offset(center, cos(angle) * r1, sin(angle) * r1)
            self.line((p0, p1), color, width if i % 2 else max(2, width + 2))

    def forged_blade(self, p, angle, length, width, dark, mid, light, edge, style=0):
        """Draw a crisp 2px-beveled weapon silhouette pointing along `angle`."""
        ca, sa = cos(angle), sin(angle)

        def pt(x, y):
            return offset(p, x * ca - y * sa, x * sa + y * ca)

        # Blade body
        if style % 3 == 0:  # Greatsword
            blade = [pt(-length * 0.42, -width * 0.65), pt(length * 0.34, -width * 0.55),
                     pt(length * 0.62, 0), pt(length * 0.34, width * 0.55),
                     pt(-length * 0.42, width * 0.65)]
        elif style % 3 == 1:  # Spear / lance
            blade = [pt(-length * 0.56, -width * 0.22), pt(length * 0.22, -width * 0.22),
                     pt(length * 0.28, -width * 0.72), pt(length * 0.68, 0),
                     pt(length * 0.28, width * 0.72), pt(length * 0.22, width * 0.22),
                     pt(-length * 0.56, width * 0.22)]
        else:  # Rapier / saber
            blade = [pt(-length * 0.40, -width * 0.36), pt(length * 0.30, -width * 0.26),
                     pt(length * 0.64, -width * 0.08), pt(length * 0.24, width * 0.34),
                     pt(-length * 0.40, width * 0.36)]
        self.poly(blade, dark, mid)
        self.line((pt(-length * 0.36, -width * 0.14), pt(length * 0.56, 0)), light, 2)
        self.line((pt(-length * 0.18, -width * 0.22), pt(length * 0.44, -width * 0.08)), edge, 2)
        # Crossguard & hilt
        guard_x = -length * 0.42 if style % 3 != 1 else -length * 0.52
        self.line((pt(guard_x, -width * 1.45), pt(guard_x, width * 1.45)), edge, 4)
        self.line((pt(guard_x - length * 0.24, 0), pt(guard_x, 0)), dark, 4)
        self.box(pt(guard_x - length * 0.26, 0), 4, 4, edge)

    def line(self, points, color, width=2):
        self.canvas.create_line(*self.coords(points), fill=color, width=width, tags=self.tags)

    def poly(self, points, color, outline=""):
        self.canvas.create_polygon(*self.coords(points), fill=color, outline=outline,
                                   width=2, tags=self.tags)

    def box(self, point, width, height, color):
        x, y = point
        self.canvas.create_rectangle(*self.coords(((x-width/2, y-height/2), (x+width/2, y+height/2))),
                                     fill=color, outline="", tags=self.tags)

    def ring(self, p, rx, ry, color, width=2, start=0, span=tau):
        if rx < 2 or ry < 2:
            return
        points = [offset(p, rx*cos(start+i*span/24), ry*sin(start+i*span/24)) for i in range(25)]
        self.line(points, color, width)

    def spark(self, p, size, color):
        if size < 2:
            return
        self.box(p, 2*size, 2, color)
        self.box(p, 2, 2*size, color)
        self.box(p, 2, 2, self.white)

    def diamond(self, p, width, height, fill, outline=""):
        self.poly([offset(p, 0, -height), offset(p, width), offset(p, 0, height),
                   offset(p, -width)], fill, outline)

    def slash(self, p, angle, length, width):
        def blade(x, y):
            return offset(p, x*cos(angle) - y*sin(angle), x*sin(angle) + y*cos(angle))

        self.poly([blade(-length*.57, width*.8), blade(-length*.17, -width*.35),
                   blade(length*.35, -width*.55), blade(length*.58, -width*.88),
                   blade(length*.24, width*.65), blade(-length*.24, width)], self.dark)
        self.poly([blade(-length*.48, width*.52), blade(-length*.12, -width*.23),
                   blade(length*.53, -width*.78), blade(length*.17, width*.27)], self.color)
        self.line([blade(-length*.32, width*.40), blade(length*.05, 0),
                   blade(length*.48, -width*.62)], self.light, 4)
        self.line([blade(-length*.10, width*.18), blade(length*.30, -width*.33)], self.white)

    def burst(self, p, age, size, count, *, gravity=0, seed=0):
        if not 0 <= age < 1:
            return
        for i in range(count):
            angle = i * 2.39996 + seed
            reach = size * (.38 + i % 7 * .10) * (1 - (1-age)**2)
            dx, dy = cos(angle)*reach, sin(angle)*reach + gravity*age**2
            length = 2 + 7*(1-age)*(1-i%3/4)
            tip = offset(p, dx, dy)
            tail = offset(tip, -cos(angle)*length, -sin(angle)*length)
            color = (self.light, self.color, self.dark)[(i + int(age*3)) % 3]
            self.line((tip, tail), color, 2 if i % 3 else 4)

    def pixel_burst(self, p, age, size, count, *, gravity=0, seed=0, palette=None):
        """Chunky 2px/4px pixel-art particle burst (no diagonal vector lines)."""
        if not 0 <= age < 1:
            return
        colors = palette or (self.white, self.light, self.color, self.dark)
        fade_step = int(age * len(colors))
        for i in range(count):
            angle = i * 2.39996 + seed
            reach = size * (0.28 + (i % 7) * 0.11) * (1 - (1 - age) ** 2.1)
            px = p[0] + cos(angle) * reach
            py = p[1] + sin(angle) * reach + gravity * age * age
            ci = min(len(colors) - 1, (i % 2) + fade_step)
            col = colors[ci]
            if i % 7 == 0 and age < 0.72:
                self.spark((px, py), 4 if age < 0.35 else 2, col)
            elif i % 3 == 0 and age < 0.78:
                self.box((px, py), 4, 4, col)
                # Trailing 2x2 pixel ember behind the head block.
                self.box((px - cos(angle) * 6, py - sin(angle) * 6), 2, 2, colors[min(len(colors) - 1, ci + 1)])
            else:
                self.box((px, py), 2, 2, col)

    def pixel_streak(self, tail, head, head_color, mid_color, tail_color, dots=4):
        """Stepped pixel-art falling droplet/streak instead of a smooth line."""
        for s in range(dots):
            t = s / max(1, dots)
            q = between(tail, head, t)
            if t < 0.35:
                self.box(q, 2, 2, tail_color)
            else:
                self.box(q, 2, 2, mid_color)
        self.box(head, 4, 4, head_color) if dots >= 4 else self.box(head, 2, 2, head_color)

    def strand(self, a, b, sag, color, width=2, phase=0):
        points = []
        for i in range(17):
            t = i / 16
            p = between(a, b, t)
            points.append(offset(p, 0, sag*sin(pi*t)*cos(t*pi+phase)))
        self.line(points, color, width)

    def dagger(self, p, angle, scale=1):
        def tip(x, y):
            return offset(p, scale*(x*cos(angle) - y*sin(angle)),
                          scale*(x*sin(angle) + y*cos(angle)))

        self.poly([tip(-13, -3), tip(-2, -3), tip(-2, -6), tip(18, 0),
                   tip(-2, 6), tip(-2, 3), tip(-13, 3)], self.dark, self.color)
        self.poly([tip(0, -4), tip(18, 0), tip(0, 1)], self.light)
        self.line((tip(-2, -7), tip(-2, 7)), self.white)


def rising_edge(a):
    foe = a.targets[0]
    if not a.landed:
        p = offset(a.caster, -32, 21)
        a.slash(p, -1.2 + .55*a.w, 22+45*a.w, 5+a.w*3)
        a.spark(offset(p, -12, -17), 3+5*a.w, a.light)
        if a.w > .57:
            travel = ease((a.w-.57)/.43)
            a.slash(between(p, offset(foe, 0, 35), travel), -.70, 50+60*travel, 10)
    else:
        lift = ease(a.r*3)
        a.ring(offset(foe, 0, 37), 30+132*lift, 5+15*lift, a.color, 3)
        if a.r < .48:
            a.slash(offset(foe, -12+50*lift, 24-104*lift), -1.03,
                    167*(1-a.r), 25*(1-a.r))
        a.burst(offset(foe, 0, -8), a.r, 110, 32, gravity=28)


def quarry_break(a):
    for n, foe in enumerate(a.targets):
        start = offset(a.caster, -19, 31)
        end = offset(foe, 0, 34)
        travel = ease((a.w-.18-n*.06)/.79)
        if not travel:
            continue
        crack = [offset(between(start, end, i*travel/12), 0, (-1)**i*(i%4)*5)
                 for i in range(13)]
        a.line(crack, a.dark, 12)
        a.line(crack, a.color, 4)
        for i in range(3, 13, 3):
            root = crack[i]
            branch = offset(root, -13, (-1)**(i+n)*(18+i%4*5)*travel)
            a.line((root, between(root, branch, .55), offset(branch, 9, 2)), a.light, 2)
        if a.landed:
            a.ring(end, 25+96*ease(a.r), 8+26*a.r, a.color, 4)
            for i in range(12):
                height = (35+i%4*19)*sin(pi*clamp(a.r*1.13+.04))
                stone = offset(end, (i-5.5)*(7+a.r*7), -height)
                size = 5+i%4*2
                a.poly([offset(stone,-size,3), offset(stone,-size+3,-size),
                        offset(stone,4,-size-3), offset(stone,size,1),
                        offset(stone,2,size)], a.dark, a.color)
                a.line((offset(stone,-size+3,-size), offset(stone,4,-size-3)), a.light)
            a.burst(end, a.r, 94, 16, gravity=35, seed=n)


def second_wind(a):
    for n, p in enumerate(a.targets):
        for i in range(22):
            age = (i/22 + a.w*.8 + a.r*1.25 + n*.22) % 1
            theta = i*.57 + a.w*4 + a.r*6
            radius = (23+33*a.w) * (1-.35*age)
            leaf = offset(p, radius*cos(theta), 39-age*(60+60*a.w)-a.r*31 + 12*sin(theta))
            size = (4+i%3)*(1-a.r)*min(1, a.w*4)
            a.diamond(leaf, size*1.65, size, a.color if sin(theta) > 0 else a.dark)
            if i % 4 == 0:
                a.spark(leaf, 4*(1-a.r), a.light)
        a.ring(offset(p, 0, 33), 28+34*a.w+19*a.r, 7+9*a.w, a.color, 3)


def steady_line(a):
    for n, ally in enumerate(a.targets):
        p = offset(ally, -47, 21)
        for i in range(5):
            rise = ease((a.w-.10-i*.095-n*.05)/.32)
            if not rise:
                continue
            b = offset(p, (i-2)*15, (i-2)*4)
            height = rise*(53+(2-abs(2-i))*12) * (1-ease((a.r-.58)/.42))
            if height < 3:
                continue
            panel = [offset(b,-8,6), offset(b,-8,-height+8), offset(b,1,-height),
                     offset(b,8,-height+4), offset(b,8,1)]
            a.poly(panel, a.dark, a.color)
            a.line((panel[1], panel[2], panel[3]), a.light, 3)
            a.box(offset(b, 0, -height*.58), 4, 4, a.light)
            a.line((offset(b,-7,-height*.39), offset(b,7,-height*.39-4)), a.color, 4)
        if a.landed:
            a.burst(offset(p, 0, -25), a.r, 59, 19, gravity=18, seed=n)


def starbreak(a):
    foe = a.targets[0]
    sky = (foe[0]-26, 57)
    if not a.landed:
        dive = ease((a.w-.67)/.33)
        p = between(sky, foe, dive)
        r = 14+29*a.w
        for i in range(3):
            a.ring(p, r+13*i, (r+13*i)*(.38+i*.14), a.color if i else a.light,
                   2, a.w*5+i, pi*1.46)
        for i in range(5):
            theta = tau*i/5-a.w*5
            a.diamond(offset(p, cos(theta)*r, sin(theta)*r*.82), 4, 8, a.light)
        a.diamond(p, 9+9*a.w, 19+11*a.w, a.white, a.light)
        if dive:
            a.strand(sky, p, 15*dive, a.light, 6)
    else:
        how = ease(a.r*1.9)
        for i in range(5):
            theta = tau*i/5-pi/2
            far = offset(foe, cos(theta)*(26+124*how), sin(theta)*(21+80*how))
            a.line((foe, far), a.dark, max(2, 13*(1-a.r)))
            a.diamond(far, (1-a.r)*11, (1-a.r)*17, a.color, a.light)
        a.spark(foe, 41*(1-a.r), a.white)
        a.burst(foe, a.r, 126, 31)


def constellation_sweep(a):
    center = sum(p[0] for p in a.targets)/len(a.targets)
    stars = [offset((center, 76), x, y) for x, y in
             ((-151,16),(-101,-15),(-44,10),(12,-28),(75,-8),(139,11),(179,-23))]
    count = min(len(stars), 1+int(a.w*7.5))
    stars = stars[:count]
    if len(stars) > 1 and a.r < .68:
        a.line(stars, a.dark, 8)
        a.line(stars, a.light, 2)
    for i, p in enumerate(stars):
        if a.r < .8:
            a.spark(p, (5+i%3*3)*(1-a.r), a.color)
        foe = a.targets[i % len(a.targets)]
        dart = ease((a.w-.76+i*.017)/.26 + a.r*2.4)
        if dart:
            point = between(p, foe, dart)
            a.line((between(p, foe, max(0, dart-.32)), point), a.color, 4)
            a.diamond(point, 5*(1-a.r), 12*(1-a.r), a.white)
    if a.landed:
        for i, p in enumerate(a.targets):
            a.ring(offset(p,0,27), 15+87*a.r, 7+19*a.r, a.color, 3)
            a.burst(p, a.r, 88, 22, seed=i)


def starlit_shelter(a):
    for i, p in enumerate(a.targets):
        cap = offset(p, 0, -9)
        rx = (23+47*a.w) * (1-.16*a.r)
        ry = (20+54*a.w) * (1-.20*a.r)
        arc = -pi * (1 + .45*(1-a.w))
        a.ring(cap, rx, ry, a.dark, 9, arc, pi*(.69+.31*a.w))
        a.ring(cap, rx, ry, a.light, 3, arc, pi*(.69+.31*a.w))
        a.ring(offset(p,0,34), rx, 12, a.color, 3)
        crest = offset(cap, 0, -ry)
        a.diamond(crest, 7+6*a.w, 13+9*a.w, a.color, a.white)
        for j in range(6):
            angle = pi + j*pi/5
            tip = offset(cap, rx*cos(angle), ry*sin(angle))
            a.line((crest, tip), a.color, 2)
            a.spark(tip, (3+(j+i)%3)*(1-a.r), a.light)


def clear_sky(a):
    center = (a.caster[0], 68)
    parted = ease(a.w) * 136
    for side in (-1, 1):
        for j in range(5):
            p = offset(center, side*(13+26*j+parted), 5*sin(j*2)+a.r*8)
            a.poly([offset(p,-23,5), offset(p,-18,-3), offset(p,-9,-3), offset(p,-4,-12),
                    offset(p,13,-12), offset(p,18,-5), offset(p,28,-3), offset(p,32,5)],
                   a.dark, a.color)
    a.ring(center, 16+64*a.w, 7+14*a.w, a.light, 3, pi, pi)
    for n, p in enumerate(a.targets):
        for i in range(9):
            rain = clamp((a.w-.54)*1.5+a.r*1.65-i*.083)
            if 0 < rain < 1:
                q = between(offset(center,(i-4)*12+n*27,10), offset(p,(i-4)*8,23), rain)
                a.line((offset(q,0,-14),q), a.color)
                a.diamond(q, 3, 7, a.light)
        if a.landed:
            a.ring(offset(p,0,33), 16+43*a.r, 5+10*a.r, a.light, 2)


def gilded_strike(a):
    foe = a.targets[0]
    origin = offset(a.caster,-33,-17)
    if not a.landed:
        travel = ease((a.w-.54)/.46)
        coin = offset(between(origin, foe, travel), 0, -45*sin(pi*travel))
        for i in range(4, 0, -1):
            p = offset(coin, i*11, -i*3)
            a.ring(p, 3+7*abs(cos(a.w*26+i*.4)), 12, a.dark, 3)
        a.diamond(coin, 4+12*abs(cos(a.w*26)), 17, a.color, a.light)
        a.spark(offset(coin,0,-9), 5, a.white)
    else:
        if a.r < .59:
            a.slash(offset(foe,-8,2), -.59, 155*(1-a.r), 23*(1-a.r))
        if .10 < a.r < .70:
            a.slash(offset(foe,11,1), .66, 144*(1-a.r), 17*(1-a.r))
        for i in range(12):
            tip = offset(foe, cos(i*2.4)*a.r*120, sin(i*2.4)*a.r*90+28*a.r**2)
            a.diamond(tip, (1-a.r)*(4+i%3), (1-a.r)*(7+i%3), a.color, a.light)
        a.burst(foe, a.r, 102, 23, seed=3)


def knife_rain(a):
    for n, p in enumerate(a.targets):
        for i in range(7):
            landing = offset(p,(i-3)*15, (i%3-1)*15+10)
            launch = offset(p, (i-3)*27+115, -121-i%3*9)
            toss = clamp((a.w-.55)*1.5 + a.r*2.1 - i*.093 - n*.03)
            if toss < 1:
                knife = between(launch, landing, toss)
                angle = atan2(landing[1]-launch[1], landing[0]-launch[0])
                if toss:
                    a.line((between(launch, landing, max(0,toss-.19)),knife), a.color, 3)
                a.dagger(knife, angle+(1-ease(a.w*2))*.85, min(1,.35+a.w*1.8))
            elif a.r < .84:
                a.spark(landing, 8*(1-a.r), a.light)
        if a.landed:
            a.burst(p, a.r, 68, 19, gravity=22, seed=n)


def curtain_call(a):
    foe = a.targets[0]
    length = (48+105*a.w)*(1-ease((a.r-.22)/.42))
    for side in (-1,1):
        top = max(23, foe[1]-117)
        edge = foe[0]+side*(100-73*a.w+62*a.r)
        for i in range(6):
            x = edge+side*i*13
            tail = x+side*(16+i*1.4)
            a.poly([(x,top),(x+side*15,top),(tail+side*11,top+length-2*i),
                    (tail,top+length+6-2*i)], a.dark if i%2 else a.color)
            a.line(((x,top+4),(tail,top+length-2*i)), a.color if i%2 else a.light, 2)
    if a.landed:
        if a.r < .42:
            a.slash(foe, -.19, 197*(1-a.r), 21*(1-a.r))
        cape = offset(a.caster,-5,0)
        swing = 24+54*sin(pi*a.r)
        a.ring(cape, swing, 57, a.dark, 13, .55, pi*1.25)
        a.ring(cape, swing+3, 58, a.light, 3, .55, pi*1.25)
        a.burst(foe, a.r, 97, 20)


def lucky_recovery(a):
    center = offset(a.caster, -74, -63)
    pips = ((-4,-5),(4,-5),(-4,0),(4,0),(-4,5),(4,5))
    for i in range(3):
        turn = i*2+a.w*10
        if not a.landed:
            p = offset(center, (i-1)*37+16*sin(turn), 19*cos(turn))
        else:
            p = between(offset(center,(i-1)*41,0), offset(a.caster,-5,-2), ease((a.r-.2)*1.5))
        size = (10+4*abs(cos(turn))) * (1-ease((a.r-.57)/.43))
        if size < 3:
            continue
        x, y = p
        shear = 5*sin(turn)*(1-a.r)
        a.poly([(x-size,y-size),(x+size,y-size+shear),(x+size,y+size),
                (x-size,y+size-shear)], a.dark, a.light)
        a.line(((x-size,y-size),(x+size,y-size+shear)), a.white, 3)
        count = 6 if a.landed else 1+(int(a.w*12)+i*2)%6
        for px, py in pips[:count]:
            a.box(offset(p,px,py), 3, 3, a.color)
    if a.landed:
        a.burst(a.caster, a.r, 77, 29, gravity=-42)
        a.ring(offset(a.caster,0,34), 13+59*a.r, 6+15*a.r, a.color, 3)


def dawn_chorus(a):
    x = sum(p[0] for p in a.targets)/len(a.targets)
    horizon = (x, 130)
    sun = offset(horizon, 0, -54*ease(a.w))
    radius = 9+29*a.w
    if a.r < .83:
        a.ring(sun, radius, radius, a.dark, 13)
        a.ring(sun, radius, radius, a.color, 7)
        a.ring(sun, radius-4, radius-4, a.light, 4)
        for i in range(11):
            theta = pi*i/10+pi
            start = offset(sun, (radius+8)*cos(theta), (radius+8)*sin(theta))
            tip = offset(start, (9+23*a.w)*cos(theta), (9+23*a.w)*sin(theta))
            a.line((start,tip), a.light, 2)
    if a.landed:
        for i, p in enumerate(a.targets):
            glow = offset(p,0,33)
            a.poly([offset(sun,-7,13),offset(glow,-24,0),offset(glow,24,0),offset(sun,7,13)],
                   a.dark, a.color)
            for j in range(7):
                beam = offset(glow,(j-3)*8,-a.r*(33+j%4*23))
                a.spark(beam, (1-a.r)*7, a.light)
            a.ring(glow, 24+45*a.r, 7+13*a.r, a.color, 3)


def radiant_verdict(a):
    foe = a.targets[0]
    seal = (foe[0],47)
    if not a.landed:
        a.diamond(seal, 10+24*a.w, 10+17*a.w, a.dark, a.color)
        a.spark(seal, 9+21*a.w, a.light)
        a.line((offset(seal,0,18),offset(foe,0,-23)), a.color, 2)
        a.ring(offset(foe,0,34), 20+50*a.w, 7+12*a.w, a.light, 3)
    else:
        width = 56*(1-ease(a.r*.95))
        if width > 3:
            bottom = offset(foe, 0, 31)
            for w, color in ((width,a.dark),(width*.67,a.color),(width*.32,a.light),(width*.12,a.white)):
                a.poly([offset(seal,-w),offset(seal,w),offset(bottom,w*.58),offset(bottom,-w*.58)],
                       color)
            a.line((offset(foe,-width*1.3,-41),offset(foe,width*1.3,-41)), a.light, 6)
        a.burst(offset(foe,0,28), a.r, 121, 36, gravity=-24)
        a.ring(offset(foe,0,34), 26+129*a.r, 6+26*a.r, a.light, 4)


def sanctuary_bell(a):
    x = sum(p[0] for p in a.targets)/len(a.targets)
    p = (x + sin(a.w*4*pi+a.r*12)*25*(1-a.r), 72)
    if a.r < .82:
        profile = ((-42,25),(-34,17),(-29,-8),(-20,-25),(-11,-30),(11,-30),(20,-25),
                   (29,-8),(34,17),(42,25),(31,32),(-31,32))
        a.poly([offset(p,dx,dy) for dx,dy in profile], a.dark, a.light)
        a.line([offset(p,dx,dy) for dx,dy in ((-33,19),(-23,0),(-15,-17),(-6,-22))], a.color, 6)
        a.line((offset(p,-39,25),offset(p,40,25)), a.white, 4)
        a.diamond(offset(p,0,33), 7, 10, a.color, a.light)
    for n, ally in enumerate(a.targets):
        for delay in (0,.16,.32):
            wave = (a.r-delay-n*.035)*1.45
            if a.landed and 0 <= wave < 1:
                a.ring(offset(ally,0,32), 13+89*wave, 5+19*wave, a.light if delay == 0 else a.color, 3)
        if a.landed:
            a.burst(offset(ally,0,14), a.r, 63, 14, gravity=-30, seed=n)


def last_light(a):
    for i, p in enumerate(a.targets):
        if not a.landed:
            ember = offset(p, -9+8*sin(a.w*9+i), 21-45*ease(a.w))
            a.ring(offset(p,0,34), 8+43*a.w, 4+10*a.w, a.color, 2, a.w*4, pi*1.7)
            a.diamond(ember, 3+7*a.w, 6+11*a.w, a.light, a.white)
            a.spark(ember, 5+7*a.w, a.light)
        else:
            rise = ease(a.r*1.8)
            crown = offset(p, 0, -13-71*rise)
            ground = offset(p,0,38)
            width = 15*(1-ease((a.r-.34)/.66))
            a.poly([offset(ground,-width,0),offset(crown,-width*.37,0),
                    offset(crown,width*.37,0),offset(ground,width,0)], a.color)
            a.line((ground,crown), a.white, max(2,width/3))
            for side in (-1,1):
                for j in range(6):
                    span = (25+j*9)*rise*(1-.56*a.r)
                    tail = offset(p, side*span, -22-j*12-18*rise)
                    a.poly([offset(p,0,10-j*5),offset(tail,-side*13,8),tail,
                            offset(p,side*11,17-j*4)], a.light if j%2 else a.color)
                    a.spark(tail, 4*(1-a.r), a.white)
            a.burst(crown, a.r, 75, 23, gravity=-29, seed=i)


def onyx_sever(a):
    hand = offset(a.caster,-24,-11)
    shadow = offset(a.targets[0],0,33)
    if not a.landed:
        reach = ease((a.w-.13)/.64)
        tip = between(hand,shadow,reach)
        sag = (1-a.w)*90
        a.strand(hand,tip,sag,a.dark,6,a.w*3)
        a.strand(hand,tip,sag,a.light,2,a.w*3)
        a.spark(tip,6,a.white)
        a.ring(shadow, 10+23*reach, 6+5*reach, a.color, 3)
    else:
        split = between(hand,shadow,.47)
        a.strand(hand,offset(split,a.r*128,-56*a.r),47*a.r,a.color,3,a.r*6)
        a.strand(shadow,offset(split,-a.r*169,-77*a.r),-95*a.r,a.light,4,a.r*9)
        if a.r < .61:
            a.slash(offset(shadow,0,-37),-1.34,133*(1-a.r),24*(1-a.r))
        a.burst(shadow, a.r, 111, 29, gravity=-38)


def black_silk_storm(a):
    for n, p in enumerate(a.targets):
        hub = offset(p,0,30)
        size = 23+82*a.w
        points = [offset(hub,cos(i*tau/9)*size, sin(i*tau/9)*size*.50) for i in range(9)]
        for i, tip in enumerate(points):
            reached = ease((a.w-.06*i)/.41)
            if reached:
                a.line((hub,between(hub,tip,reached)), a.dark, 6)
                a.line((hub,between(hub,tip,reached)), a.light, 2)
        for ring in (.30,.52,.76,1.):
            count = min(9, int(a.w*13-ring*3))
            if count > 1:
                loop = [between(hub,pin,ring) for pin in points[:count]]
                if count == len(points):
                    loop.append(loop[0])
                tension = sin(pi*a.r)*28
                a.line([offset(knot,0,-tension) for knot in loop], a.color, 4)
                for knot in loop[::2]:
                    a.spark(offset(knot,0,-tension), 4, a.light)
        if a.landed:
            a.burst(offset(hub,0,-39), a.r, 92, 27, gravity=-20, seed=n)
    if len(a.targets) > 1:
        for p, q in zip(a.targets,a.targets[1:]):
            a.strand(offset(p,-61,20),offset(q,59,31),35*a.w,a.dark,7)
            a.strand(offset(p,-61,20),offset(q,59,31),35*a.w,a.light,2)


def shadow_canopy(a):
    for n, p in enumerate(a.targets):
        crest = offset(p, 0, -24-37*a.w)
        radius = 13+65*a.w
        ribs = [offset(p, radius*cos(pi*j/8), -9+17*sin(pi*j/8)) for j in range(9)]
        for j, tip in enumerate(ribs):
            load = ease((a.w-.07*j)/.30)
            if load <= 0:
                continue
            end = between(crest,tip,load)
            if j:
                left = between(crest,ribs[j-1],load)
                a.poly([crest,between(crest,left,.57),left,end,between(crest,end,.57)],
                       a.dark if j%2 else a.color)
            a.strand(crest,end,-21*load,a.light,2)
            tail = offset(end, 4*sin(a.r*8+j+n), 6+j%3*6)
            a.line((end,tail),a.color,3)
            a.diamond(tail,3,6*(1-.7*a.r),a.light)
        a.diamond(crest, 6, 13, a.dark, a.white)


def silken_reprieve(a):
    for n, p in enumerate(a.targets):
        for i in range(13):
            age = clamp((a.w-.045*i)/.35)
            if not age:
                continue
            if not a.landed or a.r < .48:
                y = (6-i)*5
                spin = a.w*8+i*.36+n
                radius = (13+22*sin(pi*(i+1)/14))*age*(1+.34*a.r)
                a.ring(offset(p,0,y), radius, 6+4*sin(spin), a.color if i%2 else a.light,
                       2, spin, pi*(.82+.18*age))
            if a.landed:
                r = clamp(a.r-i*.018)
                theta = i*2.4+a.r*3+n
                plume = offset(p, (21+r*57)*cos(theta), -12-r*74+16*sin(theta))
                size = (2+i%3*2)*(1-a.r)
                a.diamond(plume, 1.3*size, 2.3*size, a.light)
                a.line((plume,offset(plume,3,9)),a.color)


def _powder_camera(w, r, landed):
    # Subtle vertical recoil dip on blast without creating a left/right edge seam.
    if not landed:
        return (0, round(4 * ease((w - 0.35) / 0.55)))
    return (0, round(4 * (1 - ease((r - 0.10) / 0.70))))


def powder_line(a):
    """Corsair: thin tar fuse chases to one epicenter -> colossal enemy-map blast -> full-screen black smoke!"""
    frame = int((a.w + a.r) * 14) % 3
    start = offset(a.caster, -24, 42)
    avg_x = sum(p[0] for p in a.targets) / len(a.targets)
    avg_y = sum(p[1] for p in a.targets) / len(a.targets)
    # Single epicenter centered squarely across the enemy-side map (~x=250).
    epicenter_x = round(max(225, min(280, avg_x * 0.88)))
    ground_y = min(286, max(238, round(avg_y + 36)))
    full_w = max(96, round(start[0] - epicenter_x))
    fade_out = 1 - ease((a.r - 0.36) / 0.24)

    # 1. Stage 1 (w=0.00..0.32): thin amorphous black tar fuse snakes to the single epicenter!
    pour = ease(a.w / 0.32) if not a.landed else 1.0
    cur_w = max(48, round(full_w * pour))
    trail_mid_x = start[0] - cur_w / 2

    # Warm amber lantern glow once the Corsair strikes the spark (w >= 0.30).
    if a.w >= 0.30 and a.r < 0.40:
        a.bg.glow(offset(a.caster, -4, 4), "#ff7e2e", 52 + round(8 * sin(a.w * pi * 4)))
    if not a.landed and 0.28 <= a.w < 0.48:
        a.sprite(offset(a.caster, -28, 22), white_flare(a.canvas, a.textures, frame % 3, 46, theme="radiance"))
        a.pixel_burst(offset(a.caster, -26, 36), clamp((a.w - 0.28) / 0.20), 38, 12, gravity=-24, seed=2,
                      palette=("#fff8cc", "#ffbe44", "#d9431a", "#5a1414"))

    # 2. Slow creeping cherry-red dynamite glow chasing in lockstep with the sparking fuse!
    if not a.landed:
        if a.w < 0.34:
            heat = 0
        elif a.w < 0.94:
            heat = 1 + min(9, int(((a.w - 0.34) / 0.60) * 10))
        else:
            heat = 11 if (int(a.w * 28) % 2 == 0) else 10
    else:
        heat = 11 if a.r < 0.22 else 4

    if fade_out > 0.08:
        fuse_center_y = ground_y - 6
        a.bg.sprite((trail_mid_x, fuse_center_y), tar_trail(a.canvas, a.textures, heat, cur_w, 48))
        if not a.landed and a.w < 0.34:
            lead_x = start[0] - cur_w
            for d in range(5):
                dx = lead_x + (d - 2) * 7
                dy = fuse_center_y + ((d % 3) - 1) * 4
                a.bg.box((dx, dy), 2, 2, "#120e16")
        if not a.landed and 0.34 <= a.w < 0.99:
            burn_t = clamp((a.w - 0.34) / 0.62)
            u_head = 1.0 - burn_t
            head_x = start[0] - full_w * burn_t
            # Exact pixel match to tar_trail's 48px-tall snaking curve (gh=24, scale=2 -> 0.34*24*2 = 16.32).
            head_y = fuse_center_y + fuse_curve(u_head) * 16.3

            # Primary sizzling fuse-tip glint + lively arcing pixel spark fountain!
            jitter_x = ((int(a.w * 60) % 3) - 1) * 2
            jitter_y = ((int(a.w * 47) % 3) - 1) * 2
            a.spark((head_x + jitter_x, head_y + jitter_y), 5 if a.w < 0.84 else 8, "#ffffff")
            a.box((head_x, head_y), 4, 4, "#fff8cc")
            spark_cols = ("#ffffff", "#fff2a6", "#ffb838", "#e8481d")
            for sp in range(18):
                # Continuous staggered micro-sparks popping off the moving fuse tip!
                phase = ((burn_t * 9.5 + sp * 0.29) % 1.0)
                ang = -pi * 0.5 + ((sp * 7 + int(burn_t * 14)) % 13 - 6) * 0.22
                speed = 18 + (sp % 5) * 8
                sx = head_x + cos(ang) * speed * phase + phase * 8
                sy = min(ground_y + 4, head_y + sin(ang) * speed * phase + 34 * phase * phase)
                col = spark_cols[min(3, int(phase * 4))]
                if sp % 5 == 0 and phase < 0.45:
                    a.spark((sx, sy), 2, col)
                else:
                    a.box((sx, sy), 2, 2, col)

            # Secondary crackling sparks spitting along the lit red fuse wake down the way!
            for wk in range(7):
                u_wake = u_head + 0.05 + wk * 0.075
                if u_wake >= 0.98:
                    continue
                wx = epicenter_x + full_w * u_wake
                wy = fuse_center_y + fuse_curve(u_wake) * 16.3
                pop = ((a.w * 16.0 + wk * 0.37) % 1.0)
                if pop < 0.68:
                    ox = ((wk % 3) - 1) * 8 * pop
                    oy = -14 * pop + 18 * pop * pop
                    w_col = "#fff2a6" if pop < 0.28 else "#ff8826" if pop < 0.50 else "#c8261c"
                    a.box((wx + ox, wy + oy), 2, 2, w_col)
                # Tiny drifting pixel smoke specks above the freshly burned cord.
                if wk % 2 == 0:
                    a.bg.box((wx + 6, wy - 8 - pop * 14), 2, 2, "#352a34")

    # 3. Pre-detonation swell at the SINGLE epicenter as the fuse reaches the end!
    if not a.landed and a.w > 0.80:
        swell = ease((a.w - 0.80) / 0.20)
        a.bg.sprite((epicenter_x, ground_y - 2),
                    plasma_ring(a.canvas, a.textures, frame % 2, round(64 + 128 * swell), round(18 + 24 * swell), theme="fire"))
        if a.w > 0.88:
            a.bg.sprite((epicenter_x, ground_y - 46),
                        aurora_plume(a.canvas, a.textures, frame % 2, 112, 148, theme="fire"))

    # 4. ONE COLOSSAL EXPLOSION covering the entire enemy-side map -> FULL-SCREEN BILLOWING BLACK SMOKE!
    if a.landed:
        if a.r < 0.46:
            wave = ease(a.r / 0.42)
            a.bg.sprite((epicenter_x, ground_y - 4),
                        shockwave_dust(a.canvas, a.textures, int(a.r * 10) % 2,
                                       round(128 + 160 * wave), round(30 + 28 * wave), theme="fire"))
            a.bg.sprite((epicenter_x, ground_y - 6),
                        plasma_ring(a.canvas, a.textures, frame % 2,
                                    round(144 + 144 * wave), round(28 + 28 * wave), theme="fire"))
        if a.r < 0.14:
            a.sprite((epicenter_x, ground_y - 68),
                     white_flare(a.canvas, a.textures, int(a.r * 20) % 3, 96, theme="radiance"))
        if a.r < 0.54:
            blast_stage = min(3, int((a.r / 0.54) * 4))
            lift = round(18 * (a.r / 0.54))
            a.sprite((epicenter_x, ground_y - 88 - lift),
                     colossal_explosion(a.canvas, a.textures, blast_stage))
        if a.r < 0.58:
            a.pixel_burst((epicenter_x, ground_y - 58), clamp(a.r / 0.58), 256, 52, gravity=28, seed=11,
                          palette=("#fff8cc", "#ffbe44", "#d9531e", "#3b1814"))

        # Thick black smoke billows outward from the blast and swallows the ENTIRE player screen!
        if 0.12 <= a.r < 0.97:
            if a.r < 0.20:
                smoke_stage = 0
            elif a.r < 0.29:
                smoke_stage = 1
            elif a.r < 0.38:
                smoke_stage = 2
            elif a.r < 0.46:
                smoke_stage = 3
            elif a.r < 0.64:
                smoke_stage = 4  # Full 960x321 screen engulfed in churning black smoke!
            elif a.r < 0.75:
                smoke_stage = 5
            elif a.r < 0.86:
                smoke_stage = 6
            else:
                smoke_stage = 7
            a.sprite((480, 160), billowing_black_smoke(a.canvas, a.textures, smoke_stage, epicenter_x))
            # Faint trapped orange pixel cinders drifting through the thick black smoke.
            if 0.16 <= a.r < 0.72:
                for c_idx in range(16):
                    cx_p = (epicenter_x - 120 + c_idx * 58 + a.r * 220) % 920 + 20
                    cy_p = 285 - ((c_idx * 43 + a.r * 190) % 245)
                    a.box((cx_p, cy_p), 2, 2, "#ff7a2a" if c_idx % 3 else "#d9381e")


def _return_tide_camera(w, r, landed):
    # Crane up for the Moon white-out; hard cut back to the brightened battlefield with a soft landing thump.
    if not landed:
        if w < 0.10:
            return (0.0, 0.0)
        if w < 0.20:
            return (0.0, round(24.0 * ease((w - 0.10) / 0.10)))
        if w < 0.62:
            return (0.0, 24.0)
        return (0.0, 0.0)
    if r < 0.20:
        return (0.0, round(-7.0 * (1.0 - r / 0.20)))
    return (0.0, 0.0)


def return_tide(a):
    """Lone Moon brightens to full white-out -> hard cut to brightened stage -> full-height top-to-floor helix -> starry splash!"""
    frame = int((a.w * 28 + a.r * 16)) % 24
    star_pal = ("#ffffff", "#e4f4ff", "#a4dcff", "#4a8cc8")
    px = sum(p[0] for p in a.targets) / len(a.targets)
    floor_y = max(p[1] for p in a.targets) + 28

    if not a.landed and a.w < 0.10:
        for n, ally in enumerate(a.targets):
            a.bg.sprite(offset(ally, 0, 32),
                        plasma_ring(a.canvas, a.textures, (frame + n) % 3,
                                    round(44 + 26 * ease(a.w / 0.10)), 14, theme="tide"))
    elif not a.landed and a.w < 0.20:
        st = min(2, int(((a.w - 0.10) / 0.10) * 3.0))
        a.sprite((480, 160), celestial_sky_veil(a.canvas, a.textures, theme="night", stage=st, entering=True))
    elif not a.landed and a.w < 0.44:
        # Lone crisp cratered Moon in deep starry space (no halo, no water reflection)
        st_t = (a.w - 0.20) / 0.24
        a.sprite((480, 160), animated_starfield(a.canvas, a.textures, frame=frame % 3, alpha=255))
        for t0, sx0, sy0, dx_s, dy_s in (
            (0.08, 860, 48, -460, 88),
            (0.46, 120, 62, 420, 66),
        ):
            if t0 < st_t < t0 + 0.42:
                p = (st_t - t0) / 0.42
                hx, hy = sx0 + dx_s * p, sy0 + dy_s * p
                a.pixel_streak((hx - dx_s * 0.12, hy - dy_s * 0.12), (hx, hy),
                               "#ffffff", "#a8e6ff", "#34649c", dots=6)
        moon_y = round(176 - 24 * ease(min(1.0, st_t / 0.65)))
        a.sprite((480, moon_y), crater_moon(a.canvas, a.textures, radius=104, scale=1, shimmer=0))
        for i in range(12):
            ang = i * tau / 12.0 - st_t * 3.0
            rad = 186.0 - (124.0 * ((st_t * 1.4 + i * 0.11) % 1.0))
            if rad > 110:
                a.box((480 + cos(ang) * rad * 1.35, moon_y + sin(ang) * rad * 0.72),
                      4 if i % 3 == 0 else 2, 4 if i % 3 == 0 else 2,
                      "#ffffff" if i % 2 == 0 else "#b8e6ff")
    elif not a.landed and a.w < 0.62:
        # Moon brightens to a full cosmic white-out filling the entire screen!
        pop_t = (a.w - 0.44) / 0.18
        a.sprite((480, 160), animated_starfield(a.canvas, a.textures, frame=frame % 3, alpha=255))
        a.sprite((480, 152), crater_moon(a.canvas, a.textures, radius=104, scale=1, shimmer=0))
        if pop_t < 0.28:
            a.sprite((480, 152), white_flare(a.canvas, a.textures, frame % 3, 76, theme="tide"))
        a.sprite((480, 160), moonlight_milk_wash(a.canvas, a.textures, stage=min(3, int(pop_t * 4.0))))
    elif not a.landed:
        # Hard cut from white-out directly back to brightened battlefield + full-height spiraling helix from y=0!
        dt = (a.w - 0.62) / 0.38
        # Bright moonlit glow across the entire battlefield below (sky, floor, AND soft veil over fighters!)
        a.bg.sprite((480, 160), moonlight_bright_wash(a.canvas, a.textures, stage=0))
        if dt < 0.26:
            a.sprite((480, 160), moonlight_milk_wash(a.canvas, a.textures, stage=4 if dt < 0.12 else 5))
        else:
            a.sprite((480, 160), moonlight_bright_wash(a.canvas, a.textures, stage=1))
        # Spiralizing 3D double-helix enters flush from the very top border (y=0) with ZERO cutoff!
        hx_st = min(4, int(dt * 5.0))
        a.sprite((px, 160), full_screen_moon_helix(a.canvas, a.textures, frame=frame % 8, stage=hx_st))
        if dt > 0.72:
            a.sprite((px, floor_y - 10), white_flare(a.canvas, a.textures, frame % 3, 52, theme="tide"))
    else:
        # Bright moonlight lingers softly across everything below while starry white splash erupts!
        if a.r < 0.72:
            b_st = 0 if a.r < 0.18 else (1 if a.r < 0.44 else 2)
            a.bg.sprite((480, 160), moonlight_bright_wash(a.canvas, a.textures, stage=b_st))
        if a.r < 0.34:
            a.sprite((px, 160), full_screen_moon_helix(a.canvas, a.textures, frame=frame % 8,
                                                       stage=4 if a.r < 0.14 else 5))
        if a.r < 0.82:
            sp_st = min(7, int((a.r / 0.82) * 8.0))
            a.sprite((px, floor_y - 84), starry_milk_splash(a.canvas, a.textures, stage=sp_st))
        if a.r < 0.22:
            a.sprite((px, floor_y - 12), white_flare(a.canvas, a.textures, frame % 3, 78, theme="tide"))
        if a.r < 0.86:
            rt = ease(a.r / 0.86)
            a.bg.sprite((px, floor_y + 2),
                        plasma_ring(a.canvas, a.textures, frame % 3,
                                    round(64 + 168 * rt), round(18 + 26 * rt), theme="tide"))
            if a.r > 0.14:
                a.bg.sprite((px, floor_y),
                            plasma_ring(a.canvas, a.textures, (frame + 1) % 3,
                                        round(42 + 124 * ease((a.r - 0.14) / 0.72)), 16, theme="star"))
        for n, ally in enumerate(a.targets):
            lr = clamp(a.r - n * 0.05)
            if lr < 0.68:
                a.bg.glow(offset(ally, 0, 2), "#d2f0ff", 62)
                a.bg.sprite(offset(ally, 0, -14),
                            aurora_plume(a.canvas, a.textures, (frame + n) % 4, 70, 120, theme="tide"))
            a.pixel_burst(offset(ally, 0, 14), lr, 108, 22, gravity=-34, seed=n * 7 + 11, palette=star_pal)
        if a.r < 0.90:
            for si in range(20):
                ang = -0.15 - (si / 19.0) * (pi - 0.30)
                dist = (32.0 + (si % 4) * 34.0) * ease(a.r / 0.85)
                sx = px + cos(ang) * dist * 1.45
                sy = floor_y - 10 + sin(ang) * dist * 1.05
                sz = 4 if (si % 3 == 0 and a.r < 0.55) else 2
                a.box((sx, sy), sz, sz, "#ffffff" if si % 2 == 0 else "#c8eeff")


def _oath_cut_caster(home, targets, w, r, landed):
    # Stand tall at home, flash into mid-stage during screen cut-out, return smoothly after hit.
    foe = targets[0]
    mid = (max(foe[0] + 150, min(home[0] - 80, 500)), max(195, min(244, home[1] - 12)))
    if not landed:
        if w < 0.28:
            return home
        t = ease((w - 0.28) / 0.14)
        return between(home, mid, t)
    back = ease((r - 0.56) / 0.36)
    return between(mid, home, back)


def oath_cut(a):
    """Ensifer: stand tall, screen cut-out, flash mid-stage, holy-light wavelength swoop."""
    foe = a.targets[0]
    frame = int((a.w + a.r) * 16) % 4
    # 1. Screen cuts out cleanly to stark obsidian emptiness while the caster flashes mid-stage.
    if not a.landed:
        cut_in = ease((a.w - 0.24) / 0.10)
        if cut_in > 0.05:
            a.bg.box((480, 160), 960, 321, "#04040c" if cut_in > 0.55 else "#0e0c18")
    elif a.r < 0.44:
        a.bg.box((480, 160), 960, 321, "#070712" if a.r < 0.20 else "#141222")

    # 2. Subtle aura while standing tall, plus flash-echo trails on the dash to mid-stage.
    if not a.landed and a.w < 0.34:
        a.bg.glow(offset(a.caster_home, 0, -2), "#ffe6a0", 52)
        a.bg.sprite(offset(a.caster_home, 0, -14), aurora_plume(a.canvas, a.textures, frame, 68, 118, theme="gold"))
    if 0.28 <= a.w < 0.62 and not a.landed:
        for i in range(4):
            echo = between(a.caster_home, a.caster, i / 4.0)
            a.bg.glow(offset(echo, 0, -2), "#fff3c8", 28 + i * 6)
        for j in range(14):
            t = j / 13.0
            dp = between(a.caster_home, a.caster, t)
            oy = ((j % 5) - 2) * 6
            w_px = 6 if j % 3 == 0 else 4 if j % 2 else 2
            a.bg.box(offset(dp, 0, oy), w_px, 2, "#fff8dc" if j % 2 else "#e6c468")

    # 3. Sword swoop & holy light bouncing off the blade into a rippling wavelength!
    if (not a.landed and a.w >= 0.42) or (a.landed and a.r < 0.42):
        # Soft luminous halos keeping caster and target starkly readable against the dark cut.
        a.bg.glow(offset(a.caster, 0, 0), "#ffeaad", 50)
        a.bg.glow(offset(foe, 0, 0), "#b8cde8", 44)
        swoop_t = ease((a.w - 0.42) / 0.24) if not a.landed else 1.0
        # Sweeping consecrated sword arc + blinding glint bouncing off the steel.
        if (not a.landed and a.w < 0.78) or (a.landed and a.r < 0.14):
            a.sprite(offset(a.caster, -48, -6), slash_ribbon(a.canvas, a.textures, 200, 148, theme="gold"))
            a.sprite(offset(a.caster, -62, -16), white_flare(a.canvas, a.textures, frame % 3, 52, theme="radiance"))
        # Traveling luminous wavelength pulse racing from sword point straight through the foe!
        travel = ease((a.w - 0.56) / 0.44) if not a.landed else 1.0
        sword_pt = offset(a.caster, -54, -4)
        wave_head = between(sword_pt, foe, travel)
        wave_mid = between(sword_pt, wave_head, 0.5)
        span = max(84, round(abs(sword_pt[0] - wave_head[0]) * 1.15))
        if swoop_t > 0.35 and (not a.landed or a.r < 0.34):
            a.sprite(wave_mid, wavelength_slash(a.canvas, a.textures, frame, min(360, span), 86, theme="gold"))
            a.sprite(wave_mid, wavelength_slash(a.canvas, a.textures, (frame + 2) % 4, min(320, span), 58, theme="star"))
            a.sprite(wave_head, white_flare(a.canvas, a.textures, frame % 3, 46, theme="star"))
            a.pixel_burst(wave_head, clamp((travel * 1.2) % 1), 48, 12, gravity=-8, seed=frame + 3,
                          palette=("#ffffff", "#fff2be", "#f0cc74", "#997838"))

    # 4. Crisp radiant burst & shockwave ring on impact (pure pixel-art motes!).
    if a.landed:
        if a.r < 0.24:
            a.sprite(foe, white_flare(a.canvas, a.textures, int(a.r * 16) % 3, 86, theme="star"))
        if a.r < 0.72:
            a.sprite(offset(foe, 0, 4), energy_orb(a.canvas, a.textures, frame, 58 if a.r < 0.3 else 42, theme="gold"))
        if a.r < 0.85:
            a.bg.sprite(offset(foe, 0, 34), plasma_ring(a.canvas, a.textures, frame, 44 + round(96 * a.r), 14 + round(22 * a.r), theme="gold"))
        a.pixel_burst(foe, a.r, 138, 36, gravity=-12, seed=9,
                      palette=("#ffffff", "#fff3c2", "#f0cc74", "#99783a"))


def _edge_rain_caster(home, targets, w, r, landed):
    # Act 1: Lunge quickly forward to the edge of the strike zone; freeze completely in the void;
    # Act 3: Hold dead still at the edge of the blast, returning cleanly near the end.
    cx = sum(p[0] for p in targets) / len(targets)
    cy = sum(p[1] for p in targets) / len(targets)
    edge = (min(home[0] - 40, max(cx + 185, 520)), max(198, min(246, cy + 12)))
    if not landed:
        return between(home, edge, ease(w / 0.21))
    return between(edge, home, ease((r - 0.62) / 0.34))


def edge_rain(a):
    """Ensifer: blackout & 0.5s suspension -> converging rainweb -> center-point rupture!"""
    cx = sum(p[0] for p in a.targets) / len(a.targets)
    cy = sum(p[1] for p in a.targets) / len(a.targets)
    center = (cx, cy - 4)
    frame = int((a.w + a.r) * 18) % 4

    # Act 1 & 2: Complete pitch-black void dropping in on the EXACT frame of the initial strike (w=0.22)!
    if not a.landed:
        if a.w < 0.22:
            # Lunge windup pixel trail behind the caster toward the enemy cluster.
            a.bg.glow(offset(a.caster, 0, 0), "#dce9ff", 44)
            for j in range(10):
                a.bg.box(offset(between(a.caster_home, a.caster, j / 9.0), 0, ((j % 3) - 1) * 4),
                         4 if j % 2 else 2, 2, "#b8dcff" if j % 2 else "#eaf4ff")
        else:
            # Pure pitch-black emptiness behind the real character & target sprites!
            a.bg.box((480, 160), 960, 321, "#020206")
            # Stark glowing silhouette halos for caster & every target.
            a.bg.glow(offset(a.caster, 0, -2), "#eef4ff", 46)
            for foe in a.targets:
                a.bg.glow(offset(foe, 0, -2), "#c6ddf8", 48)
            # Suspended diagonal slash line slicing across the exact strike center.
            slash_w = 240 if a.w < 0.90 else round(240 * (1 - ease((a.w - 0.90) / 0.10)))
            if slash_w > 24:
                a.sprite(center, slash_ribbon(a.canvas, a.textures, slash_w, round(slash_w * 0.72), theme="star"))

            # Act 2 (w=0.46..0.94): Eerie 0.5s silence ends -> pixel-stepped rain droplets converge inward!
            if a.w >= 0.46:
                conv = (a.w - 0.46) / 0.48  # 0..1
                # Subtle dotted pixel web tightening inward from the edges toward center.
                web_count = 24
                for i in range(web_count):
                    ang = i * tau / web_count + 0.08 * sin(i * 3.1)
                    edge_dist = 540 if abs(cos(ang)) > 0.45 else 320
                    origin = offset(center, cos(ang) * edge_dist, sin(ang) * edge_dist * 0.56)
                    reach = ease(min(1.0, conv * 1.15 - (i % 5) * 0.06))
                    if reach > 0.05:
                        tip = between(origin, center, reach)
                        for d in range(4):
                            dp = between(origin, tip, d / 4.0)
                            a.bg.box(dp, 2, 2, "#243554" if d < 2 else "#4b74aa")
                        a.pixel_streak(between(origin, center, max(0.0, reach - 0.24)), tip,
                                       "#ffffff", "#bfe2ff" if i % 2 else "#fff0c0", "#4d78b0", dots=4)
                # Dense collapsing sphere of crisp pixel-stepped raindrop clusters accelerating inward!
                for j in range(68):
                    ang = j * 2.399963 + 0.31
                    delay = (j % 13) * 0.04
                    local = (conv - delay) / 0.52
                    if not 0.0 <= local <= 1.0:
                        continue
                    accel = local * local * (0.45 + 0.55 * local)
                    max_r = 520 + (j % 7) * 28
                    r_head = max_r * (1.0 - accel)
                    streak_len = 24 + 44 * local + (j % 4) * 10
                    r_tail = r_head + streak_len
                    head = (center[0] + cos(ang) * r_head, center[1] + sin(ang) * r_head * 0.58)
                    tail = (center[0] + cos(ang) * r_tail, center[1] + sin(ang) * r_tail * 0.58)
                    mid_col = "#9fd0ff" if j % 3 else "#ffeab2"
                    tail_col = "#365684" if j % 2 else "#5c4d2e"
                    a.pixel_streak(tail, head, "#ffffff", mid_col, tail_col, dots=4 if local > 0.35 else 3)

            # Act 3 build-up (w=0.80..1.0): unstable blinding pinpoint singularity compressing at center!
            if a.w >= 0.78:
                pin = ease((a.w - 0.78) / 0.22)
                rad = round(24 + 62 * pin + 12 * sin(a.w * 60))
                a.sprite(center, white_flare(a.canvas, a.textures, int(a.w * 30) % 3, rad, theme="star"))
    else:
        # Act 3 Release: Blackness SNAPS away instantly -> massive shockwave & pixel dust blast outward!
        if a.r < 0.14:
            a.sprite(center, white_flare(a.canvas, a.textures, 0, 96, theme="star"))
        # Massive billowing wind & dust shockwave knocking debris back across the arena!
        wave = ease(a.r * 1.35)
        dust_rx = round(70 + 260 * wave)
        dust_ry = round(22 + 56 * wave)
        if a.r < 0.90:
            a.bg.sprite(offset(center, 0, 32), shockwave_dust(a.canvas, a.textures, int(a.r * 10) % 3, dust_rx, dust_ry, theme="radiance"))
            a.bg.sprite(offset(center, 0, 26), plasma_ring(a.canvas, a.textures, frame, round(dust_rx * 0.85), round(dust_ry * 0.85), theme="star"))
        if a.r < 0.56:
            a.sprite(center, energy_orb(a.canvas, a.textures, frame, 66 if a.r < 0.24 else 46, theme="star"))
        # Caster remains poised and untouched at the edge of the blast!
        if a.r < 0.65:
            a.bg.glow(offset(a.caster, 0, 0), "#dceaff", round(38 * (1 - a.r)))
        a.pixel_burst(center, a.r, 184, 42, gravity=16, seed=17,
                      palette=("#ffffff", "#cce6ff", "#88b6e6", "#445a78"))


def _bearers_vow_caster(home, targets, w, r, landed):
    # Subtle solemn bow dip while calling the sky light, then stand straight on impact.
    if not landed and 0.06 < w < 0.44:
        bow = sin(pi * (w - 0.06) / 0.38)
        return offset(home, -4 * bow, 8 * bow)
    return home


def bearers_vow(a):
    """Ensifer (Oath Blade): bow -> sky light -> colossal white fox beast -> full-screen shockwave!"""
    stage_x, stage_y = 432, 186
    ground_y = stage_y + 108
    frame = int((a.w + a.r) * 14) % 4

    # 1. Sacred oath glow around caster & standing allies during the bow.
    if a.r < 0.85:
        for n, ally in enumerate(a.targets):
            if a.w < 0.55 or a.landed:
                a.bg.glow(offset(ally, 0, -2), "#eef4ff" if n % 2 else "#ffe8aa", 44)
        if a.w < 0.50:
            a.bg.sprite(offset(a.caster, 0, -14), aurora_plume(a.canvas, a.textures, frame, 78, 128, theme="star"))

    # 2. Sky opens with a towering column of white-gold celestial light.
    pillar_open = ease((a.w - 0.14) / 0.24) * (1 - ease((a.r - 0.54) / 0.40))
    if pillar_open > 0.08:
        pw = round(176 * pillar_open) + 32
        a.bg.sprite((stage_x, 152), energy_pillar(a.canvas, a.textures, frame % 3, pw, 320, theme="star"))
        a.bg.sprite((stage_x, ground_y - 8), plasma_ring(a.canvas, a.textures, frame, round(140 * pillar_open) + 28, 28, theme="star"))

    # 3. Colossal hornless celestial white fox beast descends from the heavens!
    if not a.landed and a.w >= 0.40:
        dive_t = ease((a.w - 0.40) / 0.60)
        bx = round(stage_x + 92 * (1 - dive_t))
        by = round(-118 + (stage_y + 114) * dive_t)
        a.bg.sprite((bx + 24, by - 48), aurora_plume(a.canvas, a.textures, frame, 140, 170, theme="star"))
        a.sprite((bx, by), load_battle_sprite(a.canvas, a.textures, _CRESCENDO_ASSETS / "white-fox-dive.png"))
    elif a.landed:
        # 4. Impact slam (crouch pose) -> roaring sky-power burst (roar pose) -> FULL-SCREEN light wave!
        roaring = a.r >= 0.16
        beast_path = _CRESCENDO_ASSETS / ("white-fox-roar.png" if roaring else "white-fox-crouch.png")
        wave = ease(a.r * 1.18)
        # Crater shockwave dust & golden ground rings underneath the planted paws.
        if a.r < 0.88:
            a.bg.sprite((stage_x, ground_y - 10),
                        shockwave_dust(a.canvas, a.textures, int(a.r * 10) % 3,
                                       round(108 + 260 * wave), round(28 + 52 * wave), theme="radiance"))
            a.bg.sprite((stage_x, ground_y - 12),
                        plasma_ring(a.canvas, a.textures, frame,
                                    round(94 + 230 * wave), round(22 + 40 * wave), theme="gold"))
        if a.r < 0.36:
            a.bg.sprite((stage_x, ground_y - 12),
                        fire_dome(a.canvas, a.textures, int(a.r * 10) % 3, 62, theme="gold"))
        # Draw the colossal white fox beast solidly over the crater impact, then dissolve
        # gracefully upward into rising golden-white holy light!
        if a.r < 0.96:
            heave = -6 * sin(pi * clamp((a.r - 0.16) / 0.18)) if roaring else 4 * (1 - clamp(a.r / 0.16))
            if a.r < 0.58:
                a.sprite((stage_x, round(stage_y + heave)),
                         load_battle_sprite(a.canvas, a.textures, beast_path))
            else:
                dissolve_t = (a.r - 0.58) / 0.38
                step = min(6, 1 + int(dissolve_t * 6))
                lift_y = round(24 * ease(dissolve_t))
                a.bg.glow((stage_x, stage_y - 6 - lift_y), "#fff2be", round(98 * (1 - dissolve_t * 0.45)))
                a.sprite((stage_x, round(stage_y + heave - lift_y)),
                         dissolved_sprite(a.canvas, a.textures, beast_path, step=step, steps=6))
                # Graceful rising streams of golden-ivory holy light motes lifting skyward.
                for m in range(34):
                    mx = stage_x + ((m * 53) % 240) - 120 + sin(dissolve_t * 6 + m) * 10
                    base_y = stage_y + 92 - ((m * 37) % 165)
                    my = base_y - dissolve_t * (68 + (m % 5) * 28)
                    if my < 18:
                        continue
                    if m % 4 == 0:
                        a.spark((mx, my), max(2, round(4 * (1 - dissolve_t * 0.55))), "#fffdf0")
                    elif m % 2 == 0:
                        a.box((mx, my), 2, 6, "#ffeaa6")
                    else:
                        a.box((mx, my), 2, 2, "#fff9dc")
        # Blinding sky-power flare igniting at its roaring jaws & emitting across the ENTIRE SCREEN!
        if 0.16 <= a.r < 0.72:
            shock_t = (a.r - 0.16) / 0.56
            if shock_t < 0.34:
                a.sprite((stage_x - 86, stage_y - 54),
                         white_flare(a.canvas, a.textures, int(shock_t * 14) % 3, 86, theme="star"))
            stage_idx = min(9, int(shock_t * 10))
            a.sprite((480, 160), light_shockwave(a.canvas, a.textures, stage_idx, 960, 321, stage_x - 16, stage_y - 8))
        # Sacred golden oath halos wrapping every standing ally as the light wave sweeps over them!
        for n, ally in enumerate(a.targets):
            if a.r < 0.90:
                a.bg.sprite(offset(ally, 0, 32),
                            plasma_ring(a.canvas, a.textures, (frame + n) % 4,
                                        round(44 + 54 * a.r), round(12 + 14 * a.r), theme="gold"))
                a.bg.sprite(offset(ally, 0, -14),
                            aurora_plume(a.canvas, a.textures, (frame + n) % 4, 74, 126, theme="gold"))
        a.pixel_burst((stage_x, ground_y - 10), a.r, 188, 38, gravity=20, seed=21,
                      palette=("#fffdf0", "#f2dc98", "#c8a052", "#6e542c"))


def _boarding_rush_caster(home, targets, w, r, landed):
    # Hold for the flare signal, charge across mid-stage with the crew, vault for the anchor slam!
    foe = targets[0]
    edge = (max(foe[0] + 74, 340), max(194, min(252, foe[1] + 10)))
    if not landed:
        if w < 0.36:
            return home
        charge = ease((w - 0.36) / 0.44)
        base = between(home, edge, charge)
        hop = -26 * sin(pi * clamp((w - 0.78) / 0.22)) if w > 0.78 else 0
        return offset(base, 0, hop)
    return between(edge, home, ease((r - 0.56) / 0.38))


def boarding_rush(a):
    """Corsair: spectral flare -> phantom ship prow -> leaping crew swarm -> heavy anchor slam!"""
    foe = a.targets[0]
    frame = int((a.w + a.r) * 14) % 4
    prow_path = _CRESCENDO_ASSETS / "phantom-prow.png"
    crew_path = _CRESCENDO_ASSETS / "phantom-crew.png"
    anchor_path = _CRESCENDO_ASSETS / "phantom-anchor.png"
    mist_tint = (132, 238, 228)
    prow_pos = (808, 166)

    # 1. Act 1 (w=0.00..0.34): Corsair fires a spectral sea-flare skyward to call the ship!
    if not a.landed and a.w < 0.38:
        fx = a.caster_home[0] - 26
        flare_t = ease(a.w / 0.20)
        fy = a.caster_home[1] - 24 - 190 * flare_t
        if a.w < 0.22:
            a.pixel_streak((fx + 4, fy + 38), (fx, fy), "#ffffff", "#9ef7ec", "#3a8c8a", dots=5)
            a.spark((fx, fy), 5, "#fff8d2")
        else:
            burst_t = clamp((a.w - 0.20) / 0.18)
            a.sprite((fx, 44), white_flare(a.canvas, a.textures, frame % 3, round(68 * (1 - burst_t * 0.35)), theme="tide"))
            a.pixel_burst((fx, 44), burst_t, 92, 20, gravity=12, seed=4,
                          palette=("#ffffff", "#9ef7ec", "#f2cf78", "#2d6e70"))

    # 2. Ghostly ship's prow sways slowly on deep spectral swell, animates lantern/eyes/pennant,
    #    and dissolves in exact lockstep with the spectral waves!
    if (not a.landed and a.w >= 0.18) or (a.landed and a.r < 0.92):
        clock = a.w * 2.1 + a.r * 1.6
        bob_y = round(sin(clock * 2.0) * 3)
        ship_pos = (prow_pos[0], prow_pos[1] + bob_y)

        # Shared materialize/dissolve step so the ship and spectral tide dissipate simultaneously!
        if not a.landed and a.w < 0.38:
            mat_t = (a.w - 0.18) / 0.20
            ship_step = max(0, min(5, 5 - int(mat_t * 5)))
            dis_t = 0.0
            dissolving = False
        elif a.landed and a.r >= 0.44:
            dis_t = (a.r - 0.44) / 0.48
            ship_step = min(5, 1 + int(dis_t * 5))
            dissolving = True
        else:
            ship_step = 0
            dis_t = 0.0
            dissolving = False

        # Animated curling spectral waves ebbing in beneath the keel (dissolve with the prow!).
        if ship_step < 5:
            wave_dx1 = round(sin(clock * 1.8) * 6)
            wave_dx2 = round(cos(clock * 2.0) * 7)
            a.bg.sprite((prow_pos[0] - 28 + wave_dx1, 278),
                        spectral_waves(a.canvas, a.textures, frame, 384, 64,
                                       fade_step=ship_step, fade_steps=5))
            a.sprite((prow_pos[0] - 34 - wave_dx2, 292),
                     spectral_waves(a.canvas, a.textures, (frame + 2) % 4, 336, 48,
                                    fade_step=ship_step, fade_steps=5))

        if not a.landed and a.w < 0.38:
            a.bg.sprite(ship_pos, dissolved_sprite(a.canvas, a.textures, prow_path, step=ship_step, steps=5, tint_rgb=mist_tint))
        elif dissolving:
            a.bg.sprite(offset(ship_pos, 0, -round(10 * dis_t)),
                        dissolved_sprite(a.canvas, a.textures, prow_path, step=ship_step, steps=5, tint_rgb=mist_tint))
            for m in range(18):
                mx = prow_pos[0] - 130 + ((m * 47) % 260)
                my = 266 - ((m * 29) % 160) - dis_t * 48
                a.bg.box((mx, my), 2 if m % 2 else 4, 2, "#b8f6ec" if m % 3 else "#f0c86a")
        else:
            a.bg.sprite(ship_pos, translucent_sprite(a.canvas, a.textures, prow_path, opacity=0.80))
            # Live animated ship details bringing the haunted galleon to life:
            # 1) Flickering warm brass hanging lantern (exact offset +47, +28 from prow center)
            lan = offset(ship_pos, 47, 28)
            flicker = 28 if (int(clock * 18) % 3 == 0) else 14
            a.bg.glow(lan, "#ffcf66", flicker)
            a.spark(lan, 3 if flicker > 20 else 2, "#fff5c8")
            # 2) Eerie pulsing cyan soul-light on the skeletal figurehead
            fig = offset(ship_pos, -76, 12)
            if int(clock * 12) % 4 != 0:
                a.bg.box(fig, 4, 2, "#b8fff6")
                a.bg.box(offset(fig, 2, -2), 2, 2, "#ffffff")
            # 3) Subtle flickering teal glow from the gun-ports inside the hull
            for pi_x in (60, 94, 126):
                if (int(clock * 10) + pi_x) % 5 != 0:
                    a.bg.box(offset(ship_pos, pi_x, 58), 4, 4, "#5ee0d4" if pi_x != 94 else "#f2c868")
            # 4) Wind-torn sea-mist wisps streaming leftward from pennant, bowsprit & stern!
            for w_idx in range(9):
                drift = (clock * 2.2 + w_idx * 0.31) % 1.0
                if w_idx < 3:
                    origin = offset(ship_pos, -24, -108)  # top pennant tail
                elif w_idx < 6:
                    origin = offset(ship_pos, -148, -42)  # bowsprit tip
                else:
                    origin = offset(ship_pos, 134, 18 + (w_idx - 6) * 20)  # shattered stern
                wx = origin[0] - drift * 42
                wy = origin[1] + sin(clock * 9 + w_idx) * 4 - drift * 8
                a.bg.box((wx, wy), 4 if drift < 0.45 else 2, 2, "#aefaf0" if w_idx % 2 else "#6ad6d0")

    # 3. Act 2 (w=0.32..0.90): Chaotic wave of glowing translucent crewmates charges off the deck!
    if not a.landed and a.w >= 0.32:
        a.bg.glow(offset(a.caster, 0, 0), "#7de2d8", 44)
        crew_specs = (
            (0.32, 0.72, 168, -42, 0.80),
            (0.38, 0.78, 224, -18, 0.60),
            (0.44, 0.84, 194, -56, 0.80),
            (0.50, 0.88, 236, -6, 0.60),
            (0.56, 0.94, 180, -34, 0.80),
        )
        for idx, (t0, t1, deck_y, arc_h, op) in enumerate(crew_specs):
            local = (a.w - t0) / (t1 - t0)
            if not 0.0 <= local <= 1.0:
                continue
            start_p = (712 + (idx % 2) * 34, deck_y)
            end_p = (foe[0] - 46 - (idx % 3) * 28, foe[1] - 8 + ((idx % 3) - 1) * 14)
            cx = start_p[0] + (end_p[0] - start_p[0]) * local
            cy = start_p[1] + (end_p[1] - start_p[1]) * local + arc_h * sin(pi * local)
            a.pixel_streak((cx + 56, cy + 8), (cx + 18, cy + 2), "#d4fff8", "#6ad6d0", "#22585c", dots=4)
            if local < 0.84:
                a.sprite((cx, cy), translucent_sprite(a.canvas, a.textures, crew_path, opacity=op, tint_rgb=mist_tint))
            else:
                step = min(5, 1 + int(((local - 0.84) / 0.16) * 5))
                a.sprite((cx, cy), dissolved_sprite(a.canvas, a.textures, crew_path, step=step, steps=5, tint_rgb=mist_tint))
            if 0.62 <= local <= 0.88:
                a.sprite(offset(foe, ((idx % 3) - 1) * 18, ((idx % 2) - 0.5) * 20),
                         slash_ribbon(a.canvas, a.textures, 128, 92, theme="tide"))
                a.pixel_burst(foe, clamp((local - 0.62) / 0.26), 68, 12, gravity=10, seed=idx * 5 + 3,
                              palette=("#ffffff", "#9ef7ec", "#e8c468", "#22505a"))

    # 4. Act 3 (w=0.82..1.00 -> landed): Heavy spectral-iron anchor slams down, then dissolves into mist!
    anchor_x = foe[0] + 6
    anchor_ground_y = foe[1] - 42
    if not a.landed and a.w >= 0.82:
        drop_t = ease((a.w - 0.82) / 0.18)
        ay = round(-110 + (anchor_ground_y + 110) * drop_t)
        a.pixel_streak((anchor_x, ay - 64), (anchor_x, ay - 14), "#d4fff8", "#6ad6d0", "#1e4b52", dots=5)
        a.sprite((anchor_x, ay), load_battle_sprite(a.canvas, a.textures, anchor_path))
    elif a.landed:
        wave = ease(a.r * 1.30)
        if a.r < 0.72:
            a.bg.sprite(offset(foe, 0, 34),
                        shockwave_dust(a.canvas, a.textures, int(a.r * 10) % 2,
                                       round(96 + 192 * wave), round(24 + 34 * wave), theme="tide"))
            a.bg.sprite(offset(foe, 0, 30),
                        plasma_ring(a.canvas, a.textures, frame % 2,
                                    round(76 + 144 * wave), round(20 + 28 * wave), theme="tide"))
        if a.r < 0.20:
            a.sprite(offset(foe, 0, 6), white_flare(a.canvas, a.textures, int(a.r * 18) % 3, 84, theme="tide"))
        if a.r < 0.46:
            a.sprite(offset(foe, 0, 8), energy_orb(a.canvas, a.textures, frame % 3, 62 if a.r < 0.22 else 42, theme="tide"))
        if a.r < 0.36:
            a.sprite((anchor_x, anchor_ground_y), load_battle_sprite(a.canvas, a.textures, anchor_path))
        elif a.r < 0.88:
            dis_t = (a.r - 0.36) / 0.52
            step = min(5, 1 + int(dis_t * 5))
            a.sprite((anchor_x, anchor_ground_y - round(16 * dis_t)),
                     dissolved_sprite(a.canvas, a.textures, anchor_path, step=step, steps=5, tint_rgb=mist_tint))
        a.pixel_burst(offset(foe, 0, 10), a.r, 154, 38, gravity=22, seed=13,
                      palette=("#ffffff", "#9ef7ec", "#f2cf78", "#204c52"))


def _sea_chest_camera(w, r, landed):
    # Deep pelagic heave while dredging, sharp crack on chain-break, heavy tremor on payoff!
    if not landed:
        heave = round(sin(w * pi * 2.0) * 4)
        lift = -round(6 * ease((w - 0.52) / 0.44)) if w > 0.52 else 0
        return (0, heave + lift)
    return (0, round(-6 * (1 - ease(r / 0.45))))


def _sea_chest_caster(home, targets, w, r, landed):
    # Lunge mid-stage to haul the grappling chain, slash the iron chains, leap back as the deep erupts!
    haul_pt = (624, max(206, min(248, home[1])))
    strike_pt = (592, haul_pt[1] - 6)
    watch_pt = offset(home, -22, 0)
    if not landed:
        if w < 0.22:
            # Lean back twice while hauling the sunken chest out of the trench!
            pull = ease(w / 0.16)
            tug = 8 * sin(w * pi * 9.0) if w > 0.08 else 0
            return offset(between(home, haul_pt, pull), tug, 0)
        if w < 0.36:
            return between(haul_pt, strike_pt, ease((w - 0.22) / 0.12))
        if w < 0.56:
            hop = -18 * sin(pi * clamp((w - 0.36) / 0.20))
            return offset(between(strike_pt, watch_pt, ease((w - 0.36) / 0.20)), 0, hop)
        return watch_pt
    return between(watch_pt, home, ease((r - 0.58) / 0.36))


def sea_chest(a):
    """Corsair (Plunder the Deep): flooded abyssal trench -> 3/4 chained coffer -> 3 full-stage payoffs!"""
    outcome = a.outcome or "kraken"
    foes = a.enemies or [(240, 215)]
    foe = foes[0]
    frame = int((a.w + a.r) * 14) % 4
    clock = a.w * 2.4 + a.r * 1.8

    # Align chest X so Kraken's 420x272 multi-tentacle arc always roots in the chest AND crushes `foe`!
    chest_x = max(516, min(584, round(foe[0] + 284))) if outcome == "kraken" else 528
    water_y = 247
    chest_rest_y = 210

    closed_path = _CRESCENDO_ASSETS / "sea-chest-closed.png"
    open_hoard_path = _CRESCENDO_ASSETS / "sea-chest-open.png"
    open_abyss_path = _CRESCENDO_ASSETS / "sea-chest-abyss.png"
    front_lip_path = _CRESCENDO_ASSETS / "sea-chest-front-lip.png"

    # 1. FULL-STAGE FLOODED MIDNIGHT OCEAN TRENCH across the entire 960px lower battlefield!
    if not a.landed:
        swell = min(3, int(ease(a.w / 0.24) * 3.99))
    elif a.r < 0.72:
        swell = 3
    else:
        swell = max(0, 3 - int(((a.r - 0.72) / 0.26) * 4))

    water_mode = (
        "gold" if (outcome == "doubloons" and (a.w >= 0.40 or a.landed))
        else "maelstrom" if (outcome == "compass" and (a.w >= 0.42 or a.landed))
        else "deep"
    )
    if not a.landed or a.r < 0.96:
        a.bg.sprite((480, water_y),
                    abyssal_trench_water(a.canvas, a.textures, frame, swell, mode=water_mode))

    # 2. ACT 1 (w=0.00..0.42): Corsair hauls taut grappling chain -> 3/4 barnacle chest breaches!
    bob = round(sin(clock * 2.3) * 3)
    if not a.landed and a.w < 0.28:
        breach = ease((a.w - 0.04) / 0.24)
        cy = round(chest_rest_y + 76 * (1.0 - breach))
        is_open = False
    elif not a.landed and a.w < 0.39:
        jolt = -5 * sin(pi * ((a.w - 0.31) / 0.08)) if a.w >= 0.31 else 0
        cy = round(chest_rest_y + bob + jolt)
        is_open = False
    else:
        cy = chest_rest_y + bob
        is_open = True

    if a.landed and a.r >= 0.74:
        cy = round(cy + 68 * ease((a.r - 0.74) / 0.20))

    # Taut pixel-link iron grappling chain from Corsair's hands into the foaming trench!
    if not a.landed and a.w < 0.32:
        hand = offset(a.caster, -20, 4)
        hook = (chest_x + 28, min(286, cy + 12))
        for lk in range(15):
            lt = lk / 14.0
            lp = between(hand, hook, lt)
            sag = 8 * sin(pi * lt) * (1.0 - ease(a.w / 0.20) * 0.65)
            col = "#c8daea" if lk % 2 == 0 else "#566a82"
            a.box((lp[0], lp[1] + sag), 4 if lk % 2 == 0 else 2, 2 if lk % 2 == 0 else 4, col)

    # Churning whitewater breach waves behind & in front of the sunken coffer
    wave_fade = (max(0, 5 - int((a.w / 0.16) * 5)) if (not a.landed and a.w < 0.16)
                 else min(5, 1 + int(((a.r - 0.68) / 0.26) * 5)) if (a.landed and a.r >= 0.68)
                 else 0)
    if wave_fade < 5:
        a.bg.sprite((chest_x - 6, 266),
                    spectral_waves(a.canvas, a.textures, frame, 288, 48, fade_step=wave_fade, fade_steps=5))

    # Breach spray & dripping barnacle sea-water during Act 1
    if not a.landed and 0.06 <= a.w < 0.34:
        sp_age = clamp((a.w - 0.06) / 0.26)
        a.pixel_burst((chest_x, 256), sp_age, 108, 24, gravity=38, seed=11,
                      palette=("#ffffff", "#baf6f0", "#4daab4", "#183e4e"))

    # Render the 3/4 sunken pirate chest (with true 3-layer sandwich for Kraken!)
    chest_visible = (not a.landed) or (a.r < 0.92)
    if chest_visible:
        active_chest = (closed_path if not is_open
                        else open_hoard_path if outcome == "doubloons"
                        else open_abyss_path)
        if a.landed and a.r >= 0.68:
            d_step = min(5, 1 + int(((a.r - 0.68) / 0.24) * 5))
            a.bg.sprite((chest_x, cy),
                        dissolved_sprite(a.canvas, a.textures, active_chest,
                                         step=d_step, steps=5, tint_rgb=(132, 236, 228)))
        else:
            a.bg.sprite((chest_x, cy), load_battle_sprite(a.canvas, a.textures, active_chest))

    # Lock-shatter slash & flying broken pixel iron chain links! (w = 0.30..0.48)
    if not a.landed and 0.30 <= a.w < 0.50:
        bt = (a.w - 0.30) / 0.20
        lock_pt = (chest_x - 20, cy + 12)
        if bt < 0.52:
            a.sprite(lock_pt, slash_ribbon(a.canvas, a.textures, 168, 120, theme="gold"))
        if bt < 0.44:
            a.sprite(lock_pt, white_flare(a.canvas, a.textures, frame % 3, 72,
                                          theme="gold" if outcome == "doubloons" else "tide"))
        # Snapped iron chain links tumbling outward under gravity!
        for lk in range(10):
            ang = -pi * 0.85 + lk * 0.21
            spd = 52 + (lk % 4) * 22
            lx = lock_pt[0] + cos(ang) * spd * bt
            ly = lock_pt[1] + sin(ang) * spd * bt + 64 * bt * bt
            a.box((lx, ly), 6 if lk % 2 else 2, 2 if lk % 2 else 6, "#b8cce0" if lk % 3 == 0 else "#4a5c72")
            a.box((lx + 2, ly), 2, 2, "#1c2430")
        a.pixel_burst(lock_pt, bt, 96, 22, gravity=32, seed=7,
                      palette=("#fffdf0", "#ffe082", "#7de8e0", "#3a4c60"))

    #Foreground lapping wave crest across the lower chest hull
    if wave_fade < 5:
        a.sprite((chest_x - 12, 284),
                 spectral_waves(a.canvas, a.textures, (frame + 2) % 4, 240, 48,
                                fade_step=wave_fade, fade_steps=5))

    # =========================================================================
    # 3. THREE FULL-STAGE CINEMATIC PAYOFFS!
    # =========================================================================
    if outcome == "doubloons":
        # --- CURSED SOVEREIGN'S HOARD (Party Buff) ---
        mouth = (chest_x - 6, cy - 2)
        if (not a.landed and a.w >= 0.39) or (a.landed and a.r < 0.86):
            hoard_glow = 1.0 - (ease((a.r - 0.52) / 0.34) if a.landed else 0.0)
            if hoard_glow > 0.12:
                a.bg.glow(mouth, "#ffd970", round(78 * hoard_glow))
                a.bg.sprite((mouth[0], mouth[1] - 34),
                            aurora_plume(a.canvas, a.textures, frame, 118, 168, theme="gold"))

            # Sweeping parabolic fountain of 46 crisp 16-bit coins, rubies, emeralds & chalices!
            clock_t = ((a.w - 0.39) / 0.61 * 0.95) if not a.landed else (0.95 + a.r * 1.35)
            for idx in range(46):
                birth = (idx % 16) * 0.055 + (idx // 16) * 0.14
                life = (clock_t - birth) / 0.88
                if not 0.0 <= life <= 1.05:
                    continue
                arc = min(1.0, life)
                # Fountain sweeps gracefully upward & cascades across the entire party side!
                dest_x = 556 + ((idx * 43) % 344) - (92 if idx % 7 == 0 else 0)
                apex_h = 128 + ((idx * 31) % 118)
                px = mouth[0] + (dest_x - mouth[0]) * arc
                py = mouth[1] - apex_h * sin(pi * (arc ** 0.82)) + 68 * (arc ** 2.2)

                # Mix: 72% spinning sovereign doubloons, 11% rubies, 11% sea-emeralds, 6% golden chalices!
                kind = 3 if idx % 17 == 0 else 1 if idx % 9 == 0 else 2 if idx % 8 == 0 else 0
                spin = (int(life * 16) + idx) % 4
                if py < 282:
                    a.sprite((px, py), treasure_relic(a.canvas, a.textures, kind, spin))
                    if idx % 5 == 0 and 0.18 < arc < 0.76 and (int(clock * 14) + idx) % 3 == 0:
                        a.spark((px, py - 8), 3, "#fffef0")
                else:
                    # Crisp golden water-ripple splash where each coin hits the flooded sea!
                    rip = clamp((life - 0.82) / 0.23)
                    rw = 8 + round(18 * rip)
                    a.box((px, 282), rw, 2, "#ffe999" if rip < 0.5 else "#c8963e")

        if a.landed:
            if a.r < 0.20:
                a.sprite(mouth, white_flare(a.canvas, a.textures, frame % 3, 84, theme="gold"))
            # Sovereign aura plumes & golden water rings igniting across the party anchors!
            for n, ally in enumerate(a.targets):
                lr = clamp(a.r - n * 0.06)
                if lr < 0.84:
                    a.bg.glow(offset(ally, 0, -4), "#ffe28a", 58)
                    a.bg.sprite(offset(ally, 0, -18),
                                aurora_plume(a.canvas, a.textures, (frame + n) % 4, 86, 144, theme="gold"))
                    a.bg.sprite(offset(ally, 0, 32),
                                plasma_ring(a.canvas, a.textures, (frame + n) % 4,
                                            round(54 + 88 * lr), round(14 + 18 * lr), theme="gold"))
                a.pixel_burst(offset(ally, 0, -8), lr, 118, 22, gravity=-18, seed=n * 5 + 3,
                              palette=("#fffef2", "#ffe484", "#e09a38", "#6e4418"))

    elif outcome == "compass":
        # --- THE MAELSTROM ASTROLABE (All-Enemy Heavy Water/Dark AoE) ---
        mouth = (chest_x - 10, cy - 2)
        mid_x = sum(p[0] for p in foes) / len(foes)
        mid_y = max(238, round(sum(p[1] for p in foes) / len(foes) + 24))

        # Rolling ghostly sea-fog pouring across the enemy formation
        if (not a.landed and a.w >= 0.44) or (a.landed and a.r < 0.90):
            mist_stage = (min(3, int(((a.w - 0.44) / 0.56) * 4)) if not a.landed
                          else min(7, 4 + int(a.r * 4)))
            a.bg.sprite((480, 160),
                        billowing_black_smoke(a.canvas, a.textures, mist_stage, round(mid_x), sea_mist=True))

        # 3D perspective-foreshortened Mariner's Astrolabe & Whirlpool projected under all enemies!
        if (not a.landed and a.w >= 0.42) or (a.landed and a.r < 0.78):
            locked = a.landed or (a.w >= 0.86)
            astro_f = int((a.w + a.r) * 18) % 4
            a.bg.sprite((mid_x, mid_y),
                        maelstrom_astrolabe(a.canvas, a.textures, astro_f, locked=locked))
            if not a.landed:
                # Screaming cyan/violet spirit-wisp streams spiraling from open chest into the astrolabe!
                stream_t = clamp((a.w - 0.42) / 0.48)
                for sp in range(14):
                    u = ((stream_t * 1.6 + sp * 0.13) % 1.0)
                    sx, sy = between(mouth, (mid_x, mid_y - 8), u)
                    arc_y = sy - 58 * sin(pi * u) + sin(u * 12.0 + sp) * 12
                    tail = (sx + 18, arc_y - 4)
                    a.pixel_streak(tail, (sx, arc_y),
                                   "#e8fffc", "#64dcd6" if sp % 2 else "#a678e8", "#1e3c52", dots=4)
                # Razor star-glint when the giant foreshortened mariner's needle SNAPS LOCKED!
                if a.w >= 0.86:
                    a.sprite((mid_x, mid_y - 6),
                             white_flare(a.canvas, a.textures, frame % 3, 78, theme="tide"))

        # Impact: Towering roaring dark-water & sea-foam geysers erupt skyward through EVERY enemy!
        if a.landed:
            for n, enemy in enumerate(foes):
                lr = clamp(a.r - n * 0.07)
                if lr <= 0.0:
                    continue
                if lr < 0.20:
                    a.sprite(offset(enemy, 0, -6),
                             white_flare(a.canvas, a.textures, (frame + n) % 3, 76, theme="tide"))
                if lr < 0.74:
                    g_stage = 0 if lr < 0.14 else 1 if lr < 0.50 else 2
                    a.sprite((enemy[0], 158),
                             abyssal_waterspout(a.canvas, a.textures, (frame + n) % 3, stage=g_stage))
                    wave = ease(lr / 0.72)
                    a.bg.sprite(offset(enemy, 0, 32),
                                shockwave_dust(a.canvas, a.textures, (frame + n) % 2,
                                               round(88 + 144 * wave), round(22 + 26 * wave), theme="tide"))
                a.pixel_burst(offset(enemy, 0, -16), lr, 156, 34, gravity=26, seed=n * 7 + 5,
                              palette=("#f0ffff", "#86e8e4", "#6e52b4", "#161830"))

    else:
        # --- WRATH OF THE LEVIATHAN (Call Stone + Kraken's Tentacles erupting strictly from chest!) ---
        # Emit the glowing Call Stone (blue/black/white/red matching the caster's vessel stone)
        # straight out of the cracked open chest right before the Kraken surges forth!
        stone_themes = {
            "first_stone": ("#5ec6ff", "#e8fbff", "#66d2ff", "#216ab8", "#0c2246"),
            "noktakoro": ("#8f62d8", "#f0e6ff", "#b890f0", "#4b2c78", "#120a20"),
            "senbranka": ("#fff6df", "#ffffff", "#fff9e6", "#c4d6ef", "#586882"),
            "granina": ("#ff5640", "#fff0ea", "#ff8e6e", "#cf2926", "#460c12"),
        }
        s_glow, s_hi, s_mid, s_dark, s_edge = stone_themes.get(a.stone, stone_themes["first_stone"])
        if not a.landed and 0.36 <= a.w < 0.60:
            st = (a.w - 0.36) / 0.24
            rise_y = cy - 6 - round(44 * ease(min(1.0, st * 1.45)))
            stone_p = (chest_x - 4, rise_y)
            a.glow(stone_p, s_glow, 48 if st < 0.7 else 66)
            # Crisp 2px faceted pixel Call Stone crystal rising from inside the coffer!
            a.diamond(stone_p, 8, 12, s_dark, s_edge)
            a.diamond(offset(stone_p, -1, -2), 5, 7, s_mid)
            a.box(offset(stone_p, -2, -4), 4, 4, s_hi)
            a.spark(stone_p, 4 if st < 0.65 else 7, s_mid)
            a.pixel_burst(stone_p, clamp((st * 1.3) % 1.0), 56, 12, gravity=-14, seed=29,
                          palette=(s_hi, s_mid, s_dark, s_edge))

        # Ominous predatory Leviathan eyes glinting inside the open chest mouth before the slam!
        if not a.landed and 0.44 <= a.w < 0.94:
            blink = 2 if a.w > 0.84 else 4
            for ex_off in (-16, 4):
                ep = (chest_x + ex_off, cy + 4)
                a.bg.glow(ep, "#5be8dc", 18)
                a.bg.box(ep, 6, blink, "#ffe878")
                a.bg.box(ep, 2, blink, "#ffffff")

        # 3D-sculpted multi-tentacle Leviathan sprite (420x272), rooted strictly INSIDE the chest
        # AND masked by `sea-chest-front-lip.png` so every single limb surges out of the coffer!
        kraken_pos = (chest_x - 150, cy - 84)
        drew_kraken = False
        spray_pal = ("#f4ffff", "#a4f0ec", "#46a2b4", "#18384e")
        if not a.landed and a.w >= 0.43:
            kt = (a.w - 0.43) / 0.57
            k_name = ("kraken-breach-0.png" if kt < 0.30
                      else "kraken-breach-1.png" if kt < 0.64
                      else "kraken-breach-2.png")
            sway_x = round(sin(kt * pi * 3.0) * 3)
            a.bg.sprite((kraken_pos[0] + sway_x, kraken_pos[1]),
                        load_battle_sprite(a.canvas, a.textures, _CRESCENDO_ASSETS / k_name))
            drew_kraken = True
            # Skyward water particles & spray flung outward along the whipping tentacle arc!
            whip_origin = (
                (chest_x - 42, cy - 72) if kt < 0.30
                else (chest_x - 138, cy - 118) if kt < 0.64
                else (chest_x - 188, cy - 108)
            )
            a.pixel_burst(whip_origin, clamp((kt * 2.2) % 1.0), 118, 22, gravity=34, seed=int(kt * 10) + 17,
                          palette=spray_pal)
            for dr in range(18):
                # Continuous whipping sea-spray arcs flinging high across the upper sky!
                phase = ((kt * 2.6 + dr * 0.17) % 1.0)
                ang = -pi * 0.88 + (dr % 9) * 0.24
                spd = 86 + (dr % 5) * 38
                sx = whip_origin[0] + cos(ang) * spd * phase
                sy = max(16, whip_origin[1] + sin(ang) * spd * phase + 54 * phase * phase)
                if dr % 4 == 0 and phase < 0.65:
                    a.box((sx, sy), 4, 4, "#e8ffff" if dr % 8 == 0 else "#98e8e6")
                else:
                    a.box((sx, sy), 2, 2, "#c6faf6" if phase < 0.5 else "#56b2c2")
        elif a.landed and a.r < 0.86:
            k_name = "kraken-slam-0.png" if a.r < 0.28 else "kraken-slam-1.png"
            k_path = _CRESCENDO_ASSETS / k_name
            slam_jolt = round(8 * sin(a.r * 42.0) * (1.0 - a.r)) if a.r < 0.24 else 0
            if a.r < 0.52:
                a.sprite((kraken_pos[0], kraken_pos[1] + slam_jolt),
                         load_battle_sprite(a.canvas, a.textures, k_path))
            else:
                d_step = min(5, 1 + int(((a.r - 0.52) / 0.34) * 5))
                a.sprite((kraken_pos[0], kraken_pos[1] - round(10 * ((a.r - 0.52) / 0.34))),
                         dissolved_sprite(a.canvas, a.textures, k_path,
                                          step=d_step, steps=5, tint_rgb=(126, 234, 228)))
            drew_kraken = a.r < 0.68
            # Heavy sky-high water spray flung up across the entire left sky from the whip slam!
            if a.r < 0.64:
                slam_spray = clamp(a.r / 0.64)
                for dr in range(26):
                    ang = -pi * 0.94 + (dr % 13) * 0.14
                    spd = 135 + (dr % 6) * 42
                    sx = foe[0] + 24 + cos(ang) * spd * slam_spray
                    sy = max(16, foe[1] - 24 + sin(ang) * spd * slam_spray + 82 * slam_spray * slam_spray)
                    if dr % 3 == 0 and slam_spray < 0.55:
                        a.box((sx, sy), 4, 4, "#f0ffff" if dr % 6 == 0 else "#8ae6e4")
                    else:
                        a.box((sx, sy), 2, 2, "#c6faf6" if slam_spray < 0.45 else "#4da8b8")

        # Complete the 3-layer 3D chest sandwich by drawing the front chest rim OVER the tentacle roots!
        if drew_kraken and chest_visible and (not a.landed or a.r < 0.68):
            layer = a.bg if not a.landed else a
            layer.sprite((chest_x, cy), load_battle_sprite(a.canvas, a.textures, front_lip_path))
            if wave_fade < 5 and a.landed:
                a.sprite((chest_x - 12, 284),
                         spectral_waves(a.canvas, a.textures, (frame + 2) % 4, 240, 48,
                                        fade_step=wave_fade, fade_steps=5))

        # Colossal whitewater tidal crash & abyssal crater shockwave when the Kraken limb slams down!
        if a.landed:
            wave = ease(a.r * 1.28)
            if a.r < 0.22:
                a.sprite(offset(foe, 0, 4), white_flare(a.canvas, a.textures, frame % 3, 96, theme="tide"))
            if a.r < 0.44:
                sp_stage = 0 if a.r < 0.22 else 2
                a.bg.sprite((foe[0], 170),
                            abyssal_waterspout(a.canvas, a.textures, frame % 3, stage=sp_stage))
            if a.r < 0.78:
                a.bg.sprite(offset(foe, 0, 34),
                            shockwave_dust(a.canvas, a.textures, int(a.r * 10) % 2,
                                           round(128 + 224 * wave), round(30 + 40 * wave), theme="tide"))
                a.bg.sprite(offset(foe, 0, 28),
                            plasma_ring(a.canvas, a.textures, frame % 4,
                                        round(96 + 188 * wave), round(22 + 34 * wave), theme="tide"))
            a.pixel_burst(offset(foe, 0, 8), a.r, 196, 48, gravity=28, seed=23,
                          palette=("#f2ffff", "#8cebe6", "#387e92", "#141a2e"))


def slack_water(a):
    """Tidecaller (4/4): dead-calm mirror stillness -> pure cleansing ring -> clarity shafts (+6 MP)."""
    frame = int((a.w + a.r) * 12) % 4
    px = sum(p[0] for p in a.targets) / len(a.targets)
    py = sum(p[1] for p in a.targets) / len(a.targets)
    clear_pal = ("#ffffff", "#e4f8ff", "#98d8f0", "#467aa6")

    # 1. Serene mirror-still twilight pool settling across the entire lower arena
    if not a.landed:
        stage = 0 if a.w < 0.22 else 1 if a.w < 0.46 else 2 if a.w < 0.74 else 3
    else:
        stage = 3 if a.r < 0.24 else 4 if a.r < 0.62 else 5
    if not a.landed or a.r < 0.94:
        a.bg.sprite((480, 244), slack_water_pool(a.canvas, a.textures, stage))

    # 2. Beat 2: Expanding pearl-cyan cleansing ring washing dark/poison specks upward into pale bubbles
    if not a.landed and a.w >= 0.40:
        rt = ease((a.w - 0.40) / 0.60)
        a.bg.sprite((a.caster_home[0], a.caster_home[1] + 28),
                    plasma_ring(a.canvas, a.textures, frame % 4,
                                round(56 + 240 * rt), round(14 + 40 * rt), theme="tide"))
        for i in range(18):
            life = ((rt * 1.45 - (i % 6) * 0.12))
            if not 0.0 <= life <= 1.0:
                continue
            bx = px - 72 + ((i * 33) % 144) + sin(life * 5.0 + i) * 6
            by = py + 24 - life * (84 + (i % 4) * 20)
            col = "#564872" if life < 0.28 else "#9ce4f2" if life < 0.68 else "#ffffff"
            a.box((bx, by), 4 if (i % 4 == 0 and life > 0.35) else 2, 2, col)

    # 3. Beat 3: Soft vertical shafts of pale blue-white clarity light + rising MP droplets (+6 MP)
    if a.landed:
        fade = 1.0 - ease((a.r - 0.56) / 0.40)
        if fade > 0.08:
            a.bg.sprite((px, py - 24),
                        energy_pillar(a.canvas, a.textures, frame % 3, round(136 * fade) + 28, 280, theme="star"))
        if a.r < 0.26:
            a.sprite((px, py - 6), white_flare(a.canvas, a.textures, frame % 3, 62, theme="star"))
        for n, ally in enumerate(a.targets):
            lr = clamp(a.r - n * 0.05)
            if lr < 0.78:
                a.bg.glow(offset(ally, 0, -2), "#a8e6ff", 54)
                a.bg.sprite(offset(ally, 0, -18),
                            aurora_plume(a.canvas, a.textures, (frame + n) % 4, 72, 130, theme="tide"))
            if lr < 0.88:
                a.bg.sprite(offset(ally, 0, 30),
                            plasma_ring(a.canvas, a.textures, (frame + n) % 4,
                                        round(42 + 64 * lr), round(12 + 14 * lr), theme="star"))
            a.pixel_burst(offset(ally, 0, 2), lr, 98, 20, gravity=-26, seed=n * 7 + 4, palette=clear_pal)
        if 0.14 <= a.r < 0.94:
            em = (a.r - 0.14) / 0.80
            for m in range(16):
                mx = px - 78 + ((m * 35) % 156) + sin(em * 4.0 + m) * 5
                my = py + 16 - em * (92 + (m % 4) * 22)
                if my > 20:
                    a.box((mx, my), 4 if m % 3 == 0 else 2, 2, "#ffffff" if m % 2 else "#9ee6ff")


def _riptide_camera(w, r, landed):
    # Gentle floating tilt while the maiden charges the giant water sphere, sharp snap on throw impact!
    if not landed:
        return (0, round(-6 * ease((w - 0.14) / 0.56)))
    return (0, round(-6 * (1 - ease(r / 0.55))))


def riptide(a):
    """Tidecaller: spectral water shrine maiden charges a giant spinning water orb -> true water hit!"""
    foe = a.targets[0]
    frame = int((a.w + a.r) * 14) % 4
    clock = a.w * 2.2 + a.r * 1.8
    maiden_path = _CRESCENDO_ASSETS / "water-maiden.png"
    mist_tint = (132, 224, 255)
    float_y = round(sin(clock * 2.4) * 4)
    maiden_pos = (646, 166 + float_y)
    # Exact outstretched casting hand focus point slightly left of the maiden sprite (210x252)
    orb_charge_pos = (maiden_pos[0] - 118, maiden_pos[1] - 18)
    spray_pal = ("#f4ffff", "#a6e8ff", "#3b9de0", "#143868")

    # 1. Materialize/dissolve step shared cleanly between the maiden AND her swirling base water!
    if not a.landed and a.w < 0.28:
        mat_t = max(0.0, (a.w - 0.06) / 0.22)
        m_step = max(0, min(5, 5 - int(mat_t * 5)))
        dissolving = False
    elif a.landed and a.r >= 0.36:
        dis_t = (a.r - 0.36) / 0.56
        m_step = min(5, 1 + int(dis_t * 5))
        dissolving = True
    else:
        m_step = 0
        dissolving = False

    # Swirling spectral water ringing the maiden's mist hem (syncs dissolve with her!)
    if (not a.landed and a.w >= 0.06) or (a.landed and a.r < 0.90):
        if m_step < 5:
            a.bg.sprite((maiden_pos[0] - 8, 272),
                        spectral_waves(a.canvas, a.textures, frame, 288, 64,
                                       fade_step=m_step, fade_steps=5))
            a.sprite((maiden_pos[0] - 16, 286),
                     spectral_waves(a.canvas, a.textures, (frame + 2) % 4, 240, 48,
                                    fade_step=m_step, fade_steps=5))
        if m_step < 5:
            # Soft celestial blue spirit aura surrounding the maiden
            a.bg.glow(offset(maiden_pos, -8, -14), "#6cc8ff", 74)
            if not dissolving:
                a.bg.sprite(offset(maiden_pos, -8, -6),
                            aurora_plume(a.canvas, a.textures, frame, 118, 174, theme="tide"))
            if m_step == 0 and not dissolving:
                a.bg.sprite(maiden_pos, translucent_sprite(a.canvas, a.textures, maiden_path,
                                                           opacity=0.80, tint_rgb=mist_tint))
            else:
                lift = round(14 * ((a.r - 0.36) / 0.56)) if dissolving else 0
                a.bg.sprite(offset(maiden_pos, 0, -lift),
                            dissolved_sprite(a.canvas, a.textures, maiden_path,
                                             step=m_step, steps=5, tint_rgb=mist_tint))
            if dissolving:
                for m in range(16):
                    mx = maiden_pos[0] - 72 + ((m * 39) % 144)
                    my = 260 - ((m * 31) % 175) - ((a.r - 0.36) / 0.56) * 44
                    if my > 20:
                        a.bg.box((mx, my), 4 if m % 3 == 0 else 2, 2, "#b4ecff" if m % 2 else "#ffffff")

    # 2. Slowly growing GIANT spinning ball of water -> hurled straight at the single target!
    if not a.landed and a.w >= 0.20:
        if a.w < 0.78:
            # Slow, dramatic growth from 24px -> colossal 136px swirling sphere!
            gt = (a.w - 0.20) / 0.58
            orb_r = 24 + round(112 * ease(gt))
            orb_pos = offset(orb_charge_pos, round(sin(gt * pi * 2.0) * 3), round(cos(gt * pi * 2.0) * 2))
            # Spiraling pixel water streams feeding inward from the surrounding tide into the growing orb!
            for s in range(18):
                ang = s * (tau / 18.0) + clock * 2.6
                phase = ((gt * 2.4 + s * 0.19) % 1.0)
                dist = (orb_r * 0.55 + 98) * (1.0 - phase) + orb_r * 0.22
                px = orb_pos[0] + cos(ang) * dist
                py = orb_pos[1] + sin(ang) * dist * 0.72
                tail = (px + cos(ang) * 14, py + sin(ang) * 10)
                a.pixel_streak(tail, (px, py), "#f4ffff", "#82d8ff", "#266db8", dots=3)
            a.bg.glow(orb_pos, "#62c6ff", min(84, round(orb_r * 0.75)))
            a.sprite(orb_pos, spinning_water_orb(a.canvas, a.textures, int(a.w * 20) % 4, orb_r))
        else:
            # Act 3: HURLED across the arena into the single target with foaming wake trails!
            tt = ease((a.w - 0.78) / 0.22)
            orb_pos = between(orb_charge_pos, offset(foe, 8, -4), tt)
            for wk in range(12):
                wt = max(0.0, tt - wk * 0.045)
                wp = between(orb_charge_pos, offset(foe, 8, -4), wt)
                oy = ((wk % 5) - 2) * 12
                a.bg.box((wp[0] + 24, wp[1] + oy), 6 if wk % 2 else 4, 2,
                         "#e6fbff" if wk % 3 == 0 else "#6cc8f8")
            a.bg.glow(orb_pos, "#72d4ff", 88)
            a.sprite(orb_pos, spinning_water_orb(a.canvas, a.textures, int(a.w * 24) % 4, 136))

    # 3. Impact detonation: true water eruption across the single enemy!
    if a.landed:
        wave = ease(a.r * 1.25)
        if a.r < 0.22:
            a.sprite(offset(foe, 0, -4), white_flare(a.canvas, a.textures, frame % 3, 94, theme="tide"))
        if a.r < 0.44:
            # Shattering sphere flash fading into roaring tidal spout!
            orb_fade_r = max(48, round(136 * (1.0 - a.r * 1.1)))
            a.sprite(offset(foe, 0, -2), spinning_water_orb(a.canvas, a.textures, frame, orb_fade_r))
        if a.r < 0.62:
            g_stage = 0 if a.r < 0.14 else 1 if a.r < 0.40 else 2
            a.bg.sprite((foe[0], 158), abyssal_waterspout(a.canvas, a.textures, frame % 3, stage=g_stage))
        if a.r < 0.80:
            a.bg.sprite(offset(foe, 0, 32),
                        shockwave_dust(a.canvas, a.textures, frame % 2,
                                       round(108 + 208 * wave), round(26 + 38 * wave), theme="tide"))
            a.bg.sprite(offset(foe, 0, 26),
                        plasma_ring(a.canvas, a.textures, frame % 4,
                                    round(88 + 168 * wave), round(22 + 32 * wave), theme="tide"))
        a.pixel_burst(offset(foe, 0, -6), a.r, 188, 44, gravity=26, seed=31, palette=spray_pal)
def _flood_tide_camera(w, r, landed):
    # Gentle rhythmic oceanic swell rocking as the two healing tides roll in and ebb out.
    if not landed:
        return (0, round(sin(w * pi) * 4))
    return (0, round(sin(r * pi * 2.0) * 3 * (1 - r)))


def flood_tide(a):
    """Tidecaller (Ondastela): healing tide surges from behind, ebbs in & out twice (3-turn regen)."""
    frame = int((a.w + a.r) * 12) % 4
    clock = a.w * 2.0 + a.r * 2.2
    tide_pal = ("#ffffff", "#d8fffc", "#66d8e0", "#226a8c")
    gold_pal = ("#fffef2", "#fff0a8", "#74e8e2", "#1e6884")
    px = sum(p[0] for p in a.targets) / len(a.targets)
    py = sum(p[1] for p in a.targets) / len(a.targets)

    # Compute smooth double ebb-and-flow reach (0..5):
    #   Wave 1 surges IN behind the Tidecaller -> peaks at contact (reach=5) -> ebbs OUT (reach=2)
    #   Wave 2 rolls gently IN again (reach=4) -> ebbs smoothly back OUT (reach=0) leaving 3-turn glow!
    if not a.landed:
        surge = ease((a.w - 0.06) / 0.86)
        reach = min(5, int(surge * 5.99))
        crest_x = round(920 - surge * 540)
        wave_fade = max(0, min(5, 5 - int((a.w / 0.22) * 5))) if a.w < 0.22 else 0
    elif a.r < 0.36:
        # Wave 1 ebbs back out rightward toward the caster
        ebb1 = ease(a.r / 0.36)
        reach = max(2, 5 - int(ebb1 * 3.4))
        crest_x = round(380 + ebb1 * 260)
        wave_fade = 0
    elif a.r < 0.68:
        # Wave 2 rolls gently back IN, delivering the lingering 3-turn regen echo!
        in2 = sin(pi * ((a.r - 0.36) / 0.32))
        reach = min(4, 2 + int(in2 * 2.8))
        crest_x = round(640 - in2 * 180)
        wave_fade = 0
    else:
        # Final clean recession out past the Tidecaller
        out2 = ease((a.r - 0.68) / 0.30)
        reach = max(0, 2 - int(out2 * 2.6))
        crest_x = round(640 + out2 * 280)
        wave_fade = min(5, int(out2 * 5.99))

    # 1. Luminous full-width healing tide sheet rolling in & out across the floor!
    if wave_fade < 5:
        a.bg.sprite((480, 232), flood_tide_sheet(a.canvas, a.textures, frame, reach))
        # Breaking white-foam curling waves riding the moving front edge!
        a.bg.sprite((crest_x, 266),
                    spectral_waves(a.canvas, a.textures, frame, 336, 64,
                                   fade_step=wave_fade, fade_steps=5))
        a.sprite((crest_x + 42, 286),
                 spectral_waves(a.canvas, a.textures, (frame + 2) % 4, 288, 48,
                                fade_step=wave_fade, fade_steps=5))

    # 2. Gentle rising sea-spray droplets and warm pearl-aqua mist drifting off the caster & crest
    if not a.landed and a.w >= 0.14:
        for i in range(16):
            life = ((clock * 1.6 + i * 0.19) % 1.0)
            sx = crest_x + 40 + (i * 29) % 240
            sy = 264 - life * (86 + (i % 4) * 26)
            col = "#fff7c8" if i % 5 == 0 else "#d8fffc" if i % 2 else "#72dce4"
            a.box((sx, sy), 4 if (i % 4 == 0 and life < 0.55) else 2, 2, col)

    # 3. Wave 1 healing crest + Wave 2 lingering 3-turn regen pulse across every party member!
    if a.landed:
        # Three gentle luminous concentric water-rings echoing out across the party (3-turn motif!)
        for n, ally in enumerate(a.targets):
            lr = clamp(a.r - n * 0.05)
            if lr < 0.78:
                a.bg.glow(offset(ally, 0, 2), "#88f2ea", 58)
                a.bg.sprite(offset(ally, 0, -16),
                            aurora_plume(a.canvas, a.textures, (frame + n) % 4, 78, 134, theme="tide"))
            if lr < 0.42:
                orb_r = round(34 + 26 * sin(pi * lr / 0.42))
                a.sprite(offset(ally, 0, 4), energy_orb(a.canvas, a.textures, (frame + n) % 3, orb_r, theme="tide"))
            # Expanding ripple ring #1 (initial heal)
            if lr < 0.56:
                r1 = ease(lr / 0.56)
                a.bg.sprite(offset(ally, 0, 32),
                            plasma_ring(a.canvas, a.textures, (frame + n) % 4,
                                        round(48 + 76 * r1), round(14 + 18 * r1), theme="tide"))
            # Expanding ripple ring #2 (contiguous 3-turn regen echo!)
            if 0.34 <= lr < 0.94:
                r2 = ease((lr - 0.34) / 0.60)
                a.bg.sprite(offset(ally, 0, 30),
                            plasma_ring(a.canvas, a.textures, (frame + n + 2) % 4,
                                        round(44 + 84 * r2), round(12 + 20 * r2), theme="gold"))
            a.pixel_burst(offset(ally, 0, 6), lr, 108, 22, gravity=-24, seed=n * 5 + 3,
                          palette=gold_pal if n % 2 else tide_pal)
        if a.r < 0.24:
            a.sprite((px, py - 2), white_flare(a.canvas, a.textures, frame % 3, 66, theme="tide"))
        # Soft floating pearl-cyan healing motes still drifting upward after wave 2 ebbs!
        if 0.44 <= a.r < 0.98:
            em = (a.r - 0.44) / 0.54
            for m in range(18):
                mx = px - 90 + ((m * 37) % 180) + sin(em * 5.0 + m) * 8
                my = py + 24 - em * (78 + (m % 5) * 18)
                if my > 18:
                    a.box((mx, my), 4 if m % 4 == 0 else 2, 2, "#fff5c2" if m % 3 == 0 else "#aef8f4")
def _admirals_gale_camera(w, r, landed):
    # Lean back as pressure builds behind the player, then surge hard leftward with the gust!
    if not landed:
        if w < 0.42:
            return (round(8 * ease(w / 0.42)), 0)
        return (round(8 - 22 * ease((w - 0.42) / 0.58)), 0)
    return (round(-14 * (1 - ease(r / 0.72))), 0)


def admirals_gale(a):
    """Corsair (4/4): roaring pure-wind gale surges from behind the player across every foe!"""
    frame = int((a.w + a.r) * 16) % 4
    clock = a.w * 2.2 + a.r * 1.8
    origin_x = min(920, max(820, a.caster_home[0] + 110))
    ground_y = 266
    wind_pal = ("#ffffff", "#d2f8fa", "#6ec8d4", "#24586a")

    # 1. Act 1 (w = 0.00..0.44): High-pressure gale wall builds directly behind the Corsair!
    if not a.landed and a.w < 0.46:
        swell = ease(a.w / 0.42)
        wall_x = round(origin_x + 40 * (1 - swell))
        a.bg.sprite((wall_x, 162), gale_front(a.canvas, a.textures, frame))
        a.bg.sprite((a.caster_home[0] + 36, ground_y + 2),
                    shockwave_dust(a.canvas, a.textures, frame % 2,
                                   round(96 + 96 * swell), round(22 + 18 * swell), theme="tide"))
        # Swirling intake pixel wind-streaks pulling hard toward the caster's back!
        for i in range(18):
            t = ((clock * 1.8 + i * 0.19) % 1.0)
            sy = 46 + (i * 15) % 230
            sx = a.caster_home[0] - 240 + (origin_x - (a.caster_home[0] - 240)) * t
            a.pixel_streak((sx - 34, sy + 2), (sx, sy), "#f4ffff", "#8ee2ea", "#2a6476", dots=4)

    # 2. Act 2 (w = 0.40..1.0 -> landed): Full-width racing wind-shear sheets & colossal gust front!
    if (not a.landed and a.w >= 0.38) or (a.landed and a.r < 0.88):
        # Continuous racing horizontal gale bands tearing across the ENTIRE arena!
        a.bg.sprite((480, 160), wind_shear_band(a.canvas, a.textures, frame, 960, 280))
        # Colossal curved wind front blasting from behind the player right across all foes!
        if not a.landed:
            surge_t = ease((a.w - 0.38) / 0.62)
            gust_x = round(origin_x - surge_t * 680)
        else:
            gust_x = round((origin_x - 680) - ease(a.r / 0.68) * 440)
        if gust_x > -220:
            a.sprite((gust_x, 162), gale_front(a.canvas, a.textures, frame))
            # Secondary layered slipstream crest trailing close behind the main wall
            a.bg.sprite((gust_x + 160, 168), gale_front(a.canvas, a.textures, (frame + 2) % 4))
        # Whipping horizontal sea-air & salt-spray pixel streaks hurtling right-to-left!
        for j in range(28):
            phase = ((clock * 3.4 + j * 0.13) % 1.0)
            py = 26 + (j * 23) % 268
            px = 950 - phase * 980
            streak_len = 26 + (j % 4) * 14
            col = "#f4ffff" if j % 4 == 0 else "#9ceaf0" if j % 2 else "#4eaab8"
            a.pixel_streak((px + streak_len, py), (px, py), col, "#6ac8d6", "#205468", dots=4)

    # 3. Act 3 (landed): Full-enemy wind shear impacts, vortex rings & billowing dust!
    if a.landed:
        for n, foe in enumerate(a.targets):
            lr = clamp(a.r - n * 0.06)
            if lr < 0.22:
                a.sprite(offset(foe, -6, 0), white_flare(a.canvas, a.textures, (frame + n) % 3, 76, theme="tide"))
            if lr < 0.80:
                wave = ease(lr * 1.25)
                a.bg.sprite(offset(foe, -8, 32),
                            shockwave_dust(a.canvas, a.textures, (frame + n) % 2,
                                           round(92 + 168 * wave), round(22 + 30 * wave), theme="radiance"))
                a.bg.sprite(offset(foe, 0, 26),
                            plasma_ring(a.canvas, a.textures, (frame + n) % 4,
                                        round(64 + 132 * wave), round(16 + 24 * wave), theme="tide"))
            a.pixel_burst(offset(foe, -14, 0), lr, 148, 32, gravity=6, seed=n * 9 + 5, palette=wind_pal)
def _arsenal_camera(w, r, landed):
    # Subtle upward pull as the sky aperture swells -> heavy atmospheric slam when tempest hits!
    if not landed:
        if 0.32 <= w < 0.72:
            return (0.0, round(10.0 * ease((w - 0.32) / 0.40)))
        if 0.72 <= w < 0.84:
            return (0.0, 10.0)
        if w >= 0.84:
            return (0.0, round(10.0 - 16.0 * ease((w - 0.84) / 0.16)))
        return (0.0, 0.0)
    if r < 0.24:
        return (0.0, round(-6.0 * (1.0 - r / 0.24)))
    return (0.0, 0.0)


def arsenal_sky(a):
    """Ensifer (Senbranka): raise hand & fire vertical sky-beam -> small circle swells -> giant wind-wrapped beam slams down!"""
    center_x = sum(p[0] for p in a.targets) / len(a.targets)
    ground_y = max(p[1] for p in a.targets) + 32
    frame = int((a.w * 24 + a.r * 18)) % 24
    gold_pal = ("#fffdf0", "#f8da84", "#d69234", "#6e441c")
    hand_pt = offset(a.caster, -8, -28)
    cast_sky_pt = (hand_pt[0], 56)
    target_sky_pt = (center_x, 56)

    # Act 1: Rising golden caster aura while player raises hand with Call Stone glint
    if a.r < 0.56:
        aura = ease(a.w / 0.22) * (1.0 - ease((a.r - 0.18) / 0.38))
        if aura > 0.12:
            a.bg.glow(offset(a.caster, 0, -4), "#ffd46e", round(58 * aura) + 12)
            a.bg.sprite(offset(a.caster, 0, -14), aurora_plume(a.canvas, a.textures, frame % 4, 80, 132, theme="gold"))
            a.bg.sprite(offset(a.caster, 0, 34), plasma_ring(a.canvas, a.textures, frame % 3, 56, 18, theme="gold"))

    # Act 2 (w: 0.14..0.38): Vertical beam rockets STRAIGHT UP from raised hand into the sky (NO horizontal trail!)
    if not a.landed and 0.14 <= a.w < 0.40:
        up_t = ease(min(1.0, (a.w - 0.14) / 0.14))
        tip = between(hand_pt, cast_sky_pt, up_t)
        a.pixel_streak(hand_pt, tip, "#ffffff", "#ffe286", "#b87a24", dots=18)
        a.pixel_streak(offset(hand_pt, -2, 0), offset(tip, -2, 0), "#fffef2", "#f6c858", "#8e5a18", dots=14)
        a.sprite(hand_pt, white_flare(a.canvas, a.textures, frame % 3, 38, theme="radiance"))
        if up_t >= 0.85:
            a.sprite(cast_sky_pt, white_flare(a.canvas, a.textures, frame % 3, 34, theme="gold"))

    # Act 3 (w: 0.26..0.72): Small sky circle ignites where beam hits -> glides & swells huge over enemies!
    if not a.landed and 0.26 <= a.w < 0.72:
        sw_t = (a.w - 0.26) / 0.46
        # Smooth glide across the upper cloud deck while swelling from tiny ring (0) -> massive gate (5)!
        pos_t = ease(min(1.0, sw_t / 0.56))
        sig_pos = (round(cast_sky_pt[0] + (target_sky_pt[0] - cast_sky_pt[0]) * pos_t), 56)
        sig_st = min(5, int(sw_t * 6.0))
        a.bg.glow(sig_pos, "#e0aa48", round(54 + 92 * ease(sw_t)))
        a.sprite(sig_pos, arsenal_sky_sigil(a.canvas, a.textures, frame=frame % 4, stage=sig_st))
        # Subtle golden pressure wind-lines rising UP off the enemy floor into the swelling aperture!
        if sw_t > 0.36:
            for i in range(12):
                lt = ((sw_t * 2.4 + i * 0.19) % 1.0)
                wx = center_x + sin(i * 2.3 + lt * 4.0) * (145.0 * (1.0 - lt * 0.45))
                wy = ground_y - lt * (ground_y - 72)
                a.bg.box((wx, wy), 2, 8 if i % 2 else 4, "#fff2c6" if i % 3 == 0 else "#c8e6f4")
        # Inward-spiraling gold wind sparks at the aperture mouth
        for i in range(10):
            ang = i * tau / 10.0 - sw_t * 8.5
            rad = 110.0 * (1.0 - ((sw_t * 1.5 + i * 0.13) % 1.0)) * (0.5 + 0.5 * ease(sw_t))
            a.box(offset(sig_pos, cos(ang) * rad * 1.45, sin(ang) * rad * 0.36),
                  4 if i % 2 == 0 else 2, 4 if i % 2 == 0 else 2, "#fff8dc" if rad < 36 else "#ffd46e")

    # Act 4 (w: 0.72..1.00): Compression silence -> giant wind-wrapped beam pours straight down!
    elif not a.landed and a.w >= 0.72:
        bt = (a.w - 0.72) / 0.28
        if bt < 0.30:
            # Brief dramatic silence & dark pressure drop before the sky breaks open!
            a.bg.canvas.create_rectangle(0, 0, 960, 321, fill="#110c09", tags=a.bg.tags)
            a.bg.glow(target_sky_pt, "#ffe28a", 136)
            a.sprite(target_sky_pt, arsenal_sky_sigil(a.canvas, a.textures, frame=frame % 4, stage=5))
            a.sprite(target_sky_pt, white_flare(a.canvas, a.textures, frame % 3, 66, theme="radiance"))
        else:
            pt = (bt - 0.30) / 0.70
            beam_st = 0 if pt < 0.26 else (1 if pt < 0.60 else 2)
            a.bg.glow(target_sky_pt, "#ffd870", 142)
            a.sprite((center_x, 192), tempest_beam_column(a.canvas, a.textures, frame=frame % 6, stage=beam_st))
            a.sprite(target_sky_pt, arsenal_sky_sigil(a.canvas, a.textures, frame=frame % 4, stage=5))
            if pt > 0.62:
                a.sprite((center_x, ground_y - 12), white_flare(a.canvas, a.textures, frame % 3, 64, theme="radiance"))

    # Acts 5-6 (landed): Full tempest strike, magma-gold ground rupture, swirling shock-winds & ember aftermath!
    elif a.landed:
        if a.r < 0.66:
            sig_fade_st = 5 if a.r < 0.28 else (4 if a.r < 0.44 else (2 if a.r < 0.56 else 1))
            a.bg.glow(target_sky_pt, "#f0b850", round(130 * (1.0 - a.r * 0.7)))
            a.sprite(target_sky_pt, arsenal_sky_sigil(a.canvas, a.textures, frame=frame % 4, stage=sig_fade_st))
        if a.r < 0.58:
            b_st = 3 if a.r < 0.30 else 4
            a.sprite((center_x, 182), tempest_beam_column(a.canvas, a.textures, frame=frame % 6, stage=b_st))
        # Epic crater rupture + Mach wind-dust plumes flaring symmetrically left & right!
        if a.r < 0.94:
            cr_st = min(5, int((a.r / 0.94) * 6.0))
            a.bg.sprite((center_x, ground_y - 36), arsenal_ground_rupture(a.canvas, a.textures, stage=cr_st))
        if a.r < 0.24:
            a.sprite((center_x, ground_y - 16), white_flare(a.canvas, a.textures, frame % 3, 94, theme="radiance"))
        # Wide sweeping cyclone shock rings across the entire enemy line
        if a.r < 0.88:
            rt = ease(a.r / 0.88)
            a.bg.sprite((center_x, ground_y + 2),
                        plasma_ring(a.canvas, a.textures, frame % 3,
                                    round(74 + 216 * rt), round(18 + 30 * rt), theme="gold"))
            if a.r > 0.14:
                a.bg.sprite((center_x, ground_y),
                            plasma_ring(a.canvas, a.textures, (frame + 1) % 3,
                                        round(48 + 154 * ease((a.r - 0.14) / 0.74)), 20, theme="radiance"))
        # Horizontal floor gale streaks blasting outward across the stage
        if a.r < 0.56:
            gt = ease(a.r / 0.56)
            for side in (-1, 1):
                for row_i, gy_off in enumerate((-4, -22, -46)):
                    hx = center_x + side * (58 + 310 * gt + row_i * 18)
                    if 16 < hx < 944:
                        a.pixel_streak((hx - side * 52, ground_y + gy_off), (hx, ground_y + gy_off),
                                       "#ffffff", "#e0f2ff", "#d4983a", dots=6)
        # Staggered secondary gold fire blasts & bursts over every target enemy
        for n, foe in enumerate(a.targets):
            lr = clamp(a.r - n * 0.06)
            if 0.02 < lr < 0.42:
                a.sprite(offset(foe, sin(lr * 24 + n) * 4, 4 - 12 * lr),
                         fire_dome(a.canvas, a.textures, (frame + n) % 3, 46 if lr < 0.22 else 34, theme="gold"))
            a.pixel_burst(offset(foe, 0, -4), lr, 174, 38, gravity=-14, seed=n * 11 + 7, palette=gold_pal)
        # Soaring golden sword-sparks & warm drifting aftermath embers rising skyward
        if a.r >= 0.24:
            et = (a.r - 0.24) / 0.76
            for i in range(22):
                ex = center_x + sin(i * 1.9 + et * 4.2) * (48 + (i % 5) * 42)
                ey = ground_y - 12 - et * (96 + (i % 4) * 34)
                if ey > 16:
                    a.box((ex, ey), 4 if i % 3 == 0 else 2, 4 if i % 3 == 0 else 2,
                          "#fffef0" if i % 4 == 0 else ("#ffe286" if i % 2 == 0 else "#d4eeff"))


def _lid_crack_camera(w, r, landed):
    # Violent drop jolt at w=0.34, eerie stillness while red eyes open, huge punch quake at contact!
    if not landed:
        if 0.34 <= w < 0.50:
            t = (w - 0.34) / 0.16
            return (round(sin(t * pi * 3.0) * 6 * (1 - t)), round(14 * (1 - ease(t))))
        if 0.80 <= w < 0.94:
            # Subtle upward pull anticipating the monumental downward fist smash
            return (0, round(-8 * sin(pi * (w - 0.80) / 0.14)))
        if w >= 0.94:
            return (0, round(12 * ease((w - 0.94) / 0.06)))
        return (0, 0)
    if r < 0.45:
        t = r / 0.45
        return (round(sin(t * pi * 4.0) * 8 * (1 - t)), round(16 * (1 - ease(t))))
    return (0, 0)


def _draw_crimson_eye_burst(a, eye_pos, power, frame, clock, trail_dir=1):
    """Crisp menacing scarlet eye-slit burst + razor horizontal glint (keeps both sockets distinct)."""
    ex, ey = eye_pos
    p = clamp(power)
    if p <= 0.02:
        return
    # Tight crimson halo right on the socket so the nose bridge stays dark and distinct!
    a.glow((ex, ey), "#d81228", max(10, round(10 + 10 * p)))
    # Slanted razor eye slit in pure blood-crimson + tiny incandescent pinpoint core
    a.box((ex, ey), 6 if p > 0.55 else 4, 2, "#ff1e38")
    a.box((ex, ey), 2, 2, "#fff2f4" if p > 0.30 else "#ff8e9c")
    # Crisp sweeping horizontal eye-glint trail (no vertical cross covering the face!)
    span_x = round(8 + 24 * p + (2 if frame % 2 else 0))
    for step in range(4, span_x + 1, 4):
        fade = step / max(1, span_x)
        col = "#ff3448" if fade < 0.45 else "#b81434"
        a.box((ex + trail_dir * step, ey - (1 if fade > 0.55 else 0)), 4 if fade < 0.35 else 2, 2, col)
        if step <= span_x * 0.55:
            a.box((ex - trail_dir * step, ey), 2, 2, "#ff2a40")
    # Jagged crimson energy wisps streaming off the burning eye
    if p > 0.48:
        for w_idx in range(2):
            prog = ((clock * 2.4 + w_idx * 0.48) % 1.0)
            wx = ex + trail_dir * (10 + prog * (20 + w_idx * 8))
            wy = ey - prog * (6 + w_idx * 3)
            a.box((wx, wy), 2, 2, "#ff243c" if prog < 0.55 else "#7c1030")


def lid_crack(a):
    """Riqizaurkeis (Noktakoro): giant spectral black mummy plummets, red eyes ignite, floor shatters!"""
    foe = a.targets[0]
    frame = int((a.w + a.r) * 14) % 4
    clock = a.w * 2.6 + a.r * 2.0
    mummy_cx = max(284, min(440, round(foe[0] + 64)))
    # Measured sprite anchors: crouch 268x252, punch 280x284 (fist bottom at -61, +142)
    crouch_cy = 156
    punch_cy = 142
    fist_x = mummy_cx - 61
    fissure_pos = (480, 264)
    ash_tint = (146, 68, 178)
    dark_pal = ("#ffe6f4", "#d63e6c", "#7c2aa8", "#1a0a28")
    rubble_pal = ("#c892ee", "#68427a", "#3a2844", "#120c18")

    drop_path = _CRESCENDO_ASSETS / "mummy-drop.png"
    crouch_path = _CRESCENDO_ASSETS / "mummy-crouch.png"
    punch_path = _CRESCENDO_ASSETS / "mummy-punch.png"

    # 1. Act 1 (w=0.00..0.34): Overhead abyssal rift tears open & GIANT mummy plummets from the sky!
    if not a.landed and a.w < 0.34:
        rift_open = ease(a.w / 0.24)
        a.bg.sprite((mummy_cx, 46),
                    plasma_ring(a.canvas, a.textures, frame,
                                max(48, round(184 * rift_open)), max(16, round(36 * rift_open)), theme="onyx"))
        a.bg.sprite((mummy_cx, 152),
                    energy_pillar(a.canvas, a.textures, frame % 3,
                                  round(88 + 92 * rift_open), 280, theme="onyx"))
        if a.w >= 0.08:
            ft = (a.w - 0.08) / 0.26
            fall_y = round(-96 + (148 - (-96)) * (ft * ft))
            # Vertical dark plummet speed-streaks tearing down behind the falling colossus!
            for i in range(14):
                sx = mummy_cx - 118 + i * 18 + (frame % 2) * 4
                sy = fall_y - 36 - (i % 4) * 34
                col = "#c878f4" if i % 4 == 0 else "#5a2284" if i % 2 else "#180a28"
                a.pixel_streak((sx, sy - 42), (sx, sy + 18), col, "#4a1c6e", "#12081c", dots=4)
            a.bg.glow((mummy_cx, fall_y), "#5a1e88", 88)
            a.sprite((mummy_cx, fall_y), load_battle_sprite(a.canvas, a.textures, drop_path))

    # 2. Act 2 & 3 (w=0.34..0.82): Crashing landing crack -> tense crouch -> BURSTING crimson eyes!
    elif not a.landed and a.w < 0.82:
        settle = ease(min(1.0, (a.w - 0.34) / 0.10))
        cy = round(crouch_cy + 10 * (1 - settle))
        # Floor cracks open under the giant landing impact!
        crack_stage = 0 if a.w < 0.44 else 1
        a.bg.sprite(fissure_pos, dark_fissure_floor(a.canvas, a.textures, stage=crack_stage, cx=fist_x))
        if a.w < 0.56:
            lt = (a.w - 0.34) / 0.22
            a.bg.sprite((mummy_cx, 268),
                        shockwave_dust(a.canvas, a.textures, frame % 2,
                                       round(112 + 216 * ease(lt)), round(26 + 34 * ease(lt)), theme="onyx"))
            a.bg.sprite((mummy_cx, 262),
                        plasma_ring(a.canvas, a.textures, frame,
                                    round(92 + 196 * ease(lt)), round(20 + 28 * ease(lt)), theme="onyx"))
            a.pixel_burst((mummy_cx, 268), lt, 168, 38, gravity=48, seed=19, palette=rubble_pal)
        # Rising abyssal shadow embers around the towering crouched giant
        a.bg.glow((mummy_cx - 12, cy - 10), "#4e1878", 92)
        for m in range(14):
            prog = ((clock * 1.4 + m * 0.21) % 1.0)
            mx = mummy_cx - 126 + (m * 21) % 252
            my = 276 - prog * (110 + (m % 4) * 32)
            a.bg.box((mx, my), 4 if m % 4 == 0 else 2, 2, "#8e3cc4" if m % 3 == 0 else "#2a1240")
        a.sprite((mummy_cx, cy), load_battle_sprite(a.canvas, a.textures, crouch_path))
        # Act 3 (w=0.58..0.82): Twin blinding crimson-red eyes SNAP open & BURST right inside the sockets!
        if a.w >= 0.58:
            eye_t = ease((a.w - 0.58) / 0.22)
            l_eye = (mummy_cx - 66, cy - 55)
            r_eye = (mummy_cx - 47, cy - 56)
            _draw_crimson_eye_burst(a, l_eye, eye_t, frame, clock, trail_dir=1)
            _draw_crimson_eye_burst(a, r_eye, eye_t, (frame + 1) % 4, clock, trail_dir=1)
            if 0.62 <= a.w < 0.72:
                flash_t = (a.w - 0.62) / 0.10
                if flash_t < 0.45:
                    a.sprite((mummy_cx - 56, cy - 56),
                             white_flare(a.canvas, a.textures, frame % 3, 28, theme="fire"))

    # 3. Act 4 (w=0.82..1.00): Coiling fist slams straight DOWN toward the cracked floor!
    elif not a.landed:
        pt = (a.w - 0.82) / 0.18
        # Brief upward wind-up then brutal downward smash right onto contact!
        if pt < 0.42:
            py = round(punch_cy - 24 * ease(pt / 0.42))
        else:
            smash = (pt - 0.42) / 0.58
            py = round(punch_cy - 24 + 30 * (smash * smash))
        a.bg.sprite(fissure_pos, dark_fissure_floor(a.canvas, a.textures, stage=1, cx=fist_x))
        a.bg.glow((mummy_cx - 14, py - 10), "#781e54", 94)
        a.sprite((mummy_cx, py), load_battle_sprite(a.canvas, a.textures, punch_path))
        _draw_crimson_eye_burst(a, (mummy_cx - 53, py - 49), 1.0, frame, clock, trail_dir=1)
        _draw_crimson_eye_burst(a, (mummy_cx - 31, py - 54), 1.0, (frame + 2) % 4, clock, trail_dir=1)

    # 4. Contact & Aftermath (landed): FLOOR SHATTERS -> FULL-SCREEN DARKNESS ENERGY ERUPTION!
    else:
        wave_r = ease(min(1.0, a.r / 0.78))
        # Shattered arena floor glowing bright violet/crimson across the entire battlefield!
        floor_stage = 2 if a.r < 0.34 else 3
        a.bg.sprite(fissure_pos, dark_fissure_floor(a.canvas, a.textures, stage=floor_stage, cx=fist_x))
        # Full-screen expanding darkness eruption waves sweeping past every edge of the screen!
        dw_stage = min(5, int(a.r * 6.0))
        a.bg.sprite((480, 160), darkness_wave(a.canvas, a.textures, stage=dw_stage, cx=fist_x, cy=252))
        if 0.14 <= a.r < 0.88:
            dw2 = min(5, int(((a.r - 0.14) / 0.74) * 5.99))
            a.bg.sprite((480, 160), darkness_wave(a.canvas, a.textures, stage=dw2, cx=fist_x, cy=252))
        # Billowing pitch-black tomb smoke & abyssal shock rings around the fist crater
        if a.r < 0.86:
            sm_stage = min(5, int(a.r * 6.2))
            a.bg.sprite((480, 160), billowing_black_smoke(a.canvas, a.textures, stage=sm_stage, epicenter_x=fist_x))
        if a.r < 0.72:
            a.bg.sprite((fist_x, 266),
                        plasma_ring(a.canvas, a.textures, frame,
                                    round(96 + 320 * wave_r), round(22 + 52 * wave_r), theme="onyx"))
            a.bg.sprite((fist_x, 270),
                        shockwave_dust(a.canvas, a.textures, frame % 2,
                                       round(120 + 280 * wave_r), round(28 + 44 * wave_r), theme="onyx"))
        # Impact rebound + monumental hold, then graceful obsidian-ash dissolve!
        py = round(punch_cy + (8 * (1 - ease(a.r / 0.16)) if a.r < 0.16 else 0))
        if a.r < 0.50:
            a.sprite((mummy_cx, py), load_battle_sprite(a.canvas, a.textures, punch_path))
            eye_p = max(0.25, 1.0 - a.r * 1.1)
            _draw_crimson_eye_burst(a, (mummy_cx - 53, py - 49), eye_p, frame, clock, trail_dir=1)
            _draw_crimson_eye_burst(a, (mummy_cx - 31, py - 54), eye_p, (frame + 1) % 4, clock, trail_dir=1)
        elif a.r < 0.96:
            dt = (a.r - 0.50) / 0.46
            d_step = max(1, min(5, 1 + int(dt * 5)))
            lift = round(18 * dt)
            a.bg.sprite((mummy_cx, py - lift),
                        dissolved_sprite(a.canvas, a.textures, punch_path,
                                         step=d_step, steps=5, tint_rgb=ash_tint))
            for m in range(18):
                mx = mummy_cx - 108 + ((m * 33) % 216)
                my = 264 - ((m * 29) % 190) - dt * 52
                if my > 16:
                    a.bg.box((mx, my), 4 if m % 3 == 0 else 2, 2,
                             "#ff5068" if m % 5 == 0 else "#b460e8" if m % 2 else "#1a0a28")
        # Impact flash orb & blinding crimson/violet flare directly under the smashed fist!
        if a.r < 0.24:
            a.sprite((fist_x, 260), white_flare(a.canvas, a.textures, frame % 3, 108, theme="fire"))
            a.sprite((fist_x, 252), energy_orb(a.canvas, a.textures, frame % 4, 88, theme="onyx"))
        # Jagged abyssal darkness & crimson pixel shards blasting outward across the whole screen!
        for n, tgt in enumerate(a.targets):
            a.pixel_burst(offset(tgt, 0, -4), clamp(a.r - n * 0.04), 196, 46,
                          gravity=26, seed=n * 11 + 29, palette=dark_pal)
        a.pixel_burst((fist_x, 256), a.r, 232, 52, gravity=38, seed=41, palette=rubble_pal)


def _mourning_bell_camera(w, r, landed):
    # Subtle heavy downward toll drop on each pressure pulse, settling silently afterward.
    if not landed:
        if w >= 0.44:
            toll = ((w - 0.44) / 0.56) * 3.0
            frac = toll % 1.0
            return (0, round(6 * sin(frac * pi) * (1.0 - frac * 0.45)))
        return (0, 0)
    if r < 0.36:
        return (0, round(8 * (1.0 - ease(r / 0.36))))
    return (0, 0)


def mourning_bell(a):
    """Riqizaurkeis: silent indigo eclipse & three gravitational pressure waves (no literal bell!)."""
    frame = int((a.w + a.r) * 12) % 3
    clock = a.w * 2.4 + a.r * 1.9
    foe_cx = sum(p[0] for p in a.targets) / len(a.targets)
    ox = min(840, max(640, round(a.caster_home[0] + 24)))
    eclipse_pos = (round((foe_cx + ox) * 0.5), 72)
    gloom_pal = ("#ede4ff", "#a98ee0", "#58348a", "#140a24")

    # 1. Silent indigo eclipse disc hangs overhead from windup into late release.
    if a.r < 0.88:
        disc_scale = ease(a.w / 0.28) if not a.landed else (1.0 - ease((a.r - 0.50) / 0.38))
        if disc_scale > 0.12:
            disc_r = max(36, round(68 * disc_scale))
            a.bg.glow(eclipse_pos, "#4d2c7a", round(74 * disc_scale))
            a.bg.sprite(eclipse_pos, eclipse_disc(a.canvas, a.textures, frame, radius=disc_r))

    # 2. Act 1 (w=0.00..0.44): Suspended ash pulls inward toward the caster's silent toll origin!
    if not a.landed and a.w < 0.46:
        pull = a.w / 0.46
        for i in range(18):
            ang = i * (tau / 18.0) + clock * 0.8
            dist = (1.0 - ((pull * 1.6 + i * 0.17) % 1.0)) * 160 + 18
            px = ox + cos(ang) * dist
            py = 196 + sin(ang) * dist * 0.58
            a.bg.pixel_streak((px + cos(ang) * 14, py + sin(ang) * 8), (px, py),
                              "#ded0f8", "#7e5ab4", "#24143e", dots=3)
        a.bg.glow((ox, 196), "#6c42a8", round(36 + 38 * ease(pull)))

    # 3. Act 2 (w=0.40..1.00 -> landed): Three concentric gravitational standing-wave rings ripple out!
    if (not a.landed and a.w >= 0.38) or (a.landed and a.r < 0.90):
        if not a.landed:
            prog = (a.w - 0.38) / 0.62
            stage = min(3, int(prog * 3.8))
        else:
            stage = min(5, 3 + int((a.r / 0.90) * 3.0))
        a.bg.sprite((480, 160), resonance_wave_sheet(a.canvas, a.textures, stage=stage, ox=ox))
        # Floating charcoal & pale-lavender ash warped sideways by the traveling wave crests
        for m in range(20):
            drift = ((clock * 2.2 + m * 0.19) % 1.0)
            mx = ox - drift * 760
            my = 48 + (m * 29) % 236 + sin(drift * pi * 6.0 + m) * 10
            a.bg.box((mx, my), 4 if m % 5 == 0 else 2, 2,
                     "#e8ddff" if m % 4 == 0 else "#9878cc" if m % 2 else "#2e1c4a")
        # Three crisp omen pulse flashes right behind the caster!
        if not a.landed and a.w >= 0.44:
            toll_f = ((a.w - 0.44) / 0.56) * 3.0
            if (toll_f % 1.0) < 0.24:
                a.sprite((ox, 192), white_flare(a.canvas, a.textures, frame, 48, theme="onyx"))

    # 4. Act 3 (landed): Heavy vertical pitch-black pressure streaks slam downward over every enemy!
    if a.landed:
        if a.r < 0.62:
            a.bg.sprite((480, 266), dark_fissure_floor(a.canvas, a.textures, stage=0 if a.r < 0.3 else 1, cx=foe_cx))
        for n, foe in enumerate(a.targets):
            lr = clamp(a.r - n * 0.05)
            # Lingering brooding violet gloom dimming each enemy for the 2-turn weaken!
            if lr < 0.92:
                gloom_r = round(58 + 14 * sin(lr * pi))
                a.bg.glow(offset(foe, 0, 2), "#3a1e60", gloom_r)
            # Heavy pitch-black & violet vertical gravitational pressure streaks slamming down!
            if lr < 0.68:
                fall_t = ease(lr / 0.68)
                for s in range(7):
                    sx = foe[0] - 42 + s * 14 + (n % 2) * 4
                    sy = 26 + fall_t * 212 + (s % 3) * 18
                    a.pixel_streak((sx, sy - 46), (sx, sy),
                                   "#140a24" if s % 2 else "#784cb8", "#381c62", "#0e061a", dots=4)
            if lr < 0.48:
                a.bg.sprite(offset(foe, 0, 32),
                            shockwave_dust(a.canvas, a.textures, frame % 2,
                                           round(96 + 112 * ease(lr * 2.0)), round(20 + 22 * ease(lr * 2.0)),
                                           theme="onyx"))
            if lr < 0.22:
                a.sprite(offset(foe, 0, -4), white_flare(a.canvas, a.textures, (frame + n) % 3, 56, theme="onyx"))
            a.pixel_burst(offset(foe, 0, 6), lr, 134, 30, gravity=44, seed=n * 7 + 13, palette=gloom_pal)
            # Slow heavy falling ash motes hanging over the weakened targets
            if 0.24 <= lr < 0.96:
                for k in range(6):
                    ky = foe[1] - 44 + ((lr - 0.24) * 90 + k * 15) % 86
                    kx = foe[0] - 28 + k * 11
                    a.box((kx, ky), 2, 2, "#b498e0" if k % 2 else "#422668")


def ashen_vespers(a):
    """Riqizaurkeis: ember-flecked charcoal dusk, silver-ash ribbons & hollow hexagonal ward seals."""
    frame = int((a.w + a.r) * 10) % 3
    clock = a.w * 2.0 + a.r * 1.8
    ash_pal = ("#f4eefc", "#c6b8d8", "#746888", "#241e2e")
    ember_pal = ("#fff0e0", "#e89268", "#9c7eb8", "#281e34")

    # 1. Drifting horizontal silver-ash & dying-ember twilight ribbons across the full arena.
    if not a.landed:
        veil_stage = min(3, int(ease(a.w / 0.85) * 3.99))
    else:
        veil_stage = min(5, 3 + int((a.r / 0.94) * 2.99))
    a.bg.sprite((480, 174), funerary_ash_veil(a.canvas, a.textures, stage=veil_stage))

    # Drifting cool silver-ash & rare dying-cinder motes blowing gently left-to-right
    drift_fade = 1.0 if not a.landed else (1.0 - ease((a.r - 0.45) / 0.52))
    if drift_fade > 0.12:
        for i in range(20):
            prog = ((clock * 0.9 + i * 0.17) % 1.0)
            mx = 24 + prog * 912
            my = 42 + (i * 23) % 244 + sin(prog * tau * 2.0 + i) * 8
            col = "#f0a070" if i % 7 == 0 else "#d8d0e8" if i % 3 == 0 else "#867c98"
            a.bg.box((mx, my), 4 if i % 6 == 0 else 2, 2, col)

    # 2. Act 2 (w=0.40..1.00): Funerary smoke ribbons spiral gently upward around each standing ally!
    if (not a.landed and a.w >= 0.36) or (a.landed and a.r < 0.72):
        swirl_t = clamp((a.w - 0.36) / 0.64) if not a.landed else 1.0
        for n, ally in enumerate(a.targets):
            if a.r < 0.68:
                a.bg.sprite(offset(ally, 0, -12),
                            aurora_plume(a.canvas, a.textures, (frame + n) % 3, 76, 128, theme="onyx"))
            for s in range(6):
                ang = s * (tau / 6.0) + clock * 2.6 + n
                lift = ((swirl_t * 1.4 + s * 0.18) % 1.0) * 66
                sx = ally[0] + cos(ang) * 28
                sy = ally[1] + 24 - lift
                a.box((sx, sy), 2, 2, "#f0a274" if (s + n) % 5 == 0 else "#d8cce8")

    # 3. Act 3 (landed): Hollow hexagonal silver-ash & pale-violet ward barriers lock around each ally!
    if a.landed:
        hex_stage = 0 if a.r < 0.18 else 1 if a.r < 0.74 else 2
        for n, ally in enumerate(a.targets):
            lr = clamp(a.r - n * 0.04)
            if lr < 0.94:
                a.bg.glow(offset(ally, 0, 2), "#8c7aa8", 44)
                a.sprite(offset(ally, 0, -2),
                         vesper_ward_hex(a.canvas, a.textures, frame=(frame + n) % 3, stage=hex_stage))
            if lr < 0.22:
                a.sprite(offset(ally, 0, -4), white_flare(a.canvas, a.textures, frame, 42, theme="onyx"))
            if lr < 0.60:
                a.bg.sprite(offset(ally, 0, 28),
                            plasma_ring(a.canvas, a.textures, (frame + n) % 3,
                                        round(44 + 44 * ease(lr / 0.60)), 14, theme="onyx"))
            a.pixel_burst(offset(ally, 0, -4), lr, 82, 18, gravity=-24, seed=n * 5 + 17,
                          palette=ember_pal if n % 2 else ash_pal)


def nox_sepulta(a):
    """Riqizaurkeis: total moonless blackout, silver-violet seal fissure & crimson ember-heart cradle."""
    frame = int((a.w + a.r) * 10) % 3
    clock = a.w * 2.0 + a.r * 1.8
    px = sum(p[0] for p in a.targets) / len(a.targets)
    seal_y = max(p[1] for p in a.targets) + 30
    nox_pal = ("#f8d8e6", "#d63056", "#8c62c2", "#180a28")

    # Sparse silent obsidian & silver-violet motes drifting inside the total moonless blackout.
    mote_fade = 1.0 if a.r < 0.72 else (1.0 - (a.r - 0.72) / 0.26)
    if mote_fade > 0.12:
        for i in range(16):
            prog = ((clock * 0.65 + i * 0.23) % 1.0)
            mx = 80 + (i * 59) % 800 + sin(prog * tau + i) * 6
            my = 284 - prog * 240
            col = "#d8c4f4" if i % 4 == 0 else "#a82442" if i % 7 == 0 else "#382452"
            a.bg.box((mx, my), 4 if i % 6 == 0 else 2, 2, col)

    # 1. Thin horizontal silver-violet seal fissure draws straight under the party line, then pulses crimson!
    if not a.landed:
        if a.w < 0.56:
            seal_stage = min(2, int((a.w / 0.56) * 3.0))
        else:
            seal_stage = 3 if (int(a.w * 10) % 2 == 0) else 2
    else:
        if a.r < 0.34:
            seal_stage = 3
        elif a.r < 0.66:
            seal_stage = 4
        else:
            seal_stage = 5
    a.bg.sprite((480, seal_y), tomb_seal_fissure(a.canvas, a.textures, stage=seal_stage, cx=px))

    # 2. Deep crimson ember-heart heartbeat pulses straight at the center of the stone seal!
    if (not a.landed and a.w >= 0.52) or (a.landed and a.r < 0.88):
        pulse = 0.55 + 0.45 * sin(clock * pi * 2.8)
        a.bg.glow((px, seal_y), "#b81838", round(28 + 30 * pulse))
        if pulse > 0.82:
            a.box((px, seal_y), 6, 4, "#ff3858")
            a.box((px, seal_y), 2, 2, "#ffeef2")

    # 3. Act 3 (landed): Rising obsidian shadows cradle each ally's lower silhouette (lethal harm held!).
    if a.landed:
        shroud_stage = 0 if a.r < 0.22 else 1 if a.r < 0.72 else 2
        for n, ally in enumerate(a.targets):
            lr = clamp(a.r - n * 0.04)
            if lr < 0.94:
                a.bg.glow(offset(ally, 0, 12), "#582284", 44)
                a.bg.sprite(offset(ally, 0, -24),
                            shadow_cradle_shroud(a.canvas, a.textures, frame=(frame + n) % 3, stage=shroud_stage))
                # Soft twin crimson anchor sparks rising off the base of each cradled ally
                for k in range(3):
                    prog = ((lr * 1.6 + k * 0.34) % 1.0)
                    a.box((ally[0] - 12 + k * 12, ally[1] + 24 - prog * 46), 2, 2,
                          "#ff4868" if k == 1 else "#c8a4f0")
            a.pixel_burst(offset(ally, 0, 16), lr, 78, 16, gravity=-30, seed=n * 7 + 23, palette=nox_pal)


def _hold_the_gate_camera(w, r, landed):
    # Heavy metallic slam dip when the gate wall locks into the floor!
    if not landed and 0.34 <= w < 0.56:
        t = (w - 0.34) / 0.22
        return (0, round(8 * (1.0 - ease(t))))
    if landed and r < 0.30:
        return (round(sin(r * pi * 6.0) * 4 * (1.0 - r / 0.30)), 0)
    return (0, 0)


def hold_the_gate(a):
    """Warden: blazing forged-iron barrier wall erupts mid-stage & taunt sightlines snap to caster!"""
    frame = int((a.w + a.r) * 12) % 3
    clock = a.w * 2.2 + a.r * 1.8
    gate_x = max(460, min(610, round(a.caster_home[0] - 160)))
    amber_pal = ("#fff8dc", "#f6c258", "#c87424", "#482610")

    # 1. Blazing fault-line barrier wall erupts vertically right in front of the Warden!
    if not a.landed:
        w_stage = 0 if a.w < 0.38 else 1
    else:
        w_stage = 1 if a.r < 0.62 else 2
    a.bg.sprite((gate_x, 166), iron_gate_wall(a.canvas, a.textures, frame=frame, stage=w_stage))
    # Scorched dust blasting sideways along the fault-line as the gate locks down!
    if (0.28 <= a.w < 0.72) or (a.landed and a.r < 0.56):
        dt = ease((a.w - 0.28) / 0.44) if not a.landed else ease(a.r / 0.56)
        a.bg.sprite((gate_x, 274),
                    shockwave_dust(a.canvas, a.textures, frame % 2,
                                   round(96 + 132 * dt), round(22 + 24 * dt), theme="radiance"))

    # Molten forged-iron sparks erupting along the barrier spine
    if a.r < 0.74:
        for i in range(14):
            prog = ((clock * 1.7 + i * 0.19) % 1.0)
            sx = gate_x - 30 + (i * 17) % 60
            sy = 278 - prog * (110 + (i % 4) * 34)
            a.box((sx, sy), 4 if i % 4 == 0 else 2, 2, "#fff2bc" if i % 3 == 0 else "#f2a43a")

    # 2. Act 2 (w=0.52..1.00 -> landed): Taut iron-ember taunt sightlines snap from every foe to Warden!
    if (not a.landed and a.w >= 0.48) or (a.landed and a.r < 0.84):
        snap_t = ease((a.w - 0.48) / 0.42) if not a.landed else 1.0
        for n, foe in enumerate(a.targets):
            end = between(foe, offset(a.caster_home, -16, -4), snap_t)
            # Crisp continuous marching amber taunt-chain tracer pixels linking foe -> Warden!
            for seg in range(14):
                t0 = seg / 14.0
                if t0 > snap_t:
                    break
                p_seg = between(foe, offset(a.caster_home, -16, -4), t0)
                phase_lit = ((seg - int(clock * 14)) % 4 == 0)
                a.box(p_seg, 6 if phase_lit else 4, 2, "#fff5c8" if phase_lit else "#e69436")
            if a.landed and a.r < 0.36:
                a.sprite(offset(foe, 0, -4), white_flare(a.canvas, a.textures, (frame + n) % 3, 44, theme="gold"))
            if a.landed:
                a.pixel_burst(foe, clamp(a.r - n * 0.05), 112, 24, gravity=18, seed=n * 9 + 3, palette=amber_pal)

    # 3. Forged bronze shield-halo locking around the Warden!
    if a.w >= 0.30 and a.r < 0.90:
        a.bg.glow(offset(a.caster_home, 0, -2), "#e89e3c", 60)
        a.bg.sprite(offset(a.caster_home, -28, -4), bastion_shield_arc(a.canvas, a.textures, frame=frame, stage=1 if a.r < 0.62 else 2))
        a.bg.sprite(offset(a.caster_home, 0, 28),
                    plasma_ring(a.canvas, a.textures, frame, round(54 + 44 * ease(a.r if a.landed else a.w)), 16, theme="gold"))


def sentry_beacon(a):
    """Warden: single towering amber signal-pillar behind party + golden haste flare-rings."""
    frame = int((a.w + a.r) * 12) % 3
    clock = a.w * 2.2 + a.r * 1.9
    px = sum(p[0] for p in a.targets) / len(a.targets)
    beacon_x = min(868, round(px + 68))
    amber_pal = ("#fffdf0", "#ffd46e", "#d88a2c", "#5e3614")

    # 1. Towering amber signal column punches down from slate-blue dusk behind the party!
    if not a.landed:
        b_stage = 0 if a.w < 0.34 else 1
    else:
        b_stage = 1 if a.r < 0.58 else 2
    a.bg.sprite((beacon_x, 158), beacon_signal_pillar(a.canvas, a.textures, frame=frame, stage=b_stage))
    a.bg.glow((beacon_x, 180), "#ffbe54", 84)

    # Drifting warm ember-mist blowing leftward from the beacon across the party line!
    for i in range(18):
        prog = ((clock * 1.3 + i * 0.17) % 1.0)
        mx = beacon_x - prog * 360
        my = 56 + (i * 23) % 214 + sin(prog * tau + i) * 6
        a.bg.box((mx, my), 4 if i % 5 == 0 else 2, 2, "#fff5cc" if i % 3 == 0 else "#f2b048")

    # 2. Rapid expanding golden signal-rings pulse from the column to every ally!
    if (not a.landed and a.w >= 0.30) or (a.landed and a.r < 0.90):
        pulse_t = ((clock * 1.5) % 1.0)
        rx = round(48 + 148 * pulse_t)
        a.bg.sprite((beacon_x, 266),
                    plasma_ring(a.canvas, a.textures, frame, rx, round(14 + 26 * pulse_t), theme="gold"))

    # 3. Crisp upward haste chevron-sparks stepping every ally forward in turn order!
    if a.landed:
        for n, ally in enumerate(a.targets):
            lr = clamp(a.r - n * 0.05)
            if lr < 0.24:
                a.sprite(offset(ally, 0, -4), white_flare(a.canvas, a.textures, frame, 48, theme="gold"))
            if lr < 0.78:
                a.bg.glow(offset(ally, 0, -2), "#ffd064", 50)
                a.bg.sprite(offset(ally, 0, 28),
                            plasma_ring(a.canvas, a.textures, (frame + n) % 3,
                                        round(42 + 66 * ease(lr / 0.78)), 14, theme="radiance"))
            # Three crisp upward-forward pixel haste chevrons per ally!
            if lr < 0.92:
                for c_idx in range(3):
                    prog = ((lr * 1.5 + c_idx * 0.30) % 1.0)
                    cx = ally[0] - 8 - prog * 28
                    cy = ally[1] + 18 - c_idx * 16 - prog * 22
                    # Sharp left-pointing pixel chevron `<`
                    a.box((cx, cy), 4, 2, "#fff5c8")
                    a.box((cx + 4, cy - 4), 2, 2, "#ffd068")
                    a.box((cx + 4, cy + 4), 2, 2, "#ffd068")
            a.pixel_burst(offset(ally, 0, 2), lr, 88, 18, gravity=-28, seed=n * 7 + 5, palette=amber_pal)


def unbroken_watch(a):
    """Warden: hammered-iron bastion arc shields the party + braided amber oath-tethers to Warden."""
    frame = int((a.w + a.r) * 10) % 3
    clock = a.w * 2.0 + a.r * 1.8
    px = sum(p[0] for p in a.targets) / len(a.targets)
    py = sum(p[1] for p in a.targets) / len(a.targets)
    arc_x = min(680, round(px - 62))
    bastion_pal = ("#fff5d8", "#f0b858", "#b26d28", "#482a14")

    # 1. Massive interlocking hammered-iron & amber bastion arc sweeps in front of the whole party!
    if not a.landed:
        a_stage = 0 if a.w < 0.48 else 1
    else:
        a_stage = 1 if a.r < 0.68 else 2
    a.bg.sprite((arc_x, round(py + 2)), bastion_shield_arc(a.canvas, a.textures, frame=frame, stage=a_stage))
    # Faint warm horizon shimmer reinforcing the unbroken line
    if a.r < 0.88:
        a.bg.sprite((arc_x - 24, round(py + 34)),
                    shockwave_dust(a.canvas, a.textures, frame % 2,
                                   round(108 + 76 * ease(a.r if a.landed else a.w)), 20, theme="radiance"))

    # 2. Braided amber oath-tethers link each ally cleanly back to the Warden's feet!
    if (not a.landed and a.w >= 0.36) or (a.landed and a.r < 0.90):
        link_t = ease((a.w - 0.36) / 0.50) if not a.landed else 1.0
        for n, ally in enumerate(a.targets):
            if abs(ally[0] - a.caster_home[0]) > 4 or abs(ally[1] - a.caster_home[1]) > 4:
                dest = between(offset(ally, 0, 22), offset(a.caster_home, 0, 22), link_t)
                a.pixel_streak(offset(ally, 0, 22), dest, "#fff2c4", "#f0ad42", "#7a4418", dots=8)
            # Subtle glowing cover-link anchor sparks at each ally's boots
            pulse = sin(clock * 5.0 + n) * 2
            a.bg.box((ally[0], ally[1] + 22 + pulse), 4, 2, "#ffe6a4")

    # 3. Warm bastion lock-flash & protective amber floor rings
    if a.landed:
        for n, ally in enumerate(a.targets):
            lr = clamp(a.r - n * 0.04)
            if lr < 0.22:
                a.sprite(offset(ally, 0, -2), white_flare(a.canvas, a.textures, frame, 40, theme="gold"))
            if lr < 0.82:
                a.bg.glow(offset(ally, 0, 4), "#e8a846", 46)
                a.bg.sprite(offset(ally, 0, 28),
                            plasma_ring(a.canvas, a.textures, (frame + n) % 3,
                                        round(44 + 46 * ease(lr / 0.82)), 14, theme="gold"))
            a.pixel_burst(offset(ally, 0, 4), lr, 78, 16, gravity=-22, seed=n * 5 + 11, palette=bastion_pal)


def _last_reckoning_camera(w, r, landed):
    # Subtle pullback revealing the giant holy colossus, hard kick recoil when the beam blasts!
    if not landed:
        if 0.32 <= w < 0.88:
            return (round(8 * ease((w - 0.32) / 0.30)), round(-4 * ease((w - 0.32) / 0.30)))
        if w >= 0.88:
            return (round(8 - 18 * ease((w - 0.88) / 0.12)), -4)
        return (0, 0)
    if r < 0.48:
        t = r / 0.48
        return (round(-10 * (1.0 - ease(t)) + sin(t * pi * 5.0) * 6 * (1.0 - t)),
                round(-4 * (1.0 - ease(t))))
    return (0, 0)


def last_reckoning(a):
    """Warden: absorbed wounds converge into a giant holy-energy colossus -> Trigrams palm spinning beam!"""
    foe = a.targets[0]
    frame = int((a.w + a.r) * 16) % 4
    clock = a.w * 2.4 + a.r * 2.0
    stance_path = _CRESCENDO_ASSETS / "colossus-stance.png"
    palm_path = _CRESCENDO_ASSETS / "colossus-palm.png"
    # Measured sprite anchors: stance 222x280 (palm -39, -5), palm 284x268 (splayed hand -94, +20)
    colossus_cx = max(448, min(610, round(foe[0] + 292)))
    stance_cy = 142
    palm_cy = 148
    palm_pos = (colossus_cx - 94, palm_cy + 20)
    beam_center = (palm_pos[0] - 124, palm_pos[1] + 44)
    holy_tint = (255, 240, 178)
    holy_pal = ("#ffffff", "#fff2a8", "#f0b440", "#824c14")

    # 1. Act 1 (w=0.00..0.34): Absorbed damage flashes inward as jagged gold-white streaks -> sacred Bagua seal!
    if not a.landed and a.w < 0.34:
        ct = ease(a.w / 0.34)
        seal_st = 0 if a.w < 0.18 else 1
        a.bg.sprite((colossus_cx, 272),
                    trigrams_seal_floor(a.canvas, a.textures, frame=frame % 3, stage=seal_st, cx=colossus_cx))
        # Stored blows rush inward from the edges of the screen straight into the Warden's gathering core!
        for i in range(20):
            ang = i * (tau / 20.0) + clock * 0.5
            prog = ((ct * 1.8 + i * 0.13) % 1.0)
            dist = (1.0 - prog) * 320 + 20
            sx = colossus_cx + cos(ang) * dist
            sy = 166 + sin(ang) * dist * 0.48
            a.pixel_streak((sx + cos(ang) * 26, sy + sin(ang) * 14), (sx, sy),
                           "#ffffff", "#ffd96e", "#b06e1c", dots=4)
        a.bg.glow((colossus_cx, 166), "#ffe286", round(36 + 68 * ct))
        a.bg.sprite((colossus_cx, 160),
                    energy_pillar(a.canvas, a.textures, frame % 3, round(52 + 88 * ct), 290, theme="gold"))

    # 2. Act 2 (w=0.34..0.84): Giant holy colossus manifests in deep Bagua Trigrams open-palm stance!
    elif not a.landed and a.w < 0.84:
        gt = (a.w - 0.34) / 0.50
        mat_step = max(0, min(4, 4 - int(gt * 9))) if gt < 0.36 else 0
        a.bg.sprite((colossus_cx, 272),
                    trigrams_seal_floor(a.canvas, a.textures, frame=frame % 3, stage=1, cx=colossus_cx))
        a.bg.glow((colossus_cx, 152), "#ffd868", 92)
        if mat_step > 0:
            a.sprite((colossus_cx, stance_cy),
                     dissolved_sprite(a.canvas, a.textures, stance_path,
                                      step=mat_step, steps=5, tint_rgb=holy_tint))
        else:
            a.sprite((colossus_cx, stance_cy), load_battle_sprite(a.canvas, a.textures, stance_path))
        # Gathering solar-white chi sphere & spiraling streaks feeding straight into the poised palm!
        charge_pos = (colossus_cx - 39, stance_cy - 5)
        charge_r = round(26 + 34 * ease(gt))
        a.sprite(charge_pos, energy_orb(a.canvas, a.textures, frame, charge_r, theme="gold"))
        for i in range(12):
            ang = i * (tau / 12.0) + clock * 3.0
            dist = (1.0 - ((gt * 2.2 + i * 0.17) % 1.0)) * 116 + 18
            sx = charge_pos[0] + cos(ang) * dist
            sy = charge_pos[1] + sin(ang) * dist * 0.65
            a.pixel_streak((sx + cos(ang) * 14, sy + sin(ang) * 9), (sx, sy),
                           "#ffffff", "#ffe286", "#c88628", dots=3)

    # 3. Act 3 (w=0.84..1.00): Snap lunge into explosive Bagua open-palm thrust -> beam ignites!
    elif not a.landed:
        lt = (a.w - 0.84) / 0.16
        a.bg.sprite((colossus_cx, 272),
                    trigrams_seal_floor(a.canvas, a.textures, frame=frame % 3, stage=1, cx=colossus_cx))
        a.bg.glow((colossus_cx, 152), "#ffe68c", 96)
        a.sprite((colossus_cx, palm_cy), load_battle_sprite(a.canvas, a.textures, palm_path))
        a.sprite(palm_pos, white_flare(a.canvas, a.textures, frame % 3, round(54 + 34 * lt), theme="radiance"))
        if lt >= 0.35:
            a.sprite(beam_center, spinning_light_beam(a.canvas, a.textures, frame=frame, stage=0))

    # 4. Contact & Aftermath (landed): ROARING SPINNING HOLY-LIGHT BEAM -> graceful gold-light dissolve!
    else:
        a.bg.sprite((colossus_cx, 272),
                    trigrams_seal_floor(a.canvas, a.textures, frame=frame % 3,
                                        stage=1 if a.r < 0.60 else 2, cx=colossus_cx))
        # Colossus holds monumentally while beam roars, then dissolves gracefully upward into golden light!
        if a.r < 0.54:
            a.bg.glow((colossus_cx, 152), "#ffe488", 92)
            a.sprite((colossus_cx, palm_cy), load_battle_sprite(a.canvas, a.textures, palm_path))
        elif a.r < 0.96:
            dt = (a.r - 0.54) / 0.42
            d_step = max(1, min(5, 1 + int(dt * 5)))
            lift = round(16 * dt)
            a.bg.sprite((colossus_cx, palm_cy - lift),
                        dissolved_sprite(a.canvas, a.textures, palm_path,
                                         step=d_step, steps=5, tint_rgb=holy_tint))
            for m in range(18):
                mx = colossus_cx - 110 + ((m * 33) % 220)
                my = 266 - ((m * 29) % 190) - dt * 56
                if my > 18:
                    a.bg.box((mx, my), 4 if m % 3 == 0 else 2, 2,
                             "#ffffff" if m % 4 == 0 else "#ffe286")
        # Colossal counter-rotating helical holy-light beam firing straight down from the splayed palm!
        if a.r < 0.72:
            b_stage = 1 if a.r < 0.50 else 2
            a.sprite(beam_center, spinning_light_beam(a.canvas, a.textures, frame=frame, stage=b_stage))
            a.sprite(palm_pos, white_flare(a.canvas, a.textures, frame % 3, 62 if b_stage == 1 else 40, theme="radiance"))
        # Massive impact blast directly through the single target!
        wave = ease(min(1.0, a.r / 0.74))
        if a.r < 0.28:
            a.sprite(offset(foe, 0, -4), white_flare(a.canvas, a.textures, frame % 3, 108, theme="radiance"))
            a.sprite(offset(foe, 0, 0), energy_orb(a.canvas, a.textures, frame, 76, theme="gold"))
        if a.r < 0.78:
            a.bg.sprite(offset(foe, -8, 34),
                        plasma_ring(a.canvas, a.textures, frame,
                                    round(92 + 216 * wave), round(22 + 36 * wave), theme="gold"))
            a.bg.sprite(offset(foe, -8, 38),
                        shockwave_dust(a.canvas, a.textures, frame % 2,
                                       round(112 + 228 * wave), round(24 + 34 * wave), theme="radiance"))
        a.pixel_burst(offset(foe, -4, 0), a.r, 204, 48, gravity=16, seed=37, palette=holy_pal)


def _sollers_blink_caster(home, targets, w, r, landed):
    # Vanish in soot right beside the target for the cross-cut, then snap cleanly back home!
    foe = targets[0]
    strike_pt = offset(foe, 42, 0)
    if not landed:
        if w < 0.28:
            return home
        if w < 0.72:
            return between(home, strike_pt, ease((w - 0.28) / 0.44))
        return strike_pt
    if r < 0.42:
        return strike_pt
    return between(strike_pt, home, ease((r - 0.42) / 0.44))


def _sollers_curtain_caster(home, targets, w, r, landed):
    # Fast velvet-crimson shadow lunge across target, snapping back behind the ward ring!
    foe = targets[0]
    pass_pt = offset(foe, -24, 0)
    if not landed:
        if w < 0.24:
            return home
        return between(home, pass_pt, ease((w - 0.24) / 0.76))
    return between(pass_pt, home, ease(min(1.0, r / 0.56)))


def sollers_gilded_strike(a):
    """Sollers (Noktakoro): soot blink, twin antique-brass lock glints & obsidian X cross-cut."""
    foe = a.targets[0]
    frame = int((a.w + a.r) * 14) % 3
    clock = a.w * 2.4 + a.r * 2.0
    brass_pal = ("#fff9dc", "#f6c95e", "#9444c8", "#180a26")

    # 1. Act 1 (w=0.00..0.42): Puff of dark soot & violet-brass vanish embers at caster origin!
    if not a.landed and a.w < 0.50:
        a.bg.sprite(offset(a.caster_home, 0, 26),
                    shockwave_dust(a.canvas, a.textures, frame % 2, 86, 22, theme="onyx"))
        for m in range(12):
            prog = ((clock * 1.8 + m * 0.21) % 1.0)
            mx = a.caster_home[0] - 24 + (m * 11) % 48
            my = a.caster_home[1] + 18 - prog * 54
            a.box((mx, my), 4 if m % 3 == 0 else 2, 2, "#8e48c8" if m % 2 else "#1a0e28")

    # 2. Act 2 (w=0.40..1.00): Twin razor-thin antique-brass lock glints snap across the target!
    if not a.landed and a.w >= 0.36:
        gt = ease((a.w - 0.36) / 0.56)
        a.bg.glow(offset(foe, 0, -2), "#58288a", round(36 + 38 * gt))
        # Converging thin brass lock-hairs across the enemy torso
        span = round(68 * (1.0 - gt) + 12)
        a.pixel_streak((foe[0] - span, foe[1] - span * 0.6), (foe[0] + span, foe[1] + span * 0.6),
                       "#fff8d8", "#e8b44c", "#582a82", dots=5)
        if a.w >= 0.64:
            a.pixel_streak((foe[0] + span, foe[1] - span * 0.6), (foe[0] - span, foe[1] + span * 0.6),
                           "#fff8d8", "#e8b44c", "#582a82", dots=5)
        if a.w >= 0.78:
            a.sprite(offset(foe, 0, -2), white_flare(a.canvas, a.textures, frame, 42, theme="gold"))

    # 3. Contact (landed): Razor-sharp obsidian & antique-brass X cross-cut + shadow embers!
    if a.landed:
        cut_stage = 0 if a.r < 0.14 else 1 if a.r < 0.64 else 2
        a.sprite(offset(foe, 0, -2), shadow_cross_slash(a.canvas, a.textures, frame=frame, stage=cut_stage))
        if a.r < 0.24:
            a.sprite(offset(foe, 0, -2), white_flare(a.canvas, a.textures, frame, 76, theme="gold"))
        if a.r < 0.72:
            a.bg.sprite(offset(foe, 0, 30),
                        plasma_ring(a.canvas, a.textures, frame,
                                    round(68 + 132 * ease(a.r / 0.72)), 20, theme="onyx"))
        a.pixel_burst(offset(foe, 0, -2), a.r, 158, 38, gravity=14, seed=17, palette=brass_pal)


def sollers_lucky_recovery(a):
    """Sollers (Noktakoro): soot-teal & antique-gold phosphor wisps coil up in quiet stillness."""
    frame = int((a.w + a.r) * 10) % 3
    clock = a.w * 2.0 + a.r * 1.8
    ally = a.targets[0]
    rec_pal = ("#f8ffe8", "#6ee0b8", "#f0be52", "#204c48")

    # 1. Swirling dark-teal & gold phosphor aura coiling upward around the caster!
    if not a.landed:
        st = 0 if a.w < 0.42 else 1
    else:
        st = 1 if a.r < 0.60 else 2
    a.bg.glow(offset(ally, 0, 0), "#3e9c84", 54)
    a.bg.sprite(offset(ally, 0, -8), soot_breath_aura(a.canvas, a.textures, frame=frame, stage=st))

    # Crisp quiet rising diamond specks (HP emerald-teal + MP antique-gold)
    for i in range(14):
        prog = ((clock * 1.2 + i * 0.19) % 1.0)
        sx = ally[0] + cos(i * 1.7 + clock * 2.2) * 26
        sy = ally[1] + 24 - prog * 72
        a.box((sx, sy), 4 if i % 4 == 0 else 2, 2, "#fff2bc" if i % 3 == 0 else "#78e6bc")

    # 2. Tight double glint flash snapping across the silhouette on restore!
    if a.landed:
        if a.r < 0.22 or (0.34 <= a.r < 0.48):
            a.sprite(offset(ally, 0, -4), white_flare(a.canvas, a.textures, frame, 44, theme="tide"))
        if a.r < 0.72:
            a.bg.sprite(offset(ally, 0, 28),
                        plasma_ring(a.canvas, a.textures, frame,
                                    round(40 + 54 * ease(a.r / 0.72)), 14, theme="gold"))
        a.pixel_burst(offset(ally, 0, 0), a.r, 88, 18, gravity=-28, seed=29, palette=rec_pal)


def _curtain_call_camera(w, r, landed):
    # Tense slight pull-in as the orb cracks open, massive kick shake on detonation!
    if not landed:
        if 0.86 <= w < 1.0:
            t = (w - 0.86) / 0.14
            return (round(sin(t * pi * 6.0) * 5), round(-6 * ease(t)))
        return (0, 0)
    if r < 0.44:
        t = r / 0.44
        return (round(sin(t * pi * 5.0) * 9 * (1.0 - t)), round(-6 * (1.0 - ease(t))))
    return (0, 0)


def sollers_curtain_call(a):
    """Sollers (Noktakoro): twin wraiths -> chest orb -> grab/throw -> dive/absorb -> split & rupture!"""
    foe = a.targets[0]
    frame = int((a.w + a.r) * 16) % 4
    clock = a.w * 2.8 + a.r * 2.2
    w_tint = (138, 76, 198)
    rupture_pal = ("#fff0f8", "#f04c84", "#9840c8", "#180824")

    open_path = _CRESCENDO_ASSETS / "wraith-open.png"
    closed_path = _CRESCENDO_ASSETS / "wraith-closed.png"
    throw_path = _CRESCENDO_ASSETS / "wraith-throw.png"
    dive_path = _CRESCENDO_ASSETS / "wraith-dive.png"

    # Twin wraith anchors side by side (right-center); orb target hovers directly over single foe!
    wa_home = (634, 166)
    chest_core = (wa_home[0] - 20, wa_home[1] - 27)  # measured (-20, -27) on wraith-open.png!
    wb_home = (504, 176)
    orb_target = (foe[0] + 12, foe[1] - 22)

    # 1. Act 1 (w=0.00..0.22): Twin hooded wraiths materialize side by side in dark violet mist!
    if not a.landed and a.w < 0.22:
        mt = a.w / 0.22
        m_step = max(0, min(5, 5 - int(mt * 5.8)))
        a.bg.glow(wa_home, "#58248c", round(36 + 34 * mt))
        a.bg.glow(wb_home, "#58248c", round(36 + 34 * mt))
        a.bg.sprite(wa_home, dissolved_sprite(a.canvas, a.textures, closed_path,
                                              step=m_step, steps=5, tint_rgb=w_tint))
        a.bg.sprite(wb_home, dissolved_sprite(a.canvas, a.textures, closed_path,
                                              step=m_step, steps=5, tint_rgb=w_tint))
        for p in (wa_home, wb_home):
            a.bg.sprite(offset(p, 0, 82),
                        plasma_ring(a.canvas, a.textures, frame % 4, round(48 + 40 * mt), 14, theme="onyx"))

    # 2. Act 2 (w=0.22..0.44): Wraith A parts its chest open -> amorphous energy ball boils out!
    elif not a.landed and a.w < 0.44:
        ot = (a.w - 0.22) / 0.22
        bob_a = round(sin(clock * 3.0) * 4)
        bob_b = round(sin(clock * 3.0 + 1.8) * 4)
        a.bg.glow(offset(wa_home, 0, bob_a), "#682aa4", 68)
        a.bg.glow(offset(wb_home, 0, bob_b), "#481c74", 56)
        a.sprite(offset(wa_home, 0, bob_a), load_battle_sprite(a.canvas, a.textures, open_path))
        a.sprite(offset(wb_home, 0, bob_b), load_battle_sprite(a.canvas, a.textures, closed_path))
        # Amorphous void orb writhing right out of the exposed ribcage cavity!
        orb_p = (chest_core[0] - round(ot * 10), chest_core[1] + bob_a)
        a.bg.glow(orb_p, "#c444a8", round(28 + 26 * ot))
        a.sprite(orb_p, amorphous_void_orb(a.canvas, a.textures, frame=frame, stage=0))

    # 3. Act 3 (w=0.44..0.66): Wraith B grabs the orb & HURLS it toward the enemies!
    elif not a.landed and a.w < 0.66:
        tt = (a.w - 0.44) / 0.22
        a.bg.glow(wa_home, "#5a2292", 60)
        a.sprite(wa_home, load_battle_sprite(a.canvas, a.textures, open_path))
        if tt < 0.36:
            # Grab motion: B sweeps cleanly in front of A's open chest
            gt = ease(tt / 0.36)
            bx = round(wb_home[0] + (chest_core[0] - 30 - wb_home[0]) * gt)
            by = round(wb_home[1] + (chest_core[1] + 22 - wb_home[1]) * gt)
            a.sprite((bx, by), load_battle_sprite(a.canvas, a.textures, throw_path))
            a.sprite((bx - 24, by - 14), amorphous_void_orb(a.canvas, a.textures, frame=frame, stage=0))
        else:
            # Explosive hurl leftward straight toward the enemy!
            ht = (tt - 0.36) / 0.64
            bx = round(chest_core[0] - 30 - 58 * ease(ht))
            by = round(chest_core[1] + 22)
            a.sprite((bx, by), load_battle_sprite(a.canvas, a.textures, throw_path))
            start_orb = (chest_core[0] - 54, chest_core[1] + 8)
            orb_p = between(start_orb, orb_target, ease(ht))
            for wk in range(5):
                wp = between(start_orb, orb_target, max(0.0, ease(ht) - wk * 0.08))
                a.bg.box(offset(wp, 18, ((wk % 3) - 1) * 10), 6 if wk % 2 else 4, 2,
                         "#f078b4" if wk % 2 else "#9c48d4")
            a.bg.glow(orb_p, "#b83ca0", 54)
            a.sprite(orb_p, amorphous_void_orb(a.canvas, a.textures, frame=frame, stage=1))

    # 4. Act 4 (w=0.66..0.86): Opened Wraith A dives horizontally LEFT straight INTO the orb!
    elif not a.landed and a.w < 0.86:
        dt = (a.w - 0.66) / 0.20
        # Wraith B gracefully dissolves away into shadow wisps after throwing!
        if dt < 0.72:
            d_step = max(1, min(5, 1 + int((dt / 0.72) * 5)))
            a.bg.sprite((chest_core[0] - 88, chest_core[1] + 22),
                        dissolved_sprite(a.canvas, a.textures, throw_path,
                                         step=d_step, steps=5, tint_rgb=w_tint))
        # Hovering orb swells as Wraith A streaks into it and gets absorbed!
        absorb_stage = 1 if dt < 0.62 else 2
        a.bg.glow(orb_target, "#d83c7c" if absorb_stage == 2 else "#a83ca8",
                  78 if absorb_stage == 2 else 58)
        if dt < 0.78:
            ft = ease(dt / 0.78)
            dive_p = between(wa_home, orb_target, ft * ft)
            for s in range(6):
                sp = between(wa_home, orb_target, max(0.0, ft * ft - s * 0.06))
                a.bg.pixel_streak(offset(sp, 36, ((s % 3) - 1) * 14), sp,
                                  "#e4b8ff", "#8c3cb8", "#1e0c30", dots=4)
            if dt < 0.56:
                a.sprite(dive_p, load_battle_sprite(a.canvas, a.textures, dive_path))
            else:
                # Rapid implosion/absorption directly into the swollen void ball!
                ab_step = max(1, min(5, 1 + int(((dt - 0.56) / 0.22) * 5)))
                a.sprite(dive_p, dissolved_sprite(a.canvas, a.textures, dive_path,
                                                  step=ab_step, steps=5, tint_rgb=w_tint))
        a.sprite(orb_target, amorphous_void_orb(a.canvas, a.textures, frame=frame, stage=absorb_stage))

    # 5. Act 5 (w=0.86..1.00): Swollen orb SPLITS & crackling energy fractures burst outward!
    elif not a.landed:
        st = (a.w - 0.86) / 0.14
        a.bg.glow(orb_target, "#ff3878", round(74 + 28 * st))
        a.sprite(orb_target, amorphous_void_orb(a.canvas, a.textures, frame=frame, stage=3))
        if st >= 0.34:
            a.sprite(orb_target, rift_crack_burst(a.canvas, a.textures, stage=0))
            a.sprite(orb_target, white_flare(a.canvas, a.textures, frame % 3, round(44 + 44 * st), theme="onyx"))

    # 6. Contact & Aftermath (landed): MASSIVE split rupture burst + Sollers ward hex!
    else:
        wave_r = ease(min(1.0, a.r / 0.78))
        if a.r < 0.74:
            rc_st = min(3, 1 + int((a.r / 0.74) * 3.0))
            a.sprite(orb_target, rift_crack_burst(a.canvas, a.textures, stage=rc_st))
        dw_st = min(5, int(a.r * 6.0))
        a.bg.sprite((480, 160), darkness_wave(a.canvas, a.textures, stage=dw_st, cx=orb_target[0], cy=orb_target[1]))
        if a.r < 0.86:
            a.bg.sprite((480, 160), billowing_black_smoke(a.canvas, a.textures,
                                                           stage=min(5, int(a.r * 6.2)),
                                                           epicenter_x=orb_target[0]))
        if a.r < 0.28:
            a.sprite(orb_target, white_flare(a.canvas, a.textures, frame % 3, 104, theme="onyx"))
            a.sprite(orb_target, energy_orb(a.canvas, a.textures, frame % 4, 82, theme="onyx"))
        if a.r < 0.76:
            a.bg.sprite(offset(foe, 0, 32),
                        plasma_ring(a.canvas, a.textures, frame,
                                    round(88 + 228 * wave_r), round(22 + 38 * wave_r), theme="onyx"))
            a.bg.sprite(offset(foe, 0, 36),
                        shockwave_dust(a.canvas, a.textures, frame % 2,
                                       round(108 + 216 * wave_r), round(24 + 34 * wave_r), theme="onyx"))
        a.pixel_burst(orb_target, a.r, 212, 48, gravity=22, seed=31, palette=rupture_pal)
        # Sollers self edge-ward ring locking cleanly around caster_home (45% riposte ward!)
        if a.r >= 0.22 and a.r < 0.96:
            wt = (a.r - 0.22) / 0.74
            a.bg.glow(offset(a.caster_home, 0, 0), "#9e2e6c", 48)
            a.bg.sprite(offset(a.caster_home, 0, 26),
                        plasma_ring(a.canvas, a.textures, frame, round(44 + 28 * ease(wt)), 14, theme="onyx"))
            a.sprite(offset(a.caster_home, 0, -2),
                     vesper_ward_hex(a.canvas, a.textures, frame=frame % 3, stage=1 if wt < 0.68 else 2))


def sollers_knife_rain(a):
    """Sollers (Noktakoro): bruising plum sky tear & rapid staggered silver-violet blade volleys."""
    frame = int((a.w + a.r) * 14) % 3
    foe_cx = sum(p[0] for p in a.targets) / len(a.targets)
    knife_pal = ("#f8eeff", "#c494e8", "#7a3ca8", "#1c0e2c")

    # 1. Overhead bruising plum-indigo sky tear opening above the enemy line!
    if a.r < 0.88:
        open_t = ease(a.w / 0.42) if not a.landed else (1.0 - ease((a.r - 0.50) / 0.38))
        if open_t > 0.12:
            a.bg.sprite((round(foe_cx), 44),
                        plasma_ring(a.canvas, a.textures, frame,
                                    max(48, round(212 * open_t)), max(16, round(30 * open_t)), theme="onyx"))

    # 2. Rapid diagonal storm of razor silver-violet pixel dagger streaks!
    if (not a.landed and a.w >= 0.30) or (a.landed and a.r < 0.78):
        v_stage = 0 if not a.landed else (1 if a.r < 0.46 else 2)
        a.sprite((round(foe_cx), 158), violet_dagger_volley(a.canvas, a.textures, frame=frame, stage=v_stage))

    # 3. Impact: crisp staggered spark bursts & smoky floor dust across every enemy!
    if a.landed:
        for n, foe in enumerate(a.targets):
            lr = clamp(a.r - n * 0.05)
            if lr < 0.24:
                a.sprite(offset(foe, 0, -4), white_flare(a.canvas, a.textures, (frame + n) % 3, 54, theme="onyx"))
            if lr < 0.68:
                a.bg.sprite(offset(foe, 0, 32),
                            shockwave_dust(a.canvas, a.textures, (frame + n) % 2,
                                           round(96 + 96 * ease(lr / 0.68)), 22, theme="onyx"))
            a.pixel_burst(offset(foe, 0, 4), lr, 134, 30, gravity=34, seed=n * 11 + 7, palette=knife_pal)


def weaver_onyx_sever(a):
    """Weaver (Noktakoro): AAA razor-taut silk filaments lace the target -> blinding scissor snap!"""
    foe = a.targets[0]
    frame = int((a.w + a.r) * 14) % 3
    silk_pal = ("#ffffff", "#c4e8ff", "#b896ec", "#240e3c")

    # 1. Continuous AAA multi-layered silk filaments converge & constrict into a cat's-cradle prism!
    if not a.landed:
        lt = ease(a.w / 0.85)
        th_st = 0 if a.w < 0.68 else 1
        a.bg.glow(offset(foe, 0, -2), "#5c2e9c", round(36 + 40 * lt))
        if a.w >= 0.14:
            a.bg.sprite(offset(foe, 0, -2), onyx_sever_threads(a.canvas, a.textures, frame=frame, stage=th_st))
        if a.w >= 0.30:
            a.sprite(offset(foe, 0, -2), silk_web_snare(a.canvas, a.textures, frame=frame, stage=th_st))
    # 2. Contact (landed): Every taut cord snaps wide open in a blinding scissor-white flash!
    else:
        if a.r < 0.58:
            a.bg.sprite(offset(foe, 0, -2), onyx_sever_threads(a.canvas, a.textures, frame=frame, stage=2))
            a.sprite(offset(foe, 0, -2), silk_web_snare(a.canvas, a.textures, frame=frame, stage=2))
        if a.r < 0.28:
            a.sprite(offset(foe, 0, -2), white_flare(a.canvas, a.textures, frame, 82, theme="onyx"))
            a.sprite(offset(foe, 0, -2), rift_crack_burst(a.canvas, a.textures, stage=min(2, int(a.r * 10))))
        if a.r < 0.72:
            a.bg.sprite(offset(foe, 0, 30),
                        plasma_ring(a.canvas, a.textures, frame,
                                    round(60 + 136 * ease(a.r / 0.72)), 18, theme="onyx"))
        a.pixel_burst(offset(foe, 0, -2), a.r, 174, 40, gravity=8, seed=19, palette=silk_pal)


def weaver_shadow_canopy(a):
    """Weaver (Noktakoro): dark-silk diamond lattice dome weaves overhead above the party line."""
    frame = int((a.w + a.r) * 10) % 3
    clock = a.w * 2.0 + a.r * 1.8
    px = sum(p[0] for p in a.targets) / len(a.targets)
    py = max(p[1] for p in a.targets)
    canopy_pal = ("#f6eeff", "#c4a8f0", "#8264b8", "#1e1036")

    # Fine silver-lavender anchor threads rise from behind the party to weave the canopy!
    if a.w >= 0.10 and a.r < 0.88:
        dome_st = 0 if a.w < 0.62 else (1 if a.r < 0.64 else 2)
        a.bg.sprite((round(px), round(py - 46)),
                    shadow_canopy_dome(a.canvas, a.textures, frame=frame, stage=dome_st))
        # Subtle shimmering lavender silk dust sifting gently downward onto every ally!
        for i in range(18):
            prog = ((clock * 0.9 + i * 0.19) % 1.0)
            mx = px - 130 + (i * 15) % 260
            my = py - 92 + prog * 116
            a.bg.box((mx, my), 4 if i % 5 == 0 else 2, 2,
                     "#f4eeff" if i % 4 == 0 else "#b496ea")

    if a.landed:
        for n, ally in enumerate(a.targets):
            lr = clamp(a.r - n * 0.04)
            if lr < 0.22:
                a.sprite(offset(ally, 0, -4), white_flare(a.canvas, a.textures, frame, 42, theme="onyx"))
            if lr < 0.80:
                a.bg.glow(offset(ally, 0, 2), "#8464c2", 44)
                a.bg.sprite(offset(ally, 0, 28),
                            plasma_ring(a.canvas, a.textures, (frame + n) % 3,
                                        round(42 + 46 * ease(lr / 0.80)), 14, theme="onyx"))
            a.pixel_burst(offset(ally, 0, -6), lr, 78, 16, gravity=-18, seed=n * 7 + 3, palette=canopy_pal)


def weaver_silken_reprieve(a):
    """Weaver (Noktakoro): opalescent pearl-lilac & rose threads link allies with gentle knot-pulses."""
    frame = int((a.w + a.r) * 10) % 3
    clock = a.w * 2.0 + a.r * 1.8
    px = sum(p[0] for p in a.targets) / len(a.targets)
    py = sum(p[1] for p in a.targets) / len(a.targets)
    rep_pal = ("#fff8ff", "#ecc0ee", "#a4d4f0", "#46286e")

    th_st = 0 if a.w < 0.54 else (1 if a.r < 0.62 else 2)
    a.bg.sprite((round(px), round(py)), silken_reprieve_threads(a.canvas, a.textures, stage=th_st))

    for i in range(16):
        prog = ((clock * 0.95 + i * 0.21) % 1.0)
        mx = px - 120 + (i * 17) % 240 + sin(prog * tau + i) * 6
        my = py + 28 - prog * 96
        a.bg.box((mx, my), 4 if i % 4 == 0 else 2, 2, "#fff2fa" if i % 2 else "#bce4f8")

    if a.landed:
        for n, ally in enumerate(a.targets):
            lr = clamp(a.r - n * 0.04)
            if lr < 0.26:
                a.sprite(offset(ally, 0, -2), white_flare(a.canvas, a.textures, frame, 44, theme="onyx"))
            if lr < 0.80:
                a.bg.glow(offset(ally, 0, 2), "#d4a8ea", 48)
                a.bg.sprite(offset(ally, 0, 28),
                            plasma_ring(a.canvas, a.textures, (frame + n) % 3,
                                        round(40 + 50 * ease(lr / 0.80)), 14, theme="onyx"))
            a.pixel_burst(offset(ally, 0, 0), lr, 84, 18, gravity=-24, seed=n * 9 + 11, palette=rep_pal)


def _black_silk_camera(w, r, landed):
    # Reactive micro-yank on every arm pull, ominous lift on Frame 3 freeze, massive shatter shake!
    if not landed:
        if 0.50 <= w < 0.82:
            tug = ((w - 0.50) / 0.32) * 6.0
            frac = tug % 1.0
            if frac < 0.28:
                return (round(sin(frac / 0.28 * pi) * 4 * (1 if int(tug) % 2 else -1)),
                        round(-5 * sin(frac / 0.28 * pi)))
            return (0, 0)
        if w >= 0.82:
            return (0, round(-8 * ease((w - 0.82) / 0.08)))
        return (0, 0)
    if r < 0.44:
        t = r / 0.44
        return (round(sin(t * pi * 6.0) * 12 * (1.0 - t)),
                round(-8 * (1.0 - ease(t))))
    return (0, 0)


def _draw_eye_slit_glint(a, eye_pos, power, frame):
    """Crisp icy-cyan & white puppet-eye awakening pinpoint or horizontal glint."""
    ex, ey = eye_pos
    p = clamp(power)
    if p <= 0.02:
        return
    a.glow((ex, ey), "#86d8ff", max(6, round(6 + 6 * p)))
    a.box((ex, ey), 4, 2, "#8ce2ff")
    a.box((ex, ey), 2, 2, "#ffffff")
    span = round(4 + 10 * p + (2 if frame % 2 else 0))
    for st in range(4, span + 1, 4):
        col = "#d8f4ff" if st < span * 0.45 else "#7cc8f0"
        a.box((ex - st, ey), 2, 2, col)
        a.box((ex + st, ey), 2, 2, col)
    if p > 0.55:
        for st in (4, 8):
            a.box((ex, ey - st), 2, 2, "#e8f8ff")
            a.box((ex, ey + st), 2, 2, "#e8f8ff")


def weaver_black_silk_storm(a):
    """Weaver (Noktakoro): 3-eye cold open -> cathedral of threads -> 6-arm pull pulses -> world-cut!"""
    frame = int((a.w + a.r) * 15) % 4
    foe_cx = round(sum(p[0] for p in a.targets) / len(a.targets))
    lk_pos = (max(250, min(404, foe_cx)), 126)
    # Measured 3-eye coordinates on 304x264 Loom-Keeper sprite!
    eye_rels = ((-20, -42), (-4, -42), (-12, -50))
    eyes = tuple(offset(lk_pos, dx, dy) for dx, dy in eye_rels)
    lk_tint = (182, 152, 232)
    snap_pal = ("#ffffff", "#b8eeff", "#c49cf4", "#341468")
    lk_paths = tuple(_CRESCENDO_ASSETS / f"loom-keeper-{i}.png" for i in range(4))

    # 1. Act 1 (w=0.00..0.22): COLD OPEN — pure pitch-black void, 3 eyes snap open one by one!
    if not a.landed and a.w < 0.22:
        a.bg.canvas.create_rectangle(0, 0, 960, 321, fill="#040208", tags=a.bg.tags)
        if a.w >= 0.04:
            _draw_eye_slit_glint(a, eyes[0], ease((a.w - 0.04) / 0.06), frame)
        if a.w >= 0.10:
            _draw_eye_slit_glint(a, eyes[1], ease((a.w - 0.10) / 0.06), (frame + 1) % 4)
        if a.w >= 0.16:
            _draw_eye_slit_glint(a, eyes[2], ease((a.w - 0.16) / 0.06) * 1.25, (frame + 2) % 4)

    # 2. Act 2 (w=0.22..0.38): Cathedral of threads & broken spindle-wheel unveil; 6 arms unfurl!
    elif not a.landed and a.w < 0.38:
        mt = (a.w - 0.22) / 0.16
        m_step = max(0, min(5, 5 - int(mt * 5.8)))
        drop = round(-16 * (1.0 - ease(mt)))
        a.bg.sprite((480, 160), silk_cathedral_backdrop(a.canvas, a.textures, frame=frame % 3))
        a.bg.sprite(offset(lk_pos, -10, -28), spindle_halo_wheel(a.canvas, a.textures, frame=frame))
        a.bg.glow(offset(lk_pos, 0, -10), "#683ab0", round(52 + 54 * mt))
        a.bg.sprite(offset(lk_pos, 0, drop),
                    dissolved_sprite(a.canvas, a.textures, lk_paths[0],
                                     step=m_step, steps=5, tint_rgb=lk_tint))
        a.bg.sprite((lk_pos[0], 272),
                    plasma_ring(a.canvas, a.textures, frame % 3, round(68 + 132 * ease(mt)), 20, theme="onyx"))

    # 3. Act 3 (w=0.38..0.50): All 6 porcelain hands cast gleaming catenary cords downward!
    elif not a.landed and a.w < 0.50:
        a.bg.sprite((480, 160), silk_cathedral_backdrop(a.canvas, a.textures, frame=frame % 3))
        a.bg.sprite(offset(lk_pos, -10, -28), spindle_halo_wheel(a.canvas, a.textures, frame=frame))
        a.bg.glow(offset(lk_pos, 0, -12), "#7244b8", 96)
        a.bg.sprite(lk_pos, load_battle_sprite(a.canvas, a.textures, lk_paths[0]))
        a.sprite(offset(lk_pos, 0, 16),
                 loom_puppet_threads(a.canvas, a.textures, arm_frame=0, stage=0))

    # 4. Act 4 (w=0.50..0.82): REACTIVE 6-ARM PUPPET-PULL CYCLE (flaring pulses hit foes on every tug!)
    elif not a.landed and a.w < 0.82:
        tug_f = ((a.w - 0.50) / 0.32) * 6.0
        arm_f = int(tug_f) % 3
        sub_t = tug_f % 1.0
        bob_y = (-2, 2, -2)[arm_f]
        cur_lk = offset(lk_pos, 0, bob_y)
        a.bg.sprite((480, 160), silk_cathedral_backdrop(a.canvas, a.textures, frame=frame % 3))
        a.bg.sprite(offset(cur_lk, -10, -28), spindle_halo_wheel(a.canvas, a.textures, frame=frame))
        a.bg.glow(offset(cur_lk, 0, -12), "#7a4cc4", 98)
        a.bg.sprite(cur_lk, load_battle_sprite(a.canvas, a.textures, lk_paths[arm_f]))
        a.sprite(offset(cur_lk, 0, 16),
                 loom_puppet_threads(a.canvas, a.textures, arm_frame=arm_f, stage=1))
        # Traveling blazing cyan-white tension pulse racing straight down to the bound enemies!
        for n, foe in enumerate(a.targets):
            jerk_y = -6 if (sub_t < 0.32 and (int(tug_f) + n) % 2 == 0) else 0
            a.sprite(offset(foe, 0, -2 + jerk_y),
                     silk_web_snare(a.canvas, a.textures, frame=(arm_f + n) % 3, stage=0))
            if sub_t < 0.42:
                pulse_t = sub_t / 0.42
                p_top = offset(cur_lk, -40 + n * 80, -34)
                p_now = between(p_top, offset(foe, 0, jerk_y), pulse_t)
                a.spark(p_now, 4 if pulse_t < 0.7 else 2, "#b4eeff")
                if sub_t > 0.24:
                    a.sprite(offset(foe, 0, -2 + jerk_y),
                             white_flare(a.canvas, a.textures, frame % 3, 38, theme="onyx"))

    # 5. Act 5 (w=0.82..1.00): DEAD-SILENCE ABYSS + FRAME 3 WRENCH + RAZOR 3-EYE GLINT SLASH!
    elif not a.landed:
        wt = ease((a.w - 0.82) / 0.10)
        cur_lk = offset(lk_pos, 0, round(-6 * wt))
        # Snap backdrop to pure pitch-black obsidian void for blinding figure-ground contrast!
        a.bg.canvas.create_rectangle(0, 0, 960, 321, fill="#040208", tags=a.bg.tags)
        a.bg.sprite(offset(cur_lk, -10, -28), spindle_halo_wheel(a.canvas, a.textures, frame=3))
        a.bg.glow(offset(cur_lk, 0, -18), "#c8dcff", 104)
        a.bg.sprite(cur_lk, load_battle_sprite(a.canvas, a.textures, lk_paths[3]))
        a.sprite(offset(cur_lk, 0, 16),
                 loom_puppet_threads(a.canvas, a.textures, arm_frame=3, stage=2))
        for n, foe in enumerate(a.targets):
            a.sprite(offset(foe, 0, -4),
                     silk_web_snare(a.canvas, a.textures, frame=(frame + n) % 3, stage=1))
        # Razor horizontal icy-cyan glint tearing straight across all 3 eyes!
        eye_mid = offset(cur_lk, -12, -46)
        a.pixel_streak((eye_mid[0] - 92, eye_mid[1]), (eye_mid[0] + 92, eye_mid[1]),
                       "#ffffff", "#a8eaff", "#4894d8", dots=18)
        for ex, ey in (offset(cur_lk, dx, dy - 2) for dx, dy in eye_rels):
            _draw_eye_slit_glint(a, (ex, ey), 0.9, frame)

    # 6. Contact & Aftermath (landed): 5x WORLD-CUT DIMENSION SLASH -> darkness wave -> drifting silk!
    else:
        cur_lk = offset(lk_pos, 0, -6)
        if a.r < 0.24:
            a.bg.canvas.create_rectangle(0, 0, 960, 321, fill="#040208", tags=a.bg.tags)
        elif a.r < 0.86:
            a.bg.sprite((480, 160), silk_cathedral_backdrop(a.canvas, a.textures, frame=frame % 3))

        if a.r < 0.56:
            a.bg.sprite(offset(cur_lk, -10, -28), spindle_halo_wheel(a.canvas, a.textures, frame=frame))
            a.bg.glow(offset(cur_lk, 0, -16), "#8854d8", 92)
            a.bg.sprite(cur_lk, load_battle_sprite(a.canvas, a.textures, lk_paths[3]))
        elif a.r < 0.96:
            dt = (a.r - 0.56) / 0.40
            a.bg.sprite(offset(cur_lk, 0, -round(18 * dt)),
                        dissolved_sprite(a.canvas, a.textures, lk_paths[3],
                                         step=max(1, min(5, 1 + int(dt * 5))),
                                         steps=5, tint_rgb=lk_tint))

        # 5 staggered full-width white-cyan World-Cut dimension slashes ripping across the enemy domain!
        if a.r < 0.54:
            wc_st = min(3, int((a.r / 0.54) * 4.0))
            a.sprite((foe_cx, 182), world_cut_slashes(a.canvas, a.textures, stage=wc_st))

        # Helical severed recoil threads + rolling abyssal shockwave!
        if a.r < 0.62:
            a.sprite(offset(cur_lk, 0, 16),
                     loom_puppet_threads(a.canvas, a.textures, arm_frame=3, stage=3))
        if 0.14 <= a.r < 0.88:
            wt = (a.r - 0.14) / 0.74
            a.bg.sprite((480, 160), darkness_wave(a.canvas, a.textures, stage=min(5, int(wt * 5.99)),
                                                  cx=foe_cx, cy=206))
        for n, foe in enumerate(a.targets):
            lr = clamp(a.r - n * 0.04)
            if lr < 0.56:
                a.sprite(offset(foe, 0, -2),
                         silk_web_snare(a.canvas, a.textures, frame=(frame + n) % 3, stage=2))
            if lr < 0.26:
                a.sprite(offset(foe, 0, -2), white_flare(a.canvas, a.textures, (frame + n) % 3, 82, theme="onyx"))
                a.sprite(offset(foe, 0, -2), rift_crack_burst(a.canvas, a.textures, stage=min(3, int(lr * 14))))
            if lr < 0.76:
                a.bg.sprite(offset(foe, 0, 32),
                            plasma_ring(a.canvas, a.textures, (frame + n) % 3,
                                        round(68 + 158 * ease(lr / 0.76)), 20, theme="onyx"))
            a.pixel_burst(offset(foe, 0, -2), lr, 198, 46, gravity=10, seed=n * 13 + 29, palette=snap_pal)

        # Delicate shimmering severed feather-threads drifting peacefully downward in the aftermath!
        if a.r >= 0.36:
            ft = (a.r - 0.36) / 0.62
            for si in range(22):
                sx = 120 + (si * 37) % 680 + sin(ft * 6.0 + si) * 10
                sy = 34 + ((si * 23) % 140) + ft * 124
                if sy < 296:
                    a.bg.box((sx, sy), 6 if si % 4 == 0 else 4, 2,
                             "#d8f6ff" if si % 3 == 0 else "#c8a4f4")


# ── Seer (Ondastela / Blue Stone) custom Bayer-dithered celestial Crescendos ──

def _starbreak_camera(windup, release, landed):
    if landed and release < 0.22:
        return (0.0, round(-6.0 * (1.0 - release / 0.22)))
    return (0.0, 0.0)


def seer_starbreak(a):
    """Pure star-storm: waves of sky stars converge onto one enemy point -> explosive supernova of stars!"""
    foe = a.targets[0]
    frame = int((a.w * 20 + a.r * 14)) % 12
    star_pal = ("#1a3674", "#4d98ee", "#a8e6ff", "#ffffff")
    star_alpha = 112 if (not a.landed and a.w < 0.22) or (a.landed and a.r > 0.74) else 255
    a.bg.sprite((480, 160), animated_starfield(a.canvas, a.textures, frame=frame % 3, alpha=star_alpha))

    if not a.landed and a.w < 0.80:
        # Sky stars & comets streak in from across the upper vault converging straight onto `foe`!
        a.bg.glow(offset(foe, 0, -4), "#2c64cc", round(54 + 58 * ease(a.w / 0.80)))
        a.bg.sprite(offset(foe, 0, 30),
                    plasma_ring(a.canvas, a.textures, frame % 3,
                                round(112 - 66 * ease(a.w / 0.80)), 22, theme="star"))
        # 20 staggered converging sky stars pulled tightly from all high-sky angles onto `foe`
        for i in range(20):
            lag = (i % 5) * 0.11
            pt = clamp((a.w - lag) / max(0.25, 0.80 - lag))
            if pt <= 0.0:
                continue
            sx = 56 + ((i * 89) % 848)
            sy = 16 + ((i * 23) % 72)
            # Gentle curved inward pull accelerating straight into foe's center!
            prog = pt ** 1.45
            cur = between((sx, sy), offset(foe, 0, -6), prog)
            tail = between((sx, sy), offset(foe, 0, -6), max(0.0, prog - 0.30))
            a.pixel_streak(tail, cur, "#ffffff", "#9ad8ff", "#2858b4", dots=8)
            if i % 3 == 0:
                a.sprite(cur, starfall_dart(a.canvas, a.textures, frame=(frame + i) % 2))
            else:
                a.box(cur, 4, 4, "#ffffff")
                a.box(offset(cur, -4, 0), 2, 2, "#a8e6ff")
                a.box(offset(cur, 4, 0), 2, 2, "#a8e6ff")
                a.box(offset(cur, 0, -4), 2, 2, "#a8e6ff")
                a.box(offset(cur, 0, 4), 2, 2, "#a8e6ff")
        # Growing compressed star-point sitting dead-center on `foe`
        if a.w > 0.24:
            ct = ease((a.w - 0.24) / 0.56)
            a.sprite(offset(foe, 0, -6),
                     white_flare(a.canvas, a.textures, frame % 3, round(18 + 38 * ct), theme="star"))
    elif not a.landed:
        # Brief pitch-midnight compression freeze right before the star explosion!
        ft = (a.w - 0.80) / 0.20
        a.bg.canvas.create_rectangle(0, 0, 960, 321, fill="#040814", tags=a.bg.tags)
        a.bg.sprite((480, 160), animated_starfield(a.canvas, a.textures, frame=frame % 3, alpha=255))
        jitter_x = round(sin(ft * 26.0) * 3.0)
        jitter_y = round(cos(ft * 31.0) * 2.0)
        core = offset(foe, jitter_x, -6 + jitter_y)
        # Tightening needle-thin cross-rays pulling into the blinding star point
        ray = round(92 * (1.0 - ease(ft) * 0.70))
        for dx_r, dy_r in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            a.pixel_streak(offset(core, dx_r * ray, dy_r * ray), core,
                           "#ffffff", "#8ad0ff", "#1c3c86", dots=8)
        a.sprite(core, white_flare(a.canvas, a.textures, frame % 3, round(62 - 14 * ft), theme="star"))
    else:
        # Massive supernova: explodes outward into waves of crisp diamond & cross pixel stars!
        if a.r < 0.24:
            a.sprite(offset(foe, 0, -6), white_flare(a.canvas, a.textures, frame % 3, 94, theme="star"))
        if a.r < 0.64:
            ns = min(3, int((a.r / 0.64) * 4.0))
            a.sprite(offset(foe, 0, -6), prism_nova_shatter(a.canvas, a.textures, stage=ns, theme="star"))
        if a.r < 0.86:
            rt = ease(a.r / 0.86)
            a.bg.sprite(offset(foe, 0, 30),
                        plasma_ring(a.canvas, a.textures, frame % 3,
                                    round(62 + 210 * rt), 26, theme="star"))
            if a.r > 0.14:
                a.bg.sprite(offset(foe, 0, 28),
                            plasma_ring(a.canvas, a.textures, (frame + 1) % 3,
                                        round(42 + 148 * ease((a.r - 0.14) / 0.72)), 18, theme="tide"))
        # Two rich rings of crisp pixel cross-stars blasting out across the entire screen!
        for wave_i, (delay, speed, count) in enumerate(((0.0, 230, 22), (0.14, 156, 16))):
            wt = clamp((a.r - delay) / (1.0 - delay))
            if wt <= 0.0:
                continue
            rad_e = speed * ease(wt)
            for i in range(count):
                ang = i * tau / count + wave_i * 0.19
                sx = foe[0] + cos(ang) * rad_e * 1.32
                sy = foe[1] - 6 + sin(ang) * rad_e * 0.78 + wt * wt * 36.0
                if 16 < sy < 302 and 8 < sx < 952:
                    col = "#ffffff" if (i + wave_i) % 2 == 0 else ("#b4ebff" if i % 3 else "#62b0ff")
                    a.box((sx, sy), 4 if wt < 0.65 else 2, 4 if wt < 0.65 else 2, col)
                    if wt < 0.58 and i % 2 == 0:
                        for ox, oy in ((-4, 0), (4, 0), (0, -4), (0, 4)):
                            a.box((sx + ox, sy + oy), 2, 2, "#c6eeff")
        a.pixel_burst(offset(foe, 0, -6), a.r, 198, 48, gravity=16, seed=41, palette=star_pal)


def seer_clear_sky(a):
    """Overcast slate veil tears open along a dawn-teal rift -> aurora zenith & clarity motes."""
    frame = int((a.w * 16 + a.r * 14)) % 12
    clarity_pal = ("#1c566c", "#4ebcc4", "#a8f4ee", "#f4ffff")

    # Starry deep-zenith sky sits behind the parting storm veil so it shines cleanly through the crack
    star_alpha = 112 if (not a.landed and a.w < 0.25) or (a.landed and a.r > 0.76) else 255
    a.bg.sprite((480, 160), animated_starfield(a.canvas, a.textures, frame=frame % 3, alpha=star_alpha))

    if not a.landed:
        if a.w < 0.30:
            sv_st = 0
        elif a.w < 0.56:
            sv_st = 1
        elif a.w < 0.82:
            sv_st = 2
        else:
            sv_st = 3
        if a.w > 0.38:
            a.bg.sprite((480, 112), aurora_zenith_curtain(a.canvas, a.textures, frame=frame % 4))
        a.bg.sprite((480, 160), storm_veil_parting(a.canvas, a.textures, stage=sv_st))
        # Soft diagonal moonlight shafts gliding toward standing allies as sky clears
        if a.w > 0.58:
            beam_t = ease((a.w - 0.58) / 0.42)
            for n, p in enumerate(a.targets):
                sky_pt = (p[0] - 88, 36)
                a.pixel_streak(sky_pt, between(sky_pt, p, beam_t),
                               "#e8ffff", "#86e8e4", "#327c98", dots=10)
    else:
        a.bg.sprite((480, 112), aurora_zenith_curtain(a.canvas, a.textures, frame=frame % 4))
        sv_st = 3 if a.r < 0.44 else 4
        if a.r < 0.84:
            a.bg.sprite((480, 160), storm_veil_parting(a.canvas, a.textures, stage=sv_st))
        # Crystalline clarity columns pouring peacefully onto every ally + floor ripples
        col_st = 0 if a.r < 0.22 else (1 if a.r < 0.62 else 2)
        for n, p in enumerate(a.targets):
            if a.r < 0.86:
                a.bg.sprite(offset(p, 0, -68),
                            clarity_mote_column(a.canvas, a.textures, frame=(frame + n) % 3, stage=col_st))
            if a.r < 0.24:
                a.sprite(offset(p, 0, -24), white_flare(a.canvas, a.textures, (frame + n) % 3, 44, theme="tide"))
            if a.r < 0.78:
                a.bg.sprite(offset(p, 0, 32),
                            plasma_ring(a.canvas, a.textures, (frame + n) % 3,
                                        round(42 + 64 * ease(a.r / 0.78)), 14, theme="tide"))
            # Gentle rising clarity motes indicating MP renewal
            for i in range(6):
                rise = clamp(a.r * 1.35 - i * 0.11)
                if 0 < rise < 1:
                    mx = p[0] + sin(rise * 5.0 + i * 1.7 + n) * 20
                    my = p[1] + 24 - rise * 92
                    a.box((mx, my), 4 if i % 2 == 0 else 2, 4 if i % 2 == 0 else 2,
                          clarity_pal[3 if rise > 0.6 else 2])


def seer_starlit_shelter(a):
    """Thin gossamer sapphire meridian domes weave down over standing allies from crown anchor stars."""
    frame = int((a.w * 16 + a.r * 14)) % 12
    star_alpha = 112 if (not a.landed and a.w < 0.24) or (a.landed and a.r > 0.74) else 255
    a.bg.sprite((480, 160), animated_starfield(a.canvas, a.textures, frame=frame % 3, alpha=star_alpha))

    for n, p in enumerate(a.targets):
        crown = offset(p, 0, -66)
        if not a.landed:
            if a.w < 0.48:
                # Anchor star ignites cleanly overhead and weaves slender sapphire arc rays to the floor rim
                drop = ease(a.w / 0.48)
                a.bg.glow(crown, "#3878d8", 52)
                a.spark(crown, 6 + round(4 * drop), "#dff6ff")
                for sx in (-1, 1):
                    mid = offset(p, sx * 48, -14)
                    end = between(crown, offset(mid, 0, 42), drop)
                    a.pixel_streak(crown, end, "#e4f8ff", "#7ac0f8", "#2d60be", dots=7)
                a.pixel_streak(crown, between(crown, offset(p, 0, 28), drop),
                               "#ffffff", "#a8dcff", "#3870cc", dots=6)
            else:
                # Gossamer dome weaves downward over each ally
                a.bg.glow(offset(p, 0, -14), "#2c64b8", 68)
                a.sprite(offset(p, 0, -16),
                         starlit_meridian_dome(a.canvas, a.textures, frame=(frame + n) % 3, stage=0))
                a.bg.sprite(offset(p, 0, 32),
                            plasma_ring(a.canvas, a.textures, (frame + n) % 3,
                                        round(42 + 24 * ease((a.w - 0.48) / 0.52)), 13, theme="star"))
        else:
            st = 1 if a.r < 0.62 else 2
            rise = round(14 * ease((a.r - 0.62) / 0.38)) if a.r >= 0.62 else 0
            a.bg.glow(offset(p, 0, -14 - rise), "#3874cc", 72 if a.r < 0.62 else 48)
            a.sprite(offset(p, 0, -16 - rise),
                     starlit_meridian_dome(a.canvas, a.textures, frame=(frame + n) % 3, stage=st))
            if a.r < 0.22:
                a.sprite(crown, white_flare(a.canvas, a.textures, (frame + n) % 3, 44, theme="star"))
            if a.r < 0.72:
                a.bg.sprite(offset(p, 0, 32),
                            plasma_ring(a.canvas, a.textures, (frame + n) % 3,
                                        round(58 + 56 * ease(a.r / 0.72)), 16, theme="star"))
            if a.r >= 0.42:
                dt = (a.r - 0.42) / 0.58
                for i in range(6):
                    sx = p[0] + sin(i * 1.9 + dt * 4.5 + n) * 34
                    sy = p[1] - 50 - dt * 52 + (i % 3) * 18
                    a.box((sx, sy), 4 if i % 2 == 0 else 2, 4 if i % 2 == 0 else 2,
                          "#ffffff" if i % 3 == 0 else "#9ed8ff")


def _constellation_sweep_camera(windup, release, landed):
    if not landed:
        if windup < 0.12:
            return (0.0, 0.0)
        if windup < 0.24:
            return (0.0, round(24.0 * ease((windup - 0.12) / 0.12)))
        if windup < 0.82:
            return (0.0, 24.0)
        return (0.0, round(24.0 * (1.0 - ease((windup - 0.82) / 0.18))))
    if release < 0.22:
        return (0.0, round(-6.0 * (1.0 - release / 0.22)))
    return (0.0, 0.0)


def seer_constellation_sweep(a):
    """Camera rises into the violet Milky Way -> Astral Oracle weaves & unleashes starfall down on the foes."""
    frame = int((a.w * 18 + a.r * 14)) % 12
    foe_cx = sum(p[0] for p in a.targets) / len(a.targets)
    sky_web = (max(210, min(520, foe_cx + 46)), 84)
    zenith_web = (352, 114)
    summon_path = _CRESCENDO_ASSETS / "seer-oracle-summon.png"
    cast_path = _CRESCENDO_ASSETS / "seer-oracle-cast.png"
    zenith_oracle = (648, 154)
    oracle_base = (min(636, foe_cx + 296), 156)
    oracle_tint = (210, 174, 255)
    violet_pal = ("#321b5c", "#8c64dc", "#d6b6ff", "#ffffff")

    if not a.landed and a.w < 0.12:
        for i in range(8):
            a.bg.box((140 + (i * 92) % 700, 290 - ((a.w * 320 + i * 24) % 90)), 2, 4, "#dfc4ff")
    elif not a.landed and a.w < 0.24:
        st = min(2, int(((a.w - 0.12) / 0.12) * 3.0))
        a.sprite((480, 160), celestial_sky_veil(a.canvas, a.textures, theme="violet", stage=st, entering=True))
    elif not a.landed and a.w < 0.64:
        # High-place violet nebula sanctuary: Oracle weaves the 9-node star-bowstring overhead
        wt = (a.w - 0.24) / 0.40
        a.canvas.create_rectangle(0, 0, 960, 321, fill="#0b071c", tags=a.tags)
        a.sprite((480, 160), zenith_nebula_backdrop(a.canvas, a.textures, frame=frame % 3))
        a.sprite((480, 160), animated_starfield(a.canvas, a.textures, frame=frame % 3, alpha=112))
        o_pos = offset(zenith_oracle, 0, round(24.0 * (1.0 - ease(min(1.0, wt / 0.35)))) + round(sin(wt * 8.0) * 4.0))
        a.glow(offset(o_pos, -4, -34), "#6e40c8", 94)
        a.sprite(o_pos, load_battle_sprite(a.canvas, a.textures, summon_path))
        cw_st = 0 if wt < 0.34 else (1 if wt < 0.68 else 2)
        a.glow(zenith_web, "#6c42b8", 122)
        a.sprite(zenith_web, constellation_web_overlay(a.canvas, a.textures, stage=cw_st))
        if wt > 0.42:
            for i in range(6):
                a.box((zenith_web[0] - 150 + i * 58, zenith_web[1] + 24 + ((wt * 120 + i * 19) % 44)),
                      4 if i % 2 == 0 else 2, 4 if i % 2 == 0 else 2, "#e8d6ff")
    elif not a.landed and a.w < 0.82:
        # Oracle points command -> bowstring unleashes 6 comet-spears steeply off bottom-left of sky!
        dt = ease((a.w - 0.64) / 0.18)
        a.canvas.create_rectangle(0, 0, 960, 321, fill="#0b071c", tags=a.tags)
        a.sprite((480, 160), zenith_nebula_backdrop(a.canvas, a.textures, frame=frame % 3))
        a.sprite((480, 160), animated_starfield(a.canvas, a.textures, frame=frame % 3, alpha=112))
        o_pos = offset(zenith_oracle, round(-14.0 * dt), -2)
        a.glow(offset(o_pos, -6, -34), "#b48aff", 104)
        a.sprite(o_pos, load_battle_sprite(a.canvas, a.textures, cast_path))
        if dt < 0.62:
            a.sprite(offset(o_pos, -68, -2), white_flare(a.canvas, a.textures, frame % 3, 28, theme="onyx"))
        a.glow(zenith_web, "#b490ff", 128)
        a.sprite(zenith_web, constellation_web_overlay(a.canvas, a.textures, stage=3))
        for i in range(6):
            start = (zenith_web[0] - 152 + i * 64, zenith_web[1] + 10 - (i % 2) * 12)
            end = (start[0] - 96, 314)
            lag = i * 0.04
            proj = clamp((dt - lag) / (1.0 - lag))
            if proj > 0.0:
                cur = between(start, end, proj)
                a.pixel_streak(between(start, end, max(0.0, proj - 0.42)), cur,
                               "#ffffff", "#d2afff", "#6834b8", dots=9)
                a.sprite(cur, starfall_dart(a.canvas, a.textures, frame=(frame + i) % 2))
    elif not a.landed:
        # Camera whips back down to battlefield chasing the falling starfall volley onto every foe!
        dt = (a.w - 0.82) / 0.18
        st = min(2, int(dt * 3.0))
        a.sprite((480, 160), celestial_sky_veil(a.canvas, a.textures, theme="violet", stage=st, entering=False))
        for i in range(6):
            foe = a.targets[i % len(a.targets)]
            start = (foe[0] + 110 + (i % 3) * 32, 18)
            proj = clamp(dt * 1.15 - i * 0.03)
            if proj > 0.0:
                cur = between(start, foe, proj)
                a.pixel_streak(between(start, foe, max(0.0, proj - 0.45)), cur,
                               "#ffffff", "#d2afff", "#6834b8", dots=9)
                a.sprite(cur, starfall_dart(a.canvas, a.textures, frame=(frame + i) % 2))
    else:
        # Pure starfall impact — the Astral Oracle remains high above in the nebula!
        a.bg.sprite((480, 160), zenith_nebula_backdrop(a.canvas, a.textures, frame=frame % 3))
        if a.r <= 0.78:
            a.bg.sprite((480, 160), animated_starfield(a.canvas, a.textures, frame=frame % 3, alpha=112))
        if a.r < 0.12:
            a.bg.glow((foe_cx, 198), "#b688ff", 160)
        if a.r < 0.40:
            a.sprite(sky_web, constellation_web_overlay(a.canvas, a.textures, stage=3 if a.r < 0.14 else 2))
        for n, foe in enumerate(a.targets):
            lr = clamp(a.r - n * 0.05)
            if lr < 0.54:
                ns = min(3, int((lr / 0.54) * 4.0))
                a.sprite(offset(foe, 0, -4), prism_nova_shatter(a.canvas, a.textures, stage=ns, theme="violet"))
            if lr < 0.22:
                a.sprite(offset(foe, 0, -4), white_flare(a.canvas, a.textures, (frame + n) % 3, 72, theme="onyx"))
            if lr < 0.74:
                a.bg.sprite(offset(foe, 0, 32),
                            plasma_ring(a.canvas, a.textures, (frame + n) % 3,
                                        round(56 + 136 * ease(lr / 0.74)), 18, theme="onyx"))
            a.pixel_burst(offset(foe, 0, -4), lr, 146, 32, gravity=12, seed=n * 19 + 53, palette=violet_pal)
        if a.r >= 0.30:
            ft = (a.r - 0.30) / 0.70
            for si in range(18):
                sx = 100 + (si * 43) % 720 + sin(ft * 5.0 + si) * 10
                sy = 30 + ((si * 29) % 130) + ft * 124
                if sy < 296:
                    a.bg.box((sx, sy), 4 if si % 3 == 0 else 2, 4 if si % 3 == 0 else 2,
                             "#f6e8ff" if si % 2 == 0 else "#b48ef2")


# ── Saint (Senbranka / White Stone) custom Bayer-dithered sacred Crescendos ──

def _radiant_verdict_camera(windup, release, landed):
    if not landed:
        if windup < 0.12:
            return (0.0, 0.0)
        if windup < 0.24:
            return (0.0, round(24.0 * ease((windup - 0.12) / 0.12)))
        if windup < 0.82:
            return (0.0, 24.0)
        return (0.0, round(24.0 * (1.0 - ease((windup - 0.82) / 0.18))))
    if release < 0.20:
        return (0.0, round(-8.0 * (1.0 - release / 0.20)))
    return (0.0, 0.0)


def saint_dawn_chorus(a):
    """Twilight indigo warms into a golden sunrise horizon -> slanted cathedral sun-shafts & pollen."""
    frame = int((a.w * 16 + a.r * 14)) % 12
    gold_pal = ("#965a28", "#e8a84e", "#ffe89e", "#fffff0")

    if not a.landed:
        dh_st = 0 if a.w < 0.34 else (1 if a.w < 0.70 else 2)
        a.bg.sprite((480, 160), dawn_horizon_backdrop(a.canvas, a.textures, stage=dh_st))
        # Gentle rising golden pollen specks awakening across the party side
        for i in range(10):
            rise = clamp((a.w - 0.16) * 1.35 - (i % 5) * 0.08)
            if rise > 0:
                px = 640 + ((i * 31) % 210) + sin(rise * 5.0 + i) * 14
                py = 288 - rise * (96 + (i % 4) * 32)
                a.bg.box((px, py), 4 if i % 2 == 0 else 2, 4 if i % 2 == 0 else 2,
                         gold_pal[2 if rise < 0.6 else 3])
    else:
        dh_st = 2 if a.r < 0.48 else 3
        if a.r < 0.88:
            a.bg.sprite((480, 160), dawn_horizon_backdrop(a.canvas, a.textures, stage=dh_st))
        sh_st = 0 if a.r < 0.22 else (1 if a.r < 0.64 else 2)
        for n, p in enumerate(a.targets):
            if a.r < 0.86:
                a.bg.sprite(offset(p, 16, -68),
                            dawn_sun_shaft(a.canvas, a.textures, frame=(frame + n) % 3, stage=sh_st))
            if a.r < 0.24:
                a.sprite(offset(p, 0, -24), white_flare(a.canvas, a.textures, (frame + n) % 3, 46, theme="gold"))
            if a.r < 0.80:
                a.bg.sprite(offset(p, 0, 32),
                            plasma_ring(a.canvas, a.textures, (frame + n) % 3,
                                        round(44 + 68 * ease(a.r / 0.80)), 15, theme="radiance"))
            for i in range(6):
                rise = clamp(a.r * 1.35 - i * 0.10)
                if 0 < rise < 1:
                    mx = p[0] + sin(rise * 4.5 + i * 1.9 + n) * 24
                    my = p[1] + 22 - rise * 96
                    a.box((mx, my), 4 if i % 2 == 0 else 2, 4 if i % 2 == 0 else 2,
                          gold_pal[3 if rise > 0.55 else 2])


def saint_radiant_verdict(a):
    """Camera climbs to the backlit cloud-throne -> Golden Seraph looses arrow -> camera dives into cross-strike."""
    foe = a.targets[0]
    frame = int((a.w * 20 + a.r * 14)) % 12
    sky_seal = (foe[0], max(116, foe[1] - 102))
    aim_path = _CRESCENDO_ASSETS / "saint-seraph-aim.png"
    rel_path = _CRESCENDO_ASSETS / "saint-seraph-release.png"
    zenith_seraph = (516, 156)
    seraph_base = (min(564, foe[0] + 296), 158)
    gold_pal = ("#7a441a", "#de9a3c", "#ffe28a", "#fffff4")
    seraph_tint = (255, 224, 138)

    if not a.landed and a.w < 0.12:
        a.bg.sprite(offset(foe, 0, 32),
                    plasma_ring(a.canvas, a.textures, frame % 3,
                                round(88 - 18 * ease(a.w / 0.12)), 20, theme="radiance"))
    elif not a.landed and a.w < 0.24:
        st = min(2, int(((a.w - 0.12) / 0.12) * 3.0))
        a.sprite((480, 160), celestial_sky_veil(a.canvas, a.textures, theme="dawn", stage=st, entering=True))
    elif not a.landed and a.w < 0.64:
        # High-place cloud-throne cutaway: Golden Seraph Archer dominates the backlit dawn sky!
        wt = (a.w - 0.24) / 0.40
        bg_st = 0 if wt < 0.30 else (1 if wt < 0.65 else 2)
        a.canvas.create_rectangle(0, 0, 960, 321, fill="#1a1014", tags=a.tags)
        a.sprite((480, 160), dawn_horizon_backdrop(a.canvas, a.textures, stage=bg_st))
        rise_y = round(-26.0 * (1.0 - ease(min(1.0, wt / 0.38))))
        s_pos = offset(zenith_seraph, 0, rise_y + round(sin(wt * 8.0) * 3.5))
        a.glow(offset(s_pos, -18, -86), "#f6cc70", 98)
        a.glow(offset(s_pos, -10, -14), "#d89c42", 122)
        a.sprite(s_pos, load_battle_sprite(a.canvas, a.textures, aim_path))
        tip_pt = offset(s_pos, -120, 4)
        a.sprite(tip_pt, white_flare(a.canvas, a.textures, frame % 3, round(24 + 34 * wt), theme="radiance"))
        for i in range(12):
            ang = i * tau / 12.0 - wt * 7.8
            rad = 72.0 * (1.0 - ((wt * 1.45 + i * 0.13) % 1.0))
            mp = offset(tip_pt, cos(ang) * rad, sin(ang) * rad * 0.82)
            a.box(mp, 4 if i % 2 == 0 else 2, 4 if i % 2 == 0 else 2,
                  "#fffff2" if rad < 22 else "#ffd97c")
    elif not a.landed and a.w < 0.82:
        # Cathedral amber blackout -> Seraph snaps open and looses the blazing arrow off the sky!
        dt = ease((a.w - 0.64) / 0.18)
        recoil_x = round(13.0 + 8.0 * dt)
        s_pos = offset(zenith_seraph, recoil_x, -2)
        bow_origin = offset(zenith_seraph, -112, 0)
        off_end = (bow_origin[0] - 320, 314)
        a.canvas.create_rectangle(0, 0, 960, 321, fill="#120b05", tags=a.tags)
        a.glow(offset(s_pos, -30, -86), "#ffe28a", 108)
        a.glow(offset(s_pos, -20, -10), "#c8862e", 122)
        a.sprite(s_pos, load_battle_sprite(a.canvas, a.textures, rel_path))
        arrow_prog = clamp(dt * 1.35)
        arrow_head = between(bow_origin, off_end, arrow_prog)
        arrow_tail = between(bow_origin, off_end, max(0.0, arrow_prog - 0.68))
        a.pixel_streak(arrow_tail, arrow_head, "#ffffff", "#ffe286", "#d08222", dots=18)
        a.pixel_streak(offset(arrow_tail, 0, -2), offset(arrow_head, 0, -2), "#fffdf0", "#ffcf5c", "#a86418", dots=14)
        a.sprite(arrow_head, white_flare(a.canvas, a.textures, frame % 3, 52, theme="radiance"))
    elif not a.landed:
        # Camera whips straight down riding the plunging solar arrow + judgment spear into the enemy!
        dt = (a.w - 0.82) / 0.18
        st = min(2, int(dt * 3.0))
        a.sprite((480, 160), celestial_sky_veil(a.canvas, a.textures, theme="dawn", stage=st, entering=False))
        a.bg.glow(sky_seal, "#ffe494", 122)
        a.bg.sprite(sky_seal, solar_rose_seal(a.canvas, a.textures, frame=frame % 4, locked=True))
        arrow_orig = (foe[0] + 220, 22)
        arrow_head = between(arrow_orig, offset(foe, 0, -6), ease(dt))
        arrow_tail = between(arrow_orig, offset(foe, 0, -6), max(0.0, ease(dt) - 0.65))
        a.pixel_streak(arrow_tail, arrow_head, "#ffffff", "#ffe286", "#d08222", dots=16)
        a.sprite(arrow_head, white_flare(a.canvas, a.textures, frame % 3, 50, theme="radiance"))
        if dt > 0.28:
            lance_y = round(between(sky_seal, foe, 0.30 + 0.22 * dt)[1])
            a.sprite((foe[0], lance_y), judgment_spear_beam(a.canvas, a.textures, frame=frame % 3, stage=0 if dt < 0.65 else 1))
    else:
        # Pure judgment impact — the Golden Seraph stays high above the clouds!
        if a.r < 0.42:
            a.bg.sprite(sky_seal, solar_rose_seal(a.canvas, a.textures, frame=frame % 4, locked=(a.r < 0.14)))
        if a.r < 0.36:
            lance_st = 1 if a.r < 0.14 else 2
            a.sprite((foe[0], int((sky_seal[1] + foe[1]) * 0.5) - 10),
                     judgment_spear_beam(a.canvas, a.textures, frame=frame % 3, stage=lance_st))
        if a.r < 0.64:
            cs = min(3, int((a.r / 0.64) * 4.0))
            a.sprite(offset(foe, 0, -6), radiant_cross_burst(a.canvas, a.textures, stage=cs))
        if a.r < 0.24:
            a.sprite(offset(foe, 0, -6), white_flare(a.canvas, a.textures, frame % 3, 86, theme="radiance"))
        if a.r < 0.86:
            rt = ease(a.r / 0.86)
            a.bg.sprite(offset(foe, 0, 32),
                        plasma_ring(a.canvas, a.textures, frame % 3,
                                    round(68 + 188 * rt), 24, theme="radiance"))
            if a.r > 0.18:
                a.bg.sprite(offset(foe, 0, 30),
                            plasma_ring(a.canvas, a.textures, (frame + 1) % 3,
                                        round(42 + 124 * ease((a.r - 0.18) / 0.68)), 16, theme="gold"))
        a.pixel_burst(offset(foe, 0, -6), a.r, 178, 42, gravity=14, seed=67, palette=gold_pal)
        if a.r >= 0.14:
            dt = (a.r - 0.14) / 0.86
            for si in range(18):
                sx = foe[0] - 40 + (si * 31) % 420 + sin(si * 2.1 + dt * 4.4) * (24 + (si % 4) * 14)
                sy = 34 + ((si * 27) % 130) + dt * 138
                if sy < 294:
                    is_feather = (si % 3 == 0)
                    a.bg.box((sx, sy), 6 if is_feather else 2, 2 if is_feather else 2,
                             "#5c462e" if is_feather else ("#fffff2" if si % 2 == 0 else "#ffd87e"))


def saint_sanctuary_bell(a):
    """Silent ivory-gold chime resonance ripples -> gothic reliquary-glass pavilions (no literal bell!)."""
    frame = int((a.w * 16 + a.r * 14)) % 12
    px_c = sum(p[0] for p in a.targets) / len(a.targets)
    chime_pt = (px_c, 92)

    if not a.landed:
        if a.w < 0.56:
            st = min(2, int((a.w / 0.56) * 3.0))
            a.bg.glow(chime_pt, "#e2b258", 88)
            a.sprite(chime_pt, chime_harmonic_wave(a.canvas, a.textures, stage=st))
        else:
            a.bg.sprite(chime_pt, chime_harmonic_wave(a.canvas, a.textures, stage=3))
            for n, p in enumerate(a.targets):
                a.bg.glow(offset(p, 0, -14), "#c8963c", 66)
                a.sprite(offset(p, 0, -16),
                         reliquary_glass_ward(a.canvas, a.textures, frame=(frame + n) % 3, stage=0))
                a.bg.sprite(offset(p, 0, 32),
                            plasma_ring(a.canvas, a.textures, (frame + n) % 3,
                                        round(42 + 24 * ease((a.w - 0.56) / 0.44)), 13, theme="gold"))
    else:
        st = 1 if a.r < 0.62 else 2
        rise = round(14 * ease((a.r - 0.62) / 0.38)) if a.r >= 0.62 else 0
        if a.r < 0.28:
            a.bg.sprite(chime_pt, chime_harmonic_wave(a.canvas, a.textures, stage=3))
        for n, p in enumerate(a.targets):
            a.bg.glow(offset(p, 0, -14 - rise), "#e0b052", 72 if a.r < 0.62 else 46)
            a.sprite(offset(p, 0, -16 - rise),
                     reliquary_glass_ward(a.canvas, a.textures, frame=(frame + n) % 3, stage=st))
            if a.r < 0.22:
                a.sprite(offset(p, 0, -64), white_flare(a.canvas, a.textures, (frame + n) % 3, 42, theme="gold"))
            if a.r < 0.72:
                a.bg.sprite(offset(p, 0, 32),
                            plasma_ring(a.canvas, a.textures, (frame + n) % 3,
                                        round(58 + 56 * ease(a.r / 0.72)), 16, theme="gold"))
            if a.r >= 0.42:
                dt = (a.r - 0.42) / 0.58
                for i in range(6):
                    sx = p[0] + sin(i * 1.9 + dt * 4.5 + n) * 32
                    sy = p[1] - 48 - dt * 52 + (i % 3) * 18
                    a.box((sx, sy), 4 if i % 2 == 0 else 2, 4 if i % 2 == 0 else 2,
                          "#fffff0" if i % 3 == 0 else "#ffda78")


def saint_last_light(a):
    """Ember-rose twilight horizon -> descending dawn-threads & ascending golden revival halos."""
    frame = int((a.w * 16 + a.r * 14)) % 12
    rose_pal = ("#9c4e42", "#e89874", "#ffdaa0", "#fffcf0")

    if not a.landed:
        eh_st = 0 if a.w < 0.34 else (1 if a.w < 0.70 else 2)
        a.bg.sprite((480, 160), ember_twilight_horizon(a.canvas, a.textures, stage=eh_st))
        if a.w > 0.38:
            t_in = ease((a.w - 0.38) / 0.62)
            for n, p in enumerate(a.targets):
                sky_top = (p[0], 34)
                a.pixel_streak(sky_top, between(sky_top, offset(p, 0, 8), t_in),
                               "#fffcf0", "#ffd694", "#c86c5a", dots=10)
        for i in range(12):
            sx = 120 + (i * 67) % 720 + sin(a.w * 5.0 + i) * 14
            sy = 294 - ((a.w * 120 + i * 23) % 140)
            a.bg.box((sx, sy), 4 if i % 3 == 0 else 2, 4 if i % 3 == 0 else 2,
                     rose_pal[3 if i % 4 == 0 else 1])
    else:
        eh_st = 2 if a.r < 0.50 else 3
        if a.r < 0.88:
            a.bg.sprite((480, 160), ember_twilight_horizon(a.canvas, a.textures, stage=eh_st))
        th_st = 0 if a.r < 0.24 else (1 if a.r < 0.66 else 2)
        for n, p in enumerate(a.targets):
            if a.r < 0.86:
                a.bg.glow(offset(p, 0, -18), "#e6a468", 68)
                a.sprite(offset(p, 0, -24),
                         dawn_thread_halo(a.canvas, a.textures, frame=(frame + n) % 3, stage=th_st))
            if a.r < 0.26:
                a.sprite(offset(p, 0, -16), white_flare(a.canvas, a.textures, (frame + n) % 3, 58, theme="radiance"))
            if a.r < 0.80:
                a.bg.sprite(offset(p, 0, 32),
                            plasma_ring(a.canvas, a.textures, (frame + n) % 3,
                                        round(48 + 78 * ease(a.r / 0.80)), 16, theme="gold"))
            for i in range(6):
                rise = clamp(a.r * 1.3 - i * 0.10)
                if 0 < rise < 1:
                    mx = p[0] + sin(rise * 4.2 + i * 2.1 + n) * 26
                    my = p[1] + 24 - rise * 102
                    a.box((mx, my), 4 if i % 2 == 0 else 2, 4 if i % 2 == 0 else 2,
                          rose_pal[3 if rise > 0.5 else 2])


# ── Unbound custom Bayer-dithered steel, stone & hearth-wind Crescendos ──

def _unbound_dash_caster(home, targets, windup, release, landed):
    if not targets:
        return home
    foe = targets[0]
    spot = offset(foe, 58, 6)
    if not landed:
        if windup < 0.36:
            return offset(home, round(12 * ease(windup / 0.36)), 0)
        return between(offset(home, 12, 0), spot, ease((windup - 0.36) / 0.64))
    if release < 0.54:
        return spot
    return between(spot, home, ease((release - 0.54) / 0.46))


def _quarry_leap_caster(home, targets, windup, release, landed):
    if not targets:
        return home
    foe_cx = sum(p[0] for p in targets) / len(targets)
    spot = (min(560, foe_cx + 128), home[1] - 4)
    if not landed:
        t = ease(max(0.0, (windup - 0.24) / 0.76))
        arc_y = -46.0 * sin(pi * t)
        p = between(home, spot, t)
        return (p[0], p[1] + arc_y)
    if release < 0.54:
        return spot
    return between(spot, home, ease((release - 0.54) / 0.46))


def unbound_rising_edge(a):
    """Low flint dash -> forged-steel crescent uppercut arc -> metallic spark fountain."""
    foe = a.targets[0]
    frame = int((a.w * 18 + a.r * 14)) % 12
    steel_pal = ("#2a4464", "#6ca6dc", "#d0ecff", "#ffffff")

    if not a.landed:
        if a.w < 0.44:
            # Windup flint glint + coiled ground dust behind caster
            a.bg.glow(a.caster, "#4676a8", 44)
            if a.w > 0.16:
                a.sprite(offset(a.caster, -14, -10), white_flare(a.canvas, a.textures, frame % 3, 34, theme="star"))
            for i in range(4):
                a.bg.box(offset(a.caster, 14 + i * 10 + a.w * 20, 26 - (i % 2) * 4), 4, 2, "#b8cee4")
        else:
            dt = ease((a.w - 0.44) / 0.56)
            a.pixel_streak(offset(a.caster_home, 0, 8), a.caster, "#eaf8ff", "#76b0e4", "#263f62", dots=10)
            arc_st = 0 if dt < 0.62 else 1
            a.sprite(offset(foe, 14, -8), rising_steel_arc(a.canvas, a.textures, frame=frame % 2, stage=arc_st))
            if dt > 0.65:
                a.bg.sprite(offset(foe, 8, 32),
                            shockwave_dust(a.canvas, a.textures, frame % 3, 88, 22, theme="star"))
    else:
        if a.r < 0.54:
            st = 2 if a.r < 0.28 else 3
            a.sprite(offset(foe, 14, -14 - round(10 * a.r)),
                     rising_steel_arc(a.canvas, a.textures, frame=frame % 2, stage=st))
        if a.r < 0.24:
            a.sprite(offset(foe, 0, -6), white_flare(a.canvas, a.textures, frame % 3, 72, theme="star"))
        if a.r < 0.72:
            a.bg.sprite(offset(foe, 0, 32),
                        shockwave_dust(a.canvas, a.textures, frame % 3,
                                       round(94 + 108 * ease(a.r / 0.72)), 26, theme="star"))
        a.pixel_burst(offset(foe, -4, -10), a.r, 168, 38, gravity=18, seed=71, palette=steel_pal)


def _rot_pt(vec, deg):
    r = deg * (pi / 180.0)
    ca, sa = cos(r), sin(r)
    return (ca * vec[0] - sa * vec[1], sa * vec[0] + ca * vec[1])


def _draw_craggy_rock(layer, center, rad, seed, col_fill, col_hi, col_line):
    """Angular faceted pixel-rock shard with a lit top plane (replaces flat squares)."""
    pts = []
    for k in range(6):
        ang = k * (tau / 6.0) + (seed * 0.37)
        jitter = 0.72 + 0.38 * (((seed * 13 + k * 7) % 11) / 10.0)
        pts.append((round(center[0] + cos(ang) * rad * jitter),
                    round(center[1] + sin(ang) * rad * jitter * 0.85)))
    flat = [v for p in pts for v in p]
    layer.canvas.create_polygon(*flat, fill=col_fill, outline=col_line, width=2, tags=layer.tags)
    hi = [pts[0], pts[1], pts[2], (round(center[0]), round(center[1]))]
    layer.canvas.create_polygon(*[v for p in hi for v in p], fill=col_hi, outline="", width=0, tags=layer.tags)


def _draw_nature_roots(layer, foot_x, floor_y, prog, pulse):
    """Thick tapered bark-and-gold ancient roots erupting outside the Titan's stance around his knees."""
    col_vein = "#fff068" if pulse > 0.6 else "#e0c238"
    col_moss = "#88b836" if pulse > 0.6 else "#4c6e26"
    t = ease(prog)
    for side in (-1, 1):
        for off_x, h_mul, w_base in ((62, 1.0, 12), (42, 0.72, 8)):
            bx = foot_x + side * off_x
            h = h_mul * 78.0 * t
            # Curved tapered polygon root (wide gnarly base -> sharp curling tip)
            pts = [
                bx - side * w_base, floor_y + 4,
                bx - side * (w_base * 0.9 + 10), floor_y - h * 0.36,
                bx - side * (w_base * 0.5 + 22), floor_y - h * 0.72,
                bx - side * 8, floor_y - h,
                bx - side * 4, floor_y - h * 0.68,
                bx + side * 6, floor_y - h * 0.32,
                bx + side * w_base * 0.45, floor_y + 4,
            ]
            layer.canvas.create_polygon(*pts, fill="#1f2b16", outline="#0e140a", width=2, tags=layer.tags)
            # Lit golden-amber inner vein & lime moss sprout accents
            vein = [
                bx - side * 2, floor_y + 2,
                bx - side * 12, floor_y - h * 0.38,
                bx - side * 16, floor_y - h * 0.70,
                bx - side * 8, floor_y - h * 0.94,
            ]
            layer.canvas.create_line(*vein, fill=col_vein, width=2, tags=layer.tags)
            if t > 0.45:
                layer.box((bx - side * 18, floor_y - h * 0.54), 6, 4, col_moss)


def _golem_leg_floor_drop(hip_pos, pose):
    """Exact FK lowest sole Y offset from hip_pos so feet never sink or float."""
    t_ang = pose["torso"]
    tc = offset(hip_pos, *_rot_pt((0, -50), t_ang))
    lowest = hip_pos[1] + 90.0
    for h_off, th_k, sh_k in (((-24, 52), "th_f", "sh_f"), ((14, 54), "th_n", "sh_n")):
        hj = offset(tc, *_rot_pt(h_off, t_ang))
        th_c = offset(hj, *_rot_pt((-8, 22), pose[th_k]))
        kn_j = offset(th_c, *_rot_pt((-8, 22), pose[th_k]))
        sh_c = offset(kn_j, *_rot_pt((1, 26), pose[sh_k]))
        foot = offset(sh_c, *_rot_pt((-1, 36), pose[sh_k]))
        if foot[1] > lowest:
            lowest = foot[1]
    return lowest - hip_pos[1]


def _draw_golem_rig(a, layer, hip_pos, pose, glows, fade=1.0, dark_mul=1.0,
                    punch_scale=1.0, silhouette=None, show_eyes=False,
                    show_smoke=False, frame=0):
    """Draw the articulated 5-piece Mossy Granite Titan via exact FK (100% consistent size!)."""
    torso_p = _CRESCENDO_ASSETS / "golem-torso.png"
    uarm_p = _CRESCENDO_ASSETS / "golem-upper-arm.png"
    farm_p = _CRESCENDO_ASSETS / "golem-forearm.png"
    thigh_p = _CRESCENDO_ASSETS / "golem-thigh.png"
    shin_p = _CRESCENDO_ASSETS / "golem-shin.png"

    t_ang = pose["torso"]
    tc = offset(hip_pos, *_rot_pt((0, -50), t_ang))
    hip_f = offset(tc, *_rot_pt((-24, 52), t_ang))
    hip_n = offset(tc, *_rot_pt((14, 54), t_ang))
    sh_f = offset(tc, *_rot_pt((-42, -20), t_ang))
    sh_n = offset(tc, *_rot_pt((38, -16), t_ang))
    core_pt = offset(tc, *_rot_pt((-18, -12), t_ang))
    eyes_pt = offset(tc, *_rot_pt((-8, -56), t_ang))

    def _draw_leg(hip_j, th_ang, sh_ang, g_th, g_sh, d_val):
        th_c = offset(hip_j, *_rot_pt((-8, 22), th_ang))
        kn_j = offset(th_c, *_rot_pt((-8, 22), th_ang))
        sh_c = offset(kn_j, *_rot_pt((1, 26), sh_ang))
        layer.sprite(th_c, rig_part_sprite(a.canvas, a.textures, thigh_p, th_ang, g_th, d_val,
                                           fade=fade, silhouette=silhouette))
        layer.sprite(sh_c, rig_part_sprite(a.canvas, a.textures, shin_p, sh_ang, g_sh, d_val,
                                           fade=fade, silhouette=silhouette))
        return offset(sh_c, *_rot_pt((-1, 36), sh_ang))

    def _draw_arm(sh_j, ua_ang, fa_ang, g_ua, g_fa, d_val, fa_scale=1.0):
        ua_c = offset(sh_j, *_rot_pt((-12, 20), ua_ang))
        el_j = offset(ua_c, *_rot_pt((-10, 24), ua_ang))
        # Keep moss on top when forearm cocks back behind shoulder (flip_x instead of upside-down 160°!)
        flip_fa = abs(fa_ang) > 95
        eff_fa = (fa_ang - 180.0) if flip_fa else fa_ang
        fa_vec = (34 * fa_scale, -1) if flip_fa else (-34 * fa_scale, -1)
        fist_vec = (36 * fa_scale, -1) if flip_fa else (-36 * fa_scale, -1)
        fa_c = offset(el_j, *_rot_pt(fa_vec, eff_fa))
        layer.sprite(ua_c, rig_part_sprite(a.canvas, a.textures, uarm_p, ua_ang, g_ua, d_val,
                                           fade=fade, silhouette=silhouette))
        layer.sprite(fa_c, rig_part_sprite(a.canvas, a.textures, farm_p, eff_fa, g_fa, d_val,
                                           flip_x=flip_fa, fade=fade, scale_mul=fa_scale, silhouette=silhouette))
        return offset(fa_c, *_rot_pt(fist_vec, eff_fa))

    if show_smoke:
        layer.sprite(offset(sh_f, 44, -46), golem_shoulder_smoke(a.canvas, a.textures, frame=(frame + 2) % 4))
        layer.sprite(offset(sh_n, 72, -44), golem_shoulder_smoke(a.canvas, a.textures, frame=frame % 4))

    # Strict 2.5D painter z-order: far leg -> far arm -> near leg -> torso/head -> near punching arm!
    _draw_leg(hip_f, pose["th_f"], pose["sh_f"], glows["leg_f"], glows["leg_f"], 0.70 * dark_mul)
    _draw_arm(sh_f, pose["ua_f"], pose["fa_f"], glows["ua_f"], glows["fa_f"], 0.70 * dark_mul)
    _draw_leg(hip_n, pose["th_n"], pose["sh_n"], glows["leg_n"], glows["leg_n"], 1.0 * dark_mul)
    layer.sprite(tc, rig_part_sprite(a.canvas, a.textures, torso_p, t_ang, glows["torso"], 1.0 * dark_mul,
                                     fade=fade, silhouette=silhouette))
    if show_eyes:
        layer.sprite(eyes_pt, golem_eyes_overlay(a.canvas, a.textures, glow=1.0))
    fist_n = _draw_arm(sh_n, pose["ua_n"], pose["fa_n"], glows["ua_n"], glows["fa_n"], 1.0 * dark_mul,
                       fa_scale=punch_scale)
    return {"core": core_pt, "eyes": eyes_pt, "sh_n": sh_n, "fist_n": fist_n}


def _lerp_pose(p0, p1, t):
    return {k: p0[k] + (p1[k] - p0[k]) * t for k in p0}


def _quarry_titan_camera(windup, release, landed):
    if not landed:
        if 0.04 <= windup < 0.22:
            trem = 5.0 if int(windup * 52) % 2 == 0 else -5.0
            return (trem, round(7.0 * ease(windup / 0.22)))
        if 0.48 <= windup < 0.76:
            # 2 massive booming bounds with footfall shock-drop!
            bt = (windup - 0.48) / 0.28
            step_j = abs(sin(bt * pi * 2.0))
            return (round(-12.0 * ease(bt)), round(7.0 * (1.0 - step_j)))
        if 0.76 <= windup < 0.90:
            # Dead-still dramatic blackout hold (tension!)
            return (-12.0, -3.0)
        if windup >= 0.90:
            t = ease((windup - 0.90) / 0.10)
            return (round(-12.0 + 30.0 * t), round(-4.0 * t))
        return (0.0, round(4.0 * ease((windup - 0.22) / 0.26)))
    if release < 0.09:
        # 6f Street-Fighter hitstop violent micro-shake!
        sx = 12.0 if int(release * 160) % 2 == 0 else -12.0
        sy = -10.0 if int(release * 120) % 2 == 0 else 8.0
        return (sx, sy)
    if release < 0.34:
        rt = (release - 0.09) / 0.25
        return (round(18.0 * (1.0 - rt)), round(-9.0 * (1.0 - rt)))
    return (0.0, 0.0)


def unbound_quarry_break(a):
    """AAA Mossy Granite Titan: rim-grip breach -> vein pulse & roots -> 2 bounds -> blackout haymaker -> quake!"""
    frame = int((a.w * 30 + a.r * 22)) % 24
    foe_cx = sum(p[0] for p in a.targets) / len(a.targets)
    floor_y = max(p[1] for p in a.targets) + 28
    pit_pt = (min(568, foe_cx + 252), floor_y - 2)
    spawn_x = pit_pt[0]
    lunge_x = min(476, foe_cx + 168)
    nat_pal = ("#fffce0", "#ffea68", "#c8e048", "#3a4d22")
    rock_pal = ("#2e1e14", "#9e7c58", "#e8b458", "#fff4cf")

    def _draw_golem_ground_mask(cx, y_top):
        """Curved quarry-earth lower-crater apron blending seamlessly into the floor (zero box corners!)."""
        pts = [
            cx - 94, y_top - 4,
            cx - 72, y_top + 18,
            cx - 32, y_top + 32,
            cx + 32, y_top + 32,
            cx + 72, y_top + 18,
            cx + 94, y_top - 4,
            cx + 84, 308,
            cx - 84, 308,
        ]
        a.canvas.create_polygon(*pts, fill="#2e2621", outline="", width=0, tags=a.tags)

    # Reusable key poses (exact same 5 rig sprites — zero size drift!)
    POSE_GRIP   = {"torso": 20, "th_f": 24, "sh_f": -10, "th_n": 18, "sh_n": -8,
                   "ua_f": 92, "fa_f": 36, "ua_n": -98, "fa_n": 120}
    POSE_BREACH = {"torso": 10, "th_f": 28, "sh_f": -16, "th_n": 18, "sh_n": -10,
                   "ua_f": 104, "fa_f": 24, "ua_n": -112, "fa_n": 132}
    POSE_GUARD  = {"torso": -8, "th_f": 20, "sh_f": -4, "th_n": -22, "sh_n": 6,
                   "ua_f": 22, "fa_f": -24, "ua_n": -32, "fa_n": 24}
    POSE_COIL   = {"torso": 16, "th_f": 28, "sh_f": 4, "th_n": -26, "sh_n": 12,
                   "ua_f": 42, "fa_f": -16, "ua_n": -64, "fa_n": 158}
    POSE_BOUND  = {"torso": -22, "th_f": 46, "sh_f": -18, "th_n": -38, "sh_n": -26,
                   "ua_f": 18, "fa_f": -68, "ua_n": -72, "fa_n": 146}
    POSE_MID    = {"torso": -22, "th_f": 38, "sh_f": -14, "th_n": -34, "sh_n": 6,
                   "ua_f": -28, "fa_f": 28, "ua_n": -16, "fa_n": 18}
    POSE_PUNCH  = {"torso": -34, "th_f": 48, "sh_f": -26, "th_n": -42, "sh_n": -18,
                   "ua_f": -58, "fa_f": 112, "ua_n": 20, "fa_n": -16}
    zero_glow = {"torso": 0.0, "ua_f": 0.0, "fa_f": 0.0, "ua_n": 0.0, "fa_n": 0.0, "leg_f": 0.0, "leg_n": 0.0}

    def _stand_hip(x, pose, dy=0):
        return (round(x), round(floor_y - _golem_leg_floor_drop((0, 0), pose) + dy))

    def _shadow_at(cx, rx):
        a.bg.canvas.create_oval(cx - rx, floor_y - 10, cx + rx, floor_y + 10,
                                fill="#140f0a", outline="", tags=a.bg.tags)

    # Act 1 (w=0.00..0.22): CRATER-RIM HAND-GRIP -> HEAVE UP OUT OF THE EARTH (foreground above enemies!)
    if not a.landed and a.w < 0.22:
        a.bg.sprite((480, 160), quarry_ash_backdrop(a.canvas, a.textures, frame=frame % 3, stage=0))
        pit_st = 0 if a.w < 0.07 else 1
        a.bg.sprite(pit_pt, breach_crater_pit(a.canvas, a.textures, stage=pit_st))
        if a.w >= 0.03:
            bt = ease((a.w - 0.03) / 0.19)
            pl_st = min(3, int(bt * 4.0))
            a.bg.sprite(offset(pit_pt, 0, -52),
                        stone_debris_plume(a.canvas, a.textures, frame=frame % 2, stage=pl_st))
            if bt < 0.28:
                gt = ease(bt / 0.28)
                pose = POSE_GRIP
                hip_p = (spawn_x, round(floor_y - 108 + 150.0 - 44.0 * gt))
            elif bt < 0.72:
                ut = ease((bt - 0.28) / 0.44)
                pose = _lerp_pose(POSE_BREACH, POSE_GUARD, ut * 0.55)
                hip_p = (spawn_x, round(floor_y - 108 + 106.0 * (1.0 - ut) - 20.0 * sin(pi * ut)))
            else:
                st_t = ease((bt - 0.72) / 0.28)
                pose = _lerp_pose(POSE_BREACH, POSE_GUARD, 0.55 + 0.45 * st_t)
                hip_p = _stand_hip(spawn_x, pose, dy=round(16.0 * sin(pi * st_t)))
                _shadow_at(spawn_x, round(58 + 20 * st_t))
                a.bg.sprite(offset(pit_pt, -8, 4),
                            shockwave_dust(a.canvas, a.textures, frame % 3, round(86 + 58 * st_t), 22, theme="radiance"))
            glows = dict(zero_glow, torso=0.45 if bt > 0.5 else 0.0)
            _draw_golem_rig(a, a, hip_p, pose, glows, show_smoke=(bt >= 0.42), frame=frame)
        # Crumbling crater rim stays IN FRONT of the emerging Titan on foreground layer!
        if a.w < 0.19:
            _draw_golem_ground_mask(pit_pt[0], floor_y + 12)
            a.sprite(pit_pt, breach_crater_lip(a.canvas, a.textures, stage=pit_st))
        for i in range(6):
            bx = pit_pt[0] - 88 + i * 34 + sin(a.w * 24.0 + i) * 14
            by = pit_pt[1] - 20 - ((a.w * 340 + i * 31) % 88)
            _draw_craggy_rock(a, (bx, by), 7 if i % 2 == 0 else 5, i + 2, "#58483a", "#9c8668", "#1a1410")

    # Act 2 (w=0.22..0.48): FOCUSED 1-SEGMENT-AT-A-TIME VEIN PULSE + GLOWING ROOTS + RUNE RING!
    elif not a.landed and a.w < 0.48:
        ct = (a.w - 0.22) / 0.26
        a.bg.sprite((480, 160), quarry_ash_backdrop(a.canvas, a.textures, frame=frame % 3, stage=0))
        a.bg.sprite(pit_pt, breach_crater_pit(a.canvas, a.textures, stage=3))
        pose = _lerp_pose(POSE_GUARD, POSE_COIL, ease(ct))
        bob = round(sin(ct * pi * 4.0) * 3.0)
        hip_p = _stand_hip(spawn_x + 12 * ease(ct), pose, dy=bob)
        _shadow_at(hip_p[0], 78)
        # Focused 1-segment pulse: torso (0..0.34) -> upper arm (0.34..0.66) -> forearm/fist overdrive (0.66..1.0)!
        if ct < 0.34:
            glows = dict(zero_glow, torso=1.0)
        elif ct < 0.66:
            glows = dict(zero_glow, torso=0.45, ua_n=1.0)
        else:
            glows = dict(zero_glow, torso=0.45, ua_n=0.45, fa_n=1.0)
        _draw_nature_roots(a.bg, hip_p[0], floor_y, min(1.0, ct * 1.35), 1.0 if ct > 0.66 else 0.3)
        a.bg.sprite(offset(pit_pt, -8, 4),
                    shockwave_dust(a.canvas, a.textures, frame % 3, round(92 + 46 * ease(ct)), 22, theme="radiance"))
        anchors = _draw_golem_rig(a, a, hip_p, pose, glows, show_smoke=True, frame=frame)
        if ct < 0.34:
            a.bg.glow(anchors["core"], "#ffd838", 88)
        elif ct < 0.66:
            a.bg.glow(anchors["sh_n"], "#ffe858", 74)
        else:
            ring_st = 0 if ct < 0.78 else (1 if ct < 0.90 else 2)
            a.bg.glow(anchors["fist_n"], "#fff064", round(74 + 44 * ct))
            a.sprite(anchors["fist_n"], earth_rune_ring(a.canvas, a.textures, frame=frame % 4, stage=ring_st))
            a.sprite(anchors["fist_n"], white_flare(a.canvas, a.textures, frame % 3, round(32 + 26 * ct), theme="gold"))
        # Levitating craggy boulders trembling upward around the Titan
        for i in range(6):
            ang = i * tau / 6.0 + a.w * 4.5
            bx = hip_p[0] + cos(ang) * 96.0
            by = floor_y - 26 - ease(ct) * (24 + (i % 3) * 24) + sin(a.w * 12.0 + i) * 5
            _draw_craggy_rock(a, (bx, by), 6 if i % 2 == 0 else 4, i + 9, "#4a3b2e", "#d4b448", "#18120c")

    # Act 3 (w=0.48..0.76): 2 MASSIVE BOOMING BOUNDS with amber silhouettes & diagonal speed lines!
    elif not a.landed and a.w < 0.76:
        st_t = (a.w - 0.48) / 0.28
        a.bg.sprite((480, 160), quarry_ash_backdrop(a.canvas, a.textures, frame=frame % 3, stage=0))
        a.bg.sprite(pit_pt, breach_crater_pit(a.canvas, a.textures, stage=3))
        # Diagonal impact speed-lines streaking past behind the Titan
        for i in range(7):
            sy = 34 + i * 38
            sx = ((i * 157 + frame * 54) % 960)
            a.bg.canvas.create_line(sx, sy, sx + 128, sy - 10, fill="#6e5a34", width=2, tags=a.bg.tags)
        run_x = round((spawn_x + 12) + (lunge_x + 42 - (spawn_x + 12)) * st_t)
        bound_idx = st_t * 2.0
        b_phase = bound_idx % 1.0
        arc_h = 44.0 * sin(pi * b_phase)
        squash = 14.0 if b_phase < 0.14 else 0.0
        pose = _lerp_pose(POSE_COIL, POSE_BOUND, sin(pi * b_phase))
        hip_p = _stand_hip(run_x, pose, dy=round(-arc_h + squash))
        _shadow_at(run_x, round(max(42, 82 - arc_h * 0.7)))
        glows = {"torso": 0.45, "ua_f": 0.0, "fa_f": 0.0, "ua_n": 0.45, "fa_n": 1.0, "leg_f": 0.0, "leg_n": 0.0}
        # Solid flat burnt-orange & gold silhouette afterimages trailing behind the giant leap!
        _draw_golem_rig(a, a, offset(hip_p, 72, 10), pose, zero_glow, fade=0.34,
                        silhouette=(214, 118, 28))
        _draw_golem_rig(a, a, offset(hip_p, 36, 5), pose, zero_glow, fade=0.34,
                        silhouette=(255, 208, 48))
        anchors = _draw_golem_rig(a, a, hip_p, pose, glows, show_smoke=True, frame=frame)
        a.sprite(anchors["fist_n"], earth_rune_ring(a.canvas, a.textures, frame=frame % 4, stage=1))
        a.bg.glow(anchors["fist_n"], "#ffea58", 84)
        a.bg.sprite((run_x + 42, floor_y + 2),
                    shockwave_dust(a.canvas, a.textures, frame % 3, round(82 + 44 * (1.0 - abs(sin(pi * b_phase)))), 20, theme="radiance"))

    # Act 4 (w=0.76..1.00): TRUE OPAQUE BLACKOUT HOLD -> 2f SMEAR ARC -> 1.38x HAYMAKER!
    elif not a.landed:
        lt = (a.w - 0.76) / 0.24
        if lt < 0.58:
            # 100% opaque pitch-black void with warm rim-backlight so colossal silhouette pops!
            a.bg.canvas.create_rectangle(0, 0, 960, 321, fill="#070503", tags=a.bg.tags)
            ht = ease(lt / 0.58)
            hip_p = _stand_hip(lunge_x + 42 - 12 * ht, POSE_COIL, dy=6)
            a.bg.glow(offset(hip_p, -10, -48), "#5a3c16", 148)
            anchors = _draw_golem_rig(a, a, hip_p, POSE_COIL, zero_glow,
                                      silhouette=(38, 28, 22), show_eyes=True)
            a.bg.glow(anchors["core"], "#ff9824", 54)
            a.bg.glow(anchors["eyes"], "#ffd448", 38)
            a.bg.glow(anchors["fist_n"], "#fff064", round(92 + 34 * ht))
            a.sprite(anchors["fist_n"], earth_rune_ring(a.canvas, a.textures, frame=frame % 4, stage=2))
            a.sprite(anchors["fist_n"], white_flare(a.canvas, a.textures, frame % 3, round(46 + 26 * ht), theme="gold"))
        elif lt < 0.75:
            # 2-frame curved horizontal-downward haymaker smear wedge slicing into the fist!
            a.bg.canvas.create_rectangle(0, 0, 960, 321, fill="#070503", tags=a.bg.tags)
            mt = ease((lt - 0.58) / 0.17)
            pose = _lerp_pose(POSE_COIL, POSE_MID, mt)
            hip_p = _stand_hip(lunge_x + 30 - 18 * mt, pose, dy=8)
            _draw_golem_rig(a, a, offset(hip_p, 26, 0), POSE_COIL, zero_glow, fade=0.34,
                            silhouette=(214, 118, 28))
            anchors = _draw_golem_rig(a, a, hip_p, pose,
                                      dict(zero_glow, torso=0.45, ua_n=1.0, fa_n=1.0),
                                      punch_scale=1.18)
            a.sprite(offset(anchors["fist_n"], 48, -14), punch_smear_arc(a.canvas, a.textures, frame=frame % 2))
            a.sprite(anchors["fist_n"], white_flare(a.canvas, a.textures, frame % 3, 68, theme="radiance"))
        else:
            # Full 1.38x enlarged horizontal haymaker smash jutting far ahead of chest!
            pt = ease((lt - 0.75) / 0.25)
            a.bg.canvas.create_rectangle(0, 0, 960, 321, fill="#1a1208", tags=a.bg.tags)
            pose = _lerp_pose(POSE_MID, POSE_PUNCH, pt)
            hip_p = _stand_hip(lunge_x + 12 - 12 * pt, pose, dy=18)
            anchors = _draw_golem_rig(a, a, hip_p, pose,
                                      dict(zero_glow, torso=1.0, ua_n=1.0, fa_n=1.0),
                                      punch_scale=1.38, show_smoke=True, frame=frame)
            a.sprite((anchors["fist_n"][0] - 53, anchors["fist_n"][1] - 6),
                     nature_punch_burst(a.canvas, a.textures, frame=frame % 3, stage=0))

    # Act 5 (landed): 6f 3RD-STRIKE HITSTOP -> OPAQUE BOULDER/SMOKE BLAST -> WIDE TRENCH -> SINKHOLE EXIT!
    else:
        if a.r < 0.09:
            # Frozen peak impact hitstop frame with 3rd Strike black/white/gold starburst!
            a.bg.canvas.create_rectangle(0, 0, 960, 321, fill="#0e0a06", tags=a.bg.tags)
            hip_p = _stand_hip(lunge_x, POSE_PUNCH, dy=18)
            anchors = _draw_golem_rig(a, a, hip_p, POSE_PUNCH,
                                      dict(zero_glow, torso=1.0, ua_n=1.0, fa_n=1.0),
                                      punch_scale=1.38)
            fist_pt = anchors["fist_n"]
            a.sprite((fist_pt[0] - 53, fist_pt[1] - 6),
                     nature_punch_burst(a.canvas, a.textures, frame=0, stage=0))
            a.sprite(fist_pt, white_flare(a.canvas, a.textures, 0, 96, theme="radiance"))
        else:
            bt = (a.r - 0.09) / 0.91
            if a.r < 0.88:
                a.bg.sprite((480, 160), quarry_ash_backdrop(a.canvas, a.textures, frame=frame % 3,
                                                            stage=1 if a.r < 0.42 else 2))
                a.bg.sprite(pit_pt, breach_crater_pit(a.canvas, a.textures, stage=3))
            recoil = round(22.0 * ease(min(1.0, bt / 0.28)))
            sink_y = 0
            show_sink_lip = False
            sink_pit_x = lunge_x + 48
            if a.r >= 0.66:
                sink_t = ease((a.r - 0.70) / 0.30) if a.r >= 0.70 else 0.0
                sink_y = round(112.0 * sink_t)
                show_sink_lip = True
            hip_p = _stand_hip(lunge_x + recoil, POSE_PUNCH, dy=18 + sink_y)
            if not show_sink_lip:
                _shadow_at(hip_p[0], 82)
            else:
                a.bg.sprite((sink_pit_x, floor_y - 2), breach_crater_pit(a.canvas, a.textures, stage=0 if a.r < 0.70 else 2))
            g_lvl = 1.0 if a.r < 0.26 else (0.45 if a.r < 0.56 else 0.0)
            glows = dict(zero_glow, torso=g_lvl, ua_n=g_lvl, fa_n=g_lvl)
            fade = 1.0 if a.r < 0.78 else (0.64 if a.r < 0.90 else 0.34)
            ps = 1.38 if a.r < 0.20 else 1.0
            anchors = _draw_golem_rig(a, a, hip_p, POSE_PUNCH, glows, fade=fade,
                                      punch_scale=ps, show_smoke=(a.r < 0.72), frame=frame)
            if show_sink_lip:
                _draw_golem_ground_mask(sink_pit_x, floor_y + 12)
                a.sprite((sink_pit_x, floor_y - 2), breach_crater_lip(a.canvas, a.textures, stage=0 if a.r < 0.70 else 1))
            fist_pt = anchors["fist_n"]
            if a.r < 0.72:
                nb_st = min(4, 1 + int(((a.r - 0.09) / 0.63) * 4.0))
                a.sprite((fist_pt[0] - 53, fist_pt[1] - 6),
                         nature_punch_burst(a.canvas, a.textures, frame=frame % 3, stage=nb_st))
            qf_st = 0 if a.r < 0.22 else (1 if a.r < 0.50 else (2 if a.r < 0.78 else 3))
            if a.r < 0.92:
                a.bg.sprite((foe_cx - 24, floor_y - 7), quarry_fault_floor(a.canvas, a.textures, stage=qf_st))
            if a.r < 0.70:
                pl_st = min(3, int(((a.r - 0.09) / 0.61) * 4.0))
                a.sprite((max(132, foe_cx - 108), floor_y - 74),
                         stone_debris_plume(a.canvas, a.textures, frame=frame % 2, stage=pl_st))
            if a.r < 0.80:
                a.bg.sprite((foe_cx - 18, floor_y + 2),
                            shockwave_dust(a.canvas, a.textures, frame % 3,
                                           round(118 + 186 * ease(bt / 0.78)), 30, theme="radiance"))
            for n, foe in enumerate(a.targets):
                a.pixel_burst(offset(foe, -24, 6), a.r, 184, 30, gravity=24, seed=83 + n * 11, palette=nat_pal)
                a.pixel_burst(offset(foe, -18, 10), a.r, 152, 20, gravity=34, seed=41 + n * 7, palette=rock_pal)


def unbound_second_wind(a):
    """Forest-slate dusk clears with sweeping sea-jade wind ribbons & ascending breath spirals."""
    frame = int((a.w * 16 + a.r * 14)) % 12
    jade_pal = ("#1a5244", "#4eb88e", "#a4f4c8", "#f4fff6")

    if not a.landed:
        hw_st = 0 if a.w < 0.48 else 1
        a.bg.sprite((480, 160), hearth_wind_ribbons(a.canvas, a.textures, frame=frame % 3, stage=hw_st))
        for i in range(8):
            sx = 880 - ((a.w * 420 + i * 74) % 440)
            sy = 148 + (i % 4) * 32 + sin(a.w * 8.0 + i) * 6
            a.bg.box((sx, sy), 6 if i % 2 == 0 else 4, 2, jade_pal[2 if i % 3 else 3])
    else:
        hw_st = 2 if a.r < 0.50 else 3
        if a.r < 0.88:
            a.bg.sprite((480, 160), hearth_wind_ribbons(a.canvas, a.textures, frame=frame % 3, stage=hw_st))
        sp_st = 0 if a.r < 0.24 else (1 if a.r < 0.66 else 2)
        for n, p in enumerate(a.targets):
            if a.r < 0.86:
                a.bg.glow(offset(p, 0, -10), "#3fa47e", 56)
                a.sprite(offset(p, 0, -10),
                         wind_breath_spiral(a.canvas, a.textures, frame=(frame + n) % 3, stage=sp_st))
            if a.r < 0.20:
                a.sprite(offset(p, 0, -14), white_flare(a.canvas, a.textures, (frame + n) % 3, 40, theme="tide"))
            if a.r < 0.78:
                a.bg.sprite(offset(p, 0, 32),
                            plasma_ring(a.canvas, a.textures, (frame + n) % 3,
                                        round(42 + 66 * ease(a.r / 0.78)), 14, theme="tide"))
            for i in range(5):
                rise = clamp(a.r * 1.35 - i * 0.11)
                if 0 < rise < 1:
                    mx = p[0] + sin(rise * 5.0 + i * 1.8 + n) * 24
                    my = p[1] + 22 - rise * 84
                    a.box((mx, my), 4 if i % 2 == 0 else 2, 2, jade_pal[3 if rise > 0.5 else 2])


def unbound_steady_line(a):
    """Taut hammered-brass phalanx floor line & grounded iron shield-chevrons locking the party."""
    frame = int((a.w * 16 + a.r * 14)) % 12
    px_c = sum(p[0] for p in a.targets) / len(a.targets)
    py_c = max(p[1] for p in a.targets) + 28
    brass_pal = ("#6b4d2a", "#c8964e", "#f4d288", "#fff8dc")

    if not a.landed:
        ba_st = 0 if a.w < 0.52 else 1
        a.bg.sprite((px_c - 6, py_c), brass_anchor_line(a.canvas, a.textures, stage=ba_st))
        if a.w > 0.42:
            for n, p in enumerate(a.targets):
                a.sprite(offset(p, -28, 6),
                         iron_chevron_ward(a.canvas, a.textures, frame=(frame + n) % 3, stage=0))
        # Horizontal dust brace flecks snapping outward behind the line
        for i in range(6):
            sx = px_c - 100 + i * 40 + (i % 2) * 8
            sy = py_c - 4 - ((a.w * 40 + i * 11) % 18)
            a.bg.box((sx, sy), 4, 2, brass_pal[2 if i % 2 else 3])
    else:
        if a.r < 0.72:
            a.bg.sprite((px_c - 6, py_c), brass_anchor_line(a.canvas, a.textures, stage=1 if a.r < 0.4 else 2))
        st = 1 if a.r < 0.62 else 2
        for n, p in enumerate(a.targets):
            a.bg.glow(offset(p, -24, 2), "#c49448", 48 if a.r < 0.62 else 30)
            a.sprite(offset(p, -28, 6),
                     iron_chevron_ward(a.canvas, a.textures, frame=(frame + n) % 3, stage=st))
            if a.r < 0.22:
                a.sprite(offset(p, -28, -4), white_flare(a.canvas, a.textures, (frame + n) % 3, 38, theme="gold"))
            if a.r < 0.68:
                a.bg.sprite(offset(p, 0, 32),
                            shockwave_dust(a.canvas, a.textures, (frame + n) % 3,
                                           round(54 + 54 * ease(a.r / 0.68)), 14, theme="radiance"))
            if a.r >= 0.36:
                dt = (a.r - 0.36) / 0.64
                for i in range(4):
                    sx = p[0] - 26 + sin(i * 1.9 + dt * 4.0 + n) * 20
                    sy = p[1] - 12 - dt * 42 + (i % 2) * 14
                    a.box((sx, sy), 4 if i % 2 == 0 else 2, 2, brass_pal[3 if i % 2 else 2])


@dataclass(frozen=True)
class Cue:
    draw: Callable[[Art], None]
    duration_ms: int
    contact_ms: int
    palette: tuple[str, str, str, str]
    shake: int = 0
    lunge: int = 0
    tint: tuple[str, float] | None = None
    camera: Callable[[float, float, bool], tuple[float, float]] | None = None
    end_release: float = 0.91
    curtain_trim: str | None = None
    caster_pos: Callable[[tuple[float, float], list[tuple[float, float]], float, float, bool], tuple[float, float]] | None = None


CUES = {
    "rising_edge": Cue(unbound_rising_edge, 2850, 1420, ("#1c2e48","#629cd2","#c4ebff","#f8ffff"),
                       shake=22, lunge=0, tint=("#0d1522", 0.80),
                       end_release=0.98, curtain_trim="#9cd0f8", caster_pos=_unbound_dash_caster),
    "quarry_break": Cue(unbound_quarry_break, 4250, 2620, ("#2a240e","#d8c230","#fff068","#fffee8"),
                        shake=36, lunge=0, tint=("#12100a", 0.80), camera=_quarry_titan_camera,
                        end_release=0.98, curtain_trim="#f4e046"),
    "second_wind": Cue(unbound_second_wind, 2950, 1420, ("#143832","#42a886","#98efc6","#f2ffea"),
                       shake=0, lunge=0, tint=("#0c1c1a", 0.70),
                       end_release=0.98, curtain_trim="#7ee0b4"),
    "starbreak": Cue(seer_starbreak, 3450, 1920, ("#162d5e","#4c8ee6","#a6e2ff","#f4fcff"),
                     shake=28, lunge=0, tint=("#050918", 0.86), camera=_starbreak_camera,
                     end_release=0.98, curtain_trim="#8fd4ff"),
    "constellation_sweep": Cue(seer_constellation_sweep, 4150, 2380, ("#241646","#865cd8","#cfaaff","#f8f0ff"),
                               shake=24, lunge=0, tint=("#0b081c", 0.84), camera=_constellation_sweep_camera,
                               end_release=0.98, curtain_trim="#c69cff"),
    "clear_sky": Cue(seer_clear_sky, 3050, 1480, ("#1f4350","#5ab8c2","#b8f4f0","#f4ffff"),
                     shake=0, lunge=0, tint=("#0c1c28", 0.70),
                     end_release=0.98, curtain_trim="#9aece8"),
    "gilded_strike": Cue(sollers_gilded_strike, 2750, 1420, ("#160c24","#7c3ca8","#f2c052","#fff8dc"),
                         shake=18, lunge=0, tint=("#120a1c", 0.78),
                         end_release=0.98, curtain_trim="#e8b64c", caster_pos=_sollers_blink_caster),
    "knife_rain": Cue(sollers_knife_rain, 2850, 1380, ("#180c28","#7e42b0","#cfa4f2","#fff6ff"),
                      shake=14, lunge=0, tint=("#10081c", 0.78),
                      end_release=0.98, curtain_trim="#b480e0"),
    "curtain_call": Cue(sollers_curtain_call, 4450, 3050, ("#180a22","#8e3088","#f06498","#fff2f8"),
                        shake=28, lunge=0, tint=("#0b0614", 0.84), camera=_curtain_call_camera,
                        end_release=0.98, curtain_trim="#d85492"),
    "dawn_chorus": Cue(saint_dawn_chorus, 3150, 1520, ("#3a2224","#d89046","#ffda86","#fffaf0"),
                       shake=0, lunge=0, tint=("#180e10", 0.72),
                       end_release=0.98, curtain_trim="#f4ca78"),
    "radiant_verdict": Cue(saint_radiant_verdict, 4450, 2680, ("#2b1a0e","#d69236","#ffe286","#fffef0"),
                           shake=30, lunge=0, tint=("#180e08", 0.86), camera=_radiant_verdict_camera,
                           end_release=0.98, curtain_trim="#ffd46e"),
    "last_light": Cue(saint_last_light, 3350, 1680, ("#2c181e","#cc785c","#f8d094","#fff9ec"),
                      shake=0, lunge=0, tint=("#140c10", 0.78),
                      end_release=0.98, curtain_trim="#f0b688"),
    "onyx_sever": Cue(weaver_onyx_sever, 2850, 1420, ("#120a20","#6c3aa8","#c2a0f2","#f6f0ff"),
                      shake=20, lunge=0, tint=("#0c0816", 0.82),
                      end_release=0.98, curtain_trim="#b490ec"),
    "black_silk_storm": Cue(weaver_black_silk_storm, 5150, 3240, ("#0a0614","#6c3aa8","#b8e8ff","#ffffff"),
                            shake=28, lunge=0, tint=("#05030b", 0.88), camera=_black_silk_camera,
                            end_release=0.98, curtain_trim="#a8dcff"),
    "shadow_canopy": Cue(weaver_shadow_canopy, 2950, 1420, ("#120c22","#5a3e8c","#bca4e8","#f4eeff"),
                         shake=0, lunge=0, tint=("#0e0a1a", 0.72),
                         end_release=0.98, curtain_trim="#b89ee8"),
    "powder_line": Cue(powder_line, 3650, 1620, ("#2b0c0c","#d9531e","#ffad33","#fff3c4"),
                       shake=26, lunge=26, tint=("#2a120d", 0.72), camera=_powder_camera,
                       end_release=0.98, curtain_trim="#ff9e38"),
    "return_tide": Cue(return_tide, 4450, 2780, ("#0e2648","#3c8ac8","#8fd8f7","#eafaff"),
                       shake=18, lunge=0, tint=("#0b1c3a", 0.72), camera=_return_tide_camera,
                       end_release=1.0, curtain_trim="#8fd8f7"),
    "arsenal_sky": Cue(arsenal_sky, 4450, 2620, ("#242a38","#99844c","#f0d48a","#fff8dc"),
                       shake=30, lunge=0, tint=("#171124", 0.78), camera=_arsenal_camera,
                       end_release=0.98, curtain_trim="#f0cc74"),
    "oath_cut": Cue(oath_cut, 2680, 1380, ("#242a38","#99844c","#f0d48a","#fff8dc"),
                    shake=18, lunge=0, tint=("#0d0b18", 0.85), end_release=0.98,
                    curtain_trim="#f0cc74", caster_pos=_oath_cut_caster),
    "bearers_vow": Cue(bearers_vow, 4050, 1780, ("#2c3140","#9a8e70","#f2dc98","#fffdf0"),
                       shake=26, lunge=0, tint=("#101424", 0.78), end_release=0.98,
                       curtain_trim="#f2dc98", caster_pos=_bearers_vow_caster),
    "boarding_rush": Cue(boarding_rush, 3650, 2050, ("#0e262e","#38968f","#90e8dc","#f2fffc"),
                         shake=26, lunge=0, tint=("#0a1c24", 0.78), end_release=0.98,
                         curtain_trim="#7de2d8", caster_pos=_boarding_rush_caster),
    "sea_chest": Cue(sea_chest, 3820, 2040, ("#0e2834","#38949c","#a8eee0","#f4fffc"),
                     shake=26, lunge=0, tint=("#071522", 0.76), camera=_sea_chest_camera,
                     end_release=0.98, curtain_trim="#7de2d8", caster_pos=_sea_chest_caster),
    "flood_tide": Cue(flood_tide, 3450, 1480, ("#0e2f48","#2f8ec0","#8ce8ee","#f2ffff"),
                      shake=0, lunge=0, tint=("#0a1e30", 0.68), camera=_flood_tide_camera,
                      end_release=0.98, curtain_trim="#8ce8ee"),
    "riptide": Cue(riptide, 3850, 2280, ("#0e2a4a","#3a8ee0","#9ce6ff","#f4ffff"),
                   shake=24, lunge=0, tint=("#081930", 0.78), camera=_riptide_camera,
                   end_release=0.98, curtain_trim="#8ce6ff"),
    "lid_crack": Cue(lid_crack, 4150, 2680, ("#120a1c","#682a88","#c44668","#ffe4f2"),
                     shake=28, lunge=0, tint=("#090612", 0.84), camera=_lid_crack_camera,
                     end_release=0.98, curtain_trim="#b84878"),
    "mourning_bell": Cue(mourning_bell, 3550, 1580, ("#120c20","#5c3d8c","#b496e0","#f0e8ff"),
                         shake=22, lunge=0, tint=("#0c0918", 0.80), camera=_mourning_bell_camera,
                         end_release=0.98, curtain_trim="#9e82cc"),
    "nox_sepulta": Cue(nox_sepulta, 3450, 1620, ("#0e0818","#6a3488","#c8385c","#f8e0ec"),
                       shake=6, lunge=0, tint=("#05030a", 0.90),
                       end_release=0.98, curtain_trim="#b83c60"),
    "sentry_beacon": Cue(sentry_beacon, 3050, 1460, ("#1c202c","#c48428","#ffd268","#fff8dc"),
                         shake=0, lunge=0, tint=("#0e1320", 0.74),
                         end_release=0.98, curtain_trim="#f2be58"),
    "unbroken_watch": Cue(unbroken_watch, 3150, 1480, ("#241a10","#9e6e34","#ebc074","#fff5dc"),
                          shake=0, lunge=0, tint=("#18120c", 0.70),
                          end_release=0.98, curtain_trim="#e2b462"),
    "last_reckoning": Cue(last_reckoning, 4150, 2680, ("#2c1c0a","#c88c28","#ffe07a","#ffffff"),
                          shake=28, lunge=0, tint=("#1a1208", 0.80), camera=_last_reckoning_camera,
                          end_release=0.98, curtain_trim="#ffd968"),
}

# All 30 active Crescendos now have dedicated custom or signature choreography.
_PLACEHOLDER_CUES = {}
