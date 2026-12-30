from __future__ import annotations

import ctypes
import json
import math
import os
import subprocess
import sys
import tempfile
import time
import tkinter as tk
import tkinter.font as tkfont
import traceback
from contextlib import suppress
from copy import deepcopy
from functools import partial
from pathlib import Path

from animation_lab import AnimationLab, CrescendoLab, EnemyMoveLab, PlayerMoveLab, RegularAbilityLab
from cavern import CavernInstance, TILE
from river import BLOCKED as DEEP_WATER, FieldRiver
from field_grass import meadow_wind
from ruins import BLOCKED as RUINS, FieldRuins
from woods import BLOCKED as WOODS_BLOCKED, DROVERS_WEST, TRAIL_EAST, TRAIL_FENCE, WAYSTONE
import towpath
from field_look import FieldLook
from old_city import OLD_CITY_CHESTS
from sentry import Sentry
from side_drift import SideDrift, in_drift
from lower_workings import GREY_MASKS as WORKINGS_GREY, LowerWorkings, WORKINGS_FLOOR, WORKINGS_HEIGHT
from cave_story import (CaveStory, fresh_story, old_story, load_world_strip,
                        ENTRY, MINER, MINER_NAME, sign_at)
from player_motion import PlayerMotionArt
import field_actors
from classes import BLUE_STONE, NOKTAKORO, OUTFIT_JOBS, RIQIZAURKEIS, SENBRANKA, current_job
from den_art import den_gate
from depths import (BROOD_CHAMBER, DEN_CHESTS, DEN_DOOR, DEN_APPROACH, DEN_DRAWN, DEN_ENTRY, DEN_FLOOR, DEN_HEIGHT,
                    DEN_HEART_GATE,
                    DEN_SILK_WALLS, DUG_BOX, SANCTUM,
                    DEN_NEST, DEN_NEST_FOOTPRINT, DEN_SHRINE, DEN_SOLDIER, DEN_STONE, DEN_STONE_TILES, EGG_SACS,
                    boss_footprint, den_danger, den_location)
from grassland import (Cordon, GrasslandInstance, ENTRANCE as GRASS_ENTRY, FENCE, GATE, KORWARD, RIDGE,
                       ROAD, TOWN_ROAD)
from spillway import CLIFF_ARCH, CULVERT, STONE as SENBRANKA_STAND
from stones import FloatingStone, SIZE as STONE_SIZE
from windehus_town import WindehusTown
from letter import LETTER, RidgeLetter
import gates
from stage import Stage
from shalehorn_intro import ShalehornIntro
import story_items
from save_menu import SaveMenu
from save_game import FIELDS as SAVE_FIELDS, SaveError, validate as validate_save
from abilities import attune, remember
from research import ANALECTS, initialize_research, rename_researched
from loot import BAZAAR_MATERIALS, loot_name
from tome import TomeScene
from shabti import Soldier
from depths_look import DepthsLook
from mine_look import MineLook, dark_runs, floor_kind
from ore_seams import OreSeams
from recruits import enlist, own_what_is_worn
import arms
import brothers
import mill_road
import traders
from web_art import gate_web
from dialogue import DialogueBox, DialogueLine
from astral_scene import AstralScene
from sync_book import SyncBook, found_stones
import tabulae
from stone_warning import StoneWarning
import emeric
import riding
import roost
from drovers_gate import DroversGate
import odras_flute
from audio_settings import AudioSettings, load_audio_settings, save_audio_settings
from display_settings import (DEFAULT_WINDOW, ChunkCache, DisplayConfig, ScaledCanvas, available_monitors,
                              available_sizes, configure_display_window, load_display,
                              pixel_scale, save_display)
from game_menu import GameMenu
from party_walk import DIRECTIONS, FIGHTERS, PartyTrail, facing, field_order
from opening_trail import OpeningTrail
from stats import BASE, PARTY_NAMES, RETRI, TEMUR, member, grow, restore_party, settle
from consumables import KEY_ITEMS, RARE_SUPPLIES, SUPPLIES, apply_supply, item_gain_text, supply_names
from equipment import STARTING_GEAR, available_count, equipped_items, gear_sell_price, item_for, stat_value
from shops import weapon_shop_ids, weapon_shop_prices
from battle import (BattleModel, BattleScene, BattleTransition, EncounterMeter,
                    DenMotherBattle, DroverBattle, DrownedColossusBattle, EmberWyvernBattle, GraninaBattle, HarrowBattle, MAX_HP, MAX_POTIONS, PallbearerBattle, gain_xp,
                    SHALEHORN, ShalehornBattle, SumpmawBattle,
                    cave_encounter, city_encounter, depths_encounter, grassland_encounter, tomb_encounter)
from title_backdrop import MENU_GOLD, MENU_H, MENU_W, TitleBackdrop

VIEW_W, VIEW_H = 320, 180
SCALE = 3
FRAME_MS = 16
STEP_INTERVAL = field_actors.STEP_SECONDS
SHALEHORN_SHAKE_SECONDS = .42
DEN_INTRO_SECONDS = 1.12
CHUNK_TILES = 8
CHUNK_PIXELS = TILE * CHUNK_TILES
CHUNK_SCREEN = CHUNK_PIXELS * SCALE
AHEAD = 48                              # how far out of view (px) the map is painted before it is needed

ROOT = Path(__file__).resolve().parent
DISPLAY_FILE = ROOT / "display_settings.json"
GAMEPLAY_FILE = ROOT / "gameplay_settings.json"
AUDIO_FILE = ROOT / "audio_settings.json"
UI_CUE_VOLUMES = {"ui-advance": 0.43, "ui-tab": 0.82}
SAVE_DIRECTORY = ROOT / "saves"
ASSETS = ROOT / "assets"
CAVERN_MUSIC = ASSETS / "audio" / "cavern-travel.mp3"
DEN_MUSIC = ASSETS / "audio" / "the-depths.mp3"
GRASSLAND_MUSIC = ASSETS / "audio" / "grasslands-travel.mp3"
GOLDENLANDS_MUSIC = ASSETS / "audio" / "goldenlands-theme.mp3"
COLLAPSE_SOUND = ASSETS / "audio" / "entrance-collapse.mp3"
BATTLE_MUSIC = ASSETS / "audio" / "cavern-battle.mp3"
BOSS_MUSIC = ASSETS / "audio" / "first-boss.mp3"
# Drop these songs into assets/audio to give the Lower Workings and the Ember Wyvern their own
# music. Until they exist, the workings use the cavern theme and the Wyvern the first boss theme.
WORKINGS_MUSIC = ASSETS / "audio" / "lower-workings.mp3"
# Windehus plays its own track when one is added here; until then, the calm Sunrest theme.
WINDEHUS_MUSIC = ASSETS / "audio" / "windehus.mp3"
# The Spillway, and the Old Waterway under it once its water runs clean again.
SPILLWAY_MUSIC = ASSETS / "audio" / "spillway-of-light.mp3"
# Upriver: a track of its own if one is dropped in here, else the fields' travelling theme.
TOWPATH_MUSIC = ASSETS / "audio" / "towpath.mp3"
HUSHWOOD_MUSIC = ASSETS / "audio" / "hushwood.mp3"
# The climb to the Headwaters: a track of its own if one is dropped in here, else the Spillway's, over the sound of the falls.
HEADWATERS_MUSIC = ASSETS / "audio" / "headwaters.mp3"
# The Keepers' Tomb and Velakanta under it share one track, so it plays straight on through the river door.
TOMB_MUSIC = CITY_MUSIC = ASSETS / "audio" / "damp-concrete-walls.mp3"
# The Old Waterway while its water is foul, from the scene at the foot of the stair on.
DARK_SPILLWAY_MUSIC = ASSETS / "audio" / "dark-spillway-of-light.mp3"
SUMPMAW_MUSIC = ASSETS / "audio" / "spillway-of-souls.mp3"
WYVERN_MUSIC = ASSETS / "audio" / "ember-wyvern-battle.mp3"
COLOSSUS_MUSIC = ASSETS / "audio" / "drowned-colossus.mp3"
VICTORY_MUSIC = ASSETS / "audio" / "caldrona-level-up.mp3"
GAME_OVER_MUSIC = ASSETS / "audio" / "caldrona-game-over.mp3"
# Title theme from the main game's assets/music/gold.wav, encoded at 128 kbps.
TITLE_MUSIC = ASSETS / "audio" / "gold.mp3"
TITLE_FADE_IN_MS = 1500
TITLE_FADE_OUT_MS = 700
MUSIC_VOLUME = 0.65
DIALOGUE_FADE_OUT = .65
DIALOGUE_FADE_IN = .9
PORTRAITS = ASSETS / "portraits" / "cast"
RETRI_PORTRAIT = PORTRAITS / "retri.png"
RETRI_PORTRAIT_REGION = None
TEMUR_PORTRAIT = PORTRAITS / "temur.png"
SEREN_PORTRAIT = PORTRAITS / "seren.png"
LARVEL_PORTRAIT = PORTRAITS / "larvel.png"
RANDO_PORTRAIT = PORTRAITS / "rando.png"
MERREN_PORTRAIT = PORTRAITS / "merren.png"
KORWARD_PORTRAIT = PORTRAITS / "korward.png"
SENTRY_PORTRAIT = PORTRAITS / "sentry.png"
BRANTO_PORTRAIT = PORTRAITS / "branto.png"
THEO_PORTRAIT = PORTRAITS / "theo.png"
INK = "#101722"
GOLD = "#f0d28c"
MUTED = "#a7b2c2"
CREAM = "#fff1cf"
# Home-menu palette from the main game's MainMenu.
MENU_INK = "#f6edcf"
MENU_MUTED = "#96a1bd"
CAVE_DARK = "#05040b"           # the cave past its walls
SHOP_ROWS, SHOP_SCROLL_X = 8, 816       # how many of a trader's wares are in view at once, and where the bar beside them is
CAVE_CREASE = "#1b1734"      # the shade in a corner of the rock
# Same panel metrics as the main home menu, shortened for Lite's three rows.
MENU_PANEL_TOP = 216
MENU_ROW_OFFSET = 38
MENU_ROW_STRIDE = 40
SETTINGS_PANEL_TOP = 148
SETTINGS_ROW_OFFSET = 68
SETTINGS_ROW_STRIDE = 40


# Shown labels only. menu_items stays PLAY, LOAD GAME, SETTINGS in that order.
MENU_LABELS = {
    "PLAY": "NEW JOURNEY",
    "LOAD GAME": "CONTINUE",
    "SETTINGS": "SETTINGS",
}


def _register_bundled_fonts() -> list[str]:
    """Make the bundled pixel fonts visible before Tk starts."""
    handles: list[str] = []
    fonts = ROOT / "fonts"
    files = ("VT323-Regular.ttf", "PressStart2P-Regular.ttf")
    if sys.platform == "win32" and hasattr(ctypes, "windll"):
        add_font = ctypes.windll.gdi32.AddFontResourceExW
        add_font.argtypes = (ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_void_p)
        add_font.restype = ctypes.c_int
        for filename in files:
            path = fonts / filename
            if path.exists() and add_font(str(path), 0x10, None):
                handles.append(str(path))
        return handles
    dest = Path.home() / ".local" / "share" / "fonts" / "caldrona-lite"
    try:
        dest.mkdir(parents=True, exist_ok=True)
        changed = False
        for filename in files:
            source = fonts / filename
            if not source.exists():
                continue
            target = dest / filename
            data = source.read_bytes()
            if not target.exists() or target.read_bytes() != data:
                target.write_bytes(data)
                changed = True
        if changed:
            subprocess.run(["fc-cache", "-f", str(dest)], check=False,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass
    return handles


def _menu_row_y(index: int) -> int:
    return MENU_PANEL_TOP + MENU_ROW_OFFSET + index * MENU_ROW_STRIDE


def _settings_row_y(index: int) -> int:
    return SETTINGS_PANEL_TOP + SETTINGS_ROW_OFFSET + index * SETTINGS_ROW_STRIDE


def _load_random_encounters() -> bool:
    try:
        settings = json.loads(GAMEPLAY_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return True
    return not isinstance(settings, dict) or settings.get("random_encounters") is not False


def _tall_cave_wall(root, wall, rock, neutral):
    """Extend the rock face between the original roof lip and the base details."""
    lip, foot = 5, 6
    height = TILE * 2
    body_end = height - foot
    body_height = body_end - lip
    upper, lower = (tk.PhotoImage(master=root, width=TILE, height=TILE) for _ in range(2))
    for y in range(height):
        row = []
        for x in range(TILE):
            if y < lip or y >= body_end:
                color = wall.get(x, y if y < lip else y - TILE)
            else:
                src_y = lip + (y - lip) * (TILE - lip - foot) // body_height
                face = wall.get(x, src_y)
                if face[0] > face[2]:
                    # Keep the warm glints near the lip instead of stretching them down the face.
                    warmth = max(0, 1 - (y - lip) / 5)
                    stone = neutral.get(x, src_y)
                    face = tuple(round(base + (lit - base) * warmth) for base, lit in zip(stone, face))
                grain = rock.get(x, (y - lip) % TILE)
                blend = min(y - lip + 1, body_end - y, 6) / 10
                color = tuple(round(base + (detail - base) * blend) for base, detail in zip(face, grain))
            row.append("#%02x%02x%02x" % color)
        (upper if y < TILE else lower).put("{" + " ".join(row) + "}", to=(0, y % TILE))
    return upper.zoom(SCALE), lower.zoom(SCALE)


def _cave_side_cap(side, roof, rock, floor_on_left):
    """Turn the roof lip into the vertical side face at the top row."""
    cap = side.subsample(SCALE)
    for x in range(TILE):
        from_room = x if floor_on_left else TILE - 1 - x
        bend = max(0, (from_room - TILE // 2) // 2)
        for y in range(bend + 5):
            if y < bend:
                color = rock.get(x * SCALE, y * SCALE)
            else:
                color = roof.get(x * SCALE, (y - bend) * SCALE)
            cap.put("#%02x%02x%02x" % color, (x, y))
    return cap.zoom(SCALE)


def _cave_corner(side, south, floor_on_left):
    """Where a side wall meets the wall along a room's south edge: the two mitred together, so the ledge
    runs on round the corner."""
    corner = tk.PhotoImage(master=side.tk, width=TILE, height=TILE)
    for y in range(TILE):
        row = []
        for x in range(TILE):
            from_room = x if floor_on_left else TILE - 1 - x
            wall = side if y < from_room else south
            row.append("#%02x%02x%02x" % wall.get(x * SCALE, y * SCALE))
        corner.put("{" + " ".join(row) + "}", to=(0, y))
    return corner.zoom(SCALE)


class CaldronaLite:
    """A low-cost retro menu and single-character cavern exploration slice."""

    def __init__(self) -> None:
        self._font_handles = _register_bundled_fonts()
        self.root = tk.Tk()
        self.root.title("Caldrona Lite")
        self.root.resizable(False, False)
        self.root.configure(background="#08090c")
        screen_width, screen_height = (
            self.root.winfo_screenwidth(), self.root.winfo_screenheight(),
        )
        self.monitors = available_monitors(screen_width, screen_height)
        self.monitor_by_id = {monitor.identifier: monitor for monitor in self.monitors}
        primary_monitor = next((monitor for monitor in self.monitors if monitor.primary),
                               self.monitors[0])
        self.available_window_sizes_by_monitor = {
            monitor.identifier: available_sizes(monitor.width, monitor.height)
            for monitor in self.monitors
        }
        loaded_display = load_display(
            DISPLAY_FILE,
            self.available_window_sizes_by_monitor[primary_monitor.identifier],
            self.monitors,
        )
        monitor_id = (loaded_display.monitor_id if loaded_display.monitor_id in self.monitor_by_id
                      else primary_monitor.identifier)
        monitor_sizes = self.available_window_sizes_by_monitor[monitor_id]
        size = (loaded_display.width, loaded_display.height)
        if size not in monitor_sizes:
            size = DEFAULT_WINDOW if DEFAULT_WINDOW in monitor_sizes else monitor_sizes[-1]
        self.active_display = DisplayConfig(loaded_display.mode, *size, monitor_id)
        self.saved_display = self.active_display
        self.pending_display = self.saved_display
        active_monitor = self.monitor_by_id[self.active_display.monitor_id]
        outer_width, outer_height = (
            (active_monitor.width, active_monitor.height)
            if self.active_display.mode == "fullscreen"
            else (self.active_display.width, self.active_display.height)
        )
        configure_display_window(
            self.root, active_monitor, outer_width, outer_height,
            fullscreen=self.active_display.mode == "fullscreen",
        )
        self.canvas = ScaledCanvas(
            self.root, pixel_scale(outer_width, outer_height),
            background="#09090c", highlightthickness=0, borderwidth=0,
        )
        self.canvas.pack(expand=True)
        self._init_controller()
        self.audio_settings = load_audio_settings(AUDIO_FILE)
        self._sfx_cache: dict[tuple[int, str], object] = {}
        self.dialogue = DialogueBox(self.canvas, self.root, self._font)
        self.dialogue.play_sfx = self._play_ui_sfx
        self.dialogue.on_speaker = self._face_dialogue_speaker
        self.dialogue.register_portrait("Retri", RETRI_PORTRAIT, RETRI_PORTRAIT_REGION)
        self.dialogue.register_portrait("Temur", TEMUR_PORTRAIT)
        self.dialogue.register_portrait("Seren", SEREN_PORTRAIT)
        self.dialogue.register_portrait("Hesk", PORTRAITS / "hesk.png")
        self.dialogue.register_portrait("Emeric", PORTRAITS / "emeric.png")
        self.dialogue.register_portrait("Larvel", LARVEL_PORTRAIT)
        self.dialogue.register_portrait("Rando", RANDO_PORTRAIT)
        self.dialogue.register_portrait("Merren", MERREN_PORTRAIT)
        self.dialogue.register_portrait("Korward", KORWARD_PORTRAIT)
        self.dialogue.register_portrait("Sentry", SENTRY_PORTRAIT)
        self.dialogue.register_portrait("Hans", SENTRY_PORTRAIT)
        self.dialogue.register_portrait(LETTER, BRANTO_PORTRAIT, letter=True)
        self.dialogue.register_portrait(MINER_NAME, THEO_PORTRAIT)
        self.random_encounters = _load_random_encounters()
        self.game_menu = GameMenu(
            self.canvas, self._font,
            lambda: self.dialogue.portrait(RETRI_PORTRAIT, RETRI_PORTRAIT_REGION),
        )
        self.game_menu.play_sfx = self._play_ui_sfx
        self.game_menu.roster = lambda: self.party
        self.game_menu.whereabouts = lambda: (self.canvas.itemcget(self.location_label, "text"),
                                              self.canvas.itemcget(self.cave_objective, "text"))
        self.game_menu.field_leader = lambda: self._field_party()[0]["name"]
        self.game_menu.set_field_leader = self._set_field_leader
        self.game_menu.formation_changed = lambda: self._place_player(self.world_camera)
        self.game_menu.inventory = self._supply_inventory
        self.game_menu.key_inventory = self._key_inventory
        self.game_menu.loot_inventory = self._loot_inventory
        self.game_menu.story_inventory = lambda: story_items.carried(self)
        self.game_menu.use_story = self._use_story_item
        self.game_menu.use_item = self._use_menu_item
        self.game_menu.tabulae_waiting = lambda: tabulae.waiting(self)
        self.game_menu.gear_inventory = lambda: self.gear_inventory
        self.game_menu.gear_changed = self._gear_changed
        self.game_menu.random_encounters_enabled = lambda: self.random_encounters
        self.game_menu.toggle_random_encounters = self._toggle_random_encounters
        self.game_menu.progress = lambda: (self.level, self.xp, 30*self.level)
        self.game_menu.party_names = lambda: [member["name"] for member in getattr(self, "party", [{"name": "Retri"}])]
        self.game_menu.party_portrait = lambda name: self.dialogue.portrait(
            *self.dialogue.speaker_portraits[name.casefold()]) if name in PARTY_NAMES else None
        self.game_menu.party_sprite = lambda name, job: self.battle.class_sprites.get(
            (name, job), {"Retri": self.battle.hero, "Temur": self.battle.temur, "Seren": self.battle.seren}.get(name))

        self.screen = "menu"
        self.selection = 0
        self.notice = ""
        self.notice_message = ""
        self.menu_items = ("PLAY", "LOAD GAME", "SETTINGS")
        self.lab_compare = False
        self.animation_lab = None
        self.enemy_move_lab = None
        self.crescendo_lab = None
        self.regular_ability_lab = None
        self.player_move_lab = None
        self.title_art = TitleBackdrop(self.root, ASSETS / "title")
        self.menu_anim_at = 0.0
        self._pending_music: tuple[Path, int, int, float] | None = None
        self._music_track: Path | None = None
        self._music_start = 0.0
        self._music_lengths: dict[Path, float] = {}
        self._field_music_bookmark: tuple[Path, float] | None = None
        self._music_gain = 0.0
        self._dialogue_gain = 1.0
        self._dialogue_quiet = False
        self._dialogue_ramp = None
        self._music_ramp: tuple[float, float, float, float] | None = None
        self._menu_font_family: str | None = None
        self.keys: set[str] = set()
        self.pad_keys: set[str] = set()
        self.pad_buttons: set[str] = set()
        self.menu_nav_after = 0.0
        self.settings_selection = 0
        self.settings_tab = "display"
        self.settings_notice = ""
        self.settings_direction: str | None = None
        self.settings_repeat_at = 0.0
        self.settings_repeating = False
        self.scan_controller_at = 0.0
        self.pad = None
        self.joystick = None
        self.controller_status = "NO D-PAD FOUND"

        for key in ("Up", "Down", "Left", "Right", "w", "a", "s", "d", "Return", "Escape", "t", "T", "r", "R", "c", "C"):
            self.root.bind(f"<KeyPress-{key}>", self._key_down)
            self.root.bind(f"<KeyRelease-{key}>", self._key_up)
        self.root.bind("<Button-1>", self._click)
        self.root.bind("<MouseWheel>", self._wheel)
        self.root.bind("<Button-4>", self._wheel)
        self.root.bind("<Button-5>", self._wheel)
        self.root.protocol("WM_DELETE_WINDOW", self._close)
        self.reported = ""
        self.root.report_callback_exception = self._report
        self._draw_menu()
        self._start_title_music()
        self.tick_after = self.root.after(FRAME_MS, self._tick)
        self.root.mainloop()

    def _font(self, size: int, bold: bool = False) -> tuple[str, int, str]:
        family = "VT323" if "VT323" in tkfont.families(self.root) else "Consolas"
        return family, size, "bold" if bold else "normal"

    def _pixel_font(self, pixels: int, family: str = "Press Start 2P") -> tuple[str, int]:
        """Pixel size, not points, so Press Start 2P and VT323 stay on the grid."""
        if self._menu_font_family is None:
            self._menu_font_family = ""
            self._font_families = set(tkfont.families(self.root))
        if family not in self._font_families:
            family = "VT323" if "VT323" in self._font_families else "Courier New"
        return family, -abs(pixels)

    def _init_controller(self) -> None:
        self.pygame = None
        self.controller_api = None
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        try:
            import pygame
            from pygame._sdl2 import controller as controller_api

            pygame.display.init()
            pygame.joystick.init()
            controller_api.init()
            self.pygame = pygame
            self.controller_api = controller_api
        except Exception:
            self.pygame = None
            self.controller_api = None
            self.controller_status = "INSTALL pygame FOR PS4 D-PAD"

    def _scan_controller(self, now: float) -> None:
        if self.pygame is None or now < self.scan_controller_at:
            return
        self.scan_controller_at = now + 0.5
        if self.pad is not None and self.pad.attached():
            return
        self.pad = self.joystick = None
        pygame, api = self.pygame, self.controller_api
        try:
            for index in range(pygame.joystick.get_count()):
                if api.is_controller(index):
                    self.pad = api.Controller(index)
                    self.controller_status = self.pad.as_joystick().get_name()
                    return
                joy = pygame.joystick.Joystick(index)
                joy.init()
                if joy.get_numhats():
                    self.joystick = joy
                    self.controller_status = joy.get_name()
                    return
            self.controller_status = "NO D-PAD FOUND"
        except (pygame.error, RuntimeError):
            self.controller_status = "CONTROLLER DISCONNECTED"

    def _dpad(self) -> set[str]:
        if self.pygame is None:
            return set()
        try:
            self.pygame.event.pump()
            if self.pad is not None and self.pad.attached():
                api = self.controller_api
                return {
                    direction for direction, button in (
                        ("up", self.pygame.CONTROLLER_BUTTON_DPAD_UP),
                        ("down", self.pygame.CONTROLLER_BUTTON_DPAD_DOWN),
                        ("left", self.pygame.CONTROLLER_BUTTON_DPAD_LEFT),
                        ("right", self.pygame.CONTROLLER_BUTTON_DPAD_RIGHT),
                    ) if self.pad.get_button(button)
                }
            if self.joystick is not None and self.joystick.get_init():
                x, y = self.joystick.get_hat(0)
                return ({-1: {"left"}, 1: {"right"}}.get(x, set())
                        | {-1: {"down"}, 1: {"up"}}.get(y, set()))
        except (self.pygame.error, RuntimeError):
            self.pad = self.joystick = None
            self.controller_status = "CONTROLLER DISCONNECTED"
        return set()

    def _controller_buttons(self) -> set[str]:
        if self.pad is not None and self.pad.attached():
            return {name for name, button in (
                ("confirm", self.pygame.CONTROLLER_BUTTON_A),
                ("back", self.pygame.CONTROLLER_BUTTON_B),
                ("outfit", self.pygame.CONTROLLER_BUTTON_Y),
                ("menu", self.pygame.CONTROLLER_BUTTON_START),
                ("member_previous", self.pygame.CONTROLLER_BUTTON_LEFTSHOULDER),
                ("member_next", self.pygame.CONTROLLER_BUTTON_RIGHTSHOULDER),
            ) if self.pad.get_button(button)}
        if self.joystick is not None and self.joystick.get_init():
            count = self.joystick.get_numbuttons()
            # Common DS4 DirectInput order: Cross/Circle/Triangle 1/2/3, L1/R1 4/5.
            return {name for index, name in ((1, "confirm"), (2, "back"),
                                              (3, "outfit"),
                                              (4, "member_previous"), (5, "member_next"), (9, "menu"))
                    if count > index and self.joystick.get_button(index)}
        return set()

    def _key_down(self, event: tk.Event) -> None:
        key = str(event.keysym).lower()
        if self.screen == "settings" and key == "tab":
            if key not in self.keys:
                self.keys.add(key)
                self._change_settings_tab()
            return
        if key == "m" and self.screen in ("game", "route_map"):
            if key not in self.keys:
                if self.screen == "route_map":
                    self.cordon.close_map()
                elif self.route_map and not self.dialogue.active and not self.game_menu.active:
                    self.cordon.show_map()
                self.keys.add(key)
            return
        if self.screen == "level_choice" and self.roost.desk.typing:
            self.roost.desk.type(event)              # writing a name for a bird
            self.keys.clear()
            return
        if key == "r" and self.screen == "game":
            if key not in self.keys:
                self.keys.add(key)
                self.riding.toggle()
            return
        if self.screen == "sprite_lab":
            if key in self.keys:
                return
            self.keys.add(key)
            if key == "escape":
                self._draw_menu()
            elif key in ("q", "e"):
                self._change_lab_tab(-1 if key == "q" else 1)
            elif key == "return":
                self._activate()
            elif key in ("left", "a", "right", "d", "up", "down"):
                self._navigate_lab({"a": "left", "d": "right"}.get(key, key))
            elif self.lab_tab == 4 and key in ("p", "b", "v", "h", "w", "s"):
                lab = self.player_move_lab
                if key in ("w", "s"):
                    lab.cycle_weapon("Retri" if key == "w" else "Temur")
                elif key == "p":
                    lab.toggle_comparison()
                    self._draw_player_move_lab()
                elif lab.compare:
                    lab.switch_view(key)
            elif key == "c":
                if self.lab_tab == 1 and self.animation_lab.has_preview:
                    lab = self.animation_lab
                    lab.original = not lab.original
                    self._draw_animation_lab(frame=lab.rendered, paused=lab.paused)
                elif self.lab_tab == 0:
                    self.lab_compare = not self.lab_compare
                    self._draw_sprite_lab()
                elif self.lab_tab == 4:
                    self._change_player_move_outfit()
                elif self.lab_tab == 2:
                    self.crescendo_lab.replay(time.monotonic())
            elif key == "r":
                self._activate()
                if self.lab_tab == 0:
                    self._load_lab_sprites()
                    self._draw_sprite_lab()
            return
        if self.screen == "menu" and key == "t":
            if key not in self.keys:
                self.keys.add(key)
                self._open_sprite_lab()
            return
        if key in ("return", "escape"):
            if key in self.keys:
                return
            self.keys.add(key)
            if key == "return":
                self._activate()
                # A menu opened by Enter may clear movement keys during activation.
                self.keys.add(key)
            elif self.screen == "opening_trail" and not self.dialogue.active:
                self._draw_menu()
                self._start_title_music()
            else:
                self._back()
        else:
            self.keys.add(key)

    def _key_up(self, event: tk.Event) -> None:
        self.keys.discard(str(event.keysym).lower())

    def _menu_direction(self) -> str | None:
        pressed = self._directions()
        # Deliberately resolve to one cardinal direction, even when two are held.
        for direction in ("up", "down", "left", "right"):
            if direction in pressed:
                return direction
        return None

    def _directions(self) -> set[str]:
        pressed = set(self.pad_keys)
        for key, direction in (
            ("up", "up"), ("w", "up"), ("down", "down"), ("s", "down"),
            ("left", "left"), ("a", "left"), ("right", "right"), ("d", "right"),
        ):
            if key in self.keys:
                pressed.add(direction)
        pressed |= self.pad_keys
        return pressed

    def _draw_frame(self, show_title: bool = True) -> None:
        self.canvas.delete("all")
        self.canvas.configure(background=INK)
        self.canvas.create_rectangle(18, 18, 942, 522, outline="#586982", width=3)
        self.canvas.create_rectangle(27, 27, 933, 513, outline="#b79559", width=3)
        for x in (54, 906):
            for y in (54, 486):
                self.canvas.create_rectangle(x-4, y-4, x+4, y+4, fill=GOLD, outline="")
        if show_title:
            self.canvas.create_text(480, 145, text="CALDRONA", fill=GOLD,
                                   font=("Press Start 2P", 36, "bold"))
            self.canvas.create_text(480, 190, text="A JOURNEY BEGINS", fill=MUTED,
                                   font=self._font(30))
            self.canvas.create_rectangle(258, 202, 702, 207,
                                         fill="#65748b", outline="")

    def _draw_title_scene(self, show_title: bool = True) -> None:
        self.canvas.delete("all")
        self.canvas.configure(background="#060b19")
        self.title_art.draw(self.canvas, full_logo=show_title)
        if not show_title:
            self.canvas.create_text(MENU_W / 2, 34, text="CALDRONA", fill=MENU_GOLD,
                                   font=self._pixel_font(16))

    def _menu_panel(self, x1: float, y1: float, x2: float, y2: float) -> None:
        c = self.canvas
        c.create_rectangle(x1 + 5, y1 + 6, x2 + 5, y2 + 6, fill="#080c1c", outline="")
        c.create_rectangle(x1, y1, x2, y2, fill="#17203d", outline=MENU_GOLD, width=2)
        c.create_rectangle(x1 + 5, y1 + 5, x2 - 5, y2 - 5, outline="#586080")
        for x in (x1, x2):
            for y in (y1, y2):
                c.create_rectangle(x - 2, y - 2, x + 2, y + 2, fill=MENU_GOLD, outline="")

    def _menu_footer(self, hint: str, status: str = "", *, alert: bool = False) -> None:
        c = self.canvas
        c.create_rectangle(0, MENU_H - 72, MENU_W, MENU_H, fill="#060b19", outline="", tags="menu_footer")
        c.create_text(MENU_W / 2, MENU_H - 46, text=hint, fill="#c7ccdc", font=self._pixel_font(8))
        c.create_text(28, MENU_H - 22, text=status or "© CALDRONA", anchor="w",
                      fill=MENU_GOLD if alert else MENU_MUTED, font=self._pixel_font(8))

    def _draw_menu(self) -> None:
        self.screen = "menu"
        self.root.title("Caldrona Lite")
        self._draw_title_scene()
        top = MENU_PANEL_TOP
        bottom = top + MENU_ROW_OFFSET + (len(self.menu_items) - 1) * MENU_ROW_STRIDE + 36
        self._menu_panel(MENU_W / 2 - 182, top, MENU_W / 2 + 182, bottom)
        for index, label in enumerate(self.menu_items):
            y = _menu_row_y(index)
            active = index == self.selection
            self.canvas.create_rectangle(
                MENU_W / 2 - 159, y - 19, MENU_W / 2 + 159, y + 19,
                fill="#263153" if active else "#17203d", outline="",
            )
            if active:
                self.canvas.create_text(MENU_W / 2 - 148, y, text=">", fill=MENU_GOLD,
                                        font=self._pixel_font(8))
            self.canvas.create_text(
                MENU_W / 2, y, text=MENU_LABELS[label],
                fill=MENU_GOLD if active else MENU_INK, font=self._pixel_font(16),
            )
        status = "RESTART TO APPLY DISPLAY CHANGE" if self.saved_display != self.active_display else ""
        self._menu_footer(
            "ARROWS MOVE    PUSH ENTER    ESC BACK",
            status, alert=bool(status),
        )

    def _open_sprite_lab(self) -> None:
        self.lab_tab = self.lab_index = 0
        self.lab_pad_direction = None
        self._load_lab_sprites()
        self._draw_sprite_lab()

    def _load_lab_sprites(self) -> None:
        # The title screen is available before the cavern creates BattleScene.
        # Load only the preview images here, without starting or changing a game.
        art = PlayerMotionArt(self.root, ASSETS)
        self.lab_sprites = []
        for name in ("Retri", "Temur"):
            self.lab_sprites.append((f"{name} · Unbound", art.profile(0, name)))
            for job in OUTFIT_JOBS:
                for slot, suffix in ((0, ""), (1, " · Guard"), (46, " · Fainted")):
                    self.lab_sprites.append((f"{name} · {job}{suffix}", art.profile(slot, name, job)))
            for slot, label in ((1, "Guard"), (46, "Fainted")):
                self.lab_sprites.append((f"{name} · {label}", art.profile(slot, name)))

    def _draw_lab_tabs(self) -> None:
        tabs = ("SKINS", "TEST ANIM", "CRESCENDOS", "ABILITIES", "PLAYER", "ENEMY")
        for i, label in enumerate(tabs):
            x = 80 + 160 * i
            active = i == self.lab_tab
            self.canvas.create_text(x, 67, text=label, fill=GOLD if active else MUTED,
                                    font=self._font(19, active))
            if active:
                self.canvas.create_line(x-64, 85, x+64, 85, fill=GOLD, width=2)

    def _change_lab_tab(self, step) -> None:
        self.lab_tab = (self.lab_tab + step) % 6
        self._draw_lab_page()

    def _draw_lab_page(self) -> None:
        (self._draw_sprite_lab, self._draw_animation_lab, self._draw_crescendo_lab,
         self._draw_regular_ability_lab, self._draw_player_move_lab, self._draw_enemy_move_lab)[self.lab_tab]()

    def _active_animation_lab(self):
        return (None, self.animation_lab, self.crescendo_lab,
                self.regular_ability_lab, self.player_move_lab, self.enemy_move_lab)[self.lab_tab]

    def _navigate_lab(self, direction) -> None:
        lab = self._active_animation_lab()
        if direction in ("left", "right"):
            step = -1 if direction == "left" else 1
            if lab is not None:
                lab.index = (lab.index + step) % len(lab.MOVES)
            else:
                self.lab_index = (self.lab_index + step) % len(self.lab_sprites)
            self._draw_lab_page()
        elif lab is not None:
            lab.step(-1 if direction == "up" else 1)

    def _draw_animation_lab(self, frame=0, paused=False) -> None:
        if self.animation_lab is None:
            self.animation_lab = AnimationLab(self.canvas, ASSETS / "battle")
        self._draw_frame(show_title=False)
        self._draw_lab_tabs()
        lab = self.animation_lab
        lab.mount(time.monotonic(), self._font, CREAM, MUTED, frame=frame, paused=paused)
        compare = "   C: COMPARE" if lab.has_preview else ""
        self._draw_animation_controls(compare)

    def _draw_crescendo_lab(self) -> None:
        if self.crescendo_lab is None:
            self.crescendo_lab = CrescendoLab(self.canvas, self._font, ASSETS)
        self._draw_frame(show_title=False)
        self._draw_lab_tabs()
        self.crescendo_lab.mount(time.monotonic(), self._font, CREAM, MUTED)
        _, move = self.crescendo_lab.MOVES[self.crescendo_lab.index]
        extra = "   C / ENTER: NEXT PAYOFF" if move.rider == "plunder_deep" else ""
        self._draw_animation_controls(extra)

    def _draw_regular_ability_lab(self) -> None:
        if self.regular_ability_lab is None:
            self.regular_ability_lab = RegularAbilityLab(self.canvas, self._font, ASSETS)
        self._draw_frame(show_title=False)
        self._draw_lab_tabs()
        self.regular_ability_lab.mount(time.monotonic(), self._font, CREAM, MUTED)
        self._draw_animation_controls()

    def _draw_player_move_lab(self):
        if self.player_move_lab is None:
            self.player_move_lab = PlayerMoveLab(self.canvas, ASSETS)
        self._draw_frame(show_title=False)
        self._draw_lab_tabs()
        self.player_move_lab.mount(time.monotonic(), self._font, CREAM, MUTED)
        if self.player_move_lab.compare:
            self._draw_animation_controls("   C: JOB  B: ART  H: SET  V: SIZE  P: BACK")
        else:
            self._draw_animation_controls("   C: OUTFIT   P: COMPARE")

    def _change_player_move_outfit(self):
        lab = self.player_move_lab
        lab.outfit = (lab.outfit + 1) % len(lab.OUTFITS)
        if lab.compare:
            lab.version = 0
            lab.job = lab.OUTFITS[lab.outfit]
            self.canvas.itemconfigure(lab.title, text=f"{lab.LABELS[lab.style]} · {lab.job}")
            lab._compare_frame(lab.rendered)
        else:
            self._draw_player_move_lab()

    def _draw_enemy_move_lab(self):
        if self.enemy_move_lab is None:
            self.enemy_move_lab = EnemyMoveLab(self.canvas, ASSETS)
        self._draw_frame(show_title=False)
        self._draw_lab_tabs()
        self.enemy_move_lab.mount(time.monotonic(), self._font, CREAM, MUTED)
        self._draw_animation_controls()

    def _draw_animation_controls(self, compare="") -> None:
        self.canvas.create_text(480, 486, text=f"LEFT / RIGHT: MOVE   UP / DOWN: STEP FRAME   ENTER / CROSS: REPLAY{compare}",
                                fill=MUTED, font=self._font(17))
        self.canvas.create_text(480, 505, text="L1 / R1 OR Q / E: TABS   ESC / CIRCLE: TITLE",
                                fill=CREAM, font=self._font(16))

    def _draw_sprite_lab(self) -> None:
        self.screen = "sprite_lab"
        self._draw_frame(show_title=False)
        name, sprite = self.lab_sprites[self.lab_index]
        self._draw_lab_tabs()
        self.canvas.create_text(480, 135, text=name.upper(), fill=CREAM, font=self._font(28, True))
        self.canvas.create_rectangle(300, 175, 660, 405, fill="#202b3c", outline="#65748b", width=3)
        # Fainted art uses the same offset as battle, aligning both feet
        # to the same ground when comparing standing and fallen poses.
        pose_y = 298 if name.endswith("Fainted") else 290
        if self.lab_compare:
            parts = name.split(" · ")
            job = parts[1] if parts[1] in ("Sollers", "Saint", "Seer") else "Unbound"
            standing = next(image for label, image in self.lab_sprites
                            if label == f"{parts[0]} · {job}")
            self.canvas.create_text(390, 208, text="STANDING", fill=MUTED, font=self._font(18))
            self.canvas.create_text(570, 208, text="SELECTED", fill=MUTED, font=self._font(18))
            self.canvas.create_line(330, 314, 630, 314, fill="#65748b")
            self.canvas.create_image(390, 290, image=standing)
            self.canvas.create_image(570, pose_y, image=sprite)
        else:
            self.canvas.create_image(480, pose_y, image=sprite)
        self.canvas.create_text(480, 426, text=f"{self.lab_index + 1} / {len(self.lab_sprites)}", fill=GOLD, font=self._font(20))
        self.canvas.create_text(480, 457, text="LEFT / RIGHT: SPRITE   C: COMPARE   R: RELOAD", fill=MUTED, font=self._font(19))
        self.canvas.create_text(480, 485, text="L1 / R1 OR Q / E: TABS   ESC / CIRCLE: TITLE", fill=CREAM, font=self._font(17))

    def _open_settings(self) -> None:
        self._play_ui_sfx("ui-confirm")
        self.pending_display = self.saved_display
        self.settings_selection = 0
        self.settings_notice = ""
        self.settings_direction = None
        self._draw_settings()

    def _change_settings_tab(self, tab: str | None = None) -> None:
        tabs = ("display", "volume")
        new_tab = tab if tab in tabs else tabs[(tabs.index(self.settings_tab) + 1) % len(tabs)]
        if new_tab != self.settings_tab:
            self._play_ui_sfx("ui-tab")
        self.settings_tab = new_tab
        self.settings_selection = 0
        self.settings_notice = ""
        self.settings_direction = None
        self.settings_repeating = False
        self._draw_settings()

    def _draw_settings(self) -> None:
        self.screen = "settings"
        self._draw_title_scene(show_title=False)
        if self.settings_tab == "volume":
            rows = (("MUSIC", self.audio_settings.music), ("SOUND FX", self.audio_settings.effects))
        else:
            rows = (
                ("MODE", self.pending_display.mode.upper()),
                ("WINDOW SIZE", f"{self.pending_display.width} x {self.pending_display.height}"
                 if self.pending_display.mode == "windowed" else "DESKTOP"),
                ("MONITOR", f"{self.monitor_by_id[self.pending_display.monitor_id].name} · "
                 f"{self.monitor_by_id[self.pending_display.monitor_id].width} x "
                 f"{self.monitor_by_id[self.pending_display.monitor_id].height}"),
                ("APPLY", "PENDING" if self.pending_display != self.saved_display
                 else "RESTART REQUIRED" if self.saved_display != self.active_display
                 else "NO CHANGE"),
            )
        top = SETTINGS_PANEL_TOP
        bottom = top + SETTINGS_ROW_OFFSET + (len(rows) - 1) * SETTINGS_ROW_STRIDE + 36
        self._menu_panel(MENU_W / 2 - 182, top, MENU_W / 2 + 182, bottom)
        tabs = (("display", "DISPLAY SETTINGS"), ("volume", "VOLUME CONTROLS"))
        for index, (tab, label) in enumerate(tabs):
            center_x = MENU_W / 2 + (index * 166 - 83)
            active = tab == self.settings_tab
            self.canvas.create_rectangle(
                center_x - 78, top + 15, center_x + 78, top + 42,
                fill="#263153" if active else "#17203d", outline="",
            )
            self.canvas.create_text(center_x, top + 28, text=label,
                                    fill=MENU_GOLD if active else MENU_INK,
                                    font=self._pixel_font(7))
        for index, (label, value) in enumerate(rows):
            y = _settings_row_y(index)
            active = index == self.settings_selection
            self.canvas.create_rectangle(
                MENU_W / 2 - 159, y - 16, MENU_W / 2 + 159, y + 16,
                fill="#263153" if active else "#17203d", outline="",
            )
            if active:
                self.canvas.create_text(MENU_W / 2 - 148, y, text=">", fill=MENU_GOLD,
                                        font=self._pixel_font(8))
            self.canvas.create_text(MENU_W / 2 - 132, y, text=label, anchor="w",
                                    fill=MENU_GOLD if active else MENU_INK,
                                    font=self._pixel_font(20, "VT323"))
            if self.settings_tab == "volume":
                percent = round(value * 100)
                self.canvas.create_text(MENU_W / 2 + 143, y, text=f"{percent}%", anchor="e",
                                        fill=MENU_GOLD if active else MENU_INK,
                                        font=self._pixel_font(20, "VT323"))
                for segment in range(10):
                    x1 = MENU_W / 2 + 10 + segment * 10
                    self.canvas.create_rectangle(
                        x1, y - 5, x1 + 7, y + 5,
                        fill=MENU_GOLD if percent >= (segment + 1) * 10 else "#586080",
                        outline="",
                    )
            else:
                self.canvas.create_text(MENU_W / 2 + 143, y, text=value, anchor="e",
                                        fill=MENU_GOLD if active else MENU_INK,
                                        font=self._pixel_font(20, "VT323"))
        self._menu_footer(
            "ARROWS MOVE    LEFT RIGHT ADJUST    TAB SWITCH",
            self.settings_notice or "ESC BACK",
            alert=bool(self.settings_notice),
        )

    def _draw_notice(self, message: str) -> None:
        self.screen = "notice"
        self.notice_message = message
        self._draw_title_scene()
        self._menu_panel(MENU_W / 2 - 220, 220, MENU_W / 2 + 220, 400)
        self.canvas.create_text(MENU_W / 2, 286, text=message, fill=MENU_INK,
                                font=self._pixel_font(22, "VT323"), width=400)
        self.canvas.create_text(MENU_W / 2, 352, text="PUSH ENTER",
                                fill=MENU_GOLD, font=self._pixel_font(8))
        self._menu_footer("ESC BACK")

    def _activate(self) -> None:
        if self.screen == "bunk_rest":
            self.bunk_rest.finish()
            return
        if self.screen == "game":
            if self._departure and self._departure.skip():
                return
            if self._after_this_step(self._activate):
                return
        if self.screen == "opening_trail":
            self.opening_trail.interact(time.monotonic())
            return
        if self.screen == "cordon_choice":
            self.cordon.choose()
            return
        if self.screen == "route_map":
            self.cordon.close_map()
            return
        if self.screen == "sprite_lab":
            lab = self._active_animation_lab()
            if lab is not None:
                lab.replay(time.monotonic())
            return
        if self.screen == "save_slots":
            self.save_scene.activate()
            return
        if self.screen == "tome":
            self.tome.confirm()
            return
        if self.screen == "shop":
            self._buy_supply()
            return
        if self.screen == "arms_shop":
            self.arms_shop.buy()
            return
        if self.screen == "shalehorn_intro":
            self.shalehorn_intro.finish()
            return
        if self.screen in ("faint", "temur_rescue", "cave_walk", "entrance_collapse", "seal_pulse", "workings_rupture"):
            return
        if self.screen == "waterway_scene":
            self.windehus.deep.hurry_scene()
            return
        if self.screen == "level_scene":
            if self._scene_host():
                self._scene_host().hurry_scene()
            return
        if self.screen == "level_choice":
            self._scene_host().choose()
            return
        if self.screen == "tomb_seal":
            self.windehus.underground.puzzle.activate()
            return
        if self.screen == "astral":
            self._finish_astral(self.astral_page.confirm())
            return
        if self.screen == "game_over":
            self.canvas.delete("game_over")
            if self.game_over_selection == 0:
                self._finish_battle("defeat")
            else:
                self.battle.close()
                self._leave_cavern()
            return
        if self.screen == "battle":
            outcome = self.battle.confirm(time.monotonic())
            if outcome:
                self._finish_battle(outcome)
            return
        if self.screen in ("battle_in", "battle_out"):
            return
        if self.screen == "game":
            if self.dialogue.active:
                self.dialogue.advance()
                if self.screen != "game":
                    return
                if not self.dialogue.active and self.merren_shop_pending:
                    self.merren_shop_pending = False
                    self._open_shop(traders.MERREN)
                    return
                if not self.dialogue.active and self.grass_intro_active:
                    self.grass_intro_active = False
                    self.grass_camera = None
                    self.canvas.itemconfigure(self.grass_temur_item, state="hidden")
                    if len(self.party) > 1:                       # Temur falls in from where he was standing
                        self.stage.join("Temur", (33, 4), "left")
                    self.stage.release()
                if not self.dialogue.active and self.boss_intro:
                    self.boss_intro = False
                    self._begin_battle(time.monotonic())
            elif self.game_menu.active:
                action = self.game_menu.activate()
                if action == "title":
                    self._leave_cavern()
                elif action == "sync":
                    self._open_sync_book()
                elif action == "tabulae":
                    self._open_tabulae()
                elif action == "tome":
                    self._open_tome()
            elif not self.game_menu.active:
                self.canvas.itemconfigure(self.interaction_hint, state="hidden")
                if self.in_town:
                    if self.windehus.deep.inside:
                        self.windehus.deep.interact()
                    elif self.windehus.east.inside:
                        self.windehus.east.interact()
                    elif self.windehus.tomb.inside:
                        self.windehus.tomb.interact()
                    elif self.windehus.city.inside:
                        self.windehus.city.interact()
                    elif self.windehus.hushwood.inside:
                        self.windehus.hushwood.interact()
                    elif self.windehus.headwaters.inside:
                        self.windehus.headwaters.interact()
                    elif self.windehus.glasshouse.inside:
                        self.windehus.glasshouse.interact()
                    elif self.windehus.lamp_road.inside:
                        self.windehus.lamp_road.interact()
                    elif self.windehus.lake.inside:
                        self.windehus.lake.interact()
                    elif self.windehus.drovers.inside:
                        self.windehus.drovers.interact()
                    elif self.windehus.road.inside:
                        self.windehus.road.interact()
                    elif not self.windehus.interact():
                        self._interact_white_stone()
                elif not (self.lower_workings.interact() or self.ore_seams.interact() or self.mine_story.interact() or self.side_drift.interact() or self._interact_save_sphere() or self._interact_merren()
                        or self._interact_korward() or self._interact_sentry() or self._interact_woods()
                        or self.windehus.gates.interact(self._facing_tile())
                        or self.outdoors and (self.roost.interact() or self.drovers_gate.interact())
                        or self._interact_field_chest()
                        or self._interact_quarry()
                        or self._interact_den() or self._interact_temur()):
                    self._interact_chest()
                # Only the conversation opened directly by this press is optional.
                # A later scene after a walk or a camera move gets its own queue.
                self.dialogue.player_initiated = self.dialogue.active
            return
        if self.screen == "menu":
            self._play_ui_sfx("ui-confirm")
            if self.selection == 0:
                self.opening_trail = OpeningTrail(self, ASSETS, GRASSLAND_MUSIC, COLLAPSE_SOUND)
            elif self.selection == 1:
                self._open_save_slots("load")
            else:
                self._open_settings()
        elif self.screen == "settings":
            if self.settings_tab == "volume":
                channel = "music" if self.settings_selection == 0 else "effects"
                self._adjust_audio_volume(channel, getattr(self.audio_settings, channel) + 0.05)
                return
            if self.settings_selection == 0:
                mode = "fullscreen" if self.pending_display.mode == "windowed" else "windowed"
                self.pending_display = DisplayConfig(
                    mode, self.pending_display.width, self.pending_display.height,
                    self.pending_display.monitor_id,
                )
                self.settings_notice = ""
            elif self.settings_selection == 1:
                self._cycle_window_size(1)
            elif self.settings_selection == 2:
                self._cycle_monitor(1)
            else:
                try:
                    save_display(DISPLAY_FILE, self.pending_display)
                    self.saved_display = self.pending_display
                    self.settings_notice = (
                        "SAVED · RESTART GAME TO APPLY"
                        if self.saved_display != self.active_display else "DISPLAY SETTINGS SAVED"
                    )
                except OSError:
                    self.settings_notice = "COULD NOT SAVE DISPLAY SETTINGS"
            self._draw_settings()
        else:
            self._draw_menu()

    def _adjust_audio_volume(self, channel: str, amount: float) -> None:
        previous = self.audio_settings
        current = getattr(previous, channel)
        value = round(min(1.0, max(0.0, amount)), 2)
        if value == current:
            return
        self.audio_settings = AudioSettings(
            music=value if channel == "music" else previous.music,
            effects=value if channel == "effects" else previous.effects,
        )
        if channel == "music":
            old_limit = MUSIC_VOLUME * previous.music
            new_limit = MUSIC_VOLUME * value
            if old_limit:
                scale = new_limit / old_limit
                self._music_gain *= scale
                if self._music_ramp is not None:
                    started, duration, source, target = self._music_ramp
                    self._music_ramp = (started, duration, source * scale, target * scale)
            elif self._music_busy():
                self._music_gain = new_limit
            self._set_music_gain(self._music_gain)
        try:
            save_audio_settings(AUDIO_FILE, self.audio_settings)
            self.settings_notice = "AUDIO SETTINGS SAVED"
        except OSError:
            self.settings_notice = "CHANGED FOR THIS SESSION · COULD NOT SAVE"
        self._play_ui_sfx("ui-tick", volume=0.50)
        self._draw_settings()

    def _cycle_window_size(self, step: int) -> None:
        if self.pending_display.mode != "windowed":
            return
        sizes = self.available_window_sizes_by_monitor[self.pending_display.monitor_id]
        current = (self.pending_display.width, self.pending_display.height)
        index = (sizes.index(current) + step) % len(sizes)
        self.pending_display = DisplayConfig(
            "windowed", *sizes[index], self.pending_display.monitor_id,
        )
        self.settings_notice = ""

    def _cycle_monitor(self, step: int) -> None:
        current = next((index for index, monitor in enumerate(self.monitors)
                        if monitor.identifier == self.pending_display.monitor_id), 0)
        monitor = self.monitors[(current + step) % len(self.monitors)]
        width, height = self.pending_display.width, self.pending_display.height
        sizes = self.available_window_sizes_by_monitor[monitor.identifier]
        if (width, height) not in sizes:
            width, height = (DEFAULT_WINDOW if DEFAULT_WINDOW in sizes else sizes[-1])
        self.pending_display = DisplayConfig(
            self.pending_display.mode, width, height, monitor.identifier,
        )
        self.settings_notice = ""

    def _navigate_settings(self, direction: str | None, now: float) -> None:
        if direction not in ("up", "down", "left", "right"):
            self.settings_direction = None
            self.settings_repeating = False
            return
        if direction != self.settings_direction:
            self.settings_direction = direction
            self.settings_repeat_at = now
            self.settings_repeating = False
        if now < self.settings_repeat_at:
            return
        row_count = 2 if self.settings_tab == "volume" else 4
        if direction in ("up", "down"):
            step = -1 if direction == "up" else 1
            self.settings_selection = (self.settings_selection + step) % row_count
            self._play_ui_sfx("ui-move")
        elif self.settings_tab == "volume":
            channel = "music" if self.settings_selection == 0 else "effects"
            current = getattr(self.audio_settings, channel)
            self._adjust_audio_volume(channel, current + (-0.05 if direction == "left" else 0.05))
        elif (direction in ("left", "right") and self.settings_selection == 0
              and self.settings_repeating):
            return
        elif self.settings_selection == 0:
            self.pending_display = DisplayConfig(
                "fullscreen" if self.pending_display.mode == "windowed" else "windowed",
                self.pending_display.width, self.pending_display.height,
                self.pending_display.monitor_id,
            )
        elif self.settings_selection == 1:
            self._cycle_window_size(-1 if direction == "left" else 1)
        elif self.settings_selection == 2:
            self._cycle_monitor(-1 if direction == "left" else 1)
        if self.settings_tab == "display":
            self.settings_notice = ""
            self._draw_settings()
        elif direction in ("up", "down"):
            self._draw_settings()
        self.settings_repeat_at = now + (0.09 if self.settings_repeating else 0.24)
        self.settings_repeating = True

    def _back(self) -> None:
        if self.screen == "bunk_rest":
            self.bunk_rest.finish()
            return
        if self.screen == "game":
            if self._departure and self._departure.skip():
                return
            if self._after_this_step(self._back):
                return
        if self.screen == "opening_trail":
            if self.dialogue.active:
                self._activate()
            return
        if self.screen == "route_map":
            self.cordon.close_map()
            return
        if self.screen == "cordon_choice":
            self.cordon.select(1)
            self.cordon.choose()
            return
        if self.screen == "save_slots":
            self.save_scene.back()
            return
        if self.screen == "tome":
            if self.tome.back():
                self.screen = "game"
                self.game_menu.held_direction = None
            return
        if self.screen in ("shop", "arms_shop"):
            self._play_ui_sfx("ui-cancel")
            self.canvas.delete("shop")
            self.arms_shop.close()
            self.held_direction = None
            self.next_step_at = time.monotonic() + STEP_INTERVAL
            return
        if self.screen in ("faint", "game_over", "shalehorn_intro", "temur_rescue", "cave_walk", "entrance_collapse", "seal_pulse",
                           "workings_rupture", "waterway_scene", "level_scene"):
            return
        if self.screen == "tomb_seal":
            self.windehus.underground.puzzle.back()
            return
        if self.screen == "level_choice":
            self._scene_host().decline()
            return
        if self.screen == "astral":
            self._finish_astral(self.astral_page.back())
            return
        if self.screen == "battle":
            self.battle.back()
            return
        if self.screen in ("battle_in", "battle_out"):
            return
        if self.screen == "game":
            if self.dialogue.active:
                if self.merren_shop_pending:
                    self.merren_shop_pending = False
                    self.dialogue.clear()
                elif self._must_finish_dialogue():
                    self._activate()
                else:
                    self.dialogue.clear()
            elif self.game_menu.active:
                self.game_menu.back()
            else:
                self.game_menu.open()
        elif self.screen != "menu":
            self._play_ui_sfx("ui-cancel")
            self._draw_menu()

    def _toggle_game_menu(self) -> None:
        if self.screen == "game" and self._after_this_step(self._toggle_game_menu):
            return
        if self.screen != "game" or self.dialogue.active:
            return
        if self.game_menu.active:
            self.game_menu.close()
        else:
            self.game_menu.open()

    def _use_story_item(self, name: str) -> bool:
        """The one story item that does something from the menu: the whistle, once there is a bird to hear it."""
        if name != roost.WHISTLE or not self.riding.owned():
            return False
        self.game_menu.close()
        self.riding.toggle()
        return True

    def _toggle_random_encounters(self) -> str:
        self.random_encounters = not self.random_encounters
        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=GAMEPLAY_FILE.parent,
                                             prefix=".gameplay-", suffix=".tmp", delete=False) as stream:
                temporary_path = Path(stream.name)
                json.dump({"random_encounters": self.random_encounters}, stream, indent=2)
                stream.write("\n")
            temporary_path.replace(GAMEPLAY_FILE)
        except OSError:
            if temporary_path is not None:
                with suppress(OSError):
                    temporary_path.unlink(missing_ok=True)
            return "Changed for this session. Could not save configuration."
        return ""

    def _leave_cavern(self) -> None:
        if hasattr(self, "windehus"):
            self.windehus.headwaters.quiet()    # (nobody else would stop the river)
        self.dialogue.clear()
        self.game_menu.close()
        self._start_title_music()
        self.keys.clear()
        self.pad_keys.clear()
        self._draw_menu()

    def _area_music(self) -> Path:
        if getattr(self, "in_town", False):
            if self.windehus.hushwood.inside:
                return HUSHWOOD_MUSIC if HUSHWOOD_MUSIC.exists() else CAVERN_MUSIC
            if self.windehus.headwaters.inside or self.windehus.glasshouse.inside or self.windehus.lamp_road.inside or self.windehus.lake.inside:
                return HEADWATERS_MUSIC if HEADWATERS_MUSIC.exists() else SPILLWAY_MUSIC
            if self.windehus.city.inside:
                return CITY_MUSIC
            if self.windehus.tomb.inside and self.windehus.tomb.door.awake():
                return TOMB_MUSIC               # (till its lamps are lit, only what comes up the stair from the towpath)
            if self.windehus.east.inside or self.windehus.tomb.inside:
                return TOWPATH_MUSIC if TOWPATH_MUSIC.exists() else GRASSLAND_MUSIC
            if self.windehus.drovers.inside or self.windehus.road.inside:
                return GOLDENLANDS_MUSIC
            if self.windehus.deep.dark():
                return DARK_SPILLWAY_MUSIC
            if self.windehus.underground:
                return SPILLWAY_MUSIC
            return WINDEHUS_MUSIC if WINDEHUS_MUSIC.exists() else GRASSLAND_MUSIC
        if not getattr(self, "outdoors", False):
            if hasattr(self, "cave") and self._in_den():
                return DEN_MUSIC
            if hasattr(self, "lower_workings") and self.lower_workings.here() and WORKINGS_MUSIC.exists():
                return WORKINGS_MUSIC
            return CAVERN_MUSIC
        tile = (int(self.x // TILE), int(self.y // TILE))
        if tile == GATE or self.grassland_map.sheltered(tile):
            return GRASSLAND_MUSIC
        return GOLDENLANDS_MUSIC

    def _scene_host(self):
        """Whoever runs the scene or the choice on screen: Korward's letter out in the fields, or the
        level the party is on."""
        if self.stage.play:
            return self.stage
        if self.windehus.gates.opening:
            return self.windehus.gates
        if self.sentry.pulled:
            return self.sentry
        if self.ore_seams.swing:
            return self.ore_seams
        if self.windehus.brothers.asking:
            return self.windehus.brothers
        if self.emeric.riding or self.emeric.asking:
            return self.emeric
        if self.riding.coming:
            return self.riding
        if self.roost.board.active:
            return self.roost.board
        if self.roost.desk.active:
            return self.roost.desk
        return self.windehus.underground if self.in_town else self.letter

    def _must_finish_dialogue(self) -> bool:
        """Even Back advances these scenes one page at a time."""
        return (self.grass_intro_active or self.boss_intro or self.lower_workings.boss_pending
                or self.lower_workings.rescue_scene or self.lower_workings.warning_active or getattr(self, "opening_intro_active", False)
                or self.temur_story == "offering" or self.windehus.deep.in_scene()
                or self.dialogue.scripted)

    @staticmethod
    def _music_ramp_at(ramp, now):
        start, duration, source, target = ramp
        progress = min(1.0, max(0.0, (now - start) / duration))
        if progress == 1.0:
            return target, None
        ease = progress * progress * (3 - 2 * progress)
        return source + (target - source) * ease, ramp

    def _update_dialogue_music(self, now: float) -> None:
        """Fade the music channel independently of the current track and its own transitions."""
        quiet = self.screen == "shalehorn_intro" or self.dialogue.active and (
            not self.dialogue.player_initiated or self.screen == "game" and self._must_finish_dialogue())
        # A camera move or a walk between lines shouldn't let the score swell back up.
        if self._dialogue_quiet and self.screen in (
                "level_scene", "waterway_scene", "cave_walk", "entrance_collapse",
                "temur_rescue", "workings_rupture", "battle_in", "level_choice", "cordon_choice"):
            quiet = True
        if quiet != self._dialogue_quiet:
            self._dialogue_quiet = quiet
            if quiet and self._music_gain == 0:
                # An area theme just starting under a cutscene must stay silent.
                self._dialogue_gain = 0.0
                self._dialogue_ramp = None
                return
            duration = DIALOGUE_FADE_OUT if quiet else DIALOGUE_FADE_IN
            self._dialogue_ramp = (now, duration, self._dialogue_gain, 0.0 if quiet else 1.0)
        if self._dialogue_ramp is not None:
            self._dialogue_gain, self._dialogue_ramp = self._music_ramp_at(self._dialogue_ramp, now)
            if self._music_ramp is None:
                self._set_music_gain(self._music_gain)

    def _fade_music(self, seconds: float) -> None:
        """Let the music die away and leave it silent, until something is played again."""
        if self._music_busy():
            self._pending_music = None
            self._music_ramp = (time.monotonic(), seconds, self._music_gain, 0.0)

    def _raise_music(self, seconds: float) -> None:
        """Bring this place's music back up, from however far down _fade_music had taken it."""
        if self._music_busy() and self._music_track == self._area_music():
            self._pending_music = None
            self._music_ramp = (time.monotonic(), seconds, self._music_gain, self._music_limit())
        else:
            self._start_area_music()

    def _start_area_music(self) -> None:
        self._play_music(self._area_music())

    def _bookmark_area_music(self) -> None:
        self._field_music_bookmark = None
        path = self._area_music()
        if path != self._music_track or not self._music_busy():
            return
        played_ms = self.pygame.mixer.music.get_pos()
        if played_ms < 0:
            return
        if path not in self._music_lengths:
            try:
                self._music_lengths[path] = self.pygame.mixer.Sound(str(path)).get_length()
            except (self.pygame.error, OSError):
                return
        length = self._music_lengths[path]
        if length > 0:
            position = (self._music_start + played_ms / 1000) % length
            self._field_music_bookmark = (path, position)

    def _resume_area_music(self) -> None:
        bookmark, self._field_music_bookmark = self._field_music_bookmark, None
        path = self._area_music()
        if bookmark and bookmark[0] == path and bookmark[1] > 0:
            self._play_music(path, start=bookmark[1])
        else:
            self._play_music(path)

    def _start_title_music(self) -> None:
        self._field_music_bookmark = None
        self._play_music(TITLE_MUSIC, fade_ms=TITLE_FADE_IN_MS)

    def _music_busy(self) -> bool:
        return (self.pygame is not None and self.pygame.mixer.get_init()
                and self.pygame.mixer.music.get_busy())

    def _begin_gameplay_music(self) -> None:
        if self._music_track == TITLE_MUSIC:
            self._play_music(self._area_music(), out_ms=TITLE_FADE_OUT_MS)
        else:
            self._start_area_music()

    def _set_music_gain(self, gain: float) -> None:
        self._music_gain = gain
        if self.pygame is not None and self.pygame.mixer.get_init():
            self.pygame.mixer.music.set_volume(gain * self._dialogue_gain)

    def _music_limit(self) -> float:
        return MUSIC_VOLUME * getattr(getattr(self, "audio_settings", None), "music", 1.0)

    def _flush_pending_music(self, now: float) -> None:
        self._update_dialogue_music(now)
        if self._music_ramp is not None:
            gain, self._music_ramp = self._music_ramp_at(self._music_ramp, now)
            self._set_music_gain(gain)
        if self._pending_music is not None and self._music_ramp is None:
            path, loops, fade_ms, position = self._pending_music
            self._pending_music = None
            self._load_music(path, loops, fade_ms, now, position)

    def _play_music(self, path: Path, loops: int = -1, fade_ms: int = 700, *,
                    out_ms: int = 400, start: float = 0.0, restart: bool = False) -> None:
        if self.pygame is None or not path.is_file():
            return
        now = time.monotonic()
        busy = self._music_busy()
        if busy and path == self._music_track and not (restart or start):
            if (self._pending_music is not None or
                    self._music_ramp is None and self._music_gain < self._music_limit()):
                self._pending_music = None
                self._music_ramp = (now, .25, self._music_gain, self._music_limit())
            return
        if busy and self._music_gain > 0 and out_ms:
            if self._pending_music is None:
                seconds = (min(out_ms, 180) if loops == 0 else out_ms) / 1000
                self._music_ramp = (now, seconds, self._music_gain, 0.0)
            self._pending_music = (path, loops, fade_ms, start)
            return
        self._pending_music = None
        self._load_music(path, loops, fade_ms, now, start)

    def _load_music(self, path: Path, loops: int, fade_ms: int, now: float, start: float) -> None:
        self._music_ramp = None
        try:
            if not self.pygame.mixer.get_init():
                self.pygame.mixer.init()
            self.pygame.mixer.music.load(str(path))
            if self._dialogue_quiet:
                self._dialogue_gain = 0.0
                self._dialogue_ramp = None
            self._set_music_gain(0.0 if fade_ms else self._music_limit())
            if start:
                try:
                    self.pygame.mixer.music.play(loops, start=start)
                except (self.pygame.error, NotImplementedError):
                    start = 0.0
                    self.pygame.mixer.music.play(loops)
            else:
                self.pygame.mixer.music.play(loops)
            self._music_track = path
            self._music_start = start
            if fade_ms:
                self._music_ramp = (now, fade_ms / 1000, 0.0, self._music_limit())
        except (self.pygame.error, OSError):
            self._music_track = None
            self.notice = f"Music could not start: {path.name}"

    def _play_sfx(self,path,volume=.75):
        mixer = getattr(self.pygame, "mixer", None)
        if mixer is None:return
        err = getattr(self.pygame, "error", OSError)
        try:
            if not mixer.get_init():mixer.init()
            cache = getattr(self, "_sfx_cache", None)
            if cache is None:
                cache = {}
                self._sfx_cache = cache
            key = (id(self.pygame), str(path))
            sound = cache.get(key)
            if sound is None:
                sound = mixer.Sound(str(path))
                cache[key] = sound
            sound.set_volume(volume * self.audio_settings.effects)
            self._last_sfx=sound
            sound.play()
        except (err,OSError):
            pass

    def _play_ui_sfx(self, name: str, volume: float | None = None) -> None:
        if volume is None:
            volume = UI_CUE_VOLUMES.get(name, 0.65)
        self._play_sfx(ASSETS / "audio" / f"{name}.wav", volume=volume)

    def _stop_cavern_music(self) -> None:
        if self.pygame is not None and self.pygame.mixer.get_init():
            self.pygame.mixer.music.fadeout(350)

    def _wheel(self, event: tk.Event) -> None:
        shopping = self.screen == "shop"
        if not shopping and (self.screen != "game" or not self.game_menu.active):
            return
        if getattr(event, "num", None) == 4 or getattr(event, "delta", 0) > 0:
            step = -1
        elif getattr(event, "num", None) == 5 or getattr(event, "delta", 0) < 0:
            step = 1
        else:
            return
        if shopping:
            self._choose_ware(max(0, min(len(self._shop_stock()) - 1, self.shop_selection + step)))
        else:
            self.game_menu.scroll_items(step)

    def _click(self, event: tk.Event) -> None:
        if self.screen == "bunk_rest":
            self.bunk_rest.finish()
            return
        x, y = self.canvas.logical_x(event.x), self.canvas.logical_y(event.y)
        if self.screen == "opening_trail":
            self._activate()
            return
        if self.screen == "route_map":
            self.cordon.close_map()
            return
        if self.screen == "cordon_choice":
            if 288 <= x <= 672 and 410 <= y < 495:
                self.cordon.select(min(1, int((y-410)//42)))
                self.cordon.choose()
            return
        if self.screen == "save_slots":
            self.save_scene.click(x, y)
            return
        if self.screen == "level_choice":
            host = self._scene_host()
            choice = (host.pick_at(x, y) if hasattr(host, "pick_at") else
                      min(1, int((y - 410) // 42)) if 288 <= x <= 672 and 410 <= y < 495 else None)
            if choice is not None:
                host.select(choice)
                host.choose()
            return
        if self.screen == "tomb_seal":
            self.windehus.underground.puzzle.click(x, y)
            return
        if self.screen == "level_scene":
            return
        if self.screen == "tome":
            self.tome.click(int(x), int(y))
            return
        if self.screen == "arms_shop":
            self.arms_shop.click(x, y)
            return
        if self.screen == "shop":
            if 155 <= x < 805 and 149 <= y <= 176:
                width = 650 // len(self._shop_tabs())
                tab = min(len(self._shop_tabs()) - 1, int((x - 155) // width))
                self._change_shop_tab(tab - self.shop_tab)
                return
            rows, spacing = self._shop_rows(), self._shop_row_spacing(self._shop_stock())
            for index, row in rows:
                if 159 <= x <= 801 and abs(y - row) < spacing / 2:
                    if self.shop_selection == index:
                        self._buy_supply()
                    else:
                        self._choose_ware(index)
                    return
            if rows and abs(x - SHOP_SCROLL_X) <= 10:
                for index, row in ((rows[0][0] - 1, rows[0][1]), (rows[-1][0] + 1, rows[-1][1])):
                    if abs(y - row) <= 16 and 0 <= index < len(self._shop_stock()):
                        self._choose_ware(index)
                        break
            return
        if self.screen == "astral":
            self._finish_astral(self.astral_page.click(x, y))
            return
        if self.screen == "battle":
            outcome = self.battle.click(x, y, time.monotonic())
            if outcome:
                self._finish_battle(outcome)
            return
        if self.screen == "game" and self.dialogue.active:
            self._activate()
            return
        if self.screen == "game" and self.game_menu.active:
            action = self.game_menu.click(int(x), int(y))
            if action == "title":
                self._leave_cavern()
            elif action == "sync":
                self._open_sync_book()
            elif action == "tabulae":
                self._open_tabulae()
            elif action == "tome":
                self._open_tome()
            return
        if self.screen == "settings":
            tab_y = SETTINGS_PANEL_TOP + 15
            if tab_y <= y <= SETTINGS_PANEL_TOP + 42:
                if MENU_W / 2 - 160 <= x <= MENU_W / 2 - 6:
                    self._change_settings_tab("display")
                elif MENU_W / 2 + 6 <= x <= MENU_W / 2 + 160:
                    self._change_settings_tab("volume")
                return
            row_count = 2 if self.settings_tab == "volume" else 4
            for index in range(row_count):
                row = _settings_row_y(index)
                if MENU_W / 2 - 159 <= x <= MENU_W / 2 + 159 and abs(y - row) <= 16:
                    self.settings_selection = index
                    if self.settings_tab == "volume":
                        slider_start = MENU_W / 2 + 10
                        slider_end = slider_start + 97
                        if slider_start <= x <= slider_end:
                            channel = "music" if index == 0 else "effects"
                            self._adjust_audio_volume(channel, round((x - slider_start) / (slider_end - slider_start), 2))
                        else:
                            self._draw_settings()
                    else:
                        self._activate()
                    return
        if self.screen != "menu":
            return
        for index in range(len(self.menu_items)):
            row = _menu_row_y(index)
            if MENU_W / 2 - 159 <= x <= MENU_W / 2 + 159 and abs(y - row) <= 19:
                self.selection = index
                self._activate()
                return

    def _start_cavern(self, *, opening: bool = False, from_trail: bool = False) -> None:
        trail_supplies = self.supplies.copy() if from_trail else {}
        if from_trail:
            self.dialogue.clear()
            self.keys.clear()
        self.screen = "game"
        self.root.title("Caldrona Lite · Cavern")
        self.canvas.configure(background=INK)
        self.canvas.delete("all")
        if hasattr(self, "meadow_wind"):
            self.meadow_wind.close()            # the last journey's
        if hasattr(self, "windehus"):
            self.windehus.headwaters.quiet()
            self.windehus.lamp_road.quiet()
            self.windehus.lake.quiet()
        self.gone_ahead = ()
        self.cave = CavernInstance()
        self.cavern_map = self.cave
        self.grassland_map = GrasslandInstance()
        self.field_look = FieldLook(self.root, SCALE)
        self.outdoors = False
        # Windehus counts as outdoors, so the cave's props stay hidden; in_town tells it from the fields.
        self.in_town = False
        self.cave_story = fresh_story()
        if from_trail:
            self.cave_story["trail_search"] = True
        self.opening_intro_active = opening or from_trail
        self.collapse_sound_path = COLLAPSE_SOUND
        self._area_step_latch = False
        self.grass_intro_seen = self.grass_intro_active = False
        self.route_map = self.cordon_open = False
        self.grass_camera = None
        self.merren_shop_pending = False
        self.merren_hint_seen = False
        self.merren_tile = (35, 5)
        self.x, self.y = self.cave.spawn
        if opening or from_trail:
            self.x, self.y = (ENTRY[0] + .5) * TILE, (ENTRY[1] + 1.5) * TILE
        self.direction = "down"
        self.walk_frame = 0
        self.field_step = self.pressed_mid_step = None
        cavern_art = ASSETS / "crystal_cavern"
        self.floor_tiles = [tk.PhotoImage(master=self.root, file=str(cavern_art / f"floor_{i}.png")).zoom(SCALE) for i in range(4)]
        source_walls = [tk.PhotoImage(master=self.root, file=str(cavern_art / f"wall_{i}.png")) for i in range(4)]
        self.wall_tiles = [tile.zoom(SCALE) for tile in source_walls]
        source_rock = [tk.PhotoImage(master=self.root, file=str(cavern_art / f"side_wall_{i}.png")) for i in range(3)]
        # Past the walls the cave is dark, in the mine, the Lower Workings and the lair alike.
        self.cave_dark_tile = tk.PhotoImage(master=self.root, width=TILE * SCALE, height=TILE * SCALE)
        self.cave_dark_tile.put(CAVE_DARK, to=(0, 0, TILE * SCALE, TILE * SCALE))
        self.cave_crease_tile = tk.PhotoImage(master=self.root, width=TILE * SCALE, height=TILE * SCALE)
        self.cave_crease_tile.put(CAVE_CREASE, to=(0, 0, TILE * SCALE, TILE * SCALE))
        self.tall_wall_tiles = [
            _tall_cave_wall(self.root, wall, source_rock[index % len(source_rock)], source_walls[0])
            for index, wall in enumerate(source_walls)
        ]
        def side_wall(source, clockwise):
            # Rotate the actual horizontal wall pixels so color and texture match.
            size = source.width()
            rotated = tk.PhotoImage(master=self.root, width=size, height=size)
            for y in range(size):
                row = []
                for x in range(size):
                    sx, sy = (y, size-1-x) if clockwise else (size-1-y, x)
                    row.append("#%02x%02x%02x" % source.get(sx, sy))
                rotated.put("{" + " ".join(row) + "}", to=(0, y))
            return rotated.zoom(SCALE)
        self.side_wall_tiles = [[side_wall(tile, clockwise) for tile in source_walls[:2]]
                                for clockwise in (False, True)]
        self.side_wall_caps = [
            [_cave_side_cap(tile, self.tall_wall_tiles[0][0], self.cave_dark_tile,
                            floor_on_left=bool(direction))
             for index, tile in enumerate(variants)]
            for direction, variants in enumerate(self.side_wall_tiles)
        ]
        self.wall_end_tiles = {}
        self.wall_corner_tiles = [_cave_corner(self.side_wall_tiles[side][0], self.wall_tiles[0], bool(side)) for side in (0, 1)]
        self.crystal_tiles = [tk.PhotoImage(master=self.root, file=str(cavern_art / f"crystal_lit_{i}.png")).zoom(SCALE) for i in range(4)]
        grass_art = ASSETS / "grassland"
        def grass_image(name):
            return tk.PhotoImage(master=self.root, file=str(grass_art / f"{name}.png")).zoom(SCALE)
        self.fields_ground = tk.PhotoImage(master=self.root, file=str(grass_art / "fields.png"))   # prepare_meadow.py
        self.merren_image = self._load_player("Merren")["down"][0]
        entrance = tk.PhotoImage(master=self.root, file=str(grass_art / "cliff0.png"))
        entrance.put("#20252b", to=(3, 5, 13, 16))
        entrance.put("#20252b", to=(5, 3, 11, 5))
        self.entrance_tile = entrance.zoom(SCALE)
        self.player_frames = self._load_player()
        self.world_frames = {"Retri": self.player_frames, "Temur": self._load_player("Temur"),
                             **{name: self._load_player(name) for name in ("Seren", "Rando", "Larvel")}}
        self.world_outfits = {}
        self.party_trail = PartyTrail(TILE)
        self.stage = Stage(self)
        self.field_leader = "Retri"
        self.encounters = EncounterMeter()
        self.hp, self.potions, self.gold = MAX_HP, MAX_POTIONS, 0
        self.supplies = {"Remedy": 2}
        self.key_items = {}
        for supply, count in trail_supplies.items():
            if supply in KEY_ITEMS:
                self.key_items[supply] = self.key_items.get(supply, 0) + count
            else:
                self.supplies[supply] = self.supplies.get(supply, 0) + count
        self.level, self.xp = 1, 0
        self.party = [member("Retri", RETRI)]
        initialize_research(self.party[0])
        self.analects = {}
        self.materials = {}
        self.materials_sold = {}
        self.trader = traders.MERREN
        self.bazaar_bought = set()
        self.gear_inventory = dict(STARTING_GEAR)
        self.temur_story = "searching" if from_trail else "opening" if opening else "waiting"
        self.temur_tile = (10, 7)
        self.temur_image = self.world_frames["Temur"]["down"][0]
        self.in_chamber = self.boss_intro = self.boss_cleared = self.astral_sync = False
        self.den_boss_pending = False
        self.den_intro_camera = self.shalehorn_shake_started = None
        self.shalehorn_shake = (0, 0)
        self.stone_reveal = False
        self.outer_door, self.inner_door, self.stone_tile = (47, 4), (70, 21), (70, 14)
        self.shalehorn_intro = None
        self.shalehorn_tile = (73, 14)
        self.shalehorn_footprint = boss_footprint(self.shalehorn_tile)
        self.depths_look = DepthsLook(self.root, SCALE)
        self.mine_look = MineLook(self, SCALE)
        self.ore_seams = OreSeams(self, SCALE)
        self.cave_exit_image = self.depths_look.nothing      # the way out is painted into the Depths
        forecourt_gate = tk.PhotoImage(
            master=self.root, file=str(ASSETS / "mine-polish" / "forecourt-gate.png")
        ).zoom(SCALE)
        blue_stone = tk.PhotoImage(master=self.root, file=str(ASSETS / "astral-stone-outlined.png"))
        self.ondastela_frames = load_world_strip(
            self.root, ASSETS / "mine-polish" / "ondastela-pulse.png", SCALE, width=blue_stone.width()
        )
        self.ondastela_frame = 0
        self.quarry_objects = []
        for tile, image, anchor in (
            (self.outer_door, forecourt_gate, "s"),
            (self.inner_door, self.cave_exit_image, "n"),          # prepare_mine.way_back has painted it in the wall
            (self.stone_tile, self.ondastela_frames[0], "center"),
        ):
            item = self.canvas.create_image(0, 0, image=image, anchor=anchor)
            self.quarry_objects.append((tile, image, item))
            if tile == self.stone_tile:
                self.ondastela_item = item
        # Each stone floats over a pedestal, moved by its own energy (stones.py).
        self.stones = {name: FloatingStone(self, ASSETS, SCALE, name, tile, visible) for name, tile, visible in (
            ("ondastela", self.stone_tile, lambda: (self.boss_cleared or self.shalehorn_intro is not None)
             and not self.outdoors and not self._in_den()),
            ("noktakoro", DEN_STONE, self._in_den),
            ("senbranka", SENBRANKA_STAND, lambda: self.in_town and self.windehus.below.inside),
        )}
        boss_art = ASSETS / "overworld-bosses"
        self.shalehorn_world_image = tk.PhotoImage(master=self.root, file=str(boss_art / "shalehorn.png")).zoom(SCALE)
        self.shalehorn_world_item = self.canvas.create_image(
            0, 0, image=self.shalehorn_world_image, anchor="s", state="hidden"
        )
        self.den_door_frames = den_gate(self.root, SCALE)
        self.den_door_item = self.canvas.create_image(0, 0, image=self.den_door_frames[0], anchor="s")
        self.den_gate_web = gate_web(self.root, SCALE)
        self.den_egg_art = [frames[0] for frames in self.depths_look.eggs]
        self.den_light_item = self.canvas.create_image(0, 0, image=self.depths_look.lights[0], state="hidden")
        self.dark_for, self.dark_runs, self.dark_items = None, [], []       # see _keep_the_dark
        self.den_light_shown, self.den_egg_shown = None, {}
        self.den_egg_items = {
            tile: self.canvas.create_image(0, 0, image=self.den_egg_art[pattern], anchor="s", state="hidden")
            for tile, pattern in EGG_SACS.items()
        }
        self.den_soldier = Soldier(self, SCALE)
        den_atlas = tk.PhotoImage(master=self.root, file=str(boss_art / "den-mother.png"))
        self.den_gaze_frames = []
        for frame in range(3):
            size = 2 * TILE
            image = tk.PhotoImage(master=self.root, width=size, height=size)
            image.tk.call(image, "copy", den_atlas, "-from", frame * size, 0, (frame + 1) * size, size)
            self.den_gaze_frames.append(image.zoom(SCALE))
        self.den_spider_item = self.canvas.create_image(
            0, 0, image=self.den_gaze_frames[0], anchor="s", state="hidden"
        )
        self.save_sphere_tile = (47, 6)
        self.save_sphere_frames = [tk.PhotoImage(master=self.root, file=str(ASSETS / "save-shrine-v2" / f"{i}.png")).zoom(SCALE) for i in range(4)]
        self.save_sphere_item = self.canvas.create_image(0, 0, image=self.save_sphere_frames[0], tags="save_sphere")
        self.den_shrine_item = self.canvas.create_image(0, 0, image=self.save_sphere_frames[0],
                                                        state="hidden", tags="save_sphere")
        self.quarry_objects.append((self.save_sphere_tile, self.save_sphere_frames[0], self.save_sphere_item))
        self.interaction_hint = self.canvas.create_text(
            0, 0, fill="#a2c4cb", font=self._font(14), state="hidden", tags="world_interaction"
        )
        self.chest_tile = (12, 5)
        self.chest_open = False
        self.chest_images = [tk.PhotoImage(master=self.root, file=str(ASSETS / "mine" / name)).zoom(SCALE)
                             for name in ("lockbox-closed.png", "lockbox-open.png")]
        self.den_chest_items = {tile: self.canvas.create_image(0, 0, state="hidden") for tile in DEN_CHESTS}
        self.field_chest_items = {tile: self.canvas.create_image(0, 0, state="hidden", tags=("field_chest",))
                                  for tile in OLD_CITY_CHESTS}
        if not hasattr(self, "battle"):
            self.battle = BattleScene(self.canvas, self._font, ASSETS,
                                      lambda: self.dialogue.portrait(RETRI_PORTRAIT, RETRI_PORTRAIT_REGION))
            self.battle.member_portrait = self.game_menu.party_portrait
            self.battle.play_sfx = self._play_ui_sfx
            self.battle.level_roster = lambda: self.party
            self.battle_transition = BattleTransition(self.canvas)
            self.feather_image = tk.PhotoImage(master=self.root, file=str(ASSETS / "battle" / "feather-v2.png")).zoom(3)
        self.chunk_cache: dict[tuple[int, int], tk.PhotoImage] = ChunkCache(self.canvas)
        self.chunk_items: dict[tuple[int, int], int] = {}
        self._departure = None
        self.world_camera = (0.0, 0.0)
        self.player_item = self.canvas.create_image(0, 0, anchor="center", tags=("player", "world_party"))
        self.follower_items = []
        self.field_followers = {}
        self.temur_item = self.canvas.create_image(0, 0, image=self.temur_image, tags=("temur",))
        self.chest_item = self.canvas.create_image(0, 0, image=self.chest_images[0], tags=("chest",))
        self.merren_item = self.canvas.create_image(0, 0, image=self.merren_image, state="hidden")
        self.merren_stall_image = tk.PhotoImage(master=self.root, file=str(ASSETS / "chest-closed.png")).zoom(SCALE)
        self.merren_stall = self.canvas.create_image(0, 0, image=self.merren_stall_image, state="hidden")
        self.grass_temur_item = self.canvas.create_image(0, 0, image=self.temur_image, state="hidden")
        self.drawn_player_frame = None
        self.held_direction: str | None = None
        self.next_step_at = 0.0
        self.location_label = self.canvas.create_text(18, VIEW_H*SCALE-18, anchor="sw", fill="#e1e2d6",
                                font=self._font(16), text="Sunrest Excavation",
                                tags=("hud",))
        self.cave_objective = self.canvas.create_text(
            18, 18, anchor="nw", fill="#e1e2d6", font=self._font(16), tags=("hud",)
        )
        self.mine_story = CaveStory(self, ASSETS, SCALE)
        self.side_drift = SideDrift(self, ASSETS, SCALE)
        self.riding = riding.Riding(self, ASSETS)
        self.roost = roost.Roost(self, ASSETS)
        self.drovers_gate = DroversGate(self, ASSETS)
        self.lower_workings = LowerWorkings(self, ASSETS, SCALE)
        self.windehus = WindehusTown(self, ASSETS, SCALE)
        self.arms_shop = arms.ArmsShop(self)
        # A visible speaker turns when its first dialogue page appears.
        self.dialogue_actors = {
            MINER_NAME.casefold(): (self.mine_story.items["miner"], MINER,
                                    self._npc_faces("miner", self.mine_story.images["miner-down"])),
            "merren": (self.merren_item, self.merren_tile, self._npc_faces("merren", self.merren_image)),
        }
        temur_faces = self._npc_faces("temur", self.temur_image)
        self.dialogue_actors["temur"] = (self.temur_item, self.temur_tile, temur_faces)
        if from_trail:
            self.mine_story.prepare_larvel()
        self.korward_faces = {direction: poses[0] for direction, poses in self._load_player("Korward").items()}
        self.cordon_art = {name: grass_image(f"fence-{name}") for name in Cordon.ART}
        self.cordon = Cordon(self, self.cordon_art, SCALE, self.korward_faces)
        self.letter = RidgeLetter(self)
        self.stone_warning = StoneWarning(self)
        self.emeric = emeric.Emeric(self, ASSETS, SCALE)
        self.river = FieldRiver(self, ASSETS, SCALE)
        self.meadow_wind = meadow_wind(self, SCALE, (VIEW_W, VIEW_H))
        self.ruins = FieldRuins(self, ASSETS, SCALE, lambda path: tk.PhotoImage(
            master=self.root, file=str(path)).zoom(SCALE))
        self.dialogue_actors["korward"] = (self.cordon.guard, KORWARD, self.korward_faces)
        self.sentry = Sentry(self, self._load_player("Sentry"), SCALE)
        self.grass_temur_actor = (self.grass_temur_item, (33, 4), temur_faces)
        self._update_world(force=True)
        self._begin_gameplay_music()
        if self.opening_intro_active:
            self.mine_story.open_at_entrance()

    @property
    def save_directory(self):
        return SAVE_DIRECTORY

    def _open_save_slots(self, mode):
        self.save_scene = SaveMenu(self, mode)

    def _facing_tile(self) -> tuple[int, int]:
        dx, dy = DIRECTIONS[self.direction]
        x, y = self._world_tile()
        return x + dx, y + dy

    def _world_tile(self) -> tuple[int, int]:
        return int(self.x // TILE), int(self.y // TILE)

    def _interact_save_sphere(self):
        shrine = DEN_SHRINE if self._in_den() else self.save_sphere_tile
        if self.outdoors or self.in_chamber or self._facing_tile() != shrine:
            return False
        self._open_save_slots("save")
        return True

    def _load_journey(self, state):
        validate_save(state)
        area = GrasslandInstance() if state["outdoors"] else CavernInstance()
        story=state.get("cave_story",old_story())
        saved_tile = (int(state["x"] // TILE), int(state["y"] // TILE))
        if not state["outdoors"] and saved_tile in DEN_FLOOR and (state["in_chamber"] or not story.get("den_unsealed")):
            raise SaveError("This save has an invalid den location.")
        den_rock = (set(EGG_SACS) | set(DEN_CHESTS) | set(DEN_SOLDIER) | {DEN_SHRINE} | DEN_STONE_TILES | DEN_NEST_FOOTPRINT
                    | set(DEN_SILK_WALLS) | (set() if story.get("den_cleared") else SANCTUM))
        dug = (not state["outdoors"]
               and DUG_BOX[0] <= saved_tile[0] < DUG_BOX[2] and DUG_BOX[1] <= saved_tile[1] < DUG_BOX[3]
               and saved_tile not in area.public_floor and saved_tile not in (DEN_DOOR, DEN_APPROACH))
        if (not state["outdoors"] and not state["in_chamber"] and story.get("den_unsealed") and dug
                and (saved_tile not in DEN_FLOOR or saved_tile in den_rock)):
            # Saved where the Depths were dug differently: wake by the lair's shrine.
            state = dict(state, x=(DEN_SHRINE[0] + .5) * TILE, y=(DEN_SHRINE[1] + 1.5) * TILE)
        if not state["outdoors"] and story["entrance_collapsed"]:area.blocked.add(ENTRY)
        below = state.get("below") in ("waterway", "towpath", "tomb", "hushwood", "headwaters", "glasshouse", "lamp_road", "lake", "city", "drovers", "mill_road")
        tomb_written = dict(story.get("tomb") or {})        # as it was, before anything reads it and brings it up to date
        if below:
            # Load as if from the fields; the town takes the party down once everything is in place.
            state = dict(state, x=32.5*TILE, y=3.5*TILE)
        if state["outdoors"] and not below and (saved_tile in FENCE | RIDGE | RUINS | DEEP_WATER | WOODS_BLOCKED
                                                | set(OLD_CITY_CHESTS) | roost.Roost.tiles("fields")
                                                or saved_tile == KORWARD
                                  or saved_tile == GATE and not state.get("cordon_open", False)):
            target = min(area.floor - {GATE}, key=lambda p: (abs(p[0]-saved_tile[0])+abs(p[1]-saved_tile[1]), p))
            state = dict(state, x=(target[0]+.5)*TILE, y=(target[1]+.5)*TILE)
        if not area.walkable(state["x"],state["y"]):
            tile=(int(state["x"]//TILE),int(state["y"]//TILE))
            if state["outdoors"] or tile not in area.legacy_floor:
                raise SaveError("This save has an invalid location.")
            target=min(area.floor-area.blocked,key=lambda p:(abs(p[0]-tile[0])+abs(p[1]-tile[1]),p[1],p[0]))
            state=dict(state,x=(target[0]+.5)*TILE,y=(target[1]+.5)*TILE)
        self._start_cavern()
        self.dialogue.clear()
        self.opening_intro_active=False
        self.cave_story=dict(fresh_story(), **story)
        self.cave_story["black_stone_attuned"] = story.get(
            "black_stone_attuned", story.get("black_stone_claimed", False)
        )
        self.cave_story.pop("black_stone_claimed", None)
        self.cave_story["depths_chests"] = list(self.cave_story["depths_chests"])
        self.cave_story["field_chests"] = list(self.cave_story["field_chests"])
        self.cave_story["inspected"] = list(story["inspected"])
        if "workings" in story:
            self.cave_story["workings"] = deepcopy(story["workings"])
            if self.lower_workings.stage == "complete":
                self.cave_story["entrance_collapsed"] = True      # saved when there was a way through here to the refuge
        if "waterway" in story:
            self.cave_story["waterway"] = deepcopy(story["waterway"])
        gates.catch_up(self.cave_story)
        late = odras_flute.catch_up(self.cave_story)
        for key in SAVE_FIELDS:
            setattr(self, key, state[key])
        if self.temur_story == "waiting" and self.cave_story["trail_search"] and self.boss_cleared:
            self.mine_story.place_hollow_temur()
        self.key_items = dict(state.get("key_items") or {})
        # Older saves kept Pitch Torches in the supply pouch.
        self.supplies = dict(self.supplies)
        for name in KEY_ITEMS:
            count = self.supplies.pop(name, 0)
            if count:
                self.key_items[name] = self.key_items.get(name, 0) + count
        self.field_leader = state.get("field_leader", "Retri")
        self.route_map = state.get("route_map", False)
        self.cordon_open = state.get("cordon_open", False)
        home = self.cave_story.get("brother_home")
        for person in (*self.party, *((home,) if home else ())):
            if current_job(person) == RIQIZAURKEIS:
                person["job"] = RIQIZAURKEIS
            rename_researched(person)
            initialize_research(person)
            remember(person)
            settle(person, BASE[person["name"]])
            if person["hp"] <= 0:
                person.pop("ailments", None)
                person.pop("crescendo_charge", None)
        if self.temur_story == "declined" or self.temur_story == "waiting" and self.outdoors:
            # Older journeys could leave him behind. He has caught them up.
            self._recruit(enlist(self.party, "Temur", TEMUR, {}))
            self.temur_story = "joined"
        own_what_is_worn(self.party, self.gear_inventory)
        self.bazaar_bought = set(state["bazaar_bought"])
        self.encounters.steps_left = state["encounter_steps"]
        self.cave = self.grassland_map if self.outdoors else self.cavern_map
        self.hp = self.party[0]["hp"]
        self.level, self.xp = self.party[0]["level"], self.party[0]["xp"]
        self.canvas.itemconfigure(self.chest_item, image=self.chest_images[int(self.chest_open)])
        self.chunk_cache.clear()
        self.keys.clear(); self.pad_keys.clear()
        self.held_direction = None
        self.next_step_at = time.monotonic() + .25
        self._update_world(force=True)
        self.mine_story.rescue_temur()
        if state.get("below") == "towpath":
            self.windehus.resume_east(saved_tile, self.direction)
        elif state.get("below") == "tomb":
            self.windehus.resume_tomb(self.windehus.tomb.map.moved(saved_tile, tomb_written), self.direction)
        elif state.get("below") == "hushwood":
            self.windehus.resume_hushwood(saved_tile, self.direction)
        elif state.get("below") == "headwaters":
            self.windehus.resume_headwaters(saved_tile, self.direction)
        elif state.get("below") == "glasshouse":
            self.windehus.resume_glasshouse(saved_tile, self.direction)
        elif state.get("below") == "lamp_road":
            self.windehus.resume_lamp_road(saved_tile, self.direction)
        elif state.get("below") == "lake":
            self.windehus.resume_lake(saved_tile, self.direction)
        elif state.get("below") == "city":
            self.windehus.resume_city(saved_tile, self.direction)
        elif state.get("below") == "drovers":
            self.windehus.resume_west(saved_tile, self.direction)
        elif state.get("below") == "mill_road":
            self.windehus.resume_road(saved_tile, self.direction)
        elif below:
            self.windehus.resume_below(saved_tile, self.direction)
        elif self.outdoors or self._in_den():
            self._start_area_music()
        if late and not self.dialogue.active:
            self.dialogue.show([DialogueLine(*line) for line in late])

    def _supply_inventory(self):
        return {name: self.potions if name == "Potion" else self.supplies.get(name, 0)
                for name in supply_names(self.supplies, self.potions)}

    def _key_inventory(self):
        return {name: count for name, count in self.key_items.items() if count}

    def _loot_inventory(self):
        owned = {}
        for name in BAZAAR_MATERIALS:
            count = self.materials.get(name, 0)
            if count:
                owned[name] = count
        for name, count in self.materials.items():
            if count and name not in owned:
                owned[name] = count
        for name in ANALECTS:
            count = self.analects.get(name, 0)
            if count:
                owned[name] = count
        return owned

    def _use_menu_item(self, name, member):
        if not self._supply_inventory().get(name):
            return f"No {name} left."
        used, message = apply_supply(name, member, member.get("ailments"))
        if used and not member.get("ailments"):member.pop("ailments",None)
        if used:
            if name == "Potion":
                self.potions -= 1
            else:
                self.supplies[name] -= 1
            if member["name"] == "Retri":
                self.hp = member["hp"]
            self._play_ui_sfx("item-use")
            self._place_player(self.world_camera)
        else:
            self._play_ui_sfx("ui-denied")
        return message

    def _gear_changed(self, member):
        if member["name"] == "Retri":
            self.hp = member["hp"]

    def _recruit(self, member):
        if not any(p["name"] == member["name"] for p in self.party):
            member.setdefault("level", 1)
            member.setdefault("xp", 0)
            initialize_research(member)
            member["active"] = sum(p.get("active", True) for p in self.party) < FIGHTERS
            self.party.append(member)

    gone_ahead = ()                                 # whoever has gone on without the others, and isn't walking with them

    def _field_party(self):
        if self.grass_intro_active:
            return self.party[:1]
        return [person for person in field_order(self.party, self.field_leader) if person["name"] not in self.gone_ahead]

    def _set_field_leader(self, name):
        self.field_leader = name
        self._place_player(self.world_camera)

    def _open_tome(self):
        self.tome = TomeScene(self.canvas, self._font, self.game_menu.party_portrait)
        self.screen = "tome"
        self.tome.start(self.party, self.analects)

    def _open_astral(self, reveal=False, *, stone=BLUE_STONE):
        """Before a stone, to choose there."""
        self._astral_ready()
        self.astral_page = self.astral_scene
        self.astral_scene.start(self.party, time.monotonic(), reveal=reveal, stone=stone,
                                undoing=emeric.undoing(self.cave_story))

    def _open_sync_book(self):
        """From the menu, to read about the stones found so far."""
        self._astral_ready()
        if not hasattr(self, "sync_book"):
            self.sync_book = SyncBook(self.astral_scene, ASSETS)
        self.astral_page = self.sync_book
        self.sync_book.start(self.party, found_stones(self), time.monotonic(),
                             red_named=bool(self.cave_story.get("call_stone_lead")))

    def _open_tabulae(self):
        """From the menu: every creature met so far."""
        self._astral_ready()
        if not hasattr(self, "tabulae"):
            self.tabulae = tabulae.Tabulae(self, ASSETS)
        self.astral_page = self.tabulae
        self.tabulae.start(time.monotonic())

    def _astral_ready(self):
        if not hasattr(self, "astral_scene"):
            self.astral_scene = AstralScene(self.canvas, self._font, ASSETS)
            self.astral_scene.app = self
        if self.game_menu.active:
            self.game_menu.close()
        self.keys.clear()
        self.held_direction = None
        self._astral_direction_armed = False
        self.screen = "astral"

    def _touch_blue_stone(self):
        first_contact = not self.astral_sync
        self.astral_sync = True
        # Attunement travels with each member in the saved party.
        for person in self.party:
            if person.get("attuned_stone") not in (NOKTAKORO, SENBRANKA):
                attune(person, BLUE_STONE)
        self._open_astral(reveal=first_contact)

    def _interact_white_stone(self):
        if not self.windehus.below.at_stone(self._facing_tile()):
            return False
        first_contact = not self.cave_story["white_stone_seen"]
        self.cave_story["white_stone_seen"] = True
        self._open_astral(reveal=first_contact, stone=SENBRANKA)
        return True

    def _finish_astral(self, result):
        if result == "close":
            self.screen = "game"
            self.keys.clear()
            self.held_direction = None
            self.next_step_at = time.monotonic() + 0.25

    def _interact_quarry(self):
        if self.outdoors or self._in_den():
            return False
        tile = self._facing_tile()
        if tile == self.outer_door:
            self.chunk_cache.clear()
            self.in_chamber = True
            if not self.boss_cleared:
                self.shalehorn_intro = ShalehornIntro(self, SCALE)
                self.shalehorn_intro.start()
            else:
                self.x, self.y = 70.5*TILE, 17.5*TILE
                self.direction = "up"
                self._update_world(force=True)
                self.mine_story.rescue_temur()
        elif tile == self.inner_door:
            self.chunk_cache.clear()
            self.in_chamber = False
            x, y = self.outer_door
            self.x, self.y = (x + .5) * TILE, (y + 1.5) * TILE
            self.direction = "down"
            self._update_world(force=True)
        elif tile == self.stone_tile or (not self.boss_cleared and tile in self.shalehorn_footprint):
            if not self.boss_cleared:
                self._meet_shalehorn()
            else:
                if self.stone_warning.owed():
                    self.stone_warning.give(self._touch_blue_stone)
                else:
                    self._touch_blue_stone()
        else:
            return False
        return True

    def _in_den(self):
        return not self.outdoors and self._world_tile() in DEN_FLOOR

    def _start_den_intro(self, tile, now):
        if self.outdoors or tile not in BROOD_CHAMBER or self.cave_story["den_cleared"]:
            return False
        self.screen = "den_intro"
        self.den_intro_started = now
        self.den_intro_origin = self.den_intro_camera = self.world_camera
        x, y = DEN_NEST
        self.den_intro_goal = self._center_camera((x + 1) * TILE, y * TILE)
        self.den_intro_gaze = 0
        self.direction = facing((self.x, self.y), ((x + 1) * TILE, y * TILE), self.direction)
        self.walk_frame = 0
        self.keys.clear()
        self.held_direction = None
        self._update_world()
        return True

    def _update_den_intro(self, now):
        elapsed = now - self.den_intro_started
        progress = min(1, max(0, elapsed / .58))
        ease = progress * progress * (3 - 2 * progress)
        camera = tuple(round((start + (end - start) * ease) * SCALE) / SCALE
                       for start, end in zip(self.den_intro_origin, self.den_intro_goal))
        if camera != self.den_intro_camera:
            self.den_intro_camera = camera
            self._update_world()
        gaze = 2 if elapsed >= .76 else 1 if elapsed >= .52 else 0
        if gaze != self.den_intro_gaze:
            self.den_intro_gaze = gaze
            self.canvas.itemconfigure(self.den_spider_item, image=self.den_gaze_frames[gaze])
        if elapsed >= DEN_INTRO_SECONDS:
            self._begin_battle(now, den_boss=True)

    def _interact_den(self):
        if self.outdoors:
            return False
        current = self._world_tile()
        target = self._facing_tile()
        if target == DEN_DOOR and current in (DEN_ENTRY, DEN_APPROACH):
            if not self.cave_story["den_unsealed"]:
                if self.key_items.get("Pitch Torch", 0) > 0:
                    self.key_items["Pitch Torch"] -= 1
                    self.cave_story["den_unsealed"] = True
                    self._update_world(force=True)
                    self.dialogue.show([DialogueLine(
                        "Retri", "The torch takes. Silk burns away from the rock. The seal goes dark.")])
                    return True
                self.dialogue.show([
                    DialogueLine("Retri", "Silk binds the gate to the rock. It won't budge."),
                    DialogueLine("Retri", "Maybe fire would loosen it."),
                ])
                return True
            entering = current == DEN_APPROACH
            x, y = DEN_ENTRY if entering else DEN_APPROACH
            self.x, self.y = (x + .5) * TILE, (y + .5) * TILE
            self.encounters.reset()
            self.chunk_cache.clear()
            self._update_world(force=True)
            self._start_area_music()
        elif not self._in_den():
            return False
        elif target in DEN_SILK_WALLS and not self.cave_story["den_cleared"]:
            self.dialogue.show([DialogueLine("Retri", "The silk pulls tight each time she moves.")])
        elif target in DEN_STONE_TILES and self.cave_story["den_cleared"]:
            first_contact = not self.cave_story["black_stone_attuned"]
            if first_contact:
                self.cave_story["black_stone_attuned"] = True
                for person in self.party:
                    initialize_research(person)
                    person["rp"] += 4
            self._open_astral(reveal=first_contact, stone=NOKTAKORO)
        elif target in DEN_CHESTS:
            key, rewards = DEN_CHESTS[target]
            opened = self.cave_story["depths_chests"]
            if key in opened:
                message = "The chest is empty."
            else:
                rewards = arms.with_find(self, key, rewards)
                for item, count in rewards:
                    self._receive_loot(item, count)
                opened.append(key)
                self.canvas.itemconfigure(self.den_chest_items[target], image=self.chest_images[1])
                message = "  ·  ".join(item_gain_text(loot_name(item), count) for item, count in rewards)
            self.dialogue.show([DialogueLine("", message)])
        elif target in EGG_SACS:
            self.dialogue.show([DialogueLine("Retri", "The silk is warm. Something's moving inside.")])
        else:
            return self.den_soldier.interact(target)
        return True

    def _npc_faces(self, name, front):
        frames = self.world_frames["Temur"] if name == "temur" else self._load_player(
            "Theo" if name == "miner" else name.title())
        return {direction: front if direction == "down" else poses[0]
                for direction, poses in frames.items()}

    def _face_dialogue_speaker(self, speaker):
        if not hasattr(self, "dialogue_actors"):
            return
        key = speaker.casefold()
        follower = self.field_followers.get(key)
        if follower is not None:
            if self.riding.mounted():                # they talk from the saddle
                return
            item, member, (x, y, direction) = follower
            turn = facing((x, y), (self.x, self.y), direction)
            self.canvas.itemconfigure(item, image=self._field_costume(member)[turn][0])
            return
        actor = self.grass_temur_actor if key == "temur" and self.outdoors else self.dialogue_actors.get(key)
        if actor is None:
            return
        item, tile, frames = actor
        if self.canvas.itemcget(item, "state") == "hidden":
            return
        dx = self.x / TILE - (tile[0] + .5)
        dy = self.y / TILE - (tile[1] + .5)
        if abs(dx) > abs(dy):
            direction = "right" if dx > 0 else "left"
        else:
            direction = "down" if dy >= 0 else "up"
        self.canvas.itemconfigure(item, image=frames[direction])

    def _interact_merren(self):
        if not self.outdoors:
            return False
        if self._facing_tile() != self.merren_tile:
            return False
        self.merren_shop_pending = True
        if self.cave_story.get("call_stone_lead") and not self.cave_story.get("merren_stranger"):
            # Whoever Merren saw going in, the day the cave came down, it wasn't Retri or Temur.
            self.cave_story["merren_stranger"] = True
            lines = [("Merren", "I've been thinking. That day, I said I saw somebody go into the cave."),
                     ("Merren", "But you two came from the ridge side. So that wasn't either of you."),
                     ("Retri", "No. It wasn't."),
                     ("Merren", "Tall. Grey hood. Bought a can of lamp oil and a bun, and thanked me by name. I never gave my name."),
                     ("Merren", "Then up the hill, calm as you like, with the whole thing shaking. And paid with this."),
                     ("", "Merren holds up a Sunrest silver. Somebody has scored one clean slash across the face of it."),
                     ("Merren", "I keep meaning to spend it. I don't like to.")]
            if any(p["name"] == "Seren" for p in self.party):
                lines.append(("Seren", "A bun. That's her."))
            self.dialogue.show([DialogueLine(*line) for line in lines])
            return True
        if brothers.along(self, "Rando") and not self.cave_story.get("merren_haggled"):
            self.cave_story["merren_haggled"] = True
            self.dialogue.show([DialogueLine(*line) for line in (
                ("Merren", "Rando. No."),
                ("Rando", "I haven't said anything."),
                ("Merren", "You've got the face on."),
                ("Rando", "It's a hard road, Merren, and these are the people who dug my brother's crew out. I'd hate to think what they paid you for a potion."),
                ("Merren", f"...{brothers.DISCOUNT} off. Everything. And if Korward asks, it was twenty more."),
                ("Rando", "You're a saint. I tell everybody."))])
            return True
        if not self.merren_hint_seen:
            self.merren_hint_seen = True
            text = ("Your companion doesn't talk much. Usually means he knows more than he says."
                    if any(p['name'] == 'Temur' for p in self.party) else
                    "Been hearing sounds from that cave for days. Now I'm not so sure it's shifting stone.")
        else:
            text = "Good to see you again. Need anything for the road?"
        self.dialogue.show([DialogueLine("Merren", text)])
        return True

    def _interact_sentry(self):
        if not self.outdoors or self.in_town or not self.sentry.blocks(self._facing_tile()):
            return False
        self.keys.clear()
        self.held_direction = None
        self.sentry.talk()
        return True

    def _interact_field_chest(self):
        """The old city's chests, in the ruins south of the road."""
        target = self._facing_tile()
        if not self.outdoors or self.in_town or target not in OLD_CITY_CHESTS:
            return False
        key, rewards = OLD_CITY_CHESTS[target]
        opened = self.cave_story["field_chests"]
        if key in opened:
            message = "The chest is empty."
        else:
            for item, count in rewards:
                self._receive_loot(item, count)
            opened.append(key)
            self.canvas.itemconfigure(self.field_chest_items[target], image=self.chest_images[1])
            self._play_ui_sfx("item-found")
            message = "  ·  ".join(item_gain_text(loot_name(item), count) for item, count in rewards)
        self.dialogue.show([DialogueLine("", message)])
        return True

    def _draw_field_chests(self, camera):
        visible = self.outdoors and not self.in_town
        opened = self.cave_story["field_chests"]
        cx, cy = camera
        for tile, item in self.field_chest_items.items():
            if visible:
                self.canvas.coords(item, ((tile[0] + .5) * TILE - cx) * SCALE, ((tile[1] + .5) * TILE - cy) * SCALE)
                self.canvas.itemconfigure(item, image=self.chest_images[int(OLD_CITY_CHESTS[tile][0] in opened)])
            self.canvas.itemconfigure(item, state="normal" if visible else "hidden")
        if visible:
            self.canvas.tag_lower("field_chest", "world_party")

    def _interact_woods(self):
        """The watch's fence across the old trail east, and the waystone at the fork."""
        if not self.outdoors or self.in_town:
            return False
        target = self._facing_tile()
        if TRAIL_FENCE and target == TRAIL_FENCE and not self.sentry.open:
            lines = [DialogueLine("", "A notice is nailed to the fence: EAST TRAIL CLOSED BY ORDER OF THE WINDEHUS WATCH."),
                     DialogueLine("Retri", "The watchman can pull the bar. Let's find him." if self.cave_story.get("call_stone_lead")
                                  else "Not our road, then. Windehus is back west along the road.")]
        elif WAYSTONE and target == WAYSTONE:
            lines = [DialogueLine("", "The waystone reads: WINDEHUS, west along the road, then north."),
                     DialogueLine("", "Scratched in underneath: EAST TRAIL SHUT.")]
        else:
            return False
        self.keys.clear()
        self.held_direction = None
        self.dialogue.show(lines)
        return True

    def _interact_korward(self):
        if not self.outdoors:
            return False
        target = self._facing_tile()
        if target != KORWARD and (target != GATE or self.cordon_open):
            return False
        self.keys.clear()
        self.held_direction = None
        self.cordon.talk()
        return True

    def _open_shop(self, trader):
        self.trader = trader
        self.screen = "shop"
        self.keys.clear()
        self.held_direction = None
        self.shop_tab = 0
        self.shop_selection = 0
        self.shop_scroll = 0
        self.shop_feedback = ""
        self.shop_direction = None
        self.shop_repeat_at = 0.0
        self._draw_shop()

    def _shop_tabs(self):
        tabs = ["SUPPLIES"]
        if self.trader.buys:
            tabs.append("SELL LOOT")
        if self.trader.bazaar:
            tabs.append(self.trader.shelf)
        if self.trader.trades_gear:
            tabs.append("WEAPONS")
        return tuple(tabs)

    def _sell_stock(self):
        stock = dict(self.trader.buys)
        if self.trader.trades_gear:
            for item_id in self.gear_inventory:
                item = item_for(item_id)
                if item and available_count(self.gear_inventory, self.party, item_id):
                    stock[item_id] = gear_sell_price(item)
        return stock

    def _weapon_stock(self):
        jobs = []
        for person in self.party:
            job = person.get("job")
            if job and job not in jobs:
                jobs.append(job)
        prices = weapon_shop_prices()
        return {item_id: prices[item_id] for item_id in weapon_shop_ids(jobs) if item_id in prices}

    def _shop_stock(self):
        tab = self._shop_tabs()[self.shop_tab]
        if tab == "SELL LOOT":
            return self._sell_stock()
        if tab == self.trader.shelf:
            return self.trader.bazaar
        if tab == "WEAPONS":
            return self._weapon_stock()
        return self.trader.supplies

    @staticmethod
    def _shop_row_spacing(stock):
        return 20 if len(stock) > 6 else 25 if len(stock) > 5 else 32 if len(stock) > 4 else 39

    def _shop_rows(self):
        """The wares in view and how far down each is. The list only moves when the choice would be out of sight,
        so a second click on a row is always for the same thing as the first."""
        stock = self._shop_stock()
        start = max(self.shop_selection - SHOP_ROWS + 1, min(self.shop_scroll, self.shop_selection))
        self.shop_scroll = start = max(0, min(start, len(stock) - SHOP_ROWS))
        spacing = self._shop_row_spacing(stock)
        return [(index, 214 + (index - start) * spacing) for index in range(start, min(len(stock), start + SHOP_ROWS))]

    def _choose_ware(self, index):
        if index != self.shop_selection:
            self._play_ui_sfx("ui-move")
        self.shop_selection = index
        self.shop_feedback = ""
        self._draw_shop()

    def _change_shop_tab(self, step):
        tabs = self._shop_tabs()
        new_tab = (self.shop_tab + step) % len(tabs)
        if new_tab != self.shop_tab:
            self._play_ui_sfx("ui-tab")
        self.shop_tab = new_tab
        self.shop_selection = 0
        self.shop_scroll = 0
        others = any(count and name in BAZAAR_MATERIALS and name not in self.trader.buys for name, count in self.materials.items())
        self.shop_feedback = self.trader.elsewhere if self.shop_tab == 1 and others else ""
        self._draw_shop()

    def _asking_price(self, price):
        """What this trader wants for something. Rando can talk Merren down."""
        return brothers.asking_price(self, price) if self.trader.haggles else price

    def _bazaar_unlocked(self, key):
        if (key == "pickpocket_dirk" and self.materials_sold.get("Brood Silk", 0) >= 1
                and self.materials_sold.get("Spider Silk", 0) >= 4):
            return True
        return all(self.materials_sold.get(material, 0) >= count
                   for material, count in self.trader.bazaar[key][1].items())

    def _receive_loot(self, key, count):
        if key == "Potion":
            self.potions += count
            return
        if key in ANALECTS:
            inventory = self.analects
        elif key in BAZAAR_MATERIALS:
            inventory = self.materials
        elif key in KEY_ITEMS:
            inventory = self.key_items
        elif key in SUPPLIES or key in RARE_SUPPLIES:
            inventory = self.supplies
        elif item_for(key) is not None:
            inventory = self.gear_inventory
        else:
            raise ValueError(f"Unknown loot item: {key}")
        inventory[key] = inventory.get(key, 0) + count

    def _draw_shop(self):
        c, tag, trader = self.canvas, "shop", self.trader
        c.delete(tag)
        c.create_rectangle(132, 90, 828, 467, fill="#101625", outline=GOLD, width=3, tags=tag)
        c.create_text(159, 117, text=trader.title, anchor="w", fill=GOLD,
                      font=self._font(25, True), tags=tag)
        c.create_text(801, 117, text=f"{self.gold} GOLD", anchor="e", fill=GOLD,
                      font=self._font(22), tags=tag)
        if trader.haggles and brothers.along(self, "Rando") and self.shop_tab != 1:
            c.create_text(600, 118, text=f"RANDO'S PRICE: {brothers.DISCOUNT}% OFF", anchor="e", fill="#80eaf5",
                          font=self._font(15), tags=tag)
        tabs = self._shop_tabs()
        tab = tabs[self.shop_tab]
        width = 650 // len(tabs)
        for i, label in enumerate(tabs):
            x = 155 + width * i
            active = i == self.shop_tab
            c.create_rectangle(x, 149, x + width - 4, 176, fill="#242181" if active else "#192137",
                               outline="#63829a", tags=tag)
            c.create_text(x + (width - 4) // 2, 162, text=label, fill=GOLD if active else CREAM,
                          font=self._font(16), tags=tag)
        for x, title in ((689, "PRICE"), (796, "OWNED")):
            c.create_text(x, 187, text=title, anchor="e", fill=MUTED, font=self._font(14), tags=tag)
        stock = self._shop_stock()
        if stock:
            self.shop_selection = min(self.shop_selection, len(stock) - 1)
        spacing = self._shop_row_spacing(stock)
        small = 4 if len(stock) > 6 else 0
        rows, wares = self._shop_rows(), tuple(stock.items())
        if len(rows) < len(wares):                           # a long list shows how much more there is, as the Items menu does
            top, bottom = rows[0][1], rows[-1][1]
            for more, y, arrow in ((rows[0][0] > 0, top, "▲"), (rows[-1][0] < len(wares) - 1, bottom, "▼")):
                if more:
                    c.create_text(SHOP_SCROLL_X, y, text=arrow, fill="#8edce8", font=self._font(14), tags=tag)
            top, span = top + 14, bottom - top - 28
            c.create_rectangle(SHOP_SCROLL_X-2, top, SHOP_SCROLL_X+2, top+span, fill="#1e235f", outline="#585f94", tags=tag)
            thumb = span * len(rows) // len(wares)
            top += (span - thumb) * rows[0][0] // (len(wares) - len(rows))
            c.create_rectangle(SHOP_SCROLL_X-2, top, SHOP_SCROLL_X+2, top+thumb, fill="#8edce8", outline="", tags=tag)
        for i, y in rows:
            key, offer = wares[i]
            selected = self.shop_selection == i
            if selected:
                c.create_rectangle(155, y-spacing//2+1+small//2, 805, y+spacing//2-1+small//2,
                                   fill="#242181", outline="#83b7d5", tags=tag)
                c.create_text(175, y, text="▶", fill=CREAM, font=self._font(18), tags=tag)
            c.create_text(198, y, text=loot_name(key), anchor="w", fill=GOLD if selected else CREAM,
                          font=self._font(22 - small), tags=tag)
            if tab == "SELL LOOT":
                price = str(offer)
                owned = (self.materials.get(key, 0) if key in BAZAAR_MATERIALS
                         else self.gear_inventory.get(key, 0))
            elif tab == trader.shelf:
                price = "SOLD" if key in self.bazaar_bought else str(self._asking_price(offer[0])) if self._bazaar_unlocked(key) else "LOCKED"
                owned = self.gear_inventory.get(key, 0)
            elif tab == "WEAPONS":
                price, owned = str(self._asking_price(offer)), self.gear_inventory.get(key, 0)
            else:
                owned_map = self._key_inventory() if key in KEY_ITEMS else self._supply_inventory()
                price, owned = str(self._asking_price(offer[0])), owned_map.get(key, 0)
            c.create_text(689, y, text=price, anchor="e", fill=CREAM,
                          font=self._font(20 - small // 2), tags=tag)
            c.create_text(796, y, text=str(owned), anchor="e", fill=CREAM,
                          font=self._font(20 - small // 2), tags=tag)
        if not stock:
            c.create_text(159, 367, text="Nothing in stock.", anchor="w", fill=CREAM,
                          font=self._font(17), tags=tag)
            return
        key = tuple(stock)[self.shop_selection]
        if tab == "SELL LOOT":
            if key in BAZAAR_MATERIALS:
                detail = f"Sold to {trader.name}: {self.materials_sold.get(key, 0)}. Material sales unlock Bazaar gear."
            else:
                detail = f"Sell spare {loot_name(key)} for {stock[key]} gold. Equipped copies stay."
        elif tab == trader.shelf and not self._bazaar_unlocked(key):
            required = trader.bazaar[key][1]
            progress = ", ".join(f"{self.materials_sold.get(name, 0)}/{count} {name}"
                                 for name, count in required.items())
            detail = f"Sell to {trader.name}: {progress}."
        elif tab in (trader.shelf, "WEAPONS"):
            detail = item_for(key).description
        else:
            detail = trader.supplies[key][1]
        below = 12 if len(stock) > 6 else 0                  # a long list takes a little of the room under it
        # Long gear descriptions must fit between the scrollable rows and the controls.
        for y, words, size, color in ((367 + below, detail, 17, CREAM),
                                       (398 + below // 2, self.shop_feedback, 18, GOLD)):
            line = c.create_text(159, y, text=words, anchor="w", fill=color, font=self._font(size), tags=tag)
            while words and size > 10 and c.bbox(line)[2] > c._value(805):
                size -= 1
                c.itemconfigure(line, font=self._font(size))
        c.create_text(159, 435, text="LEFT / RIGHT TAB   UP / DOWN MOVE   ENTER / CROSS TRADE   ESC / CIRCLE BACK",
                      anchor="w", fill=MUTED, font=self._font(13), tags=tag)

    def _buy_supply(self):
        stock = self._shop_stock()
        if not stock:
            self.shop_feedback = "Nothing in stock."
            self._play_ui_sfx("ui-denied")
            self._draw_shop()
            return
        key = tuple(stock)[self.shop_selection]
        tab = self._shop_tabs()[self.shop_tab]
        if tab == "SELL LOOT":
            if key in BAZAAR_MATERIALS:
                if self.materials.get(key, 0):
                    self.materials[key] -= 1
                    self.materials_sold[key] = self.materials_sold.get(key, 0) + 1
                    self.gold += stock[key]
                    self.shop_feedback = f"Sold {key}. +{stock[key]} Gold"
                    self._play_ui_sfx("shop-sell")
                else:
                    self.shop_feedback = f"No {key} to sell."
                    self._play_ui_sfx("ui-denied")
            else:
                if available_count(self.gear_inventory, self.party, key):
                    self.gear_inventory[key] -= 1
                    self.gold += stock[key]
                    self.shop_feedback = f"Sold {loot_name(key)}. +{stock[key]} Gold"
                    self._play_ui_sfx("shop-sell")
                else:
                    self.shop_feedback = "No spare copy to sell."
                    self._play_ui_sfx("ui-denied")
            self._draw_shop()
            return
        if tab == self.trader.shelf and (key in self.bazaar_bought or not self._bazaar_unlocked(key)):
            self.shop_feedback = "Already purchased." if key in self.bazaar_bought else "Sell the listed materials first."
            self._play_ui_sfx("ui-denied")
            self._draw_shop()
            return
        price = self._asking_price(stock[key] if tab == "WEAPONS" else stock[key][0])
        if self.gold < price:
            self.shop_feedback = "You don't have enough gold."
            self._play_ui_sfx("ui-denied")
        else:
            self.gold -= price
            self._receive_loot(key, 1)
            if tab == self.trader.shelf:
                self.bazaar_bought.add(key)
            self.shop_feedback = item_gain_text(loot_name(key))
            self._play_ui_sfx("shop-buy")
        self._draw_shop()

    def _grassland_intro(self):
        self.grass_intro_seen = self.grass_intro_active = True
        self.grass_camera = self._camera()
        self._update_world()
        self.potions += 1
        if any(p['name'] == 'Temur' for p in self.party):
            lines = [DialogueLine("Merren", "Wait -- you weren't alone? So I did see someone go in!"),
                     DialogueLine("Merren", "Mountain dust. Not from around Sunrest, are you?"),
                     DialogueLine("Temur", "No."),
                     DialogueLine("Merren", "Fair enough. You both look like you fought the cave itself."),
                     DialogueLine("Merren", "Here, a potion on the house. Payment for proving I wasn't imagining things."),
                     DialogueLine("", item_gain_text("Potion")),
                     DialogueLine("Retri", "You help every stranger who comes out of a quarry?"),
                     DialogueLine("Merren", "Only the ones that still look useful."),
                     DialogueLine("Temur", "Is there a road around the mountain?"),
                     DialogueLine("Merren", "Ask Korward at the south gate. I'll be here if you need supplies.")]
        else:
            lines = [DialogueLine("Merren", "By the stones! You're alive?"),
                     DialogueLine("Merren", "I saw a silhouette near that cave. Didn't expect anyone to come back out."),
                     DialogueLine("Merren", "You look half-buried. Here, take this potion. First one's charity, second one's business."),
                     DialogueLine("", item_gain_text("Potion")),
                     DialogueLine("Retri", "You stay out here alone?"),
                     DialogueLine("Merren", "Alone enough. Caves spit out customers when they don't swallow them."),
                     DialogueLine("Merren", "Korward's at the south gate. He knows the road around the mountain."),
                     DialogueLine("Merren", "I'm Merren. I'll be here if you need supplies.")]
        self.dialogue.show(lines)

    def _meet_shalehorn(self):
        self.boss_intro = True
        lines = []
        if self.shalehorn_intro and self.shalehorn_intro.search:
            lines.append(DialogueLine("Retri", "Temur! Hold on!"))
        if "corrupted_seal" in self.cave_story["inspected"]:
            lines.append(DialogueLine("Retri", "That blue light... I saw it in the crack in the seal.", thought=True))
        lines.append(DialogueLine("Retri", "He's drawing power from the stone. I have to get him away from Temur!"
                                  if self.shalehorn_intro and self.shalehorn_intro.search else
                                  "Shalehorn's drawing power from the stone."))
        if any(p["name"] == "Temur" for p in self.party):
            lines.append(DialogueLine("Temur", "Brace when it lowers its head."))
        self.dialogue.show(lines)

    def _update_shalehorn_shake(self, now):
        if self.shalehorn_shake_started is None:
            return
        elapsed = max(0, now - self.shalehorn_shake_started)
        strength = max(0, 1 - elapsed / SHALEHORN_SHAKE_SECONDS)
        if not strength:
            self.shalehorn_shake_started = None
        offset = (round(3 * strength * math.cos(elapsed * 72)),
                  round(2 * strength * math.sin(elapsed * 91)))
        if offset != self.shalehorn_shake:
            self.shalehorn_shake = offset
            self._update_world()

    def _interact_temur(self) -> bool:
        if self.outdoors:
            return False
        if self.temur_story != "waiting" or self._facing_tile() != self.temur_tile:
            return False
        self.mine_story.meet_temur()
        return True

    def _interact_chest(self) -> None:
        if self.outdoors:
            return
        if self._facing_tile() != self.chest_tile:
            return
        if not self.chest_open:
            self.chest_open = True
            self.potions += 1
            self.canvas.itemconfigure(self.chest_item, image=self.chest_images[1])
            self._play_ui_sfx("item-found")
            message = item_gain_text("Potion")
        else:
            message = "The chest is empty."
        self.dialogue.show([DialogueLine("", message)])

    def _begin_battle(self, now: float, *, den_boss=False) -> None:
        self.den_boss_pending = den_boss
        self.shalehorn_shake_started = None
        if self.shalehorn_shake != (0, 0):
            self.shalehorn_shake = (0, 0)
            self._update_world()
        self.screen = "battle_in"
        self.keys.clear()
        self.held_direction = None
        self._start_battle_wipe(now)

    def _start_battle_wipe(self, now: float) -> None:
        self._pending_music = self._music_ramp = None
        self._wipe_music_gain = self._music_gain
        self.battle_transition.start(now)

    def _show_game_over(self, now: float) -> None:
        self.screen = "game_over"
        self.game_over_selection = 0
        self.game_over_started = now
        self.menu_nav_after = now + 0.2
        c = self.canvas
        c.create_rectangle(0, 0, 960, 540, fill="#10101b", outline="", tags="game_over")
        c.create_text(480, 145, text="GAME OVER", fill=GOLD, font=self._font(50, True), tags="game_over")
        self.feather_item = c.create_image(480, 180, image=self.feather_image, tags="game_over")
        self.game_over_options = [c.create_text(480, 360 + i*55, text=label, fill=CREAM,
                                  font=self._font(30, True), tags="game_over")
                                  for i, label in enumerate(("▶  CONTINUE", "TITLE SCREEN"))]
        c.create_text(480, 493, text="D-PAD / ARROWS · ENTER / CROSS", fill=MUTED,
                      font=self._font(21), tags="game_over")

    def _finish_battle(self, outcome: str) -> None:
        model = self.battle.model
        if isinstance(model, DenMotherBattle):
            self.canvas.itemconfigure(self.den_spider_item, image=self.den_gaze_frames[0])
        self.supplies = model.supplies.copy()
        if outcome == "victory":
            self.gold += model.gold_reward
            for member in model.party:
                old_level = member.get("level", 1)
                level, xp = gain_xp(old_level, member.get("xp", 0), model.xp_reward)
                grow(member, old_level, level)
                member["level"], member["xp"] = level, xp
                initialize_research(member)
                member["rp"] += model.research_reward
                remember(member)
            retri = next((p for p in self.party if p["name"] == "Retri"), self.party[0])
            self.level, self.xp = retri.get("level", 1), retri.get("xp", 0)
            for member in model.party:
                if member["hp"] > 0:
                    member["hp"] = min(stat_value(member, "max_hp"), member["hp"] + 8)
            self.hp = next((p["hp"] for p in model.party if p["name"] == "Retri"), self.party[0]["hp"])
            if isinstance(model, ShalehornBattle):
                self.boss_cleared = self.stone_reveal = True
                self.chunk_cache.clear()
            elif isinstance(model, DenMotherBattle):
                self.cave_story["den_cleared"] = True
            self.potions = model.potions + model.potion_reward
        elif outcome == "defeat":
            if self._in_den():
                self.chunk_cache.clear()
            self.in_chamber = False
            self.x, self.y = self.cave.spawn
            restore_party(self.party, clear_ailments=True)
            self.hp, self.potions = self.party[0]["hp"], MAX_POTIONS
        else:
            self.hp = next((p["hp"] for p in model.party if p["name"] == "Retri"), self.hp)
            self.potions = model.potions
            if isinstance(model, DenMotherBattle):
                self.x, self.y = ((tile + .5) * TILE for tile in DEN_APPROACH)
                self.chunk_cache.clear()
        if outcome in ("victory", "fled"):
            model.collect_kill_drops()
            for spoils in (model.drops, model.stolen):
                for key, count in spoils.items():
                    self._receive_loot(key, count)
        tabulae.write(self, model, outcome)
        self.lower_workings.finish_battle(model, outcome)
        if self.in_town:
            self.windehus.deep.finish_battle(model, outcome)
            if self.windehus.tomb.inside:
                self.windehus.tomb.finish_battle(model, outcome)
            if self.windehus.city.inside:
                self.windehus.city.finish_battle(model, outcome)
            if self.windehus.drovers.inside:
                self.windehus.drovers.finish_battle(model, outcome)
            if self.windehus.road.inside:
                self.windehus.road.finish_battle(model, outcome)
            if self.windehus.headwaters.inside:
                self.windehus.headwaters.finish_battle(model, outcome)
            if self.windehus.lake.inside:
                self.windehus.lake.finish_battle(model, outcome)
        self.encounters.reset()
        self.screen = "battle_out"
        self.keys.clear()
        self._start_battle_wipe(time.monotonic())

    def _update_battle_transition(self, now: float) -> None:
        progress = self.battle_transition.update(now)
        self._set_music_gain(self._wipe_music_gain * (1 - progress))
        if progress < 1:
            return
        if self.screen == "battle_in":
            self.shalehorn_intro = None
            self._bookmark_area_music()
            self.party[0]["hp"] = self.hp
            active = [p for p in self.party if p.get("active", True)][:FIGHTERS]
            battle_args = dict(hp=active[0]["hp"], potions=self.potions, level=self.level,
                               xp=self.xp, party=active, supplies=self.supplies)
            in_depths = self._in_den()
            backdrop = None
            if self.in_town:
                if self.windehus.tomb.inside:
                    if self.windehus.tomb.boss_pending:
                        model = PallbearerBattle(**battle_args)
                    else:
                        model = BattleModel(tomb_encounter(self.encounters.rng, len(active)), **battle_args)
                    backdrop = "tomb"
                elif self.windehus.city.inside:
                    if self.windehus.city.boss_pending:
                        model = DrownedColossusBattle(**battle_args)
                    else:
                        model = BattleModel(city_encounter(self.encounters.rng, len(active)), **battle_args)
                    backdrop = "city"
                elif self.windehus.drovers.inside:
                    model = self.windehus.drovers.battle(len(active), battle_args)
                    backdrop = self.windehus.drovers.backdrop
                elif self.windehus.road.inside:
                    model = self.windehus.road.battle(len(active), battle_args)
                elif self.windehus.headwaters.inside:
                    model = self.windehus.headwaters.battle(len(active), battle_args)
                    backdrop = "headwaters"
                elif self.windehus.lake.inside:
                    model = self.windehus.lake.battle(battle_args)
                    backdrop = "lake"
                else:
                    model = self.windehus.deep.battle(len(active), battle_args)
                    backdrop = "waterway" if self.windehus.deep.foul() else "waterway-clear"
            elif self.outdoors:
                model = BattleModel(grassland_encounter(self.encounters.rng, len(active)), **battle_args)
            elif self.den_boss_pending:
                model = DenMotherBattle(**battle_args)
            elif self.lower_workings.boss_pending:
                model = self.lower_workings.boss_battle(battle_args)
            elif in_depths:
                model = BattleModel(depths_encounter(self.encounters.rng, den_danger(self._world_tile()), len(active)),
                                    **battle_args)
            elif self.in_chamber:
                model = ShalehornBattle(SHALEHORN, **battle_args)
            else:
                model = BattleModel(cave_encounter(self.encounters.rng), **battle_args)
            self.den_boss_pending = False
            model.owned_analects = dict(self.analects)
            tabulae.meet(self, model)
            self.battle.start(model, now, outdoors=self.outdoors and (not self.in_town or self.windehus.road.inside), in_depths=in_depths,
                              backdrop=backdrop)
            self.screen = "battle"
            if isinstance(model, EmberWyvernBattle) and WYVERN_MUSIC.exists():
                music = WYVERN_MUSIC
            elif isinstance(model, SumpmawBattle):
                music = SUMPMAW_MUSIC
            elif isinstance(model, DrownedColossusBattle) and COLOSSUS_MUSIC.exists():
                music = COLOSSUS_MUSIC
            elif isinstance(model, (DenMotherBattle, ShalehornBattle, EmberWyvernBattle,
                                      PallbearerBattle, DrownedColossusBattle, DroverBattle, HarrowBattle, GraninaBattle)):
                music = BOSS_MUSIC
            else:
                music = BATTLE_MUSIC
            self._play_music(music, restart=True)
        else:
            self.battle.close()
            self.screen = "game"
            self.den_intro_camera = None
            self.direction, self.walk_frame = "down", 0
            self._update_world(force=True)
            self.held_direction = None
            self.next_step_at = now + STEP_INTERVAL
            self._resume_area_music()
            if self.in_town:
                self.windehus.deep.after_battle()
                if self.windehus.tomb.inside:
                    self.windehus.tomb.after_battle()
                if self.windehus.city.inside:
                    self.windehus.city.after_battle()
                if self.windehus.drovers.inside:
                    self.windehus.drovers.after_battle()
                if self.windehus.road.inside:
                    self.windehus.road.after_battle()
                if self.windehus.headwaters.inside:
                    self.windehus.headwaters.after_battle()
            if self.stone_reveal:
                self.stone_reveal = False
                if not self.mine_story.rescue_temur():
                    self.dialogue.show([DialogueLine("Retri", "It was guarding that blue stone. I can reach it now.")])
        self.battle_transition.close()

    def _load_player(self, name="Retri", job=None) -> dict[str, list[tk.PhotoImage]]:
        suffix = f"-{job.lower()}" if job and job != "Unbound" else ""
        file = ASSETS / "field-cast" / f"{name.lower()}{suffix}.png"
        atlas = tk.PhotoImage(master=self.root, file=str(file))
        frames: dict[str, list[tk.PhotoImage]] = {}
        for row, direction in enumerate(("down", "left", "right", "up")):
            frames[direction] = []
            for col in range(1 + field_actors.PHASES):
                small = tk.PhotoImage(master=self.root, width=TILE, height=field_actors.HEIGHT)
                small.tk.call(small, "copy", atlas, "-from", col*TILE, row*field_actors.HEIGHT,
                              (col+1)*TILE, (row+1)*field_actors.HEIGHT)
                frames[direction].append(field_actors.stand(self.root, small))
        return frames

    def _field_costume(self, member):
        name, job = member["name"], current_job(member)
        if name in self.world_frames and job in OUTFIT_JOBS:
            key = name, job
            if key not in self.world_outfits:
                # Whoever hasn't been drawn in this class yet keeps their own clothes.
                drawn = (ASSETS / "field-cast" / f"{name.lower()}-{job.lower()}.png").is_file()
                self.world_outfits[key] = self._load_player(name, job) if drawn else self.world_frames[name]
            return self.world_outfits[key]
        return self.world_frames.get(name)

    def _world_height(self):
        return (DEN_HEIGHT if self._in_den() else WORKINGS_HEIGHT if self.lower_workings.here()
                else self.cave.height)

    def _center_camera(self, x, y) -> tuple[float, float]:
        width, height = self.cave.width * TILE, self._world_height() * TILE
        top = getattr(self.cave, "top", 0) * TILE           # (under 0, where a level goes on up over its own map)
        # A room smaller than the screen sits in the middle of it, in the dark.
        if width < VIEW_W or height < VIEW_H:
            cx = (width - VIEW_W) / 2 if width < VIEW_W else min(max(x - VIEW_W / 2, 0), width - VIEW_W)
            cy = (height - VIEW_H) / 2 if height < VIEW_H else min(max(y - VIEW_H / 2, 0), height - VIEW_H)
            return cx, cy
        max_x = max(0, width - VIEW_W)
        max_y = max(0, height - VIEW_H)
        return min(max(x - VIEW_W / 2, 0), max_x), min(max(y - VIEW_H / 2, top), max_y)

    def _camera(self) -> tuple[float, float]:
        if self.shalehorn_intro is not None:
            return self.shalehorn_intro.camera
        if self.stage.camera is not None:
            return tuple(p + shake for p, shake in zip(self.stage.camera, self.shalehorn_shake))
        if self.grass_camera is not None:
            return self.grass_camera
        if self.den_intro_camera is not None:
            return self.den_intro_camera
        if self.in_town and self.windehus.deep.camera is not None:
            return self.windehus.deep.camera
        if self.in_town and self.windehus.east.camera is not None:
            return self.windehus.east.camera
        if self.in_town and self.windehus.city.camera is not None:
            return tuple(p + shake for p, shake in zip(self.windehus.city.camera, self.shalehorn_shake))
        if self.in_town and self.windehus.drovers.camera is not None:
            return tuple(p + shake for p, shake in zip(self.windehus.drovers.camera, self.shalehorn_shake))
        if self.in_town and self.windehus.road.camera is not None:
            return self.windehus.road.camera
        if self.in_town and self.windehus.headwaters.camera is not None:
            return tuple(p + shake for p, shake in zip(self.windehus.headwaters.camera, self.shalehorn_shake))
        if self.in_town and self.windehus.lamp_road.camera is not None:
            return tuple(p + shake for p, shake in zip(self.windehus.lamp_road.camera, self.shalehorn_shake))
        if self.in_town and self.windehus.lake.camera is not None:
            return tuple(p + shake for p, shake in zip(self.windehus.lake.camera, self.shalehorn_shake))
        x, y = self._drawn_at()
        if self.in_town and self.windehus.east.inside:
            x, y = self.windehus.east.focus(x, y)
        elif self.in_town and self.windehus.hushwood.inside:
            x, y = self.windehus.hushwood.focus(x, y)
        elif self.in_town and self.windehus.drovers.inside:
            x, y = self.windehus.drovers.focus(x, y)
        cx, cy = self._center_camera(x, y)
        if self.outdoors and not self.in_town:
            # Look up the mountain near the mine. Ease back to the field by the gate
            # and before the camera can see beyond either side of the cliff.
            distance = abs(x - (GRASS_ENTRY[0] + .5) * TILE)
            weight = min(1, max(0, (8 * TILE - distance) / (5 * TILE)))
            rise = max(0, (9 * TILE - y) / 4)
            cy += (min(cy, y - VIEW_H / 2 - rise) - cy) * weight ** 2 * (3 - 2 * weight)
        if not self.outdoors and not self.in_chamber:
            # Frame the whole north wall in the entry room, then blend back to follow.
            edge_distance = max(abs(x / TILE - (ENTRY[0] + .5)) - 3, (y - self.cavern_map.spawn[1]) / TILE, 0)
            weight = max(0, 1 - edge_distance / 3)
            cy -= max(0, cy - TILE) * weight
        dx, dy = self.shalehorn_shake
        if self.field_step:
            unit = self._screen_unit()
            cx, cy = round(cx * unit) / unit, round(cy * unit) / unit
        return cx + dx, cy + dy

    def _build_chunk(self, key: tuple[int, int]) -> tk.PhotoImage:
        if self.in_town:
            self.chunk_cache[key] = self.windehus.chunk(key, CHUNK_TILES)
            return self.chunk_cache[key]
        photo = tk.PhotoImage(master=self.root, width=CHUNK_SCREEN, height=CHUNK_SCREEN)
        gx, gy = key
        in_den = not self.outdoors and self._in_den()
        in_workings = not self.outdoors and not in_den and self.lower_workings.here()
        if self.outdoors:
            left, top = gx * CHUNK_PIXELS, gy * CHUNK_PIXELS
            self.lay_fields(photo, left, top, left + CHUNK_PIXELS, top + CHUNK_PIXELS)
            self.field_look.cover(photo, key, CHUNK_TILES)
            self.chunk_cache[key] = photo
            return photo
        floor = self._cave_floor()
        for oy in range(CHUNK_TILES):
            for ox in range(CHUNK_TILES):
                tx, ty = gx*CHUNK_TILES + ox, gy*CHUNK_TILES + oy
                dest = (ox*TILE*SCALE, oy*TILE*SCALE)
                # Stable variation keeps cached chunks identical when revisited.
                variation = ((tx * 73856093) ^ (ty * 19349663)) & 0xffffffff
                if self.boss_cleared and not in_den and (tx, ty) == (70, 8):
                    photo.tk.call(photo, "copy", self.entrance_tile, "-to", *dest)
                    continue
                if (tx, ty) in floor:
                    roll = variation % 100
                    index = (0 if roll < 70 else 2 if roll < 85 else 1 if roll < 97 else 3) if in_den else floor_kind((tx, ty), floor)
                    photo.tk.call(photo, "copy", self.floor_tiles[index], "-to", *dest)
                    if in_workings and (grey := WORKINGS_GREY.get((tx, ty))):
                        photo.tk.call(photo, "copy", self.lower_workings.grey_tiles[index][grey], "-to", *dest,
                                      "-compositingrule", "overlay")
                    continue
                north_wall = (tx, ty+1) in floor
                upper_wall = not north_wall and (tx, ty+2) in floor
                if upper_wall:
                    # Match the lower half across chunk boundaries.
                    variation = ((tx * 73856093) ^ ((ty+1) * 19349663)) & 0xffffffff
                roll = variation % 100
                index = 0 if roll < 55 else 1 if roll < 92 else 2 if roll < 97 else 3
                face = 0
                if upper_wall:
                    wall = self.tall_wall_tiles[index][0]
                    face = 2
                elif north_wall and (tx, ty-1) not in floor:
                    wall = self.tall_wall_tiles[index][1]
                    face = 1
                elif not north_wall and (side_wall := self._cave_side_wall(floor, tx, ty, variation)):
                    wall = side_wall
                elif north_wall or (tx, ty-1) in floor:
                    wall = self.wall_tiles[index]
                    face = 1 if north_wall else -1
                elif (corner := self._cave_corner_side(floor, tx, ty)) is not None:
                    wall = self.wall_corner_tiles[corner]
                else:
                    wall = self.cave_dark_tile
                if in_den and ty == DEN_APPROACH[1] + 1 and abs(tx - DEN_APPROACH[0]) <= 1:
                    wall, face = self.cave_dark_tile, 0              # the way out runs on into the dark
                if face:
                    ends = tuple(self._cave_wall_end(floor, tx + step, ty, face, step) for step in (-1, 1))
                    if any(ends):
                        wall = self._bevel_cave_wall(wall, ends, face)
                photo.tk.call(photo, "copy", wall, "-to", *dest)
                if north_wall and variation % 13 == 0:
                    crystal = self.crystal_tiles[(variation // 13) % 4]
                    photo.tk.call(photo, "copy", crystal, "-to", *dest, "-compositingrule", "overlay")
        if in_den:
            self.depths_look.cover(photo, key, CHUNK_TILES)
        else:
            self.mine_look.cover(photo, key, CHUNK_TILES, in_workings, CAVE_DARK)
        self.chunk_cache[key] = photo
        return photo

    def _cave_corner_side(self, floor, x, y):
        """0 or 1 if only the tile up and to the right, or up and to the left, is floor: a room's south corner."""
        if (x, y - 1) in floor or (x, y) in floor:
            return None
        return next((side for side, step in ((0, 1), (1, -1)) if (x + step, y - 1) in floor and (x + step, y) not in floor), None)

    def _cave_side_wall(self, floor, x, y, variation):
        # Follow the side of the room up through both wall rows, stopping at other floor.
        for rise in range(3):
            row = y + rise
            if (x, row) in floor:
                break
            if (x + 1, row) in floor:
                direction = 0
            elif (x - 1, row) in floor:
                direction = 1
            else:
                continue
            tiles = self.side_wall_caps if rise == 2 else self.side_wall_tiles
            return tiles[direction][variation % 2]
        return None

    def _cave_wall_end(self, floor, x, y, face, side):
        variation = ((x * 73856093) ^ (y * 19349663)) & 0xffffffff
        if (x, y) in floor:
            # Curl the ledge back into the corridor's side face.
            return self.side_wall_tiles[0 if side > 0 else 1][variation % 2]
        if (x, y + face) in floor and (face != 2 or (x, y + 1) not in floor):
            return None
        if face == -1 and self._cave_side_wall(floor, x, y, variation) is None and self._cave_corner_side(floor, x, y) is not None:
            return None                                              # the ledge runs on round the corner
        wall = self._cave_side_wall(floor, x, y, variation)
        if wall is None:        # where the wall only steps up or down a row, the corner is in shade, not out in the dark
            wall = self.cave_crease_tile if any((x, y + down) in floor for down in (-1, 1, 2)) else self.cave_dark_tile
        return wall

    def _bevel_cave_wall(self, wall, ends, face):
        key = (wall, ends, face)
        if key in self.wall_end_tiles:
            return self.wall_end_tiles[key]
        tile = wall.subsample(SCALE)
        for side, rock in zip((-1, 1), ends):
            if rock is None:
                continue
            for y in range(TILE):
                # An oblique return at the lip meets a wider bevel at the foot.
                reach = 3 + (TILE - y if face == 2 else y) // 6
                for distance in range(reach):
                    x = distance if side < 0 else TILE - 1 - distance
                    px, py = x * SCALE, y * SCALE
                    alpha = .9 * (1 - distance / reach)
                    color = tuple(round(original + (background - original) * alpha)
                                  for original, background in zip(wall.get(px, py), rock.get(px, py)))
                    tile.put("#%02x%02x%02x" % color, to=(x, y))
        self.wall_end_tiles[key] = tile.zoom(SCALE)
        return self.wall_end_tiles[key]

    def lay_fields(self, photo, left, top, right, bottom):
        """Lay the fields' own ground, meadow and roads, over a photo that holds the field pixels
        left..right, top..bottom (native px) at screen scale."""
        x0, y0 = max(left, 0), max(top, 0)
        x1, y1 = min(right, self.fields_ground.width()), min(bottom, self.fields_ground.height())
        if x0 < x1 and y0 < y1:
            photo.tk.call(photo, "copy", self.fields_ground, "-from", x0, y0, x1, y1,
                          "-to", (x0 - left) * SCALE, (y0 - top) * SCALE, "-zoom", SCALE)

    # --- a step from one tile to the next ----------------------------------------------------------
    # The party counts as on the new tile as soon as it sets off, so nothing else can walk there. What is
    # drawn glides across over STEP_SECONDS, and whatever the tile sets off waits until they arrive.
    def _screen_unit(self):
        """How many of the screen's own pixels one map pixel takes."""
        return SCALE * self.canvas.scale_units / 12

    def _drawn_at(self, place=0, goal=None):
        """Where somebody is drawn right now, counting back from the leader; goal is the tile they are on."""
        goal = (self.x, self.y) if goal is None else goal
        return self.field_step.between(place, goal, TILE, self._screen_unit()) if self.field_step else goal

    def _set_off(self, x, y, started, first_beat, now):
        """Take a step to (x, y), everybody behind the leader moving up."""
        line = [spot[:2] for spot in self.party_trail.positions]
        self.field_step = field_actors.Stride(started, first_beat, line if line[:1] == [(self.x, self.y)] else ((self.x, self.y),),
                                              self.riding.seconds(following=started != now), self.riding.gap())
        self.x, self.y = x, y
        self.field_step.advance(now)
        self.walk_frame = self.field_step.frame
        self._update_world()

    def _finish_field_step(self):
        """Put the party on the tile it was walking to. True if something there took over."""
        if self.field_step is None:
            return False
        self.mine_look.footfalls.plant(self.field_step, time.monotonic())
        self.field_step = None
        self.walk_frame = 0
        self._update_world()
        self._reach_tile(self._world_tile(), time.monotonic())
        return self.screen != "game" or self.dialogue.active

    def _after_this_step(self, press):
        """A button pressed between two tiles is answered on the tile they are walking to. Not while somebody is talking:
        nobody arrives anywhere till that is over, and it is the button that gets it over with."""
        if self.field_step is None or self.dialogue.active:
            return False
        self.pressed_mid_step = press
        return True

    def _advance_field_step(self, now):
        """Draw the step in hand. None while it lasts; then the beat the next one goes on from, and when that begins."""
        step = self.field_step
        if step is None:
            return 0, now
        step.advance(now)
        if step.progress >= .5:
            self.mine_look.footfalls.plant(step, now)
        if now < self.next_step_at and step.progress < 1:
            self.walk_frame = step.frame
            self._update_world()
            return None
        press, self.pressed_mid_step = self.pressed_mid_step, None
        if not self._finish_field_step() and press is not None:
            press()
        return step.next_beat, step.next_start(now)

    def _reach_tile(self, tile, now):
        """Resolve a tile's events once, with the party standing on it."""
        if self.in_town:
            if not self.windehus.on_step(tile) and self._roll_field_encounter(tile):
                self._begin_battle(now)
        elif (not self._start_den_intro(tile, now) and not self.lower_workings.on_step(tile, now)
                and not self.mine_story.maybe_warn() and not self.letter.on_step(tile) and not self.emeric.on_step(tile)
                and self._roll_field_encounter(tile)):
            self._begin_battle(now)

    def _view_chunks(self, camera, reach=0):
        """The blocks of map in view from here, and those up to `reach` px outside it."""
        cx, cy = camera
        first = getattr(self.cave, "top", 0) * TILE // CHUNK_PIXELS
        left, top = max(0, int((cx - reach) // CHUNK_PIXELS)), max(first, int((cy - reach) // CHUNK_PIXELS))
        right = min((self.cave.width*TILE-1)//CHUNK_PIXELS, int((cx+VIEW_W+reach-1)//CHUNK_PIXELS))
        bottom = min((self._world_height()*TILE-1)//CHUNK_PIXELS, int((cy+VIEW_H+reach-1)//CHUNK_PIXELS))
        return {(x, y) for y in range(top, bottom+1) for x in range(left, right+1)}

    def _paint_ahead(self):
        """Paint one block of map just out of view, so walking on never waits for a row of them at once."""
        if self.meadow_wind.covers():
            return                              # the living grass plants its own country ahead
        cx, cy = self.world_camera
        waiting = [key for key in self._view_chunks(self.world_camera, AHEAD) if key not in self.chunk_cache]
        if waiting:
            x, y = cx + VIEW_W / 2, cy + VIEW_H / 2
            nearest = min(waiting, key=lambda key: max(abs((key[0] + .5) * CHUNK_PIXELS - x) / VIEW_W,
                                                       abs((key[1] + .5) * CHUNK_PIXELS - y) / VIEW_H))
            self.canvas.prepare_image(self._build_chunk(nearest))

    def _update_world(self, force: bool = False) -> None:
        if force and self.field_step:
            self.field_step = self.pressed_mid_step = None
            self.walk_frame = 0
        camera = self._camera()
        cx, cy = camera
        in_den = self._in_den()
        visible = set() if self.meadow_wind.covers() else self._view_chunks(camera)     # the living grass has the ground in it
        if force or visible != set(self.chunk_items):
            self.canvas.delete("world")
            self.chunk_items.clear()
            for key in sorted(visible, key=lambda point: (point[1], point[0])):
                photo = self.chunk_cache.get(key) or self._build_chunk(key)
                gx, gy = key
                item = self.canvas.create_image(
                    gx*CHUNK_SCREEN-cx*SCALE, gy*CHUNK_SCREEN-cy*SCALE,
                    image=photo, anchor="nw", tags=("world",),
                )
                self.chunk_items[key] = item
            self.canvas.tag_lower("world")
        else:
            self.canvas.scroll_layer("world", self.world_camera, camera, SCALE)
        self.world_camera = camera
        self.canvas.coords(self.chest_item, (self.chest_tile[0]*TILE + TILE/2-cx)*SCALE,
                           (self.chest_tile[1]*TILE + TILE/2-cy)*SCALE)
        self.canvas.coords(self.temur_item, (self.temur_tile[0]*TILE + TILE/2-cx)*SCALE,
                           (self.temur_tile[1]*TILE + TILE/2-cy)*SCALE)
        for tile, image, item in self.quarry_objects:
            baseline = 1 if tile == self.outer_door else 0 if tile == self.inner_door else .5
            self.canvas.coords(item, ((tile[0] + .5) * TILE - cx) * SCALE,
                               ((tile[1] + baseline) * TILE - cy) * SCALE)
            hidden = self.outdoors or in_den or (
                tile == self.stone_tile and (self.boss_cleared or self.shalehorn_intro is not None))
            self.canvas.itemconfigure(item, state="hidden" if hidden else "normal")
        self._position_overworld_boss(self.shalehorn_world_item, self.shalehorn_tile, camera)
        shalehorn_visible = self.in_chamber and not self.outdoors and not self.boss_cleared
        self.canvas.itemconfigure(self.shalehorn_world_item, state="normal" if shalehorn_visible else "hidden")
        self.canvas.itemconfigure(self.chest_item, state="hidden" if self.outdoors else "normal")
        fallen = self.shalehorn_intro and self.shalehorn_intro.search and self.screen != "shalehorn_intro"
        visible_temur = not self.outdoors and (fallen or self.temur_story in ("waiting", "offering"))
        self.canvas.itemconfigure(self.temur_item, state="normal" if visible_temur else "hidden")
        self.canvas.coords(self.merren_item, ((self.merren_tile[0]+0.5)*TILE-cx)*SCALE, ((self.merren_tile[1]+0.5)*TILE-cy)*SCALE)
        self.canvas.coords(self.merren_stall, ((self.merren_tile[0]+1.5)*TILE-cx)*SCALE, ((self.merren_tile[1]+0.5)*TILE-cy)*SCALE)
        in_fields = self.outdoors and not self.in_town
        if in_fields and self.grass_intro_active and any(p["name"] == "Temur" for p in self.party):
            self.canvas.coords(self.grass_temur_item, (33.5*TILE-cx)*SCALE, (4.5*TILE-cy)*SCALE)
            self.canvas.itemconfigure(self.grass_temur_item, state="normal")
        for item in (self.merren_item, self.merren_stall):
            self.canvas.itemconfigure(item, state="normal" if in_fields else "hidden")
        for stone in self.stones.values():
            stone.render(camera)
        location = (self.windehus.location() if self.in_town else "Sunrest Grasslands" if self.outdoors
                    else den_location(self._world_tile()) if in_den
                    else self.lower_workings.location() if self.lower_workings.here()
                    else "Astral Hollow" if self.in_chamber else "Side Drift" if in_drift(self._world_tile()) else "Sunrest Excavation")
        revealing_mountain = self.grass_intro_active and not self.grass_intro_seen
        self.canvas.itemconfigure(self.location_label, text="" if revealing_mountain else location)
        searching = self.temur_story == "searching" and not self.outdoors and not in_den
        objective = ("Find Temur" if searching else
                     towpath.upriver_objective(self.cave_story) if self.outdoors and self.cave_story.get("call_stone_lead") else "")
        if self.in_town:
            objective = self.windehus.objective()
        elif self.lower_workings.here():
            objective = self.lower_workings.objective()
        elif not self.outdoors and in_drift(self._world_tile()):
            objective = "Return to Larvel" if self.lower_workings.stage == "rescued" else (
                "Old Workings cleared" if self.lower_workings.stage == "complete" else "Optional rescue  ·  Recommended level 20")
        objective = "\n".join(filter(None, (objective, self.roost.errand())))
        self.canvas.itemconfigure(self.cave_objective, text="" if self.shalehorn_intro or revealing_mountain else objective)
        self._draw_den(camera)
        self.cordon.render(camera)
        self._draw_field_chests(camera)
        self.sentry.render(camera)
        self._place_player(camera)
        self.mine_story.render()
        self.side_drift.render(camera)
        self.lower_workings.render(camera)
        self.meadow_wind.render(camera)
        self.river.render(camera)
        self.ruins.render(camera)
        self.roost.render(camera)
        self.drovers_gate.render(camera)
        self.windehus.render(camera)
        for stone in self.stones.values():
            stone.cover_walkers()
        self._stack_actors()
        self.meadow_wind.wade()
        self.mine_look.render(camera)
        self.mine_look.footfalls.draw(time.monotonic())
        self.lower_workings.over_the_party()
        self.ore_seams.render(camera)

    def _stack_actors(self):
        """Everyone standing in the field, the party and the people they meet, back to front."""
        workings = self.lower_workings
        people = (self.player_item, *self.follower_items, *(extra.item for extra in self.stage.extras.values()), self.grass_temur_item, workings.larvel_item, workings.hesk_item,
                  *workings.crew_items, *(actor[0] for actor in getattr(self, "dialogue_actors", {}).values()))
        people += self.riding.drawn()
        if self.outdoors:
            field_actors.stack(self.canvas, people, *((48, 60) if self.riding.up or self.riding.loose else ()))
            for standing in (self.cordon, self.roost, self.drovers_gate):        # and what stands in the field, over whoever is behind it
                standing.cover_walkers()
        else:
            field_actors.stand_behind(self.canvas, people, (*self.mine_story.standing(), *self.den_egg_items.values(), self.den_soldier.item,
                                                            *workings.page_items.values(), *(stone.item for stone in self.stones.values())))

    def _position_overworld_boss(self, item, base, camera):
        x, y = base
        cx, cy = camera
        self.canvas.coords(item, ((x + 1) * TILE - cx) * SCALE, ((y + 1) * TILE - cy) * SCALE)

    def _draw_den(self, camera):
        c = self.canvas
        c.delete("den_decor")
        c.itemconfigure(self.den_door_item, state="hidden" if self.outdoors else "normal")
        inside = self._in_den()
        cleared = self.cave_story["den_cleared"]
        c.itemconfigure(self.den_spider_item, state="normal" if inside and not cleared else "hidden")
        c.itemconfigure(self.den_light_item, state="hidden" if self.outdoors else "normal")
        props = (*self.den_egg_items.items(), (DEN_SHRINE, self.den_shrine_item))
        for _, item in props:
            c.itemconfigure(item, state="normal" if inside else "hidden")
        for item in self.den_chest_items.values():
            c.itemconfigure(item, state="normal" if inside else "hidden")
        self.den_soldier.render(camera, inside)
        if self.outdoors:
            c.itemconfigure("cave_dark", state="hidden")
            return
        cx, cy = camera

        def center(tile):
            return (((tile[0] + .5) * TILE - cx) * SCALE, ((tile[1] + .5) * TILE - cy) * SCALE)

        x, y = self._drawn_at()
        c.coords(self.den_light_item, (x - cx) * SCALE, (y - cy - 3) * SCALE)     # the party's own light
        c.tag_raise(self.den_light_item, "world")
        self._keep_the_dark(cx, cy)
        x, y = center(DEN_DOOR)
        unsealed = self.cave_story["den_unsealed"]
        # Mount the portal into the rock on the side the camera can see.
        edge = y - TILE * SCALE / 2 if inside else y + TILE * SCALE / 2
        c.coords(self.den_door_item, x, edge)
        image = self.cave_exit_image if inside else self.den_door_frames[int(unsealed)]
        c.itemconfigure(self.den_door_item, anchor="n" if inside else "s", image=image)
        if not unsealed:
            c.create_image(x, edge - 10 * SCALE, image=self.den_gate_web, tags="den_decor")
        if inside:
            self._position_overworld_boss(self.den_spider_item, DEN_NEST, camera)
            for tile, item in props:
                x, y = center(tile)
                c.coords(item, x, y if item == self.den_shrine_item else y + TILE * SCALE // 2)
            opened = self.cave_story["depths_chests"]
            for tile, item in self.den_chest_items.items():
                c.coords(item, *center(tile))
                c.itemconfigure(item, image=self.chest_images[int(DEN_CHESTS[tile][0] in opened)])
            if not cleared:
                for wall in DEN_SILK_WALLS:
                    x, y = center(wall)
                    c.create_image(x, y + TILE * SCALE / 2, image=self.depths_look.heart_web, anchor="s",
                                   tags="den_decor")
        c.tag_lower("den_decor", "world_party")

    def _animate_den(self, now):
        """The embers in the egg sacs breathe."""
        self.den_soldier.animate(now)
        look = self.depths_look
        for tile, item in self.den_egg_items.items():
            frame = look.egg_frame(tile, EGG_SACS[tile], now)
            if self.den_egg_shown.get(tile) is not frame:
                self.den_egg_shown[tile] = frame
                self.canvas.itemconfigure(item, image=frame)

    def _cave_floor(self):
        """The floor of whichever part of the cave the party is in, as it is drawn."""
        return (DEN_DRAWN if self._in_den() else self.lower_workings.floor() if self.lower_workings.here()
                else self.cavern_map.hollow_floor if self.in_chamber else self.cavern_map.excavation_floor)

    def _keep_the_dark(self, cx, cy):
        """Cover the party's light over wherever the cave has nothing: past the walls it stays black."""
        c, tile, floor = self.canvas, self._world_tile(), self._cave_floor()
        if self.dark_for != (tile, id(floor), len(floor)):
            self.dark_for = tile, id(floor), len(floor)
            self.dark_runs = dark_runs(tile, floor)
        while len(self.dark_items) < len(self.dark_runs):
            self.dark_items.append(c.create_rectangle(0, 0, 0, 0, fill=CAVE_DARK, outline="", state="hidden", tags="cave_dark"))
        for n, item in enumerate(self.dark_items):
            if n < len(self.dark_runs):
                left, y, right = self.dark_runs[n]
                c.coords(item, (left * TILE - cx) * SCALE, (y * TILE - cy) * SCALE, (right * TILE - cx) * SCALE, ((y + 1) * TILE - cy) * SCALE)
            c.itemconfigure(item, state="normal" if n < len(self.dark_runs) else "hidden")
        c.tag_raise("cave_dark", self.den_light_item)

    def _animate_light(self, now):
        light = self.depths_look.light_frame(now)
        if self.den_light_shown is not light:
            self.den_light_shown = light
            self.canvas.itemconfigure(self.den_light_item, image=light)

    def _change_area(self, outdoors):
        self.outdoors = outdoors
        self.cave = self.grassland_map if outdoors else self.cavern_map
        self.in_chamber = not outdoors
        self.x, self.y = ((32.5*TILE, 3.5*TILE) if outdoors else (70.5*TILE, 9.5*TILE))
        self.direction = "down"
        self._area_step_latch = True
        self.encounters.reset()
        self.chunk_cache.clear()
        first_light = outdoors and not self.grass_intro_seen
        if first_light:
            self.grass_intro_active = True
            self.stage.camera = (self.x - VIEW_W / 2, -78)
        self._update_world(force=True)
        self._start_area_music()
        if not outdoors:
            self.mine_story.rescue_temur()
        if first_light:
            self.stage.look((self.world_camera[0], -TILE), self._grassland_intro, seconds=2.25)

    def _place_player(self, camera: tuple[float, float]) -> None:
        cx, cy = camera
        party = self._field_party()
        now, mounted = time.monotonic(), self.riding.mounted()
        leader_x, leader_y = self._drawn_at()
        frames = self._field_costume(party[0]) or self.player_frames
        frame = frames[self.direction][self.walk_frame]
        if seen := self.riding.look(0, party[0], (leader_x, leader_y, self.direction), now, self.field_step is not None):
            leader_x, leader_y, frame = seen
        screen_x, screen_y = (leader_x-cx)*SCALE, (leader_y-cy)*SCALE
        if frame is not self.drawn_player_frame:
            self.canvas.itemconfigure(self.player_item, image=frame)
            self.drawn_player_frame = frame
        self.canvas.coords(self.player_item, screen_x, screen_y)

        inside_den = self._in_den()
        area = (self.cave, self.in_chamber, inside_den)
        trail = self.party_trail.sample((self.x, self.y), self.direction, len(party), area,
                                        self._follower_floor, self.riding.gap())
        while len(self.follower_items) < len(trail):
            self.follower_items.append(self.canvas.create_image(
                0, 0, tags=("world_party", "party_follower"), state="hidden"))
        self.field_followers.clear()
        # Scenery sorts on the drawn feet. Dialogue and saves use the committed tiles.
        self.field_walkers = [(leader_x, leader_y, self.player_item)]
        ahead = {(self.x, self.y)}
        for place, (item, member, pos) in enumerate(zip(self.follower_items, party[1:], trail), 1):
            x, y, direction = pos
            name = member["name"]
            frames = self._field_costume(member)
            if frames is None or (x, y) in ahead:
                self.canvas.itemconfigure(item, state="hidden")
                continue
            if mounted:                              # two birds on one tile look like one with two heads
                ahead.add((x, y))
            goal = x, y
            x, y = self._drawn_at(place, goal)
            picture = frames[direction][self.stage.drawings.get(name, self.walk_frame)]
            if seen := self.riding.look(place, member, (x, y, direction), now, (x, y) != goal):
                x, y, picture = seen
            self.canvas.coords(item, (x-cx)*SCALE, (y-cy)*SCALE)
            self.canvas.itemconfigure(item, image=picture, state="normal")
            if y > leader_y:
                self.canvas.tag_raise(item, self.player_item)
            else:
                self.canvas.tag_lower(item, self.player_item)
            self.field_walkers.append((x, y, item))
            self.field_followers[name.casefold()] = item, member, pos
        for item in self.follower_items[len(trail):]:
            self.canvas.itemconfigure(item, state="hidden")
        self.riding.place(camera)
        self.stage.place(camera)

    def _follower_floor(self, x, y):
        tile = int(x // TILE), int(y // TILE)
        return self._can_walk_world(x, y) and (self.outdoors or ((tile in DEN_FLOOR) == self._in_den()
                                                and (tile in WORKINGS_FLOOR) == self.lower_workings.here()))

    def _can_walk_world(self, x, y):
        if not self.cave.walkable(x, y):
            return False
        tile = int(x // TILE), int(y // TILE)
        if self.in_town:
            return not (self.windehus.at_person(tile) or self.windehus.deep.inside and self.windehus.deep.blocked(tile))
        if self.outdoors:
            return ((self.cordon_open or tile != GATE) and not self.sentry.blocks(tile) and not self.sentry.fenced(tile)
                    and not self.windehus.chapel.blocks(tile) and not self.roost.blocks(tile) and not self.drovers_gate.blocks(tile)
                    and tile not in (self.merren_tile, (self.merren_tile[0]+1, self.merren_tile[1])))
        if tile in WORKINGS_FLOOR:
            return self.lower_workings.walkable(tile)
        if self.lower_workings.here():
            return False
        if tile in DEN_FLOOR:
            if not self._in_den() or tile in DEN_STONE_TILES or tile in EGG_SACS or tile in DEN_SOLDIER or tile in DEN_CHESTS or tile == DEN_SHRINE:
                return False
            return self.cave_story["den_cleared"] or (tile not in DEN_NEST_FOOTPRINT and tile not in DEN_SILK_WALLS)
        if self._in_den():
            return False
        if self.in_chamber and not self.boss_cleared and tile in self.shalehorn_footprint:
            return False
        stationary_objects = (self.chest_tile, self.stone_tile, self.save_sphere_tile,
                              self.outer_door, self.inner_door, DEN_DOOR)
        return (tile not in stationary_objects and not self.mine_story.blocked(tile)
                and not self.side_drift.blocked(tile) and not self.lower_workings.blocks_cavern(tile)
                and (self.temur_story != "waiting" or tile != self.temur_tile))

    def _update_interaction_hint(self):
        label = None
        if not self.dialogue.active and not self.game_menu.active:
            tile = self._facing_tile()
            if self.in_town:
                if self.windehus.hint(tile):
                    label = self.windehus.hint(tile)
                elif self.windehus.below.at_stone(tile):
                    label = "ATTUNE"
                elif self.windehus.deep.inside:
                    label = self.windehus.deep.hint(tile)
                elif self.windehus.east.inside:
                    label = self.windehus.east.hint(tile)
                elif self.windehus.tomb.inside:
                    label = self.windehus.tomb.hint(tile)
                elif self.windehus.city.inside:
                    label = self.windehus.city.hint(tile)
                elif self.windehus.hushwood.inside:
                    label = self.windehus.hushwood.hint(tile)
                elif self.windehus.headwaters.inside:
                    label = self.windehus.headwaters.hint(tile)
                elif self.windehus.glasshouse.inside:
                    label = self.windehus.glasshouse.hint(tile)
                elif self.windehus.lamp_road.inside:
                    label = self.windehus.lamp_road.hint(tile)
                elif self.windehus.lake.inside:
                    label = self.windehus.lake.hint(tile)
                elif self.windehus.drovers.inside:
                    label = self.windehus.drovers.hint(tile)
                elif self.windehus.road.inside:
                    label = self.windehus.road.hint(tile)
            elif self.outdoors:
                if tile == KORWARD or (tile == GATE and not self.cordon_open):
                    label = "TALK"
                elif self.windehus.gates.barred_outside(tile) or self.drovers_gate.hint(tile):
                    label = "INSPECT"
                elif self.roost.hint(tile):
                    label = self.roost.hint(tile)
            elif tile == MINER or self.temur_story == "waiting" and tile == self.temur_tile:
                label = "TALK"
            elif tile == self.save_sphere_tile and not self.in_chamber:
                label = "SAVE"
            elif tile == DEN_SHRINE and self._in_den():
                label = "SAVE"
            elif self._in_den() and self.den_soldier.hint(tile):
                label = self.den_soldier.hint(tile)
            elif tile in DEN_STONE_TILES and self._in_den() and self.cave_story["den_cleared"]:
                label = "ATTUNE"
            elif tile == self.stone_tile and self.boss_cleared:
                label = "ATTUNE"
            elif workings_label := self.lower_workings.hint(tile) or self.ore_seams.hint(tile):
                label = workings_label
            elif self.mine_story.is_alcove(tile) or self.side_drift.is_stairwell(tile) or sign_at(tile):
                label = "INSPECT"
            elif tile == self.inner_door and self.in_chamber:
                label = "LEAVE"
            elif tile == DEN_DOOR or (not self._in_den() and tile == self.outer_door):
                label = "INSPECT"
        if label is None:
            self.canvas.itemconfigure(self.interaction_hint, state="hidden")
            return
        cx, cy = self.world_camera
        x, y = tile
        tall_front = not self.outdoors and (tile == self.outer_door or self.mine_story.is_alcove(tile)
                                           or (tile == DEN_DOOR and not self._in_den()))
        lift = -36 if label == "UNLOCK" and self.direction == "down" else (STONE_SIZE[1] - TILE / 2) * SCALE if label == "ATTUNE" else 1.5 * TILE * SCALE + 12 if tall_front else 74 if not self.outdoors and (self.ore_seams.hint(tile) or tile in DEN_SOLDIER) else 66 if label == "TALK" else 44
        if self.direction == "down" and label not in ("ATTUNE", "UNLOCK"):
            # What is in front is south of them, and the words would lie across whoever is reading them: under it, or
            # over their head where the picture ends.
            lift = -44 if ((y + .5) * TILE - cy) * SCALE + 44 < 540 - 40 else 48 + 40
        self.canvas.coords(self.interaction_hint, ((x + .5) * TILE - cx) * SCALE,
                           ((y + .5) * TILE - cy) * SCALE - lift)
        self.canvas.itemconfigure(self.interaction_hint, text=f"{label} · ENTER / CROSS", state="normal")
        self.canvas.tag_raise(self.interaction_hint)

    def _roll_field_encounter(self, tile):
        if not self.random_encounters or not self.riding.counts():
            return False
        worn = {item.id for member in self.party if member.get("active", True) for item in equipped_items(member)}
        step = partial(self.encounters.step, kept_off=mill_road.GLASS in worn)
        if self.in_town:
            if self.windehus.drovers.inside or self.windehus.road.inside or self.windehus.headwaters.inside:
                odds = self.windehus.underground.odds(tile)
                return odds > 0 and step(chance=odds)
            if self.windehus.tomb.inside:
                safe_room = self.windehus.tomb.map.room(tile) in self.windehus.tomb.map.SAFE
                return not safe_room and step(chance=.10)
            if self.windehus.city.inside:
                safe_room = self.windehus.city.map.room(tile) in ("The River Landing", "The Keepers' Store")
                indoors_room = tile[1] >= self.windehus.city.map.STREETS
                return not safe_room and not indoors_room and step(chance=.09)
            odds = self.windehus.deep.odds(tile) if self.windehus.deep.inside else 0
            return odds > 0 and step(chance=odds)
        if self.outdoors:
            return (self.cordon_open and tile != GATE and not self.grassland_map.sheltered(tile)
                    and step())
        if self._in_den():
            return den_danger(tile) > 0 and step(chance=.16)
        return not self.in_chamber and step()

    def _tick(self) -> None:
        """A frame, and the next one after it. Should one go wrong the game says so in the console and plays on."""
        try:
            self._frame()
        finally:
            self.tick_after = self.root.after(FRAME_MS, self._tick)

    def _report(self, kind, error, trace) -> None:
        """What went wrong in a frame or on a key: once, not sixty times a second."""
        said = "".join(traceback.format_exception(kind, error, trace))
        if said != self.reported:
            self.reported = said
            print(said, file=sys.stderr)

    def _frame(self) -> None:
        now = time.monotonic()
        self._flush_pending_music(now)
        self._scan_controller(now)
        self.pad_keys = self._dpad()
        buttons = self._controller_buttons()
        tapped = buttons - self.pad_buttons
        self.pad_buttons = buttons
        shoulder_step = int("member_next" in tapped) - int("member_previous" in tapped)
        if "confirm" in tapped:
            self._activate()
        if "back" in tapped:
            self._back()
        if "menu" in tapped:
            self._toggle_game_menu()
        if "outfit" in tapped and self.screen == "game":
            self.riding.toggle()
        direction = self._menu_direction()
        if self.screen == "bunk_rest":
            self.bunk_rest.update(now)
        elif self.screen == "opening_trail":
            self.opening_trail.update(direction,now)
        elif self.screen == "menu" and direction in ("up", "down") and now >= self.menu_nav_after:
            new_selection = (self.selection + (-1 if direction == "up" else 1)) % len(self.menu_items)
            if new_selection != self.selection:
                self.selection = new_selection
                self._play_ui_sfx("ui-move")
                self._draw_menu()
            self.menu_nav_after = now + 0.18
        elif self.screen == "save_slots":
            self.save_scene.navigate(direction, now)
        elif self.screen == "settings":
            if shoulder_step:
                self._change_settings_tab("volume" if shoulder_step > 0 else "display")
            else:
                self._navigate_settings(direction, now)
        elif self.screen == "sprite_lab":
            if shoulder_step:
                self._change_lab_tab(shoulder_step)
            elif self.lab_tab == 4 and "outfit" in tapped:
                self._change_player_move_outfit()
            lab_direction = next((key for key in ("up", "down", "left", "right") if key in self.pad_keys), None)
            if lab_direction and lab_direction != self.lab_pad_direction and not shoulder_step:
                self._navigate_lab(lab_direction)
            self.lab_pad_direction = lab_direction
            lab = self._active_animation_lab()
            if lab is not None:
                lab.update(now)
        elif self.screen == "tome":
            if shoulder_step:
                self.tome.change_category(shoulder_step)
            self.tome.navigate(direction, now)
        elif self.screen == "arms_shop":
            if shoulder_step:
                self.arms_shop.change_tab(shoulder_step)
            self.arms_shop.navigate(direction, now)
        elif self.screen == "shop":
            if direction is None:
                self.shop_direction = None
            elif direction != self.shop_direction or now >= self.shop_repeat_at:
                self.shop_direction, self.shop_repeat_at = direction, now + 0.22
                step = -1 if direction in ("up", "left") else 1
                if direction in ("left", "right"):
                    self._change_shop_tab(step)
                elif stock := self._shop_stock():
                    self._choose_ware((self.shop_selection + step) % len(stock))
        elif self.screen == "shalehorn_intro":
            self.shalehorn_intro.update(now)
        elif self.screen == "temur_rescue":
            self.mine_story.update_rescue(now)
        elif self.screen == "cave_walk":
            self.mine_story.update_walk(now)
        elif self.screen == "entrance_collapse":
            self.mine_story.update(now)
        elif self.screen == "seal_pulse":
            self.mine_story.update_seal_pulse(now)
        elif self.screen == "workings_rupture":
            self.lower_workings.update_rupture(now)
        elif self.screen == "cordon_choice":
            if direction in ("up", "down"):
                choice = int(direction == "down")
                if choice != self.cordon.choice:
                    self.cordon.select(choice)
        elif self.screen == "faint":
            if now - self.faint_started >= 1.5:
                self._show_game_over(now)
        elif self.screen == "game_over":
            elapsed = now - self.game_over_started
            self.canvas.coords(self.feather_item, 480 + math.sin(elapsed * 1.8)*45, 180 + min(130, elapsed*25))
            if direction in ("up", "down") and now >= self.menu_nav_after:
                self.game_over_selection = 1 - self.game_over_selection
                self.menu_nav_after = now + 0.2
                for i, label in enumerate(("CONTINUE", "TITLE SCREEN")):
                    self.canvas.itemconfigure(self.game_over_options[i], text=("▶  " if i == self.game_over_selection else "") + label,
                                              fill=GOLD if i == self.game_over_selection else CREAM)
        elif self.screen in ("battle_in", "battle_out"):
            self._update_battle_transition(now)
        elif self.screen == "den_intro":
            self._update_den_intro(now)
        elif self.screen == "waterway_scene":
            self.windehus.deep.update_scene(now)
        elif self.screen == "level_scene":
            if self._scene_host():
                self._scene_host().update_scene(now)
        elif self.screen == "tomb_seal":
            if self.windehus.underground.puzzle is not None:
                self.windehus.underground.puzzle.navigate(direction, now)
        elif self.screen == "level_choice" and hasattr(self._scene_host(), "navigate"):
            self._scene_host().navigate(direction, now)
        elif self.screen == "level_choice":
            ways = ("up", "down", "left", "right") if getattr(self._scene_host(), "sideways", False) else ("up", "down")
            if direction in ways and self._scene_host() is not None:
                choice = int(direction in ("down", "right"))
                if choice != self._scene_host().choice:
                    self._scene_host().select(choice)
        elif self.screen == "battle":
            self.battle.navigate(direction, now)
            previous_phase = self.battle.phase
            self.battle.update(now)
            if previous_phase != "result" and self.battle.phase == "result" and self.battle.model.outcome == "victory":
                self._play_music(VICTORY_MUSIC, loops=0, fade_ms=100)
            elif previous_phase != "result" and self.battle.phase == "result" and self.battle.model.outcome == "defeat":
                self.screen, self.faint_started = "faint", now
                self._play_music(GAME_OVER_MUSIC, loops=0, fade_ms=200)
        elif self.screen == "astral":
            if shoulder_step:
                self.astral_page.change_member(shoulder_step)
            if direction is None:
                self._astral_direction_armed = True
            self.astral_page.navigate(direction if self._astral_direction_armed else None, now)
            self.astral_page.update(now)
        elif self.screen == "game" and self.game_menu.active:
            # Equipment, Crescendo, Status, and Items use the shoulder buttons.
            if shoulder_step:
                self.game_menu.change_equipment_member(shoulder_step)
            self.game_menu.navigate(direction, now)
        elif self.screen == "game" and self._departure:
            self._departure.update(now)
        elif self.screen == "game" and not self.dialogue.active:
            # One input step is one complete tile. Retri never rests across a
            # floor/wall edge, even when a direction is held.
            ready = self._advance_field_step(now)
            active = direction
            if ready is None or self.screen != "game" or self.dialogue.active or self.game_menu.active:
                pass                            # still between two tiles, or this tile has something to say
            elif active:
                first_beat, started = ready
                if active != self.held_direction and self.field_step is None:
                    self.held_direction = active
                    self.next_step_at = now
                if now >= self.next_step_at:
                    dx, dy = DIRECTIONS[active]
                    old_direction, old_frame = self.direction, self.walk_frame
                    self.direction = active
                    nx, ny = self.x + dx * TILE, self.y + dy * TILE
                    next_tile = (int(nx // TILE), int(ny // TILE))
                    if self.in_town and self.windehus.passage(next_tile):
                        if not self._area_step_latch:
                            self.windehus.go(next_tile)
                    elif self.outdoors and not self.in_town and next_tile in TOWN_ROAD:
                        if not self._area_step_latch:
                            self.windehus.go_up_the_road()
                    elif self.outdoors and not self.in_town and next_tile == TRAIL_EAST and self.sentry.open:
                        if not self._area_step_latch:
                            self.windehus.go_east()
                    elif self.outdoors and not self.in_town and next_tile == DROVERS_WEST and self.drovers_gate.open:
                        if not self._area_step_latch:
                            self.windehus.go_west()
                    elif self.outdoors and not self.in_town and self.windehus.chapel.leads_down(next_tile):
                        if not self._area_step_latch:
                            self.windehus.go_down_chapel(next_tile)
                    elif (self.outdoors and not self.in_town and next_tile == CLIFF_ARCH
                          and not self.windehus.gates.barred_outside(next_tile)):
                        if not self._area_step_latch:
                            self.windehus.descend(CULVERT)
                    elif self.outdoors and not self.in_town and next_tile == GRASS_ENTRY:
                        if not self._area_step_latch:
                            self._change_area(False)
                    elif not self.outdoors and self.in_chamber and next_tile == self.inner_door:
                        if not self._area_step_latch:
                            self._interact_quarry()          # an open door: they walk out of it
                    elif not self.outdoors and self.in_chamber and self.boss_cleared and next_tile == (70, 8):
                        if not self._area_step_latch:
                            self._change_area(True)
                    elif self._can_walk_world(nx, ny):
                        previous_music = self._area_music() if self.outdoors else None
                        self._set_off(nx, ny, started, first_beat, now)
                        if self.outdoors and self._area_music() != previous_music:
                            self._start_area_music()
                        self._area_step_latch = False
                    else:
                        self.walk_frame = 0
                        if (self.direction, self.walk_frame) != (old_direction, old_frame):
                            self._update_world()
                    self.next_step_at = self.field_step.started + self.field_step.seconds if self.field_step else now + STEP_INTERVAL
            else:
                self.held_direction = None
                self._area_step_latch = False
                if self.field_step is None and self.walk_frame != 0:
                    self.walk_frame = 0
                    self._update_world()
        if self.screen == "game" and hasattr(self, "save_sphere_frames"):
            self._update_shalehorn_shake(now)
            self.canvas.itemconfigure("save_sphere", image=self.save_sphere_frames[int(now*2)%4])
            self.mine_story.animate_stair(now)
            self.side_drift.animate(now)
            self.mine_look.footfalls.draw(now)
            if not self.outdoors:
                self._animate_light(now)
                if self._in_den():
                    self._animate_den(now)
                else:
                    self.mine_look.animate(now)
            self.windehus.animate(now)
            self.riding.update(now)
            self.roost.animate(now)
            self.river.animate(now)
            self.meadow_wind.animate(now)
            self.sentry.update(now)
            for stone in self.stones.values():
                stone.animate(now)
            if self.in_chamber and not self.outdoors and not self.boss_cleared:
                pause = 8
                frame = max(0, int(now * 6) % (pause + len(self.ondastela_frames)) - pause)
                if frame != self.ondastela_frame:
                    self.ondastela_frame = frame
                    self.canvas.itemconfigure(self.ondastela_item, image=self.ondastela_frames[frame])
            self._update_interaction_hint()
            self.windehus.headwaters.edge_the_small_print()
            self.windehus.glasshouse.edge_the_small_print()
            self.windehus.lamp_road.edge_the_small_print()
            self.windehus.lake.edge_the_small_print()
            self._paint_ahead()
        elif self.screen in ("level_scene", "level_choice", "cordon_choice"):
            self.meadow_wind.animate(now)       # the wind doesn't hold its breath while people talk
        if self.screen in ("menu", "settings", "notice"):
            self.title_art.advance(now)
            if now >= self.menu_anim_at:
                self.menu_anim_at = now + 0.04
                if self.screen == "menu":
                    self._draw_menu()
                elif self.screen == "settings":
                    self._draw_settings()
                else:
                    self._draw_notice(self.notice_message)

    def _close(self) -> None:
        if getattr(self, "game_menu", None) is not None:
            self.game_menu.close()
        if getattr(self, "battle", None) is not None:
            self.battle.close()
        if hasattr(self, "tick_after"):
            self.root.after_cancel(self.tick_after)
        if self.pygame is not None:
            try:
                self._stop_cavern_music()
                self.pygame.quit()
            except self.pygame.error:
                pass
        if hasattr(ctypes, "windll"):
            remove_font = ctypes.windll.gdi32.RemoveFontResourceExW
            remove_font.argtypes = (ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_void_p)
            remove_font.restype = ctypes.c_bool
            for path in self._font_handles:
                remove_font(path, 0x10, None)
        self.root.destroy()


if __name__ == "__main__":
    CaldronaLite()
