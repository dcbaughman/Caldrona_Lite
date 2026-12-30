"""Title-screen previews for battle animations."""
from dataclasses import replace
from math import ceil, pi, sin
from pathlib import Path
import tkinter as tk
from types import SimpleNamespace

from ability_fx import ABILITY_CUES
from arrow_fx import TAG as BOW_SHOT_TAG, draw_shot
from battle import (BattleModel, BattleScene, DEN_MOTHER, DRAIN_TOAD, DREG_LOOKOUT, DROWNED_COLOSSUS, EMBER_WYVERN, EMBERWRAITH, ENEMIES, ENEMY_ROSTER,
                    PALLBEARER, SILK_SARCOPHAGUS, SPIDERLING, SUMPMAW, _center_y_on_ground)
from crescendo_textures import sumpmaw_holo_lighting
from brood_fx import BROOD_DURATION, BroodSilk, brood_shade
import dreg_lash
from enemy_motion import load_enemy_sprite, load_garnet_frames
import frog_motion
from classes import OUTFIT_JOBS
from equipment import item_for
from crescendo import LOADOUTS, MAX_CHARGE, UNLOCKS
from ember_wyvern_fx import PHASE_NAMES as WYVERN_PHASE_NAMES, TRANSITION_SECONDS, EmberWyvernArt
from enemy_motion import (MOTIONS as ENEMY_MOTIONS, enemy_pose_frame, idle_duration, idle_offset,
                          load_brood_shades, load_enemy_frames, lunge_offset)
from enemy_skill_fx import ENEMY_SKILL_CUES, draw_preview as draw_enemy_skill_preview
from quarry_floor import QuarryFloor
from player_motion import MOTIONS, PlayerMotionArt, STYLES, WEAPON_CHOICES, sword_slot
from shalehorn_fx import ShalehornEffects
from stats import RETRI, TEMUR, member
from statuses import StatusBook


class QuarryPreview:
    """Build preview frames from the unmodified battle backdrop and sprites."""

    BOSS = (270, 190)
    PARTY = ((738, 255), (774, 189))
    FPS = QuarryFloor.FPS

    def __init__(self, master, assets: Path):
        self.master = master
        self.backdrop = tk.PhotoImage(master=master, file=str(assets / "crystal-glow-0.png"))
        self.boss = tk.PhotoImage(master=master, file=str(assets / "shalehorn.png")).zoom(2)
        art = PlayerMotionArt(master, assets.parent)
        self.party = tuple(art.profile(0, name) for name in ("Retri", "Temur"))
        ground = self.BOSS[1] + self.boss.height() // 2 - 5
        self.floor = QuarryFloor(self.backdrop, (self.BOSS[0], ground))
        self.frames = {}

    @staticmethod
    def _copy(target, art, x, y, visible=None):
        target.tk.call(target, "copy", art, "-from", 0, 0, art.width(),
                       art.height() if visible is None else visible, "-to",
                       round(x - art.width() / 2), round(y - art.height() / 2))

    def frame(self, move, index):
        key = (move, index)
        if key in self.frames:
            return self.frames[key]
        t = index / self.FPS
        image = tk.PhotoImage(master=self.master, width=self.floor.width, height=self.floor.height)
        x, y = self.BOSS
        if move == "burrow":
            step = min(8, int(max(0, (t - .24) / .72) * 8))
            x += sin(t * 45) * 3
            y += self.boss.height() * step / 8
        else:
            step = 0
            if t < .3:
                y -= sin(t / .3 * pi) * 22
        self.floor.paint(image, move, index)
        if step < 8:
            self._copy(image, self.boss, x, y, round(self.boss.height() * (8 - step) / 8))
        for (px, py), art in zip(self.PARTY, self.party):
            y_shift = self.floor.actor_shift(px, py + art.height() // 2, t) if move == "tremor" else 0
            self._copy(image, art, px, py + y_shift)
        self.frames[key] = image
        return image



class FramePlayer:
    FPS = 30
    LOOP_HOLD = 24

    def _begin_playback(self, now, frame=0, paused=False):
        self.started = now - frame / self.FPS
        self.paused = paused
        self.rendered = None
        self._draw(frame)

    def replay(self, now):
        self._begin_playback(now)

    def step(self, amount):
        self.paused = True
        self._draw(max(0, min(self.last_frame, self.rendered + amount)))

    def update(self, now):
        if not self.paused:
            time_frame = int(max(0, now - self.started) * self.FPS)
            self._draw(min(self.last_frame, time_frame % (self.last_frame + self.LOOP_HOLD)))


class EnemyMoveLab(FramePlayer):
    MOVES = (EMBERWRAITH, SILK_SARCOPHAGUS,
             *(foe for foe in ENEMY_ROSTER if foe not in (EMBERWRAITH, SILK_SARCOPHAGUS)))
    LOOP_HOLD = 1
    TAG = "enemy_move_lab"
    GROUND = 381
    BROOD_PREVIEW_AT = 1.2
    WYVERN_RISE_AT = 1.55
    WYVERN_HEAT_AT = 4.10
    WYVERN_DURATION = 7.20
    SUMPMAW_DURATION = 5.20
    PALLBEARER_DURATION = 7.40
    COLOSSUS_DURATION = 7.80
    LAB_MOB_SKILLS = {
        "cinder-scarab.png": ("solar_carapace", "rending_horn"),
        "votive.png": ("buried_flame", "wick_lash"),
        "gravehand.png": ("knuckle_crush", "seal_grip"),
        "sepulcher-hound.png": ("tomb_fang", "gilded_pounce"),
        "chime-wraith.png": ("sunken_toll", "cold_echo"),
        "kiln-drowned.png": ("amphora_slam", "silt_surge"),
        "sluice-eel.png": ("quay_lash", "lamp_lure"),
        "watch-husk.png": ("boat_hook_thrust", "undertow_sweep"),
        "dreg-rustler.png": ("trip_rope",),
        "blind-mason.png": ("true_up", "stone_dust"),
        "unlit-bearer.png": ("cold_lamp", "crook"),
        "hushed-chorister.png": ("hush", "rivers_part"),
        "spate-hound.png": ("break_over", "snowmelt"),
        "dreg-burr.png": ("trip_rope",),
    }
    PALLBEARER_TIMELINE = (
        (0.0, 1.0, "stone_slam", 0),
        (1.0, 2.1, "ash_censer", 0),
        (2.1, 3.2, "solar_seal", 1),
        (3.2, 4.7, "buried_sun", 2),
        (4.7, 5.9, "twin_crush", 1),
        (5.9, 7.4, "choir_hush", 1),
    )
    COLOSSUS_TIMELINE = (
        (0.0, 1.1, "gauntlet_slam", 0),
        (1.1, 2.4, "colossus_toll", 0),
        (2.4, 3.8, "censer_deluge", 0),
        (3.8, 5.2, "red_windup", 1),
        (5.2, 7.8, "red_surge", 2),
    )

    def __init__(self, canvas, assets):
        self.canvas = canvas
        self.assets = assets / "battle"
        self.index = 0
        self.images = {}
        self.brood_shades = None
        self.brood_silk = BroodSilk(canvas)
        self.wyvern_art = None
        self.sumpmaw_specials = None
        self.sumpmaw_holo_cache = {}
        self.pallbearer_specials = None
        self.colossus_specials = None
        self.enemy_fx_textures = {}
        self.dummy_hero = None

    @property
    def foe(self):
        return self.MOVES[self.index]

    @property
    def last_frame(self):
        if self.foe is DEN_MOTHER:
            return ceil((self.BROOD_PREVIEW_AT + BROOD_DURATION + .65) * self.FPS) - 1
        if self.foe is EMBER_WYVERN:
            return ceil(self.WYVERN_DURATION * self.FPS) - 1
        if self.foe is SUMPMAW:
            return ceil(self.SUMPMAW_DURATION * self.FPS) - 1
        if self.foe is PALLBEARER:
            return ceil(self.PALLBEARER_DURATION * self.FPS) - 1
        if self.foe is DROWNED_COLOSSUS:
            return ceil(self.COLOSSUS_DURATION * self.FPS) - 1
        if self.foe is DRAIN_TOAD:
            return ceil((idle_duration(self.foe) + 2*(frog_motion.DURATION+.4)) * self.FPS) - 1
        if self.foe.sprite in self.LAB_MOB_SKILLS:
            skills = self.LAB_MOB_SKILLS[self.foe.sprite]
            total = idle_duration(self.foe) + sum(ENEMY_SKILL_CUES[k].duration_ms / 1000 + 0.25 for k in skills)
            return ceil(total * self.FPS) - 1
        if ENEMY_MOTIONS[self.foe.sprite].action_poses:
            return ceil((idle_duration(self.foe) + .85) * self.FPS) - 1
        return ceil(idle_duration(self.foe) * self.FPS) - 1

    def mount(self, now, font, ink, muted):
        c, foe = self.canvas, self.foe
        c.delete(self.TAG)
        c.delete("lab_enemy_fx")
        self.brood_silk.clear()
        c.create_text(480, 114, text=foe.name.upper(), fill=ink, font=font(28, True), tags=self.TAG)
        c.create_rectangle(222, 148, 738, 406, fill="#202b3c", outline="#65748b", width=2, tags=self.TAG)
        if foe is EMBER_WYVERN:
            self.wyvern_floor = c.create_rectangle(223, self.GROUND, 737, 405, fill="#3c2529",
                                                   outline="", state="hidden", tags=self.TAG)
        c.create_line(270, self.GROUND, 690, self.GROUND, fill="#526177", width=2, tags=self.TAG)
        self.has_skill_demo = foe.sprite in self.LAB_MOB_SKILLS or foe in (PALLBEARER, DROWNED_COLOSSUS)
        if self.has_skill_demo and self.dummy_hero is None and (self.assets / "retri.png").exists():
            self.dummy_hero = tk.PhotoImage(master=c, file=str(self.assets / "retri.png")).zoom(2)
        if self.has_skill_demo and self.dummy_hero is not None:
            c.create_image(650, self.GROUND - self.dummy_hero.height() // 2, image=self.dummy_hero, tags=self.TAG)
        if foe.sprite not in self.images:
            preview_foe = replace(foe, sprite_scale=(3, 2)) if foe is EMBER_WYVERN else foe
            frames = load_enemy_frames(c, self.assets, preview_foe)
            sprite = frames[0]
            zoom = max(1, min(3, 190 // sprite.height(), 310 // sprite.width()))
            self.images[foe.sprite] = tuple(frame.zoom(zoom) for frame in frames) if zoom > 1 else frames, zoom
        self.frames, self.zoom = self.images[foe.sprite]
        sprite = self.frames[0]
        if foe is EMBER_WYVERN:
            if self.wyvern_art is None:
                self.wyvern_art = EmberWyvernArt(c, self.assets, sprite, scale=(3, 2))
            sprite = self.wyvern_art.pose(1)
        self.base_y = _center_y_on_ground(sprite, self.GROUND - foe.sprite_lift * self.zoom)
        self.sprite_item = c.create_image(480, self.base_y, image=sprite, tags=self.TAG)
        if foe is DREG_LOOKOUT:
            if not hasattr(self, "toad_frames"):
                self.garnet_frames = tuple(f.zoom(self.zoom) for f in load_garnet_frames(c, self.assets, DRAIN_TOAD))
                self.toad_frames = tuple(f.zoom(self.zoom) for f in load_enemy_frames(c, self.assets, DRAIN_TOAD))
            self.toad_y = _center_y_on_ground(self.toad_frames[0], self.GROUND)
            self.toad_item = c.create_image(550, self.toad_y, image=self.toad_frames[0], tags=self.TAG)
        if foe is DEN_MOTHER:
            if self.brood_shades is None:
                self.brood_shades = load_brood_shades(c, self.assets, foe)
                self.spiderling = load_enemy_frames(c, self.assets, SPIDERLING)[0]
            self.broodlings = [(c.create_image(*point, image=self.spiderling, tags=self.TAG), self.spiderling, point)
                               for point in ((339, 350), (630, 350))]
        self.frame_item = c.create_text(480, 448, fill=muted, font=font(17), tags=self.TAG)
        self.move_label = c.create_text(480, 425, text=f"{ENEMY_MOTIONS[foe.sprite].label}  ·  {self.index+1}/{len(self.MOVES)}",
                                        fill=ink, font=font(19), tags=self.TAG)
        self._begin_playback(now)

    def _draw(self, frame):
        if frame == self.rendered:
            return
        elapsed = frame / self.FPS
        dx, dy = idle_offset(self.foe, elapsed)
        self.canvas.itemconfigure(self.frame_item, text=f"Frame {frame+1:02d} / {self.last_frame+1:02d}")
        self.rendered = frame
        if self.foe is EMBER_WYVERN:
            self._draw_wyvern(elapsed, dx * self.zoom, dy * self.zoom)
            return
        if self.foe is SUMPMAW:
            self._draw_sumpmaw(elapsed, dx * self.zoom, dy * self.zoom)
            return
        if self.foe is PALLBEARER:
            self._draw_pallbearer(elapsed, dx * self.zoom, dy * self.zoom)
            return
        if self.foe is DROWNED_COLOSSUS:
            self._draw_colossus(elapsed, dx * self.zoom, dy * self.zoom)
            return
        age = elapsed - idle_duration(self.foe)
        strike = age if age >= 0 and ENEMY_MOTIONS[self.foe.sprite].action_poses else None
        if self.foe is DRAIN_TOAD:
            spit = age >= frog_motion.DURATION+.4
            if spit:
                strike -= frog_motion.DURATION+.4
            if strike is not None:
                dx, dy = frog_motion.travel(strike)
        elif strike is not None:
            dx, dy = lunge_offset(strike), 0
        x, y = 480 + dx * self.zoom, self.base_y + dy * self.zoom
        if self.foe is DRAIN_TOAD:
            x -= 110
            frog_motion.draw(self.canvas, self.TAG, strike if strike is not None else -1,
                             (x, y), (644, self.base_y-22), spit=spit, zoom=self.zoom)
            name = "Foul Spit" if spit else "Tongue Lash" if age >= 0 else "Breathing"
            self.canvas.itemconfigure(self.move_label, text=f"{name}  ·  {self.index+1}/{len(self.MOVES)}")
        if self.foe is DREG_LOOKOUT:
            x -= 118
            tx, ty = dreg_lash.hop(age)
            toad = (550 + tx * self.zoom, self.toad_y + ty * self.zoom)
            self.canvas.coords(self.toad_item, *toad)
            pose = dreg_lash.toad_pose(age) if age >= 0 else enemy_pose_frame(DRAIN_TOAD, elapsed)
            self.canvas.itemconfigure(self.toad_item, image=(self.garnet_frames if age >= dreg_lash.CRACK else self.toad_frames)[pose])
            dreg_lash.draw(self.canvas, self.TAG, age, (x, y), toad, self.zoom)
        self.canvas.coords(self.sprite_item, x, y)
        index = enemy_pose_frame(self.foe, elapsed, action_elapsed=strike)
        if self.foe is DRAIN_TOAD and spit:
            index = frog_motion.VENOM.get(index, index)
        sprite = self.frames[index]
        if self.foe is DEN_MOTHER:
            age = elapsed - self.BROOD_PREVIEW_AT
            shade = brood_shade(age)
            if shade:
                sprite = self.brood_shades[shade - 1][index]
            mouth = (x + sprite.width() * .06, y + sprite.height() * .18)
            self.brood_silk.draw(age, self.sprite_item, mouth, self.broodlings)
        self.canvas.itemconfigure(self.sprite_item, image=sprite)
        self.canvas.delete("lab_enemy_fx")
        if self.foe.sprite in self.LAB_MOB_SKILLS:
            self._draw_mob_skill(elapsed, x, y)

    def _draw_mob_skill(self, elapsed, x, y):
        c = self.canvas
        foe_x = 390 + (x - 480)
        c.coords(self.sprite_item, foe_x, y)
        age = elapsed - idle_duration(self.foe)
        if age < 0:
            self.canvas.itemconfigure(self.move_label, text=f"{ENEMY_MOTIONS[self.foe.sprite].label}  ·  {self.index+1}/{len(self.MOVES)}")
            return
        cursor = age
        for fx_id in self.LAB_MOB_SKILLS[self.foe.sprite]:
            cue = ENEMY_SKILL_CUES[fx_id]
            span = cue.duration_ms / 1000 + 0.25
            if cursor < span:
                draw_enemy_skill_preview(c, self.TAG, fx_id, min(cue.duration_ms, cursor * 1000),
                                         (foe_x, y), ((650, self.GROUND - 28),), self.enemy_fx_textures)
                self.canvas.itemconfigure(self.move_label, text=f"Skill · {cue.name}  ·  {self.index+1}/{len(self.MOVES)}")
                return
            cursor -= span

    def _draw_wyvern(self, elapsed, dx, dy):
        if elapsed >= self.WYVERN_HEAT_AT:
            stage, age = 3, elapsed - self.WYVERN_HEAT_AT
        elif elapsed >= self.WYVERN_RISE_AT:
            stage, age = 2, elapsed - self.WYVERN_RISE_AT
        else:
            stage, age = 1, 0
        c = self.canvas
        tag = self.TAG, "lab_wyvern_fx"
        c.delete("lab_wyvern_fx")
        c.itemconfigure(self.wyvern_floor, state="normal" if stage == 3 and age >= .36 else "hidden")
        sprite = self.wyvern_art.pose(stage, age)
        x = 480 + dx
        c.itemconfigure(self.sprite_item, image=sprite)
        c.coords(self.sprite_item, x, self.GROUND - sprite.height() // 2 + dy)
        if stage == 1 or (stage == 2 and age < .24):
            self.wyvern_art.rubble(480, self.GROUND, tag)
        if stage > 1 and age < TRANSITION_SECONDS[stage]:
            self.wyvern_art.transition_effect(stage, age, x, self.GROUND, tag)
        c.itemconfigure(self.move_label, text=f"{WYVERN_PHASE_NAMES[stage-1]}  ·  {self.index+1}/{len(self.MOVES)}")

    def _draw_sumpmaw(self, elapsed, dx, dy):
        c = self.canvas
        c.delete("lab_sumpmaw_holo")
        if self.sumpmaw_specials is None:
            swollen = load_enemy_sprite(c, self.assets, replace(SUMPMAW, sprite="sumpmaw-swollen.png"))
            call = load_enemy_sprite(c, self.assets, replace(SUMPMAW, sprite="sumpmaw-call.png"))
            if self.zoom > 1:
                swollen = swollen.zoom(self.zoom)
                call = call.zoom(self.zoom)
            self.sumpmaw_specials = (swollen, call)
        swollen, call = self.sumpmaw_specials
        if elapsed < 1.5:
            label = "Breath & Blink"
            sprite = self.frames[enemy_pose_frame(SUMPMAW, elapsed)]
        elif elapsed < 3.0:
            label = "Swell · Granina Spots"
            sprite = swollen
        else:
            label = "Red Call · Holo Ultimate"
            sprite = call
            h_frame = int(elapsed * 12) % 4
            holo = sumpmaw_holo_lighting(c, self.sumpmaw_holo_cache, h_frame, 514, 256, 257, 154)
            c.create_image(480, 277, image=holo, tags=(self.TAG, "lab_sumpmaw_holo"))
            c.tag_lower("lab_sumpmaw_holo", self.sprite_item)
        c.itemconfigure(self.sprite_item, image=sprite)
        c.coords(self.sprite_item, 480 + dx, self.base_y + dy)
        c.itemconfigure(self.move_label, text=f"{label}  ·  {self.index+1}/{len(self.MOVES)}")

    def _draw_pallbearer(self, elapsed, dx, dy):
        c = self.canvas
        c.delete("lab_enemy_fx")
        if self.pallbearer_specials is None:
            opened = load_enemy_sprite(c, self.assets, replace(PALLBEARER, sprite="pallbearer-open.png"))
            flare = load_enemy_sprite(c, self.assets, replace(PALLBEARER, sprite="pallbearer-flare.png"))
            if self.zoom > 1:
                opened = opened.zoom(self.zoom)
                flare = flare.zoom(self.zoom)
            self.pallbearer_specials = (opened, flare)
        opened, flare = self.pallbearer_specials
        px, py = 395 + dx, self.base_y + dy
        fx_id, mode = "stone_slam", 0
        fx_t = 0.0
        for start, end, key, st in self.PALLBEARER_TIMELINE:
            if start <= elapsed < end:
                fx_id, mode, fx_t = key, st, (elapsed - start) * 1000
                break
        if mode == 0:
            sprite = self.frames[enemy_pose_frame(PALLBEARER, elapsed)]
        elif mode == 1:
            sprite = opened
        else:
            sprite = flare if int(elapsed * 10) % 2 == 0 else opened
        c.itemconfigure(self.sprite_item, image=sprite)
        c.coords(self.sprite_item, px, py)
        cue = draw_enemy_skill_preview(c, self.TAG, fx_id, fx_t, (px, py),
                                       ((650, self.GROUND - 28), (622, self.GROUND - 60)), self.enemy_fx_textures)
        label = f"Skill · {cue.name}" if cue else "Sealed"
        c.itemconfigure(self.move_label, text=f"{label}  ·  {self.index+1}/{len(self.MOVES)}")

    def _draw_colossus(self, elapsed, dx, dy):
        c = self.canvas
        c.delete("lab_enemy_fx")
        if self.colossus_specials is None:
            red = load_enemy_sprite(c, self.assets, replace(DROWNED_COLOSSUS, sprite="drowned-colossus-red.png"))
            flare = load_enemy_sprite(c, self.assets, replace(DROWNED_COLOSSUS, sprite="drowned-colossus-flare.png"))
            if self.zoom > 1:
                red = red.zoom(self.zoom)
                flare = flare.zoom(self.zoom)
            self.colossus_specials = (red, flare)
        red, flare = self.colossus_specials
        px, py = 385 + dx, self.base_y + dy
        fx_id, mode, fx_t = "gauntlet_slam", 0, 0.0
        for start, end, key, st in self.COLOSSUS_TIMELINE:
            if start <= elapsed < end:
                fx_id, mode, fx_t = key, st, (elapsed - start) * 1000
                break
        if mode == 0:
            sprite = self.frames[enemy_pose_frame(DROWNED_COLOSSUS, elapsed)]
        elif mode == 1:
            sprite = red
        else:
            sprite = flare if int(elapsed * 8) % 2 == 0 else red
        c.itemconfigure(self.sprite_item, image=sprite)
        c.coords(self.sprite_item, px, py)
        cue = draw_enemy_skill_preview(c, self.TAG, fx_id, fx_t, (px, py),
                                       ((650, self.GROUND - 28), (622, self.GROUND - 60)), self.enemy_fx_textures)
        label = f"Skill · {cue.name}" if cue else "Cyan Tide"
        c.itemconfigure(self.move_label, text=f"{label}  ·  {self.index+1}/{len(self.MOVES)}")


class AnimationLab(FramePlayer):
    """Replay the current animation and its optional floor preview in the same viewport."""

    MOVES = ("burrow", "tremor", "headbutt", "charge", "eruption")
    TAG = "animation_lab"
    ORIGINAL = "animation_lab_original"
    TOP = 130
    FPS = QuarryPreview.FPS
    LOOP_HOLD = 20

    def __init__(self, canvas, assets):
        self.canvas = canvas
        self.preview = QuarryPreview(canvas, assets)
        self.legacy = ShalehornEffects(canvas, legacy_floor=True)
        self.live = ShalehornEffects(canvas)
        self.index = 0
        self.original = False

    @property
    def move(self):
        return self.MOVES[self.index]

    @property
    def has_preview(self):
        return self.move in ("burrow", "tremor", "charge")

    @property
    def last_frame(self):
        return ceil(self.legacy.DURATIONS[self.move] * self.preview.FPS)

    def mount(self, now, font, ink, muted, frame=0, paused=False):
        c, art = self.canvas, self.preview
        c.delete(self.TAG)
        self.legacy.clear()
        self.live.clear()
        tag = (self.TAG, self.ORIGINAL)
        backdrop = c.create_image(0, 0, image=art.backdrop, anchor="nw", tags=tag)
        boss = c.create_image(*art.BOSS, image=art.boss, tags=tag)
        party = [c.create_image(*point, image=image, tags=tag) for point, image in zip(art.PARTY, art.party)]
        self.scene = SimpleNamespace(
            TAG=self.ORIGINAL, model=SimpleNamespace(enemies=(SimpleNamespace(sprite="shalehorn"),),
                                                     statuses=StatusBook(), buried=self.move == "burrow",
                                                     defender=0),
            enemies={"shalehorn": art.boss}, enemy_items=[boss], backdrop_item=backdrop,
            enemy_positions=(art.BOSS,), party_items=party, _party_position=art.PARTY.__getitem__,
            glow_frames=(art.backdrop,), glow_index=0, party_sprites=art.party,
        )
        self.field = c.create_image(0, self.TOP, anchor="nw", tags=self.TAG)
        self.title = c.create_text(480, 109, fill=ink, font=font(22, True), tags=self.TAG)
        self.counter = c.create_text(480, 467, fill=muted, font=font(17), tags=self.TAG)
        self._begin_playback(now, frame, paused)

    def _draw(self, frame):
        if frame == self.rendered:
            return
        c = self.canvas
        use_preview = self.move in ("burrow", "tremor") and not self.original
        play_attack = self.move == "headbutt" or (self.move == "charge" and not self.original)
        effects = self.live if play_attack else self.legacy
        label = "Floor effect" if use_preview else "New motion" if play_attack else "Original"
        c.itemconfigure(self.title, text=f"Shalehorn · {self.move.title()} · {label}")
        c.itemconfigure(self.counter, text=f"Frame {frame + 1:02} / {self.last_frame + 1:02}")
        if use_preview:
            c.itemconfigure(self.ORIGINAL, state="hidden")
            c.itemconfigure(self.field, state="normal", image=self.preview.frame(self.move, frame))
        else:
            c.itemconfigure(self.field, state="hidden")
            c.itemconfigure(self.ORIGINAL, state="normal")
            if self.rendered is None or frame < self.rendered:
                effects.clear()
                for item, point in zip((self.scene.backdrop_item, *self.scene.enemy_items, *self.scene.party_items),
                                       ((0, 0), self.preview.BOSS, *self.preview.PARTY)):
                    c.coords(item, *point)
                effects.start(self.scene, 0, self.move)
            else:
                c.move(self.ORIGINAL, 0, -self.TOP)
            effects.draw(self.scene, frame / self.preview.FPS)
            if frame == self.last_frame:
                effects.finish(self.scene)
            c.move(self.ORIGINAL, 0, self.TOP)
            c.tag_lower(self.ORIGINAL, self.field)
        self.rendered = frame


class _PlunderPreviewRng:
    """Deterministic outcome selector so Sea Chest cycles all 3 payoffs in the lab."""

    def __init__(self, outcome):
        import random
        self._rng = random.Random(7)
        self._outcome = outcome

    def choice(self, seq):
        if self._outcome in seq:
            return self._outcome
        return self._rng.choice(seq)

    def __getattr__(self, name):
        return getattr(self._rng, name)


class CrescendoLab(FramePlayer):
    """Play the battle effects on a disposable party and encounter."""

    MOVES = tuple((job, move) for job, moves in LOADOUTS.items() for move in moves)
    TOP = AnimationLab.TOP
    FPS = 40
    PLUNDER_OUTCOMES = (
        ("doubloons", "Gold Doubloons"),
        ("compass", "Dead Man's Compass"),
        ("kraken", "Kraken's Tentacle"),
    )

    def __init__(self, canvas, font, assets):
        self.canvas = canvas
        self.scene = BattleScene(canvas, font, assets)
        self.index = 0
        self.plunder_cycle = 0
        self._mount_style = None

    @property
    def last_frame(self):
        return ceil(self.scene.ability_duration_ms * self.FPS / 1000)

    def mount(self, now, font, ink, muted):
        self._mount_style = (font, ink, muted)
        job, move = self.MOVES[self.index]
        c = self.canvas
        is_plunder = move.rider == "plunder_deep"
        outcome_id, outcome_label = self.PLUNDER_OUTCOMES[self.plunder_cycle % len(self.PLUNDER_OUTCOMES)]
        suffix = f" [{outcome_label}]" if is_plunder else ""
        self.title = c.create_text(480, 109,
                                   text=f"{job} · {move.name}{suffix}   {self.index + 1}/{len(self.MOVES)}",
                                   fill=ink, font=font(22, True))
        self.counter = c.create_text(480, 467, fill=muted, font=font(17))

        hero, ally = member("Retri", RETRI), member("Temur", TEMUR)
        hero.update(job=job, crescendo_charge=MAX_CHARGE, crescendo_choice=move.id, hp=24, mp=0)
        # The lab previews every Crescendo, so it opens all four unlock tiers.
        hero.update(crescendo_progress=10**6, researched=[UNLOCKS[job][2]] if job in UNLOCKS else [])
        ally.update(hp=0 if move.effect == "revive" else 26, mp=0)
        targets = ENEMIES[:2] if (move.target == "all enemies" or is_plunder) else ENEMIES[:1]
        rng = _PlunderPreviewRng(outcome_id) if is_plunder else None
        model = BattleModel([replace(enemy, hp=100) for enemy in targets], party=[hero, ally], rng=rng)

        scene = self.scene
        scene.crescendo_fx.clear(scene)
        scene.model = model
        scene._camera_offset = (0, 0)
        scene._draw_battlefield(now)
        if not scene._cast_ability(move, 0):
            raise RuntimeError(f"Could not preview {move.name}: {model.message}")
        c.move(scene.TAG, 0, self.TOP)
        self._begin_playback(now)

    def replay(self, now):
        _, move = self.MOVES[self.index]
        if move.rider == "plunder_deep" and self._mount_style is not None:
            self.plunder_cycle = (self.plunder_cycle + 1) % len(self.PLUNDER_OUTCOMES)
            self.canvas.delete(self.title, self.counter, self.scene.TAG)
            self.mount(now, *self._mount_style)
            return
        super().replay(now)

    def _draw(self, frame):
        if frame == self.rendered:
            return
        c, scene = self.canvas, self.scene
        c.move(scene.TAG, 0, -self.TOP)
        scene._draw_ability_frame(frame * 1000 / self.FPS)
        c.move(scene.TAG, 0, self.TOP)
        c.tag_lower(scene.TAG, self.title)
        c.itemconfigure(self.counter, text=f"Frame {frame + 1:02} / {self.last_frame + 1:02}")
        self.rendered = frame


class RegularAbilityLab(FramePlayer):
    """Preview reworked regular abilities & magic on a live BattleScene."""

    MOVES = tuple(ABILITY_CUES.items())
    TOP = AnimationLab.TOP

    def __init__(self, canvas, font, assets):
        self.canvas = canvas
        self.scene = BattleScene(canvas, font, assets)
        self.index = 0

    @property
    def last_frame(self):
        return ceil(self.scene.ability_duration_ms * self.FPS / 1000)

    def mount(self, now, font, ink, muted):
        from research import LESSONS, kit_for
        move_id, cue = self.MOVES[self.index]
        c = self.canvas
        self.title = c.create_text(480, 109,
                                   text=f"{cue.job} · {cue.name}   {self.index + 1}/{len(self.MOVES)}",
                                   fill=ink, font=font(22, True))
        self.counter = c.create_text(480, 467, fill=muted, font=font(17))

        pool = LESSONS.get(cue.job, ())
        hero, ally = member("Retri", RETRI), member("Temur", TEMUR)
        hero.update(job=cue.job, level=25, hp=26, mp=80, max_mp=80,
                    researched=[m.id for m in pool])
        ally.update(hp=26, mp=40, max_mp=60)
        targets = ENEMIES[:2] if cue.target_kind == "all enemies" else ENEMIES[:1]
        model = BattleModel([replace(enemy, hp=120) for enemy in targets], party=[hero, ally])
        lesson = next((m for m in kit_for(cue.job) if m.id == move_id), None) or next((m for m in pool if m.id == move_id), None)

        scene = self.scene
        scene.crescendo_fx.clear(scene)
        scene.ability_fx.clear()
        scene.model = model
        scene._camera_offset = (0, 0)
        scene._draw_battlefield(now)
        if lesson is not None:
            if lesson.id == "weaver_closing_verse":
                model.black_thread = (0, 1, 40)
            if lesson.target == "two enemies":
                scene.link_first = 0
                model.target = 1 if len(targets) > 1 else 0
            scene._cast_ability(lesson, 0)
        else:
            on_enemy = cue.target_kind not in ("party", "single ally")
            fx_targets = ((0, 1) if cue.target_kind in ("party", "all enemies") else (0,))
            scene.fx_on_enemy = on_enemy
            scene.fx_ally = 0
            scene.ability_fx.start(move_id, fx_targets, on_enemy=on_enemy)
        c.move(scene.TAG, 0, self.TOP)
        self._begin_playback(now)

    def _draw(self, frame):
        if frame == self.rendered:
            return
        c, scene = self.canvas, self.scene
        c.move(scene.TAG, 0, -self.TOP)
        scene._draw_ability_frame(frame * 1000 / self.FPS)
        c.move(scene.TAG, 0, self.TOP)
        c.tag_lower(scene.TAG, self.title)
        c.itemconfigure(self.counter, text=f"Frame {frame + 1:02} / {self.last_frame + 1:02}")
        self.rendered = frame


class PlayerMoveLab(FramePlayer):
    """Show both fighters' key poses at the same scale and on the same baseline."""

    MOVES = STYLES
    VERSIONS = (("profile", "LIVE 32", 1), ("revised", "REVISED 32", 1), ("", "FIRST 32", 1), ("64", "TRIAL 64", 2))
    COMPARISON = ("standing", "idle", "guard", "critical", "sword", "fainted")
    OUTFITS = ("Unbound", *OUTFIT_JOBS)
    LABELS = {"fainted": "KO", "standing": "Standing", "idle": "Idle", "guard": "Guard", "sword": "Standard Sword", "greatsword": "Greatsword",
              "pike": "Pike", "halberd": "Halberd", "bow": "Bow", "whip": "Whip",
              "dagger": "Dagger", "mace": "Blunt Weapon",
              "staff": "Staff Swing", "rod": "Rod Strike", "throw": "Thrown Knife",
              "fists": "Bare Fists", "cast_hand": "Free-Hand Cast", "cast_wand": "Wand Cast",
              "cast_staff": "Staff Cast", "cast_orb": "Focus Cast", "critical": "Critical HP"}
    BOW_TARGETS = ((204, 246), (551, 204))

    def __init__(self, canvas, assets):
        self.canvas = canvas
        self.assets = assets / "battle"
        self.art = PlayerMotionArt(canvas, assets)
        self.index = self.outfit = 0
        self.compare = self.prototype = False
        self.version = 0
        self.weapon_indices = {style: {"Retri": 0, "Temur": 0} for style in WEAPON_CHOICES}
        self.sword_indices = self.weapon_indices["sword"]
        self.scale = 6
        self.sheets = {}
        self.images = {}

    @property
    def last_frame(self):
        if self.MOVES[self.index] == "idle":
            return 119
        move = MOTIONS.get(self.MOVES[self.index])
        return ceil((move.windup_ms + move.release_duration_ms) * self.FPS / 1000) if move else 0

    def mount(self, now, font, ink, muted):
        self.job = self.OUTFITS[self.outfit]
        self.style = self.MOVES[self.index]
        self.FPS = 60 if self.compare or self.style == "sword" else FramePlayer.FPS
        if self.job != "Unbound" or self.style == "fainted":
            self.version = 0
        c = self.canvas
        self.title = c.create_text(480, 109, text=f"{self.LABELS[self.style]} · {self.job}",
                      fill=ink, font=font(16 if self.style in WEAPON_CHOICES else 24, True))
        if self.compare:
            self.LOOP_HOLD = 1 if self.style == "idle" else 48
            if not hasattr(self, "quarry"):
                self.quarry = tk.PhotoImage(master=c, file=str(self.assets / "crystal-quarry.png"))
                panel = tk.PhotoImage(master=c, width=708, height=268)
                panel.tk.call(panel, "copy", self.quarry, "-from", 126, 53, 834, 321)
                self.quarry = panel
            c.create_image(480, 277, image=self.quarry)
            self.badge = c.create_text(480, 164, font=font(19, True), fill=ink)
        else:
            self.LOOP_HOLD = FramePlayer.LOOP_HOLD
            c.create_rectangle(126, 143, 834, 411, fill="#202839", outline="#55627a", width=2)
        if not self.compare:
            c.create_line(185, 334, 775, 334, fill="#526478", width=2)
        if self.style == "bow":
            xs = (387, 742)
        else:
            xs = (362, 625) if self.style in ("pike", "whip") else (335, 625)
        self.centers = [(x, 262) for x in xs]
        if self.style == "bow":
            for target in self.BOW_TARGETS:
                self._bow_target(*target)
        self.actors = [(name, c.create_image(*center))
                       for name, center in zip(("Retri", "Temur"), self.centers)]
        for (name, _), x in zip(self.actors, xs):
            c.create_text(x, 374, text=name.upper(), fill=ink, font=font(20, True))
        self.counter = c.create_text(480, 446, fill=muted, font=font(17))
        self.replay(now)

    def _weapon(self, name):
        if self.style in WEAPON_CHOICES:
            return WEAPON_CHOICES[self.style][self.weapon_indices[self.style][name]]

    def cycle_sword(self, name="Retri"):
        self.cycle_weapon(name)

    def cycle_weapon(self, name):
        if self.style not in WEAPON_CHOICES:
            return
        indices = self.weapon_indices[self.style]
        indices[name] = (indices[name] + 1) % len(WEAPON_CHOICES[self.style])
        # Keep a staff or wand selected when moving between casts and strikes.
        selected = self._weapon(name)
        for style, choices in WEAPON_CHOICES.items():
            if selected in choices:
                self.weapon_indices[style][name] = choices.index(selected)
        if self.compare:
            self.prototype, self.version = True, 0
        frame = self.rendered
        self.rendered = None
        self._draw(frame)

    def _weapon_title(self, live=True):
        if self.style not in WEAPON_CHOICES:
            return
        left, right = (item_for(self._weapon(name)).name for name in ("Retri", "Temur"))
        title = (f"[W] {left}  ·  {self.job}  ·  {right} [S]"
                 if live else f"{self.LABELS[self.style]} · {self.job}")
        self.canvas.itemconfigure(self.title, text=title)
        # Only retain enlarged versions of the selected weapons.
        for key in list(self.images):
            if (key[-1] in WEAPON_CHOICES[self.style]
                    and (key[1] != self.job or key[-1] != self._weapon(key[0]))):
                del self.images[key]

    def _bow_target(self, x, y):
        c = self.canvas
        c.create_polygon(x-3, y+13, x+3, y+13, x+3, 329, x+15, 329,
                         x+15, 334, x-15, 334, x-15, 329, x-3, 329,
                         fill="#55473e", outline="#1b1d2b", width=2)
        for size, shade in ((19, "#594b43"), (14, "#b58d65"), (9, "#625960"), (4, "#eac985")):
            corner = round(size * .59)
            c.create_polygon(x-corner, y-size, x+corner, y-size, x+size, y-corner,
                             x+size, y+corner, x+corner, y+size, x-corner, y+size,
                             x-size, y+corner, x-size, y-corner, fill=shade, outline="#232837")

    def _draw(self, frame):
        if frame == self.rendered:
            return
        if self.compare:
            self._compare_frame(frame)
            return
        move = MOTIONS.get(self.style)
        elapsed_ms = frame * 1000 / self.FPS
        column = move.column(elapsed_ms, move.windup_ms) if move else 0
        for name, item in self.actors:
            if column is None or self.style == "sword":
                slot = sword_slot(elapsed_ms, move.windup_ms) if column is not None else 0
                weapon = self._weapon(name)
                key = name, self.job, "profile", slot, weapon
                if key not in self.images:
                    self.images[key] = self.art.profile(slot, name, self.job, weapon=weapon).zoom(3)
            else:
                weapon = self._weapon(name)
                key = name, self.job, self.style, column, weapon
                if key not in self.images:
                    member = {"name": name, "job": self.job, "equipment": {"weapon": weapon}}
                    self.images[key] = self.art.frame(member, self.style, column).zoom(3)
            self.canvas.itemconfigure(item, image=self.images[key])
        self._weapon_title()
        if self.style == "bow":
            self.canvas.delete(BOW_SHOT_TAG)
            for center, target in zip(self.centers, self.BOW_TARGETS):
                draw_shot(self.canvas, center, target, elapsed_ms - move.windup_ms, scale=6, tags=())
        label = f"Frame {frame + 1:02} / {self.last_frame + 1:02}" if move else "25% HP OR LOWER"
        if self.style in WEAPON_CHOICES:
            label = f"{self.LABELS[self.style]}   ·   {label}"
        self.canvas.itemconfigure(self.counter, text=label)
        self.rendered = frame

    def toggle_comparison(self):
        self.compare = not self.compare
        if self.compare:
            self.version = 0
            self.saved_index = self.index
            self.MOVES = self.COMPARISON
            self.index = 0
            self.prototype = True
        else:
            self.MOVES = STYLES
            self.index = self.saved_index

    def switch_view(self, key):
        if key == "b":
            self.prototype = not self.prototype
        elif key == "h":
            if self.job != "Unbound" or self.style == "fainted":
                return
            self.version = (self.version + 1) % len(self.VERSIONS)
            self.prototype = True
        else:
            self.scale = 8 - self.scale
        self._compare_frame(self.rendered)

    def _compare_frame(self, frame):
        # The first extended sword frame lands on the existing release boundary.
        ms = frame * 1000 / self.FPS
        pose, slot = self.style, 0
        if pose == "sword":
            move = MOTIONS["sword"]
            column = move.column(ms, move.windup_ms)
            if column is None:
                pose = "standing"
            elif not self.prototype:
                slot = column
            else:
                slot = sword_slot(ms, move.windup_ms)
        elif self.prototype:
            slot = {"guard": 1, "critical": 2, "fainted": 46, "idle": 3 + frame * 16 // 120}.get(pose, 0)
        elif pose == "idle":
            pose = "standing"

        c = self.canvas
        folder, version, density = self.VERSIONS[self.version] if self.prototype else ("", "ORIGINAL", 1)
        self._weapon_title(folder == "profile")
        for (name, item), (x, _) in zip(self.actors, self.centers):
            weapon = self._weapon(name) if folder == "profile" else None
            key = name, self.job, version, self.scale, pose, slot, weapon
            if key not in self.images:
                if folder == "profile":
                    image = self.art.profile(slot, name, self.job, full=True, weapon=weapon)
                    if self.scale == 6:
                        image = image.zoom(3)
                elif self.prototype:
                    sheet = name, version
                    if sheet not in self.sheets:
                        path = self.assets / "unbound-preview" / folder / f"{name.lower()}.png"
                        self.sheets[sheet] = tk.PhotoImage(master=c, file=str(path))
                    width, height = 80 * density, 40 * density
                    left, top = slot % 8 * width, slot // 8 * height
                    image = tk.PhotoImage(master=c, width=width, height=height)
                    image.tk.call(image, "copy", self.sheets[sheet], "-from",
                                  left, top, left+width, top+height)
                    image = image.zoom(self.scale // density)
                elif pose in ("sword", "critical"):
                    member = {"name": name, "job": self.job}
                    image = self.art.frame(member, pose, slot, original=True)
                    if self.scale == 6:
                        image = image.zoom(3)
                else:
                    suffix = "" if pose == "standing" else f"-{pose}"
                    if self.job == "Unbound":
                        if pose == "fainted":
                            suffix += "-v2" if name == "Retri" else "-v1"
                        path = self.assets / f"{name.lower()}{suffix or '-v2'}.png"
                    else:
                        path = self.assets / "classes" / f"{name.lower()}-{self.job.lower()}{suffix}.png"
                    image = tk.PhotoImage(master=c, file=str(path)).zoom(self.scale)
                self.images[key] = image
            c.coords(item, x, 334 - 12 * self.scale)
            c.itemconfigure(item, image=self.images[key])
        c.itemconfigure(self.badge, text=f"{version}   {self.scale // density}x")
        c.itemconfigure(self.counter, text=f"Frame {frame+1:03} / {self.last_frame+1:03}")
        self.rendered = frame
