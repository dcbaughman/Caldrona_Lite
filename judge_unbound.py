"""Check Unbound PNGs and render the exact pixels for visual review. No game imports."""
import argparse
from pathlib import Path
import tkinter as tk

BATTLE = Path(__file__).resolve().parent / "assets" / "battle"
ART = BATTLE / "unbound-preview" / "revised"
HEROES = ("retri", "temur")


def component_count(points):
    remaining = set(points)
    count = 0
    while remaining:
        count += 1
        queue = [remaining.pop()]
        while queue:
            x, y = queue.pop()
            for u in range(x-1, x+2):
                for v in range(y-1, y+2):
                    if (u, v) in remaining:
                        remaining.remove((u, v))
                        queue.append((u, v))
    return count


def read_frame(sheet, slot):
    x0, y0 = slot % 8 * 80, slot // 8 * 40
    return {(x, y): sheet.get(x0+x, y0+y) for y in range(40) for x in range(80)
            if not sheet.transparency_get(x0+x, y0+y)}


def inspect(frames, profile=False, *, wardrobe=False):
    problems = []
    for i, frame in enumerate(frames):
        if not frame:
            problems.append(f"{i}: blank")
            continue
        xs, ys = zip(*frame)
        if min(xs) < 1 or max(xs) >= 79 or min(ys) < 1 or max(ys) != 31:
            problems.append(f"{i}: edge contact or incorrect foot line")
        if i < 19 and (min(xs) < 24 or max(xs) >= 56):
            problems.append(f"{i}: outside 32px body cell")
        if component_count(frame) != 1:
            problems.append(f"{i}: detached pixels")
        if len(set(frame.values())) > 24:
            problems.append(f"{i}: palette over 24 colors")
        if i != 2 and {x for x, y in frame if y == 31} != {x for x, y in frames[0] if y == 31}:
            problems.append(f"{i}: sliding boots")
    if frames[0]:
        xs, ys = zip(*frames[0])
        if max(ys)-min(ys) != 25 or not 14 <= max(xs)-min(xs)+1 <= 20:
            problems.append("standing proportions")
        # Two separated two-pixel pupils framed by skin and eye whites.
        eyes = [x for x in range(33, 45)
                if all(frame_color == (22, 19, 41) for frame_color in
                       (frames[0].get((x, 12)), frames[0].get((x, 13))))
                and frames[0].get((x+1, 13)) == (255, 243, 204)]
        if profile:
            # One vertical eye, highlighted sclera and a flat left-facing cheek.
            if not wardrobe and max(xs)-min(xs)+1 != 14:
                problems.append("reference stance width")
            for i in (0, 1, *range(3, 19)):
                if i == 16:  # blink
                    continue
                face = frames[i]
                hits = [(x,y) for (x,y), color in face.items() if y < 19
                        and color == (24,32,96) and face.get((x,y+1)) == color
                        and face.get((x+1,y)) == (255,248,220)
                        and face.get((x-1,y)) == (248,192,136)]
                if len(hits) != 1:
                    problems.append(f"{i}: side-profile eye")
            if len(set(frames[0].values())) > (22 if wardrobe else 16):
                problems.append("reference palette budget")
        elif len(eyes) != 2 or not 3 <= eyes[1]-eyes[0] <= 5:
            problems.append("missing or merged eyes")
    if len({frozenset(f.items()) for f in frames[:3]}) != 3:
        problems.append("duplicate stance")
    if frames[0] != frames[3] or frames[3] != frames[18] or frames[19] != frames[45]:
        problems.append("idle or sword endpoint mismatch")
    for start, end, minimum in ((3, 19, 8), (19, 46, 24)):
        if len({frozenset(f.items()) for f in frames[start:end]}) < minimum:
            problems.append(f"insufficient pose variation from slot {start}")
    if frames[30] and min(x for x, y in frames[30]) > 14:
        problems.append("short contact reach")
    return problems


def paste(target, source, left, top, width, height, x, y, scale=1):
    target.tk.call(target, "copy", source, "-from", left, top, left+width, top+height,
                   "-to", x, y, "-zoom", scale, scale)


def render(sheets, background, slots, columns, scale, filename):
    width, height = 80*scale, 40*scale
    rows = (len(slots)+columns-1)//columns
    out = tk.PhotoImage(width=width*columns, height=height*rows*len(sheets))
    for j, sheet in enumerate(sheets):
        for i, slot in enumerate(slots):
            x, y = i % columns*width, (i//columns+j*rows)*height
            paste(out, background, 560-width//2, 310-height, width, height, x, y)
            paste(out, sheet, slot % 8*80, slot//8*40, 80, 40, x, y, scale)
    out.write(str(filename), format="png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--art", type=Path, default=ART)
    parser.add_argument("--review", type=Path, help="write inspection sheets here")
    parser.add_argument("--profile", action="store_true", help="check live Retri and his side-facing eye")
    args = parser.parse_args()
    if args.profile and args.art == ART:
        args.art = BATTLE / "retri-profile"
    root = tk.Tk()
    root.withdraw()
    sheets = []
    failed = False
    for name in (("retri",) if args.profile else HEROES):
        sheet = tk.PhotoImage(file=str(args.art / (name+".png")))
        if (sheet.width(), sheet.height()) != (640, 240):
            raise SystemExit(f"FAIL {name}: expected 640x240")
        sheets.append(sheet)
        errors = inspect([read_frame(sheet, i) for i in range(46)], args.profile)
        if args.profile:
            fallen = read_frame(sheet, 46)
            if component_count(fallen) != 1 or max(y for x,y in fallen) != 31:
                errors.append("invalid KO frame")
        failed |= bool(errors)
        print(name, "FAIL " + ", ".join(errors) if errors else ("PASS 47 slots" if args.profile else "PASS 46 slots"))
    if args.review:
        args.review.mkdir(parents=True, exist_ok=True)
        quarry = tk.PhotoImage(file=str(BATTLE / "crystal-quarry.png"))
        render(sheets, quarry, range(47 if args.profile else 46), 8, 2, args.review/"battle.png")
        render(sheets, quarry, (0, 1, 2, 10, 26, 30, 35, 43), 4, 6, args.review/"detail.png")
        print("Review both sheets for likeness, expression, pose clarity and sword arc.")
    root.destroy()
    raise SystemExit(int(failed))


if __name__ == "__main__":
    main()
