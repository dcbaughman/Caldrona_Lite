"""The Dregs of Windehus. One set of faces for 16x24 field cells and 32x32 combat.

All heads face down, left and up. The combatant faces right, so the profile is
reversed over a new fighting stance. Coordinates are native pixels, boots on
row 27 like the party. No automatic resizing or outlining.
"""
from pathlib import Path

from prepare_party_profiles import png

# Four moss tones, orange sash and its sunlit fold. A red stone in a brass setting
# marks the crew. Keep the metal cool and the eye whites warm like the party.
CLOTH = {
    "vetch": "20242a 465629 80943e c0ca62 e85c19 ffa634",
    "dreg0": "1d2228 384a26 718334 acc159 de5214 ff9226",
    "dreg1": "1b2123 3b5224 78943b bcd258 eb5617 ff9d2c",
}
DETAIL = dict(O="96371c", j="ff3435", J="ffaaa0", z="731932",
              I="383449", m="6d7891", M="c1ced5", p="ffdc73", P="bd7726")
HAIR = {"vetch": "211c29 423042 714753 b07758",
        "dreg0": "4b2020 863321 c65924 f49433",
        "dreg1": "231824 453037 805044 c08156"}
EYES = {"vetch": "43263e", "dreg0": "61311e", "dreg1": "284035"}

# Vetch's silk knot and forked beard, the Bruiser's riveted iron brow and
# copper beard, and the Lookout's pointed hood and high orange face wrap.
HEADS = {
    "vetch": """
......kk..kk....
....kkLHkkHk....
...kLLHHHHhkk...
..kLHhhhHHHHhk..
..khkkGGyyOOkk..
.kGGyyGGyppyyyk.
.kyyOOyyPjzOOOk.
..khHHsffssHhk..
..khfkksfkkfhk..
..kHkwuffuwkHk..
..kpfsuffusfpk..
...kHhfsshHhk...
....khHhhHhk....
.....khHhhk.....
......khkk......
=
.........kkkk...
.......kkLHhkk..
....kkkHLLHhhk..
...kHLHHHhhhkk..
..kkGGGyyOOhhk..
.kyyGppyyyyOkkk.
..kOyjzOOhkGyyk.
...ksffshHhkOyk.
...kkksfHhhk..k.
...kfuwsfHkpk...
...kfufsfHhpk...
...kHsshhHhk....
...khHHhhhk.....
....khHhhk......
....khkk........
=
......kk..kk....
....kkHHkkHk....
...kLLHHHHhkk...
..kHHhhHHHHhhk..
..kkOOyyyyyykk..
.kGyyyGGyyOyyyk.
.kyyyOGyykGyyOk.
..kOOkGyykyOOk..
..kHhkyOkHkyhk..
..khHkykHhhkk...
..kphhHHHhhpk...
...kkhhhhhkk....
.....kkkkk......
""",
    "dreg0": """
.......kkk......
.....kkWLLkk....
....kWLLLHkk....
...kImmMMmIIk...
..kImMmmMIImIk..
..kmMmImMmmIIk..
.kkPPPPppPPPPkk.
.kmMImImMImImmk.
.kIsfkkMMkkfsIk.
.kIkkwuffuwkkIk.
.kmpkfuffufkpmk.
..kkLLssssLLkk..
...kLHLLLLHHk...
...kHHHLLHHhk...
....khHpPHhk....
.....kkkkkk.....
=
......kkkk......
.....kWLLHk.....
.....kLLHHkk....
...kkmMMmmIIk...
..kmMmmmmmIIIk..
..kmImMmmmImIk..
.kppPPPPPPPPPk..
.kMmImImmmImIk..
..kIkksskkmIIk..
..kmfuwsHkMpIk..
..kIfufsHkmPkk..
...kLLsLHHkk....
..kLLLHHHHhk....
...kHLLHHhk.....
...kHpPHhk......
....kkkkk.......
=
.......kkk......
.....kkLLHkk....
....kLLLHHkk....
...kImmmMmIIk...
..kImMmmMmmIIk..
..kmMmImMmmIIk..
.kkPPPPppPPPPkk.
.kmMImImMImImmk.
.kImmmImMmImIIk.
.kImImmmmmmImIk.
.kkPIIIIIIIIPkk.
...kkHHHHHHkk...
....khHHHhhk....
.....kkkkkk.....
""",
    "dreg1": """
......kkkkk.....
....kkllBBbk....
...klBBBBbbdk...
..klBlBBbbbdkk..
..kBlBBBbbbdkk..
.kBlBbkkkbbbdk..
.kBBkkGyykkbdk..
.kBksOyyyOskbk..
.kbkfkksskkfdk..
.kdkfwuffuwfkk..
.kbksfuffufskk..
..kkGyyyyyOkk...
...kyyOOOyyk....
....kOOyyOk.....
.....kkkkk......
=
........kkkkk...
......kklBBbdk..
....kklBBBbbdk..
...klBlBBBBbdk..
..klBBBbbbbbdk..
..kBBbbbdbbbbk..
.kBkkGGykkbbbdk.
..ksOyyyObkbbdk.
...kkksssdkbbdk.
...kfuwsfdkbdk..
...kfufsskbddk..
..kGGyyOOkbdk...
...kyOOyykkk....
....kyyOkk......
.....kkk........
=
......kkkkk.....
....kkllBBbk....
...klBBBBbbdk...
..klBlBBbbbdkk..
..kBlBBBbbbdkk..
.kBlBbbbbbbbdk..
.kBBbbbbdbbbdk..
.kBBbbbbbddbdk..
.kbBbbbbbbddkk..
.kdbBbbbbbdkk...
.kbbbbbddbdkk...
..kkbdddddk.....
....kkkkkk......
""",
}


# The same red clasp is set into three different shoulder pieces.
SHOULDER = {
    "vetch": ".kkk/kpGyk/kyjzk/kObbk/.kkk",
    "dreg0": ".kkkk/kMMmmk/kmImIk/kPjpPk/.kkkk",
    "dreg1": ".kkk/klBBk/kByOk/kbjzk/.kkk",
}
ROLES = {"vetch": "vetch", "bruiser": "dreg0", "thief": "dreg1"}
BOOTS = """
.kkkkkkkkkk
.klBbdkBbbk
.kBb12kk12k
.k123kkPmIk
.kPMmIkkPotk
.kaooOkkkkkk
ktaaooPk
kkkkkkkk
"""
COATS = {
    "vetch": ".kkkkkkkkkk/klBBGyykBBbk/kBBbyGOppBBk/kBbbbyjzlbk/kbdbbOPybbk/kdkkrrrrPpk/kBBbyyOyyOk/kBbOOkbbbk/kOOkk.kbbk/kk.....kkk",
    "bruiser": ".kkkkkkkkkk/kmmMBbbBmmmk/kImkBbyOkImk/kkbkkyGybkk/kBbdkOybbbk/kbbdbPjPdbk/kaarrppraak/kbBGyOyybbk/kbbOk.kkbbk/.kkk....kkk",
    "thief": ".kkkkkkkkk/kBlBBBykkbk/kBBlbbOGyyk/kbBBdbbOyOk/kdbbbppjkBk/kbbbrkaakbk/kddraappppk/kbBByyOyyOk/kbbykkkbbk/kOkk...kkk",
}
# Offset, dip, grip X and grip Y. Two breathing poses followed by gather,
# lift, strike, follow-through, and return. Frame zero is the resting sheet.
POSES = (
    (0, 0, 23, 18), (0, 1, 23, 19), (0, 0, 24, 17),
    (-2, 1, 20, 17), (-1, 0, 22, 14), (2, 1, 26, 17),
    (2, 2, 25, 20), (1, 1, 23, 19),
)


def _line(points):
    """Join integer points with a continuous, single-pixel stroke."""
    for (x, y), (u, v) in zip(points, points[1:]):
        steps = max(abs(u-x), abs(v-y), 1)
        for i in range(steps+1):
            yield round(x+(u-x)*i/steps), round(y+(v-y)*i/steps)


def pose(role, index):
    who = ROLES[role]
    dx, dy, gx, gy = POSES[index]
    px = {}

    def stamp(x, y, art):
        for j, row in enumerate(art.strip().replace("/", "\n").splitlines()):
            for i, ink in enumerate(row):
                if ink != ".":
                    px[x+i, y+j] = ink

    def stroke(path, ink, edge="k"):
        pts = set(_line(path))
        for x, y in pts:
            for i, j in ((0, 1), (0, -1), (-1, 0), (1, 0)):
                px[x+i, y+j] = edge
        for pt in pts:
            px[pt] = ink

    # Rest and follow-through share the rear foot. Plant a wider leading boot on impact.
    stamp(10, 20, BOOTS)
    if index in (5, 6):
        stamp(18, 21, "kBbbk/.k12bk/..kPmk/..kaatk/..kkkkk")
    stamp(10+dx, 13+dy, COATS[role])
    if role == "vetch":
        stamp(7+dx, 15+dy, "..kByk/.kByOk/.kbOk/kbyOk/kOk/.k")
    if role == "thief":
        stamp(7+dx, 14+dy, "...kGy/.kkOy/kGOOk/.kkk" if index in (2, 4, 5) else "...kGy/..kOy/.kGOk/.kOk/kOk/kk")

    # Far arm reaches the weapon. The near padded sleeve crosses the torso.
    stroke([(19+dx, 16+dy), (21+dx, 18+dy), (gx, gy)], "B")
    stamp(10+dx, 15+dy, SHOULDER[who])
    stamp(10+dx, 18+dy, "klBbk/kBBbk/kOyykk/.kpfsk/..kkk")
    if role == "bruiser":
        # The round buckler is made from a barrel end, with two iron hoops.
        stamp(7+dx, 17+dy, "..kkk/.kPMmkk/kMayaaIk/kmOOOPIk/kmaPPaIk/.kmIIIk/..kkkk")
    elif role == "vetch":
        stamp(15+dx, 18+dy, "kyGyk/kyObk/kBBbk/kByOk")
    else:
        stamp(15+dx, 18+dy, "kBBbk/kaPpk/kyyyk/kOGOk")
    if index in (2, 4, 5):
        stamp(12+dx, 16+dy, "PJP/Pjz")
    if index in (3, 4, 5, 6):
        stamp(11+dx, 17+dy, "kbBlbk/.kbByyk/..kkafk/....kk")

    # Head sits at the party's brow line. Keep the two eye pixels clear of the grip.
    face = HEADS[who].strip().split("\n=\n")[1]
    stamp(8+dx, 2+dy, "\n".join(row[::-1] for row in face.splitlines()))

    if role == "vetch":
        # A dock hook with a brass ferrule and cold steel crook.
        if index in (5, 6):
            stroke([(15, gy+6), (gx, gy), (30, gy-2)], "P")
            stamp(27, gy-5, "kkk/kMkMk/.kMmk/..kmk/..kk")
        else:
            tip = gx + (3 if index == 2 else 2)
            stroke([(gx-1, 26), (gx, gy), (tip, 8+dy)], "P")
            stamp(tip-1, 4+dy, ".kkk/kMMmk/kMkImk/kmkkMk/kpk.k/kOk")
    elif role == "bruiser":
        # Cut-down piling, bound with iron and capped with studs.
        if index in (5, 6):
            stroke([(gx-4, gy+1), (28, gy)], "P")
            stamp(26, gy-4, ".kkk/kMmmk/kIImk/kPook/ktaak/kmmIk/.kkk")
        else:
            tx = gx + (1 if index == 3 else 3)
            stroke([(gx-1, gy+3), (gx, gy), (tx, gy-8)], "a")
            stamp(tx-2, gy-11, ".kkk/kpMkMk/kMmIIk/kPaoak/koaark/kmmIk/.kkk")
    else:
        # The loose lash uncoils on the windup. A longer live lash is drawn to a driven toad.
        paths = (
            [(25,16),(29,17),(30,21),(28,24),(25,24),(24,22),(25,20),(27,20),(28,21)],
            [(25,17),(29,18),(30,22),(28,25),(25,25),(24,23),(25,21),(27,21),(28,22)],
            [(26,15),(30,17),(30,21),(27,23),(25,22),(25,20),(27,19),(28,20)],
            [(23,14),(26,9),(25,5),(21,2),(15,1),(10,2),(7,5)],
            [(24,11),(27,6),(26,3),(22,1),(16,1),(11,3)],
            [(29,15),(30,14)], [(28,19),(30,21),(29,24),(26,25)],
            [(26,17),(30,19),(30,23),(27,25),(25,24),(25,22)],
        )
        stroke([(gx,gy),*paths[index]], "P")
        stamp(gx, gy-2, ".kk/kGk/kk")
    stamp(gx-2, gy-1, ".kkk/kffsk/kask/.kk")
    assert all(0 <= x < 32 and 0 <= y < 32 for x, y in px), (role, index)
    return px


def build(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for role, who in ROLES.items():
        colors = dict(k="181420", f="f8c088", s="c86838", w="fff8dc", t="6f2e22",
                      a="984828", o="b45e2c", r="502531", u=EYES[who], **DETAIL)
        colors.update(zip("dbBlyG", CLOTH[who].split()))
        colors.update(zip("hHLW", HAIR[who].split()))
        colors.update(zip("123", ("a69983", "766853", "3d3136")))
        for suffix, cells in (("", [0]), ("-stride", range(1, len(POSES)))):
            width = 32 * len(cells)
            rows = [bytearray(width*4) for _ in range(32)]
            for col, index in enumerate(cells):
                for (x, y), key in pose(role, index).items():
                    i = (col*32+x)*4
                    rows[y][i:i+4] = bytes.fromhex(colors[key]+"ff")
            png(folder / f"dreg-{role}{suffix}.png", rows, width)


if __name__ == "__main__":
    build(Path(__file__).resolve().parent / "assets" / "battle")

