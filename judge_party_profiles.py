"""Run the 32px character checks on every live pose, weapon cell and outfit."""
from pathlib import Path
import tkinter as tk

from classes import OUTFIT_JOBS
import prepare_retri_battle as base
from prepare_party_profiles import costume_colors
from judge_unbound import inspect, read_frame, component_count
from player_motion import BODY_SLOTS, PROFILE_HEROES, PROFILE_JOBS, STYLES

BATTLE = Path(__file__).resolve().parent / "assets/battle"


def check_sheet(sheet, approved=None):
    if (sheet.width(),sheet.height()) != (640,640):
        return ["wrong atlas dimensions"]
    frames = [read_frame(sheet,i) for i in range(122)]
    issues = inspect(frames[:46], profile=True, wardrobe=approved is None)
    if approved is not None:
        for i in range(47):
            reference = read_frame(approved, i)
            # Keep the original study immutable. Only the sleeve's three
            # linen inks may change, and only where the cloth pass draws.
            if i != 46:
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
    if component_count(frames[46]) != 1:
        issues.append("KO silhouette")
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
    root.destroy()
    raise SystemExit(int(bool(failures)))


if __name__ == "__main__":
    main()
