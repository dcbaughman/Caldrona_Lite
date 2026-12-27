"""Draw everybody who walks the field, a tile wide and a tile and a half tall.

Party art and the shared walk are in field_stride.py. The townspeople, miners and
travelers below keep their own faces, tunics, armor and colors. Sheets face down,
left, right and up with one resting pose and a full stride per direction.
"""
from pathlib import Path

import field_stride
import prepare_dregs as dregs
from field_actors import HEIGHT, PHASES
from prepare_party_profiles import CLOTH, png

OUT = Path(__file__).resolve().parent / "assets" / "field-cast"
# The battle palette: ink, skin, gloves and boots, trousers.
FIX = dict(k="181420", w="fff8dc", f="f8c088", s="c86838", t="8c4438", u="182060",
           o="984828", r="602830", g="c87818", Y="f8bb30", n="b0b8d8", C="e0d8bc",
           **{"5": "201e28", "6": "343440", "7": "4c4e5c", "8": "747888", "9": "4f86c8", "0": "2c4a80"})

def part(top, art):
    """Read a drawing whose first line is row `top`. A dot is clear."""
    out = {}
    for j, row in enumerate(art.strip("\n").split("\n")):
        assert len(row) == 16, (len(row), row)
        for i, ink in enumerate(row):
            if ink != ".": out[i, top+j] = ink
    return out
mirror = lambda p: {(15-x, y): i for (x, y), i in p.items()}

# Front and back clothing for the field NPCs.
BASE = {}
BASE["torso","down"] = part(12, """
...kbkk..kkbk...
..kkybkkkkbykk..
...kBlBkkBBbk...
...kbBlBBBbdk...
...kdbBBBbddk...
...kkyykyykkk...
...kbbkGykbdk...
...kBbdkkbbdk...
...kBbk..kbdk...
""")
BASE["torso","up"] = part(12, """
...kbbkkkkbbk...
..kkybBBBBbykk..
...kBBBBBBbbk...
...kBBBBBBbdk...
...kbBBBBbbdk...
...kkkkkkkkkk...
...kbbbddbbdk...
...kBbbddbbdk...
...kBbbkkbbdk...
""")

# Six rows leave room to lift the heel and show the far shin.
def legs(front):
    out = {}
    for step in (0, 1, 2):
        px = {}
        art = field_stride.BOOTS if step == 1 else (field_stride.STEP if front else field_stride.HEEL)
        field_stride.paint(px, 0, 18, art, flip=step == 0, colors=field_stride.NPC_LEG)
        out[step] = px
    return out


BASE["legs", "down"] = legs(True)
BASE["legs", "up"] = legs(False)
ARM = {   # the arm on the lit side; the other is its mirror, one tone down
"hang": """
.kkk
kWyk
klBk
kBbk
kBbk
kbdk
kfsk
kork
.kk.
""",
"fore": """
.kkk
kWyk
klBk
kBBk
kBbk
kfsk
kook
.kk.
""",
"back": """
.kkk
kWyk
kBbk
kbbk
kbdk
kork
.kk.
"""}
def arms(swap=False):
    out = {}
    for step, pair in {1: ("hang", "hang"), 0: ("back", "fore"), 2: ("fore", "back")}.items():
        px = {}
        for side, name in enumerate(pair if not swap else pair[::-1]):
            for y, row in enumerate(ARM[name].strip("\n").split("\n")):
                for x, i in enumerate(row):
                    if i == ".": continue
                    if side: px[14-x, 12+y] = {"W":"y","y":"y","l":"B","B":"b","b":"d","f":"s","s":"o","o":"r"}.get(i, i)
                    else: px[1+x, 12+y] = i
        out[step] = px
    return out
BASE["arms","down"] = arms()
BASE["arms","up"] = arms(True)
def recolor(p, table):
    return {at: table.get(ink, ink) for at, ink in p.items()}


# ---------------------------------------------------------------- Everybody else: front, left, back

HEADS = {}
HEADS["larvel"] = """
.....kkk.kk.....
...kkLLWkLLkk...
..kLLWLLLLWLHk..
..kLWLLHLLLLLHk.
.kLLLHLLLLHLHHk.
..kLHHfLLHfHHk..
..kHhfffLfffhk..
..khskkffkkshk..
..khfwuffuwfhk..
..kkffuffufskk..
...ksffffffsk...
....kksttskk....
=
......kkkk.k....
....kkLLWLkLk...
...kLLWLLLLLHk..
..kLWLLLHLLLHHk.
..kLLHLLLLHLHHk.
...kkwffLHHLHhk.
....kwffsHhHHhk.
....kskksHhkHhk.
....kfuwsfkhHk..
....kfufsfkhkk..
....kffssskkk...
.....kkstk......
=
.....kkk.kk.....
...kkLLWkLLkk...
..kLLWLLLLWLHk..
..kLWLLHLLLLLHk.
.kLLLHLLLLHLHHk.
..kLHLLHLLHLHk..
..kHLLHLLHLHHk..
..kHLHHLHHLHhk..
..khHHLHHLHHhk..
..khHhHHhHhhhk..
...kkhhHhHhkk...
.....kkkkkk.....
"""
HEADS["rando"] = """
.....kkkkkk.....
...kkLWLLLLkk...
..kLLWLLWLLLHk..
..kLWLLLLLLLHHk.
.kLLLHLLHLLHLHk.
.kLHLLHLLHLHHhk.
.kHLHfHLfHLHHhk.
.kHhskkffkkshHk.
.kHhfwuffuwfhHk.
.kHhffuffufshHk.
.khkshHHHHhskhk.
..kkkkhffhkkkk..
=
......kkkkk.....
....kkLWLLLkk...
...kLLWLLWLLHk..
..kLWLLLLLLLHHk.
..kLLHLLHLLHLHk.
..kHLHLHLHLHHhk.
...khwfHhHHLHhk.
....kskksHhHHhk.
....kfuwsfhHHhk.
....kfufsfkHHhk.
...khhHhsshkHhk.
....kkfssk.khhk.
.....kkkk...kk..
=
.....kkkkkk.....
...kkLWLLLLkk...
..kLLWLLWLLLHk..
..kLWLLLLLLLHHk.
.kLLLHLLHLLHLHk.
.kLHLLHLLHLHHhk.
.kHLHLHLLHLHHhk.
.kHLHHLHHLHHhhk.
.kHHLHHLHHLHhhk.
.khHHLHHLHHhHhk.
.khHhHHhHHhHhhk.
..khhHhHhHhhhk..
...kkkhhhhkkk...
"""
HEADS["hesk"] = """
.....kk.kkk.....
...kkLLkLLHkk...
..kLHLLHLLHLHk..
.kLLHLWLLHLLHhk.
.kHLLHLLHLHLHHk.
.khHLHHLHHLHHhk.
..khHhffHfHhHk..
..khskkffkkshk..
..khYwuYYuwYhk..
..kksYYffYYskk..
...ksffffffsk...
....kksttskk....
=
......kk.kkk....
....kkLLkLLHk...
...kLHLLHLLHHkk.
..kLLHLWLLHLLHhk
..kHLLHLLHLHLHHk
...khHfLHHLHHhk.
....khffsHHLHhk.
....kskksHhHHhk.
....kYuwYYhkhk..
....kfYYsfkhkk..
....kffssskkk...
.....kkstk......
=
.....kk.kkk.....
...kkLLkLLHkk...
..kLHLLHLLHLHk..
.kLLHLWLLHLLHhk.
.kHLLHLLHLHLHHk.
.khHLHHLHHLHHhk.
.kHLHHLHLHHLHhk.
..kHHLHHLHHHhk..
..khHLHhHLHhHk..
..khhHHhHHhhhk..
...kkhHhhHhkk...
.....kkkkkk.....
"""
HEADS["branto"] = """
...kk.kk.kkk....
..kLLkLWkLLHkk..
..kHLWLLLWLLHk..
.kLHLLHLLHLHHHk.
.kYYGYYYGYYYggk.
.kYqYqYqYqYqYgk.
..kgYYgYYgYggkk.
..khskkffkkshYGk
..khfwuffuwfhkYk
..kHHfuffufHHkk.
..kHLLHttHLHhk..
...kHLLLLHHhk...
....kkHHHhkk....
=
.....kk.kkkk....
....kLLkLWLLkk..
...kLWLLLLWLLHk.
..kLHLLHLLHLHHk.
...kYGYYYGYYYgk.
...kYqYqYqYqYgkk
....kgYYgYYggYGk
....kskksHhkkYYk
....kfuwsfHhkgYk
....kfufsHHhkkgk
....kHLHHLHhk.k.
....kHLLLHhk....
.....kkkkkk.....
=
...kk.kk.kkk....
..kLLkLWkLLHkk..
..kHLWLLLWLLHk..
.kLHLLHLLHLHHHk.
.kYYGYYYGYYYggk.
.kYqYqYqYqYqYgk.
..kgYYgGYYgYgk..
..khHkYYYgkHhk..
..khHYGkkYYhhk..
..khHYkHhkYghk..
..khhkHhHhkkhk..
...kkhhHhhhkk...
.....kkkkkk.....
"""
HEADS["korward"] = """
.....k.kk.k.....
...kkLkLWkLkk...
..kLLWLLLLLHHk..
..kHLLHLLHLLHk..
..kHLHHLHHLHHk..
..khHfHfffHhhk..
..khhffffffshk..
..khskkffkkshk..
..khfwuffuwfhk..
..kHhfuffufhHk..
..khHHhtthHHhk..
...kHHLHHHhhk...
....kkhhhhkk....
=
......k.kk.k....
....kkLkLWkLk...
...kLLWLLLLHHk..
...kHLLHLLHLHhk.
...kHLHHLHHLHhk.
....kwfHfHHHhhk.
....kwffshhHhhk.
....kskkshhkHhk.
....kfuwsfhkhk..
....kfufhHhkkk..
....khHHHHhk....
....kHLHHhhk....
.....kkkkkk.....
=
.....k.kk.k.....
...kkLkLWkLkk...
..kLLWLLLLLHHk..
..kHLLHLLHLLHk..
..kHLHHLHHLHHk..
..kHHLHLHHLHhk..
..khHLHHLHHHhk..
..khHHLHHLHhhk..
..khHhHHhHhHhk..
..khhHhHhHhhhk..
...kkhhhhhhkk...
.....kkkkkk.....
"""
HEADS["sentry"] = """
................
......kkkk......
....kkLWWLkk....
...kLWWLLLLHk...
...kLWLLLLLHk...
..kHLLLLLLLHhk..
.kkhHHHHHHHHhkk.
khhhhhhhhhhhhhhk
.kkkssssssssskk.
...kfwuffuwfk...
...kfsuffusfk...
...kffffffffk...
....kfsttsfk....
.....kkkkkk.....
=
................
.......kkkk.....
.....kkLWWLkk...
....kLWWLLLLHk..
....kLWLLLLLHk..
....kHLLLLLLHhk.
..kkhHHHHHHHHhk.
.khhhhhhhhhhhhhk
..kksssshhaaak..
...kfwusfaaak...
...kfusffaak....
...kfffffsk.....
....kftfsk......
.....kkkk.......
=
................
......kkkk......
....kkLWWLkk....
...kLWWLLLLHk...
...kLWLLLLLHk...
..kHLLLLLLLHhk..
.kkhHHHHHHHHhkk.
khhhhhhhhhhhhhhk
.kkkaaaaaaaaakk.
...kavaavaaak...
...kaaaaaaaak...
...kaaaaaaaak...
....kaaaaaak....
.....kkkkkk.....
"""
HEADS["miller"] = """
.....kkkkkk.....
...kkWWLLLLkk...
..kWLWLLLWLLHk..
..kLWLLHLLLLHHk.
.kWLLHLLLLHLLHk.
..kLHfffffsHHk..
..kHffffffffhk..
..kHWWLffLWLhk..
..kHfwuffuwfhk..
..kLLfuffufLHk..
..kWLWWLLWLLHk..
..kLWWLttLLLHk..
...kLWWWLLLHk...
....kkLWLHkk....
......kkkk......
=
......kkkkk.....
....kkWWLLLkk...
...kWLWLLLWLHk..
..kLWLLHLLLLHHk.
..kWLLHLLLHLLHk.
...kkwfffHLHHhk.
....kwffsHLHHhkk
....kWWLfsHkkLHk
....kfuwsfhhkWLk
....kfufLLHhkLHk
....kWLWLLLHkkHk
...kLWWLWLLHk.kk
....kWLWLLHk....
.....kkLLkk.....
.......kk.......
=
.....kkkkkk.....
...kkWWLLLLkk...
..kWLWLLLWLLHk..
..kLWLLHLLLLHHk.
.kWLLHLLLLHLLHk.
..kLLHLLHLLHHk..
..kLHLLHLLHLHk..
..kHLHLLHLHHhk..
..kHHLkyykHHhk..
..khHkWLLHkHhk..
...kkkLWLHkkk...
.....kLLHHk.....
.....kHLHhk.....
......kHhk......
.......kk.......
"""
HEADS["theo"] = """
......kkkk......
....kkBlBBkk....
...kBlBBByBbk...
..kBlBBBBByBbk..
..kBBbbbbbybdk..
.kBBbddddddbbdk.
.kBbdassffsadbk.
.kBbWWkffkWLbdk.
.kBbfwuffuwfbdk.
.kbbsffffffsbdk.
.kbdWWWffWWLddk.
..kLWWLttLWWLk..
..kkLkssssskLk..
...k.kkkkkk.k...
=
.......kkkk.....
.....kkBlBBkk...
....kBlBBBBybk..
...kBlBBBBBBybk.
...kBBbbbbBBbbk.
...kbddddbbBbbdk
....kasfsdbBbbdk
....kWWksWdbbbdk
....kfuwsWdbbbdk
....kfffsWdbbddk
...kWWWWfsdbbddk
...kLWWLLsdbddk.
...kkLkssddbdkk.
.....kkkkkkkk...
=
......kkkk......
....kkBlBBkk....
...kBlBBBBbbk...
..kBlBBBBBBbbk..
..kBBBBbBBBbdk..
.kBBBBBbBBbbbdk.
.kBBBbBbBBbbbdk.
.kBBBbBbBbbbbdk.
.kBBbbBbBbbbddk.
.kbBbbbbbbbbddk.
.kbbbbbbdbbdddk.
..kbbbdbdbdddk..
..kkdbbdbdddkk..
....kkkkkkkk....
"""
HEADS["merren"] = """
......kkkkk.....
.....kBlBBbk....
....kBlBBBBbk...
....kBBBbBBbk...
...kyyyGGyyyyk..
kkkbbBBBBBBbbkkk
kBlBBBBBBBBBBbdk
.kkddddddddddkk.
..kHskkffkkshk..
..kLfwuffuwfHk..
.kLHffuffufshHk.
.kHkksffffskkhk.
..kk.kkttkk.kk..
=
.......kkkkk....
......kBlBBbk...
.....kBlBBBBbk..
.....kBBBbBBbk..
....kyyGGyyyyyk.
.kkkbbBBBBBBbbkk
kBlBBBBBBBBBBbdk
.kkddddddddddkk.
....kkkksHLHHk..
....kfuwsHhLHk..
....kfufsfkHLHk.
....kffsskkkHhk.
.....kkstk..kkk.
=
......kkkkk.....
.....kBlBBbk....
....kBlBBBBbk...
....kBBBbBBbk...
...kyyyyyyyyyk..
kkkbbBBBBBBbbkkk
kBlBBBBBBBBBBbdk
.kkddddddddddkk.
..kHLHLLHLHHhk..
..kLHLHLHLHLHk..
.kLHHLHHLHHLHhk.
.kHkHHLHHLHhkhk.
..kkkkhHHhkkkk..
"""
HEADS["crew"] = """
.....kkkkkk.....
...kkBlBBBBkk...
..kBlBBYYBBbbk..
..kBBBYGGYBbdk..
.kBBbbbYYbbbbdk.
.kkddddddddddkk.
..kHhfffffshhk..
..khskkffkkshk..
..khfwuffuwfhk..
..kkffuffufskk..
...ksffffffsk...
....kksttskk....
=
......kkkkkk....
....kkBlBBBBkk..
...kYBlBBBBBbbk.
..kYGYBBBBBbbdk.
..kbYbbbbbbbbbdk
.kkddddddddddkk.
....kwffsHHLHk..
....kskksHhHHk..
....kfuwsfkhhk..
....kfufsfkhkk..
....kffssskk....
.....kkstk......
=
.....kkkkkk.....
...kkBlBBBBkk...
..kBlBBBBBBbbk..
..kBBBBBBBBbdk..
.kBBBBBBBBbbbdk.
.kkddddddddddkk.
..kHLHLHHLHHhk..
..khHLHHLHHHhk..
..khHHhHHhHhhk..
..khhHhHhHhhhk..
...kkhhhhhhkk...
.....kkkkkk.....
"""
HEADS["shopkeeper_m"] = """
.....kkkkkk.....
...kkLLWWLLkk...
..kLLWLLLLWLHk..
..kLWLLLLHLHHk..
.kLLLHLLHLLHHhk.
..kLHfffffLHHk..
..kHhfsfffshHk..
..khskkffkkshk..
..khfwuffuwfhk..
..kksfuffufskk..
..kkLHHttHHLkk..
...kLLHHHLLHk...
"""
HEADS["shopkeeper_f"] = """
.....kkkkkk.....
...kkyyGGyykk...
..kyGyyyyyyGyk..
.kLLLHLLLLHLHHk.
.kLWLLHLLHLLHhk.
.kLHLLffffLHHhk.
.kHhfffLLfffhHk.
.kHhskkffkkshHk.
.kHhfwuffuwfhHk.
.kHHffuffufsHHk.
.kLHksffffskHLk.
..kk.kkttkk.kk..
"""
HEADS["bartender"] = """
.....kkkkkk.....
...kkWLLLLWkk...
..kWLWLLLLWLHk..
..kLWLLHLLLLHHk.
..kLHLLHLLHLHHk.
..kHffffffffHHk.
..khhffffffshhk.
..khskkffkkshk..
..khfwuffuwfhk..
..kksfuffufskk..
..kHLHHffHHHLk..
...kHLLttLLHk...
"""
HEADS["innkeep"] = """
.....kkkkkk.....
...kkwwwwwwkk...
..kwCwwCCwwCwk..
..kCwwwwwwwwCk..
.kkHHLLWWLLHHkk.
.kHLHLLHHLLHLHk.
.kHhfffLLfffhHk.
.kHhskkffkkshHk.
.kHhfwuffuwfhHk.
.kHHffuffufsHHk.
.kkhksffffskhkk.
..kk.kkttkk.kk..
"""
HEADS["quest_giver"] = """
......kkkkk.....
....kkBlBBbk....
...kBlBBBBbbk...
..kBlBBGGYbbdk..
.kkkyyyyyyyykkk.
kBlBBBBBBBBBBbdk
.kkddddddddddkk.
..kHfffffLhhhk..
..kHskkffkkshk..
..kLfwuffuwfHk..
..kLsfuffufshk..
...k.sffffs.k...
...k..kttk..k...
"""
# Add side (left) and back (up) views for the five new townsfolk.
HEADS["shopkeeper_m"] += """=
......kkkkk.....
....kkLLWWLkk...
...kLLWLLLWLLk..
...kLWLLHLLHHk..
...kLLLHLLHHHk..
...kLHfLLHLHHk..
....kwffsHHLHk..
....kskksHhHHk..
....kfuwsfhkhk..
....kfufsfhkkk..
...kLLHHssskk...
....kkHLttk.....
=
.....kkkkkk.....
...kkLLWWLLkk...
..kLLWLLLLWLHk..
..kLWLLLLHLHHk..
.kLLLHLLHLLHHhk.
..kLHLLHLLHLHk..
..kHLLHLLHLHHk..
..kHLHHLHHLHhk..
..khHHLHHLHHhk..
..khHhHHhHhhhk..
...kkhhHhHhkk...
.....kkkkkk.....
"""
HEADS["shopkeeper_f"] += """=
......kkkkk.....
....kkyyGGykk...
...kyGyyyyyGyk..
...kLLLHLLHLHk..
...kLWLLHLLHHhk.
...kLHLLfLHHhHk.
...khwffHHHLhHk.
....kskksHhHhHk.
....kfuwsfhkhHk.
....kfufsfkHhHk.
...kHksfssskHhk.
....kk.kstk.kk..
=
.....kkkkkk.....
...kkyyGGyykk...
..kyGyyyyyyGyk..
.kLLLHLLLLHLHHk.
.kLWLLHLLHLLHhk.
.kLHLLHLLHLHHhk.
.kHLLHLLHLHHhHk.
.kHLHHLHHLHHhHk.
.kHHLHHLHHLHhHk.
.khHHLHHLHHhHHk.
.khHhHHhHHhHhHk.
..kkkhhhhhhkkk..
"""
HEADS["bartender"] += """=
......kkkkk.....
....kkWLLLWkk...
...kWLWLLLWLHk..
...kLWLLHLLHHk..
...kLHLLHLLHHk..
...kHffLHLHHhk..
....kwffsHLHhk..
....kskksHhHhk..
....kfuwsfhkhk..
....kfufsfkhkk..
...kHLHffsssk...
....kkHLttk.....
=
.....kkkkkk.....
...kkWLLLLWkk...
..kWLWLLLLWLHk..
..kLWLLHLLLLHHk.
..kLHLLHLLHLHHk.
..kHLLHLLHLHHk..
..kHLHHLHHLHHk..
..kHHLHHLHHHhk..
..khHLHhHLHhHk..
..khhHHhHHhhhk..
...kkhHhhHhkk...
.....kkkkkk.....
"""
HEADS["innkeep"] += """=
......kkkkk.....
....kkwwwwwkk...
...kwCwwCwwCwk..
...kCwwwwwwwCk..
...kHLLWWLLHHk..
...kHLHLLHLHhk..
...khwffHHLhHk..
....kskksHhHhk..
....kfuwsfkhHk..
....kfufsfkhHk..
...kkksfssskhk..
....kk.kstk.kk..
=
.....kkkkkk.....
...kkwwwwwwkk...
..kwCwwCCwwCwk..
..kCwwwwwwwwCk..
.kkHHLLWWLLHHkk.
.kHLHLLHHLLHLHk.
.kHLLHLLHLHHhHk.
.kHLHHLHHLHHhHk.
.kHHLHHLHHLHhHk.
.khHHLHHLHHhHHk.
.khHhHHhHHhHhHk.
..kkkhhhhhhkkk..
"""
HEADS["quest_giver"] += """=
.......kkkkk....
.....kkBlBBbk...
....kBlBBBBbbk..
...kBlBBGGYbbdk.
..kkkyyyyyyyykkk
.kBlBBBBBBBBBBbk
..kkddddddddddkk
....kwffsHLLHk..
....kskksHhHHk..
....kfuwsfkHhk..
....kfufsfkhhk..
....kffssskkk...
.....kkstk......
=
......kkkkk.....
....kkBlBBbk....
...kBlBBBBbbk...
..kBlBBBBBBbdk..
.kkkyyyyyyyykkk.
kBlBBBBBBBBBBbdk
.kkddddddddddkk.
..kHLHLLHLHHhk..
..kHHLHHLHHHhk..
..kHhHLHHLHhhk..
..khhHHhHHhhhk..
...kkhHhhHhkk...
....kkkkkkkk....
"""
# Fenn, who runs the port's steam crane: a blue cap, brass goggles pushed up on it, sandy hair and a day's beard.
HEADS["fenn"] = """
.....kkkkkk.....
...kkBlBBBbkk...
..kBlBBBBBbbbk..
..kBBBBBBBbbdk..
.koYYYYooYYYYrk.
.krY9wgrrY9wgrk.
..kLgggffgggHk..
..kHskkffkkshk..
..kLfwuffuwfHk..
..kkffuffufskk..
...ksfHttHfsk...
....kkHhhHkk....
=
......kkkkkk....
....kkBlBBBbkk..
...kBlBBBBBbbbk.
...kBBBBBBBbbdk.
..kYYYoooooooork
..kw9Ygrrrrrrrrk
...kgggfHLHHLhk.
....kskksHhHLhk.
....kfuwsfkhHk..
....kfufsfkhkk..
....kffHHskkk...
.....kkHhkk.....
=
.....kkkkkk.....
...kkBlBBBbkk...
..kBlBBBBBbbbk..
..kBBBBBBBbbdk..
.koooooooooorrk.
.krrrrrYgrrrrrk.
..kLHLLHLLHLHk..
..kHLHHLHHLHhk..
..khHHLHHLHHhk..
..khHhHHhHhHhk..
...kkhhHhHhkk...
.....kkkkkk.....
"""
HEADS.update(dregs.HEADS)
TOPS = dict(theo=0, merren=0, crew=1, miller=1, quest_giver=0, **dict.fromkeys(dregs.HEADS, 0))

# Clothes stamped over the shared torso, arms and legs: (front, side, back), each from row 12.
WEAR = {}
WEAR["cloak"] = """
..kkroookorrkk..
.kBlBroYYorBbdk.
.kBBlBkoorkBbdk.
.kBBbkBbbbdkbdk.
.kkbkkBbbbdkkdk.
=
....krooorrkk...
...kBkYrBBBBbk..
...kBBkBlBBBbdk.
...kbBkBBBBbbdk.
....kkkBbbbbddk.
.......kkkkkkk..
=
..kkrooooorrkk..
.kBlBBBBBBBbbdk.
.kBBBBBBBBbbbdk.
.kBBBBbBBbbbbdk.
.kBBBbbBbbbbddk.
.kkbbbbbbbdddkk.
...kkkkkkkkkk...
"""
WEAR["scarf"] = """
..kkyGyyyyygkk..
.kBlkGGyyygkbbk.
.kBBkkyyygkBbdk.
......kyygk.....
......kGgk......
......kkk.......
=
....kyGyyygkk...
....kGyyygkBbk..
.....kkkkyGgk...
........kyygk...
.........kkk....
=
..kkyyyyyyygkk..
.kBlkyGyyygkbbk.
.kBBBkkygkkBbdk.
.......kygk.....
.......kGgk.....
........kk......
"""
WEAR["apron"] = """
...kwwkkkkCCk...
...kywwkkCCyk...
...kykwCCnkyk...
...kyGyyyyygk...
...kyyyGyyygk...
...kgyyyyyggk...
...kyyrrrrygk...
...kyyyyyyggk...
...kgyyyyyggk...
=
.....kwCkBbk....
....kywkBBBbk...
...kyykBlBBbk...
...kGyyBBBbbk...
...kyykBBbbdk...
...kyykkbbdkk...
=
...kbykkkkybk...
...kByBBBBybk...
...kBBybbybbk...
...kBBbyybbdk...
...kBBybbybdk...
...kbybbbbydk...
...kGrrrrrrgk...
"""
WEAR["robe"] = """
..kkBbddddbbkk..
.kBlkBbbbbdkbbk.
.kBBkbroobdkbdk.
.kBbkbborbdkbdk.
.kbbkbbbrodkddk.
.kbbkrrrrrrkddk.
.kfskbbYbbdksok.
.kkkkbbbbddkkkk.
...kBbbbbddk....
...kBbbbbbddk...
...kBbbkkbbdk...
...kkkkkkkkkk...
=
....kkdbbbbkk...
....kbkBlBBbk...
...kBbkBBBbbk...
...kBbkBBbbdk...
...kbbkBbbbdk...
...krrkkbbdkk...
...kbbbkfsokk...
...kBbbbkkkdk...
...kBbbbbbbdk...
...kBbbbbbbddk..
..kBbbbbbbbddk..
..kkkkkkkkkkkk..
=
...kkddddddkk...
.kBlkBBBBbbkbbk.
.kBBkBBBBbbkbdk.
.kBbkBBBbbdkbdk.
.kbbkBbbbbdkddk.
.kbbkrrrrrrkddk.
.kskkbbbbbdkkok.
.kkkkBbbbddkkkk.
...kBbbbbbddk...
...kBbbbdbbdk...
...kBbbbdbbdk...
...kkkkkkkkkk...
"""
WEAR["coat"] = """
...kyBkCCkByk...
..kkBywCCyBbkk..
...kBBwCyBbdk...
...kBBykyBbdk...
...kbBbkbbbdk...
...krrrYYrrrk...
...kBbbkkbbdk...
...kBbbkkbbdk...
...kBbk..kbdk...
=
....kywkyBkk....
...kBwkBlBBbk...
...kBykBBBbbk...
...kBykBBbbdk...
...kbbkBbbbdk...
...krYkkkkkkk...
=
...kyBBBBBByk...
..kkBBBBBBbbkk..
...kBBBbBBbdk...
...kBBBbBbbdk...
...kbBBbBbbdk...
...krrrrrrrrk...
...kBbbkbbbdk...
...kBbbkbbbdk...
"""
# Fenn's jacket: a coat with a broad blue collar turned out over it, edged in brass.
WEAR["fenn"] = """
..kk990kk990kk..
..kY9990099900k.
...kY900C00Yk...
...kBYk0C0kYk...
...kbBbYYbbdk...
...koooYgoork...
...kBbbkkbbdk...
...kBbbkkbbdk...
...kBbk..kbdk...
=
....k9990kkk....
...kY9900BBbk...
...kBY00BBBbk...
...kBYkBBBbdk...
...kbYkBbbbdk...
...koYkkkkkkk...
=
...k99999990k...
..kY9999900000k.
..kkY99990000kk.
...kgYYYYYYgk...
...kbBBbBbbdk...
...korrrrrrrk...
...kBbbkbbbdk...
...kBbbkbbbdk...
"""
PAULDRON = part(12, """
.kkkk...........
kwnenk..........
knneek..........
.kkkk...........
""")
def triple(text, top): return dict(zip(("down","left","up"), (part(top, t) for t in text.strip("\n").split("\n=\n"))))

BODY = dict(larvel="cloak", rando="cloak", hesk="scarf", branto="cloak", korward="scarf",
            miller="apron", theo="robe", merren="coat", crew0="coat", crew1="coat", crew2="coat",
            vetch="coat", dreg0="scarf", dreg1="cloak", sentry="scarf",
            shopkeeper_m="coat", shopkeeper_f="apron", bartender="apron",
            innkeep="robe", quest_giver="cloak", fenn="coat")
OLIVE = "32232a 5a4323 898037 b8a34c c87b25 ffd268"
HAIR = {
    "miller": "504248 998075 d8bea2 fff3d8", "korward": "38303d 61535c 92878a d6bb9c",
    "larvel": "3a2020 6e4024 a2683a d09a5c", "rando": "3a2020 6e4024 a2683a d09a5c",
    "hesk": "2a1a20 502e24 7c4a30 ac7046", "branto": "5c1c1c a03c1c dc6a24 ffa044",
    "theo": "554048 a28578 d8bfa0 fff5ce", "merren": "4d1e26 88341b bc5923 f5983b",
    "crew0": "221c28 3e3440 645660 90808a", "crew1": "49202a 7c3c24 b0602c d88c48",
    "crew2": "5a4030 94703c c8a050 ecd080", "sentry": "3a3f4c 6a7284 9aa4b4 dce4ee",
    "shopkeeper_m": "321e1a 5e3626 925838 c48458",
    "shopkeeper_f": "461c22 7c3228 b85634 e88e52",
    "bartender": "201a24 3c303a 624c50 927672",
    "innkeep": "4a241a 7d4026 b2653c dea06e",
    "quest_giver": "3c3a4c 6e6b82 a8a4bc e2e0f0",
    "fenn": "5c3e28 96682f cc9a48 f0cc7c",
    **dregs.HAIR}
WEAR_INK = {
    "branto": "4a1420 7a1e22 ac3024 d8523a e3911f ffe074", "miller": "142d38 23515a 358484 95cbb4 b45127 f89c43",
    "korward": "24243f 414968 7984a1 bccde0 f0a030 ffd868", "theo": "221933 342743 544365 867998 a7572f f4a540",
    "merren": "491729 8b201c c33719 f96d21 dc7a21 ffc760", "larvel": OLIVE, "rando": OLIVE,
    "hesk": "25312d 455035 758040 b5b35b ed9729 ffdb69", "crew0": "251f35 493555 745779 a987a0 e08834 ffdb68",
    **dregs.CLOTH,
    "crew1": "3b2230 754334 a16235 cc9153 d47920 ffda64", "crew2": "1f253b 304454 446971 73a0a0 d07933 ffce72",
    "sentry": "24243f 414968 7984a1 bccde0 f0a030 ffd868",
    "shopkeeper_m": "142d26 204e3d 347c5c 68b88e c88424 ffd25c",
    "shopkeeper_f": "34162b 5c2448 923c66 d47c9a d89226 ffe074",
    "bartender": "24181a 422826 6e423a a87864 d0c4aa f6eedc",
    "innkeep": "1a2f36 2c5258 467e82 8cbcb8 d88e28 ffe278",
    "quest_giver": "141c38 223262 385696 7ca4de e09018 ffe65e",
    "fenn": "1c2c50 2c4a80 3f6cac 78a8dc b07a30 ffd870"}
# Below the cap Fenn's cloth is another colour: the inks of his coat, dark to light.
COAT = {"fenn": dict(d="5", b="6", B="7", l="8")}
UNDER_THE_CAP = 9
# Trousers: light, mid, shade. The same shades carry through to the side view.
LEGS = {"branto": "d8a060 b07840 7a4a30", "miller": "8a6a58 6a4a44 483038", "korward": "6c7488 505870 343850",
        "larvel": "a8794c 7c5438 543428", "rando": "a8794c 7c5438 543428", "hesk": "c8b080 98805c 685444",
        "theo": "544365 342743 221933", "merren": "6a4238 4c2c30 341e28",
        "vetch": "5c4c54 40343e 2a222c", "dreg0": "5c6a74 38424e 1c2028", "dreg1": "6a5a4c 4c4038 302a28",
        "crew0": "9a8478 74605c 4c3e44", "crew1": "7c8088 5c6070 3e4254", "crew2": "9a7a58 745844 4c3a38",
        "sentry": "6c7488 505870 343850",
        "shopkeeper_m": "7c6a58 5c4e42 3c322e",
        "shopkeeper_f": "6e4c58 4e3440 34222c",
        "bartender": "5c5c6c 404252 282a38",
        "innkeep": "70584c 523e38 382828",
        "quest_giver": "48567c 303a5a 1e243a",
        "fenn": "6c6258 4e4640 342e30"}
PLAIN = {"W": "l", "y": "B"}
CAST = {}
for who, kind in BODY.items():
    head = "crew" if who.startswith("crew") else who
    p = {}
    for d, art in triple(HEADS[head], TOPS.get(head, 1)).items(): p["head", d] = art
    for d in ("down", "up"):
        p["torso", d] = recolor(BASE["torso", d], {"y": "b", "G": "Y"})
        p["legs", d] = BASE["legs", d]
        p["arms", d] = {n: recolor(v, PLAIN) for n, v in BASE["arms", d].items()}
    p["wear"] = triple(WEAR.get(who, WEAR[kind]), 12)
    p["kind"] = kind
    if who in dregs.HEADS:
        p["shoulder"] = dregs.SHOULDER[who]
    CAST[who] = p


def npc_vertical(name, src, step):
    """Lay one person's parts over each other. A stride dips the body a pixel; the boots stay down."""
    drop = int(step != 1)
    p = CAST[name]
    kind = p.get("kind")
    legs_, arms_ = p["legs", src][step], p["arms", src][step]
    px = {}

    def put(art, dy=0, below=HEIGHT):
        px.update({(x, y + dy): ink for (x, y), ink in art.items() if y + dy < below})

    put(p["torso", src], drop, 19)
    put(legs_)
    if kind in ("apron", "coat"):
        put(p["wear"][src], drop, 20 if drop else 21)
    if kind == "robe":
        put(p["wear"][src], drop, 21 if drop else 22)
    put(arms_, drop)
    if kind in ("cloak", "scarf"):
        put(p["wear"][src], drop)
    if name in ("korward", "sentry"):
        put(PAULDRON if src == "down" else mirror(PAULDRON), drop)
    if name in dregs.HEADS:
        field_stride.paint(px, 1, 12+drop, p["shoulder"], flip=src == "up")
        if src == "down":
            field_stride.paint(px, 6, 16+drop, "PjzP/Okpk")
        else:
            field_stride.paint(px, 5, 13+drop, "GyOyyO/.kOOyOk/....kyOk")
    put(p["head", src], drop)
    return px


def pose(name, direction, phase):
    """Rest is separate. Front and rear alternate contacts through a neutral passing pose."""
    npc = CAST.get(name)
    if direction in ("left", "right"):
        px = field_stride.profile(name, phase, npc)
        if direction == "right":
            px = mirror(px)
    else:
        step = 0 if phase is None else (1, 1, 0, 0, -1, -1, 0, 0)[phase]
        px = npc_vertical(name, direction, step+1) if npc else field_stride.vertical(name, direction, step)
    if name in COAT:
        px = {(x, y): COAT[name].get(i, i) if y >= UNDER_THE_CAP else i for (x, y), i in px.items()}
    assert all(0 <= x < 16 and 0 <= y < HEIGHT for x, y in px), (name, direction, phase)
    return px


# Eye ink is independent of hair, clothing and the ivory whites.
EYES = {
    "retri": "743614", "temur": "35202a", "theo": "10348c",
    "branto": "673019", "hesk": "50401e", "korward": "334052",
    "larvel": "563217", "rando": "563217", "merren": "793713", "miller": "33475a",
    "crew0": "37232a", "crew1": "563217", "crew2": "434326", "sentry": "3a2a1e",
    "shopkeeper_m": "3c542e", "shopkeeper_f": "6e3622", "bartender": "3a261c",
    "innkeep": "30526c", "quest_giver": "b87a1c", "fenn": "2c5aa0",
    **dregs.EYES,
}


def palette(name, job=None):
    if job:
        return {**field_stride.costume(job), "E": EYES[name]}
    ink = {**FIX, "u": EYES[name], "q": "c23a20", "a": "7a3c34", "e": "6a7490", "v": "936157"}
    if name in dregs.HEADS:
        ink.update(dregs.DETAIL)
    ink.update(zip("hHLW", HAIR[name].split()))
    ink.update(zip("dbBlyG", WEAR_INK[name].split()))
    ink.update(zip("123", LEGS[name].split()))
    return ink


def build(folder=OUT):
    folder.mkdir(parents=True, exist_ok=True)
    width = 16 * (1 + PHASES)
    for name in ("retri", "temur", *CAST):
        for job in (None,) if name in CAST else CLOTH:
            ink = palette(name, job)
            rows = [bytearray(width * 4) for _ in range(4 * HEIGHT)]
            for row, direction in enumerate(("down", "left", "right", "up")):
                for column, phase in enumerate((None, *range(PHASES))):
                    for (x, y), i in pose(name, direction, phase).items():
                        start = 4 * (column * 16 + x)
                        rows[HEIGHT * row + y][start:start + 4] = bytes.fromhex(ink[i] + "ff")
            suffix = "-" + job.lower() if job and job != "Unbound" else ""
            png(folder / f"{name}{suffix}.png", rows, width)


if __name__ == "__main__":
    build()
