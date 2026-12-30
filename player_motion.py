"""Equipment-based actor poses shared by battle and the player-move lab."""

from dataclasses import dataclass
from pathlib import Path
import tkinter as tk

from arrow_fx import FLIGHT_MS, IMPACT_MS
from classes import OUTFIT_JOBS, current_job
from equipment import CATALOG, item_for, worn_id
from equipment_layers import EquipmentLayers
from sword_layers import SWORDS, SwordLayers


PROFILE_JOBS = ("unbound", *(job.lower() for job in OUTFIT_JOBS))
BODY_SLOTS = (*range(19), 46)
PROFILE_HEROES = ("retri", "temur", "seren", "rando", "larvel")
# Heroes with one costume whatever their class, and their own one-column pose sheet
# (party-profiles/<name>-poses.png) instead of a column in poses.png.
ONE_COSTUME = {"seren": "seer", "rando": "sollers", "larvel": "warden"}
CELL_W, CELL_H = 80, 40
PAD_X = (CELL_W - 48) // 2
STYLES = (
    "sword", "greatsword", "pike", "halberd", "bow", "whip",
    "dagger", "mace", "staff", "rod", "throw", "fists",
    "cast_hand", "cast_wand", "cast_staff", "cast_orb", "critical",
)
CAST_STYLES = frozenset(key for key in STYLES if key.startswith("cast_"))
PROJECTILE_OFFSETS = {
    "throw": (-24, -2), "cast_hand": (-30, -8), "cast_wand": (-40, -12),
    "cast_staff": (-30, -30), "cast_orb": (-32, -14),
}


@dataclass(frozen=True)
class Motion:
    style: str
    windup_ms: int
    travel_ms: int = 0
    impact_hold_ms: int = 0

    FOLLOW_THROUGH_MS = 255

    @property
    def release_duration_ms(self):
        return max(self.FOLLOW_THROUGH_MS, self.travel_ms + self.impact_hold_ms)

    def timing(self, impact_ms):
        """Return the effect start and the moment the actor extends the arm."""
        if self.travel_ms or self.style in CAST_STYLES or self.style == "throw":
            return self.windup_ms, self.windup_ms
        release_ms = max(self.windup_ms, impact_ms)
        return release_ms - impact_ms, release_ms

    def column(self, elapsed_ms, release_ms):
        if elapsed_ms < release_ms:
            return 0 if elapsed_ms < release_ms * .32 else 1
        release = elapsed_ms - release_ms
        if release < 83:
            return 2
        if release < 175:
            return 3
        if release < self.FOLLOW_THROUGH_MS:
            return 4
        return None


MOTIONS = {style: Motion(style, windup) for style, windup in (
    ("sword", 180), ("dagger", 145), ("mace", 205), ("staff", 190),
    ("rod", 160), ("throw", 165), ("fists", 145),
    ("cast_hand", 195), ("cast_wand", 195), ("cast_staff", 195), ("cast_orb", 195),
    ("greatsword", 265), ("pike", 205), ("halberd", 235), ("whip", 215),
)}
MOTIONS["bow"] = Motion("bow", 255, FLIGHT_MS, IMPACT_MS)


def _cast_style(item):
    kind = item.weapon_type if item else ""
    if kind in ("staff", "scythe"):
        return "cast_staff"
    if kind in ("wand", "rod"):
        return "cast_wand"
    if kind.startswith("focus") or kind == "scepter":
        return "cast_orb"
    return "cast_hand"


def action_motion(member, tag="attack"):
    """A lesson can request a weapon, magic, throwing, or bare-handed pose."""
    item = item_for(worn_id(member, "weapon"))
    if tag == "magic" or (tag == "attack" and item and item.basic_attack_fx in ("wand_bolt", "focus_pulse")):
        return MOTIONS[_cast_style(item)]
    if tag in ("throw", "fists"):
        return MOTIONS[tag]
    if tag not in ("attack", "weapon"):
        return None
    if item is None:
        return MOTIONS["fists"]
    kind = item.weapon_type.strip().lower()
    if kind in ("sword", "greatsword", "staff", "pike", "halberd", "bow", "whip"):
        return MOTIONS[kind]
    if kind == "scythe":
        return MOTIONS["staff"]
    if kind == "grapple":
        return MOTIONS["whip"]
    if kind == "great sword":
        return MOTIONS["greatsword"]
    if kind in ("longbow", "shortbow"):
        return MOTIONS["bow"]
    if kind in ("dagger", "knife", "shears"):
        return MOTIONS["dagger"]
    if kind == "thrown knife":
        return MOTIONS["throw"]
    if kind in ("mace", "club", "cosh"):
        return MOTIONS["mace"]
    if kind in ("wand", "rod", "scepter"):
        return MOTIONS["rod"]
    if kind in ("cutlass", "falchion", "rapier", "saber", "messer"):
        return MOTIONS["sword"]
    if kind == "spear":
        return MOTIONS["pike"]
    if kind in ("hammer", "axe", "hatchet", "boarding_axe"):
        return MOTIONS["mace"]
    return MOTIONS["fists"]


LAYER_STYLES = tuple(s for s in STYLES[1:-1] if s not in ("cast_hand", "fists"))


def _weapon_choices():
    # Include basic attacks, physical lessons and casting. Keep catalog order stable.
    choices = {style: [] for style in LAYER_STYLES}
    for key, item in CATALOG.items():
        if item.slot != "weapon":
            continue
        member = {"equipment": {"weapon": key}}
        for tag in ("attack", "weapon", "magic"):
            style = action_motion(member, tag).style
            if style in choices and key not in choices[style]:
                choices[style].append(key)
    return {"sword": SWORDS, **{s: tuple(ids) for s, ids in choices.items() if ids}}


WEAPON_CHOICES = _weapon_choices()


def sword_slot(elapsed_ms, release_ms):
    """Sample the 11 anticipation and 16 release cells on the combat clock."""
    if elapsed_ms < release_ms:
        return 19 + int(11 * max(0, elapsed_ms) / release_ms)
    follow = elapsed_ms - release_ms
    if follow < Motion.FOLLOW_THROUGH_MS:
        return 30 + int(16 * follow / Motion.FOLLOW_THROUGH_MS)
    return None


class PlayerMotionArt:
    """Load a costume's authored frames only as they are used."""

    def __init__(self, canvas, assets: Path):
        self.canvas = canvas
        self.assets = assets / "battle" / "player-motion"
        self.atlases = {}
        self.frames = {}
        self.swords = None
        self.equipment = None

    def profile(self, slot, name="Retri", job=None, *, full=False, weapon=None):
        """Body cells stay 32px for overlays. Actions use the full 80×40 cell."""
        name = name.lower()
        job = (current_job({"job": job}) or "unbound").lower()
        if job not in PROFILE_JOBS:
            job = "unbound"
        job = ONE_COSTUME.get(name, job)
        if name in PROFILE_HEROES and 19 <= slot < 46:
            if weapon not in SWORDS:
                weapon = "training_sword"
            if self.swords is None:
                self.swords = SwordLayers(self.canvas, self.assets.parent / "sword-layers")
            return self.swords.frame(name, job, slot - 19, weapon)
        if name in PROFILE_HEROES and 47 <= slot < 47 + 5 * len(STYLES[1:-1]):
            index, column = divmod(slot - 47, 5)
            style = STYLES[index + 1]
            if style in LAYER_STYLES:
                if self.equipment is None:
                    self.equipment = EquipmentLayers(self.canvas, self.assets.parent / "equipment-layers")
                return self.equipment.frame(name, job, style, column, weapon)
        key = "profile", name, job, slot, full
        if key not in self.frames:
            # Load only the compact pose sheet until this costume performs an action.
            if not full and slot in BODY_SLOTS and name in ONE_COSTUME:
                sheet = f"{name}-poses"
                w = h = 32
                x, y = 0, BODY_SLOTS.index(slot) * h
            elif not full and slot in BODY_SLOTS:
                sheet = "poses"
                w = h = 32
                x = PROFILE_JOBS.index(job) * w
                y = (PROFILE_HEROES.index(name)*len(BODY_SLOTS) + BODY_SLOTS.index(slot)) * h
            else:
                sheet = f"{name}-{job}"
                w, h = CELL_W, CELL_H
                x, y = slot % 8 * w, slot // 8 * h
            if sheet not in self.atlases:
                path = self.assets.parent / "party-profiles" / f"{sheet}.png"
                self.atlases[sheet] = tk.PhotoImage(master=self.canvas, file=str(path))
            frame = tk.PhotoImage(master=self.canvas, width=w, height=h)
            frame.tk.call(frame, "copy", self.atlases[sheet], "-from", x,y,x+w,y+h)
            self.frames[key] = frame.zoom(2)
        return self.frames[key]

    def frame(self, member, style, column=0, *, original=False):
        name = member["name"].lower()
        job = (current_job(member) or "unbound").lower()
        if not original and name in PROFILE_HEROES:
            if style == "critical":
                slot = 2
            elif style == "sword":
                slot = (19, 26, 30, 35, 42)[column]
            else:
                slot = 47 + 5 * (STYLES.index(style)-1) + column
            return self.profile(slot, name, job, weapon=worn_id(member, "weapon"))
        costume = name, job
        if costume not in self.atlases:
            path = self.assets / f"{name}-{job}.png"
            if not path.is_file():
                path = self.assets / f"{name}-unbound.png"
            self.atlases[costume] = (tk.PhotoImage(master=self.canvas, file=str(path))
                                     if path.is_file() else None)
        atlas = self.atlases[costume]
        if atlas is None:
            return None
        key = costume, style, column
        if key not in self.frames:
            row = STYLES.index(style)
            frame = tk.PhotoImage(master=self.canvas, width=CELL_W, height=CELL_H)
            frame.tk.call(frame, "copy", atlas, "-from", column*CELL_W, row*CELL_H,
                          (column+1)*CELL_W, (row+1)*CELL_H)
            self.frames[key] = frame.zoom(2)
        return self.frames[key]
