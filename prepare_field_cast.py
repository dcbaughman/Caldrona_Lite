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
.......kk.kk....
....kkkLLkLHkk..
..kkLLWLLHLLHk..
.kLLHLWLLHLHHhk.
.kLHHLLHLHLHHhk.
..kHLLHhHLhHHk..
.kHLhHfLHffHHhk.
.kHhsffHfffshHk.
..khhkkffkkhhk..
..khYwuggugYhk..
..khfggffggfhk..
...ksffffffsk...
....kksttskk....
......kkkk......
=
........kk.kk...
.....kkkLLkLHkk.
...kkLLWLLHLLHk.
..kLLHLWLLHLHHhk
..kLHHLLHLHLHHhk
...kHLLHhHLhHHk.
..kHLhHfLHfHHhhk
..kHhsfffHLHHhk.
...khkkfshHhHhk.
...kYuwgYYHkHk..
...kfggsfskhhk..
...kffssshhkk...
....kkstkkk.....
......kk........
=
.......kk.kk....
....kkkLLkLHkk..
..kkLLWLLHLLHk..
.kLLHLWLLHLHHhk.
.kLHHLLHLHLHHhk.
..kHLLHhHLhHHk..
.kHLHHLHHLHHHhk.
.kHLLHHHHLHHLHk.
..kHHLHhHLHhHk..
.kHhHHhHHhHhhk..
..khHhHHhHhHhk..
..kkhhHhHhHhkk..
....kkhhhhkk....
......kkkk......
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
..khfwZffZwfhk..
..kHhfZffZfhHk..
..khHHfttfHHhk..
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
.....kkkkkk.....
...kkJKWWKJkk...
..kJKKWWWWKKJk..
..kJJKKKKKKJJk..
.kIKJKJKKJKJKIk.
kIIIIIIIIIIIIIIk
.kLhLHLffLHLhLk.
..kLskkffkkshk..
..kLfwuffuwfHk..
..kkffuffufskk..
...ksffffffsk...
....kksttskk....
=
......kkkkkk....
....kkJKWWKJkk..
...kJKKWWWWKKJk.
..kJJKKKKKKJJk..
.kIKJKJKJKJKIIk.
kIIIIIIIIIIIIIIk
..kLMLffHLHLhLk.
...kskkffHHhLhk.
...kfuwsfHLhHk..
...kfufsfHhhkk..
...kffssHkk.....
....kkstkk......
=
.....kkkkkk.....
...kkJKWWKJkk...
..kJKKWWWWKKJk..
..kJJKKKKKKJJk..
.kIKJKJKKJKJKIk.
kIIIIIIIIIIIIIIk
.kkhLLHLLHLLhkk.
..kHLhHLMHhLHk..
..khHLHHLHHLhk..
..kHhLHLLHLHhk..
...kkhHHHHhkk...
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
# Theo's stitched cowl frames his brows. His moustache falls at the corners.
HEADS["theo"] = """
.......kkkk.....
....kkkBlBBkk...
...kBllBbbBBdk..
..kByBlBBdbBbk..
.kByyBbbdddbBdk.
.kBybddhhHLhbdk.
.kBdhLLfsffLHdk.
.kbhWWLssLWWLdk.
.kbHfwuffuwfHdk.
.kbLsffffffsLdk.
kbdbLWWssWWLhbdk
kbbkWWLttLWWkbdk
.kkWLksffskLHkk.
..kLkkkttkkkHk..
...k..kkkk..k...
=
........kkk.....
......kkBlBkk...
....kkBllBbbBk..
...kBlByBBbbdbk.
..kBByyybbBbbdk.
..kBybbdddbBbdbk
..kkdLffHhdBbdbk
...kWWLssLhdbbdk
...kfuwsfLhdbbdk
..ksffffhLHdbbdk
..kWWWsLLHhdbbdk
.kLWWLttLhkbbdk.
.kWLksffskbbddk.
..kk.kkttkkddk..
..k....kkkkkk...
=
.......kkkk.....
....kkkBlBBkk...
...kBllBbbBBdk..
..kBBllBBbbBbk..
..kBlBBBbBbbbk..
.kBlBbBBbbbdbdk.
.kBBbBbbbbbbbdk.
.kBBbBbbdbbbbdk.
.kBbbBbbdbbbddk.
.kbBbbdbdbbbddk.
kBbbbbdbbddbbddk
kbbbdddbbdddbddk
.kddbbddddbbddk.
..kkddbbbbddkk..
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
# The Lower Workings. The crew share brass lamps but keep distinct silhouettes
# in the refuge and when they file through the door.
HEADS["crew0"] = """
.....kkkkkk.....
...kkllBBBbkk...
..klBBddddBbbk..
.kBBdkYwwYkbbdk.
.kbbykGYYGkybdk.
kBBbbkgyygkbbbdk
.kkddddddddddkk.
.kHLhfffffshLHk.
.kHLskkffkkshHk.
.kHhfwuffuwfhHk.
.kLHffuffufsLHk.
.kHhksffffskHhk.
.kLHkksttskkLhk.
.khHk.kkkk.kHhk.
..kYk......kYk..
..khk......khk..
=
......kkkkkk....
....kkllBBBbkk..
...kddBBbBBBbbk.
..kYwGkBBBbbbdk.
..kGYgkyyyyyydk.
.kbggkBbbbbbbbdk
.kkddddddddddkk.
....kfssfHHLLhk.
....kskksLLHHhk.
....kfuwsfkHLHk.
....kfufsfkhLHk.
....kffsskhHLhk.
.....kkstkLLHk..
.......kkkHLHk..
.........kYYk...
.........khHk...
..........kk....
=
.....kkkkkk.....
...kkllBBBbkk...
..klBBBBBBBbbk..
.kBBBBBBBBbbbdk.
.kbbyyyyyyyybdk.
kBBbbbbbbbbbbbdk
.kkddddddddddkk.
.kLHLHLHHLHLHhk.
.kHLHHLHHLHHLhk.
.kHHLHHLHhHhHhk.
.kLHHhHHHhhhLHk.
.kHHkkhhhhkkHhk.
.kLHk.kkkk.kLhk.
.khHk......kHhk.
..kYk......kYk..
..khk......khk..
"""
HEADS["crew1"] = """
......kkkk......
....kkllBBkk....
...klBBddBBbk...
..kBbbYwwYbbbk..
..kBygYGGYgybk..
.kbgbbbyybbbgdk.
kkbbddddddddbbkk
.kHffffssfffHk..
.kHLhhkffkhhLk..
.kHHfwuffuwfHhk.
.kLHsfuffufsLHk.
.kHLHLLssLLHHhk.
..kLLHHttHHLLk..
..kHLLHHHHLLHk..
...kkHLLHLHkk...
.....kkHHkk.....
.......kk.......
=
.......kkkk.....
.....kkllBBkk...
....kBbbBBBbbk..
...kYwYkBBBbbdk.
...kYGYkyyygbdk.
..kbyybbrgrbbdk.
.kkbdddddbbbbbkk
...kffsssHHLHk..
...khhkksLHhHk..
...kfuwsfskHHk..
...kfufsfHHHHk..
..kLLLHssLLHhk..
..kHHHttHHHHk...
..kLLHHHHHhk....
...kHLHHLhk.....
....kHHkkk......
.....kk.........
=
......kkkk......
....kkllBBkk....
...klBBBBBBbk...
..kBBbbBBbbbbk..
..kByyyyyyyybk..
.kbgbbbbbbbbgdk.
kkbbddddddddbbkk
.kHLLHLHHHLHhk..
.kHLHHHHLHHLHk..
.kHHhHLHHLHhhk..
.kHhHHHhhHHHhk..
..khhHHhHHhhk...
...kkhhhhhkk....
.....kkkkkk.....
"""
HEADS["crew2"] = """
....kkkkkkk.....
...kblBBblBkk...
..klBBBbBlBbbk..
..kBBbbdddBbdk..
.klBbbkYwGkbbdk.
.kyyggkGGYkgyyk.
.kddbbkgggkdddk.
.kLLHLLffLLHHk..
.kLhskkffkksHk..
.kJHfwuffuwfHJk.
.kJHffuffufsHJk.
.kkHksffffskHkk.
...kkksttskkk...
......kkkk......
=
.....kkkkkkk....
....kBlBBllBkk..
...klBBBblBBbbk.
..kdddBBbbBbbbk.
.kYwGkBBbbBbbdk.
.kGGYkyyyyyyyyk.
.kgggkdbbJJJddk.
...kLffLHJXJHLk.
....kskkhJJJHHk.
....kfuwskJkHhk.
....kfufsfkLHhk.
....kffssskHLk..
.....kkstkkkk...
.......kk.......
=
....kkkkkkk.....
...kblBBblBkk...
..klBBBbBlBbbk..
..kBBbbBbbBbdk..
.klBbbBBbbbBbdk.
.kyyggyyyyyggyk.
.kddbbbbbbbbddk.
.kLLHLLHLHLLHk..
.kLHLLHHLHLLHk..
.kJHHLHHLHHHHJk.
.kJHhhHLHHhhHJk.
.kkHkkhhhhkkHkk.
...k..kkkk..k...
"""
HEADS["shopkeeper_m"] = """
....kkkkk.kk....
..kkLLWWLkHLkk..
.kLLWLLHLLWLHk..
.kLWLLHHLHLHHhk.
.kLLLhfsHHHHhk..
..kLHfffffsHhk..
..kHhffffffshk..
..khsggffggshk..
..kgywugguwygk..
..kksfuffufskk..
...ksHHhhHHsk...
....kksttskk....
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
.....kkkkk..kk..
...kkLLWWLkkLk..
..kLLWLLLHLLLHk.
..kLWLLHHHLHHHk.
..kLLHHLHHLHHk..
...kkfffsHHHhk..
....kfffsHLHhk..
....kggfsHhHHk..
...kgfuwyygghk..
....kfufsfhkkk..
...kHHhffssk....
....kkfttk......
=
....kkkkk.kk....
..kkLLWWLkHLkk..
.kLLWLLHLLWLHk..
.kLWLLHHLHLHHhk.
.kLLLHLHHLLHhk..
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
...ksfHHHHfsk...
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
# Harl's cropped hair, Corin's woven brim and Sela's braid and earrings.
HEADS["smith"] = """
....kk.k.kk.....
..kkLLkLkLHkk...
.kLHLLHHLHHHLkk.
.kkHHLHLLHHHHhk.
.kHHhHHHHhhHhk..
..khhffhsffhhk..
..khffffffffhk..
..kHhkkffkkhHk..
..kHfwuffuwfHk..
..kHsfuffufsHk..
.kHHLHHffHHHLHk.
.kHLLHLHHLHLHHk.
..kHLHLHHHLHHk..
...kHLHLHHHhk...
....kkhhhhkk....
......kkkk......
=
......kk.k.kk...
....kkHLkLkLHk..
...kLLHLLHLHHkk.
..kLHHHHLHHHHHhk
...kHhhHhHHHHhk.
....kffsHHHHhhk.
....kffshHhHHk..
....kkkHhhshhk..
....kfuwfHfHhk..
....kfuffHHhhk..
...kHHLHHHLHhk..
...kHLLHHLHHhk..
...kHLHHHHHhk...
....kHHHhhkk....
.....khhkk......
......kk........
=
....kk.k.kk.....
..kkLLkLkLHkk...
.kLHLLHHLHHHLkk.
.kkHHLHLLHHHHhk.
.kHHhHHHHLHHhhk.
..kHHLHHHLHHhk..
..kHHHHHHHHhhk..
..khHhHHhhHhhk..
...khhhhhhkhk...
....kkkkkkkk....
.....ksffsk.....
"""
HEADS["greengrocer"] = """
.....kkkkkk.....
...kkXXDXDXkk...
..kXDXDXDDDDJk..
..kDJDDDDJDJJk..
.kkbBBBbbbdbbkk.
kXDXDXDXDXDXDDJk
kJJDJDJDJDJDJJAk
.kkHHLLHHHHLHkk.
.kLHhkkffkkhHLk.
..kHfwuffuwfHk..
.kLHffuffufshHk.
..kkksffffskkk..
.....kkttkk.....
=
......kkkkkk....
....kkXXDXDXkk..
...kXDXDXDDDDJk.
...kDJDDDDJDJJk.
..kkbBBBbbbdbbkk
.kXDXDXDXDXDXDJk
kJJDJDJDJDJDJJAk
.kkkHHLLHHLHLkk.
...khkkshHhHLHk.
....kfuwsHHsHhk.
....kfufsfHLHhk.
....ksffsskkhk..
.....kkttk..k...
=
.....kkkkkk.....
...kkXXDXDXkk...
..kXDXDXDDDDJk..
..kDJDDDDJDJJk..
.kkbBBBbbbdbbkk.
kXDXDXDXDXDXDDJk
kJJDJDJDJDJDJJAk
.kkHHLLHHHHLHkk.
.kHLHHLHHLHHHhk.
..kHHLHHLLHHhk..
.kLHHLHHLHHHhhk.
..kkkhhhhhkkk...
.....kkkkk......
"""
HEADS["cheesemonger"] = """
......kkkkkk....
....kklBBBBBkk..
...klBBBBbbdbk..
..klBBlBBBbbbdk.
..kBBbbBlbbbdbk.
.kBBbHHHhhhHbk..
.kbhHfffffffHk..
.kHhffffffffHk..
.kHhskkffkkshk..
.kHhfwuffuwfhk..
.kgHsfuffufsYk..
.kYHksffffskk...
.kLHkkkttkk.....
.kHLhk..........
..kLHk..........
..kHhk..........
..kyyk..........
...kk...........
=
.......kkkkkk...
.....kklBBBBBkk.
....klBBBBbbdbk.
...klBBlBBBbbbdk
...kBBbBBlBbdbbk
...kbHHhhHHhbbdk
...kHffHHHHLHbk.
....kfffHHhHHLk.
....khhshHLhHhk.
....kfuwsHffHLk.
....kfufsfYHHhk.
....ksffskgkLHk.
.....kstk..kHhk.
...........kLHk.
...........kyyk.
............k...
=
......kkkkkk....
....kklBBBBBkk..
...klBBBBbbdbk..
..klBBlBBBbbbdk.
..kBBbbBlbbbdbk.
.kBBbbbbbdbdbk..
.klBbkkBBbkkbbk.
.kbBbkblBBkbbdk.
.kbbkHkbbkHkdk..
..kLHHLkkHLHk...
..kHHLHHHLHhk...
...kHHhhHHhk....
....kkhhkkk.....
......kk........
"""
# Bett wears her hair loosely pinned, with a curl falling past each cheek.
HEADS["neighbour"] = """
...kkk.kkkkk....
.kkLHLkLWWLLk...
kLWLHLWWLLHLHk..
kLHHLLLHHHLWLHk.
kHLHLLHHLLhHLHk.
.khLHHLLHsffhLk.
.kLHLHsfffffHLk.
.kLHLsfffffffHk.
..kLHhhffhhfHk..
.kHLfwuffuwfLk..
.kHkLauffufaHhk.
..kkHffffffkLk..
...kLkstffskHk..
...khk.kkkk.k...
....k...........
=
..........kkkk..
......kkkkLWHLk.
....kkLWWLLHLHk.
...kLLLHLHLHLLHk
..kLWLLHLHHLHHhk
..kLLHHLLLHhHLk.
..kHfsHLHHHLHhk.
...kfffHLHLHhhk.
...khhhfHLLHhk..
...kfuwsfLHhhk..
...kfuffskHhk...
...kfafskLHk....
....kstkkHk.....
.....kk.kLk.....
.........kk.....
=
....kkkk.kkk....
...kLWLLkLHLkk..
..kLLHLLLHLWLHk.
.kLLHLHHHLLHHLHk
.kLHHLHLHHLHHLHk
.kLLHLhHHLLHLHhk
.kHLLHHhhHLLHhk.
.kHLHHhhhhhHkk..
..kHHhHHHLHHk...
.kHhHHLLHLHhhk..
.kkhhHHHhhHhkk..
..kHkhhhhhhkk...
..khkkkkkkkHk...
...k.......hk...
...........k....
"""
# Tam's low peaked cap, flyaway hair and long whiskers.
HEADS["elder"] = """
................
....kkkkkkkk....
..kkXXDDDDDkk...
.kXDDDDDDDJDJk..
.kDDJJJJJJJDJAk.
kDJAAAAAAJJJJAk.
.kAAJJJJJJAAkk..
.kHLsfffffsLHk..
.kLLWWLssLWWLk..
..kHfwuffuwfHk..
..kLsfuffufsLk..
..kHLWWssWWLHk..
..kLWWLttLWWLk..
..kWLkLkkLkLHk..
..kLkkkkkkkkHk..
...k........k...
=
................
......kkkkkk....
....kkXDDDDJkk..
..kkXDDDDDJJJJk.
.kDDDDJJJJJJJAk.
kJJAJJJAAAALHAk.
.kkAAAkLWWLLHk..
...kfffHLLWLLHk.
...kWWLsfHhLHHk.
...kfuwsfskLHk..
..ksfuffHLLLHHk.
..kWWWsLWHHhhk..
.kWWLLttWkHhk...
.kWLkLkkLkkk....
.kLkkkkkk.......
..k.............
=
................
....kkkkkkkk....
..kkXDDDDDDkk...
.kXDDDDDDJDDJk..
.kDDDJJJJJJJJkk.
kJJJJJJAAJJJJAk.
.kAAAAAAAAAAAk..
.kHLWLLHLWLLHk..
.kLWLLHLLHHLHk..
.kHLHHLHHLHLHk..
..kLHLLHHLLLHk..
.kLHHHhHHhHHLHk.
..kkhhHhhhHhkk..
....kkkkkkkk....
"""
HEADS["baker"] = """
...kkk..kkkk....
.kkwwwkkwwwwkk..
kwwwCwwwwwCwwwk.
kCwwwCwwwwwwCwCk
.kCwwwwCwwwCwCk.
..kCCCCCCCCCwk..
.kWLLHLWWLHLWLk.
.kLHLffffsfHLHk.
.kLHshhffhhshLk.
.kHhfwuffuwfhHk.
.kLHffuffufsfLk.
.kHLksffffskHLk.
..kk.kkttkk.kk..
=
.....kkk.kkkk...
...kkwwwkwwwwkk.
..kwwCwwwwwCwwwk
..kCwwwwCwwwwCwk
...kwwwCwwwCwCk.
...kCCCCCCCCCk..
...kLHLLWWLHHk..
...kHwffHHLHHLk.
....khhsfHhHHLk.
....kfuwsfkHLhk.
....kfufsfHLHLk.
....ksffsHHLHk..
.....kkstk.kk...
=
...kkk..kkkk....
.kkwwwkkwwwwkk..
kwwwCwwwwwCwwwk.
kCwwwCwwwwwwCwCk
.kCwwwwCwwwCwCk.
..kCCCCCCCCCwk..
.kWLLHLWWLHLWLk.
.kLHHHLWLLHHLHk.
.kLHLHHLLHHLLHk.
.kHHHLHHLHHLHHk.
.kLHHLHHLHHHHLk.
.kHLHhHHhhHhHLk.
..kkkhhhhhkkk...
"""
HEADS["child"] = """
....kk..kk......
...kWLkkWLkk.k..
.kkLWLHLLWLLkLk.
kLHLHLLHHLHLHHk.
.kLHLHHLLHLHHLk.
.kLLHfHLHffHLHk.
.kLhfffLffffhHk.
..kHshhffhhshk..
..khfwuffuwfhk..
..kkffuffufskk..
...ksffffffsk...
....kksttskk....
=
......kk..kk....
....kkLLkkLLkk..
..kkLWLLLHLLWLk.
.kLHLLLHLLLHHHkk
..kHLHLHHHLHHHk.
..kHLHfHHLHHLhk.
...khffLLHhLHhk.
....khhffHhHHHk.
....kfuwsfkhHk..
....kfufsfkhhk..
....kffssskkk...
.....kkstk......
=
....kk..kk......
...kWLkkWLkk.k..
.kkLWLHLLWLLkLk.
kLHLHLLHHLHLHHk.
.kLHLHHLLHLHHLk.
.kLLHHLHLLHHLHk.
.kLHLLHLHLLHHHk.
..kHLHHLLHHHhk..
..khHHHLLHHHhk..
...khHHhhhHhk...
....kkhhhhhkk...
......kkkkk.....
"""
# Cobb's cap, brass pin and compact gold frames.
HEADS["cobb"] = """
.....kkkkkk.....
...kkllBBBbkk...
..klBlBBByGgbk..
..kBBBbbbgYbbk..
..kbbBBBBbbbdk..
..kHkddddkkHhk..
..kHhffffffhHk..
..kHsggffggsHk..
..kgywugguwygk..
..kHsfuffufsHk..
...ksffffffsk...
....kksssskk....
=
......kkkkkk....
....kklBlBBBk...
...klBlBBkYgbk..
...kBBbbbgYbbk..
..kBBBBBBBBbdk..
..kkddddHHHHhk..
....kffsHLHHhk..
....kggsHhhHhk..
....kfuwygHHhk..
....kfufsfHhhk..
....kfffshhkk...
.....kssskk.....
=
.....kkkkkk.....
...kkllBBBbkk...
..klBlBBBbbBbk..
..kBlBBBbbbbbk..
..kBbbbbbbbdbk..
..kdddbbbdddhk..
..kHHLHHLHLHhk..
..kHLLHLHHHHhk..
..khHHHhHLHHhk..
...khHLHHHhhk...
....kkhhhhkk....
......kkkk......
"""
HEADS["emeric"] = """
......kkkkk.....
.....kllBBBkk...
....klBBBBBBbk..
....kBBBBBbbbk..
...kbyyyGyGyyk..
.kkllBBBBBBBbbkk
kBBBBBbbbbbbbddk
.kkHhhddddHHHkk.
..kHHkkffkkhHk..
..kHfwuffuwfHk..
..kLffuffufsLhk.
..kHhffffffhHk..
..khHksffskHhhk.
...khhkkkkkhkk..
....kk.....k....
=
.......kkkkk....
.....kklBBBBk...
.....klBBBBbbk..
....kBBBBBBbbk..
....kGyyyyyyyk..
..kkBBBlBBBbbbkk
klBBBBBBBBbbbdkk
.kkkkddhHHHHHhk.
...khkkHhHHLHhk.
...kfuwsHHLHhhk.
...kfufsfhHLHhk.
...kfffsHhhHhhk.
....ksssHkHhhhk.
.....kkk..khhk..
...........kk...
=
......kkkkk.....
.....kllBBBkk...
....klBBBBBBbk..
....kBBBBBbbbk..
...kbyyyyyyyyk..
.kkllBBBBBBBbbkk
kBBBBBbbbbbbbddk
.kkhddddddddhkk.
..kLHHHLHHHHHk..
..kHhLHHhHHLLk..
..kLHHhHHHLHhk..
..kHhHhHhhHhHk..
..khHhHhhhHhhk..
...khhkhhhkhk...
....kk.kkk.k....
"""

# Windehus. Nessa's ponytail, Maud's pins, Birk's wheat and Jory's feather.
HEADS["shepherd"] = """
.....kkkkk......
...kkHLLHLk.....
..kLHLhyGykkk...
.kLHhyGLLLHHHk..
.kHykLWLHLHLHhk.
kLqkLLHLHhfhHHk.
kHykLHLhffffhHk.
kqkLHhsffffsshk.
.kHHskkffkkshk..
.kHhfwuffuwfhk..
.kYHffuffufsYk..
khkhksffffskkk..
kHhkkksttskk....
.khk..kkkk......
..k.............
=
.........kkkk...
.......kkHLHLkk.
.....kkkhyGyyhHk
....kLLLHHHhyLHk
...kLLHHLHLHqHLk
..kLHhhLLHhHkLHk
...kkfffHLHhkyHk
...kfffffHHhkyHk
...kkkksfhHhkqLk
...kfuwsfskhkqHk
...kfufsfsYhkLhk
...kffssskYkHHk.
....kkstk.kkLhk.
......kk...khk..
............k...
=
......kkkkk.....
....kkHLLHLk....
...kHLyGGyHHk...
..kLLyHLLHyyHk..
.kHLyHLLHLHyLhk.
.kHHyLLHLHHyHHk.
.kHLqLHHLHhqLHk.
.kHLqHHLHHhqhHk.
.kHhHHHLHHhkHk..
..khkLHLHhhkk...
...kHHLHHhhk....
...kHLHHhhk.....
...kHhLHhk......
....khHHhk......
....kHhhk.......
.....khk........
......k.........
"""
HEADS["seamstress"] = """
.....kkkkkk.....
...kkWLLLHHk.Yk.
.kYkLHLHHHHkYk..
..kYLLWLWLHLHk..
..kLWLLHLWLLHk..
.kLLLHHhffHLHhk.
.kLHHffffffLHhk.
.kHLsfssffsHhHk.
..kHhkkffkkhLk..
..kHgwuggugwHk..
..kHgYYffYYgHk..
...kssffffssk...
....kksttskk....
......kkkk......
=
..........kkk...
.........kLLHkYk
......kkkWHHHYk.
....kkLLHLWLLHk.
...kWLLHHLHHLHk.
..kLLHHLLLHHHhk.
...kfffHLHLHhhk.
...kfsfsHLLHhhk.
...khkkshHHLHk..
..kgwugYYYHhhk..
...kYYsfskLHk...
...ksffsfkkk....
....kkstkk......
......kk........
=
.....kkkkkk.....
.kY.kkLLWHLkk...
..kYLLWLLHLLHk..
.kYkHLHHLHLLHk..
..kWLLHhHLHHHk..
.kLHLHHLHLHLLhk.
.kHLhHHHHHHhHLk.
.kLHLhhhhhhHHHk.
..kHHLHHLHLHHk..
..kHLHHLLHHHhk..
..khHhHHhHhhhk..
...kkhhHHhhkk...
.....kkkkkk.....
"""
HEADS["millhand"] = """
.......kkkkk....
....kkkKXKKJkk..
..kkXKKKJJKKJJk.
.kKKKJJJKJJJJIk.
kYJJJJJKKKKKJIk.
.kyYIIJJJJJIIk..
kYygLLWWLLHLHkk.
.kkLffLLffHHLHk.
.kLLskkffkkshk..
..kHfwuffuwfLk..
.kLHwfuffufshHk.
..kkksffffskkk..
....kksttskk....
......kkkk......
=
.......kkkkk....
.....kkKXKKJkk..
...kkXKKKJKKJJk.
..kKKJJJKJJJJJIk
.kkJKKKKKJJJYYIk
kJKKJJJJIIYygIk.
.kkIIILLYyYgLHk.
..kLffLLHgHLHLHk
...kskksHLHLHhk.
...kfuwsfskHLHk.
...kfufwfskLHLk.
...kffssskkHkk..
....kkstkkkk....
......kk........
=
.......kkkkk....
....kkkKXKKJkk..
..kkXKKKJJKKJJk.
.kKKKJJJKJJJJIk.
.kKKKJJJJJJJIYYk
.kIJJJJJJJJYygk.
..kIIIIIIJYygYk.
.kHLHLLWWLgLHkk.
.kLHLHHLHLLHLhk.
..kHLHHLHLHHLhk.
.kLLHhLHHhHLHHk.
..kkhHhhhHhhkk..
....kkhhhhkk....
......kkkk......
"""
HEADS["fiddler"] = """
.kkk...kkkkkk...
kYGgkkkXKKKKJk..
.kYGGgKJJXKKJJk.
.kkYYkgXKKJJJIk.
.kXXKKKJJJIIkk..
kKKKJJIIkhHLHk..
kJJIkLHhfffHHLk.
.kkHhfffsfffHhk.
.kLHskkffkkshHk.
..khfwuffuwfHk..
.kYHffuffufsYk..
..kkksffffskkk..
....kkHhhHkk....
......kHhk......
.......kk.......
=
.........kkk....
.....kkkkGYYkk..
...kkXKKKkGYGgk.
..kXKKKKJgkYYgk.
..kKJJJJJIKKKJk.
..kIIkkhLhJJJJIk
..kHLffHLHhIIIkk
...khfffHHLHHHk.
...kskkshHLHhhk.
...kfuwsfskHHhk.
...kfufsfYkLHk..
...ksffskGkhk...
....kHhhkkkk....
....khHk........
.....kk.........
=
...........kkk..
..kkkkkkkkkGYGk.
.kXKKKXKKkGYgk..
.kKKKXKJJgkkk...
.kKJKKKJJJJKKk..
.kKJJJJJJKKKKJk.
..kIJJIIIIIJJJk.
.kHHHLHLHHLhhkk.
.kHHLHhHHHHLHhk.
..khHLHHhHHhhk..
.kHHhHHhHhHhHhk.
..kkhHhhhHhhkk..
....kkhhhhkk....
......kkkk......
"""
HEADS.update(dregs.HEADS)
TOPS = dict(theo=0, elder=0, hesk=0, crew0=0, crew1=0, crew2=0, merren=0, quest_giver=0, neighbour=0,
            greengrocer=0, cheesemonger=0, baker=0, emeric=0,
            shepherd=0, seamstress=0, millhand=0, fiddler=0, **dict.fromkeys(dregs.HEADS, 0))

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
# Hans's uniform matching the bottom-right portrait & FFVI field-cast style:
# crisp navy surcoat, pale silver upturned collar, diagonal leather baldric & brass buckle, twin steel pauldrons.
WEAR["sentry"] = """
...kllBBBBllk...
..kkyBllBBllBdk.
...klbyBBBBbdk..
...kbBbyGybbdk..
...kbbBbyyybdk..
...kkyykyykyyk..
...kbbkbbkbbdk..
...kBbdkkbbdk...
...kBbk..kbdk...
=
...kllBBBBkkk...
..kkybllBBbdkk..
...kbyBBbbdk....
...kbGyBbbdk....
...kbbyBbbdk....
...kkyykkkkk....
=
...kllBBBBllk...
..kkyBBBBBBbdkk.
...kbBbyBBBBdk..
...kbbBbyBBbdk..
...kdbbBbyybdk..
...kkyykyykyyk..
...kbbkbbkbbdk..
...kBbdkkbbdk...
...kBbk..kbdk...
"""
WEAR["theo"] = """
..kkbbbbbbbdkk..
.kBllBbbbbbdBbk.
kBlBBBbbbdbBbbdk
kBBbbBddBBbdbbdk
.kbbbddBByGgbdk.
..kBBBbbbygbdk..
...kbbbbddddk...
...kbbbyrbbdk...
...kBbybbbdbk...
..kBBgbbdbbddk..
..kkbbddkbbddk..
...kkkk..kkkk...
=
..kkbbbBbbbk....
..kBlBBbbBbbk...
..kBBbbbBlBbdk..
...kbbdBBbbbdk..
...kYGgkbbbdkk..
...krgkkddkk....
...kbbbdbbbdk...
..kBbbdbbbbdk...
..kBBbdbbbddk...
..kkkkkkkkkkk...
=
..kkbbbbbbbdkk..
.kBllBBbbbbbBbk.
kBlBbbbbbBbbBbdk
kBBbbbdbbbdbbbdk
.kbBbbbbbbbbbkk.
..kbbBBBBbbbdk..
...kbbddbbbdk...
...kBbdbbbbdk...
...kBbdBbbddk...
..kBbbdBbbdddk..
..kkbbddkbbddk..
...kkkk..kkkk...
"""
WEAR["elder"] = """
..kkBBBbbbbdkk..
.kBlBBbbdbbBbdk.
.klBBbbdbbBbbdk.
.kBBbdbByYbdbdk.
.kbjkbByYbbdkbk.
.kjLbbbybbbdkjk.
..kbbbybbbbbdk..
...kbybdbbbdk...
..kbybbdbbbbdk..
..kkkkkkkkkkkk..
=
....kBBBBbkk....
...kyBBllBBbk...
...kBbBBbBBbdk..
...kybbdbbbbdk..
...kybdbbbbddk..
...kdbbbbdddk...
=
..kkbBBBBbbdkk..
.kBlBBBBBbbBbdk.
.klBbbBBBBbbbdk.
.kBBbbddbbBbbdk.
.kbbkbbbbbdbbdk.
.kbbkbBbbjOObdk.
..kkkBBBbOOobk..
...kBbbdbjbbk...
..kBbbbdbbbbdk..
..kkkkkkkkkkkk..
"""
WEAR["hesk"] = """
..kkbyyyyyybkk..
.kBlkyGGGyygbbk.
.kBBkgyyyggbbdk.
..kbbyyggbokdk..
...kgygkobbdk...
...kggkobbbdk...
...kkkobbbbdk...
=
....kyGyyygkk...
...kyGyygggBbk..
...kggkyyybbbk..
...kgykBbbbdk...
...kgkkBbbbdk...
....k...........
=
..kkyGyyyyygkk..
.kBlkyGyggykbbk.
.kBBBkggyykBbdk.
....kBoogybk....
....kBbroobk....
.....kkkkook....
.....krowwrkk...
.....kYooYork...
.....krooorok...
......kkkkkk....
"""
WEAR["crew0"] = """
...kywkCCkwyk...
..kkbCywwyCbkk..
...kbBbyyBbdk...
...kbbbkBbbdk...
...krbYkkYrrk...
...kroooYorrk...
...kBbbkkbbdk...
...kBbbkkbbdk...
=
....kCwwybkk....
...kBCyBlBBbk...
...kBykBBBbbk...
...kbbkBBbbdk...
...krbYBbbbdk...
...korrrrrrrk...
=
...kyCCwwCCyk...
..kkbCwwwCCbkk..
...kbByCCybdk...
...kbBbyybbdk...
...kbbrYrbbdk...
...krrroorrrk...
...kBbbkkbbdk...
...kBbbkkbbdk...
"""
WEAR["crew1"] = """
...koykCCkyok...
...koYBCCbYok...
...kroyCCyork...
...koooYYoork...
...koYoooYork...
...kooorroork...
...krrrrrrrrk...
...koorrroork...
...krrrrrrrrk...
=
....kroyBkkk....
...krooBlBBbk...
...kroyBBBbbk...
...koYkBBbbdk...
...koobBbbbdk...
...krrrkkkkkk...
=
...koBBbbbBok...
...kBoBBbbobk...
...kBBoBbobdk...
...kBBbyobbdk...
...kBBoYobbdk...
...kBobbbobdk...
...korrorrrok...
...koorrrrork...
...krrrrrrrrk...
"""
WEAR["crew2"] = """
..kkCwwwwwwCkk..
.kBllCnnCCCnbbk.
..kBbyCwwnbybdk.
...kBybnCbydk...
...kbybkkbydk...
...kroooYorrk...
...kBbbkkbbdk...
...kBbbkkbbdk...
=
...kCwwwwCkk....
..kCnnCCnBBbk...
...knCkBlBBbk...
...kbykBBBbbk...
...kbykBbbbdk...
...korrrrrrrk...
=
..kkCwwwwwwCkk..
..kBlCnnnnCbbk..
...kbyCCCnydk...
...kbyBBBBYdk...
...kbYbbbbYdk...
...krrrrrrrrk...
...kBbbkkbbdk...
...kBbbkkbbdk...
"""
WEAR["neighbour"] = """
..kkGGkfffkGGkk.
.kGGyyyffyGyyyk.
.kyyynGyyGynndk.
..knnyyGyynndk..
...kBBnyynBbk...
...kbbbnYbbdk...
...kbBlbBbbdk...
...kBlBbbBbdk...
..kBllBbbBbbdk..
..klBBbbBBbbdk..
...kkkkkkkkkk...
=
....kkGGyykk....
...kGyGGyyyyk...
...kyynyGyyynk..
...kynnnyyyynk..
...knBkknynnkk..
...kbBbbkknk....
=
..kkGGGGGyykkk..
.kGGyyyyyyyyyk..
.kyyGyyyyyyynk..
..kyyGGyyyynkk..
...knyyyyyndk...
...kdnyyynbdk...
...kbBnnnbbdk...
...kBlBbbBbdk...
..kBllBbbBbbdk..
..klBBbbBBbbdk..
...kkkkkkkkkk...
"""
WEAR["shepherd"] = """
..kkkyyyyyykkk..
.kwwCyGGyyqCwwk.
kCwwCkyyyqkwwCCk
kwwCnkGyqykCwnCk
.kCnkByqyybkCnk.
..kkbBqqkyqkkk..
.....kkk.kk.....
=
...kkkyyykkk....
..kGyyqwwCwCk...
..kyyqwCwCwnCk..
..kyqkwCnnnCnk..
..kqqkknnkCnkk..
...kk..kk.kk....
=
..kkwwwwwwwwkk..
.kwCwwCwwCwwCCk.
kCwwCwwCwwCwwCnk
kwwCnCwwCwwCwnCk
.kCnkCCnnCCkCnk.
..kkbknCnCnkdk..
.....kkkkkk.....
"""
WEAR["seamstress"] = """
..kkbyGyyGybkk..
.kBllBbyyybBlbk.
.kBBlBBbybBbbdk.
kBbbBbbBGbbBbbdk
.kyGyBbyybbGykk.
..kbbdBbyybdk...
...kbbbGYbbdk...
...kbbyGBbbdk...
...kByybbbddk...
..kBbybBBbbbdk..
..kyyybBBbyyyk..
...kkkkkkkkkk...
=
....kkbyyykk....
...klyBBBBlbk...
..kBBkBBlBBbbk..
..kyGyBBBbbbdk..
...kyykyGyykk...
...kyyBkkkk.....
=
..kkBBBBBBbbkk..
.kBllBBlBBBbbbk.
.kBBBlBBbBBbbdk.
kBbbBbbBBbbBbbdk
.kyGyBbbbbBGykk.
..kbbkyGGykdk...
...kbbbyybbdk...
...kbbbGBbbdk...
...kBybbbbddk...
..kBbybBBbbbdk..
..kyyybBBbyyyk..
...kkkkkkkkkk...
"""
WEAR["millhand"] = """
...koykCCkyok...
...koywCCwyok...
...kYGwCCwGYk...
...koyyyyyyok...
...koyGyyyyok...
...koyyyGyyok...
...koywwwyyok...
...koyyCCyyok...
...kooyyyyoak...
=
.....kwykk......
....kGyyBllbk...
...koykBBBbbk...
...kyykBBbbdk...
...kyykBbbbdk...
...kyykkkkkk....
=
...koykkkkyok...
...kByBBBBybk...
...kBBybbybbk...
...kBBbyybbdk...
...kBBybbybdk...
...kByBBbbydk...
...kroyyyyoak...
...koyygyyyok...
...kooyyyyook...
"""
WEAR["fiddler"] = """
..kkGyyyyyygkk..
.kBBGyyGGyygbbk.
.kBBbgyyyyggbdk.
..kGbbgGGgbGbk..
...kGyggygGdk...
...kBBgYggbdk...
....kkyYgkkk....
.....kggk.......
=
....kyyyGyykk...
...kGyyGGyygbk..
...kyygggyyygk..
...kgYkbbgggkk..
...kygkbbkkk....
...kygk.........
=
..kkyyyyyyygkk..
.kBlyGGGyyygbbk.
.kBBkyyyyyykbdk.
....kkggggkk....
.....kyGyk......
.....kyygk......
......kgk.......
"""
PAULDRON = part(12, """
.kkkk...........
kwnenk..........
knneek..........
.kkkk...........
""")
def triple(text, top): return dict(zip(("down","left","up"), (part(top, t) for t in text.strip("\n").split("\n=\n"))))

BODY = dict(larvel="cloak", rando="cloak", hesk="scarf", branto="cloak", korward="scarf",
            miller="apron", theo="robe", merren="coat", crew0="coat", crew1="apron", crew2="coat",
            vetch="coat", dreg0="scarf", dreg1="cloak", sentry="scarf",
            shopkeeper_m="coat", shopkeeper_f="apron", bartender="apron",
            innkeep="robe", quest_giver="cloak", fenn="coat",
            smith="apron", greengrocer="apron", cheesemonger="apron", neighbour="robe",
            elder="coat", baker="apron", child="coat",
            shepherd="scarf", seamstress="robe", millhand="apron", fiddler="scarf",
            drover="coat", rustler0="cloak", rustler1="scarf", pim="cloak", midge="scarf",
            cobb="coat", emeric="cloak")
OLIVE = "32232a 5a4323 898037 b8a34c c87b25 ffd268"
HAIR = {
    "cobb": "321c24 573027 88452f b46941", "emeric": "281929 47313a 847485 b6a5a3",
    "shepherd": "201724 352333 543747 88565a", "seamstress": "493543 83656a c09c90 f4d5b5",
    "millhand": "773427 ba631c eb9938 ffdb7a", "fiddler": "1e1723 33212a 553841 775252",
    "smith": "181422 2c2430 493847 675664", "greengrocer": "381c20 683320 a4532a cd783e",
    "cheesemonger": "171420 271e30 42344c 594b68", "neighbour": "644237 966239 ce9550 f5cf88",
    "elder": "64585e 958a86 d8cbbb fff7df", "baker": "9e5533 cb7d32 f5b748 ffe999",
    "child": "742522 b43b1c e86c26 ffb044",
    "miller": "504248 998075 d8bea2 fff3d8", "korward": "38303d 61535c 92878a d6bb9c",
    "larvel": "3a2020 6e4024 a2683a d09a5c", "rando": "3a2020 6e4024 a2683a d09a5c",
    "hesk": "2a1a20 502e24 7c4a30 ac7046", "branto": "5c1c1c a03c1c dc6a24 ffa044",
    "theo": "634354 997377 d8ae90 ffe7bf", "merren": "4d1e26 88341b bc5923 f5983b",
    "crew0": "221c28 3e3440 645660 90808a", "crew1": "391c27 653022 a64927 d88c48",
    "crew2": "613d27 9c652f cd9040 ffd782", "sentry": "3a1e14 643620 925632 bc7846",
    "shopkeeper_m": "321e1a 5e3626 925838 c48458",
    "shopkeeper_f": "461c22 7c3228 b85634 e88e52",
    "bartender": "201a24 3c303a 624c50 927672",
    "innkeep": "4a241a 7d4026 b2653c dea06e",
    "quest_giver": "3c3a4c 6e6b82 a8a4bc e2e0f0",
    "fenn": "5c3e28 96682f cc9a48 f0cc7c",
    **dregs.HAIR}
WEAR_INK = {
    "cobb": "10262e 1a474e 2a6f72 55a59a ce8e39 ffce60", "emeric": "351326 691c35 9c263b d24b4d d78e20 ffd06a",
    "shepherd": "14292c 1d4941 337458 65a26b cf3622 ff6336",
    "seamstress": "321832 612345 97375a d86c84 e07a65 ffc06e",
    "millhand": "463742 96705b e4b577 ffedc2 b96926 ffb448",
    "fiddler": "31112d 621c3e 922445 d34a50 e99319 ffe484",
    "smith": "242331 393644 5b5560 81818d 98502d cd7d46",
    "greengrocer": "1a3925 30622e 5b983e 9acf68 b38250 e8bd80",
    "cheesemonger": "193066 255599 438acf 8fd2ff d6d5c8 fffff3",
    "neighbour": "322143 5f447e 906bb4 bf99d7 a69494 ebd3bd",
    "elder": "242f25 425036 758046 9ca75c 936b47 e8aa60",
    "baker": "622829 963927 ce6031 ed9d55 e5dccc fffff7",
    "child": "522817 9f591b e29c27 ffda5a c97323 fff0a0",
    "branto": "4a1420 7a1e22 ac3024 d8523a e3911f ffe074", "miller": "142d38 23515a 358484 95cbb4 b45127 f89c43",
    "korward": "24243f 414968 7984a1 bccde0 f0a030 ffd868", "theo": "241733 392249 64426b 927086 b16d38 f7c255",
    "merren": "491729 8b201c c33719 f96d21 dc7a21 ffc760", "larvel": OLIVE, "rando": OLIVE,
    "hesk": "25312d 455035 758040 b5b35b ed9729 ffdb69", "crew0": "251f35 493555 745779 a987a0 cf772b ffd55a",
    **dregs.CLOTH,
    "crew1": "382635 63505c 9b7980 d9b89e d47920 ffda64", "crew2": "1f253b 304454 446971 73a0a0 d07933 ffce72",
    "sentry": "182242 293d72 425f9e d6e2f0 8f5328 ffd258",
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
        "sentry": "5c6884 404a64 262e42",
        "shopkeeper_m": "7c6a58 5c4e42 3c322e",
        "shopkeeper_f": "6e4c58 4e3440 34222c",
        "bartender": "5c5c6c 404252 282a38",
        "innkeep": "70584c 523e38 382828",
        "quest_giver": "48567c 303a5a 1e243a",
        "fenn": "6c6258 4e4640 342e30"}
LEGS.update(smith="5c5558 39313a 302637", greengrocer=LEGS["larvel"],
            cheesemonger="6ca8dd 4576b8 1a3a6a", neighbour=LEGS["shopkeeper_f"],
            elder=LEGS["miller"], baker="c6613d 94452c 643227", child=LEGS["larvel"])
LEGS.update(shepherd="77604a 554034 352731", seamstress="984057 76284b 4c2038",
            pim="6e5a58 493b40 302430", midge="6c5864 4a384c 292032",
            cobb="7a5038 51312a 301d26", emeric="493044 302033 211827",
            millhand="675a70 4b4053 2d2334", fiddler="604456 42243c 321d33",
            drover="5c6078 3e4258 262839", rustler0=LEGS["dreg1"], rustler1="75584a 503a34 30262a")
PLAIN = {"W": "l", "y": "B"}
CAST = {}
for who, kind in BODY.items():
    p = {}
    for d, art in triple(HEADS[who], TOPS.get(who, 1)).items(): p["head", d] = art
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
    if name == "korward":
        put(PAULDRON if src == "down" else mirror(PAULDRON), drop)
    elif name == "sentry":
        put(PAULDRON, drop)
        put(mirror(PAULDRON), drop)
    if name in dregs.HEADS:
        field_stride.paint(px, 1, 12+drop, p["shoulder"], flip=src == "up")
        if src == "down":
            field_stride.paint(px, 6, 16+drop, "PjzP/Okpk")
        else:
            field_stride.paint(px, 5, 13+drop, "GyOyyO/.kOOyOk/....kyOk")
    if name == "elder":
        # The crook is in Tam's right hand. The tip stays planted as he dips.
        back = src == "up"
        field_stride.paint(px, 1, 15+drop, ".jO/..j", flip=back)
        field_stride.paint(px, 0, 17, ".kkk/kfsok/kYOjk/kjk/kOk/kjk/.k", flip=back)
    put(p["head", src], drop)
    return px


def pose(name, direction, phase):
    """Rest is separate. Front and rear alternate contacts through a neutral passing pose."""
    npc = CAST.get(name)
    if direction in ("left", "right"):
        px = field_stride.profile(name, phase, npc)
        if name == "elder":
            field_stride.paint(px, 8, 15, "jO/Oj")
            if phase is None:
                field_stride.paint(px, 1, 16, ".kkk/kfsoBbbk/kjkkkkk/kOk/kjk/kOk/kjk/.k")
            else:
                field_stride.paint(px, 1, 16, ".kkk/kfsrk/kjkk/kOk/kjk/kOk/.k")
        if direction == "right":
            px = mirror(px)
    else:
        step = 0 if phase is None else (1, 1, 0, 0, -1, -1, 0, 0)[phase]
        px = npc_vertical(name, direction, step+1) if npc else field_stride.vertical(name, direction, step)
    if name == "child":
        # Shorter jumper and legs, with the same planted feet as the adults.
        px = {(x, y + (3 if y < 14 else 1 if y < 19 else 0)): i
              for (x, y), i in px.items() if y not in (14, 15, 19)}
    if name in COAT:
        px = {(x, y): COAT[name].get(i, i) if y >= UNDER_THE_CAP else i for (x, y), i in px.items()}
    assert all(0 <= x < 16 and 0 <= y < HEIGHT for x, y in px), (name, direction, phase)
    return px


# Eye ink is independent of hair, clothing and the ivory whites.
EYES = {
    "cobb": "4c2825", "emeric": "55362b",
    "shepherd": "52231d", "seamstress": "45302a", "millhand": "284977", "fiddler": "291723",
    "smith": "4c2620", "greengrocer": "305536", "cheesemonger": "30191f",
    "neighbour": "4d4634", "elder": "384354", "baker": "57381d", "child": "275046",
    "retri": "743614", "temur": "35202a", "theo": "10348c",
    "branto": "673019", "hesk": "50401e", "korward": "334052",
    "larvel": "563217", "rando": "563217", "merren": "793713", "miller": "33475a",
    "crew0": "37232a", "crew1": "563217", "crew2": "434326", "sentry": "4c2d1c",
    "shopkeeper_m": "3c542e", "shopkeeper_f": "6e3622", "bartender": "3a261c",
    "innkeep": "30526c", "quest_giver": "b87a1c", "fenn": "2c5aa0",
    **dregs.EYES,
}


def palette(name, job=None):
    if job:
        return {**field_stride.costume(job), "E": EYES[name]}
    ink = {**FIX, "u": EYES[name], "q": "c23a20", "a": "7a3c34", "e": "6a7490", "v": "936157"}
    if name in dregs.HEADS:
        ink.update({**dregs.DETAIL, **dregs.OWN.get(name, {})})
    if name == "korward":
        ink["Z"] = "82571d"  # Hazel in the front light. Keep the profile in shadow.
    if name == "shepherd":
        ink.update(f="dc8043", s="a7472f", t="72252a", q="8f2220", C="edc392", n="ac7351")
    elif name == "neighbour":
        ink.update(a="df886b", n="645466", s="d17b54")
    elif name == "millhand":
        ink.update(I="292038", J="403656", K="665e8d", X="a593a6")
    elif name == "fiddler":
        ink.update(f="bb5c33", s="843626", t="5b2121", I="4b0f2a", J="841533", K="bf2238", X="f14643")
    elif name == "greengrocer":
        ink.update(A="80461e", J="c78f36", D="e8b446", X="ffe07d")
    elif name == "elder":
        ink.update(A="3f3139", J="66505a", D="937876", X="c3a69a", j="775036", O="cb945f")
    elif name == "crew2":
        ink.update(J="637987", X="a9c8d4")
    elif name == "cheesemonger":
        ink.update(f="b86b43", s="87402a", t="572328")
    ink.update(zip("hHLW", HAIR[name].split()))
    if name == "sentry":
        ink.update(I="2a3140", J="5a667c", K="8e9cb2", M="bc7846", W="e6eef8")
    ink.update(zip("dbBlyG", WEAR_INK[name].split()))
    ink.update(zip("123", LEGS[name].split()))
    return ink


def build(folder=OUT, only=None):
    folder.mkdir(parents=True, exist_ok=True)
    width = 16 * (1 + PHASES)
    names = only if only else ("retri", "temur", *CAST)
    for name in names:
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
