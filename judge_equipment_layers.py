"""Validate live layered composites against the party atlases and the grip rig."""
from pathlib import Path
import tkinter as tk

from equipment import CATALOG
from player_motion import (LAYER_STYLES, PROFILE_HEROES, PROFILE_JOBS, STYLES,
                           WEAPON_CHOICES, PlayerMotionArt)
from prepare_party_profiles import equipment
from prepare_equipment_layers import DESIGNS, item_pixels
from sword_layers import SWORDS


def check_grips():
    problems = []
    for style in LAYER_STYLES:
        for col in range(5):
            layers = {}
            equipment("Retri", "Unbound", style, col, layers=layers)
            hand, vector = layers["grip"]
            for key in WEAPON_CHOICES.get(style, ()):
                points = set(item_pixels(key, style, hand, vector))
                if style == "throw" and col >= 2:
                    if points:
                        problems.append((key, col, "held after release"))
                    continue
                if hand not in points or hand not in layers["front"]:
                    problems.append((key, style, col, "grip"))
                if any(x <= 0 or x >= 79 or y < 0 or y > 31 for x,y in points):
                    problems.append((key, style, col, "bounds"))
                todo = [hand]
                while todo:
                    x,y = todo.pop()
                    if (x,y) in points:
                        points.remove((x,y))
                        todo.extend((x+i,y+j) for i in (-1,0,1) for j in (-1,0,1))
                if points:
                    problems.append((key, style, col, "detached",len(points)))
    return problems


def judge(assets):
    errors = check_grips()
    expected = {k for k,v in CATALOG.items() if v.slot == "weapon"} - set(SWORDS)
    selected = {k for s in LAYER_STYLES for k in WEAPON_CHOICES.get(s, ())}
    if selected != expected or set(DESIGNS) != expected:
        errors.append(("catalog", selected ^ expected, set(DESIGNS) ^ expected))
    root = tk.Tk()
    root.withdraw()
    try:
        art = PlayerMotionArt(root, assets)
        reference = tk.PhotoImage(master=root, width=80, height=40)
        count = 0
        for name in PROFILE_HEROES:
            for job in PROFILE_JOBS:
                atlas = tk.PhotoImage(master=root, file=str(
                    assets / "battle/party-profiles" / f"{name}-{job}.png"))
                for style in LAYER_STYLES:
                    keys = WEAPON_CHOICES.get(style, ())
                    for col in range(5):
                        slot = 47 + 5*(STYLES.index(style)-1) + col
                        x, y = slot%8*80, slot//8*40
                        reference.tk.call(reference, "copy", atlas, "-from", x,y,x+80,y+40,
                                          "-compositingrule", "set")
                        base = art.profile(slot, name, job).subsample(2)
                        if base.tk.call(base,"data","-format","png") != reference.tk.call(
                                reference,"data","-format","png"):
                            errors.append((name,job,style,col,"standard mismatch"))
                        variants = {}
                        for key in keys:
                            actor = {"name":name, "job":job, "equipment":{"weapon":key}}
                            image = art.frame(actor, style, col).subsample(2)
                            data = image.tk.call(image,"data","-format","png")
                            if style == "throw" and col >= 2:
                                if data != base.tk.call(base,"data","-format","png"):
                                    errors.append((name,job,key,col,"release"))
                            elif data in variants:
                                errors.append((name,job,style,col,key,variants[data],"identical"))
                            variants[data] = key
                            count += 1
        print(f"{count} equipped frames, {len(PROFILE_HEROES)*len(PROFILE_JOBS)*len(LAYER_STYLES)*5} standard frames")
    finally:
        root.destroy()
    return errors


if __name__ == "__main__":
    issues = judge(Path(__file__).resolve().parent / "assets")
    for problem in issues[:20]:
        print(problem)
    print(f"FAIL ({len(issues)})" if issues else "PASS")
    raise SystemExit(bool(issues))
