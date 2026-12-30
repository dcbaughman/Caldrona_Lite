"""The eight elements, and icons that never disagree with what a move really does."""
from dataclasses import replace
from random import Random
import unittest

import elements as E
from abilities import learned_abilities
from battle import (BattleModel, DEPTHS_ENEMIES, DREG_LOOKOUT, DenMotherBattle, ENEMIES, ENEMY_ROSTER,
                    EmberWyvernBattle, GRASSLAND_ENEMIES, MURKLING, SumpmawBattle, VETCH, VetchBattle, WATERWAY_BEASTS)
from crescendo import LOADOUTS, MAX_CHARGE
from display_settings import ScaledCanvas
from equipment import CATALOG
from abilities import ELEMENT_FX, lesson_variant
from classes import STONE_PATHS
from research import ELEMENTAL, KITS, LESSONS, SIGNATURES, initialize_research, kit_for, lessons_for, moves_for, research_lesson
from stats import RETRI, TEMUR, member
from statuses import AILMENTS
import test_battle_ui

ALL_LESSONS = {move.id: move for group in LESSONS.values() for move in group}
ALL_LESSONS.update({move.id: move for job in KITS for move in kit_for(job)})
ALL_LESSONS.update({move.id: move for move in SIGNATURES.values()})
CRESCENDOS = [(job, move) for job, moves in LOADOUTS.items() for move in moves]
OWNER = {"unbound": "", "seer": "Seer", "tidecaller": "Tidecaller", "weaver": "Weaver", "sollers": "Sollers",
         "reliquary": "Riqizaurkeis", "saint": "Saint", "corsair": "Corsair", "ensifer": "Ensifer", "warden": "Warden"}


class Always(Random):
    """Every chance comes up."""
    def random(self):
        return 0.0


class Watched(BattleModel):
    def _hit_target(self, damage, physical=False, element=None, **rest):
        self.__dict__.setdefault("dealt", []).append(("physical" if physical else "magical", element))
        super()._hit_target(damage, physical, element, **rest)


def hero(job, weapon="embersteel_blade", **extra):
    who = member("Retri", RETRI)
    who.update(job=job or None, level=25, max_hp=400, hp=300, max_mp=99, mp=99, crescendo_charge=MAX_CHARGE,
               equipment={"weapon": weapon}, researched=list(ALL_LESSONS), **extra)
    return who


def fight(who):
    friend = member("Temur", TEMUR)
    friend.update(level=25, max_hp=400, hp=200)
    foe = replace(ENEMIES[0], hp=99999, trait="", evasion=0, elements=())
    model = Watched([foe, foe], party=[who, friend], rng=Always(1), status_rng=Always(1), crit_rng=Random(1))
    return model


class ElementTests(unittest.TestCase):
    def cast(self, move, job):
        who = hero(job)
        model = fight(who)
        mark = E.badge(move, who)
        if move in [m for _, m in CRESCENDOS]:
            who["crescendo_choice"], who["crescendo_progress"] = move.id, 10 ** 6
            who["crescendos"] = {job: move.id}
            model._crescendo_strike(move, who, [0]) if mark.kind else model._crescendo_support(move, who)
        else:
            target = {"single ally": 1, "two enemies": (0, 1)}.get(move.target, 0)
            self.assertTrue(model.command("Ability", target=target, ability_id=move.id), (move.id, model.message))
        return model, mark

    def test_every_icon_matches_the_damage_dealt(self):
        moves = [(OWNER[move.id.split("_")[0]], move) for move in ALL_LESSONS.values()
                 if move.id.split("_")[0] in OWNER] + CRESCENDOS
        self.assertGreater(len(moves), 100)
        for job, move in moves:
            if (job, move) not in CRESCENDOS and move not in learned_abilities(hero(job)):
                continue                                                  # retired, nobody can use it
            with self.subTest(move=move.id):
                model, mark = self.cast(move, job)
                dealt = set(getattr(model, "dealt", ()))
                if mark.kind and move.id != "reliquary_retribution":     # that one lets go later
                    self.assertEqual(dealt, {(mark.kind, mark.icon)})
                else:
                    self.assertEqual(dealt, set())
                laid = {a for a in AILMENTS if model.statuses.has(("enemy", 0), a)}
                told = {a for a in (mark.icon, mark.ailment) if a in AILMENTS}
                self.assertEqual(laid, told)

    def test_retribution_lets_go_dark(self):
        who = hero("Riqizaurkeis")
        model = fight(who)
        self.assertTrue(model.command("Ability", ability_id="reliquary_retribution"))
        model.reliquary.stored = 40
        model.reliquary.phases = 1
        for foe in (0, 1):
            model._advance_reliquary(foe)
        self.assertEqual(set(model.dealt), {("magical", "dark")})

    def test_every_magical_attack_has_an_element_and_every_mark_a_picture(self):
        for job, move in [(None, m) for m in ALL_LESSONS.values()] + CRESCENDOS:
            mark = E.badge(move, hero(job))
            if getattr(move, "effect", "") in ("arcane", "magic_sweep", "reliquary"):
                self.assertEqual(mark.kind, "magical", move.id)
                self.assertIn(mark.icon, E.ELEMENTS, move.id)
            for name in filter(None, (mark.icon, mark.kind, mark.ailment)):
                self.assertTrue((E.ICON_ROOT / f"{name}.png").is_file(), name)
        for name in (*E.ELEMENTS, *AILMENTS, "plain"):
            self.assertTrue((E.ICON_ROOT / f"{name}.png").is_file(), name)
        known = {m.id for m in ALL_LESSONS.values()} | {m.id for _, m in CRESCENDOS}
        self.assertEqual(set(E.MOVE_ELEMENTS) - known, set())
        self.assertEqual({m for group in E.PURPOSES.values() for m in group} - known, set())

    def test_weapon_moves_follow_the_weapon(self):
        cut = next(m for m in kit_for("Corsair") if m.id == "corsair_cutlass_cut")
        self.assertEqual(E.badge(cut, hero("Corsair")).icon, "fire")
        self.assertEqual(E.badge(cut, hero("Corsair", "frost_fang")).icon, "ice")
        self.assertEqual(E.badge(cut, hero("Corsair", "miners_blade")).icon, "plain")
        self.assertEqual(E.attack_badge(hero("Corsair")).icon, "fire")

    def test_every_path_can_learn_one_spell_of_the_elements(self):
        self.assertEqual(set(ELEMENTAL), set(KITS))
        taught = {job: E.MOVE_ELEMENTS[moves_for(job)[-1].id] for job in ELEMENTAL}
        self.assertEqual(set(taught.values()), {"fire", "ice", "earth", "wind"})
        for stone, jobs in STONE_PATHS.items():
            self.assertEqual(sorted(taught[job] for job in jobs).count("fire"), 1, stone)       # whichever stone, there's a fire
            self.assertEqual(len({taught[job] for job in jobs}), 3, stone)
        for job in ELEMENTAL:
            move = moves_for(job)[-1]
            self.assertNotIn(move, kit_for(job))
            self.assertEqual(len(moves_for(job)), 8)
            who = hero(job)
            who.update(researched=[], rp=9)
            initialize_research(who)
            self.assertIn(move, lessons_for(who))
            self.assertNotIn(move.id, who["researched"])
            who["level"] = move.level - 1
            self.assertEqual(research_lesson(who, move, {}), f"Reach Lv {move.level}")
            who["level"] = move.level
            self.assertEqual(research_lesson(who, move, {}), f"Learned {move.name}.")
            self.assertEqual(who["rp"], 9 - move.rp)
            self.assertIn(move, learned_abilities(who))
            other = next(j for j in ELEMENTAL if j != job)
            self.assertIn("another path", research_lesson(who, moves_for(other)[-1], {}))

    def test_an_elemental_spell_looks_like_its_element_on_any_stone(self):
        self.assertEqual(set(ELEMENT_FX), {moves_for(job)[-1].id for job in ELEMENTAL})
        for job in ELEMENTAL:
            looks = {lesson_variant(moves_for(job)[-1], dict(hero(job), attuned_stone=stone)).json_path for stone in STONE_PATHS}
            self.assertEqual(len(looks), 1)

    def test_old_gear_words_belong_to_the_eight(self):
        self.assertEqual(list(E.ELEMENTS), ["fire", "water", "ice", "earth", "wind", "light", "dark", "ancient"])
        words = {item.element for item in CATALOG.values() if item.element}
        self.assertEqual({w for w in words if E.element(w) is None}, {"poison"})     # an ailment, not an element
        self.assertEqual(E.element("holy"), "light")
        self.assertEqual(E.element("nox"), "dark")

    def chart(self, foe):
        model = BattleModel([foe])
        return {e: model.enemy_element_percent(e) for e in E.ELEMENTS}

    def test_every_foe_fears_something_and_shrugs_something_off(self):
        for foe in ENEMY_ROSTER:
            with self.subTest(foe=foe.name):
                chart = self.chart(foe).values()
                self.assertGreater(max(chart), 100)
                self.assertLess(min(chart), 100)
                self.assertLessEqual(sum(p > 100 for p in chart), 3)            # the panel has room for three

    def test_every_land_has_a_foe_for_every_kind_of_magic(self):
        """Whatever stone a party follows, something in each place minds what it does."""
        for land in (DEPTHS_ENEMIES, (*WATERWAY_BEASTS, MURKLING, DREG_LOOKOUT)):
            feared = {e for foe in land for e, percent in self.chart(foe).items() if percent > 100}
            self.assertLessEqual({"fire", "water", "ice", "light", "dark", "ancient"}, feared)
        feared = {e for foe in (*ENEMIES, *GRASSLAND_ENEMIES) for e, percent in self.chart(foe).items() if percent > 100}
        self.assertLessEqual({"fire", "water", "wind", "earth", "light", "dark"}, feared)

    def test_a_hit_the_foe_minds_is_remembered_for_the_screen(self):
        for foe, move, job, told in ((ENEMIES[0], "seer_lunar_drop", "Seer", ("light", 150)),
                                     (ENEMIES[0], "weaver_onyx_lash", "Weaver", ("dark", 75)),
                                     (ENEMIES[0], "tidecaller_undertow", "Tidecaller", None)):
            model = BattleModel([replace(foe, hp=9999)], party=[hero(job)], status_rng=Random(1), crit_rng=Random(1))
            self.assertTrue(model.command("Ability", ability_id=move))
            self.assertEqual(model.element_hits.get(0), told)

    def test_retribution_and_vetch_obey_the_chart(self):
        foe = replace(ENEMIES[0], hp=9999, trait="", elements=(("dark", 150),))
        model = BattleModel([foe], party=[hero("Riqizaurkeis")])
        self.assertTrue(model.command("Ability", ability_id="reliquary_retribution"))
        model.reliquary.stored, model.reliquary.magic, model.reliquary.phases = 40, 0, 1
        model._advance_reliquary(0)
        self.assertEqual(model.health, [9999 - 60])
        self.assertIn("60", model.message)
        gang = VetchBattle(party=[hero("Seer")])
        self.assertEqual(gang.enemies[gang.target], VETCH)
        self.assertEqual([gang.hit_percent(False, None, e) for e in ("ancient", "dark", "fire")], [125, 75, 100])
        gang.health[2] = gang.health[1] = 0
        self.assertEqual([gang.hit_percent(False, None, e) for e in ("ancient", "dark", "fire")], [150, 75, 150])

    def test_gear_turns_its_own_element_aside(self):
        who = hero("Tidecaller")
        self.assertEqual(E.resist(who, "water", 100), 100)
        who["equipment"]["shield"] = "pearlcrest_orb"
        self.assertEqual([E.resist(who, e, 100) for e in ("water", "fire", "", None)], [75, 100, 100, 100])
        who["equipment"]["armor"] = "cinder_coat"
        self.assertEqual(E.resist(who, "fire", 100), 50)
        self.assertEqual(E.gear_words(CATALOG["pearlcrest_orb"]), "Cuts incoming water damage by 25%. ")
        self.assertEqual(E.gear_words(CATALOG["embersteel_blade"]), "")

    def test_the_foe_panel_has_room_for_its_icons(self):
        case = test_battle_ui.BattleIntegrationTests()
        case.setUp()
        self.addCleanup(case.tearDown)
        scene, c = case.app.battle, case.app.canvas
        for foe in ENEMY_ROSTER:
            with self.subTest(foe=foe.name):
                model = BattleModel([foe, foe], party=[hero("Seer")])
                scene.start(model, 0)
                scene.draw_status()
                icons = [c.bbox(i) for tag in ("battle_weakness", "battle_next_blow") for i in c.find_withtag(tag)]
                self.assertEqual(len(c.find_withtag("battle_weakness")), len(scene._weak_elements()))
                words = [c.bbox(i) for i in c.find_withtag(scene.TAG) if c.type(i) == "text"
                         and c._value(320) < c.bbox(i)[0] < c._value(505) and c.bbox(i)[1] > c._value(470)]
                self.assertEqual(len(words), 2)
                for left, top, right, bottom in icons:
                    self.assertLessEqual(right, c._value(505))
                    for x, y, x2, y2 in words:
                        middle = (top + bottom) // 2
                        self.assertFalse(y <= middle <= y2 and x2 > left + 1, c.bbox(scene.TAG))
                scene.close()

    def test_the_icons_are_small_framed_and_whole_at_every_window_size(self):
        case = test_battle_ui.BattleIntegrationTests()
        case.setUp()
        self.addCleanup(case.tearDown)
        for units in (8, 10, 12, 16, 20, 24, 32):
            canvas = ScaledCanvas(case.app.root, units)
            for name in (*E.ELEMENTS, *AILMENTS, *E.PURPOSES, "plain", "physical", "magical"):
                left, top, right, bottom = canvas.bbox(E.draw_icon(canvas, 100, 100, name))
                self.assertEqual((right - left, bottom - top), (15 * max(1, int(units / 12 + .4)),) * 2, (units, name))
                photo = canvas._move_icons[name]
                frame = {photo.get(*spot) for spot in ((7, 1), (7, 13), (1, 7), (13, 7))}
                self.assertEqual(len(frame), 1, name)                        # one colour all the way round
            canvas.destroy()

    def test_every_ailment_a_hero_can_have_fits_before_the_hp(self):
        case = test_battle_ui.BattleIntegrationTests()
        case.setUp()
        self.addCleanup(case.tearDown)
        scene, c = case.app.battle, case.app.canvas
        model = BattleModel(ENEMIES[:1], party=[hero("Seer")])
        for ailment in ("darkness", "silence", "poison", "webbed"):
            model.statuses.apply(("party", 0), ailment)
        scene.start(model, 0)
        scene.draw_status()
        icons = [c.bbox(i) for i in c.find_withtag("battle_status_labels")]
        self.assertGreaterEqual(len(icons), 5)
        hp = min(c.bbox(i)[0] for i in c.find_withtag(scene.TAG) if c.type(i) == "text" and c.itemcget(i, "text").startswith("HP ")
                 and c.bbox(i)[0] > c._value(600))
        self.assertLess(max(right for _, _, right, _ in icons), hp)

    def test_what_the_panel_says_comes_next_is_what_comes(self):
        """Play fights out: a foe marked with a blow lands that element, and one with no mark lands nothing."""
        seen = set()
        def fights():
            for seed in range(3):
                for kind in (DenMotherBattle, SumpmawBattle, VetchBattle, EmberWyvernBattle):
                    yield seed, kind, None
                for foe in ENEMY_ROSTER:
                    if foe.name != "Shalehorn":              # it has its own tells
                        yield seed, BattleModel, [foe]
                yield seed, BattleModel, [DREG_LOOKOUT, WATERWAY_BEASTS[0]]
        for seed, kind, foes in fights():
            party = [hero("Saint", "miners_blade"), hero("Warden", "miners_blade")]
            for p in party:
                p.update(max_hp=9999, hp=9999)
            extra = dict(party=party, rng=Random(seed), status_rng=Random(seed), crit_rng=Random(seed))
            model = kind(foes, **extra) if foes else kind(**extra)
            taken = []
            real = model._take_party_damage
            def watch(index, damage, **rest):
                if rest.get("incoming", True) and damage:
                    taken.append((rest.get("elemental") or ("",))[0] or None)
                return real(index, damage, **rest)
            model._take_party_damage = watch
            model.begin_ctb()
            for turn in range(60):
                side, index = model.ctb.current
                if side == "party":
                    model.command("Guard" if turn % 3 else "Attack")
                    if not model.outcome:                    # keep the boss moving through its stages
                        model.health[0] = max(1, model.health[0] - model.enemies[0].hp // 40)
                else:
                    told = model.next_blow(index)
                    taken.clear()
                    model.pending_reply = True
                    model.reply(index)
                    skill = model.enemy_skill
                    answered = skill is not None and skill.name == "Call Broken"
                    blind = "darkness" in model.statuses.for_actor((side, index))
                    if told is None:
                        self.assertEqual(taken, [], (model.enemies[index].name, model.message))
                    elif taken:
                        self.assertEqual(set(taken), {None if told.icon == "plain" else told.icon},
                                         (model.enemies[index].name, model.message))
                        seen.add((model.enemies[index].name, told.icon, told.kind))
                    else:
                        self.assertTrue(answered or blind, (model.enemies[index].name, model.message))
                if model.outcome:
                    break
                model.finish_ctb_turn()
        self.assertLessEqual({("Sumpmaw", "water", "physical"), ("Ember Wyvern", "fire", "magical"),
                              ("Murkling", "water", "magical"), ("Torshield Ram", "earth", "physical"),
                              ("Den Mother", "plain", "physical")}, seen)

    def test_a_foe_can_be_weak_to_any_of_the_eight(self):
        foe = replace(ENEMIES[0], trait="", elements=(("dark", 150), ("light", 50)))
        model = BattleModel([foe], party=[hero("Weaver")])
        self.assertEqual([model.enemy_element_percent(e) for e in ("dark", "light", "ancient")], [150, 50, 100])
        self.assertRegex(model.matchup_hint(), "Weak to .*dark")
        lash = next(m for m in kit_for("Weaver") if m.id == "weaver_onyx_lash")
        self.assertIn("150% damage", model.target_preview(lash))


if __name__ == "__main__":
    unittest.main()
