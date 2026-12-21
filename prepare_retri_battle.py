"""Build only Unbound Retri's profile set. Grid origins are action-cell coordinates."""
from pathlib import Path
import tkinter as tk

from prepare_unbound_preview import ATTACK, pixels, line, stamp, sword

DEST = Path(__file__).resolve().parent / "assets" / "battle" / "retri-profile"
# Single-pixel ink, amber hair, navy page coat, linen and saddle leather.
COLORS = dict(zip("kHgyGsfwdbBlciat", (
    "181420 874018 c87818 f8bb30 ffe888 c86838 f8c088 fff8dc "
    "182060 303878 5058a8 8098d0 b0b8d8 e0d8bc 984828 602830").split()))

HEAD = """
.....kk......
..kk.kykk.kk.
.kGykyGGkyyk.
kyGGGyyGyygyk
.kgyyygyygyk.
kygyggygyggyk
.kkwffsgyggk.
..kwffsggHyk.
..kskksgHkggk
..kfdwsfgkHgkk
..kfdfsfkkk..
..kffssk.....
..kkskk......
"""

# Shoulder seam and far hand are behind the raised forearm.
COAT = """
...kkkkkkk...
..kylBBbyyk..
.kgyBbbgylyk.
.kbBlbbBbbyk.
.kdbbbbdkwik.
..kaGgaatkck.
..kybbBlbyk..
..kyblbBbyk..
..kgbbbbdgk..
...kkkkkkk...
"""
ARM = """
.kkk.kbyyyk.
kBBkkbByGylk
klBBBlbkwick
kBlBBbBkwick
.kbbbkkklBck
..kkk...kkk.
"""
BOOTS = """
.kkkkkkkkk..
.klBbbBbybk.
.klBkwwlBbk.
..kkkciibBk.
.katkkdbbdk.
..kkkaygaatk
....kkkkkkkk
"""
KNEEL = """
.kkkkk...kkkk.
kwwick..kbyyk.
kiccikk.kbbbk.
.kaatk.kbwwik.
.kgtkkkkiicck.
kaatk.kccckkk.
kkkkk..kkkk...
"""


COLORS.update(z=COLORS["c"])

def portrait(x, y, blink=False, flick=False):
    stamp(x-7, y, HEAD)
    if blink:
        stamp(x-4, y+9, "fff\nkkf")
    if flick:
        stamp(x+3, y+5, "gyk\ngk.")


def glove(x, y):
    stamp(x-2, y-1, ".kkk.\nkfask\nkaatk\n.kkk.")


# The archived Retri study keeps its original linen. Live poses use the
# outfit's highlight, lit fold and base cloth, including the stitched cuff.
def sleeve(a, b, c, *, cloth=False):
    for width, color in ((2, "k"), (1, "B" if cloth else "i")):
        line(a, b, color, width)
        line(b, c, color, width)
    if cloth:
        line((b[0], b[1]+1), (c[0], c[1]+1), "b")
    line((b[0], b[1]-1), (c[0], c[1]-1), "l" if cloth else "w")
    glove(*c)
    if b[0]-c[0] >= 4:
        stamp(c[0]+2, c[1]-1, 'y\nb\nd')


CLOTH_PANEL = str.maketrans("wic", "lBb")


def pose(slot, face=portrait, draw_sword=sword, *, cloth=False):
    pixels.clear()
    phase = slot-3 if 3 <= slot < 19 else 0
    bob = int(5 <= phase <= 11)
    x, y = 40, 6+bob
    if slot == 1:
        x, y = 39, 8
    elif slot == 2:
        x, y = 38, 11
    elif slot >= 19:
        dx, dy, hand, elbow, vector = ATTACK[slot-19]
        x, y = 40+dx, 6+dy
    if slot == 2:
        stamp(31, 25, KNEEL)
    else:
        stamp(34, 25, BOOTS)
    if slot >= 19:
        line((x, y+17), (40, 26), "b", 2)
        sleeve((x-2, y+13), (x-3, y+16), (x-6, y+15), cloth=cloth)
    stamp(x-6, y+11, COAT.translate(CLOTH_PANEL) if cloth else COAT)
    face(x, y, slot == 2 or phase == 13, phase in (3,4,5))
    if slot == 1:
        sleeve((x+4, y+13), (x+1, y+16), (x-4, y+13), cloth=cloth)
        glove(x-7, y+10)
        stamp(x, y+12, ".kkkk.\nkyGGyk\nkBblyk\n.kbbk.")
    elif slot == 2:
        sleeve((x+3, y+12), (x+3, 27), (x-3, 27), cloth=cloth)
        stamp(31, 25, ".kkk.\nkwick\nkicck")
        panel = ".kkkkk.\nkyGylbk\nklBbbdk\nkwiick.\n.icck.."
        stamp(38, 22, panel.translate(CLOTH_PANEL) if cloth else panel)
        stamp(36, 27, "kaibkkkatk\n.kcdbbkatk\n.kwwickkk.\n.kciick...\n..kkkk....")
    elif slot >= 19:
        draw_sword(hand, vector)
        sleeve((x+3, y+13), elbow, hand, cloth=cloth)
        stamp(x+1, y+11, ".kkk.\nkyGyk\nklBbk\nkbbdk\n.kkk.")
    else:
        stamp(x-6, y+15, ".kkk.\n.kaak\nkastk\n.kkk.")
        stamp(x-6, y+12+int(phase in (7,8,9)), ARM.translate(CLOTH_PANEL) if cloth else ARM)
        stamp(x-6, y+17, "kakyyk...kk.\nkatkBkybbk..\n.kkkBkkkk...")
        stamp(x, y+16+int(phase in (6,7,8,9,10)), "kkklBk\nkfsaBk\nkaatkk\n.kkk..")
        stamp(x-1, y+11, "kkbyk\nbbyGyk")
        if face is portrait and phase in (1,2,3,4,5,6,7):
            stamp(x+5, y+9, "Hk")
        if phase in (10,11,12,13,14):
            stamp(x+4, y+18, "yk")
        if phase in (2,3,4):
            stamp(x+3, y+18, "ygk\ngk.")
    return pixels


def fallen(face=portrait):
    # The face rotates with the body. Leave two pixels between fringe and cell edge.
    pixels.clear()
    face(40, 6, blink=True)
    hair = {(26+y-6, 31-(x-33)): c for (x,y),c in pixels.items()}
    pixels.clear()
    stamp(36, 23, """
...kkkkkk...kkkk..
..kybbbykk.kwayk..
.klbbgbBbk.kwack..
kyBbbyBBbdkccatk..
kBblgaadbbkiiatkk.
kbblgaabbbkwckatk.
kiickgyybbkcikatk.
kwwckdbbbbdkckttk.
kkkkkkkkkkkkkkkkk.
""")
    pixels.update(hair)
    stamp(37, 28, "kkkkiickkk\nkaatwwickk\nktatccck..\nkkkkkkk...")
    return pixels


def equipment_sheet(battle, folder):
    """Reuse the original hand, weapon and effect layers for other weapon families.

    The old renderer stamped a fixed 13-row head at an integer pose offset.
    Locate that stamp by its exact colors. Pixels painted over it by foreground
    weapons or hands stay intact.
    """
    source = tk.PhotoImage(file=str(battle/"retri-v2.png"))
    sheet = tk.PhotoImage(file=str(battle/"player-motion"/"retri-unbound.png"))
    mask = {(x,y): source.get(x,y) for x in range(32) for y in range(13)
            if not source.transparency_get(x,y) and (y < 12 or x < 17)}
    pixels.clear()
    portrait(16, 2)
    for row in range(1,16):
        for column in range(5):
            left, top = column*80, row*40
            def position_score(pos):
                dx, dy = pos
                return sum(region.get((dx+x,dy+y)) == color for (x,y),color in mask.items())
            region = {(x,y): sheet.get(left+x,top+y) for x in range(20,57) for y in range(22)
                      if not sheet.transparency_get(left+x, top+y)}
            pos = max(((x,y) for x in range(18,29) for y in range(3,10)), key=position_score)
            if position_score(pos) < len(mask)*.3:
                raise ValueError(f"Check head placement in row {row} column {column}")
            dx, dy = pos
            for x,y in mask.keys() | pixels.keys():
                old = region.get((dx+x,dy+y))
                if old is not None and old != mask.get((x,y)):
                    continue
                point = left+dx+x, top+dy+y
                if (x,y) in pixels:
                    sheet.put("#"+COLORS[pixels[x,y]], point)
                else:
                    sheet.transparency_set(*point, True)
    sheet.write(str(folder/"equipment.png"), format="png")



def build(folder=DEST, battle=DEST.parent):
    folder.mkdir(exist_ok=True, parents=True)
    root = tk.Tk()
    root.withdraw()
    sheet = tk.PhotoImage(width=640, height=240)
    for slot in range(47):
        for (x,y),color in (fallen() if slot == 46 else pose(slot)).items():
            assert 0 < x < 79 and 0 < y <= 31, (slot,x,y)
            sheet.put("#"+COLORS[color], (slot%8*80+x, slot//8*40+y))
    sheet.write(str(folder / "retri.png"), format="png")
    for slot, name in ((0, "standing"), (1, "guard"), (46, "fainted")):
        x, y = slot%8*80+24, slot//8*40+4
        image = tk.PhotoImage(width=32, height=32)
        image.tk.call(image, "copy", sheet, "-from", x,y,x+32,y+32)
        image.write(str(folder/(name+".png")), format="png")
    equipment_sheet(battle, folder)
    root.destroy()


if __name__ == "__main__":
    build()
