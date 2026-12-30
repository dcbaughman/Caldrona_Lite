"""Draw Odra's Flute and its song for the Story page, and make the sounds of the black thorn's opening.

    python prepare_flute.py

    assets/items/story/flute.png    pale stone, gold fittings, five holes, blue crystal let into it (32 x 32)
    assets/items/story/song.png     a rubbing with the five notes on it, high and low as the bells ring them
    assets/items/story/refrain.png  the Ferryman's Refrain, the way it's cut in the rib of his boat
    assets/hushwood/flute-held.png  the flute as Temur holds it up, for the little figure in the field
    assets/audio/flute-<word>.wav   its five notes, at the pitch of the songhouse's bells (prepare_city.py)
    assets/audio/mountain-answer.wav, river-quiet.wav   what comes back, and the river by itself, which loops
"""
from math import exp, pi, sin
from pathlib import Path
import random

import pygame

from prepare_gates import write
import prepare_town_tiles as T

ASSETS = Path(__file__).resolve().parent / "assets"
RATE = 22050
IVORY = ((74, 66, 62), (128, 116, 102), (178, 166, 146), (214, 204, 184), (238, 232, 216), (252, 250, 242))
GOLD = ((92, 60, 20), (146, 104, 34), (204, 158, 58), (242, 208, 108))
BLUE = ((24, 48, 104), (44, 96, 176), (92, 168, 232), (190, 232, 255))
PITCH = {"shala": 440.0, "rivo": 587.33, "luma": 659.26, "kanta": 739.99, "dorma": 293.66}


def flute():
    """Lying across the slot from the bottom left to the top right, lit from above."""
    s = T.surface(32, 32)
    long = 17.5
    for y in range(32):
        for x in range(32):
            along, across = ((x - 15.5) - (y - 15.5)) * .7071, ((x - 15.5) + (y - 15.5)) * .7071
            half = 2.75 + (.7 if abs(along) > long - 2 else 0) + (.55 if -10.4 < along < -7.6 or 11.4 < along < 13 else 0)
            if abs(along) > long or abs(across) > half:
                continue
            tone = 3.6 - across * .85
            ring = abs(along) > long - 2 or -10.4 < along < -7.6 or 11.4 < along < 13
            s.set_at((x, y), T.ramp(GOLD, max(0, min(3, tone - 1.5))) if ring else T.ramp(IVORY, max(0, min(5, tone))))
    for n in range(5):                                                   # five holes, and a crystal between each two
        for at, inks in ((-5.6 + n * 3.6, (IVORY[0], IVORY[1])), (-3.8 + n * 3.6, (BLUE[2], BLUE[1]))):
            x, y = round(15.5 + at * .7071), round(15.5 - at * .7071)
            if at < 10.5:
                s.set_at((x, y), inks[0])
                s.set_at((x, y + 1), inks[1])
    at = -13.0                                                           # and a larger one by the mouthpiece
    x, y = round(15.5 + at * .7071), round(15.5 - at * .7071)
    for dx, dy, ink in ((0, 0, BLUE[3]), (1, 0, BLUE[2]), (0, 1, BLUE[1]), (-1, 0, BLUE[1]), (0, -1, BLUE[2])):
        s.set_at((x + dx, y + dy), ink)
    T.soft_outline(s)
    return s


def song(words=("shala", "rivo", "luma", "kanta", "dorma"), wood=None):
    s = pygame.image.load(str(ASSETS / "items" / "story" / "rubbing.png")).copy()
    coal = s.get_at((16, 7))[:3]
    for y in range(7, 25):
        for x in range(7, 25):
            if s.get_at((x, y))[3] and not (x in (7, 24) and y in (7, 24)):
                s.set_at((x, y), T.mix(coal, (20, 20, 26), .5 + T.noise(x, y, 71) * .3) if wood is None else
                         T.mix(wood[(y // 3 + (x > 15)) % 2], wood[2], (T.noise(x, y * 4, 71) > .6) * .6 + (y % 6 == 0) * .4))
    high = {word: 19 - round((note - 290) / 45) for word, note in PITCH.items()}
    for n, word in enumerate(words):
        x, y = 9 + n * 3, high[word]
        for dx, dy, ink in ((0, 0, BLUE[3]), (1, 0, BLUE[2]), (0, 1, BLUE[2]), (1, 1, BLUE[1]), (1, -1, BLUE[2]), (1, -2, BLUE[2]), (1, -3, BLUE[1])):
            s.set_at((x + dx, y + dy), ink)
    return s


def in_hand():
    """Eight pixels of it, held out to the right."""
    s = T.surface(9, 3)
    for x in range(9):
        s.set_at((x, 0), IVORY[5] if x not in (0, 8) else GOLD[3])
        s.set_at((x, 1), GOLD[2] if x in (0, 2, 8) else BLUE[2] if x in (4, 6) else IVORY[3])
    return s


def breath(rng):
    held = [0.0, 0.0]

    def air():
        held[0] += .5 * (rng.uniform(-1, 1) - held[0])
        held[1] += .12 * (held[0] - held[1])
        return held[0] - held[1]
    return air


def note(pitch, seconds, rng):
    """A stone flute in the open: slow to speak, a little unsteady, more breath than edge, and a wood to ring in."""
    air, dry, turn = breath(rng), [], 0.0
    for i in range(round(RATE * seconds)):
        t = i / RATE
        speak = min(1, t / .11) ** 1.5 * (1 if t < seconds * .55 else exp(-(t - seconds * .55) * 3.4))
        turn += 2 * pi * pitch * (1 + .0045 * sin(2 * pi * 4.7 * t) * min(1, t / .6)) / RATE
        tone = .74 * sin(turn) + .17 * sin(2 * turn + .4) + .07 * sin(3 * turn) + .02 * sin(4 * turn)
        dry.append(speak * (tone * .72 + air() * (.16 + .5 * exp(-t * 16))))
    wet = list(dry)
    for late, loud in ((.127, .34), (.211, .26), (.347, .2), (.523, .13), (.71, .08)):
        step = round(late * RATE)
        for i in range(step, len(wet)):
            wet[i] += dry[i - step] * loud
    out = round(.25 * RATE)
    return [v * min(1, (len(wet) - i) / out) for i, v in enumerate(wet)]


def answer(rng):
    """Far off and very low: two notes of the same chord, coming up out of the ground and going back."""
    held, out = [0.0], []
    for i in range(round(RATE * 4.6)):
        t = i / RATE
        swell = min(1, t / 1.3) ** 2 * min(1, max(0, 4.6 - t) / 2.2) ** 1.4
        held[0] += .02 * (rng.uniform(-1, 1) - held[0])
        out.append(swell * (.5 * sin(2 * pi * 73.42 * t + .8 * sin(2 * pi * .7 * t)) + .3 * sin(2 * pi * 110 * t)
                            + .16 * sin(2 * pi * 146.83 * t + sin(2 * pi * 2.1 * t)) + held[0] * 1.6))
    return out


def river(rng):
    """Six seconds of water going by, its end laid over its beginning so that it goes round without a seam."""
    seconds, lap = 6.0, 1.0
    rush, low, out = 0.0, 0.0, []
    for i in range(round(RATE * (seconds + lap))):
        t = i / RATE
        rush += .3 * (rng.uniform(-1, 1) - rush)
        low += .035 * (rng.uniform(-1, 1) - low)
        out.append(rush * .22 * (.75 + .25 * sin(2 * pi * t / 1.5)) + low * 1.1 * (.8 + .2 * sin(2 * pi * t / 3)))
    n, over = round(RATE * seconds), round(RATE * lap)
    return [out[i] * (i / over) + out[n + i] * (1 - i / over) if i < over else out[i] for i in range(n)]


def save(path, samples):
    turn = iter(samples)
    write(path, len(samples) / RATE, lambda t: next(turn, 0.0))


def main():
    pygame.display.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)
    story = ASSETS / "items" / "story"
    pygame.image.save(flute(), str(story / "flute.png"))
    pygame.image.save(song(), str(story / "song.png"))
    pygame.image.save(song(("dorma", "luma", "kanta", "rivo", "shala"), ((86, 58, 38), (98, 68, 44), (46, 30, 22))), str(story / "refrain.png"))
    pygame.image.save(in_hand(), str(ASSETS / "hushwood" / "flute-held.png"))
    rng, audio = random.Random(5), ASSETS / "audio"
    for word, pitch in PITCH.items():
        save(audio / f"flute-{word}.wav", note(pitch, 3.4 if word == "dorma" else 2.6, rng))
    save(audio / "mountain-answer.wav", answer(rng))
    save(audio / "river-quiet.wav", river(rng))


if __name__ == "__main__":
    main()
