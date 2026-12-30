"""Bake independent sword directions and weapon-free poses for every party outfit."""
import json
from math import hypot
from pathlib import Path

import prepare_retri_battle as actor
from prepare_party_profiles import costume_colors, png, primary
from classes import OUTFIT_JOBS
from prepare_unbound_preview import ATTACK, pixels, line, sword
from sword_layers import SWORDS, SIZE, RADIUS, pose_sheet

OUT = Path(__file__).resolve().parent / "assets/battle/sword-layers"
# Length, half-width, bevel, core, shadow, guard, jewel.
DESIGNS = {
    "practice_sword": (15, 2.35, "ffe6b1", "cf9454", "90522c", "edb267", "95542e"),
    "iron_shortsword": (13, 2.55, "f8faf2", "bacad0", "617285", "94827b", "d2dce1"),
    "miner_blade": (16, 2.8, "d2edf2", "879dad", "566678", "ad8256", "ffc957"),
    "shadow_edge": (17, 2.15, "d6bbff", "673894", "341d50", "9059bd", "ff55ce"),
    "embersteel_blade": (17, 2.4, "fff193", "ff812f", "ac3021", "a04b29", "ffd248"),
    "sunsteel_blade": (17, 2.5, "ffffeb", "ffe76a", "db841b", "ffcb36", "f84524"),
}


def blade(key, vector):
    pixels.clear()
    h = RADIUS
    if key == "training_sword":
        sword((h,h), vector)
        return
    length, radius, light, mid, shadow, metal, gem = DESIGNS[key]
    dx,dy = vector
    norm = hypot(dx,dy)

    def point(distance, side=0):
        return (h+round((distance*dx-side*dy)/norm),
                h+round((distance*dy+side*dx)/norm))

    line(point(-3), point(3), "k", 1)
    line(point(-3), point(3), "a")
    for x in range(-length,length+1):
        for y in range(-length,length+1):
            along = (x*dx+y*dy)/norm
            side = (y*dx-x*dy)/norm
            taper = 1.6 if key == "practice_sword" else .58
            width = min(radius, (length+.5-along)*taper)
            if key == "shadow_edge" and along > 10:
                side -= (along-10)*.22
            if key == "sunsteel_blade" and 10 < along < 14:
                width += .45
            if along < 2 or abs(side) > width:
                continue
            ink = light if side > .35 else mid if side > -.55 else shadow
            if abs(side) > width-.85 or along > length-.3:
                ink = "k"
            elif key == "miner_blade" and abs(side) < .4 and 4 < along < 12:
                ink = "445268"
            elif key == "shadow_edge" and abs(side) < .55 and int(along) % 4 == 1:
                ink = gem
            elif key == "embersteel_blade" and abs(side) < .75 and int(along) % 5 < 2:
                ink = light
            pixels[h+x,h+y] = ink
    reach = 2 if key == "iron_shortsword" else 3
    swept = key in ("shadow_edge", "sunsteel_blade", "embersteel_blade")
    ends = [point(3 if swept else 2, s*reach) for s in (-1,1)]
    for color, width in (("k",1), (metal,0)):
        for end in ends:
            line(point(2),end,color,width)
    pixels[point(-3)] = metal
    pixels[point(2)] = gem
    if key == "sunsteel_blade":
        pixels[point(3)] = gem


def paint(rows, left, top, colors=actor.COLORS):
    for (x,y),color in pixels.items():
        pos = 4*(left+x)
        rgb = colors.get(color,color)
        rows[top+y][pos:pos+4] = bytes.fromhex(rgb+"ff")


def build_pose(folder, hero, job):
    body = [bytearray(640*4) for _ in range(320)]
    colors = costume_colors(job)
    for i,(_,_,hand,_,vector) in enumerate(ATTACK):
        left, top = i%8*80, i//8*40

        def split(grip, direction):
            assert grip == hand and direction == vector
            paint(body, left, top, colors)
            pixels.clear()

        primary(hero, job, i+19, draw_sword=split)
        paint(body, left, top+160, colors)
    png(folder/(pose_sheet(hero.lower(), job.lower())+".png"), body, 640)


def build(folder=OUT):
    folder.mkdir(exist_ok=True, parents=True)
    for hero in ("Retri", "Temur"):
        for job in ("Unbound", *OUTFIT_JOBS):
            build_pose(folder, hero, job)
    angles, track = [], []
    for _, _, hand, _, vector in ATTACK:
        if vector not in angles:
            angles.append(vector)
        track.append([*hand,angles.index(vector)])
    (folder/"swing.json").write_text(json.dumps(track)+"\n")
    for key in SWORDS:
        rows = [bytearray(SIZE*8*4) for _ in range(SIZE*((len(angles)+7)//8))]
        for i,vector in enumerate(angles):
            blade(key,vector)
            assert all(0<=x<SIZE and 0<=y<SIZE for x,y in pixels)
            paint(rows,i%8*SIZE,i//8*SIZE)
        png(folder/(key+".png"),rows,SIZE*8)


if __name__ == "__main__":
    build()
