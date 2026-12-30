"""What Theo the miner has to say before anybody first lays a hand on the blue stone.

He calls out from the chamber's door and walks in to them. A stone only wakes for a journeyman, which is anybody
who has left home and not turned back; it is cold glass to everybody else. What it gives you, it gives you for
good, and there is more than one stone. He says it once, the first time they reach for it; then the stone opens
(astral_scene.py), and he goes back to his work.

    cave_story: stone_warning, once he has said it
"""
from dialogue import DialogueLine

FLAG = "stone_warning"
THEO = "Theo"
CALLS = ((THEO, "Hold on! Not yet. Take your hand away from that."),)
WARNING = (
    (THEO, "I've had my hands all over it. It's cold glass to me, and to the whole crew."),
    (THEO, "A stone only wakes for a journeyman. Somebody who's left home, and not turned back."),
    ("Retri", "I was only delivering bearings."),
    (THEO, "Did you turn back?"),
    ("Retri", "...No."),
    (THEO, "Then it'll wake for you. So I'll tell you what my gran told me."),
    (THEO, "There was a ferry lad who set out with nothing but a lamp."),
    (THEO, "At the first stone he came to, he took what it gave him. Strong as a bull, after."),
    (THEO, "Then he walked on, and one day he found the stone that was meant for him."),
    (THEO, "He stood in front of it until his lamp went out. It never even flickered."),
    (THEO, "He was spoken for."),
    ("Temur", "Is that a true story?"),
    (THEO, "She had the lamp."),
    (THEO, "They don't let go, that's all. And this isn't the only one."),
    (THEO, "Read what it offers you. If it isn't you, leave it, and walk on."),
    (THEO, "Nobody was ever worse off for waiting."),
)


class StoneWarning:
    def __init__(self, app):
        self.app = app

    def owed(self):
        return not self.app.cave_story.get(FLAG) and not self.app.astral_sync

    def _say(self, lines, then):
        a = self.app
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        temur = any(person["name"] == "Temur" for person in a.party)
        a.dialogue.show([DialogueLine(*line) for line in lines if line[0] != "Temur" or temur], on_complete=then)

    def give(self, then):
        """The whole scene, and then whatever comes of touching the stone."""
        self.app.cave_story[FLAG] = True
        self.then = then
        self.usual = self.app.dialogue_actors.get(THEO.casefold())     # where he stands the rest of the time
        self._say(CALLS, self._walk_in)

    def _walk_in(self):
        a = self.app
        x, y = a.inner_door
        a.stage.bring(THEO, THEO, (x, y - 1), "up")
        line = [a.stage._tile(px, py) for _, px, py, _ in a.stage._line()]
        beside = a.stage._beside(line[0], a.direction, {*line, a.stone_tile}) or (x, y - 2)
        dx, dy = line[0][0] - beside[0], line[0][1] - beside[1]
        way = ("right" if dx > 0 else "left") if abs(dx) > abs(dy) else "down" if dy > 0 else "up"
        a.stage.walk({THEO: (beside, way)}, self._talk, others="stay")

    def _talk(self):
        a = self.app
        a.stage.turn(a._field_party()[0]["name"], a.stage.facing_to(THEO))
        self._say(WARNING, self._walk_out)

    def _walk_out(self):
        x, y = self.app.inner_door
        self.app.stage.walk({THEO: ((x, y - 1), "down")}, self._finish, others="stay")

    def _finish(self):
        a = self.app
        a.stage.dismiss(THEO)
        if self.usual is not None:
            a.dialogue_actors[THEO.casefold()] = self.usual
        a.direction = a.stage.toward(a.stone_tile)
        a._update_world()
        self.then()
