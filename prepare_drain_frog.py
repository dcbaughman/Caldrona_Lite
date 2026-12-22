"""Paint the Waterway Drain Toad at native resolution. Run to rebuild both PNGs.

The pins for the rear foot and near fingertips are independent of the back
and dewlap. Local y=28 is the floor, with room above for the inhale.
"""
from pathlib import Path
from prepare_party_profiles import png

W, H = 52, 36
COLORS = dict(k="120f1e", n="19212d", d="193532", f="23503b", g="417344", m="7c994c",
              h="b7c26a", b="50573e", s="929149", a="cebd68", i="fff0ad", r="b4491d",
              o="ff8121", y="ffcc52", w="fffcec", t="532038", u="922e46", p="ee5969",
              l="ffac87", R="eb2033", L="ff8074", B="446030", S="76a432", A="c2dc42", I="f6ff96")
INK = {key: bytes.fromhex(color+"ff") for key, color in COLORS.items()}
INK["."] = bytes(4)

# Skin rolls up over the rigid eye socket. Keep the spots fixed to the spine.
BACK = """
..........kkkkkkkk
......kkkkgmmhhmmgkkkk
....kkgmhmmgggggggmmgkk
...kgmmggggddfgggmmhhmmgkk
.kkhmgffgdnndfgggggmgmggmgkk
kgmggffffddfffgfgffgggggfgmk
ggfffddfffffgmfddfffffffgfgmk
ffddnndffddffffgffffddffgggmk
"""
HEAD = """
...gmmhhmgk
..gmggfffgmk
.gmfddnnddfgk
gfddkkkknnfgmk
fddkooywkkdfgk
ffdkokkkokdfggk
ffdnroooknfggmgk
fffdnkkndfggfgmk
fgggmgggffddffdk
fgffddkkkkkkkkkk
ffkkkk
nk
"""
THIGH = """
.....kgmmmg
....kmhhmmgnn
...kmgggghmggnd
..kmgggffgmmgfdn
.kgmfddffggggfdn
.kggddnfffgmgfdnk
kgffdnffggmgffdnk
kffdnfffgmgfffdnk
kfddnffggfffddnk
kddnndfffffddnk
kndnnddddnnnnk
.knnnnnnnndnk
..kknddddffk
"""
HAND = """
...ffgggf
..gmgfffd
.gmgffdnk
.ggffdnkk
kfffdggk
kndddfgfk
.knndndgmgfkk
...kkfdkkddgmk
..kfgkfgkkkkk
..kkk.kkk
"""

# The throat unfolds in successive bands of ochre skin, from chin to belly.
# Each band is a full hand-drawn row below the muzzle, with its own outline.
SACS = (
    "ggsssabiask/gddggsbiasbk/ggsasbbsbk/saisbbkk/sbbkk/kkk",
    "ggssassbiask/gddggsasaisk/ggsaisabsbk/saasbbsskk/ssbbbbkk/bbkkkk/kk",
    "ggssassbaiask/gddggsabiassk/ggsasaisaasbk/saiasasassbk/sasbbsssbkk/ssbbbbsbk/bbbbkkk/kkkk",
    "ggssassbaiask/gddggsabiaaask/ggsasaisaaassk/saiasasaaaassk/ssaaasassasbk/ssassbbsssbk/bssbbbbsbkk/bbbbbkkk/kkkkk",
    "ggssassbaaaask/gddggsabiaaaask/ggsasaisaaiaask/saiasasaaaaiasbk/saaaaaasaaasssbk/ssaaasssaaassbk/ssasbbssassbbk/bsssbbbbsbbkk/bbbbbbbbkkk/kkkkkkkk",
    "ggssassbaaaassk/gddggsabiaaaaask/ggsasaisaaiaaaask/saiasasaaaaiiaask/saaaaaaasaaaiaask/ssaaaasssaaaassbk/sssassbssaaassbbk/bsssbbbssasssbkk/bbbbsbbssssbbk/kkbbbbbbbbkkk/..kkkkkkkk",
    "ggssassbaaaassk/gddggsabiaaaaassk/ggsasaisaaiaaaaask/saiasasaaaaiiaaask/saaaaaasaaiiiiiaask/ssaaaaassaaaaaaasbk/ssaaaasssaaiaaassbk/bssassbbssaaaassbbk/bsssbbbsssaasssbbk/bbbbsbbbssssbbbkk/kkbbbbbbbbbbkkk/..kkkkkkkkkk",
    "ggssassbaaaassk/gddggsabiaaaaassk/ggsasaisaaiaaaaask/saiasasaaaaiiaaaaak/saaaaaasaaiiiiiiaask/ssaaaaassaiiiiaiaask/ssaaaasssaaiaaaaassk/bssassbbssaaaaasssbk/bsssbbbsssaaassssbbk/bbbbsbbbssasssbbbkk/kkbbbbbbbbbbbbkkk/..kkkkkkkkkkkk",
)

# Separate jaw keys for the hiss, open mouth and the tongue at release.
JAWS = (
    "ggttttttttttkk/ftuuuppppppukk/gsaaaaaasaaask/saisasassbbkk/ssassbbbkk/bbbbbkk/kkkkk",
    "ggttttttttttkk/ftuttttttttkk/ftuuuuuuttkk/ftpuplllpppukk/gsaaassaaaaask/saiasasssssbbk/ssasbbbbbkkk/bbbbbkkkk/kkkkk",
    "ggttttttttttkk/ftutttttttkk/ftuuuttttkk/ftupplllpppppk/gtupppppuuuk/gsaaaaasaaaask/saiasassssbbk/ssasbbbbbkk/bbbbbkkkk/kkkkk",
)


def pose(breath=0, *, lid=0, jaw=0, reach=0, driven=False, venom=False):
    frame = [["."]*W for _ in range(H)]

    def draw(x, y, art):
        for j, row in enumerate(art.strip().replace("/", "\n").splitlines()):
            for i, color in enumerate(row):
                if color != ".":
                    assert 0 <= x+i+6 < W and 0 <= y+j+5 < H
                    frame[y+j+5][x+i+6] = color

    lift = (0, 0, 1, 1, 2, 2, 3, 3)[breath] + int(jaw >= 2)
    dx = (0, 0, 0, 1, 1, 1, 2, 2)[breath] + reach
    arch = (0, 1, 1, 2, 2, 3, 4, 5)[breath]
    heel = max(0, breath-4)
    # Far hand and the webbing visible between the leg and the belly.
    draw(28+dx, 21, "..knffk/.kdgggk/knffgffk/kddggknfkk/knnkdfkknk/..k.kkk")
    draw(10, 20, "ndffggggfff/ndbbsssbbbk/nbbsaaaassbk/kbbssssbbbk/.kkbbbbkkk/...kkkk")
    for y in range(11-arch, 23):
        draw(9, y, "d"*8 + "f"*(15+dx))
    for y in range(11-arch, 14):
        draw(max(4, 17-arch-y), y, "dgfgffddf")
    draw(8, 22, "fggssssssbb/dfsaaassbb/ndbsbbbbb/knndnnnk")
    draw(6, 6-arch, BACK)
    if arch >= 2:
        draw(5, 12-arch, "kmg/kfg/.fg")
    if arch >= 3:
        draw(4, 13-arch, "kgg/kfg/dfg")
    if arch >= 4:
        draw(3, 14-arch, "kgf/kfg/kdd")
    draw(16, 13-arch, "ddffffg/ndfffff/fffgfff/fffffnn/ffffddgf")
    draw(17, 14-arch, "ffdg./fdndf/ffdfg/fgfff")
    draw(16, 17-arch, "dfggm/dfgff/dfd")
    draw(20, 18-lift, "dfffggg/ffffggg/fffggsf/fffgsbg/ffgsbbs/fgsbbbk/gsbbbk/sbbbk/bbkk/kk")
    draw(20, 21, "dfgggfffggg/dfgsbbsgssg/ffgsasssbbk/ndbsasbbbkk/knbbsbbbkk/.kkkkkkk")
    if breath > 3 or jaw >= 2:
        draw(20, 23, "fgasaaaassbs/gbssaassssb/nbbsssssbbk/knbbbbsbbbk/.kkkkkkkkk")
    # The lower lip, fingertips and head are layered over the throat.
    draw(24+dx, 20-lift, JAWS[jaw-1] if jaw else SACS[breath])
    if venom:
        # The charge spreads out from the throat. Leave the flanks in shadow.
        for y in range(25-lift, 34):
            for x in range(30+dx, W):
                if not jaw or y > 29-lift:
                    frame[y][x] = frame[y][x].translate(str.maketrans("bsai","BSAI"))
        if jaw:
            draw(30+dx, 20-lift, (".AAAAS", ".ASIISA/SAIIAAS", "SAAIS/BAAAS")[jaw-1])
        else:
            draw(31+dx, 21-lift, ".i.S/AAI.S/SA.")
    draw(23+dx, 10-lift, HEAD)
    if lid == 1:
        draw(26+dx, 14-lift, "fgmmgg/koywok/krrrkn")
    if lid == 2:
        draw(26+dx, 14-lift, "fgmmgg/ddfffd/kkkkkn")
    if driven:
        draw(26+dx, 14-lift, "kRRLwk/kRkkkR/nRRRkn")
    # Flex the knee while the toes stay planted. The foreleg braces outwards.
    draw(1-heel, 11, THIGH)
    draw(5-heel, 24, "knnfffkk/."+"knnd"+"f"*heel+"fggmmk/..kddd"+"f"*heel+"fffk/..k"+"k"*(heel+7))
    draw(16-heel, 19, HAND)
    for y, line in enumerate(frame):
        # Ink the exposed silhouette where the moving layers overlap.
        for x, c in enumerate(line):
            if c != "." and (x == 0 or x == W-1 or line[x-1] == "." or line[x+1] == "."
                             or frame[y-1][x] == "." or frame[y+1][x] == "."):
                line[x] = "k"
    return frame


def frames():
    return ([pose(n) for n in range(8)] +
            [pose(1, lid=1), pose(1, lid=2),
             pose(4, jaw=1, reach=1), pose(3, jaw=2, reach=2),
             pose(2, jaw=3, reach=4), pose(1, jaw=2, reach=3), pose(1, jaw=1, reach=1),
             pose(2, jaw=3, reach=4, driven=True),
             pose(5, venom=True), pose(6, venom=True), pose(7, venom=True),
             pose(4, jaw=1, reach=1, venom=True), pose(3, jaw=2, reach=2, venom=True),
             pose(2, jaw=3, reach=4, venom=True)])


def build(folder):
    folder.mkdir(parents=True, exist_ok=True)
    art = frames()
    garnet = dict(INK)
    for key, rgb in dict(n="3c1127", d="62132e", f="941132", g="ca193b", m="fc4048",
                         h="ff9163", b="721631", s="bb2b40", a="ff6355",
                         B="951631", S="fa3051", A="ff7756").items():
        garnet[key] = bytes.fromhex(rgb+"ff")
    rows = [b"".join(garnet[c] for cell in art for c in cell[y]) for y in range(H)]
    png(folder / "waterway-frog-garnet.png", rows, W*len(art))
    for name, cells in (("waterway-frog", art[:1]), ("waterway-frog-stride", art[1:])):
        rows = [b"".join(INK[c] for cell in cells for c in cell[y]) for y in range(H)]
        png(folder / (name+".png"), rows, W*len(cells))


if __name__ == "__main__":
    build(Path(__file__).resolve().parent / "assets" / "battle")
