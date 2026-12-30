"""The playable trail errand before Retri enters the excavation."""
import math
import time
import tkinter as tk

from consumables import item_gain_text
from dialogue import DialogueLine
from field_actors import BEATS_PER_TILE, TILE_PIXELS, STEP_SECONDS, Stride, stack, walk_frame
from grassland import ENTRANCE, GrasslandInstance
from party_walk import DIRECTIONS, facing
from trail_lantern import frame_paths, load_manifest, timeline_for

# The mountain's foot across the top of the trail (prepare_opening_trail.py draws it). Its face stands on
# all of row 3 but the mouth's own tile, and its two shoulders come forward over row 4 at either end.
SHOULDERS = (range(22, 27), range(38, 42))
UNDER_FACE = frozenset({(x, ENTRANCE[1] + 1) for x in range(22, 42) if x != ENTRANCE[0]}
                       | {(x, ENTRANCE[1] + 2) for side in SHOULDERS for x in side})


class OpeningTrail:
    LAMPS = ((33, 9), (33, 3))
    BRANTO = (31, 11)
    TEMUR = (32, 6)
    TILE = TILE_PIXELS
    STEP = STEP_SECONDS
    LAMP_ZOOM = 2         # 16x16 lantern art shown at 32px, nearest-neighbor
    LAMP_FOOT = 21        # canvas pixels below the lamp point where the old post ended

    def __init__(self, app, assets, music, rumble):
        self.app, self.assets, self.music, self.rumble = app, assets, music, rumble
        self.canvas = c = app.canvas
        app.screen = "opening_trail"
        app.root.title("Caldrona Lite · Mountain Trail")
        app.keys.clear()
        c.delete("all")
        self.map = GrasslandInstance()
        self.position, self.direction = (32, 11), "left"
        self.next_step = 0
        self.stride = None
        self.pressed = False                # the button, pressed between two tiles: answered on the next
        self.lit = set()
        self.branto_near = True
        self.branto_gifted = False
        self.turnback_held = False
        app.supplies = {}
        self.temur = self.TEMUR
        self.met = False
        self.depart_at = None
        self.rumble_at = None
        self.finished = False
        self.music_gain = 0.0
        self.rubble = []
        self.shake = 0

        # The meadow and the trail down from the mine, the whole screen of it (prepare_meadow.py).
        self.ground = tk.PhotoImage(master=c, file=str(assets / "opening-trail" / "ground.png")).zoom(3)
        c.create_image(0, 0, image=self.ground, anchor="nw")
        # The mountain's foot across the top of the trail, and the dig's timbered mouth in it
        # (prepare_opening_trail.py). The face shakes as one piece in the rumble.
        art = assets / "opening-trail"
        self.cliff_image = tk.PhotoImage(master=c, file=str(art / "cliff.png")).zoom(3)
        self.portal_image = tk.PhotoImage(master=c, file=str(art / "portal-front.png")).zoom(3)
        shale = tk.PhotoImage(master=c, file=str(art / "shale.png"))
        self.shale_images = [self.crop(shale, i * 6, 6).zoom(3) for i in range(5)]
        left, top = self.point((22, 2))
        self.mouth = c.create_image(left - 24 - 6, top - 24, image=self.cliff_image, anchor="nw")
        cave_x, cave_y = self.point(ENTRANCE)
        self.portal_front = None

        self.load_lanterns(assets / "trail-lanterns")
        self.lamp_glow = {}
        for point in self.LAMPS:
            x, y = self.point(point)
            z = self.LAMP_ZOOM
            self.lamp_glow[point] = c.create_image(x-16*z, y+self.LAMP_FOOT-16*z-8*z, anchor="nw", state="hidden")

        self.hero_frames = app._load_player()
        self.temur_frames = app._load_player("Temur")
        self.branto_frames = app._load_player("Branto")
        app.dialogue.register_portrait("Branto", assets / "portraits" / "cast" / "branto.png")
        self.branto_item = c.create_image(*self.point(self.BRANTO), image=self.branto_frames["right"][0])
        self.temur_item = c.create_image(*self.point(self.temur), image=self.temur_frames["down"][0])
        self.hero_item = c.create_image(*self.point(self.position), image=self.hero_frames["left"][0])
        self.lamp_item, self.lamp_shown, self.lamp_lit_at = {}, {}, {}
        for point in self.LAMPS:
            x, y = self.point(point)
            self.lamp_item[point] = c.create_image(x, y+self.LAMP_FOOT, anchor="s", image=self.lamp_unlit)
        # The mouth's front timbers again, and the dark inside it, over the people: Temur walks in under
        # the lintel and fades into the dark.
        self.portal_front = c.create_image(cave_x, cave_y - 24, image=self.portal_image, anchor="n")
        c.create_rectangle(14,12,405,48,fill="#201a25",outline="#78624b")
        self.objective = c.create_text(25,30,anchor="w",text="Light the trail lamps  0/2",
                                       fill="#f3d994",font=app._font(18,True))
        self.prompt = c.create_text(26,516,anchor="w",fill="#fff0d6",font=app._font(16))
        self.startle = c.create_text(0,0,text="!",fill="#fff1ad",font=app._font(23,True),state="hidden")
        app._play_music(music)
        self.dialogue([
            DialogueLine("Branto", "Retri, got those bearings for the mill in Windehus?"),
            DialogueLine("Retri", "Aye. I can feel every one of them."),
            DialogueLine("Branto", "And see to their road lamps while you're there. They've been dark for weeks."),
            DialogueLine("Retri", "Lamps I can carry."),
            DialogueLine("Branto", "Here, take the oil. Ena's still up on the ridge. Light the cave lamp last."),
            DialogueLine("Retri", "Keep an eye out for her green light. She'll flash it twice when she sees ours."),
        ])

    def load_lanterns(self, folder):
        """Load Decorum's lantern frames; the zoom is nearest-neighbor so pixels stay crisp."""
        manifest = load_manifest(folder)
        unlit, light_sprites, light_glows, loop_sprites, loop_glows = frame_paths(manifest)
        load = lambda path: tk.PhotoImage(master=self.canvas, file=str(folder / path)).zoom(self.LAMP_ZOOM)
        self.lamp_unlit = load(unlit)
        self.lamp_frames = {
            "light": [(load(s), load(g)) for s, g in zip(light_sprites, light_glows)],
            "lit": [(load(s), load(g)) for s, g in zip(loop_sprites, loop_glows)]}
        self.lamp_timelines = [timeline_for(manifest, i) for i in range(len(self.LAMPS))]

    def animate_lamps(self, now):
        """Show each lamp's current frame; only touches the canvas when the frame changes."""
        c = self.canvas
        for index, point in enumerate(self.LAMPS):
            lit_at = self.lamp_lit_at.get(point)
            key = ("unlit", 0) if lit_at is None else \
                self.lamp_timelines[index].frame((now-lit_at)*1000)
            if self.lamp_shown.get(point) == key:
                continue
            self.lamp_shown[point] = key
            if key[0] == "unlit":
                continue
            sprite, glow = self.lamp_frames[key[0]][key[1]]
            c.itemconfigure(self.lamp_item[point], image=sprite)
            c.itemconfigure(self.lamp_glow[point], image=glow, state="normal")

    @staticmethod
    def crop(atlas, left, width):
        image = tk.PhotoImage(master=atlas.tk, width=width, height=atlas.height())
        image.tk.call(image, "copy", atlas, "-from", left, 0, left + width, atlas.height(), "-to", 0, 0)
        return image

    def walkable(self, tile):
        """The trail's ground: everything but the mountain's foot, the lamps and the people."""
        x, y = tile
        if tile in UNDER_FACE:
            return False
        return (23 <= x <= 41 and 3 <= y <= 12 and tile in self.map.floor
                and tile not in (*self.LAMPS, self.BRANTO, self.temur))

    def point(self, position):
        x, y = position
        return (x-22)*self.TILE+24,(y-2)*self.TILE+24

    def draw_hero(self):
        point = self.point(self.position)
        frame = 0
        if self.stride:
            frame = self.stride.frame
            point = self.stride.between(0, point, self.TILE, self.canvas.scale_units / 12)
        self.canvas.coords(self.hero_item, *point)
        self.canvas.itemconfigure(self.hero_item, image=self.hero_frames[self.direction][frame])
        stack(self.canvas, (self.hero_item, self.temur_item, self.branto_item))

    def stop_hero(self):
        """Put him on the tile he is walking to. True if somebody there has something to say."""
        if not self.stride:
            return False
        self.stride = None
        self.draw_hero()
        return self.arrive()

    def dialogue(self, lines, complete=None):
        self.app.keys.clear()
        self.app.dialogue.show(lines,on_complete=complete)

    def interact(self, now):
        if self.stride:
            self.pressed = True
            return
        if self.app.dialogue.active:
            self.app.dialogue.advance()
            return
        if self.rumble_at is not None or self.depart_at is not None:
            return
        dx,dy = DIRECTIONS[self.direction]
        target = (self.position[0]+dx,self.position[1]+dy)
        if self.finished and target == ENTRANCE:
            self.app._start_cavern(from_trail=True)
            return
        if target == self.BRANTO:
            self.talk_to_branto()
            self.app.dialogue.player_initiated = True
            return
        if target not in self.LAMPS or target in self.lit:
            return
        if target == self.LAMPS[-1] and (self.LAMPS[0] not in self.lit or self.temur is not None):
            return
        self.lit.add(target)
        self.lamp_lit_at[target] = now
        self.animate_lamps(now)
        self.canvas.itemconfigure(self.objective,text=f"Light the trail lamps  {len(self.lit)}/2")
        self.app._play_sfx(self.assets / "audio" / "trail-lamp.wav", volume=.42)
        if target == self.LAMPS[-1]:
            self.rumble_at = now
            self.app._pending_music = self.app._music_ramp = None
            self.music_gain = self.app._music_gain

    def update(self, direction, now):
        self.animate_lamps(now)
        if direction != "down":
            self.turnback_held = False
        if self.app.dialogue.active:
            return
        c = self.canvas
        if self.rumble_at is not None:
            self.update_rumble(now-self.rumble_at)
            return
        if self.depart_at is not None:
            elapsed = now-self.depart_at
            if elapsed >= .88:
                c.itemconfigure(self.temur_item,state="hidden")
                self.temur = self.depart_at = None
            else:
                x,y = self.point(self.TEMUR)
                c.coords(self.temur_item,x,y-elapsed*218)
                beat = int(elapsed * 218 * BEATS_PER_TILE / self.TILE)
                c.itemconfigure(self.temur_item, image=self.temur_frames["up"][walk_frame(beat)])
                c.tag_raise(self.portal_front)
            return
        first_beat, started = 0, now
        if self.stride:
            step = self.stride
            step.advance(now)
            if now < self.next_step and step.progress < 1:
                self.draw_hero()
                return
            first_beat, started = step.next_beat, step.next_start(now)
            pressed, self.pressed = self.pressed, False
            if self.stop_hero():
                return
            if pressed:
                self.interact(now)
                return
        if direction not in DIRECTIONS or now < self.next_step:
            return
        dx,dy = DIRECTIONS[direction]
        x,y = self.position[0]+dx,self.position[1]+dy
        self.next_step = now+self.STEP
        self.direction = direction
        can_walk = self.walkable((x, y))
        if can_walk and (y >= 6 or self.temur is None):
            self.stride = Stride(started, first_beat, (self.point(self.position),))
            self.next_step = started+self.STEP
            self.position = (x,y)
            self.stride.advance(now)
            c.itemconfigure(self.prompt,text="")
            self.draw_hero()
            return
        self.draw_hero()
        if y == 13 and abs(x-self.BRANTO[0]) <= 2 and not self.turnback_held:
            self.turnback_held = True
            self.face_branto()
            line = ("Temur went into the cave. I'll stay here in case Ena comes down."
                    if self.finished else
                    "Hold on, Retri. Ena's still up there. She'll be looking for those lamps when the light goes.")
            self.dialogue([DialogueLine("Branto", line)])
            return
        self.arrive()

    def arrive(self):
        """Whatever this tile sets off, once he stands on it, or what he could do from here."""
        if self.LAMPS[0] in self.lit and not self.met and self.position[1] <= 7:
            self.meet_temur()
            return True
        near = sum(abs(a-b) for a,b in zip(self.position,self.BRANTO)) == 1
        approached = near and not self.branto_near
        self.branto_near = near
        if approached and not self.branto_gifted:
            self.talk_to_branto()
            return True
        dx,dy = DIRECTIONS[self.direction]
        target = (self.position[0]+dx,self.position[1]+dy)
        if target == ENTRANCE and self.finished:
            hint = "Enter cave · Enter / Cross"
        elif target == self.BRANTO:
            hint = "Talk to Branto · Enter / Cross"
        elif target in self.LAMPS and target not in self.lit:
            hint = "Light lamp · Enter / Cross"
        else:
            hint = ""
        self.canvas.itemconfigure(self.prompt,text=hint)
        return False

    def face_branto(self):
        turn = facing(self.BRANTO,self.position,"right")
        self.canvas.itemconfigure(self.branto_item,image=self.branto_frames[turn][0])

    def talk_to_branto(self):
        self.face_branto()
        if self.branto_gifted:
            line = ("Mind the loose shale by the cave mouth."
                    if self.finished else "Take your time on the ridge. The shale's loose underfoot.")
            self.dialogue([DialogueLine("Branto", line)])
            return
        self.branto_gifted = True
        self.app.supplies["Remedy"] = self.app.supplies.get("Remedy", 0) + 1
        self.dialogue([
            DialogueLine("Branto", "Take care up there, lad. Here, take my spare Remedy. I always carry one on shift."),
            DialogueLine("", item_gain_text("Remedy")),
        ])

    def meet_temur(self):
        self.met = True
        direction = facing(self.TEMUR,self.position,"down")
        self.canvas.itemconfigure(self.temur_item,image=self.temur_frames[direction][0])
        self.dialogue([
            DialogueLine("Retri", "Temur? You'll get charcoal all over your good shirt again."),
            DialogueLine("Temur", "The miners sent a copy of the prayer. It's a line shorter than Father's."),
            DialogueLine("Retri", "So you're going in there to check their spelling?"),
            DialogueLine("Temur", "Just one rubbing. I'll be quick."),
            DialogueLine("Retri", "I'll light the last lamp. You'll see it on your way out."),
        ], lambda: setattr(self,"depart_at",time.monotonic()))

    def update_rumble(self, elapsed):
        a,c = self.app,self.canvas
        if elapsed >= .25 and not self.rubble:
            a._play_sfx(self.rumble,volume=.58)
            self.rubble = [c.create_image(0, 0, image=image, state="hidden") for image in self.shale_images]
        c.itemconfigure(self.prompt,text="")
        gain = .37 + .63*max(0,1-elapsed/.25, min(1,(elapsed-1.25)/.55))
        a._set_music_gain(self.music_gain*gain)
        x,y = self.point(ENTRANCE)
        px,py = self.point(self.position)
        c.coords(self.startle,px,py-64)
        c.itemconfigure(self.startle,state="normal" if .25 <= elapsed < .68 else "hidden")
        shake = round(math.sin(elapsed*51)*2) if .46 <= elapsed < 1.6 else 0
        c.move(self.mouth,shake-self.shake,0)
        c.move(self.portal_front,shake-self.shake,0)
        self.shake = shake
        for i,item in enumerate(self.rubble):
            age = max(0,elapsed-.54-i*.075)
            dy = min(72+i%2*9, age**2*190)   # down past the lintel to the mouth's floor
            px = x-17+i*8 + min(8,age*4)*(i-2)
            c.coords(item,px+3,y-13+dy)
            c.itemconfigure(item,state="normal" if age else "hidden")
        if elapsed >= 1.82:
            c.move(self.mouth,-self.shake,0)
            c.move(self.portal_front,-self.shake,0)
            self.rumble_at=None
            self.finished=True
            self.dialogue([DialogueLine("Retri", "Temur! Can you hear me?"),
                           DialogueLine("Retri", "He'll never see the lamp from in there.",thought=True)],
                          lambda: c.itemconfigure(self.objective,text="Go into the cave after Temur"))
