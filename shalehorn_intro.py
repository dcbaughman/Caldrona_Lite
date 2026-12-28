"""Astral Hollow, from the threshold to the second hoof strike.

All drawing coordinates are in cave pixels. The camera, crystal, hooves,
debris and landing shadow share the same ground even during the quakes.
"""
from math import cos, sin, tau
import time
import tkinter as tk

from cave_story import HOLLOW_TEMUR
from cavern import TILE
from field_actors import STEP_BEATS, walk_frame

FIRST, SECOND = 1.32, 3.94
FALL, LAND, END = 4.14, 4.82, 5.94
TAG = "hollow_fx"


def fraction(t, start, end):
    return max(0., min(1., (t - start) / (end - start)))


def ease(t, start, end):
    u = fraction(t, start, end)
    return u*u*(3-2*u)


class ShalehornIntro:
    def __init__(self, app, scale):
        self.app, self.c, self.scale = app, app.canvas, scale
        self.search = (app.cave_story["trail_search"] and app.temur_story == "searching"
                       and not any(p["name"] == "Temur" for p in app.party))
        self.stone = app.stones["ondastela"]
        self.sx = (app.stone_tile[0] + .5) * TILE
        self.sy = (app.stone_tile[1] + 1) * TILE
        self.bx = (app.shalehorn_tile[0] + 1) * TILE
        self.by = (app.shalehorn_tile[1] + 1) * TILE
        self.tx, self.ty = ((v + .5) * TILE for v in HOLLOW_TEMUR)
        self.previous = -1
        self.duration = END if self.search else SECOND + 1.1
        self.frames = {}
        self.camera = None

    def start(self):
        a = self.app
        a.screen = "shalehorn_intro"
        a.keys.clear()
        a.held_direction = None
        a.boss_intro = True
        if self.search:
            a.mine_story.place_hollow_temur()
        # Build the room before we start the clock on the first step.
        self.started = time.monotonic()
        self.update(self.started)
        self.started = time.monotonic()

    def finish(self):
        self.update(self.started + self.duration + .01, skip=True)

    def update(self, now, skip=False):
        a = self.app
        t = min(self.duration, max(0, now - self.started))
        self.c.delete(TAG)
        # Walk out of the doorway. The camera leads the last step so the high
        # point of the stone's orbit clears the top edge.
        walk = 3*fraction(t, 0, .96) + fraction(t, self.duration-.72, self.duration-.38)
        a.x = self.sx
        a.y = self.sy + round((5.5 - walk)*TILE)
        a.walk_frame = walk_frame(int(walk*STEP_BEATS)) if walk % 1 else 0
        a.direction = "up"
        pan = ease(t, 0, 1.22)
        settle = ease(t, self.duration-.8, self.duration)
        shake = 0
        hits = [(FIRST, 3, .48), (SECOND, 6, .74)]
        if self.search:
            hits.append((LAND, 2, .29))
        for at, strength, length in hits:
            if at <= t < at+length:
                shake = strength * (1-(t-at)/length)**2
        dx, dy = round(shake*cos(81*t)), round(shake*sin(103*t))
        a.shalehorn_shake = dx, dy
        cx, cy = a._center_camera(self.sx + 12*pan, self.sy + 64 - 61*pan + 12*settle)
        self.camera = round(cx)+dx, round(cy)+dy
        a._update_world(force=self.previous < 0)
        self.stone.animate(now)
        self.c.itemconfigure(a.interaction_hint, state="hidden")

        if not skip:
            sounds = [(.74, a.mine_story.scrape_sound, .50), (FIRST, a.mine_story.seal_sound, .48),
                      (SECOND, a.collapse_sound_path, .76)]
            if self.search:
                sounds.append((LAND, a.mine_story.scrape_sound, .64))
            for at, sound, gain in sounds:
                if self.previous < at <= t and t-at < .35:
                    a._play_sfx(sound, volume=gain)
        self.previous = t

        self._stomp(t)
        if self.search and t >= SECOND:
            self._fall(t)
        if t == self.duration:
            # Hold the tableau under the dialogue, then cut behind the shutter.
            self.c.delete(TAG)
            a.screen = "game"
            a._meet_shalehorn()

    def _at(self, x, y):
        cx, cy = self.camera
        return (round(x)-cx)*self.scale, (round(y)-cy)*self.scale

    def _dot(self, x, y, ink, w=1, h=1):
        x, y = self._at(x, y)
        self.c.create_rectangle(x, y, x+w*self.scale, y+h*self.scale,
                                fill=ink, outline="", tags=TAG)

    def _line(self, points, ink, width=1):
        coords = [n for point in points for n in self._at(*point)]
        self.c.create_line(*coords, fill=ink, width=width*self.scale, tags=TAG)

    def _stance(self, compression):
        # Plant both feet as the armored shoulders compress on contact.
        if compression == 0:
            return self.app.shalehorn_world_image
        if compression not in self.frames:
            s = self.scale
            pic = tk.PhotoImage(master=self.app.root, width=32*s, height=32*s)
            src = self.app.shalehorn_world_image
            for top, bottom, drop in ((26, 32, 0), (0, 28, compression)):
                pic.tk.call(pic, "copy", src, "-from", 0, top*s, 32*s, bottom*s, "-to", 0, (top+drop)*s)
            self.frames[compression] = pic
        return self.frames[compression]

    def _stomp(self, t):
        a, x, y = self.app, self.bx, self.by
        lift = press = 0
        for at, height in ((FIRST, 6), (SECOND, 11)):
            dt = t-at
            lift += height * (ease(dt, -.44, -.16) - fraction(dt, -.16, 0)**2)
            press += 2 * (ease(dt, -.63, -.48) - ease(dt, -.48, -.3))
            if dt >= 0:
                press += 3 * (1-ease(dt, 0, .27))
            if 0 <= dt < .68:
                self._shock(x, y-2, dt, at == SECOND)
        for row, size in enumerate((11, 15, 16, 14, 10)):
            self._dot(x-size, y-4+row, "#171329", 2*size)
        self._charge(t, x, y-lift+press)
        item = a.shalehorn_world_item
        self.c.coords(item, *self._at(x, y-lift))
        self.c.itemconfigure(item, image=self._stance(round(press)))
        self.c.tag_raise(item)
        power = ease(t, 1.7, 3.4) * (1-ease(t, SECOND, SECOND+.6))
        if power:
            for side in (-1, 1):
                horn = x + side*5
                self._line([(horn, y-9-lift+press), (horn-side, y-6-lift+press)],
                           "#91edff" if power > .45 else "#5a8cc4")
                if power > .7:
                    self._dot(horn-1, y-9-lift+press, "#f1ffff", 2, 2)
                    self._dot(x+side*4, y-11-lift+press, "#44dfff", 1, 1)

    def _charge(self, t, x, y):
        strength = ease(t, FIRST+.07, 2.1) * (1-ease(t, SECOND-.23, SECOND+.06))
        if strength <= 0:
            return
        # Draw a pool of reflected light underneath the beast. Successive
        # sweeps converge on the two tusks, following the moving gem.
        for j in range(3):
            radius = (14+5*j)*strength
            for side in (0, .5):
                arc = []
                for i in range(12):
                    angle = tau*(side + i*.035 + t*.42 + .18*j)
                    arc.append((x+radius*cos(angle), self.by-1+.29*radius*sin(angle)))
                self._line(arc, ("#96faff", "#299be9", "#4757ba")[j])
        sy = self.sy - 54 - round(3*cos(tau*self.stone.frame/24))
        for strand in range(2):
            def point(u):
                sway = sin(u*tau-5*t+strand*3.14)*6*sin(u*3.14)
                return (self.sx + u*(x-self.sx-5+strand*10) + sway,
                        sy + u*(y-8-sy) - (9+strand*6)*sin(u*3.14))
            low, high = ease(t, 3.48, 3.86), ease(t, 1.41, 2.05)
            if high <= low:
                continue
            path = [point(low+(high-low)*i/24) for i in range(25)]
            self._line(path, "#2940a4", 3)
            self._line(path, "#53dafa" if strand else "#488beb")
            for j in range(5):
                u = (t*1.14 + j/5 + strand*.13) % 1
                if low <= u <= high:
                    px, py = point(u)
                    self._dot(px-1, py-1, "#8ffcff", 3, 3)
                    self._dot(px, py, "#ffffff")
                    self._dot(px+4*cos(5*j+t*4), py-4, "#66cdff")

    def _shock(self, x, y, dt, charged):
        u = dt/.68
        radius = (76 if charged else 52)*(1-(1-u)**2)
        for i in range(12):
            angle = tau*i/12
            for step in range(4):
                a = angle + step*.08
                px = x+radius*cos(a)
                if px >= self.sx + 114:  # East wall of the chamber
                    continue
                self._dot(px, y+.38*radius*sin(a),
                          ("#bffaff", "#589ada", "#535695", "#403966")[int(u*4)]
                          if charged else ("#b9abc2", "#716381", "#504761")[int(u*3)], 2)
        self._burst(x, y, dt, 26 if charged else 14)

    def _burst(self, x, y, dt, spread):
        for i in range(21):
            u = dt/(.27+.06*(i%6))
            if 0 <= u < 1:
                px = x + cos(i*2.4)*(6+u*spread)
                py = y + sin(i*2.4)*u*spread*.39 - 4*u*(1-u)*(4+i%8)
                r = 1+int(i%3 == 0 and u < .65)
                self._dot(px, py, "#473350", r, r+1)
                self._dot(px, py, ("#9386a6", "#d1bfae", "#686281")[i%3], r)

    def _fall(self, t):
        a, x, y = self.app, self.tx, self.ty
        ground = y+7
        # Loose stones precede Temur and keep falling around him.
        for i in range(19):
            u = (t-SECOND-.034*i)/(.54+.05*(i%5))
            if 0 < u < 1:
                px = x+((i*23)%43-21)-26*(1-u)
                py = ground-(1-u*u)*(129+i%11)
                self._dot(px, py, "#221d37", 2, 3)
                self._dot(px, py, "#897d98", 2)
        if t < FALL:
            return
        u = fraction(t, FALL, LAND)
        height = 124*(1-u*u)
        # Hold the compressed pose briefly before the short rebound.
        bounce = fraction(t, LAND+.09, LAND+.29)
        height += 3*4*bounce*(1-bounce)
        width = round(3 + 6*u*u)
        for row, dx in enumerate((3, 0, 1, 3)):
            self._dot(x-width+dx, ground-1+row, "#171528", 2*(width-dx)+1)
        px = x - 46*(1-u) + 2*sin(bounce*3.14)
        self.c.coords(a.temur_item, *self._at(px, y-height))
        if t < LAND:
            frame = a.mine_story.temur_drop
        elif t < LAND+.09:
            frame = a.mine_story.temur_impact
        else:
            frame = a.mine_story.fallen_temur
        self.c.itemconfigure(a.temur_item, state="normal", image=frame)
        self.c.tag_raise(a.temur_item)
        if t >= LAND:
            self._burst(x, ground, t-LAND, 22)
            for i in range(22):
                p = (t-LAND-i%5*.012)/.56
                if 0 < p < 1:
                    size = 1 + round((1-p)*(i%3))
                    dx = (-1)**i * (6 + (i*5)%8 + p*(11+i%10))
                    dy = (i*7)%6 - 4 - 4*p*(1-p)*(2+i%8)
                    self._dot(x+dx, ground+dy,
                              ("#bba899", "#9386a6", "#746988", "#4e486b")[min(3, int(p*3)+i%2)], size, size)

