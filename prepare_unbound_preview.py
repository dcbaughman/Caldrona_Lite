"""Pixel art source for the 32px Unbound revision. Build with standard-library Tk."""
import tkinter as tk
from pathlib import Path
from math import hypot

PALETTE = dict(zip('kdubBlzcfwshtaoAyGgHri', (
    '161329 282042 54415a 27356b 36579e 638fe0 a0c6fa b0a6a7 '
    'ffcc8c fff3cc f28a56 a64e36 492033 8b4234 bf693c e99a48 '
    'ffbc31 ffe680 de741d 8b3823 86606a e1d4b7').split()))

# Coordinates are local to the head, with a common boot line on row 31.
RETRI = """
....kk..kk...
..kkGykkGykk.
.kGyGGGGyygk.
kyGGwyGyyygkk
.kGygygygHgyk
kygfyhffgshk.
.kfkffskfHfk.
.kfkwffkwshk.
..kfffffshgyk
...kffssHkkk.
....khhk.....
"""
TEMUR = """
....kkkkkk...
..kkurcruuk..
.kurdduudduk.
.kudrruddddk.
.kdrssshuddk.
.khhffuuusdk.
.kfkfffkwsdk.
.kfkwffkwsdk.
..khsrshudk..
..kruuuddkk..
...kuddkk....
....kkk......
"""
# The back of each coat trails the planted rear foot.
COAT = ("""
..kkkkkkkkk.
.kyBBBBByBk.
.kyllBBbgdk.
.kByBbbaBdk.
.kBybbaBbdk.
.kbgbaBbbdk.
.kaGyAaaatk.
.kbyBbBbbyk.
kBykdbbbbgyk
kk..kkddddkk
""","""
.kkkkkkkkkk.
kzBlBBBBbbdk
kBBbllBBbdkk
.kdbbbbBbak.
.kbBBbbbadk.
.kdbbbbadbk.
.kayGAaaatk.
.kbbbdBBbdk.
kbbkdkbbbBbk
kk..kkddddkk
""")

def stamp(x, y, rows):
    for j, row in enumerate(rows.strip().splitlines()):
        for i, color in enumerate(row):
            if color != '.':
                pixels[x+i, y+j] = color

def line(a, b, color, radius=0):
    x,y = a
    dx,dy = b[0]-x,b[1]-y
    n = max(1,abs(dx),abs(dy))
    for i in range(n+1):
        for u in range(-radius,radius+1):
            for v in range(-radius+abs(u),radius-abs(u)+1):
                pixels[x+round(dx*i/n)+u,y+round(dy*i/n)+v] = color

def fist(x,y):
    stamp(x-2,y-2, '''
.kkk.
kAoak
koatk
.katk
..kk.
''')

def sword(hand, vector):
    dx,dy = vector
    size = hypot(dx,dy)
    def p(i,j=0):
        return hand[0]+round((dx*i-dy*j)/size),hand[1]+round((dy*i+dx*j)/size)
    line(p(-3),p(3),'k',1)
    line(p(-3),p(3),'a')
    # Rasterize the bevel perpendicular to the blade.
    for x in range(-18,19):
        for y in range(-18,19):
            along = (x*dx+y*dy)/size
            edge = (y*dx-x*dy)/size
            if 2 <= along <= 17.6 and abs(edge) <= min(2, (18-along)*.54):
                pixels[hand[0]+x,hand[1]+y] = ('k' if abs(edge)>1.25 or along>17.1
                                               else 'w' if edge>.15 else 'z' if edge>-.45 else 'l')
    line(p(2,-3),p(2,3),'k',1)
    line(p(2,-3),p(2,3),'y')
    line(p(2,-1),p(2,1),'G')
    line(p(-3),p(-3),'y')

def arm(shoulder, elbow, hand, tem):
    for w,color in [(2,'k'),(1,'B' if tem else 'i')]:
        line(shoulder,elbow,color,w)
        line(elbow,hand,color,w)
    line((elbow[0],elbow[1]-1),(hand[0],hand[1]-1),'l' if tem else 'w')
    if elbow[0]-hand[0]>=5:
        stamp(hand[0]+2,hand[1]-1,'A\na\nt')
    fist(*hand)

def draw(i, tem):
    pixels.clear()
    guard,low = i==1,i==2
    phase = i-3 if 3<=i<=18 else 0
    bob = int(5<=phase<=11)
    x,y = 40,6+bob
    hand,el,vec = (37,21+int(7<=phase<=12)),(42,22+int(6<=phase<=12)),None
    if guard:
        x,y,hand,el = 39,8,(35,19),(41,22)
    if low:
        x,y,hand,el = 38,11,(35,25),(40,26)
    if i>=19:
        q,j,hand,el,vec = ATTACK[i-19]
        x,y = 40+q,6+j

    if low:
        stamp(30,25,'''
..kkkkk.....kkk
.kwwwck....katk
.kwccck...kkatk
..kAtkk..kckttk
..katkkkwcckttk
.kaattkwccckkk.
.kkkkk.kkkk....
'''.replace('w','B').replace('c','b') if tem else '''
..kkkkk.....kkk
.kwwwck....katk
.kwccck...kkatk
..kAtkk..kckttk
..katkkkwcckttk
.kaattkwccckkk.
.kkkkk.kkkk....
''')
    else:
        for side in (1,-1):
            foot = 40+side*(4+tem)
            knee = (foot-1,27)
            for w,c in [(2,'k'),(1,'B' if tem else 'i')]:
                line((x+side*2,y+17),knee,c,w)
                line(knee,(foot,29),c,w)
            line((knee[0]-1,26),(knee[0]-1,27),'l' if tem else 'w')
            line((knee[0]+1,26),(knee[0]+1,27),'b' if tem else 'c')
            stamp(foot-3,28,'''
..kkkk
..kAak
.koatk
kkkkkk
''' if side>0 else '''
.kkkk.
.kAak.
koatk.
kkkkk.
''')
    far = (x-7,y+12+int(3<=phase<=8))
    if guard: far = (31,17)
    if low: far = (32,24)
    arm((x-3,y+12),(x-5,y+15),far,tem)
    stamp(x-5,y+9,'\n'.join(COAT[tem].strip().splitlines()[:6 if low else 8 if guard else 9]))
    if tem:
        stamp(x+4,y+int(phase in (7,8,9)),'''
.kkk.
krcuk
kdudk
.kyk.
.kduk
.kudk
.kdk.
kdk..
.k...
''')
    stamp(x-6,y,TEMUR if tem else RETRI)
    if not low and not guard:
        stamp(x-3,y+11,'lBBb\nbbld' if tem else 'yBlB\nBgab')
    if not tem and phase in (4,5,6):
        stamp(x+4,y+7,'gk\nHk')
    if tem and phase in (4,5,6):
        stamp(x+6,y+5,'uk\ndk')
    if low or phase==(14 if tem else 13):
        stamp(x-4,y+6,'ffffff\nhkffkh')
    if not low:
        stamp(x-3,y+16,'ayGaatk')
        waist = min(y+17,24)
        stamp(x-4,waist,'''kBbdbbBbdk
kbbkkdbbbdk
kk...kkkkkk''' if tem else '''kyBdbBlBgk
kgkkkdbbgk
kk...kkkkk''')
    if vec:
        sword(hand,vec)
    arm((x+3,y+12),el,hand,tem)
    stamp(x+1,y+10,'''
.kkkkk.
kwwwiik
kwicick
kicukck
kk.k.k.
''' if tem else '''
.kkkk.
kyGGyk
klBbyk
kBbgyk
.kkkk.
''')
    if guard: fist(*far)
    if low:
        stamp(31,25, '.kkk.\nkBlBk\nkbbbk\n.kAtk' if tem else '.kkk.\nkwwwk\nkicck\n.kAtk')
        stamp(38,28,'kBbbkatk\nklBBkatk\nkbbbdkk.\n.kkkk...' if tem else 'kwickatk\nkwickatk\nkiccckk.\n.kkkk...')
    return pixels

# Torso offset, hand, elbow, blade direction. Slot 30 starts extension.
ATTACK = [
(0,0,(35,21),(41,22),(-11,-13)),
(0,0,(36,20),(42,22),(-9,-15)),
(1,1,(38,20),(43,22),(-5,-16)),
(1,1,(40,19),(44,22),(0,-17)),
(2,1,(42,18),(46,21),(5,-16)),
(2,1,(44,18),(47,20),(10,-14)),
(2,1,(45,16),(47,20),(13,-11)),
(2,1,(45,15),(47,20),(14,-10)),
(1,0,(43,16),(46,18),(12,-12)),
(0,0,(38,17),(43,16),(5,-16)),
(-2,1,(33,17),(37,16),(-12,-12)),
(-4,2,(29,21),(34,20),(-17,-2)),
(-4,2,(29,22),(34,21),(-17,1)),
(-4,2,(29,23),(34,21),(-17,3)),
(-4,2,(29,24),(34,22),(-17,4)),
(-4,2,(30,25),(35,23),(-17,4)),
(-3,2,(31,25),(36,24),(-17,4)),
(-3,2,(32,25),(37,24),(-17,4)),
(-2,2,(33,24),(38,24),(-17,4)),
(-2,1,(34,24),(39,24),(-17,2)),
(-1,1,(35,24),(40,24),(-17,0)),
(-1,1,(35,23),(41,24),(-17,-3)),
(0,1,(35,23),(41,23),(-16,-6)),
(0,0,(35,22),(41,23),(-15,-8)),
(0,0,(35,22),(41,22),(-14,-10)),
(0,0,(35,21),(41,22),(-12,-12)),
(0,0,(35,21),(41,22),(-11,-13))]

pixels = {}

if __name__ == "__main__":
    output = Path(__file__).resolve().parent / "assets/battle/unbound-preview/revised"
    output.mkdir(exist_ok=True)
    root = tk.Tk()
    root.withdraw()
    for hero,name in enumerate(("retri","temur")):
        sheet=tk.PhotoImage(width=640,height=240)
        for slot in range(46):
            for (x,y),color in draw(slot,hero).items():
                assert 0<=x<80 and 0<=y<40,(slot,x,y)
                sheet.put("#"+PALETTE[color],(slot%8*80+x,slot//8*40+y))
        sheet.write(str(output / (name+".png")),format="png")
