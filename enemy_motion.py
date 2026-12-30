"""Native-pixel enemy motion shared by combat and the title-screen preview."""

from dataclasses import dataclass
from math import pi, sin
import tkinter as tk
import frog_motion


TICKS_PER_SECOND = 12
OUTLINE = "#08070b"
BROOD_SHADE_STEPS = 10


@dataclass(frozen=True)
class EnemyMotion:
    label: str
    rest_ticks: int
    offsets: tuple[tuple[int, int], ...]
    atlas: str | None = None
    poses: tuple[int, ...] = ()
    pose_fps: int | None = None
    ticks_per_second: int = TICKS_PER_SECOND
    action_poses: tuple[int, ...] = ()
    extra_poses: tuple[int, ...] = ()
    action_fps: int = 18


# Windup, lift, strike at 3/18 s, follow-through, recovery. The same atlas
# supplies quiet breathing poses 1 and 2 to the sprite lab and to battle.
DREG_STRIKE = (3, 4, 4, 5, 5, 6, 6, 7, 7, 1, 0)
STRIKE_FPS = 18
DREG_CONTACT = DREG_STRIKE.index(5) / STRIKE_FPS


def lunge_offset(elapsed):
    """Forward travel in battle pixels, also used for scrubbing the lab."""
    return int(18 * max(0, 1 - abs(elapsed - .18) / .18))

MOTIONS = {
    "spider.png": EnemyMotion(
        "Alternating leg twitch", 19, ((0, 0), (1, 0), (2, -1), (1, 0), (-1, 0)),
        "spider-stride.png", (0, 1, 2, 3, 0),
    ),
    "hollow-weaver.png": EnemyMotion(
        "Measured leg taps", 25, ((0, 0), (1, -1), (1, -2), (0, -1), (-1, 0)),
        "hollow-weaver-stride.png", (0, 1, 1, 2, 3),
    ),
    "brood-stalker.png": EnemyMotion(
        "Braced lunge", 23, ((0, 0), (-1, 1), (-2, 2), (3, -1), (1, 0)),
        "brood-stalker-stride.png", (0, 1, 2, 3, 0), ticks_per_second=10,
    ),
    "spiderling.png": EnemyMotion(
        "Quick scuttle", 15, ((0, 0), (1, 0), (2, -1), (-1, 0), (0, 0)),
        "spiderling-stride.png", (0, 1, 2, 3, 0), ticks_per_second=16,
    ),
    "bat.png": EnemyMotion(
        "Wing flutter", 12, ((0, 0), (0, -3), (1, -6), (1, -4), (0, -1), (-1, -3)),
        "bat-wings.png", (0, 1, 0, 2, 3, 2), pose_fps=12,
    ),
    "crawler.png": EnemyMotion(
        "Scuttle and horn dip", 24, ((0, 0), (-1, 0), (2, -1), (2, 0), (1, 0)),
        "crawler-stride.png", (0, 1, 2, 3, 0),
    ),
    "cinder-hornet-wild.png": EnemyMotion(
        "Wing buzz", 9, ((0, 0), (2, -2), (-2, -3), (2, -4), (-1, -2), (1, -1)),
        "cinder-hornet-wild-wings.png", (0, 1, 0, 2, 3, 2), pose_fps=24,
        action_poses=(1, 0, 2, 2, 3, 2, 0, 1, 0, 2, 3, 2, 0), action_fps=24,
    ),
    "ashmane-wolf-wild.png": EnemyMotion(
        "Prowling feint", 19, ((0, 0), (-2, 1), (-2, 2), (3, -1), (2, 0), (1, 0)),
        "ashmane-wolf-wild-prowl.png", (0, 1, 2, 3, 2, 0),
        action_poses=(0, 1, 1, 2, 3, 3, 3, 0, 1, 0),
    ),
    "torshield-ram-wild.png": EnemyMotion(
        "Hoof stamp", 22, ((0, 0), (-1, -1), (-1, -3), (2, 1), (1, 0)),
        "torshield-ram-wild-stride.png", (0, 1, 2, 3, 0), ticks_per_second=8,
        action_poses=(1, 1, 3, 3, 2, 2, 1, 0),
    ),
    "emberwraith.png": EnemyMotion(
        "Ground-level ooze", 6, ((0, 0), (-1, 0), (2, 0), (4, 0), (3, 0), (1, 0), (0, 0)),
        "emberwraith-ooze.png", (0, 1, 2, 3, 4, 5, 0), ticks_per_second=9,
    ),
    "silk-sarcophagus.png": EnemyMotion("Silk drift", 0, ()),
    "den-mother.png": EnemyMotion(
        "Leg twitch and Last Brood", 22, ((0, 0), (-1, 0), (-2, -1), (-2, -2), (1, 0), (1, 1)),
        "den-mother-stride.png", (0, 1, 2, 3, 2, 0), ticks_per_second=10,
    ),
    "shalehorn.png": EnemyMotion("Shale shudder", 29, ((0, 0), (-2, 0), (2, -1), (-1, 0), (1, 1))),
    "ember-wyvern.png": EnemyMotion("Coil shift", 21, ((0, 0), (-1, 0), (-3, 0), (3, 0), (1, 0))),
    "sumpmaw.png": EnemyMotion(
        "Slow breath and blink", 18, ((0, 0), (0, -1), (0, -1), (0, -1), (1, 0), (0, 0)),
        "sumpmaw-breath.png", (0, 1, 2, 2, 1, 3), ticks_per_second=8,
    ),
    frog_motion.SPRITE: EnemyMotion(
        "Breathe and lash", 0, tuple((int(1 <= i <= 4), 0) for i in range(len(frog_motion.BREATH))),
        "waterway-frog-stride.png", frog_motion.BREATH, ticks_per_second=12, action_poses=frog_motion.STRIKE,
        extra_poses=(frog_motion.DRIVEN, *frog_motion.VENOM.values()), action_fps=frog_motion.FPS,
    ),
    "drain-toad.png": EnemyMotion(
        "Throat pulse and hop", 18, ((0, 0), (0, 0), (1, -4), (2, -2), (1, 0)),
        "drain-toad-stride.png", (0, 1, 3, 2, 0), ticks_per_second=10,
    ),
    "bilge-rat-wild.png": EnemyMotion(
        "Sniff and scuttle", 16, ((0, 0), (1, 0), (2, -1), (1, 0), (-1, 0)),
        "bilge-rat-wild-stride.png", (0, 1, 2, 3, 0),
        action_poses=(3, 0, 1, 2, 2, 1, 0, 3, 0),
    ),
    "murkling-wild.png": EnemyMotion(
        "Rolling swell", 4, ((0, 0), (1, 0), (2, 0), (1, 0), (0, 0), (0, 0), (0, 0),
                             (-1, 0), (-2, 0), (-2, 0), (-1, 0), (-1, 0), (0, 0)),
        "murkling-wild-stride.png", (0, 1, 2, 1, 0, 5, 0, 6, 3, 4, 3, 6, 0), ticks_per_second=10,
        action_poses=(1, 2, 6, 3, 4, 4, 3, 6, 0, 1, 0),
    ),
    "dreg-vetch.png": EnemyMotion(
        "Dock hook", 6, ((0, 0), (1, 0), (1, 0), (1, 0), (0, 0), (0, 0), (-1, 0), (0, 0)),
        "dreg-vetch-stride.png", (0, 1, 1, 1, 0, 0, 2, 0), ticks_per_second=8, action_poses=DREG_STRIKE,
    ),
    "dreg-bruiser.png": EnemyMotion(
        "Buckler brace", 9, ((0, 0), (-1, 0), (0, 0), (1, 0), (1, 0), (1, 0), (1, 0), (0, 0)),
        "dreg-bruiser-stride.png", (0, 2, 0, 1, 1, 1, 1, 0), ticks_per_second=8, action_poses=DREG_STRIKE,
    ),
    "dreg-thief.png": EnemyMotion(
        "Drive Toad", 5, ((0, 0), (1, 0), (1, 0), (0, 0), (-1, 0), (-1, 0), (0, 0)),
        "dreg-thief-stride.png", (0, 1, 1, 0, 2, 2, 0), ticks_per_second=9, action_poses=DREG_STRIKE,
    ),
    "briar-shrike.png": EnemyMotion(
        "Wing swoop", 9, ((0, 0), (2, -2), (-2, -3), (2, -4), (-1, -2), (1, -1)),
        "briar-shrike-wings.png", (0, 1, 0, 2, 3, 2), pose_fps=14,
        action_poses=(1, 0, 2, 2, 3, 2, 0, 1, 0, 2, 3, 2, 0), action_fps=16,
    ),
    "crag-lynx.png": EnemyMotion(
        "Gale prowl", 19, ((0, 0), (-2, 1), (-2, 2), (3, -1), (2, 0), (1, 0)),
        "crag-lynx-prowl.png", (0, 1, 2, 3, 2, 0),
        action_poses=(0, 1, 1, 2, 3, 3, 3, 0, 1, 0),
    ),
    "marker-golem.png": EnemyMotion(
        "Cairn stomp", 22, ((0, 0), (-1, -1), (-1, -2), (2, 1), (1, 0)),
        "marker-golem-stride.png", (0, 1, 2, 3, 0), ticks_per_second=8,
        action_poses=(1, 1, 3, 3, 2, 2, 1, 0),
    ),
    "burr-crow.png": EnemyMotion(
        "Wing flap", 9, ((0, 0), (2, -2), (-2, -3), (2, -4), (-1, -2), (1, -1)),
        "burr-crow-wings.png", (0, 1, 0, 2, 3, 2), pose_fps=12,
        action_poses=(1, 0, 2, 2, 3, 2, 0, 1, 0, 2, 3, 2, 0), action_fps=16,
    ),
    "winnowing-owl.png": EnemyMotion(
        "Winnow Lash", 14, ((0, 0), (-1, -2), (-1, -3), (4, 1), (1, 0), (0, 0)),
        "winnowing-owl-wings.png", (0, 1, 1, 2, 3, 0), pose_fps=7, ticks_per_second=8,
        action_poses=(0, 1, 1, 2, 2, 2, 3, 3, 0), action_fps=9,
    ),
    **{f"{name}.png": EnemyMotion(
        "Prowling feint", 19, ((0, 0), (-2, 1), (-2, 2), (3, -1), (2, 0), (1, 0)),
        f"{name}-prowl.png", (0, 1, 2, 3, 2, 0),
        action_poses=(0, 1, 1, 2, 3, 3, 3, 0, 1, 0),
    ) for name in ("ditch-badger", "harrow")},
    "scarecrow-stalk.png": EnemyMotion(
        "Tethered run down", 16,
        ((0, 0), (0, 0), (-1, 0), (-2, -1), (-2, -1), (5, 1), (2, 2), (1, 1), (0, 0)),
        "scarecrow-stalk-prowl.png", (0, 0, 0, 1, 1, 2, 3, 3, 0), ticks_per_second=6,
        action_poses=(0, 1, 1, 1, 2, 2, 3, 3, 3, 0), action_fps=8,
    ),
    "bracken-boar.png": EnemyMotion(
        "Heavy stride", 22, ((0, 0), (-1, -1), (-1, -2), (2, 1), (1, 0)),
        "bracken-boar-stride.png", (0, 1, 2, 3, 0), ticks_per_second=8,
        action_poses=(1, 1, 3, 3, 2, 2, 1, 0),
    ),
    "hay-golem.png": EnemyMotion(
        "Grinding knuckle-slam", 26,
        ((0, 0), (0, 0), (-1, 0), (-1, -1), (2, 2), (1, 1), (0, 1), (0, 0)),
        "hay-golem-stride.png", (0, 0, 0, 1, 2, 3, 3, 0), ticks_per_second=5,
        action_poses=(0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 0), action_fps=7,
    ),
    "dreg-rustler.png": EnemyMotion(
        "Paying out rope", 6, ((0, 0), (1, 0), (1, 0), (0, 0), (-1, 0), (-1, 0), (0, 0)),
        "dreg-rustler-stride.png", (0, 1, 1, 0, 2, 2, 0), ticks_per_second=9, action_poses=DREG_STRIKE,
    ),
    "dreg-burr.png": EnemyMotion(
        "Paying out rope", 6, ((0, 0), (1, 0), (1, 0), (0, 0), (-1, 0), (-1, 0), (0, 0)),
        "dreg-burr-stride.png", (0, 1, 1, 0, 2, 2, 0), ticks_per_second=9, action_poses=DREG_STRIKE,
    ),
    "drover.png": EnemyMotion(
        "Up on Admiral", 12, ((0, 0), (0, -1), (0, -1), (0, 0), (0, 0)),
        "drover-stride.png", (0, 1, 1, 0, 2), ticks_per_second=7, extra_poses=(3, 4, 5, 6),
    ),
    "drover-afoot.png": EnemyMotion(
        "On his own two feet", 6, ((0, 0), (1, 0), (1, 0), (0, 0), (-1, 0), (-1, 0), (0, 0)),
        "drover-afoot-stride.png", (0, 1, 1, 0, 2, 2, 0), ticks_per_second=9, action_poses=DREG_STRIKE,
    ),
    "cinder-scarab.png": EnemyMotion(
        "Solar carapace flare", 6, ((0, 0), (1, 0), (1, -1), (2, -1), (1, 0), (0, 0)),
        "cinder-scarab-stride.png", (0, 4, 0, 5, 0, 0), ticks_per_second=10,
        action_poses=(1, 1, 2, 2, 2, 1, 3, 0),
    ),
    "votive.png": EnemyMotion(
        "Rattle, falling dust & solar flare", 6,
        ((0, 0), (-2, 0), (2, -1), (-1, 0), (0, 0), (0, -1), (1, -2), (0, -1), (-1, 0), (0, 0)),
        "votive-stride.png", (0, 4, 5, 6, 7, 0, 1, 0, 3, 0), ticks_per_second=9,
        action_poses=(1, 1, 2, 2, 2, 2, 1, 3, 0),
    ),
    "gravehand.png": EnemyMotion(
        "Creeping finger-wave & slap", 5,
        ((0, 0), (0, -1), (1, -1), (1, 0), (0, -1), (0, 0), (-1, 0), (0, 0), (0, 0)),
        "gravehand-stride.png", (0, 4, 5, 6, 7, 6, 5, 4, 0), ticks_per_second=9,
        action_poses=(1, 1, 2, 2, 2, 2, 1, 3, 0),
    ),
    "sepulcher-hound.png": EnemyMotion(
        "Ancient stone breath & leap", 10,
        ((0, 0), (0, -1), (0, -1), (0, -1), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0)),
        "sepulcher-hound-stride.png", (0, 4, 5, 6, 6, 7, 5, 4, 0), ticks_per_second=6,
        action_poses=(1, 1, 1, 2, 2, 2, 2, 2, 1, 3, 0),
    ),
    "pallbearer.png": EnemyMotion(
        "Sealed breathing and split solar core", 6, ((0, 0), (0, -1), (0, -2), (1, -1), (0, 0)),
        "pallbearer-breath.png", (0, 1, 2, 1, 3), ticks_per_second=8,
    ),
    "chime-wraith.png": EnemyMotion(
        "Slow bronze toll and mist drift", 8, ((0, 0), (1, -1), (1, -2), (0, -1), (-1, 0), (0, 0)),
        "chime-wraith-stride.png", (0, 1, 2, 3, 2, 1), ticks_per_second=6,
    ),
    "kiln-drowned.png": EnemyMotion(
        "Heavy wet terracotta sway", 9, ((0, 0), (0, -1), (1, -1), (1, 0), (0, 0)),
        "kiln-drowned-stride.png", (0, 1, 2, 3, 1), ticks_per_second=6,
    ),
    "sluice-eel.png": EnemyMotion(
        "Sinuous coil and lamp lure bob", 7, ((0, 0), (1, -1), (2, -1), (1, 0), (-1, 0), (0, 0)),
        "sluice-eel-stride.png", (0, 1, 2, 3, 2, 1), ticks_per_second=7,
    ),
    "watch-husk.png": EnemyMotion(
        "Austere watch weeping water", 10, ((0, 0), (0, -1), (0, -1), (0, 0), (0, 0)),
        "watch-husk-stride.png", (0, 1, 2, 3, 1), ticks_per_second=5,
    ),
    "blind-mason.png": EnemyMotion(
        "Slow stone breath under a hammer", 12, ((0, 0), (0, 0), (0, 0), (0, 0), (0, 0)),
        "blind-mason-stride.png", (0, 1, 1, 2, 0), ticks_per_second=5, action_poses=DREG_STRIKE,
    ),
    "unlit-bearer.png": EnemyMotion(
        "Lamp swing", 9, ((0, 0), (0, 0), (0, 0), (0, 0), (0, 0)),
        "unlit-bearer-stride.png", (0, 1, 1, 2, 0), ticks_per_second=6, action_poses=DREG_STRIKE,
    ),
    "hushed-chorister.png": EnemyMotion(
        "Pebbles going round", 2, ((0, 0), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0)),
        "hushed-chorister-stride.png", (0, 1, 2, 2, 1, 0), ticks_per_second=5, action_poses=DREG_STRIKE,
    ),
    "spate-hound.png": EnemyMotion(
        "Running water, standing still", 5,
        ((0, 0), (0, -1), (0, -1), (0, -1), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0)),
        "spate-hound-stride.png", (0, 4, 5, 6, 6, 7, 5, 4, 0), ticks_per_second=8,
        action_poses=(1, 1, 1, 2, 2, 2, 2, 2, 1, 3, 0),
    ),
    "granina.png": EnemyMotion(
        "Breathing, and the mane alight", 0, ((0, 0),) * 6, "granina-breath.png", (1, 2, 3, 4, 3, 2), ticks_per_second=5,
    ),
    "drowned-colossus.png": EnemyMotion(
        "Monumental tide breath & Red Night surge", 8, ((0, 0), (0, -1), (0, -2), (0, -1), (0, 0)),
        "drowned-colossus-breath.png", (0, 1, 2, 3, 1), ticks_per_second=5,
    ),
}


def idle_duration(foe):
    if foe.sprite_bob:
        return 2 * pi / 1.5
    motion = MOTIONS[foe.sprite]
    return (len(motion.offsets) + motion.rest_ticks) / motion.ticks_per_second


def idle_offset(foe, elapsed):
    if foe.sprite_bob:
        return round(sin(elapsed * 1.5)), round(foe.sprite_bob * sin(elapsed * 3))
    motion = MOTIONS[foe.sprite]
    tick = int(elapsed * motion.ticks_per_second) % (len(motion.offsets) + motion.rest_ticks)
    return motion.offsets[tick] if tick < len(motion.offsets) else (0, 0)


def load_enemy_sprite(master, folder, foe):
    sprite = tk.PhotoImage(master=master, file=str(folder / foe.sprite))
    return _finish_enemy_sprite(master, sprite, foe)


def load_enemy_frames(master, folder, foe):
    base = load_enemy_sprite(master, folder, foe)
    motion = MOTIONS[foe.sprite]
    if motion.atlas is None:
        return (base,)
    atlas = tk.PhotoImage(master=master, file=str(folder / motion.atlas))
    count = max(motion.poses + motion.action_poses + motion.extra_poses)
    return (base, *_read_atlas_row(master, atlas, foe, count, 0, atlas.height()))


def _read_atlas_row(master, atlas, foe, count, top, height):
    width = atlas.width() // count
    frames = []
    for i in range(count):
        sprite = tk.PhotoImage(master=master, width=width, height=height)
        sprite.tk.call(sprite, "copy", atlas, "-from", i * width, top, (i + 1) * width, top + height)
        frames.append(_finish_enemy_sprite(master, sprite, foe))
    return tuple(frames)


def load_garnet_frames(master, folder, foe):
    atlas = tk.PhotoImage(master=master, file=str(folder / "waterway-frog-garnet.png"))
    return _read_atlas_row(master, atlas, foe, 22, 0, atlas.height())


def load_brood_shades(master, folder, foe):
    atlas = tk.PhotoImage(master=master, file=str(folder / "den-mother-brood.png"))
    height = atlas.height() // BROOD_SHADE_STEPS
    count = max(MOTIONS[foe.sprite].poses) + 1
    return tuple(_read_atlas_row(master, atlas, foe, count, row * height, height)
                 for row in range(BROOD_SHADE_STEPS))


def enemy_pose_frame(foe, elapsed, *, action_elapsed=None):
    motion = MOTIONS[foe.sprite]
    if action_elapsed is not None and motion.action_poses:
        tick = int(max(0, action_elapsed) * motion.action_fps)
        return motion.action_poses[min(tick, len(motion.action_poses)-1)]
    if not motion.poses:
        return 0
    if motion.pose_fps is not None:
        return motion.poses[int(max(0, elapsed) * motion.pose_fps) % len(motion.poses)]
    # Grounded poses share the idle timing, but restart when the enemy lunges.
    elapsed = action_elapsed if action_elapsed is not None else elapsed
    tick = int(max(0, elapsed) * motion.ticks_per_second) % (len(motion.offsets) + motion.rest_ticks)
    return motion.poses[tick] if tick < len(motion.poses) else 0


def _finish_enemy_sprite(master, sprite, foe):
    if foe.ink_outline:
        width, height = sprite.width(), sprite.height()
        inked = tk.PhotoImage(master=master, width=width, height=height)
        opaque = {(x, y) for y in range(height) for x in range(width) if not sprite.transparency_get(x, y)}
        contour = {(x + dx, y + dy) for x, y in opaque for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))
                   if 0 <= x + dx < width and 0 <= y + dy < height} - opaque
        for x, y in contour:
            inked.put(OUTLINE, (x, y))
        inked.tk.call(inked, "copy", sprite, "-compositingrule", "overlay")
        sprite = inked
    zoom, sample = foe.sprite_scale
    enlarged = sprite.zoom(zoom)
    return enlarged.subsample(sample) if sample != 1 else enlarged
