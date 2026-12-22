"""Bake the party's five-pose tracks with independent, grip-aligned equipment."""
import json
from math import hypot
from pathlib import Path

from classes import OUTFIT_JOBS
from player_motion import PROFILE_HEROES, LAYER_STYLES, WEAPON_CHOICES
from prepare_party_profiles import costume_colors, equipment, png
from sword_layers import pose_sheet

OUT = Path(__file__).resolve().parent / "assets/battle/equipment-layers"

# Lit edge, metal, shaded facet, inlay. Keep the edge bright on the quarry floor.
PALETTES = {
    "bronze": "ffe3a1 d89047 824127 ffd46c",
    "iron": "e9f4e8 93a5a9 556577 e7b66c",
    "silver": "ffffff c8dcf5 667fa6 80e5ff",
    "gold": "ffffce ffc647 ac5d26 ff5d44",
    "brass": "fff2ae d7a253 835024 70d2c5",
    "ash": "fffbe0 e9c799 966447 b0e4a1",
    "horn": "faf3e2 ddaf7e 8e573f e87a1c",
    "ebony": "e5e6ff 6e709b 393356 e5b4ff",
    "lilac": "fff1ff b897eb 654992 ffce77",
    "ruby": "ffd7b1 ee4944 972e46 ffe594",
    "frost": "f7ffff 74d6ff 236bb5 b6fffa",
    "shade": "f2d6ff 9955d9 492475 ff66be",
    "venom": "f3ffaf 98cc49 3e703e dfff57",
    "oak": "ffdda0 b78252 684132 e3c67c",
    "dawn": "fffff2 f4dc96 b38b4d ff9749",
    "azure": "e4ffff 6099e4 3b487d 79f5fe",
}

# Left-facing heads. The centre row runs towards the grip. A dot leaves air
# between fork tines, inside the astrolabe or underneath the crook.
HEADS = {
    "shears": "hhh..../..hhm../....mxx/..ssm../sss....",
    "dirk": ".......h/...hhhhh/hmmmmmmm/..ssssss",
    "purse": "..hhhm./.hmms../hmssmmm/..sssss",
    "push": "....hhm/..hhmmh/hhmmmmh/..sssmh/....ssm",
    "parry": ".....h./..hhhmh/hmmmmmm/..sssms/.....s.",
    "needle": "......h/hhhhhhx/.sssssm",
    "blade": "...hhhh/hhmmmmm/..sssss",
    "kris": ".hh..hh/hmmhhmm/.ssmmss/...ss..",
    "fang": "h....../.hhh.../.hmmhhh/..smmmm/....sss",
    "dart": "..hhhhh/hhmmmmm/..sssss",
    "fan": "hhhh.../..mmmh./.hhmmmx/..sssm./ssss...",
    "club": ".hhhh./hmmmmm/hmmsmm/.ssss.",
    "cosh": ".hhhm/hmmms/.sssm",
    "flange": "..h.../.hmhm./hhmmmh/smmxmm/ssmmms/.sms../..s...",
    "spike": "h..h../.hmhm./.hmmmh/hmmxmm/.smmsm/.smss./s..s..",
    "mace": ".hhh./hmmmm/hmxms/smmms/.sss.",
    "cairn": ".hmh./hmmmh/hssms/hmmmh/.sms.",
    "crown": "h..h../mh.hm./.hsmhh/hhxmsm/.msmhh/sm.sm./s..s..",
    "censer": ".hhh./hmhmm/hxsxs/smhms/.sss.",
    "sun": "...h.../.h.m.h./..hmh../hmhxmmh/..sms../.s.s.s./...s...",
    "fork": "h..../.hm../..hmm/.ms../s....",
    "ring": ".hhhm./hm..hm/h.x..m/m...ms/.sssm.",
    "hook": ".hhhmm/hm..../ms..../.sm.../..s...",
    "horn": "....h./.hhhmh/hmmmsm/ms...s/s.....",
    "lily": "h...h/.h.hm/hmxmm/.msms/s...s",
    "eye": ".hhhm./hm..mh/h.x.sm/mm..ms/.ssms./...x..",
    "gem": "..h../.hhmm/hmxmm/.smms/..s..",
    "orb": ".hhh./hhmmm/hmxms/mmsss/.sss.",
    "star": "..h../.hhm./hmxmm/.sms./..s..",
    "finial": ".hh./hmmm/.ss.",
    "rune": "h.h./.hmh/hxmm/.sms/s.s.",
    "mirror": "..hhh../.hmmms./hmhssms/hmssxms/smsssmm/.smsms./..sss..",
}
DESIGNS = {
    "spinners_shears": "shears bronze", "loomwrights_shears": "shears silver",
    "ebony_iron_shears": "shears ebony", "nightloom_shears": "shears shade",
    "hemp_rigging_whip": "rope ash", "saltcedar_rope_whip": "rope oak",
    "harbor_chain_whip": "chain iron", "deepcurrent_whip": "chain frost",
    "pickpocket_dirk": "dirk iron", "bronze_purse_knife": "purse bronze",
    "bronze_knife": "blade bronze", "iron_dagger": "blade iron",
    "bronze_push_dagger": "push bronze", "iron_push_dagger": "push iron",
    "bronze_parrying_dagger": "parry bronze", "iron_parrying_dagger": "parry iron",
    "iron_purse_knife": "purse iron", "iron_stiletto": "needle iron",
    "steel_dirk": "dirk silver", "golden_stiletto": "needle gold",
    "shadow_kris": "kris shade", "frost_fang": "fang frost",
    "purse_knife": "purse brass", "stiletto": "needle silver",
    "bronze_throwing_knife": "dart bronze", "iron_throwing_knife": "dart iron",
    "throwing_knife": "dart silver", "lineup_throwing_knife": "dart gold",
    "knife_fan": "fan silver", "venom_flight": "dart venom", "night_flight": "dart shade",
    "bronze_weighted_cosh": "cosh bronze", "iron_weighted_cosh": "cosh iron",
    "linen_bound_cudgel": "club ash", "bronze_mace": "flange bronze",
    "gilt_aspergillum": "censer gold", "iron_mace": "spike iron",
    "silvered_flanged_mace": "flange silver", "pilgrims_mace": "mace brass",
    "cairn_mace": "cairn ash", "font_aspergillum": "censer dawn", "crown_of_dawn": "crown dawn",
    "shalehorn_crook": "horn horn", "scrying_orb_staff": "orb lilac",
    "iron_augur_staff": "eye iron", "ebony_omen_staff": "orb ebony",
    "pale_ash_crook": "hook ash", "hallowed_quarterstaff": "finial silver",
    "whitewood_lily_staff": "lily ash", "greywood_runestaff": "rune oak",
    "augur_staff": "eye brass", "scrying_staff": "gem lilac", "omen_staff": "orb silver",
    "yew_seer_wand": "finial oak", "hazel_divining_rod": "fork oak",
    "bronze_astrolabe_rod": "ring bronze", "birch_rune_wand": "rune ash",
    "whalebone_wand": "finial ash", "steel_starglass_rod": "star azure",
    "ruby_wand": "gem ruby", "whitewood_mending_wand": "lily dawn",
    "gilt_sunburst_rod": "sun gold", "alabaster_orb_scepter": "orb dawn",
    "healing_wand": "gem gold", "divining_rod": "fork brass",
    "astrolabe_rod": "ring gold", "rune_scriber": "rune silver",
    "starglass_rod": "star frost", "obsidian_scrying_mirror": "mirror ebony",
}


def lash(hand, vector, shape, colors):
    cord = []
    for (x,y),(u,v) in zip(vector, vector[1:]):
        steps = max(abs(u-x), abs(v-y))
        for i in range(steps):
            cord.append((hand[0]+x+round((u-x)*i/steps), hand[1]+y+round((v-y)*i/steps)))
    cord.append((hand[0]+vector[-1][0], hand[1]+vector[-1][1]))
    art = {(x+i,y+j): "#17131b" for x,y in cord for i,j in ((1,0),(-1,0),(0,1),(0,-1))}
    pattern = "hms" if shape == "chain" else "mmhm"
    for i, point in enumerate(cord):
        art[point] = colors[pattern[i % len(pattern)]]
    art[cord[-1]] = colors["x"]
    return art


def item_pixels(key, style, hand, vector):
    if style == "throw" and vector is None:
        return {}  # Existing projectile takes over on release.
    shape, material = DESIGNS[key].split()
    colors = dict(zip("hmsx", ("#"+c for c in PALETTES[material].split())))
    if style == "whip":
        return lash(hand, vector, shape, colors)
    rows = HEADS[shape].split("/")
    if shape == "shears":
        # Close at the thrust, then part the blades during recovery.
        if vector == (-7, 0):
            rows = [".hhhhm.", "hmmmmxx", "..sssm."]
        elif vector in ((-5, -4), (-5, 3)):
            rows = ["hhhhm..", "...smxx", "ssssm.."]
    short = style in ("dagger", "throw")
    long = style in ("staff", "cast_staff")
    if style == "cast_orb":
        vector = (-4, -4)
    # Lift the descending edge just enough to clear the ground at row 31.
    if style == "mace" and vector == (-6, 6):
        vector = (-9, 4)
    elif style == "staff" and vector == (-6, 7):
        vector = (-9, 5)
    elif shape in ("fang", "shears") and vector == (-6, 4):
        vector = (-7, 3)
    dx, dy = vector
    length = hypot(dx, dy)
    if short:
        length = 8 if shape in ("dirk", "needle", "fang", "kris", "shears") else 7
    elif not style.startswith("cast_"):
        length = 12 if long else 9 if style == "mace" else 8
    ux, uy = dx/hypot(dx,dy), dy/hypot(dx,dy)
    anchor = length if short else length + (len(rows[0])-1)/2
    ink = {}
    for x in range(-17,18):
        for y in range(-17,18):
            along, cross = x*ux+y*uy, y*ux-x*uy
            u, v = round(anchor-along), round(cross)+(len(rows)-1)//2
            point = hand[0]+x, hand[1]+y
            shaft_end = 4 if shape == "shears" else length-1
            if -(9 if long else 3) <= along <= shaft_end and abs(cross) <= .64:
                ink[point] = "#a87048" if material not in ("ash", "dawn", "ebony") else colors["m"]
                if long and along < -2:
                    ink[point] = colors["s"] if along > -8 else colors["h"]
                elif along < -2 or 2 <= along < 3:
                    ink[point] = colors["x"]
            if shape in ("push","parry","dirk","blade") and abs(along-2) < .6 and abs(cross) < 2.6:
                ink[point] = colors["x"]
            if 0 <= v < len(rows) and 0 <= u < len(rows[v]) and rows[v][u] != ".":
                ink[point] = colors[rows[v][u]]
    result = {(x+i,y+j): "#17131b" for x,y in ink for i,j in ((1,0),(-1,0),(0,1),(0,-1))}
    result.update(ink)
    return result


def paint(rows, points, left, top, colors):
    for (x, y), code in points.items():
        if not (0 < x < 79 and 0 <= y <= 31):
            raise ValueError((x,y))
        pos = 4*(left+x)
        rgb = code[1:] if code.startswith("#") else colors[code]
        rows[top+y][pos:pos+4] = bytes.fromhex(rgb+"ff")


def build(folder=OUT, *, outfits_only=False):
    folder.mkdir(exist_ok=True, parents=True)
    tracks = {}
    width = 400
    for name in PROFILE_HEROES:
        for job in ("Unbound", *OUTFIT_JOBS):
            colors = costume_colors(job)
            body = [bytearray(width*4) for _ in range(80*len(LAYER_STYLES))]
            for index, style in enumerate(LAYER_STYLES):
                keys = WEAPON_CHOICES.get(style, ())
                shared = not outfits_only and style not in tracks
                if shared:
                    gear = [bytearray(width*4) for _ in range(40*(1+len(keys)))]
                for col in range(5):
                    layers = {}
                    equipment(name.title(), job, style, col, layers=layers)
                    left = col * 80
                    paint(body, layers["body"], left, index*80, colors)
                    paint(body, layers["front"], left, index*80+40, colors)
                    if shared:
                        original = {pt:c for pt,c in layers["gear"].items() if pt[1] <= 31}
                        paint(gear, original, left, 0, colors)
                        for row, key in enumerate(keys, 1):
                            art = item_pixels(key, style, *layers["grip"])
                            paint(gear, art, left, row*40, colors)
                if shared:
                    tracks[style] = {"body": index*2, "items": dict(zip(keys, range(1,len(keys)+1)))}
                    png(folder/(style+".png"), gear, width)
            png(folder/(pose_sheet(name, job.lower())+".png"), body, width)
    if not outfits_only:
        (folder/"tracks.json").write_text(json.dumps(tracks, indent=2)+"\n")


if __name__ == "__main__":
    build()
