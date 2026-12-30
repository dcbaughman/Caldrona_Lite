"""Run this file in PyCharm to walk the sunken city now, before anything in the tomb can drop its key.

It starts in Odra's vault, in front of the river door, with the River Key in hand. Everything after
that is the game itself. Your journeys are out of reach: anything saved here goes in a folder of its
own, thrown away when the window closes."""
from pathlib import Path
import shutil
import tempfile

import Caldrona_Lite as game
from combat_trial import practice_battle
from recruits import own_what_is_worn
import river_key
import tomb_map


class CityWalk(game.CaldronaLite):
    def __init__(self):
        self.scratch = Path(tempfile.mkdtemp(prefix="caldrona-city-walk-"))
        self.begun = False
        super().__init__()

    @property
    def save_directory(self):
        return self.scratch

    def _start_title_music(self):
        """The title screen has just been drawn. The first time, go straight past it."""
        if self.begun:
            super()._start_title_music()
            return
        self.begun = True
        self._start_cavern()
        self.dialogue.clear()
        self.opening_intro_active = False
        self.party[:] = practice_battle(6).party
        own_what_is_worn(self.party, self.gear_inventory)
        self.hp, self.level, self.xp = (self.party[0][stat] for stat in ("hp", "level", "xp"))
        self.grass_intro_seen = self.boss_cleared = self.route_map = self.cordon_open = True
        self.temur_story = "joined"
        self.cave_story.update(call_stone_lead=True, east_trail_open=True, towpath_cut_marker=True,
                               towpath_dregs_fled=True, **{river_key.FLAG: True})
        self.cave_story["tomb"] = dict(tomb_map.fresh_progress(), entered=True, warned=True, woken=True, done=True,
                                       seals=list(tomb_map.SEAL_ORDER),
                                       words=[word for word in tomb_map.WORDS if word != "nokta"])
        self._change_area(True)
        self.windehus.resume_tomb(tomb_map.RIVER_DOOR[0], "up")

    def _close(self):
        super()._close()
        shutil.rmtree(self.scratch, ignore_errors=True)


if __name__ == "__main__":
    CityWalk()
