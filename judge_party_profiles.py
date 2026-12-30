"""Run the 32px character checks on every live pose, weapon cell and outfit."""
from pathlib import Path
import tkinter as tk

from classes import OUTFIT_JOBS
import prepare_retri_battle as base
from prepare_party_profiles import costume_colors, primary
from judge_unbound import inspect, read_frame, component_count
from player_motion import BODY_SLOTS, ONE_COSTUME, PROFILE_HEROES, PROFILE_JOBS, STYLES

BATTLE = Path(__file__).resolve().parent / "assets/battle"


def check_fallen(frame):
    """KO cells have their own baseline and a wider footprint than standing poses."""
    issues = []
    if component_count(frame) != 1:
        issues.append("KO silhouette")
    if any(not (24 <= x < 56 and 4 <= y <= 31) for x,y in frame):
        issues.append("KO outside body crop")
    # Seen from above, the hand lies closest to the viewer and the boots
    # recede up the floor. A straight baseline makes everyone lie in profile.
    for left, right, low, high, part in ((26, 34, 29, 31, "head"), (35, 41, 31, 31, "hand"),
                                         (46, 54, 25, 28, "boots")):
        bottom = max((y for x, y in frame if left <= x < right), default=0)
        if not low <= bottom <= high:
            issues.append(f"KO {part} at row {bottom}")
    if not 17 <= min((y for x,y in frame), default=0) <= 19:
        issues.append("KO height")
    outline = tuple(bytes.fromhex(base.COLORS["k"]))
    if any(color != outline and any((x+dx, y+dy) not in frame
                                    for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)))
           for (x,y), color in frame.items()):
        issues.append("KO open outline")
    if len(set(frame.values())) > 24:
        issues.append("KO palette")
    return issues


def check_sheet(sheet, approved=None):
    if (sheet.width(),sheet.height()) != (640,640):
        return ["wrong atlas dimensions"]
    frames = [read_frame(sheet,i) for i in range(122)]
    issues = inspect(frames[:46], profile=True, wardrobe=approved is None)
    if approved is not None:
        # The archived study predates the new KO drawings. Check those against
        # the authored poses below, leaving the original study untouched.
        for i in range(46):
            reference = read_frame(approved, i)
            # Keep the original study immutable. Only the sleeve's three
            # linen inks may change, and only where the cloth pass draws.
            original = base.pose(i).copy()
            for point, ink in base.pose(i, cloth=True).items():
                if original.get(point) == ink:
                    continue
                if original.get(point) not in ("w", "i", "c") or ink not in "lBb":
                    issues.append(f"unexpected sleeve edit at {i} {point}")
                    continue
                reference[point] = tuple(bytes.fromhex(base.COLORS[ink]))
            if frames[i] != reference:
                issues.append(f"Unbound Retri changed at {i}")
    issues.extend(check_fallen(frames[46]))
    for slot in (0,1,2,*range(3,19),46):
        if any(not (24 <= x < 56 and 4 <= y < 36) for x,y in frames[slot]):
            issues.append(f"body crop {slot}")
    for i,frame in enumerate(frames[46:],46):
        if not frame or not any(y == 31 for x,y in frame):
            issues.append(f"no ground contact {i}")
        if any(x in (0,79) or y > 31 for x,y in frame):
            issues.append(f"clipping {i}")
    for index,style in enumerate(STYLES[1:-1]):
        start = 47 + index*5
        if len({frozenset(frame.items()) for frame in frames[start:start+5]}) < 3:
            issues.append(f"{style} lacks distinct poses")
    return issues


def main():
    root = tk.Tk()
    root.withdraw()
    approved = tk.PhotoImage(file=str(BATTLE/"retri-profile/retri.png"))
    poses = tk.PhotoImage(file=str(BATTLE/"party-profiles/poses.png"))
    failures = 0
    for name in ("retri","temur"):
        for job in ("Unbound",*OUTFIT_JOBS):
            path = BATTLE / "party-profiles" / f"{name}-{job.lower()}.png"
            sheet = tk.PhotoImage(file=str(path))
            errors = check_sheet(sheet,approved if (name,job)==("retri","Unbound") else None)
            expected = {pt: tuple(bytes.fromhex(code[1:])) for pt, code in primary(name.title(), job, 46).items()}
            if read_frame(sheet, 46) != expected:
                errors.append("KO differs from source")
            # At release both forearms cross the same three rows in front of the chest.
            colors = costume_colors(job)
            contact = read_frame(sheet, 30)
            if any(contact.get((33,y)) != tuple(bytes.fromhex(colors[ink]))
                   for y, ink in enumerate("lBb", 19)):
                errors.append("sleeve does not match outfit at contact")
            for slot in BODY_SLOTS:
                left = PROFILE_JOBS.index(job.lower()) * 32
                top = (PROFILE_HEROES.index(name)*len(BODY_SLOTS) + BODY_SLOTS.index(slot)) * 32
                small = {(x+24,y+4): poses.get(left+x,top+y) for x in range(32) for y in range(32)
                         if not poses.transparency_get(left+x,top+y)}
                if small != read_frame(sheet,slot):
                    errors.append(f"compact crop {slot}")
            print(path.stem, ", ".join(errors) if errors else "PASS")
            failures += bool(errors)
    for name, job in ONE_COSTUME.items():
        folder = BATTLE / "party-profiles"
        small = tk.PhotoImage(file=str(folder / f"{name}-poses.png"))
        y0 = BODY_SLOTS.index(46)*32
        frame = {(x+24,y+4): small.get(x,y0+y) for x in range(32) for y in range(32)
                 if not small.transparency_get(x,y0+y)}
        errors = check_fallen(frame)
        for suffix in (job, "unbound"):
            if read_frame(tk.PhotoImage(file=str(folder / f"{name}-{suffix}.png")), 46) != frame:
                errors.append(f"KO compact crop {suffix}")
        print(name, ", ".join(errors) if errors else "PASS")
        failures += bool(errors)
    root.destroy()
    raise SystemExit(int(bool(failures)))


if __name__ == "__main__":
    main()
