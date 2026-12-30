"""Draw the small icons for elements, ailments and kinds of move into assets/icons.

Each is a 9x9 drawing in a small frame of its own colour (15x15), about as tall as the words beside it.
Run this again after changing a drawing.
"""
from pathlib import Path

from elements import COLORS
from statuses import AILMENTS

OUT = Path(__file__).resolve().parent / "assets" / "icons"
EDGE = "#120e2c"
# The frame's colour: the element's or the ailment's own, and these for the rest.
FRAMES = {**{name: ailment.color for name, ailment in AILMENTS.items()}, **COLORS,
          "plain": "#76829a", "physical": "#c9d3df", "magical": "#f08be8", "heal": "#7fe07f", "guard": "#7ea6ec",
          "boost": "#6ccbf5", "weaken": "#f0809c", "coin": "#f0c257"}

ICONS = {
    # ---------------------------------------------------------------- elements
    "fire": ({"w": "#fff6bd", "a": "#ffc53a", "b": "#f4682a", "c": "#b5301f"}, """
....b....
...bb....
...bbb.b.
.b.bbbbb.
.bbbabbb.
bbbaaabbb
bbaawaabb
cbaawwabc
.ccaaacc."""),
    "water": ({"w": "#ffffff", "a": "#a5dcff", "b": "#4b9ff5", "c": "#2a62c4"}, """
....a....
...aab...
...abb...
..aabbb..
..abbbb..
.aabbbbb.
.wabbbbc.
.bwabbcc.
..bbccc.."""),
    "ice": ({"a": "#ecfcff", "b": "#86dcf7"}, """
....a....
.a.bab.a.
..a.a.a..
.b.aaa.b.
aaaabaaaa
.b.aaa.b.
..a.a.a..
.a.bab.a.
....a...."""),
    "earth": ({"a": "#e0b272", "b": "#ad7540", "c": "#6f4627"}, """
...aaa...
..aabbb..
.aabbbbc.
aabbabbcc
abbaabbcc
abbbbbbcc
bbbcbbccc
bbccbbccc
.bcccbcc."""),
    "wind": ({"a": "#d2ffe6", "b": "#62dba6"}, """
aaaaaaaa.
.bbbbbbbb
.........
.aaaaaa..
..bbbbb..
.........
..aaaa...
...bb....
...a....."""),
    "light": ({"w": "#ffffff", "a": "#fffbe6", "b": "#efe6c4"}, """
....a....
.a.....a.
...bbb...
..bwwwb..
a.bwwwb.a
..bwwwb..
...bbb...
.a.....a.
....a...."""),
    "dark": ({"a": "#d4b0fb", "b": "#9360db", "c": "#5f3a9e"}, """
...aaa...
.aabb....
.abb.....
aabb.....
abbb....a
abbbb..ab
.bbbbbbb.
.cbbbbbc.
...ccc..."""),
    "ancient": ({"w": "#fffde2", "a": "#ffe773", "b": "#f3bd16", "c": "#ae7c08"}, """
....a....
...aba...
..ab.ba..
.ab.w.bb.
ab.www.bb
.bb.w.bc.
..bb.bc..
...bbc...
....c...."""),
    "plain": ({"a": "#aeb8c8", "b": "#76829a"}, """
.........
.........
...aaa...
..a...b..
..a...b..
..a...b..
...bbb...
.........
........."""),
    # ------------------------------------------------------- physical or magical
    "physical": ({"w": "#ffffff", "a": "#c9d3df", "b": "#8492a8", "h": "#d29544"}, """
.......ww
......wab
.....wab.
....wab..
.h.wab...
.hhab....
..hhh....
.hh.hh...
hh......."""),
    "magical": ({"w": "#ffffff", "a": "#ffb3f6", "b": "#e05fd6", "h": "#c78d52"}, """
.....b...
.....a...
....bab..
..baawaab
....bab..
...h.a...
..hh.b...
.hh......
hh......."""),
    # ---------------------------------------------------------------- ailments
    "poison": ({"a": "#8fe07f", "b": "#54a94c", "k": "#17331d"}, """
.aaaaaaa.
aaaaaaaab
akkaaakkb
akkaaakkb
aaaakaaab
.aaaaaab.
..akaka..
..bkbkb..
........."""),
    "frozen": ({"a": "#e8fbff", "b": "#8edcf4", "c": "#4b9cc8"}, """
....a....
...aab...
.a.abb...
ab.abb.a.
abbabbcab
abbabbbab
abbabbbbc
.bbabbbc.
..cbbcc.."""),
    "darkness": ({"w": "#f7f2ff", "a": "#a893d6", "k": "#5b3aa8", "s": "#ff6b5e"}, """
.......ss
......ss.
..aaass..
.awwss.a.
awkss.kwa
.wss.kwa.
.ss.wwa..
ss.aa....
s........"""),
    "silence": ({"a": "#f0c2e2", "x": "#8d2f6d"}, """
.aaaaaaa.
aaaaaaaaa
aaxaaaxaa
aaaxaxaaa
aaaaxaaaa
aaaxaxaaa
aaxaaaxaa
.aaaaaaa.
..aa....."""),
    "webbed": ({"a": "#f0eefb", "b": "#b9b6da"}, """
aaaaaaaaa
aa.b..b..
a.ab..b..
abba..b..
a...ab...
a...ba...
abbb..a..
a......a.
a.......a"""),
    "sundered": ({"a": "#ffc58f", "b": "#f08d4c", "c": "#a8501f"}, """
aaaa.bbbb
abbb.bbbc
abb.bbbbc
abbb.bbbc
abbbb.bbc
.abb.bbc.
.ab.bbbc.
..ab.bc..
...b.c..."""),
    "slow": ({"a": "#c5dcf8", "b": "#7ea9e0", "s": "#f2dd9b"}, """
aaaaaaaaa
.b.....b.
.bsssssb.
..bsssb..
...bsb...
..b.s.b..
.b.sss.b.
.bsssssb.
aaaaaaaaa"""),
    "bogged": ({"g": "#e2d6b4", "h": "#b3a171", "a": "#b08d4c", "b": "#7b5f33"}, """
...gg....
...gh....
...gh....
...ggg...
...gghh..
aa.....aa
aaaaaaaaa
bbaabbaab
.bbbbbbb."""),
    "sinking": ({"w": "#fff0c4", "a": "#a98748", "b": "#71562f"}, """
...www...
...www...
.wwwwwww.
..wwwww..
...www...
a...w...a
aaa...aaa
baaaaaaab
.bbbabbb."""),
    # ------------------------------------------------------------ support moves
    "heal": ({"a": "#c9ffb9", "b": "#5fd267", "c": "#2f8c43"}, """
...aab...
...abb...
...abb...
aaaabbbbb
abbbbbbbc
bbbbbbccc
...bbc...
...bbc...
...bcc..."""),
    "guard": ({"w": "#ffffff", "a": "#a9c9f7", "b": "#5b8be0", "c": "#3459ab"}, """
aaaabbbbb
awwabbbbc
awaabbbbc
aaaabbbbc
aaaabbbbc
.aaabbbc.
.aaabbbc.
..aabbc..
...abc..."""),
    "boost": ({"a": "#c4f1ff", "b": "#48b9ee", "c": "#2276ad"}, """
....a....
...aab...
..aabbb..
.aabbbbb.
aaabbbccc
..abbbc..
..abbbc..
..abbbc..
..ccccc.."""),
    "weaken": ({"a": "#ffc7d2", "b": "#ee5f82", "c": "#a62c50"}, """
..aaaaa..
..abbbc..
..abbbc..
..abbbc..
aaabbbccc
.abbbbbc.
..abbbc..
...abc...
....c...."""),
    "coin": ({"w": "#fffbd0", "a": "#ffdf70", "b": "#e2a52c", "c": "#94651a"}, """
..aaaaa..
.aabbbbc.
aabwwwbbc
abbwbbbbc
abbwbbbbc
abbwwwbcc
abbbbbbcc
.bbbbbcc.
..ccccc.."""),
}


def draw(name):
    import pygame
    colors, art = ICONS[name]
    rows = art.strip("\n").split("\n")
    assert len(rows) == 9 and all(len(row) == 9 for row in rows), name
    edge, frame = pygame.Color(EDGE), pygame.Color(FRAMES[name])
    image = pygame.Surface((15, 15), pygame.SRCALPHA)
    image.fill(edge, (1, 0, 13, 15))
    image.fill(edge, (0, 1, 15, 13))
    image.fill(edge.lerp(frame, .75), (2, 1, 11, 13))
    image.fill(edge.lerp(frame, .75), (1, 2, 13, 11))
    image.fill(edge.lerp(frame, .16), (2, 2, 11, 11))
    for y, row in enumerate(rows):
        for x, key in enumerate(row):
            if key != ".":
                image.set_at((3 + x, 3 + y), pygame.Color(colors[key]))
    return image


def main():
    import pygame
    OUT.mkdir(parents=True, exist_ok=True)
    for name in ICONS:
        pygame.image.save(draw(name), str(OUT / f"{name}.png"))
    print(len(ICONS), "icons in", OUT)


if __name__ == "__main__":
    main()
