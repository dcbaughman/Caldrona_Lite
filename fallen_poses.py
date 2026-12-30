"""Fainted party members, drawn on the same 32-pixel grid as the walking sprites."""

# View from above. The near hand is the lowest point on the floor plane.
# Each character has a different line from the crown to the far boot.
POSES = {
    "retri": """
......................kk
.................kkkkkiak
.....kk..kk...kkkbllBiatk
..kk.kYkkYkkkkBlbyBBbctk
.kYQkYQQQYYklBBbkydddkkkkk
kkYQQQYYQYJklBBbkBlBBkkiak
.kJYYJYYYJHkbbdkabbbbiwatk
kYYQYJYJgJkklBBbkkdddcattk
.kkYYJHJJHklBBbk.kkkkktkk
.kJYJJHsfkBBbbk......kk
kJkkHksffkliik
.k..kkkkkffck
........kffsk
.........kkk
""",
    "temur": """
...kkk...............kk
..kuumkk........kkkkkiak
.kruummYkk..kkkkllBBbiatk
.kummkQruukklBBybbbbdctk
..kkkruuruuklBBykddkkkk
...kruuumumkBBbakBlBkkkk
..kruuummmmkbbkdbbBBciak
..kuummfsruuklBBkkdbcatk
..kummffkfhuklBBbkkkkktk
...kmuffkfuklBbbk....kk
...kmuuhrukwiibk
....kkmumkfffck
......kkksfssk
.........kkkk
""",
    "seren": """
.....................kkk
...............kkkkkklak
......kkkkkkkkklyblBciak
....kkrruummklByBbbbcctk
...krrruurrmmlybBdkkkkk
..krruuruuruumybBBlBBckkk
..kruuruummuuvlBBbbbbciak
.kuuruuumsffkvlBkkkddcttk
.kuuumumsffklBbbk..kkkkk
kummumvmffkclibk
.kvmmuvvkkkffck
..kkvmmvvksfsk
....kkkkk.kkk
""",
    "rando": """
........kkk
.......kffck.......kkkk
.......ksfckkkkkkkkliak
....kkkkklBBllbylBBbiatk
..kkrruuklBBlBbaBbbbctk
.kurruruukBBbbykddddkk
.kuuurrrukbbbdkakllBikkk
kruuruuumkklBBBkkbbBciak
.kuuumumuklBBBBkbdddcatk
.kmummmsfkBlBbk.kkkkktkk
..kvmvfskiibbk......kk
...kkkskfficbk
.....kkksfskk
........kkk
""",
    "larvel": """
...................kkk
...............kkkklcak
............kkklBBbciak
.......kkkkklBBybbdctk
.....kkuuurklBBybkkkk
...kkurruuuklBBbkybbikkk
..kurrururmmkbbbkbBlBciak
..kuuruuummuklBBbkkbbcatk
..kruuumuuumklBBbk.kkkkk
...kummuffskkbbbBk
...kmmffkffkiilbk
....kuffkfskwick
.....kssskffssk
......kkksfskk
.........kkk
""",
}

# The loose ponytail and bent legs lead into Temur's resting pose.
AIRBORNE = """
....kk...........kkkk
..kkumkk........klBBbk
.kruummYkk..kkkkBbbbckkk
.kummkQruukklBBbybdkiiaak
..kkkruuuumklBBbakkkttkk
...kruuummmkBBbbkk..kk
...kuumsffhukbbkBBkk..kk
..kummfwfkhukllBbbbBkkak
..kummfffkfuklBBbkbbBciak
...kmuffssukBBbbkkdddcctk
....kmurhukBlBbk..kkkktk
.....kmukkwiibk.......k
.....kkkffwckk
.......ksfsk
........kkk
"""
IMPACT = """
.....................kkk
.................kkkkkiak
.......kkkk.kkkkkbBlBciatk
....kkkrruuklBBbybbbdcttk
..kkQYrruumklBBbkdkkkkkkk
.kruukuuummmkbbkaBBlBkiak
kruumkummsfruklBbbbbbciatk
kummkkumffkhuklBBbkddccttk
.kkk.kmufffukBlbbk.kkkkkk
......kmmhukwiick
.......kkkffffsk
..........kkkkk
"""

# Hair stays consistent across outfits, including Retri's gold and Temur's tie.
HAIR = {
    "temur": "936157 514052 282033",
    "seren": "f28a78 c84044 8e243a 5c1630",
    "larvel": "e2b06a a2683a 6e4024 3a2020",
    "rando": "d09a5c a2683a 6e4024 3a2020",
}


def fallen(name, colors, stitch, *, pose=None):
    """Center the pose in the body crop and anchor the near hand on row 27."""
    colors = colors.copy()
    colors.update(zip("rumv", HAIR.get(name, "").split()))
    rows = (pose or POSES[name]).strip().splitlines()
    left = 24 + (32 - max(map(len, rows))) // 2
    top = 32 - len(rows)
    inks = {(x, y): ink for y, row in enumerate(rows) for x, ink in enumerate(row) if ink != "."}
    # The embroidered patch sits on the upper back. Leave the hair, edges
    # and belt intact even when a class has a wide mark.
    if name in ("retri", "temur"):
        for j, row in enumerate(stitch.split("/")):
            for i, ink in enumerate(row):
                point = (12 + i, 4 + j)
                if ink != "." and inks.get(point) in ("l", "B", "b"):
                    inks[point] = ink
    return {(left+x, top+y): "#" + colors[ink] for (x, y), ink in inks.items()}


def companion(sheet, name, job, cloth):
    """Replace only slot 46 after the standing-pose recolor pass."""
    from prepare_party_profiles import MANTLE, costume_colors

    colors = costume_colors(job.title())
    for key in "dbBlyG":
        rgb = tuple(bytes.fromhex(colors[key]))
        if rgb in cloth:
            colors[key] = bytes(cloth[rgb]).hex()
    compact = sheet.get_width() == 32
    x0, y0 = (-24, 19 * 32 - 4) if compact else (6 * 80, 5 * 40)
    # Clear the entire old action cell. Long hair can overhang the compact crop.
    sheet.fill((0, 0, 0, 0), (0, y0 + 4, 32, 32) if compact else (x0, y0, 80, 40))
    for (x, y), code in fallen(name, colors, MANTLE[job.title()][1]).items():
        sheet.set_at((x0+x, y0+y), code)
    return sheet
