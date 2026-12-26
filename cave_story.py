"""Mining remnants, a trapped entrance, and the warning before Shalehorn."""
import math
import random
import time
import tkinter as tk
from dialogue import DialogueLine
from field_actors import BEATS_PER_TILE, SPRITE_SCALE, walk_frame
from stats import TEMUR, member

ENTRY = (8, 3)
TILE = 16
HOLLOW_TEMUR = (69, 15)
MINER_APPROACH = (10, 13)
INTRO_STOP = (9, 7)
RECRUIT_OPTIONS = ("Travel with Temur", "Continue alone")
ENTRY_SHOULDERS = ((7, 3), (9, 3))
MINER=(48,7)
MINER_NAME = "Theo"
# The wide panel and its carved column share the inspection tile's centerline.
SELVAR_SEAL = (50, 4)
SEALED_STAIR = (52, 4)
MAINTENANCE_ALCOVE = (SELVAR_SEAL, SEALED_STAIR)
SEAL_LIGHT_SECONDS = 1.2
SEAL_RUMBLE_AT = .98
SEAL_SCENE_SECONDS = 1.7
SIGNS={
 'dropped_tools':((7,5),'tools',"A pick and a snapped brace. Whoever left these was in a hurry."),
 'abandoned_cart':((9,28),'cart-loaded',"The cart is still loaded. Deep gouges score the wood, far wider than a pick."),
 'last_lantern':((35,24),'ledger-lamp',"A lantern still burns beside an abandoned shift ledger. The last entry reads: 'Blue seam. Keep clear.'"),
 'blue_ore_cart':((25,5),'cart-ore',"Only ordinary ore remains. Every note about the blue stone has been crossed out."),
 'broken_support':((44,7),'broken-prop',"This support was smashed from below. Something heavy has been digging under the workings."),
}

# Some of them are two tiles wide. {name: which side of its own tile the other one is on}
WIDE = {'abandoned_cart': 1, 'blue_ore_cart': 1, 'broken_support': -1}


def sign_at(tile):
 """The name of whatever was left behind on this tile, or None."""
 return next((key for key, (spot, _, _) in SIGNS.items()
              if tile == spot or key in WIDE and tile == (spot[0] + WIDE[key], spot[1])), None)


def fresh_story():
 return {'entrance_collapsed':False,'miner_warned':False,'inspected':[],
         'den_unsealed':False,'den_cleared':False,'black_stone_attuned':False,
         'white_stone_seen':False,'depths_chests':[],'field_chests':[],'trail_search':False}

def old_story():
 return dict(fresh_story(), entrance_collapsed=True)


def load_world_strip(master, path, scale, width=None):
    atlas = tk.PhotoImage(master=master, file=str(path))
    height = atlas.height()
    width = height if width is None else width
    frames = []
    for left in range(0, atlas.width(), width):
        frame = tk.PhotoImage(master=master, width=width, height=height)
        frame.tk.call(frame, "copy", atlas, "-from", left, 0, left + width, height)
        frames.append(frame.zoom(scale))
    return tuple(frames)


class CaveStory:
 def __init__(self,app,assets,scale):
  self.app = app
  self.scale = scale
  self.scrape_sound = assets / "audio" / "shalehorn-scrape.wav"
  self.seal_sound = assets / "audio" / "selvar-rumble.wav"
  self.heard_scrape = False
  self.shift = 0
  self.started = 0
  self.walk = None
  self.choice = 0
  art = assets / "mine-polish"
  self.images = {
   name: tk.PhotoImage(master=app.root, file=str(art / f"{name}.png")).zoom(scale)
   for name in ("entrance-open", "entrance-blocked", "selvar-inscription-cut", "selvar-closeup")
  }
  self.images.update((name, tk.PhotoImage(master=app.root, file=str(assets / "mine" / f"{name}.png")).zoom(scale))
                     for name in {sign[1] for sign in SIGNS.values()})        # prepare_mine.py's
  self.stair_frames = load_world_strip(app.root, art / "glyph-stair.png", scale)
  self.fracture_frames = load_world_strip(app.root, art / "selvar-fracture.png", scale, width=3*TILE)
  self.stair_frame = 0
  self.fracture_frame = 0
  self.images["miner-down"] = app._load_player("Theo")["down"][0]
  detail = assets / "entrance-detail"
  self.stone = [
   tk.PhotoImage(master=app.root, file=str(detail / f"stone-{side}.png")).zoom(scale)
   for side in ("left", "right")
  ]
  self.shards = [
   tk.PhotoImage(master=app.root, file=str(art / f"shard-{i}.png")).zoom(scale)
   for i in range(3)
  ]
  rng = random.Random(14)
  self.debris = [
   (rng.uniform(.02, .42), rng.uniform(-16, 16), rng.uniform(12, 22), rng.randrange(3))
   for _ in range(13)
  ]
  self.dust = [
   (rng.uniform(.15, .48), rng.uniform(-10, 10), rng.uniform(-25, 25), rng.uniform(2, 6))
   for _ in range(20)
  ]
  c = app.canvas
  self.stone_items = [
   c.create_image(0, 0, image=image, anchor="s", tags="cave_story_prop")
   for image in self.stone
  ]
  self.items = {}
  props = [("entry", self.images["entrance-open"]), ("miner", self.images["miner-down"])]
  props.extend((key, self.images[art]) for key, (_, art, _) in SIGNS.items())
  for name, image in props:
   self.items[name] = c.create_image(0, 0, image=image, anchor="s", tags="cave_story_prop")
  self.stair_item = c.create_image(0, 0, image=self.stair_frames[0], anchor="s",
                                   state="hidden", tags="cave_story_prop")
  self.seal_item = c.create_image(0, 0, image=self.images["selvar-inscription-cut"], anchor="s",
                                  state="hidden", tags="cave_story_prop")
  self.fracture_item = c.create_image(0, 0, image=self.fracture_frames[0], anchor="nw",
                                      state="hidden", tags="cave_story_prop")
  # Close-up of the full inscription, framed above the dialogue box while Retri reads it.
  self.closeup_item = c.create_image(480, 177, image=self.images["selvar-closeup"],
                                     state="hidden", tags="selvar_closeup")

 def is_alcove(self, tile):
  return self.app.cave_story["trail_search"] and tile in MAINTENANCE_ALCOVE

 def blocked(self,tile):
  return tile == MINER or self.is_alcove(tile) or sign_at(tile) is not None

 def standing(self):
  """What the party can pass behind here: canvas items whose foot is where they are anchored."""
  return [self.items[key] for key in SIGNS]

 def render(self):
  a=self.app;c=a.canvas;cx,cy=a._camera();s=self.scale
  if a.cave_story['entrance_collapsed']:a.cavern_map.blocked.add(ENTRY)
  else:a.cavern_map.blocked.discard(ENTRY)
  entrance = 'entrance-blocked' if a.cave_story['entrance_collapsed'] else 'entrance-open'
  c.itemconfigure(self.items['entry'], image=self.images[entrance])
  for item, offset in zip(self.stone_items, (-23, 23)):
   c.coords(item, ((ENTRY[0] + .5) * TILE + offset - cx) * s,
            (ENTRY[1] * TILE + 10 - cy) * s)
   c.itemconfigure(item, state="hidden" if a.outdoors else "normal")
  for key,tile in [('entry',ENTRY),('miner',MINER)]+[(key,value[0]) for key,value in SIGNS.items()]:
   baseline = tile[1] * 16 + (12 if key == "entry" else 16)
   c.coords(self.items[key], ((tile[0] + .5 + WIDE.get(key, 0) / 2) * 16 - cx) * s, (baseline - cy) * s)
   c.itemconfigure(self.items[key],state='hidden' if a.outdoors else 'normal')
  shown = "normal" if a.cave_story["trail_search"] and not a.outdoors else "hidden"
  x, y = SEALED_STAIR
  c.coords(self.stair_item, ((x + .5) * TILE - cx) * s, ((y + 1) * TILE - cy) * s)
  c.itemconfigure(self.stair_item, state=shown)
  x, y = SELVAR_SEAL
  c.coords(self.seal_item, ((x + .5) * TILE - cx) * s, ((y + 1) * TILE - cy) * s)
  c.itemconfigure(self.seal_item, state=shown)
  c.coords(self.fracture_item, ((x - 1.5) * TILE - cx) * s, ((y - 1) * TILE - cy) * s)
  c.itemconfigure(self.fracture_item, state=shown)
  if not a.dialogue.active:
   self.hide_closeup()
  c.tag_raise('cave_story_prop');c.tag_raise('world_party');c.tag_raise('hud')
  c.tag_raise('selvar_closeup');c.tag_raise('dialogue')

 def animate_stair(self, now):
  a = self.app
  if a.outdoors or a.in_chamber or not a.cave_story["trail_search"]:
   return
  frame = int(now * 3) % len(self.stair_frames)
  if frame != self.stair_frame:
   self.stair_frame = frame
   a.canvas.itemconfigure(self.stair_item, image=self.stair_frames[frame])

 def show_closeup(self):
  c = self.app.canvas
  c.itemconfigure(self.closeup_item, state="normal")
  c.tag_raise("selvar_closeup")
  c.tag_raise("dialogue")

 def hide_closeup(self):
  self.app.canvas.itemconfigure(self.closeup_item, state="hidden")

 def warning(self):
  a=self.app;a.cave_story['miner_warned']=True;a.keys.clear();a.held_direction=None
  if a.boss_cleared:
   lines=[DialogueLine(MINER_NAME,"The shaking has stopped. You drove it off! There's an old survey opening beyond the blue seam. It should lead outside.")]
  elif a.cave_story["trail_search"]:
   lines = [DialogueLine(MINER_NAME, "I heard boots on the old stair. Then that purple glyph lit up and sealed the arch."),
            DialogueLine(MINER_NAME, "Hear that scraping? Shalehorn's still guarding the blue seam. The shrine will see you right if you're going through.")]
  else:
   lines=[DialogueLine(MINER_NAME,"Don't go through that door unprepared. We uncovered a blue rock, and Shalehorn came straight for it."),
          DialogueLine(MINER_NAME,"It guards that stone. Anyone who gets near it is attacked. Its digging and charges are tearing the cave apart."),
          DialogueLine('Retri',"The entrance collapsed behind me. Is there another way out?"),
          DialogueLine(MINER_NAME,"An old survey opening lies beyond its chamber. We couldn't get past Shalehorn to reach it. Use the shrine to save and prepare." )]
  a.dialogue.show(lines)

 def maybe_warn(self):
  a=self.app
  if (not a.outdoors and not a.in_chamber and not a.cave_story["trail_search"]
      and not a.cave_story['miner_warned'] and a.x/16>=45 and a.y/16<=10):
   self.warning();return True
  return False

 def interact(self):
  a=self.app
  if a.outdoors:return False
  tile = a._facing_tile()
  if tile==MINER:self.warning();return True
  if tile==ENTRY:
   a.dialogue.show([DialogueLine('Retri',"The entrance is buried. I can't shift these rocks alone. There has to be another way out.")]);return True
  if self.is_alcove(tile) and tile == SEALED_STAIR:
   a.dialogue.show([DialogueLine("Retri", "I can see the stairs through the light. The glyph must have sealed them after Temur went up.", thought=True)])
   return True
  if self.is_alcove(tile):
   if "corrupted_seal" in a.cave_story["inspected"]:
    self.read_seal()
   else:
    self.begin_seal_pulse()
   return True
  key = sign_at(tile)
  if key is None:return False
  if key not in a.cave_story['inspected']:a.cave_story['inspected'].append(key)
  a.dialogue.show([DialogueLine('Retri',SIGNS[key][2],thought=True)])
  return True

 def begin_seal_pulse(self):
  a = self.app
  a.screen = "seal_pulse"
  a.keys.clear()
  a.held_direction = None
  a.walk_frame = 0
  a._place_player(a.world_camera)
  self.pulse_started = time.monotonic()
  self.pulse_sounded = False

 def update_seal_pulse(self, now):
  a = self.app
  elapsed = max(0, now - self.pulse_started)
  if elapsed >= SEAL_RUMBLE_AT and not self.pulse_sounded:
   self.pulse_sounded = True
   a._play_sfx(self.seal_sound, volume=.50)
  progress = min(1, elapsed / SEAL_LIGHT_SECONDS)
  frame = int(progress * (len(self.fracture_frames) - 1))
  if elapsed >= SEAL_SCENE_SECONDS:
   frame = 0
  if frame != self.fracture_frame:
   self.fracture_frame = frame
   a.canvas.itemconfigure(self.fracture_item, image=self.fracture_frames[frame])
  if elapsed >= SEAL_SCENE_SECONDS:
   a.screen = "game"
   a.cave_story["inspected"].append("corrupted_seal")
   self.read_seal()

 def read_seal(self):
  self.app.dialogue.show(
   [
    DialogueLine("Retri", "I think it says, ‘May the spirit of the mountain sleep.’", thought=True),
    DialogueLine("Retri", "Fresh cuts cross the old carving. There's a charcoal smear beside the stair. Temur must have copied the seal.", thought=True),
   ],
   on_complete=self.hide_closeup,
  )
  self.show_closeup()

 def play_scrape(self):
  if not self.heard_scrape:
   self.heard_scrape = True
   self.app._play_sfx(self.scrape_sound, volume=.58)

 def open_at_entrance(self):
  a = self.app
  line = ("Temur went in this way. He can't have gone far." if a.cave_story["trail_search"]
          else "The calls came from inside. I'll see if anyone's still here.")
  a.dialogue.show([DialogueLine("Retri", line, thought=True)], on_complete=self.walk_inside)

 def prepare_larvel(self):
  a = self.app
  self.larvel_frames = a._load_player("Larvel")
  faces = {direction: frames[0] for direction, frames in self.larvel_frames.items()}
  self.larvel_item = a.canvas.create_image(
   0, 0, image=faces["left"], state="hidden", tags="world_party"
  )
  a.dialogue_actors["larvel"] = (self.larvel_item, INTRO_STOP, faces)

 def walk_inside(self):
  self._start_walk(
   "retri", (ENTRY[0], ENTRY[1] + 1),
   (
    ((8, 5), "down", .27),
    ((8, 6), "down", .27),
    ((8, 6), "left", .40),
    ((8, 6), "right", .40),
    ((8, 7), "down", .30),
   ),
   self.start_collapse,
  )

 def _start_walk(self, actor, start, beats, complete, now=None):
  a = self.app
  a.screen = "cave_walk"
  a.held_direction = None
  self.started = time.monotonic() if now is None else now
  self.walk = (actor, start, beats, complete)
  self.update_walk(self.started)

 def update_walk(self, now):
  actor, start, beats, complete = self.walk
  elapsed = max(0, now - self.started)
  traveled = 0
  for target, direction, duration in beats:
   distance = math.dist(start, target)
   if elapsed < duration:
    progress = elapsed / duration
    x = start[0] + (target[0] - start[0]) * progress
    y = start[1] + (target[1] - start[1]) * progress
    beat = int((traveled + progress * distance) * BEATS_PER_TILE)
    stride = walk_frame(beat) if distance else 0
    self._place_walker(actor, x, y, direction, stride)
    return
   elapsed -= duration
   traveled = traveled + distance if distance else 0
   start = target
  self._place_walker(actor, *target, direction, 0)
  self.walk = None
  complete(now)

 def _place_walker(self, actor, tile_x, tile_y, direction, stride):
  a = self.app
  x, y = (tile_x + .5) * TILE, (tile_y + .5) * TILE
  if actor == "retri":
   a.x, a.y = x, y
   a.direction = direction
   a.walk_frame = stride
   a._update_world()
   return
  cx, cy = a._camera()
  item, _, faces = a.dialogue_actors[actor]
  a.canvas.coords(item, (x - cx) * self.scale, (y - cy) * self.scale)
  frames = self.larvel_frames if actor == "larvel" else a.world_frames["Temur"]
  image = frames[direction][stride] if stride else faces[direction]
  a.canvas.itemconfigure(item, image=image, state="normal")
  a._stack_actors()

 def start_collapse(self, now=None):
  a = self.app
  a.screen = "entrance_collapse"
  a.held_direction = None
  a.direction = "up"
  self.started = time.monotonic() if now is None else now
  self.shift = 0
  a._play_sfx(a.collapse_sound_path)

 def meet_after_collapse(self, now):
  searching = self.app.cave_story["trail_search"]
  self._start_walk(
   "larvel" if searching else "temur", MINER_APPROACH,
   (((10, 7), "up", 1.12), (INTRO_STOP, "left", .24)),
   self._larvel_arrives if searching else self._temur_arrives, now,
  )

 def _larvel_arrives(self, now):
  a = self.app
  a.screen = "game"
  a.direction = "right"
  a._update_world()
  a.dialogue.show([
   DialogueLine("Larvel", "You hurt? I heard the roof come down. Larvel. I work this seam."),
   DialogueLine("Retri", "I'm fine. Did you see someone carrying folded papers?"),
   DialogueLine("Larvel", "Aye. Took the lower workings. I'll check the side drift for the rest of my crew."),
   DialogueLine("Retri", "Thanks. I'll find Temur."),
  ], on_complete=lambda: self._walk_away("larvel", INTRO_STOP, self._larvel_leaves))

 def _larvel_leaves(self, now):
  self.app.canvas.itemconfigure(self.larvel_item, state="hidden")
  self._finish_opening()

 def _temur_arrives(self, now):
  a = self.app
  a.temur_tile = INTRO_STOP
  item, _, faces = a.dialogue_actors["temur"]
  a.dialogue_actors["temur"] = (item, INTRO_STOP, faces)
  a.direction = "right"
  self.offer_temur(after_collapse=True)

 def place_hollow_temur(self):
  a = self.app
  a.temur_tile = HOLLOW_TEMUR
  item, _, faces = a.dialogue_actors["temur"]
  a.dialogue_actors["temur"] = (item, HOLLOW_TEMUR, faces)
  a.canvas.itemconfigure(item, image=faces["right"])

 def rescue_temur(self):
  """Only the trail opening leaves Retri searching after the boss."""
  a = self.app
  if not (a.in_chamber and not a.outdoors and a.boss_cleared
          and a.cave_story["trail_search"] and a.temur_story == "searching"):
   return False
  self.place_hollow_temur()
  a.keys.clear()
  a.held_direction = None
  a.direction = "up"
  a._update_world()
  # Flat on the ground with his head toward Retri: beard, spilled ponytail, a corner of paper in the fist.
  palette = dict(zip("BCGHLYbfhklnorstw", (
   "5058a8 e0d8bc ffe888 514052 936157 f8bb30 303878 f8c088 282033 "
   "181420 8098d0 b0b8d8 984828 602830 c86838 8c4438 fff8dc").split()))
  sprite = tk.PhotoImage(master=a.root, width=36, height=16)
  rows = (
   "..............kkkkkk........", "............kkHLHHLLkk......", "..kkkk.kkkkkHhHHHHLLHhk.....",
   ".kYwCCkbkBlkHLfsffsHLHHk....", "kookCnbBYBBkLHffkffHHLHkk...", "kkrnkbbBYBBkHLffkfffHHkkkk..",
   "kYwwCkbBGBBkLtffffffHhYLHhk.", "kookCnbbYBBkLtffffffHhYHLHhk", "kkrnkkbbYBbkHLffkfffHhkhHhhk",
   ".kkkkkkkkbbkLHffkffHhhk.khhk", ".....kwwwfskkHHfsfsHhhk..kk.", ".....kCCwookkkhhHHhhkk......",
   "......kkkkk...kkkkkk........")
  for y,row in enumerate(rows,2):
   for x,ink in enumerate(row):
    if ink != ".":
     sprite.put("#"+palette[ink], (x,y))
  self.fallen_temur = sprite.zoom(SPRITE_SCALE)
  a.canvas.itemconfigure(a.temur_item, image=self.fallen_temur, state="normal")
  a.canvas.itemconfigure(a.cave_objective, text="Help Temur")
  a.dialogue.show([
   DialogueLine("Retri", "Temur!"),
   DialogueLine("", "Temur lies still in the shale. A corner of folded paper sticks out of his fist."),
  ], on_complete=self._approach_temur)
  return True

 def _approach_temur(self):
  a = self.app
  a.temur_story = "offering"
  start = a._world_tile()
  # Older cleared saves can return from the north, across the stone.
  beats = []
  if start[1] <= 14:
   row = start[1]
   if row == 14 and start[0] < 70:
    row = 13
    beats.append(((start[0], row), "up", .15))
   if start[0] != 71:
    beats.append(((71, row), "right" if start[0] < 71 else "left", .18))
   beats.append(((71, 15), "down", .15*(15-row)))
   beats.append(((70, 15), "left", .18))
  else:
   if start[0] != 70:
    beats.append(((70, start[1]), "left" if start[0] > 70 else "right", .2))
   if start[1] > 15:
    beats.append(((70, 15), "up", .18*(start[1]-15)))
  beats.append(((70, 15), "left", .12))
  self._start_walk("retri", start, tuple(beats), self._brush_off)

 def _brush_off(self, now):
  a = self.app
  self.started = now
  a.screen = "temur_rescue"
  self.update_rescue(now)

 def update_rescue(self, now):
  a = self.app
  c = a.canvas
  t = now - self.started
  c.delete("rescue_dust")
  if t < .96:
   # Two short reaches, with a scatter of grit on each stroke.
   reach = abs(math.sin(min(t, .86) * math.pi / .43))
   cx, cy = a._camera()
   shoulder_x = (a.x-cx-round(7*reach))*self.scale
   shoulder_y = (a.y-cy+round(2*reach))*self.scale
   c.coords(a.player_item, shoulder_x, shoulder_y)
   x = ((HOLLOW_TEMUR[0]+.5)*TILE-cx)*self.scale
   y = ((HOLLOW_TEMUR[1]+.5)*TILE-cy)*self.scale
   if reach > .3:
    # The far arm comes out past the chest, in the sleeve and glove of whatever Retri is wearing.
    worn = (a._field_costume(a.party[0]) or a.player_frames)["left"][0]
    # The two people are one map tile apart, but clothing pixels use the actor scale.
    zoom = SPRITE_SCALE
    sleeve, glove = ("#%02x%02x%02x" % worn.get(8*zoom, row*zoom) for row in (14, 17))
    chest = shoulder_x - 4*zoom
    hand = chest - round(1+5*reach)*zoom
    for left, right, top, bottom, ink in (
     (hand+zoom, chest, -1, 3, "#181420"),
     (hand, hand+3*zoom, 0, 3, "#181420"),
     (hand+3*zoom, chest, 0, 2, sleeve),
     (hand+zoom, min(chest, hand+3*zoom), 0, 2, glove)):
     c.create_rectangle(left, shoulder_y+top*zoom, right, shoulder_y+bottom*zoom,
                        fill=ink, outline="", tags="rescue_dust")
   for at in (.15, .58):
    for i in range(8):
     u = (t-at-i*.012)/.32
     if 0 <= u < 1:
      px = x + round(1 - (5+i)*u + i%3)*self.scale
      py = y + round(2 - (6+i%4)*4*u*(1-u))*self.scale
      size = self.scale * (2 if i%3 == 1 and u < .4 else 1)
      c.create_rectangle(px, py, px+size, py+size, outline="",
                         fill=("#d1b99a","#a28c79","#efdbb7")[i%3], tags="rescue_dust")
   return
  self.place_hollow_temur()
  a.screen = "game"
  a._update_world()
  a.dialogue.show([
   DialogueLine("Retri", "Easy. Hold on to my arm."),
   DialogueLine("Temur", "...Did I get dust on the rubbing?"),
   DialogueLine("Retri", "It's fine. You got the whole mountain on you, though."),
   DialogueLine("Temur", "I got as far as the blue stone. Then the floor came up under me."),
   DialogueLine("Retri", "You said you'd be quick."),
   DialogueLine("Temur", "I was. Getting back took a little longer."),
   DialogueLine("Temur", "I can walk. Room for one more?"),
  ], on_complete=self.open_choice)

 def offer_temur(self, after_collapse=False):
  a = self.app
  a.screen = "game"
  a.temur_story = "offering"
  a._update_world()
  if a.cave_story["trail_search"] and a.boss_cleared:
   a.dialogue.show([DialogueLine("Temur", "Papers packed. Ready to head out together?")],
                   on_complete=self.open_choice)
   return
  if after_collapse:
   lines = [
    DialogueLine("Temur", "Are you hurt? I heard the roof come down."),
    DialogueLine("Retri", "I'm fine. The way back is buried. Did you call for help?"),
    DialogueLine("Temur", "No. I was looking for the miners too. There may be another way out past the workings."),
   ]
  elif a.boss_cleared:
   lines = [
    DialogueLine("Temur", "The miner says you drove Shalehorn off. Mind if I come with you?"),
   ]
  else:
   lines = [
    DialogueLine("Temur", "I felt the cave-in. Are you looking for the miners too?"),
    DialogueLine("Retri", "Yes. And another way outside."),
   ]
  lines.append(DialogueLine("Temur", "I'm Temur. Want to travel together?"))
  a.dialogue.show(lines, on_complete=self.open_choice)

 def open_choice(self):
  self.app.screen = "temur_choice"
  self.choice = 0
  self.draw_choice()

 def draw_choice(self):
  self.app.dialogue.draw_choice(RECRUIT_OPTIONS, self.choice)

 def navigate_choice(self, direction):
  if direction in ("up", "down"):
   choice = 0 if direction == "up" else 1
   if choice != self.choice:
    self.choice = choice
    self.draw_choice()

 def click_choice(self, x, y):
  if 300 <= x <= 660 and 411 <= y < 495:
   self.choice = min(1, int((y - 411) // 42))
   self.confirm_choice()

 def confirm_choice(self):
  a = self.app
  a.dialogue.clear()
  a.screen = "game"
  rescue = a.cave_story["trail_search"] and a.boss_cleared
  if rescue and self.choice != 0:
   a.temur_story = "waiting"
   a._update_world()
   a.dialogue.show([
    DialogueLine("Retri", "Catch your breath. I'll go on ahead."),
    DialogueLine("Temur", "I'll be here by the blue stone if you need me."),
   ], on_complete=self._finish_opening)
   return
  if self.choice == 0:
   a.temur_story = "joined"
   a.stage.join("Temur", a.temur_tile, "right" if a.temur_tile[0] < a._world_tile()[0] else "left",
                lambda: a._recruit(member("Temur", TEMUR)))
   a.dialogue.show([
    DialogueLine("Retri", "Together this time. Let's take a look at that blue stone." if rescue
                 else "I'm Retri. Let's find a way out."),
    DialogueLine("", "Temur joined the party!"),
   ], on_complete=self._finish_opening)
  else:
   a.dialogue.show([
    DialogueLine("Retri", "Thanks, but I'll go on alone."),
    DialogueLine("Temur", "Fair enough. If you make it to Sunrest, look for me there."),
   ], on_complete=self.temur_departs)

 def temur_departs(self):
  a = self.app
  a.temur_story = "departing"
  self._walk_away("temur", a.temur_tile, self._temur_leaves)

 def _walk_away(self, actor, start, on_complete):
  beats = []
  if start != (10, 7):
   beats.append(((10, 7), "right", .24))
  # Continue down the corridor until the sprite is outside the current frame.
  _, cy = self.app._camera()
  exit_y = max(13, math.ceil((cy + 180 + TILE / 2) / TILE))
  beats.append(((10, exit_y), "down", (exit_y - 7) * .20))
  self._start_walk(actor, start, tuple(beats), on_complete)

 def _temur_leaves(self, now):
  a = self.app
  a.temur_story = "declined"
  a.canvas.itemconfigure(a.temur_item, state="hidden")
  self._finish_opening()

 def _finish_opening(self):
  a = self.app
  a.screen = "game"
  a.opening_intro_active = False
  a.held_direction = None
  a.next_step_at = time.monotonic() + .15

 def update(self,now):
  a=self.app;c=a.canvas;s=self.scale;t=max(0,now-self.started)
  c.delete('entrance_debris')
  impact = max(0, t - .14)
  strength = max(0, 1 - impact / 1.15)
  shake = round(math.sin(impact * 86) * 6 * strength) if impact else 0
  for tag in ("world", "cave_story_prop", "temur", "chest"):
   c.move(tag, shake - self.shift, 0)
  self.shift = shake
  a._place_player(a._camera())
  jump = min(1, max(0, (t - .23) / .5))
  c.move("player", shake, -math.sin(jump * math.pi) * 11 * s)
  cx, cy = a._camera()
  x = ((ENTRY[0] + .5) * 16 - cx) * s + shake
  ground = ((ENTRY[1] + .75) * 16 - cy) * s
  for start, offset, drift, radius in self.dust:
   age = (t - start) / 1.25
   if 0 <= age < 1:
    px = x + (offset + drift * age) * s
    py = ground - (2 + 9 * age) * s
    spread = radius * (1 + age) * s
    c.create_oval(px-spread, py-spread*.45, px+spread, py+spread*.45,
                  fill="#746a81" if age < .55 else "#544c64", outline="",
                  stipple="gray25" if age < .5 else "gray12", tags="entrance_debris")
  for start, offset, height, variant in self.debris:
   flight = (t - start) / .42
   if 0 <= flight <= 1:
    px = x + offset * s
    py = ground - (height + 7) * (1 - flight * flight) * s
    c.create_image(px, py, image=self.shards[variant], tags="entrance_debris")
  c.tag_raise("player")
  if t>=.7 and not a.cave_story['entrance_collapsed']:
   a.cave_story['entrance_collapsed']=True;a.cavern_map.blocked.add(ENTRY)
   c.itemconfigure(self.items['entry'],image=self.images['entrance-blocked'])
  if t >= 1.7:
   c.delete("entrance_debris")
   self.shift = 0
   a._update_world(force=True)
   self.meet_after_collapse(now)
