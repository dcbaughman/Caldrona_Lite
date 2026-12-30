"""Elemental arms: who in Windehus sells them, and how one turns up in a chest.

Harl the weaponsmith has one blade for each path on his rack, finished before the water went bad. He can't
quench the rest until the river runs clean. Brisa the armourer keeps what goes in the other hand. Each has a
page for everybody aboard, with only what that person can hold. What the arms do is in equipment.LIVE_ARMS.

Four chests on the road (FINDS) hold one besides what they always held: whatever somebody in the party can use
and doesn't have yet, so it is never a weapon for a path nobody took.

What is bought can be put in hand there and then: the page shows what it would change, and ENTER on something the
party already has a spare of hands it over.
"""
from __future__ import annotations

import tkinter as tk

from classes import RIQIZAURKEIS, current_job
from elements import draw_icon, element, gear_words
from equipment import CATALOG, available_count, can_wear, equip, item_for, preview_value, worn_id
from items import gear_icon
from shops import weapon_shop_prices
import mill_road

SMITH, ARMOURER = "smith", "shopkeeper_f"            # townsfolk.py's names for them
TITLES = {SMITH: "HARL'S FORGE", ARMOURER: "BRISA'S SHELVES"}

RACK = {                       # finished before the water went bad
    "Seer": ("ruby_wand",), "Tidecaller": ("deepwood_wand",), "Corsair": ("stormsteel_saber",),
    "Weaver": ("nightwood_wand",), "Sollers": ("frost_fang",), RIQIZAURKEIS: ("sepulchre_spade",),
    "Saint": ("vigil_censer_mace",), "Ensifer": ("flamecut_flamberge",), "Warden": ("bellwrights_hammer",)}
FORGE = {                      # once he has clean water to quench them in
    "Seer": ("omen_staff", "starglass_rod"),
    "Tidecaller": ("deepcurrent_staff", "deepcurrent_whip", "deepcurrent_harpoon"),
    "Corsair": ("stormsteel_boarding_axe",),
    "Weaver": ("nightwood_distaff", "nightloom_shears", "nightloom_batten"),
    "Sollers": ("shadow_kris", "night_flight", "nightjar_latchbow"),
    RIQIZAURKEIS: ("sepulchre_wand", "sepulchre_staff"),
    "Saint": ("font_aspergillum", "crown_of_dawn", "matins_flail", "bastion_warmace", "dawnstar_flail", "dawnward_sword"),
    "Ensifer": ("oathbearer_zweihander",),
    "Warden": ("topazsteel_vigil_hammer", "topazsteel_vigil_axe", "topazsteel_vigil_spear", "topazsteel_vigil_pollaxe")}
SHELVES = {                    # the other hand
    "Seer": ("scrying_mirror", "starglass_orb"), "Tidecaller": ("pearlcrest_orb",),
    "Weaver": ("onyx_flanged_spool", "nightloom_hand_frame"),
    RIQIZAURKEIS: ("silver_chasse_reliquary", "black_reliquary"),
    "Saint": ("vellum_codex", "silverbound_antiphonal", "dawnward_codex", "reliquary_tome"),
    "Warden": ("nightwatch_heater_shield", "vigil_pavise")}
ANYBODY = {SMITH: ("embersteel_blade",), ARMOURER: ("field_guard",)}
OFF_THE_WAGON = ("millguard_cuirass", "carters_buckler")
CLASS_STOCK = weapon_shop_prices()
PRICES = {**CLASS_STOCK, "embersteel_blade": 75, "field_guard": 30, "nightwatch_heater_shield": 60, "millguard_cuirass": 140, "carters_buckler": 90,
          **{item: 120 for items in RACK.values() for item in items},
          **{item: 240 for items in FORGE.values() for item in items},
          **{item: 110 if CATALOG[item].rung < 4 else 200 for items in SHELVES.values() for item in items
             if item != "nightwatch_heater_shield"}}

FINDS = {"noktakoro_lockbox", "cooperage", "undercroft", "potters"}      # chests in depths.py, waterway_map.py, tomb_map.py, city_map.py
SHORT = {"max_hp": "HP", "max_mp": "MP", "strength": "STR", "defense": "DEF", "magic": "MAG", "magic_defense": "MDF",
         "agility": "AGI", "luck": "LCK", "evasion": "EVA", "accuracy": "ACC"}
ROWS = 5


def stock(keeper, member, wagon=False):
    """Every item this person could hold, the ones for sale from the start first. wagon: Cobb's lost goods have been found
    (mill_road.py), and Brisa has them."""
    job = current_job(member)
    if keeper == ARMOURER:
        items = (*ANYBODY[ARMOURER], *(OFF_THE_WAGON if wagon else ()), *SHELVES.get(job, ()))
        slot = "shield"
    else:
        items = (*ANYBODY[SMITH], *RACK.get(job, ()), *FORGE.get(job, ()))
        slot = "weapon"
    # The smith and armourer also sell the class kits, split by hand.
    return (*items, *(key for key in CLASS_STOCK if key not in items and CATALOG[key].slot == slot
                      and can_wear(member, CATALOG[key])))


def ready(item_id, clear):
    """Whether it can be sold yet: what Harl still has to quench waits for clean water."""
    return clear or not any(item_id in items for items in FORGE.values())


def sold_out(item_id, party, owned):
    """One for everybody aboard who could hold it, and no more."""
    return owned.get(item_id, 0) >= max(1, sum(can_wear(member, CATALOG[item_id]) for member in party))


def fitting(party, owned):
    """An elemental weapon somebody aboard can hold and the party hasn't got, or None. Whoever has fewest comes first."""
    def wanted(member):
        job = current_job(member)
        return [item for item in (*RACK.get(job, ()), *FORGE.get(job, ()), *ANYBODY[SMITH]) if not owned.get(item, 0)]

    def has(member):
        job = current_job(member)
        return sum(owned.get(item, 0) > 0 for item in (*RACK.get(job, ()), *FORGE.get(job, ())))

    for member in sorted(party, key=has):
        if wanted(member):
            return wanted(member)[0]
    return None


def with_find(app, key, rewards):
    """What a chest holds, and the weapon some of them have besides."""
    found = fitting(app.party, app.gear_inventory) if key in FINDS else None
    return rewards if found is None else (*rewards, (found, 1))


class ArmsShop:
    """The page Harl's rack and Brisa's shelves share, in the style of Merren's wares."""
    TAG = "arms_shop"

    def __init__(self, app):
        self.app, self.keeper = app, SMITH
        self.tab = self.selection = 0
        self.feedback, self.direction, self.repeat_at = "", None, 0.0
        self.photos = {}

    @property
    def member(self):
        return self.app.party[self.tab]

    @property
    def clear(self):
        return self.app.windehus.deep.progress["clear"]

    def items(self):
        return stock(self.keeper, self.member, mill_road.goods_for_sale(self.app))

    def open(self, keeper):
        self.keeper, self.tab, self.selection, self.feedback, self.direction = keeper, 0, 0, "", None
        self.app.screen = "arms_shop"
        self.app.held_direction = None
        self.app.keys.clear()
        self.draw()

    def close(self):
        self.app.canvas.delete(self.TAG)
        self.app.screen = "game"

    def _sfx(self, name):
        play = getattr(self.app, "_play_ui_sfx", None)
        if play is not None:
            play(name)

    def change_tab(self, step):
        old = self.tab
        self.tab = (self.tab + step) % len(self.app.party)
        if self.tab != old:
            self._sfx("ui-tab")
        self.selection, self.feedback = 0, ""
        self.draw()

    def navigate(self, direction, now):
        if direction is None:
            self.direction = None
        elif direction != self.direction or now >= self.repeat_at:
            self.direction, self.repeat_at = direction, now + .22
            step = -1 if direction in ("up", "left") else 1
            if direction in ("left", "right"):
                self.change_tab(step)
            else:
                self.selection, self.feedback = (self.selection + step) % len(self.items()), ""
                self._sfx("ui-move")
                self.draw()

    def click(self, x, y):
        width = 650 / len(self.app.party)
        if 155 <= x < 805 and 149 <= y <= 176:
            self.change_tab(int((x - 155) // width) - self.tab)
            return
        for index, row in self._rows():
            if 155 <= x <= 805 and abs(y - row) < 14:
                if index == self.selection:
                    self.buy()
                else:
                    self.selection, self.feedback = index, ""
                    self._sfx("ui-move")
                    self.draw()
                return

    def held(self, item_id):
        """Whether whoever the page is for has it in hand."""
        return worn_id(self.member, CATALOG[item_id].slot) == item_id

    def spare(self, item_id):
        """Whether the party has one that nobody is using, and this person could."""
        a = self.app
        return (not self.held(item_id) and can_wear(self.member, CATALOG[item_id])
                and available_count(a.gear_inventory, a.party, item_id) > 0)

    def changes(self, item_id):
        """[(stat, now, then)] for everything that would change if this person took it in hand."""
        item, member = CATALOG[item_id], self.member
        now = lambda stat: preview_value(member, item.slot, worn_id(member, item.slot), stat)
        return [(SHORT[stat], now(stat), then) for stat in SHORT
                if (then := preview_value(member, item.slot, item_id, stat)) != now(stat)]

    def buy(self):
        """Take in hand what the party already has; otherwise pay for it."""
        a, item_id = self.app, self.items()[self.selection]
        price, item = PRICES[item_id], CATALOG[item_id]
        name, who = item.name, self.member["name"]
        if self.held(item_id):
            self.feedback = f"{who} has that in hand already."
            self._sfx("ui-denied")
        elif self.spare(item_id):
            changed, told = equip(self.member, item.slot, item_id, a.gear_inventory, a.party)
            self.feedback = f"{who} takes the {name} in hand." if changed else told
            if changed:
                self._sfx("gear-equip")
                a.game_menu.gear_changed(self.member)
            else:
                self._sfx("ui-denied")
        elif not ready(item_id, self.clear):
            self.feedback = "Harl can't quench that one until the river runs clean."
            self._sfx("ui-denied")
        elif sold_out(item_id, a.party, a.gear_inventory):
            self.feedback = "Somebody else has that one in hand."
            self._sfx("ui-denied")
        elif a.gold < price:
            self.feedback = "You don't have enough gold."
            self._sfx("ui-denied")
        else:
            a.gold -= price
            a._receive_loot(item_id, 1)
            self.feedback = f"+1 {name}. Press again, and {who} takes it in hand."
            self._sfx("shop-buy")
        self.draw()

    def _rows(self):
        """(place in the list, y) for the rows on the page."""
        count = len(self.items())
        start = min(max(0, self.selection - ROWS // 2), max(0, count - ROWS))
        return [(index, 215 + (index - start) * 29) for index in range(start, min(count, start + ROWS))]

    def _photo(self, item):
        if item.id not in self.photos:
            path = gear_icon(item)
            photo = tk.PhotoImage(master=self.app.canvas, file=str(path)) if path else None
            if photo is not None:
                photo = photo.subsample(max(1, -(-max(photo.width(), photo.height()) // 24)))
            self.photos[item.id] = photo
        return self.photos[item.id]

    def draw(self):
        a, c, tag, font = self.app, self.app.canvas, self.TAG, self.app._font
        gold, cream, muted = "#f0d28c", "#fff1cf", "#a7b2c2"
        c.delete(tag)
        c.create_rectangle(132, 90, 828, 482, fill="#101625", outline=gold, width=3, tags=tag)
        c.create_text(159, 117, text=TITLES[self.keeper], anchor="w", fill=gold, font=font(25, True), tags=tag)
        c.create_text(801, 117, text=f"{a.gold} GOLD", anchor="e", fill=gold, font=font(22), tags=tag)
        width = 650 / len(a.party)
        for i, member in enumerate(a.party):
            x, active = 155 + width * i, i == self.tab
            c.create_rectangle(x, 149, x + width - 3, 176, fill="#242181" if active else "#192137", outline="#63829a", tags=tag)
            c.create_text(x + width / 2, 162, text=f"{member['name']} · {current_job(member) or 'Unbound'}",
                          fill=gold if active else cream, font=font(15 if len(a.party) < 4 else 12), tags=tag)
        for x, title in ((700, "PRICE"), (796, "OWNED")):
            c.create_text(x, 188, text=title, anchor="e", fill=muted, font=font(14), tags=tag)
        items, rows = self.items(), self._rows()
        for index, y in rows:
            item, chosen = CATALOG[items[index]], index == self.selection
            if chosen:
                c.create_rectangle(155, y - 14, 805, y + 14, fill="#242181", outline="#83b7d5", tags=tag)
                c.create_text(164, y, text="▶", anchor="w", fill=cream, font=font(14), tags=tag)
            photo = self._photo(item)
            if photo is not None:
                c.create_image(196, y, image=photo, tags=tag)
            if element(item.element):
                draw_icon(c, 223, y, element(item.element), tag)
            later = not ready(item.id, self.clear)
            c.create_text(238, y, text=item.name, anchor="w", fill=muted if later else gold if chosen else cream,
                          font=font(18), tags=tag)
            c.create_text(500, y, text="  ".join(f"{SHORT[stat]} {value:+}" for stat, value in item.bonuses.items()),
                          anchor="w", fill="#a7d8c0", font=font(14), tags=tag)
            price, ink = (("IN HAND", "#a7d8c0") if self.held(item.id) else ("PUT ON", gold) if self.spare(item.id) else
                          ("LATER", muted) if later else ("SOLD", muted) if sold_out(item.id, a.party, a.gear_inventory) else
                          (str(PRICES[item.id]), cream if a.gold >= PRICES[item.id] else "#e08a7a"))
            c.create_text(700, y, text=price, anchor="e", fill=ink, font=font(18), tags=tag)
            c.create_text(796, y, text=str(a.gear_inventory.get(item.id, 0)), anchor="e", fill=cream, font=font(18), tags=tag)
        for more, y, arrow in ((rows[0][0] > 0, 201, "▲"), (rows[-1][0] < len(items) - 1, 347, "▼")):
            if more:
                c.create_text(480, y, text=arrow, fill=gold, font=font(12), tags=tag)
        item = CATALOG[items[self.selection]]
        c.create_text(159, 374, text=gear_words(item) + item.description, anchor="w", width=640, fill=cream,
                      font=font(16), tags=tag)
        worn = item_for(worn_id(self.member, item.slot))
        who, changes = self.member["name"], self.changes(item.id)
        told = self.feedback or (f"{who} has it in hand now." if self.held(item.id) else
                                 f"{who}, instead of the {worn.name}:" if worn else f"{who}, empty-handed now:")
        c.create_text(159, 412, text=told, anchor="w", fill=gold if self.feedback else muted, font=font(16), tags=tag)
        x = 159                                                    # what it would do for them: better green, worse red
        for stat, now, then in changes:
            text = c.create_text(x, 432, text=f"{stat} {now} > {then}", anchor="w", fill="#a7d8c0" if then > now else "#e08a7a",
                                 font=font(15), tags=tag)
            left, _, right, _ = c.bbox(text)
            x += (right - left) / c._value(1) + 12
        if not changes and not self.held(item.id):
            c.create_text(159, 432, text="No stat would change.", anchor="w", fill=muted, font=font(15), tags=tag)
        c.create_text(159, 459, text="LEFT / RIGHT WHO IT'S FOR   UP / DOWN MOVE   ENTER / CROSS BUY OR PUT ON   ESC / CIRCLE BACK",
                      anchor="w", fill=muted, font=font(13), tags=tag)
