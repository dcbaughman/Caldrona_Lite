"""Run this file in PyCharm for instant, save-independent matchup practice."""
from pathlib import Path
from time import monotonic
import tkinter as tk
from tkinter import font as tkfont

from battle import (BattleModel, BattleScene, ENEMIES, GRASSLAND_ENEMIES, SHALEHORN,
                    ShalehornBattle, DRAIN_TOAD, DREG_LOOKOUT, MURKLING, WATERWAY_BEASTS,
                    VetchBattle, SumpmawBattle)
from classes import BLUE_STONE, bind_job
from display_settings import ScaledCanvas
from research import initialize_research, moves_for
from stats import RETRI, TEMUR, grow, member, restore_party


TRIALS = ("Cave", "Shalehorn", "Grassland", "Rat & Murkling", "Whip & Toad", "Vetch", "Sumpmaw")


def practice_battle(number):
    retri = member("Retri", RETRI)
    initialize_research(retri)
    supplies = {"Remedy": 2}
    if number == 1:
        return BattleModel(ENEMIES, party=[retri], supplies=supplies)
    if number == 2:
        grow(retri, 1, 3)
        retri["level"] = 3
        retri["researched"].append("unbound_first_aid")
        return ShalehornBattle(SHALEHORN, party=[retri], level=3, supplies=supplies)
    temur = member("Temur", TEMUR)
    level = {3: 4, 4: 12, 5: 12, 6: 13, 7: 15}[number]
    jobs = ("Corsair", "Tidecaller") if number == 3 else ("Seer", "Corsair")
    for person, job in zip((retri, temur), jobs):
        bind_job(person, job, BLUE_STONE)
        grow(person, 1, level)
        person["level"] = level
        initialize_research(person)
        person["researched"] = [move.id for move in moves_for(job) if move.level <= level]
    args = dict(party=[retri, temur], level=level, supplies=supplies)
    if number == 3:
        return BattleModel(GRASSLAND_ENEMIES, **args)
    retri["equipment"] = {"weapon": "yew_seer_wand", "armor": "leather_vest"}
    temur["equipment"] = {"weapon": "brass_guard_cutlass", "armor": "quarry_mantle"}
    supplies.update({"Ether": 2, "Ember Feather": 1})
    if number == 7:
        temur["equipment"]["weapon"] = "embersteel_blade"
    restore_party([retri, temur])
    if number == 4:
        return BattleModel([WATERWAY_BEASTS[1], MURKLING], **args)
    if number == 5:
        return BattleModel([DRAIN_TOAD, DREG_LOOKOUT], **args)
    if number == 6:
        return VetchBattle(**args)
    return SumpmawBattle(**args)


def main():
    root = tk.Tk()
    root.resizable(False, False)
    canvas = ScaledCanvas(root, 12, highlightthickness=0)
    canvas.pack()
    family = "VT323" if "VT323" in tkfont.families(root) else "Consolas"

    def font(size, bold=False):
        return family, size, "bold" if bold else "normal"

    scene = BattleScene(canvas, font, Path(__file__).resolve().parent / "assets")
    current = 1

    def start(number):
        nonlocal current
        if scene.model is not None:
            scene.close()
            canvas.delete("all")
        current = number
        choices = "   ".join(f"{i} {name}" for i, name in enumerate(TRIALS, 1))
        root.title(f"Caldrona   |   {choices}   |   R Retry   |   Trial {number}")
        scene.start(practice_battle(number), monotonic(), outdoors=number == 3,
                    backdrop="waterway" if number >= 4 else None)

    def key(event):
        value = event.keysym.lower()
        if value.isdecimal() and 1 <= int(value) <= len(TRIALS):
            start(int(value))
        elif value == "r":
            start(current)
        elif value in ("return", "space"):
            if scene.confirm(monotonic()):
                start(current % len(TRIALS) + 1)
        elif value == "escape":
            scene.back()
        elif value in ("left", "right", "up", "down"):
            scene.navigate(value, monotonic())

    def tick():
        scene.update(monotonic())
        root.after(16, tick)

    root.bind("<KeyPress>", key)
    root.bind("<KeyRelease>", lambda event: scene.navigate(None, monotonic()))
    start(1)
    tick()
    root.mainloop()


if __name__ == "__main__":
    main()
