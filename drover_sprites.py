"""The first drawings of the Drover and his two Rustlers, kept for reference.

The game doesn't use them: the men are made from the cast's own parts now, in
prepare_dregs.py. prepare_drovers_cast.py still uses stamp and finish, for the
beasts. Battle frames have a 32 px cell with boots on row 27. Field frames use
a 16 x 24 cell with nine steps per facing.
"""
import pygame

# Hat leather, scarlet wool, slate coat, old brass, face, and beard.
INK = {key: pygame.Color("#"+value) for key, value in zip(
    "kdahHjrROnbBlgyYsfwuvVq",
    ("181420 35212b 633830 975339 cc894d f6c372 71212b c53525 ff7140 "
     "252237 373853 515777 8291ac 945129 e4a33e ffe594 cd6539 f6b777 fff1ca "
     "514358 907a79 d0b599 241b26").split())}
MOSS = {**INK, **{k: pygame.Color("#"+v) for k, v in zip(
    "nbBlrROuvV", "25232a 34432a 647734 a8b557 572437 983c31 e26533 41212a 883b29 d77731".split())}}


def stamp(pic, ink, x, y, rows):
    for j, row in enumerate(rows.split("/")):
        for i, key in enumerate(row):
            if key != ".":
                pic.set_at((x+i, y+j), ink[key])


def finish(pic):
    """Close the outside of the drawing with one native pixel of outline."""
    mask = pygame.mask.from_surface(pic)
    edge = pygame.mask.Mask(pic.get_size())
    for offset in ((0, -1), (-1, 0), (0, 1), (1, 0)):
        edge.draw(mask, offset)
    edge.erase(mask, (0, 0))
    edge.to_surface(surface=pic, setcolor=INK["k"], unsetcolor=None)
    return pic


# Broad felt brim, a pheasant feather and a brass clasp above the left ear.
HAT = ("..OO...HHhh/..ROO.HjHHhha/...rOahHHhhaa/....ryRRRrrrd...h/"
       "h..ahYyrddaaaahHh/aHHHHHHHHHHhhaa/.daaaaaaaaaadd")
CHIN = ("...dvuussskd/..auVsffwkfs/..uvVsfswkff/...uvvVsffss/"
        "...uuVVVwwVv/....uvVvkdV/...ruvvVVv/....ruuvv/......du")
CAP = ("....aaahh/..ahHHhhha/.aHHhhaaaahh/.hhaadddddhHh/"
       ".aaagyYykgyyk/dardyYwlkywk/.dabayyykgak")
MASK = ("..aaasffkff/..dassffkfs/..dbrrrRROO/..dbrRRRRr/"
        "...drOORrr/....drrrd")
COAT = ("...llBBBBb/..lBllBBbbn/.vlBBkBbbyBk/vVBbBggbbybk/"
        "VvbbBBygbgbk/ubnbBBbyyybk/.bdabbbbaydk/.daHHhahyk/"
        ".bdbbbaayyb/.nblBbknbbbk/bbBbbnknbbb/nbbnndkndd")
SLEEVE = (".lBB/llBBb/lBBbb/Bbbnkb/BbbbaHh/.bbaHjyka/..naHyyhh/...kahha")
BOOT = ("BBb/bbn/gyg/ahak/ahHha/dddadd")
SCARF = "....rROORRrr/..rrrRROOORr/.rROOrrrRRr/ROOr...rrr"


def battle_frame(boss, pose):
    """0 rest, 1–2 breathe, 3–4 whirl, 5 cast, 6–7 reel in."""
    pic = pygame.Surface((32, 32), pygame.SRCALPHA)
    ink = INK if boss else MOSS
    dx = (0, 0, -1, -1, -2, 2, 1, 0)[pose]
    dy = (0, 1, 0, 0, 1, 1, 2, 1)[pose] + (0 if boss else 1)
    x, y = 6 + dx, 1 + dy

    def put(u, v, pattern):
        stamp(pic, ink, x+u, y+v, pattern)

    # Throwing arm and the free end of the lariat pass behind the brim.
    loops = (
        [(21,18),(25,16),(29,17),(30,20),(28,23),(25,23),(24,20),(26,19),(28,20)],
        [(21,19),(26,17),(29,19),(29,22),(26,24),(24,22),(25,20),(27,20)],
        [(20,17),(26,16),(29,18),(28,21),(25,22),(23,20),(25,18)],
        [(22,13),(27,10),(28,6),(25,3),(18,1),(10,1),(4,4),(3,7),(6,9)],
        [(20,11),(24,7),(22,3),(17,1),(8,2),(3,5),(2,10),(5,13)],
        [(25,16),(28,14),(30,10)],
        [(24,20),(29,21),(30,24),(28,26),(22,26),(19,24)],
        [(21,19),(26,18),(30,20),(29,24),(26,25),(23,23),(24,21)],
    )
    rope = loops[pose]
    pygame.draw.lines(pic, ink["h"], False, rope)
    for point in rope[1::2]:
        pic.set_at(point, ink["j"])
    ex, ey = rope[0]
    pygame.draw.line(pic, ink["k"], (x+11, y+16), (ex, ey), 5)
    pygame.draw.line(pic, ink["B"], (x+11, y+16), (ex, ey), 3)
    stamp(pic, ink, ex-1, ey-1, "yyy/Hhha/aha")
    stamp(pic, ink, 16 + max(0, dx), 21, BOOT.replace("B", "b").replace("H", "a"))
    stamp(pic, ink, 10 + min(0, dx), 21, BOOT)
    put(2, 12, COAT)
    put(0, 11 - int(pose in (2, 4, 5)), SCARF)
    put(2, 14, SLEEVE)
    put(0, 0, HAT if boss else CAP)
    put(2, 6, CHIN if boss else MASK)
    if not boss:
        put(2, 13, "Rr/Or/.Rr/.rR")
        put(5, 14, "lyy/yyg/gyY")
    return finish(pic)


# Faces in the field. The pair by the fire wear the same coat, with a
# copper crest on the lookout and tinted goggles on the rope man.
FRONT = {
    "drover": (".O...HHhh/.RO.HjHHha/..OaHHhaaa/..ayRRRRra/"
               "h.hyYdddddah.h/aHHHHHHHHHHHha/.daaaaaaaaadd/"
               "..vvssffssvu/..Vvkffffkvv/..uvkfssfkvu/...uVVwwVVv/...vVvkkvVv/....uvVVvu"),
    "rustler0": ("......RR/.....ROO/....RlBBB/...lBllBBb/..lBBlyBBbb/"
                 "..bbyyYyybb/..lyaksskyl/..bbsffffbb/..bbkffffkb/..bnkfssfkn/...bRRROOr/....rrRRr"),
    "rustler1": (".....HHhh/...hHHhaaaa/..hHHhhaaaah/..HHhhadddaa/"
                 "..dayyydyyya/.aagywlkywlg/..adyyykgyya/..adsffffsda/..abkffffkba/..dbkfssfkbd/...rROOOORr/....rRRRrr"),
}
SIDE = {
    "drover": ("..O..HHhh/..ROHjHHha/...OaHHhaaa/...ayRRRRra/"
               "h..ayYdddahhhH/aHHHHHHHHHHHha/.daaaaaaaadd/"
               "...duVvsssk/...auvffwkf/....uvfswkff/...auvVVVff/....uuVVwkV/.....uvvVV"),
    "rustler0": ("....RR/...ROOR/...rlBBB/...lBllBBb/..lBBlyBBbb/"
                 "..bbyyYyybbb/..lyyaasskk/..bbbasffkf/..bbbasffkf/...bnRRfss/...bRROOOr/....rRRRr"),
    "rustler1": (".....HHhh/...hHHhaaaa/..hHHhhaaaah/..HHhhadddaa/"
                 "..daaadgyyyk/..aaadkyYwl/..adbbagyyg/..adbasffkf/..abbasffkf/...bbrRfss/...rrROOOr/....rRRRr"),
}
BACK = {
    "drover": "...auuuuvu/...uvVvvuu/...vVvvvvv/...uvuvvuu/....rrRRr/....RROrr",
    "rustler0": "..bBlBBbBbB/..nbBBlBBbb/..bbbBbyybb/..bbbnnbbbb/...bbnbbbb/....rRrrr",
    "rustler1": "..ahHhhhhha/..hhaaahhaa/..daaaaddad/..byybbbyyb/...abbbbba/....rRrrr",
}
BODY = ("...lBBBBBb/...BlBBBbb/.lBBBROORbBb/.BBblbRRlbBbb/bBbbyBbbgybBb/"
        "bbaabBbbbaaab/ayyahhYyhhaya/ahhdbbyybbdha/.ddblBbbBbbd/...bbbbbbb")


def walker(who):
    ink = INK if who == "drover" else MOSS
    out = pygame.Surface((144, 96), pygame.SRCALPHA)
    for col, stride in enumerate((0, 1, 2, 1, 0, -1, -2, -1, 0)):
        for row in (0, 1, 2, 3):
            pic = pygame.Surface((16, 24), pygame.SRCALPHA)
            side, back = row in (1, 2), row == 3
            bob = int(abs(stride) == 2)
            for sign in (-1, 1):
                x = 6 + sign*(stride if side else 2)
                top = 19 - int(sign*stride > 0)
                stamp(pic, ink, x, top, "bBb/gyg/aha/ahhh")
            if side:
                stamp(pic, ink, 3, 10+bob, "..lBBBb/.lBBRRRR/llBBbRRr/BBbkbyBb/bbbybbBa/bbaHhayy/.ahhHbBb/.ddabbbB/.bbbbb")
                stamp(pic, ink, 5-stride, 13+bob, "lBB/BBb/bbb/yyy/Hha/aaa")
            else:
                stamp(pic, ink, 1, 10+bob, BODY)
                if back:
                    stamp(pic, ink, 5, 12+bob, "RRrrRR/rrROrr/BBROBb/Bbrrbb/baaaab/BBBBbb")
            pattern = (SIDE if side else FRONT)[who]
            if back:
                pattern = "/".join(pattern.split("/")[:-6]) + "/" + BACK[who]
            stamp(pic, ink, 1, 1+bob, pattern)
            pic = finish(pic)
            out.blit(pygame.transform.flip(pic, row == 1, False), (16*col, 24*row))
    return out


def dragged():
    """Feet toward the taut end of the chain, clutching the brim."""
    pic = pygame.Surface((24, 16), pygame.SRCALPHA)
    stamp(pic, INK, 1, 1, "...Hha/.HHhha..hh/.HaRhaaahHh/HhyRdhauvVh...llBbbah/"
          "HhYrdhvuVwRf.BlBBbyaah/HaaadhuskwRROOynnbgyhh/.addavvfffRRRbbybkaaa/"
          "..dhuVvssRBlBBbbbblBba/.OOauvvkrblBbkdnBBbgyh/RR..uuulBBbyhh..bbbaah/"
          ".....ubbbyyahha....ddd/.......ddaaadd")
    return finish(pic)
