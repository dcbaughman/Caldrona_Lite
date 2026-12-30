"""Field pixel drawings. All side views use one pair of legs, four beats apart.

In profile the character faces left. The planted sole moves two pixels right
per beat to cancel the body's travel. The other foot rolls up and passes it.
The far arm only peeks out on steps and the near arm swings across the belt.
"""

from prepare_party_profiles import CLOTH

INK = dict(zip("kHgyGsfwdbBlciatmurh", (
    "181420 874018 c87818 f8bb30 ffe888 c86838 f8c088 fff8dc 182060 303878 "
    "5058a8 8098d0 b0b8d8 e0d8bc 984828 602830 282033 514052 936157 8c4438"
).split()))

LEGS = (
    (1, "....kBBbk/...klBbk/..klBbk/..kicck/.kgatk/kaattk/kkkkkk"),
    (3, "..klBBk/.klBBbk/.kBBbk/..kick/.kgatk/kaattk/kkkkkk"),
    (5, ".klBBk/.kBBbk/.kbBbk/..kick/.kgatk/kaattk/kkkkkk"),
    (7, "kBBbk/klBbk/.kBBbk/..kick/.kgatk/kaattk/kkkkkk"),
    (7, "kBBbk/.klBbk/..kBBbk/...kickk/..kgatk/..katk/..kkk"),
    (7, "klBbk/.kBBbkkk/..kBicgak/...kicatk/...katkk/...kkk"),
    (4, ".klBBbk/klBBbkkkk/.kBicggatk/...kaattkk/...kkakk/.....k"),
    (2, "..klBBbk/.klBbkk/..kick/.kgatk/.kaattk/.kkkkkk"),
)

# Just a cuff and fingertips beyond the coat at the ends of the stride.
FAR = (
    (2, ".kk/kbk/kyk/kfk/.kk"),
    (3, "kk/kbk/kyk/kfk/kk"),
    (3, "kk/kbk/kyk/kk"),
    (10, ".kk/kbk/kyk/kfk/kk"),
    (12, "kk/kbk/kfk/kk"),
    (10, ".kk/kbk/kyk/kfk/kk"),
    (3, "kk/kbk/kyk/kk"),
    (3, "kk/kbk/kyk/kfk/kk"),
)

NEAR = (
    (8, ".kkk/klBBk/kBBbbk/.kBbBk/..kbbbk/...kyyk/...kfsk/....kk"),
    (8, ".kkk/klBBk/kBBbk/kBbbk/.kbbk/.kyyk/.kfsk/..kk"),
    (7, ".kkk/klBBk/kBBbk/kBbbk/kdbbk/kygyk/kfsk/.kk"),
    (5, "...kkk/..klBBk/..kBBbk/.kBbbk/kgybk/kfsk/.kk"),
    (3, "....kkk/...klBBk/..kBBBBk/.kylBbbk/kffybkk/ksfkk/.kk"),
    (4, "...kkk/..klBBk/..kBBbk/.kBbbk/kgybk/kfsk/.kk"),
    (6, "..kkk/.klBBk/.kBBbk/.kBbbk/kbdbk/kygyk/kfsk/.kk"),
    (8, "kkk/klBBk/kBBbk/kBbbk/.kbbk/.kyyk/.kfsk/..kk"),
)

HEAD = {
    ("retri", "down"): """
......kk..kk
...kk.kykkGk
..kGykyGGyGyk
.kgyGGGGyygyyk
..kGyyGygyyggk
.kygyyysyggygyk
..kggsffgsHggk
..kHfkkffkkfHk
...kkwEffEwkk
...ksfEffEfsk
....hsffffsh
.....ksffsk
......kkkk
""",
    ("retri", "left"): """
.....kk
..kk.kykk.kk
.kGykyGGykyk
.kyGGGyyGyygk
..kgyyyggygyyk
.kygygsyyyggk
..kkwffsgyggyk
...kffksgHgHk
...kfEwsfgkgyk
...kfEfsfkkkgk
...kffssk..kk
....ksk
""",
    ("retri", "up"): """
......kk..kk
...kk.kykkGk
..kGykyGGyGyk
.kgyGGGGyygyyk
..kGyGyygyyggk
.kygyygyyggygyk
..kggyyggHgHyk
..kHgyggHggHk
...kggHgHggHk
...kHgHggHHk
....kkHgHHk
......kHkk
""",
    ("temur", "down"): """
.........kkkk
......kkkruumk
....kkummuumk
...kruiruumkk
..kumruummyGk
..kmuusffsumk
..kumsfffssumk
..kmhkkffkkhmk
..kmkwEffEwkmk
...ksfEffEfsk
...kmrsffsrmk
....kuhrrhuk
.....krmurk
......kmuk
.......kk
""",
    ("temur", "left"): """
..........kkk
........kkrumk
.....kkkmmuumk
....kruiumdmkk
...kurummmkyk
...kmummmmkmmk
...kwffsmmkumk
...kffkhmukmuk
...kfEwsfmkkmk
...kfEfummkkmk
...krhuummk.k
...kurummk
....kumuk
.....kkk
""",
    ("temur", "up"): """
....kkkkk
...kruiuumkk
..kmruuumrumk
..kuumumuuumk
..kmuummuummk
..kmmumummumk
..kummmmmmmuk
..kmummmmmumk
...kmmummmmk
....kmmmmmk
.....kkkkk
""",
}

COAT = {
    "retri": """
...kkk....kkk
..kyBbk..kbByk
..kgBbykkybBgk
..kyGlbddblGyk
..kbybBlBbbybk
...kgbbBbbbgk
...katgGGgatk
...kyBblBbbgk
...kgBbkkbBgk
....kbbkkbbk
""",
    "temur": """
...kkk....kkk
..kwcik..kicwk
.kiwibbkkbbiwik
..kikBlbbBkick
...kllBbBlBbk
...kdbBlBybdk
...katagyatak
...kbBbbbbBbk
...kdbBkkBbdk
....kbbkkbbk
""",
    "back": """
...kkkkkkkkkk
..kyBBllllBByk
..kgbBBBBBBbgk
..kbbbbbBbbbbk
...kblBBbbbdk
...kdbbbBbbdk
...ktaaaaaatk
...kybbBlbbyk
...kgBbkbbBgk
....kbbkkbbk
""",
    "fur": """
...kkkkkkkkkk
..kwiiiccciiwk
.kiiwcwwwciiwik
..kckBBlBBkcck
...kbbBlBbbbk
...kdbbbBbbdk
...ktaaaaaatk
...kbbbBlbbbk
...kdBbkbBbdk
....kbbkkbbk
""",
}

BOOTS = "....klBkkBbk/....kbbkkdbk/....kBikkcBk/....kackkctk/...kgaakktaak/...kkkkkkkkkk"
STEP = "....kbbkkBlk/....kdbklBBk/....kctklBick/....kkkkaatk/.......kaaytk/.......kkkkkk"
HEEL = "....klBkkbbk/....klBkkctk/....kickkatk/....katkkkkk/...kaatk/...kkkkk"
ARM = "..kk/.klBk/.kBBk/kBBbk/kbbBk/.kgyk/.kffk/..ksk/...k"
AHEAD = "..kk/.klBk/kBBbk/kBBbk/kygyk/.kfsk/..kk"
BEHIND = "..kk/.klBk/.kBbk/.kbbk/.kdbk/.kygk/..ksk/...k"

# Preserve skin, eyes, and hair when a job changes the six cloth colors.
FACE = dict(zip("dyG", "DYQ"))
SHADOW = dict(zip("lBbicgat", "Bbdclart"))
NPC_LEG = dict(zip("lBbdicatrgy", "123312orvgo"))
NPC_SHADE = dict(zip("lBbdicgatr", "233323ovrv"))

SIDE = {
    "retri": ".kkkkkk/kygBBlBk/kbybBBbyk/kylbBbblk/kbbblbbbk/kbbbBbdkk/ktaggaatk/kyBBblbyk/kgbbkBbgk",
    "temur": ".kkkkkk/kBiwwiik/kblBBbick/kBbbBbdbk/kbbblbbdk/kdBbbbbdk/katggaatk/kbBBblbbk/kdbbkBbdk",
    "town": ".kkkkkk/kblBBbbk/kBBbbBbbk/kBlBBbbdk/kbbblbbdk/kdBbbbbdk/kroogorrk/kbBBblbbk/kdbbkBbdk",
}


def costume(job):
    return {**INK, **{v: INK[k] for k, v in FACE.items()}, **dict(zip("dbBlyG", CLOTH[job].split()))}


def paint(px, x, y, drawing, *, flip=False, colors=None):
    """One letter per native pixel. Slashes separate short rows, dots leave the layer below visible."""
    for j, line in enumerate(drawing.strip().replace("\n", "/").split("/")):
        for i, c in enumerate(line):
            if c != ".":
                px[15-x-i if flip else x+i, y+j] = colors.get(c, c) if colors else c


def vertical(name, direction, step):
    """Party front and back. The planted foot and the forward arm are on opposite sides."""
    px = {}
    back = direction == "up"
    temur = name == "temur"
    paint(px, 0, 18, (HEEL if back else STEP) if step else BOOTS, flip=step < 0)
    coat = ("fur" if temur else "back") if back else name
    paint(px, 0, 10, COAT[coat])
    for right in (False, True):
        swing = -step if right != back else step
        paint(px, 0, 11, {0: ARM, 1: AHEAD, -1: BEHIND}[swing], flip=right)
    if back and step:
        paint(px, 0, 13, "kBBbk/kBbbk/kbdbk/.kygk/.kfsk/..kk", flip=step > 0)
        paint(px, 1, 13, "kBlk/kbBk/.kyk/..kk/..kk", flip=step < 0)
    for right in (False, True):
        if temur:
            paint(px, 1, 10, "..kkk/.kiwi/kwick/.kc", flip=right)
        elif not back:
            paint(px, 3, 11, ".kg/kGy/.ky/..g", flip=right)
    paint(px, 0, 0, HEAD[name, direction], colors=FACE)
    if temur and back:
        paint(px, 6, 0, ".kkk/kruumk/kuumk/.kmmk/.kygk/.kumk/.kmuk/.kumk/..kmk", colors=FACE)
        paint(px, 8+step, 9, "kmuk/.kmk/..k")
    return px


def profile(name, phase, npc=None):
    """Draw either the resting profile (phase None) or one of eight travel poses."""
    px = {}
    resting = phase is None
    drop = 1 if resting else int(phase % 4 < 2)
    if resting:
        paint(px, 4, 17, "kbbkbBbk/kBbklBbk/kcikibbk/katkkick/kkkkaaak/..kaattk/..kkkkkk",
              colors=NPC_LEG if npc else None)
        near_x, near = NEAR[2]
    else:
        x, leg = LEGS[(phase+4) % 8]
        paint(px, x, 17, leg, colors=NPC_SHADE if npc else SHADOW)
        far_x, far = FAR[phase]
        near_x, near = NEAR[phase]

        if npc and phase == 0:
            far_x -= 1
        paint(px, far_x, 13+drop, far)
    coat = SIDE["town" if npc else name]
    paint(px, 4, 9+drop, coat + ("/..b...d" if resting else ""))
    if npc:
        # The outer garment moves with the shoulders. Keep the cuff, knees and boots clear.
        px.update({(x, y+drop-1): ink for (x, y), ink in npc["wear"]["left"].items() if y <= 17})

    if not resting:
        x, leg = LEGS[phase]
        paint(px, x, 17, leg, colors=NPC_LEG if npc else None)
    if npc:
        # Let the hem flare just over the knee, leaving the swinging boot in silhouette.
        hem = {"apron": "kyygk/kygk", "robe": "kBbbbbbddk/kBbbbbddkk/.kbbkkbbk",
               "coat": "kBbbkbbbdk", "cloak": ".....kBbdk/......kkk"}.get(npc["kind"])
        if hem:
            paint(px, 3, 17+drop, hem)
    if npc and phase == 4:
        # Let the fingertip clear wide cloaks at the back of the stride.
        paint(px, far_x, 13+drop, far)
    paint(px, near_x, 11 if resting else 11+drop, near)
    shoulder = 8 if phase in (0, 1, 7) else 7
    top = 0 if resting else drop
    if npc:
        if "shoulder" in npc:
            paint(px, shoulder, 11+top, npc["shoulder"])
        if name in ("korward", "sentry"):
            paint(px, shoulder, 11+top, ".kkkk/kwnenk/knneek/.kkkk")
        px.update({(x, y+top): ink for (x, y), ink in npc["head", "left"].items()})
    else:
        if name == "temur":
            paint(px, shoulder, 10+top, "..kkk/.kwiwk/kiwcck/.kc")
        else:
            paint(px, shoulder, 11+top, ".kyk/kGylk/.lBB")
        paint(px, 0, top, HEAD[name, "left"], colors=FACE)
        if name == "temur" and not resting and phase % 4 in (1, 2):
            paint(px, 12, 7+top, ("kmuk" if phase % 4 == 1 else "kmk") + "/.kuk/..k")
    return px

