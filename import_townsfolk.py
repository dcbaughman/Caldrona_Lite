"""Bring generated characters into Windehus.

    python import_townsfolk.py               everything waiting in assets/town/people
    python import_townsfolk.py smith baker   just these
    python import_townsfolk.py --brief       write the brief and the style reference again
    python import_townsfolk.py --stand-in    make Harl's stand-in again, out of Bram's sheet

Save each generated picture in assets/town/people as <key>.png, and a portrait, if there is one, as
<key>-portrait.png (webp and jpg work too). The keys are townsfolk.PEOPLE's: smith, baker, and so on.
Somebody whose finished 144 x 96 sheet is already in assets/field-cast needs none of this.

A sprite picture may hold, on a transparent or a plain flat background and at any size:
    3 figures     front, facing left, back (facing right is the left one mirrored): what the brief asks for
    4 figures     front, left, right, back
    12, 16 or 36  a walking sheet, a row each for down, left, right, up, with 3, 4 or 9 poses across
Each figure is cut out, brought down to the game's 16 x 24 cell by taking the commonest colour under
each pixel, stood on the cell's bottom row, and given the cast's dark outline if it lost its own. The
result goes to assets/field-cast/<key>.png and shows up in town the next time the game starts.
A portrait is cropped square, brought to 128 x 128 and set on the cast's teal.

preview.png, beside the originals, shows everyone imported so far next to Korward and Merren.
"""
from collections import Counter
from math import cos, tau
from pathlib import Path
import sys

import pygame

import townsfolk

ROOT = Path(__file__).resolve().parent / "assets"
PEOPLE = ROOT / "town" / "people"
CELL_W, CELL_H, COLUMNS = 16, 24, 9
WAYS = ("down", "left", "right", "up")
INK = (24, 20, 32)
TEAL = (0x00, 0x7E, 0x80)
WORK = 900                          # a picture bigger than this across is thinned out first; it's plenty
KINDS = (".png", ".webp", ".jpg", ".jpeg")


class CannotUse(ValueError):
    """The picture isn't something this can read; the message says what to change."""


def lum(c):
    return .3 * c[0] + .59 * c[1] + .11 * c[2]


def far(a, b):
    return sum((p - q) ** 2 for p, q in zip(a, b)) ** .5


# --- reading a picture ---------------------------------------------------------------------------------
class Picture:
    """A generated picture as rows of colours, with None for its background."""

    def __init__(self, path, keep_ground=False):
        image = pygame.image.load(str(path))
        w, h = image.get_size()
        thin = max(1, -(-max(w, h) // WORK))
        if thin > 1 and not (w % 144 == 0 and h % 96 == 0 and w // 144 == h // 96):
            image = pygame.transform.scale(image, (w // thin, h // thin))
        self.w, self.h = w, h = image.get_size()
        raw = pygame.image.tobytes(image, "RGBA")
        self.px = [[raw[(y * w + x) * 4:(y * w + x) * 4 + 4] for x in range(w)] for y in range(h)]
        rim = [self.px[y][x] for x in range(w) for y in (0, h - 1)] + [self.px[y][x] for y in range(h) for x in (0, w - 1)]
        self.clear = sum(p[3] < 128 for p in rim) > len(rim) * .5
        self.ground = None
        if not self.clear:
            shades = Counter((p[0] >> 4, p[1] >> 4, p[2] >> 4) for p in rim)
            common = shades.most_common(1)[0][0]
            near = [p for p in rim if (p[0] >> 4, p[1] >> 4, p[2] >> 4) == common]
            self.ground = tuple(sum(p[i] for p in near) // len(near) for i in range(3))
            self.plain = sum(far(p, self.ground) < 60 for p in rim) / len(rim)
        self._lift_ground()

    def _lift_ground(self):
        w, h, px = self.w, self.h, self.px
        if self.clear:
            self.px = [[tuple(p[:3]) if p[3] >= 128 else None for p in row] for row in px]
            return
        near = lambda x, y, reach: far(px[y][x], self.ground) < reach
        gone = [[False] * w for _ in range(h)]
        todo = [(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)]
        todo = [t for t in todo if near(*t, 74)]
        for x, y in todo:
            gone[y][x] = True
        while todo:
            x, y = todo.pop()
            for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= a < w and 0 <= b < h and not gone[b][a] and near(a, b, 74):
                    gone[b][a] = True
                    todo.append((a, b))
        # and the same flat colour showing between an arm and a body
        self.px = [[None if gone[y][x] or near(x, y, 26) else tuple(px[y][x][:3]) for x in range(w)] for y in range(h)]


def runs(filled, gap):
    """Stretches of True in a list, joined across gaps of up to `gap`: [(start, stop)]."""
    out, start, quiet = [], None, 0
    for i, on in enumerate([*filled, *[False] * (gap + 1)]):
        if on:
            start, quiet = (i if start is None else start), 0
        elif start is not None:
            quiet += 1
            if quiet > gap:
                out.append((start, i - quiet + 1))
                start = None
    return out


def figures(pic):
    """The figures in a picture, as rows of boxes (left, top, right, bottom), top row first."""
    filled = [[p is not None for p in row] for row in pic.px]
    rows = []
    speck = max(2, pic.w // 300)
    bands = runs([sum(row) > speck for row in filled], max(1, pic.h // 160))
    for top, bottom in bands:
        across = [any(filled[y][x] for y in range(top, bottom)) for x in range(pic.w)]
        boxes = []
        for left, right in runs(across, max(1, pic.w // 200)):
            lines = [y for y in range(top, bottom) if any(filled[y][left:right])]
            boxes.append((left, lines[0], right, lines[-1] + 1))
        rows.append(boxes)
    areas = [(r - l) * (b - t) for row in rows for l, t, r, b in row]
    if not areas:
        raise CannotUse("I can't find anybody in it. Is the figure on a transparent or plain flat background?")
    rows = [[box for box in row if (box[2] - box[0]) * (box[3] - box[1]) > max(areas) * .12] for row in rows]
    return [row for row in rows if row]


def poses(pic):
    """{way: [boxes]}: a standing pose first, then a walk if the picture has one; and which are mirrored."""
    if pic.w % 144 == 0 and pic.h % 96 == 0 and pic.w // 144 == pic.h // 96:          # already on the game's grid
        k = pic.w // 144
        grid = [[(c * 16 * k, r * 24 * k, (c + 1) * 16 * k, (r + 1) * 24 * k) for c in range(9)] for r in range(4)]
        return dict(zip(WAYS, grid)), False, True
    rows = figures(pic)
    shape = [len(row) for row in rows]
    flat = [box for row in rows for box in row]
    if len(rows) == 4 and len(set(shape)) == 1 and shape[0] in (3, 4, 9):
        return dict(zip(WAYS, rows)), False, False
    if len(flat) == 3:
        front, left, back = flat
        return {"down": [front], "left": [left], "right": [left], "up": [back]}, True, False
    if len(flat) == 4:
        return dict(zip(WAYS, ([box] for box in flat))), False, False
    if len(flat) == 1:
        return {way: flat for way in WAYS}, False, False
    raise CannotUse(f"I found {len(flat)} figures ({' + '.join(map(str, shape))} by row). It needs 3 in a row (front, facing "
                    "left, back), 4 (front, left, right, back), or a walking sheet of 4 rows.")


# --- bringing a figure down to size ---------------------------------------------------------------------
def outline_depth(pic, box):
    """How thick the figure's own dark outline is, in the picture's pixels (0 if it hasn't one)."""
    left, top, right, bottom = box
    found = []
    for y in range(top, bottom, max(1, (bottom - top) // 40)):
        row = [x for x in range(left, right) if pic.px[y][x] is not None]
        if not row:
            continue
        n = 0
        while n < len(row) and lum(pic.px[y][row[n]]) < 62:
            n += 1
        found.append(n)
    return sorted(found)[len(found) // 2] if found else 0


def pixel_size(pic, boxes):
    """How big one of the picture's own drawn pixels is, and how sure of it (0 to 1). Pixel art blown up
    by a generator changes colour only along the lines of a hidden grid, and each figure is a whole
    number of its cells tall, so try each number that could be the game's size and see which one the
    changes of colour fall in step with."""
    def changes(box):
        left, top, right, bottom = box
        differ = lambda a, b: (a is None) != (b is None) or a is not None and far(a, b) > 54
        across = Counter(x - left for y in range(top, bottom, 2) for x in range(left + 1, right) if differ(pic.px[y][x - 1], pic.px[y][x]))
        down = Counter(y - top for x in range(left, right, 2) for y in range(top + 1, bottom) if differ(pic.px[y - 1][x], pic.px[y][x]))
        return across, down

    steps = [axis for box in boxes for axis in changes(box)]
    total = sum(sum(axis.values()) for axis in steps)
    tallest = max(b - t for _, t, _, b in boxes)
    if not total or tallest < 60:
        return 0, 0
    fit = lambda k: sum(n * cos(tau * at / k) for axis in steps for at, n in axis.items()) / total
    return max(((tallest / cells, fit(tallest / cells)) for cells in range(17, 25)), key=lambda t: t[1])


def reduce(pic, box, scale, wide, tall):
    """The figure in `box` as {(x, y): colour} in a wide x tall cell, standing in the middle of its foot.
    Each pixel takes the commonest colour under it."""
    left, top, right, bottom = box
    w, h = min(wide, max(1, round((right - left) / scale))), min(tall, max(1, round((bottom - top) / scale)))
    out = {}
    for y in range(h):
        y0, y1 = top + (bottom - top) * y / h, top + (bottom - top) * (y + 1) / h
        for x in range(w):
            x0, x1 = left + (right - left) * x / w, left + (right - left) * (x + 1) / w
            under = [pic.px[b][a] for b in range(int(y0), max(int(y0) + 1, int(y1))) for a in range(int(x0), max(int(x0) + 1, int(x1)))
                     if b < pic.h and a < pic.w]
            there = [p for p in under if p is not None]
            if len(there) * 2 <= len(under):
                continue
            bins = Counter((p[0] >> 5, p[1] >> 5, p[2] >> 5) for p in there)
            best = bins.most_common(1)[0][0]
            same = [p for p in there if (p[0] >> 5, p[1] >> 5, p[2] >> 5) == best]
            out[x + (wide - w) // 2, y + tall - h] = tuple(sum(p[i] for p in same) // len(same) for i in range(3))
    return out


def settle(cells):
    """Fold near-identical colours together across every pose, so the sprite has a pixel artist's few."""
    use = Counter(c for cell in cells for c in cell.values())
    kept, into = [], {}
    for colour, _ in use.most_common():
        near = min(kept, key=lambda k: far(k, colour), default=None)
        if near is not None and far(near, colour) < 26:
            into[colour] = near
        else:
            kept.append(colour)
            into[colour] = colour
    return [{spot: into[c] for spot, c in cell.items()} for cell in cells], len(kept)


def sheet(pic):
    """The game's 9 x 4 sheet from a picture, and a word or two about how it went."""
    ways, mirrored, on_grid = poses(pic)
    boxes = [box for way in WAYS for box in ways[way]]
    notes = []
    if on_grid:
        k = pic.w // 144
        cells = [{(x, y): pic.px[box[1] + y * k + k // 2][box[0] + x * k + k // 2] for y in range(24) for x in range(16)
                  if pic.px[box[1] + y * k + k // 2][box[0] + x * k + k // 2] is not None} for box in boxes]
    else:
        tallest = max(b - t for _, t, _, b in boxes)
        widest = max(r - l for l, _, r, _ in boxes)
        lines = [outline_depth(pic, box) for box in boxes]
        own = sorted(lines)[len(lines) // 2] >= tallest / 24 * .55         # thick enough to come through as a pixel
        wide, tall = (16, 24) if own else (14, 22)
        scale = max(tallest / tall, widest / wide)
        cell, sure = pixel_size(pic, boxes)
        if sure > .35 and round(tallest / cell) <= tall and round(widest / cell) <= wide:
            scale = cell                                                   # it already is the game's size: read it as drawn
        if tallest / scale < tall * .8:
            notes.append("it's wide for its height (a hat, a stick or arms held out), so it comes out a little short")
        front = ways["down"][0]
        if (front[2] - front[0]) / (front[3] - front[1]) < .44:
            notes.append("it's slim beside the cast; ask for chibi proportions, with the head about half the height")
        cells = [reduce(pic, box, scale, wide, tall) for box in boxes]
        if not own:
            ringed = []
            for cell in cells:
                cell = {(x + 1, y + 1): c for (x, y), c in cell.items()}
                ring = {(x + dx, y + dy) for x, y in cell for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - set(cell)
                ringed.append(cell | {spot: INK for spot in ring if 0 <= spot[0] < 16 and 0 <= spot[1] < 24})
            cells = ringed
        cells, colours = settle(cells)
        if colours > 40:
            notes.append(f"it has {colours} colours where the cast has about 20; ask for a limited palette and no shading")
    counts = [len(ways[way]) for way in WAYS]
    split, i = {}, 0
    for way, n in zip(WAYS, counts):
        split[way], i = cells[i:i + n], i + n
    if mirrored:
        split["right"] = [{(15 - x, y): c for (x, y), c in cell.items()} for cell in split["right"]]
    out = pygame.Surface((CELL_W * COLUMNS, CELL_H * 4), pygame.SRCALPHA)
    for row, way in enumerate(WAYS):
        have = split[way]
        order = {1: [0] * 9, 3: [1, 0, 0, 1, 1, 2, 2, 1, 1], 4: [0, 1, 1, 2, 2, 3, 3, 0, 0], 9: list(range(9))}[len(have)]
        for column, n in enumerate(order):
            cell = have[n]
            drop = 23 - max((y for _, y in cell), default=23)              # boots on the bottom row
            for (x, y), colour in cell.items():
                if 0 <= x < 16 and 0 <= y + drop < 24:
                    out.set_at((column * CELL_W + x, row * CELL_H + y + drop), colour)
    found = {1: "standing", 3: "a 3-step walk", 4: "a 4-step walk", 9: "a full walk"}[len(split["down"])]
    if len(boxes) == 4 and len(set(boxes)) == 1:
        notes.append("only a front view, so they'll face front whichever way they turn")
    return out, found, notes


def portrait(path):
    """A portrait at 128 x 128 on the cast's teal."""
    pic = Picture(path)
    side = min(pic.w, pic.h)
    left, top = (pic.w - side) // 2, 0 if pic.h > pic.w else (pic.h - side) // 2
    out = pygame.Surface((128, 128))
    out.fill(TEAL)
    for y in range(128):
        for x in range(128):
            p = pic.px[top + int((y + .5) * side / 128)][left + int((x + .5) * side / 128)]
            if p is not None:
                out.set_at((x, y), p)
    notes = [] if pic.clear or pic.plain > .55 else ["its background isn't one flat colour, so some of it is still showing"]
    return out, notes


# --- the folder ---------------------------------------------------------------------------------------------
def waiting(folder, name):
    return next((folder / f"{name}{kind}" for kind in KINDS if (folder / f"{name}{kind}").is_file()), None)


def preview(folder, cast):
    """Everyone imported so far, at the game's own size on the market square, beside two of the cast."""
    names = ["korward", "merren"] + [p.key for p in townsfolk.PEOPLE if (cast / f"{p.key}.png").is_file()]
    square = pygame.image.load(str(ROOT / "town" / "ground-flag.png"))
    out = pygame.Surface((len(names) * 48 + 48, 4 * 64 + 16))
    tile = pygame.transform.scale(square.subsurface((15 * 16, 0, 16, 256)), (48, 768))
    for x in range(0, out.get_width(), 48):
        out.blit(tile, (x, 0))
    for i, name in enumerate(names):
        art = pygame.image.load(str(cast / f"{name}.png"))
        for row in range(4):
            out.blit(pygame.transform.scale(art.subsurface((0, row * 24, 16, 24)), (32, 48)), (i * 48 + 32, row * 64 + 12))
    pygame.image.save(out, str(folder / "preview.png"))


def bring_in(folder=PEOPLE, cast=ROOT / "field-cast", faces=ROOT / "portraits" / "cast", keys=None, say=print):
    """Import whatever is waiting. Returns the keys that came in."""
    done = []
    known = {p.key for p in townsfolk.PEOPLE}
    for stray in sorted(f.stem for f in folder.iterdir() if f.suffix.lower() in KINDS) if folder.is_dir() else ():
        if stray.removesuffix("-portrait") not in known and stray not in ("preview", "style-reference"):
            say(f"  {stray}: I don't know who that is. The names are {', '.join(p.key for p in townsfolk.PEOPLE)}.")
    for person in townsfolk.PEOPLE:
        if keys and person.key not in keys:
            continue
        art, face = waiting(folder, person.key), waiting(folder, f"{person.key}-portrait")
        for path, make, home in ((art, lambda f: sheet(Picture(f)), cast), (face, lambda f: (*portrait(f), None), faces)):
            if path is None:
                continue
            try:
                picture, *rest = make(path)
            except CannotUse as why:
                say(f"  {path.name}: not imported. {why}")
                continue
            pygame.image.save(picture, str(home / f"{person.key}.png"))
            found, notes = (rest[0], rest[1]) if home is cast else ("portrait", rest[0])
            say(f"  {path.name}: in ({found})." + "".join(f" Note: {note}." for note in notes))
            if person.key not in done:
                done.append(person.key)
        if art is None and face is None and keys:
            say(f"  {person.key}: nothing waiting in {folder}.")
    if done:
        preview(folder, cast)
    return done


# --- the brief for the generator ------------------------------------------------------------------------------
SPRITE_PROMPT = (
    "Create one sprite sheet of a single character for an existing 16-bit JRPG. The attached image is the STYLE REFERENCE "
    "only: match its pixel size, chibi proportions (the head is about half of the height), near-black outline one pixel "
    "thick, small square colour clusters and limited palette, but draw a new person. Show the SAME character exactly three "
    "times in one row, evenly spaced, all the same height, standing still with arms at their sides: first facing the viewer, "
    "then in full profile facing LEFT, then seen from behind. The character is {looks}. Design it as a native sprite 16 pixels "
    "wide and 24 pixels tall, enlarged with nearest-neighbour. No gradients, no anti-aliasing, no ground, no shadow, no text, "
    "no extra poses. Flat plain magenta #FF00FF background, with clear empty space round each figure.")
PORTRAIT_PROMPT = (
    "Create a single square dialogue portrait for an existing retro JRPG. The attached portrait is the approved ART STYLE "
    "reference only: match its pixel size, confident dark outline, crisp stepped pixel clusters, rich controlled 16-bit "
    "shading, shoulder framing and three-quarter face flow, but draw a new person. The character is {looks}. Head and "
    "shoulders fill the frame, facing toward the viewer's right. Native 128x128 pixel-art look enlarged with "
    "nearest-neighbour, no watercolour or photoreal shading. Solid teal #007E80 background, no text, no frame, one portrait only.")
PLACES = {"innkeep": "by the stairs in the inn", "bartender": "behind the bar in the inn", "smith": "behind the counter at the weaponsmith's",
          "shopkeeper_f": "behind the counter at the armourer's", "shopkeeper_m": "behind the counter in General Goods",
          "quest_giver": "on the square, by the well", "greengrocer": "by the red stall", "cheesemonger": "by the blue stall", "neighbour": "at the well", "elder": "beside the bench on the square",
          "baker": "between her oven and her table, in the inn's yard", "child": "watching the sheep-birds through the fence",
          "shepherd": "between the south road and the sheep-bird pen", "seamstress": "outside the cottage on the ridge",
          "millhand": "on the lane by the windmill", "fiddler": "beside the tables on the right in the inn",
          "fenn": "at his bench on the towpath, across from the port's steam crane",
          "emeric": "in the red house on the mill ridge, and on the west road, riding"}


def reference(folder=PEOPLE, cast=ROOT / "field-cast"):
    """Four of the cast laid out the way the brief asks for: front, left, back, on magenta."""
    k, names = 12, ("merren", "korward", "miller", "hesk")
    out = pygame.Surface((3 * 26 * k, len(names) * 30 * k))
    out.fill((255, 0, 255))
    for row, name in enumerate(names):
        art = pygame.image.load(str(cast / f"{name}.png"))
        for column, way in enumerate((0, 1, 3)):
            figure = pygame.transform.scale(art.subsurface((0, way * 24, 16, 24)), (16 * k, 24 * k))
            out.blit(figure, ((column * 26 + 5) * k, (row * 30 + 3) * k))
    pygame.image.save(out, str(folder / "style-reference.png"))


# Harl until smith.png comes in: Bram's own sheet in Harl's colours. Hair and beard black, the shirt dark grey with
# its sleeves up, the apron scorched brown leather.
AS_HARL = {(146, 118, 114): (78, 78, 94), (98, 76, 80): (52, 52, 66), (60, 48, 58): (38, 36, 48), (32, 26, 36): (28, 24, 34),
           (168, 120, 100): (128, 132, 144), (110, 66, 58): (88, 92, 104), (66, 40, 38): (60, 62, 74), (36, 24, 26): (40, 40, 50),
           (208, 196, 170): (116, 74, 46), (246, 238, 220): (146, 96, 58), (224, 216, 188): (146, 96, 58), (176, 184, 216): (88, 54, 38)}


# Emeric until emeric.png comes in: Orrin's sheet, with the hat and the cloak maroon and the silver hair gone dark.
AS_EMERIC = {(124, 164, 222): (206, 96, 96), (56, 86, 150): (150, 44, 58), (34, 50, 98): (106, 30, 44), (20, 28, 56): (60, 18, 30),
             (168, 164, 188): (118, 112, 124), (110, 107, 130): (72, 62, 70), (60, 58, 76): (44, 36, 44)}


def rider_stand_in(cast=ROOT / "field-cast"):
    """Write emeric-stand-in.png. Bringing in an emeric.png of his own puts it out of a job."""
    out = pygame.image.load(str(cast / "quest_giver.png")).copy()
    for y in range(out.get_height()):
        for x in range(out.get_width()):
            r, g, b, a = out.get_at((x, y))
            if a:
                out.set_at((x, y), (*AS_EMERIC.get((r, g, b), (r, g, b)), a))
    pygame.image.save(out, str(cast / "emeric-stand-in.png"))
    return out


def stand_in(cast=ROOT / "field-cast"):
    """Write smith-stand-in.png. Bringing in a smith.png of his own puts it out of a job."""
    art = pygame.image.load(str(cast / "bartender.png"))
    out = art.copy()
    for y in range(art.get_height()):
        for x in range(art.get_width()):
            r, g, b, a = art.get_at((x, y))
            colour = AS_HARL.get((r, g, b), (r, g, b))
            u, v, row = x % 16, y % 24, y // 24
            if row in (0, 3) and v in (16, 17) and not 4 < u < 12 and (r, g, b) in ((66, 40, 38), (36, 24, 26)):
                colour = (248, 192, 136) if (r, g, b) == (66, 40, 38) else (200, 104, 56)      # bare forearms
            if a:
                out.set_at((x, y), (*colour, a))
    pygame.image.save(out, str(cast / "smith-stand-in.png"))
    return out


def brief(folder=PEOPLE):
    lines = ["# People for Windehus", "",
             f"{len(townsfolk.PEOPLE)} people live in town or work along the road. Their field sheets are in "
             "`assets/field-cast` and dialogue portraits in `assets/portraits/cast`. Each pair uses the same key.", "",
             "Edit `prepare_field_cast.py` to change a hand-drawn walk cycle. To import replacement art from outside the game, follow these steps.", "",
             "1. In your generator, attach `style-reference.png` from this folder and paste a sprite prompt from below.",
             "2. Save the result in this folder under the name given, such as `smith.png`.",
             "3. From the project folder, run `.venv-py312\\Scripts\\python.exe import_townsfolk.py`, then look at `preview.png` here. "
             "It says in plain words if a picture can't be used, and why.",
             "4. Close and reopen the game.", "",
             "Portraits are optional: without one, they talk with no picture. For a portrait, attach `assets/portraits/cast/merren.png` "
             "or `korward.png` as the reference, and save it as `smith-portrait.png`.", "",
             "A transparent background works as well as magenta. If a generator prefers whole walking sheets, those work too: four rows "
             "(down, left, right, up) of 3, 4 or 9 poses.", "",
             "| Save as | Who | Where they stand | Sprite |", "|---|---|---|---|"]
    have = {p.key for p in townsfolk.PEOPLE if (ROOT / "field-cast" / f"{p.key}.png").is_file()}
    lines += [f"| `{p.key}.png` | {p.name} | {PLACES[p.key]} | {'in the game' if p.key in have else 'wanted (a stand-in serves until then)' if townsfolk.sheet(ROOT, p.key) else 'wanted'} |" for p in townsfolk.PEOPLE]
    for p in sorted(townsfolk.PEOPLE, key=lambda p: p.key in have):
        lines += ["", f"## {p.name}", ""]
        if p.key not in have:
            lines += [f"Sprite, `{p.key}.png`:", "", "```text", SPRITE_PROMPT.format(looks=p.looks), "```", ""]
        lines += [f"Portrait, `{p.key}-portrait.png`:", "", "```text", PORTRAIT_PROMPT.format(looks=p.looks), "```"]
    lines += ["", "What they say, and where they stand, is in `townsfolk.py`. This file is written from it by "
              "`python import_townsfolk.py --brief`.", ""]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "README.md").write_text("\n".join(lines), encoding="utf-8")


def main(args):
    pygame.init()
    if "--brief" in args:
        brief()
        reference()
        print("Wrote the brief and the style reference to", PEOPLE)
        return
    if "--stand-in" in args:
        stand_in()
        rider_stand_in()
        print("Harl's and Emeric's stand-ins are in", ROOT / "field-cast")
        return
    unknown = [a for a in args if a not in townsfolk.BY_KEY]
    if unknown:
        print("I don't know", ", ".join(unknown) + ". The names are", ", ".join(townsfolk.BY_KEY))
        return
    print("Looking in", PEOPLE)
    done = bring_in(keys=args or None)
    if "emeric" in done:                                     # and into the saddle
        import prepare_rider
        prepare_rider.draw()
    print(f"{len(done)} came in. See preview.png in that folder, then reopen the game." if done else
          "Nobody new came in. Save a picture there as, say, smith.png, and run this again.")


if __name__ == "__main__":
    main(sys.argv[1:])
