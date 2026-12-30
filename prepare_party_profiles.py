"""Rebuild the live party atlases. Uses only the standard library and game art sources."""
from math import ceil, floor, hypot
from pathlib import Path
import struct
import zlib

import prepare_player_motion as rig
import prepare_retri_battle as base
from fallen_poses import AIRBORNE, IMPACT, fallen
from classes import OUTFIT_JOBS
from player_motion import BODY_SLOTS, CAST_STYLES, PAD_X, STYLES
from prepare_unbound_preview import ATTACK, line, pixels, stamp

OUT = Path(__file__).resolve().parent / "assets/battle/party-profiles"
# Shadow, body, lit fold, stitch, trim and lining. Hair and eyes use separate inks.
CLOTH = {
    "Unbound": "182060 303878 5058a8 8098d0 f8bb30 ffe888",
    "Seer": "201545 343480 504fa8 9084ed 56dafa d6ffff",
    "Sollers": "211d2e 373342 54495c 887278 bd8250 fcd290",
    "Saint": "573843 906853 d1a780 fff1ca f0a239 fff2a2",
    "Weaver": "2b1a42 513370 8751a6 bd8cdb e5c1fe fff0fa",
    "Riqizaurkeis": "241e2a 403a4b 6e6377 998b97 d28a5b ffd195",
    "Corsair": "101b35 193557 236582 58bdc0 df8c43 ffdf82",
    "Ensifer": "211c40 413775 6466a8 b6ccf4 e8aa48 fff2b4",
    "Warden": "172433 324857 697e88 bfd0ca df802d ffe088",
    "Tidecaller": "102c42 174e65 1e8087 59c1ba 99f0ce e5fff3",
}
# Each job has a shoulder outline, fastening and chest stitch.
MANTLE = {
    "Unbound": (".kkk../klBBbk/klBbbk/kBbkk./.k.k..", "lBb/Bbb"),
    "Seer": ("..kkk./.kyGyk/kBlyBk/kbbBbk/.kkkk.", ".y./yGy/.y."),
    "Sollers": (".kkk../kBlBkk/kbbyBk/.kdbbk/..kkk.", "lby/byb/ybd"),
    "Saint": (".kkkk./kyGGyk/klyylk/kByyBk/.kyyk.", ".y./yGy/.y."),
    "Weaver": ("..kkk./.kyllk/klyyBk/kBblyk/.kbbk.", "..y/.y./y.."),
    "Riqizaurkeis": (".kkkk./kbyybk/kyddyk/kByyBk/.kbbk.", ".y./yby/.y."),
    "Corsair": (".kkk../kGyyyk/kllBbk/kBbbdk/ykkyk.", "kyG/Blb/ybB"),
    "Ensifer": ("...kk./..klGk/.klByk/klBBbk/.kyyk.", ".G./yGy/.y."),
    "Warden": (".kkkk./klGllk/kByBBk/kbbbbk/kyyyyk/.kkkk.", "yyy/yGy/.y."),
    "Tidecaller": ("...kk./.kklyk/kBlyyk/kyybbk/.kBBk.", "y../.yy/bbB"),
}
# Brow and beard enclose the same two-pixel eye as Retri. The tie moves off the neck.
TEMUR = """
.........kkk...
.......kkrumk..
....kkkmmuumk..
...kruiumdmkk..
..kurummmkyk...
..kmummmmkmmk..
..kwffsmmkumk..
..kwffsumkmuk..
..kskkhmukkmk..
..kfdwsfmkkmk..
..kfdfummk.k...
..krhrummk.....
..kurummk......
...kumuk.......
....kkk........
"""
TEMUR_INK = {"m":"282033", "u":"514052", "r":"936157", "h":"8c4438"}
HEAD_KEYS = str.maketrans("dbyGgl", "DEYQJL")
FIXED = {chr(target): base.COLORS[chr(source)] for source, target in HEAD_KEYS.items()}


def temur_face(x, y, blink=False, flick=False):
    stamp(x-7, y, TEMUR.translate(HEAD_KEYS))
    if blink:
        stamp(x-4, y+9, "fff\nkkf")
    if flick:
        stamp(x+5, y+7, "umk\n.mk")


def retri_face(x, y, blink=False, flick=False):
    stamp(x-7, y, base.HEAD.translate(HEAD_KEYS))
    if blink:
        stamp(x-4, y+9, "fff\nkkf")
    if flick:
        stamp(x+3, y+5, "JYk\nJk.")


def patch(x, y, pattern):
    stamp(x, y, pattern.replace("/", "\n"))


def temur_action_face(x, y, blink=False, flick=False):
    # The near sleeve crosses in front of the beard at full extension.
    temur_face(x, y, blink, flick)
    patch(x-5,y+11,"krhuu/kurum/.kumk/..kk.")


def tailor(job, temur, x, y, *, idle=False, low=False, guard=False, phase=0):
    panel, stitch = MANTLE[job]
    if idle:
        # A clasp, loop of thread or wave on the folded front of the tunic.
        patch(x-5, y+13, stitch)
        if job in ("Seer", "Weaver", "Tidecaller", "Corsair"):
            end = int(phase in (4,5,6,7))
            patch(x+4, y+16, "bk/Bbk/lbk/byk/.bk")
            patch(x+5+end, y+21, "yk/k.")
        if job == "Warden":
            patch(x-4,y+17,"lBBBlb/kyGyyk/lbkBlb/bdkbbd")
        if job == "Ensifer":
            patch(x-4,y+17,"lbByB/kyyyk/bBlbb/.kbk.")
        if job == "Corsair":
            patch(x-4,y+17,"Bllky/kyyGb/Blbky")
        if job == "Saint":
            patch(x-4,y+19,"yGyyyb/klybBk")
        if job == "Sollers":
            patch(x-4,y+17,"yata/katk")
        if job == "Riqizaurkeis":
            patch(x-3,y+18,"ykby/kbyk")
        if temur:
            patch(x-6,y+12,"kB./kb./kd.")
            patch(x+2,y+10,".kBkk/klBbk")
            patch(x+2,y+19,"Bbdk/bbdk")
    # Keep the shoulder behind the sword hand when it swings across the face.
    if idle or guard or low:
        px = x+2 if idle else x
        patch(px, y+(12 if guard else 11), panel)
    elif temur or job != "Unbound":
        patch(x+1, y+11, panel)
    if temur:
        patch(x+1,y+11,".lB/BBb")
        if idle or guard:
            patch(x-5,y+11,"krhuu/kurum/.kumk/..kk.")
        elif low:
            patch(x-5,y+11,"krhuu/kurum/.kmk.")
        if idle:
            patch(x-6,y+13,"kB/kb")
            patch(x+3, y+20,"Bb/dk")
    if job == "Sollers" and idle:
        patch(x+4,y+12,"tak/btk/.ak/.tk")
        patch(x-4,y+19,"ktgyk/kabbk")
    if job == "Riqizaurkeis" and idle:
        patch(x+4,y+16,"ykk/dbk/ylk/kdbk/.kyk/..kk")
        patch(x-4,y+19,"byk/ykb")
    if job == "Tidecaller" and idle:
        patch(x+3,y+21,"bbBkk/byylk/kbbk")
    if job == "Unbound" and temur:
        patch(x+2, y+11, "lBBk/lBbk/Bbk.")
    if low:
        patch(x+2, y+16, "yB/bd")


def primary(hero, job, slot, draw_sword=base.sword):
    if slot == 46:
        return fallen(hero.lower(), costume_colors(job), MANTLE[job][1])
    if hero == "Retri" and job == "Unbound":
        return base.pose(slot, draw_sword=draw_sword, cloth=True)
    temur = hero == "Temur"
    face = temur_face if temur else retri_face
    if temur and slot >= 19:
        face = temur_action_face
    base.pose(slot, face, draw_sword=draw_sword, cloth=True)
    idle = slot == 0 or 3 <= slot <= 18
    phase = slot-3 if idle and slot else 0
    if idle:
        x,y = 40,6+int(5 <= phase <= 11)
        if not temur and 1 <= phase <= 7:
            stamp(x+5,y+9,"Hk")
    elif slot == 1:
        x,y = 39,8
    elif slot == 2:
        x,y = 38,11
    else:
        dx,dy,hand,elbow,vector = ATTACK[slot-19]
        x,y = 40+dx,6+dy
    # Preserve any part of the raised hand in front of the epaulette.
    front = {}
    if slot >= 19:
        front = {pt:c for pt,c in pixels.items()
                 if abs(pt[0]-hand[0]) <= 2 and abs(pt[1]-hand[1]) <= 2}
    tailor(job, temur, x,y, idle=idle, low=slot==2, guard=slot==1, phase=phase)
    pixels.update(front)
    return pixels


class WeaponPixels:
    """Small raster target for the existing weapon, bow and spark paths."""
    def point(self, xy, fill):
        pixels[xy] = fill

    def line(self, points, fill, width=1):
        for a,b in zip(points, points[1:]):
            line(a,b,fill,width//2 if width != 2 else 0)
            if width == 2:
                dx,dy = (0,1) if abs(a[0]-b[0]) >= abs(a[1]-b[1]) else (1,0)
                line((a[0]+dx,a[1]+dy),(b[0]+dx,b[1]+dy),fill)

    def polygon(self, points, fill, outline=None):
        ring = list(points) + [points[0]]
        ys = [p[1] for p in points]
        for y in range(min(ys),max(ys)+1):
            cuts = sorted(x0+(x1-x0)*(y-y0)/(y1-y0)
                          for (x0,y0),(x1,y1) in zip(ring,ring[1:])
                          if min(y0,y1) <= y < max(y0,y1))
            for a,b in zip(cuts[::2],cuts[1::2]):
                for x in range(ceil(a),floor(b)+1):
                    pixels[x,y] = fill
        self.line(ring, outline or fill)

    def rectangle(self, bounds, fill, outline):
        x,y,u,v = bounds
        self.polygon([(x,y),(u,y),(u,v),(x,v)],fill,outline)


def equipment(hero, job, style, column, *, layers=None):
    # Grip positions and release points come directly from the combat pose rig.
    cast = style in CAST_STYLES
    if cast:
        pose = (rig.CAST,rig.CAST_HOLD,rig.CAST_RELEASE,rig.CAST_HOLD,rig.CAST)[column]
        vector = {"cast_staff": (-3,-12), "cast_wand": (-8,-3)}.get(style)
    else:
        pose,vector = rig.SWINGS[style][column]
    x,y = 40+pose.head[0], 6+pose.head[1]
    def pad(point):
        return point[0]+PAD_X, point[1]
    elbow,hand = map(pad,pose.lead_arm)
    rear_elbow,rear = map(pad,pose.back_arm)
    if style in rig.TWO_HANDS:
        dx,dy = vector
        scale = rig.TWO_HANDS[style]/hypot(dx,dy)
        rear = round(hand[0]-dx*scale),round(hand[1]-dy*scale)
    temur = hero == "Temur"
    pixels.clear()
    stamp(34,25,base.BOOTS)
    line((x,y+17),(40,26),"b",2)
    base.sleeve((x-2,y+13),rear_elbow,rear,cloth=True)
    stamp(x-6,y+11,base.COAT.translate(base.CLOTH_PANEL))
    (temur_action_face if temur else retri_face)(x,y)
    base.sleeve((x+3,y+13),elbow,hand,cloth=True)
    tailor(job,temur,x,y)
    if layers is not None:
        layers["body"] = pixels.copy()
        layers["grip"] = hand, vector
        pixels.clear()
    draw = WeaponPixels()
    if style == "bow":
        rig.bow(draw, hand, rear, column == 1)
    else:
        tip = rig.weapon(draw, hand, vector, style)
    if layers is not None:
        layers["gear"] = pixels.copy()
        pixels.clear()
    if style in rig.TWO_HANDS or (style == "bow" and column == 1):
        base.glove(*rear)
    base.glove(*hand)
    if cast and column < 3:
        if style == "cast_hand":
            tip = hand[0]-3,hand[1]-1
        rig.glimmer(draw,tip,(1,3,2)[column])
    if layers is not None:
        layers["front"] = pixels.copy()
    # The existing rig uses row 31 as the floor for long weapons.
    return {pt:c for pt,c in pixels.items() if pt[1] <= 31}


def png(path, rows, width):
    def chunk(tag, data):
        return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data))
    header = struct.pack(">IIBBBBB",width,len(rows),8,6,0,0,0)
    packed = zlib.compress(b"".join(b"\0"+r for r in rows),9)
    path.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",header)+chunk(b"IDAT",packed)+chunk(b"IEND",b""))


def costume_colors(job):
    return {**base.COLORS, **FIXED, **TEMUR_INK, **dict(zip("dbBlyG", CLOTH[job].split()))}


def build(folder=OUT):
    folder.mkdir(parents=True,exist_ok=True)
    jobs = ("Unbound", *OUTFIT_JOBS)
    poses = [bytearray(32*len(jobs)*4) for _ in range(64*len(BODY_SLOTS))]
    for hero_i,hero in enumerate(("Retri","Temur")):
        for job_i,job in enumerate(jobs):
            colors = costume_colors(job)
            rows = [bytearray(640*4) for _ in range(640)]
            for slot in range(122):
                if slot < 47:
                    frame = primary(hero,job,slot)
                else:
                    style,col = divmod(slot-47,5)
                    frame = equipment(hero,job,STYLES[style+1],col)
                for (x,y),code in frame.items():
                    assert 0 < x < 79 and 0 <= y <= 31,(hero,job,slot,x,y)
                    rgb = code[1:] if code.startswith("#") else colors[code]
                    at = 4*(slot%8*80+x)
                    rows[slot//8*40+y][at:at+4] = bytes.fromhex(rgb+"ff")
            png(folder/f"{hero.lower()}-{job.lower()}.png",rows,640)
            for index,slot in enumerate(BODY_SLOTS):
                x,y = (slot%8*80+24)*4, slot//8*40+4
                top = (hero_i*len(BODY_SLOTS)+index)*32
                for dy in range(32):
                    poses[top+dy][job_i*128:(job_i+1)*128] = rows[y+dy][x:x+128]
    png(folder/"poses.png", poses, len(jobs)*32)


def build_temur_fall(path=OUT.parents[1] / "mine-polish/temur-fall.png"):
    """Two lead-in frames facing Retri. The resting frame comes from the battle atlas."""
    rows = [bytearray(64*4) for _ in range(32)]
    for index, pose in enumerate((AIRBORNE, IMPACT)):
        frame = fallen("temur", costume_colors("Unbound"), MANTLE["Unbound"][1], pose=pose)
        for (x, y), ink in frame.items():
            left = (32*index + 31 - (x-24))*4
            rows[y-4][left:left+4] = bytes.fromhex(ink[1:] + "ff")
    png(path, rows, 64)


if __name__ == "__main__":
    build()
    build_temur_fall()
