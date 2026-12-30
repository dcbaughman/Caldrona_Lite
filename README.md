# Caldrona Lite

A separate, lightweight retro experiment for Caldrona. It opens at a main menu labeled NEW JOURNEY, CONTINUE, and SETTINGS. NEW JOURNEY starts the first cavern; CONTINUE opens the four save files; SETTINGS opens display settings.

Display settings are available only from the title screen. Choose fullscreen or a 4:3 window size that fits the desktop, then select Apply. The choice is saved to `display_settings.json` and takes effect only after closing and restarting the game. The 16:9 game picture stays proportional inside a 4:3 window, with dark letterboxing; fullscreen scales the pixel art to fit the desktop.

Run Caldrona_Lite.py from PyCharm. Install the one optional controller dependency with:

    python -m pip install -r requirements.txt

Keyboard: arrows or WASD to move, Enter to select, Escape to open or close the in-game menu.

The opening cavern dialogue introduces Retri, a skirter checking calls for help before a collapse traps him inside. Press Enter, Cross, or click to advance each line. Walking pauses while the panel is open. Internal thoughts are italicized, and longer text is paged to fit the blue, silver-bordered box in `dialogue.py`.

In Astral Hollow, Shalehorn knocks Temur from a ledge. Retri fights alone, then helps Temur to his feet and the two leave together. Older journeys that left him behind find he has caught them up. Older journeys with an unfinished trail search can trigger this scene by returning to the cleared chamber. Battle turns use an Agility-based CTB queue; supplies can target party members. Allies and enemies recover independently, so faster combatants can act more often. Continue after a party defeat restores the party at the entrance. Use the save sphere outside the Shalehorn entrance to preserve journey progress.

Temur has directional world poses and a separate left-facing battle sprite. His world poses share Retri’s visible foot baseline. His dialogue portrait is registered by speaker name, so every Temur line receives it automatically. The party menu displays both members' portraits after recruitment. Generated source art and the prompts are documented in `assets/temur-art-notes.md`.

Retri's updated battle pose and portrait follow Temur's approved art style. Temur's world sprite is prepared directly at 16×16 so his eyes remain readable. The source art, preparation steps and prompts for these revisions are in `assets/party-art-notes.md`.

The in-game menu in `game_menu.py` opens with Escape or the controller Options button. D-pad/arrows move the cursor with a short initial delay and faster repeat; Enter/Cross opens the selected section, and Escape/Circle goes back. "Title Screen" goes back to the start screen.

### Equipment

Choose **Equip** in the in-game menu. Up/down selects Armor, Weapon, Shield,
or Accessory (the shared slot for artifacts, trinkets and accessories). Press
Enter/Cross to browse a category, then choose an item to equip it or choose
Remove Equipment. L1/R1 switches party members, resting or not;
Escape/Circle goes back. The equipped slots and character sprite appear together.
The stat panel below shows changes before you confirm an item. The list shows free
versus total owned copies, so a single item
cannot be worn by two people. Long lists scroll with up/down, and categories,
characters, and items also support mouse clicks.

A small starter collection is available to exercise the screen. Equipment
bonuses are separate from level-up stats. Strength and defense affect current
combat, while maximum HP/MP bonuses affect healing and the status display;
other bonuses are displayed for future mechanics. Equipment remains with the
party for the current journey; journey saves preserve equipment and inventory.

To add gear, add an `Equipment` entry to `CATALOG` in `equipment.py`, using a
unique ID and one of `armor`, `weapon`, `shield`, or `accessory`. For example:

```python
Equipment("silver_blade", "Silver Blade", "weapon", {"strength": 3},
          "A bright, well-balanced blade.")
```

Bonuses can use any key in `STAT_LABELS`, such as `defense`, `magic`,
`max_hp`, `max_mp`, `agility`, or `luck`. Adding an item to the catalog does
not automatically give it to the player: add quantities to `STARTING_GEAR`
for starter items, or increase `self.gear_inventory[item_id]` when implementing
loot or a shop. The stored quantity includes equipped copies.

PlayStation controller: use the digital D-pad to move, Cross to select, Circle to go back, and Options to open or close the in-game menu. Analog sticks are ignored. Pygame reads the standardized D-pad when Windows exposes the controller through SDL; direct joystick hats are supported too.

The cavern uses a fixed 320×180 logical view enlarged 3×, connected rooms, directional Retri walking frames, and tile-by-tile collision against rock. Each step lands Retri exactly at a tile center, keeping his 16×16 sprite within a single floor tile. Static cave art is cached in chunks.

A front-facing gunmetal lockbox sits in the first cavern room and fits within one tile. Face it and press Enter or Cross to collect one potion; the opened chest remains empty for the current journey.

The title menu uses the main Caldrona home screen: the four-sky castle landscape, embroidered CALDRONA wordmark, and navy-and-gold panel. Menu commands use the bundled Press Start 2P pixel font. Settings rows and the load-game notice use VT323. The landscape cycles through daylight, sunset, crescent night, and the orange moon, with moving water, stars, and wordmark glints. Background frames are 384 pixels wide and are enlarged 3× with nearest-neighbor zoom so they stay crisp on the 960×540 picture.

Gold, the main game's title theme, is stored as `assets/audio/gold.mp3` (128 kbps, encoded from the supplied wav). It loops on the menu, settings, and the load-game notice. It fades in when the menu opens and fades out when NEW JOURNEY starts, then Cavern Travel fades in as before. Returning to the menu fades Gold back in. The supplied Cavern Travel track still loops in the cavern and fades out on the way back to the menu.

### Cavern battles

Random encounters are checked only after a successful tile move. `battle.py` exposes
`ENCOUNTER_CHANCE = 0.08` (8% per step) and `SAFE_STEPS = 12`. The first twelve steps
after starting or finishing a battle are safe; the default averages roughly 25
steps between encounters. Standing still, hitting a wall, dialogue, and menus
never roll an encounter.

A short alternating shutter leads into a side-view fight. The quarry can field
one to three Ivory Spiders, Echo Bats and Rock Crawlers. The Cavern Battle theme
loops during combat and exploration music returns afterward.

### Playing the matchup

Use arrows, WASD or the D-pad to choose Attack, Guard, Items, Flee, Abilities or
Magic. Enter or Cross confirms. Back or Circle cancels targeting without spending
a turn. Combat waits for input. Each combatant has an independent turn counter.
Watch the queue as you highlight a move. Fast moves bring the next turn sooner.
The move list shows MP costs. Selecting a target shows the matchup multiplier
when it differs from normal. The percentage describes the matchup before
critical hits, marks and other battle effects.

| Enemy | Counter | Effect |
| --- | --- | --- |
| Flying | Bow, dagger, thrown knife or quick strike | Double damage |
| Agile | Dagger, thrown knife or quick strike | 50% more damage |
| Armored | Greatsword, halberd, mace, heavy strike or offensive spell | 50% more damage |
| Elemental weakness | Matching spell or elemental weapon | Varies by foe and boss phase |

Quick strikes include Quick Cut, Knife Flick, Drawing Cut and Cutlass Cut.
Heavy strikes include Hard Edge, Smite, Reprisal, Boarding Lunge and Admiral's
Cut. Only the stronger of a trait bonus and elemental bonus applies. Elemental
resistance takes precedence. Physical resistance still matters. The red level
indicator means the foe is at least three levels above the current fighter.
Enemy levels are fixed. They describe the authored encounters and do not
multiply damage or scale up with the party.

Unbound starts with Quick Cut (1 MP) and Flint Burst (2 MP). The other five
core moves are First Aid, Cover, Read Stance, Low Sweep and Steady Breath.
Four discoveries remain available through exploration or observation, including
Hard Edge and Quarry Echo. Old saves retain previously learned moves.
Bound classes get their opening lesson for free once eligible. Research the
remaining moves in the Tome. Low Sweep delays regular foes by one rank of
recovery. Elites and bosses resist this delay.

Run `combat_trial.py` in PyCharm for standalone practice. Use the arrows,
Enter and Escape. Press R to restart the current fight. Number keys jump to
a fresh encounter at any time. Practice runs without saves, world progress,
controller input or music.

Run `city_walk.py` in PyCharm to walk the sunken city without farming its key. It is the real
game, started in front of the river door in the tomb. Your journeys can't be touched from it.

| Key | Fight | Party level |
| --- | --- | --- |
| 1 | Cave trio | 1 |
| 2 | Shalehorn | 3 |
| 3 | Grassland trio | 4 |
| 4 | Bilge Rat and Murkling | 12 |
| 5 | Dreg Lookout and captive Drain Toad | 12 |
| 6 | Vetch, Dreg Bruiser and Dreg Lookout | 13 |
| 7 | Sumpmaw | 15 |

The Spillway trials pair Seer Retri with Corsair Temur. Try Mind Flare to
Silence a handler or disrupt Vetch. Temur brings the Embersteel Blade for the sump.

### Vetch at the Cooperage

With both hands standing, Vetch alternates orders with his own attacks.
Gold markers identify the attacker and the intended victim. Guard on the
marked character to cancel the extra damage from Crush or the Darkness from
Blindside. Silencing Vetch breaks a pending order. The crew still gets its
regular turns.

### Sumpmaw in the sump

The Dregs fed Sumpmaw a chip of the red stone, and the chip still answers the
Call Stone upriver. Every few turns Sumpmaw croaks the Red Call and the echo
takes hold of one hero; its throat glows red while it lasts. That hero must
Guard on their next turn to break the call, or Sumpmaw gulps them down for
heavy damage and drinks back half of it. When it swallows a huge breath, Guard
everyone against the Belly Flop, or deal 300 damage first to knock the wind
out of it. Below half HP it drinks its own foul water twice.

When one crew member falls, Vetch stops issuing orders. His Red Stone chip
pulses and his attacks gain 25% power. He also takes 25% more direct damage.
Alone, both bonuses reach 50%. Garnet Hook hunts the hero with the least
remaining HP. Guard with that hero to change Vetch's recovery from rank 2 to
rank 5 and give the party time to strike back.

Victories also award experience equal to twice the enemy's gold reward. The
next level requires 30 times the current level in XP; excess carries over.
What a level adds depends on who it is (`GROWTH` in `stats.py`): Larvel gains 11 maximum HP
and Seren 6, and nobody gains Magic as fast as she does. A class adds its own
on top (`CLASS_GROWTH`), and it counts for every level they already have.
Only the three who fight earn experience; fainted members display their character's
standard fainted pose across all classes and remain fainted after victory.
Continuing after defeat restores the party.
Level and XP persist during
the current journey, including through defeat; saving remains a future feature.
The results screen shows the fighters who took part and the party's shared XP and gold. A glowing LEVEL UP animation appears when he advances, while
the supplied Caldrona Level Up track plays once for every victory. On a level-up,
confirm to review the old and new values for each fighter's changed stats.
Confirm through those pages to return to the cavern.

`battle.py` holds the encounter logic, combat model, battle UI, and transition.
Retri and Temur have lower starting stats with their own strengths. Status shows HP,
MP, Strength, Defense, Magic, Magic Defense, Agility, Luck, Evasion, and Accuracy.
The bat, beetle and spider have scaled-down starter profiles. HP, Strength and Defense affect current combat calculations.
The other stats are tracked for future combat mechanics.
Sprites load once and are reused; turns and transitions use the existing tick,
without blocking waits. `prepare_battle_assets.py` is an offline asset-preparation
tool, not a runtime dependency. Enemy generation details are in
`assets/battle/ART_NOTES.md`.

### Upriver: the East Woods and the Towpath

Once the water runs clean, Temur's father sits Retri and Temur down over the
rubbing of the seal: the Veskar cuts, the guardian the tablets keep asleep, and
the red Call Stone Vetch's gang hauled upriver. He sends them to the watchman
on the east trail. The sentry tells them what the watch has seen on the river,
pulls the bar off the fence, and stands aside by the trail from then on.

Past the fence the trail runs on under the trees into the East Woods, then out
onto the towpath beside a river twelve tiles wide: a small port with two
jetties, its steam launch and barge left without a valve wheel and its smaller
boats without an oar, a flatboat sunk between them, an old barge lock beside a
weir, two Selvar river-markers in the bank
(Temur stops at the one freshly cut), the old ferry landing with a shrine to
save at, and steps up the bluff to a carved door. The first time past the
landing, the Dregs are loading their flatboat at the last posts; they see who
it is and pole off upriver, the red glow under their tarp. The view holds still
and lets them go, and the boat is gone for good.

Fenn, who runs the port's steam crane, is back at his bench across the path from it
once they have gone. Merren takes what the first country gives (silk, wings, shale,
silver ore), and Fenn takes everything after that: toadstone, the tomb's sunstone
and ash, Velakanta's bronze and glass, and whatever is added to `BAZAAR_MATERIALS`
later. Both sell supplies, but only Fenn has the second stage's: the Greater Potion
(100 HP, or a third of the maximum) and the Greater Ether (20 MP), which the tomb's
and the city's foes and chests give up as well. Neither has a row in an Items list
until the party has had one (`consumables.supply_names`). Each trader has a Bazaar
that opens as things are sold to him. `traders.py` holds the two of them, `loot.py` their lists (`MERREN_BUYS`,
`BAZAAR`, `SALVAGE`), and `test_traders.py` checks that everything has one buyer.
While the party has business in the Keepers' Tomb he takes his bench up to its front room on a handcart, by his own steps
and the path along the bluff, once the party has gone by on the road (`FENN_UP_FROM`); a slate at the port says so. No monsters come this far yet. `towpath.py` holds the map and what happens there;
`prepare_towpath.py` paints it, and `prepare_boats.py` the boats (`assets/towpath/ART.md`).

### The Hushwood

Past the tomb's steps the towpath climbs over the headland and goes back under
the trees, between two old boundary stones: the Hushwood, the forest nobody
from Windehus goes into. The Dregs went through it on the water, and the bank
is the only road that follows them. Inside, the quiet comes down and Retri and
Temur go on anyway. In a glade by the river they stop for breath: Temur on
living in his father's shadow, Retri on the ridge village, Branto and Ena, and
why he still won't turn back. At a scorched clearing further on they find
Seren, an enchanter of the High Order, beside the ward-post she set across the
river last night; the red Call Stone broke it, and took her binding with it. She
joins the party there. Black thorn, grown across the path between two old boundary
stones, closes the way on. No monsters come here yet. `hushwood.py` holds the map and
the scenes; `prepare_hushwood.py` paints it (`assets/hushwood/ART.md`).

With Seren along, the thorn turns out to be listening. Temur says the keepers'
line to it and it starts to give; then the dead chip of the red Call Stone wakes
in his satchel, in Ena's voice, and after it in Averil's. She keeps the High
Order's vault, and she is the one who has been cutting the markers. The party
keeps the chip or leaves it in the thorn, goes back to the glade, and hears from
Seren whose breath is in the glass. In the night they see the lamps on Retri's
ridge, and one that is going the wrong way. `thorn_song.py` has the words,
`hushwood.py` stages them, `prepare_night_ridge.py` paints the ridge after dark.

The thorn is the main story's lock, and there are two halves to the key:

1. **Odra's Flute.** The Pallbearer guards it in the Keepers' Tomb. Beating him always gives the
   flute, and the River Key with it.
2. **The Breath of the Keepers**, five notes. They are Velakanta's: light the three lamps, ring the
   songhouse's bells, and answer the Drowned Colossus.

The objective line says which is next (`way_on` in `thorn_song.py`). A party that has been to either
place before it first meets the thorn gets other scenes there, and less walking back. With both, after
the night by the log, Temur plays the thorn its song: a light under the roots, the old stones, leaves,
small blue lights, and the whole of it goes back into the ground. The way stays open, and goes
on to the Headwaters. `odras_flute.py` says who has what, and
`prepare_flute.py` draws the flute and makes the notes. A journey saved after beating the Pallbearer is
given the flute when it is next loaded.

### The Headwaters

Upriver from the thorn: the landing, three falls that breathe, the Glasshouse, the lamp road by night, and the lake at the head of the river, which is as far as it goes for now
([the plan](docs/Headwaters-plan.md)). `headwaters.py` runs the visit, `headwaters_map.py` holds the map and what can be
saved about it, and `headwaters_words.py` everything anybody says. The river's breath is one clock (`BREATH`), and every
strip of water, each crossing and the roar of it look it up. `old_crossing.py` is the ferryman's other way over, off the
towpath's pier. `prepare_headwaters.py` paints the place, a while at a time, with the brushes in `headwaters_art/`;
`prepare_headwaters_foes.py` paints its creatures, icons and small things in a few seconds. Put a
`headwaters.mp3` in `assets/audio` and it plays there; until then it is the Spillway's.

Inside the Glasshouse is a map of its own. `glasshouse.py` runs it, `glasshouse_map.py` holds the rooms and what can be saved about
them, `glasshouse_words.py` everything anybody says, and `glasshouse_work.py` the two things done close up, the bench and the
furnace. `prepare_glasshouse.py` paints all of it in a few seconds. The porter's art is a stand-in: put `porter.png` in
`assets/field-cast` and in `assets/portraits/cast` and it is used instead of `porter-stand-in.png`.

Once the party has slept there, the way out of the door is the lamp road: the yard again, and three terraces over it, by night.
`lamp_road.py` runs it, `lamp_road_map.py` holds the map, the lamps, the eight sleepers and what can be saved, and `lamp_road_words.py`
everything anybody says. `lamp_road_map.away()` is who is up there instead of at home. `prepare_lamp_road.py` paints it from the same
brushes in a few seconds (the moving water takes a minute the first time). `assets/lamp_road/morning` is the same road the day after.

Up the last stair is the lake. `lake.py` runs it, `lake_map.py` holds the map, how far things have got and who stands where, and `lake_words.py`
everything anybody says. `lake.View` is the whole of it seen from further back. The fight is `battle.GraninaBattle`. `prepare_lake.py` paints all of it
in about a minute (`map`, `views` or `battle` for a part). Averil, Ena and Malrec are stand-ins: put a field sheet called
`averil.png`, `ena.png` or `malrec.png` in `assets/field-cast` (and a portrait in `assets/portraits/cast`) and it is used instead; then `prepare_lake.py views` makes the small one.

### The mine's look

The excavation, Astral Hollow and the Lower Workings are dressed the way the lair
is: the game lays the cave's tiles and `mine_look.py` lays light, a cart track,
timbering and standing water over them. `prepare_mine.py` draws it in about 5 s
(`assets/mine/ART.md`). Its paints are in `cave_paint.py`: every prop is edged with a
darker shade of its own colour, never black. The track leads from the cave mouth
to the forecourt of Shalehorn's gate, and nothing in the dressing ever blocks a
tile. Whoever walks through the Selvar door to the Crew Refuge goes under its lintel
(`LowerWorkings.over_the_party`). There is no shortcut out of the refuge: the way back is
the way in, and the cave mouth stays buried.

### The Mill Road

Between the fields and Windehus (`mill_road.py`; the map is `mill_road_map.py`): 121 tiles of road from one to the other,
below the mountain and then up past the end of a cliff. Retri was sent for two things, the bearings and the road lamps, and
this is where the lamps are. The road goes by everything but three set fights; the rest is there for whoever wants it.

- **Wild Grass**, the lower land, has foes of level 6 to 8, and **Mill Country**, the upper one, 9 to 11. Each kind does
  one thing that can be seen coming (`battle.MillBattle`): a ram lowers its head at somebody, who should guard; a wolf goes
  for the most hurt; a howler calls a friend, once.
- **Ten road lamps** to light in passing. One lit by hand burns gold, keeps its own stretch of road safe and sounds a note
  higher than the last. The mill pays 25 gold for each of those after the reunion, 100 for the beacon, and has the
  Lamplighter's Glass for all ten (half as many random fights for whoever wears it).
- **Cobb**, on top of a cart with a wheel off, halfway. Supplies after that, and the save sphere is next to it. The other
  cart is in the south-west corner. Its last wheel mends his, his prices come down by a fifth, and with its goods back Brisa
  sells two more things in Windehus (`arms.OFF_THE_WAGON`).
- **The beacon** wants its stone. The prints go from it to **the hollow**, where Harrow is asleep round it
  (`battle.HarrowBattle`, about level 9), and whoever wrote on **the old watch**, over the bridge, had seen that before. Lit,
  it wakes the rest of the lamps blue, nothing comes near the road any more, a drawer in its foot has the key to **the old
  stair**, 30 tiles shorter, and Harrow comes down to lie by it: the party can rest against him.
- **The river** is brown, here and in the fields, until the Old Waterway has been put right (`field_grass.MURK`).
- From level 18 on, nothing that is waiting here stays to fight, Harrow included.
- **The west road** is Retri's way home, four days round the ridge. It is the end of the cave he came in by that fell in.
  The Sunrest end is open.

[docs/Quest-logic.md](docs/Quest-logic.md) has why each of these is there, and what any new quest should be able to answer.

Korward's map (M) shows all of it and where the party is. `prepare_mill_road.py` paints the country and recolors its
animals; `assets/mill-road/ART.md` says which pictures are standing in for ones still to come.

### Windehus

The ridge town is closed on every side by something you can see: the wood comes
down behind the houses and along both flanks, and a garden wall and hedge run
along the south, open only between the gateposts. `windehus.py` is the map,
`prepare_town_tiles.py` draws and bakes it (about 3 s) and
`prepare_town_edges.py` plants the wood for it.

Ten townspeople have a place to stand and something to say that follows the well
and the road (`townsfolk.py`), and are talked to over their counters too. Their
pictures are made elsewhere: `assets/town/people/README.md` has a prompt for
each and `python import_townsfolk.py` brings the results in at the game's size.
Nobody appears until their sheet is there.

Seven doors open. The inn's stairs are one straight flight through its back wall:
walk onto them and they come out upstairs, where facing a bed rests the party for
nothing. Everything indoors is drawn to the size of the people who use it
(`windehus_rooms.py` is the rooms, `prepare_town_rooms.py` draws them).

### The gate key

The old channel under Windehus is shut at both ends (`gates.py`). Temur's father
has the only key and hands it over the first time the party calls at the mill.
It opens the drain arch from the town; the culvert beside the falls has its lock
on the inside, so it stays shut from the fields, and from within, until somebody
walks down there and unlocks it. After that it is a way in and out. Journeys
saved before the gates keep whatever they had already reached.
`prepare_gates.py` draws the gates going up and makes their sounds.

Things like the key are kept on the **Story** page of the Items menu, beside
Supplies and Loot (`story_items.py`): the mill bearings, the route map, Temur's
rubbing, the key, the red glass chip, Branto's letter, the foreman's last page.
Each is there for as long as the story says the party has it. To add one, give it
a name, an icon, a line and a condition there.

### The Roost and riding

What was the bakery is **The Roost**, Nessa's stable. (Hanne bakes at a clay oven at the end of the inn now.) Once
the well runs clear the Dregs come by night for the Ramoa. Talk to Nessa by the broken pen to take her gran's
lantern and start the **optional** Drovers' Road rescue. The east trail stays independent of the rescue.
When the birds are home she opens the book again: a **Riding License**, a whistle, and a cream
bird for 1200 gold, named by whoever buys her. Both times she walks them there: to the post by the yard to light
it, and then along the lane to the yard's gate and in at the doors (`roost.py`; the party goes in her footsteps,
`stage.walk(..., behind=)`). Slate, moss and dusk turn up in the yard as the fifth, sixth and
eighth lamps on the couriers' line are lit. Nobody but Emeric rides red.

One bird is all they need to buy. Each of theirs is given to one of the party at the counter (giving somebody a bird
that is somebody else's swaps the two), and Nessa lends a cream one to everybody without (`roost.coat_of`).

- **Riding** (`riding.py`): R, Triangle/Y, or the whistle on the Story page. In the fields, on the towpath and on
  the Drovers' Road, and nowhere else: she waits in the yard while they are in town, and won't go under a roof or
  past the Hushwood's stones. Riding up to one of those, they get down, and they come back out on foot until somebody
  whistles. The yard has a wall they can't get over, and a gate that shuts itself. They get up to nearly twice a walk,
  and half as many things come out at them (`Riding.counts`: every other tile of a ride is one nothing notices).
- **In line:** everybody rides, two tiles from one bird to the next. `party_walk.PartyTrail` keeps the line, on foot
  and mounted: turning round on it, nobody is ever set down on a tile somebody ahead has just taken, and where there
  is no room behind the leader it looks for some. They talk from the saddle, and get down for a scene that walks
  them somewhere (`Riding.step_down`, called by `stage.py`).
- **Roost Posts** (`roost.POSTS`): eight of them, each lit once from the lantern. From any lit one to any other, on
  the painted board (`roost_board.py`).
- The counter is `roost_desk.py`. Everything is in `cave_story["roost"]`; `prepare_mounts.py` draws the birds, the
  posts, the board and the icons.

### The Drovers' Road

West of the fields, through a gate whose chain has been cut (`drovers_gate.py`), over the tops: the High Order's old
courier road (`drovers_road.py`; the map and its puzzles are `drovers_map.py`). Three dark towers, each lit its own way.

- **First Roost:** the winch wants its handle, and two Rustlers are poking a fire with it. The lamp going up is what
  lets the bridge down.
- **Bridge Roost:** three bells, rung in the order the waystones say.
- **Last Roost:** five mirrors that turn, and one way of standing them that brings the light in. It wakes the camp.
  If the party aims the mirrors in the dark, the last bell sends the light straight through to Last Roost.
- **The Dregs:** Burr and Tick by the fire at First Roost, Pim and Midge asleep at the camp, and Ragwort, who is the
  Drover. Each has a portrait (`prepare_drovers_faces.py`), and those who fight have a small one in the order of turns.
- **Ragwort, the Drover** (`battle.DroverBattle`): his rope is cut by anybody else's weapon, and halved by a Guard; his birds
  run through everybody unless he is hit for 360 while they bunch up; at half his HP Admiral walks off, and is never
  hurt. For an ordinary party, about level 16 or 17. His 620 gold, the Rustlers' 120 and the camp chest's 460
  pay for a cream Ramoa at The Roost. Nessa calls her a fleecebeak.
- In the last tower is the line's ledger, and the last thing written in it.

`prepare_drovers.py` paints the road, its props and both backdrops, and `prepare_drovers_cast.py` its creatures. The men
are drawn with the rest of the Dregs, in `prepare_dregs.py`. `assets/drovers/ART.md` says what is what.

Losing a fight anywhere under Windehus or out past it wakes the party where it came in (`Underground.spawn`).

### The story between the mill and the thorn

Small scenes that carry it, each played once (their flags are `STORY_FLAGS` in
`save_game.py`; a save from before them simply meets them when it gets there):

- **Four Gold:** after the reunion, Temur's father pours water out of a barrel,
  and says where the spring ought to come up. The well on the square can be
  looked into, before and after.
- **Rando,** Larvel's brother, by the hearth in Windehus Inn: he is trying to
  raise a party for the crew under the side drift. Once they are out he has the
  foreman's last page.
- **Branto's letter:** Korward calls the party over below Sunrest's gate, once
  the talk over the rubbing has sent them east. Sixty gold sends lamp oil home,
  and it shows from the Hushwood at night. `letter.py`.
- **The one Merren saw,** and what he was paid with.
- **The freight tag** on the towpath's last post, where the Dregs were tied up.

Seren joins at the party's level, bound to nothing any more, in the Order's mantle with a
starglass rod. She walks with the party and fights as a third member. Her art is placeholder, made from Retri's
sheets by `prepare_seren.py`.

Once Larvel's crew is out of the Lower Workings, his brother Rando asks to come
along, by the hearth in Windehus Inn, and Larvel walks in wanting to ask the same
thing. The party picks one on the spot; the other stays with the crew at the inn
and will trade places whenever he's asked (`brothers.py`). Each has a battle move
of his own on top of his class's, joins unbound, and has something nobody else can do in the field:

- Rando has Put a Word In: an ally acts next and hits 30% harder. With
  him along Merren takes 15% off, and people in Windehus have things put by for him
  (`townsfolk.FOR_RANDO`).
- Larvel has Shore Up: the next hit on each ally is halved. He digs the six
  seams of ore in the old mine that nobody else dares to (`ore_seams.py`).

Their battle sheets are made from Retri's by `prepare_brothers.py`. The crew is up to
four: everybody aboard walks along and speaks in scenes, and three of them fight.
The fourth rests; Formation, in the menu, changes who fights.

### The Keepers' Tomb

The keepers of the Selvar song are buried in the mountain over the towpath. A long flight of steps goes
up from the road through a cut in the bluff, out of sight, to a ledge with the tomb's front carved in
the rock at the back of it. Fenn has his own way there: rough steps behind the crane, a path along the
top of the bluff, and his handcart parked at the end of it when he has gone up. Inside, a stair comes up
into the mourners' room, where nothing attacks: a shrine to save at, and Fenn with his bench. The keepers' door past them stands open on the dark. The first time, Seren
feels what is waiting in there (or, without her, the flame in Fenn's lantern leans in at it).
Going in is a choice. Past the door is the bearer's walk, about forty steps of it with two turns and no
light at all: Retri strikes one and something pinches it out, so they feel their way up the wall,
beg somebody's pardon in an alcove, and count more feet than they have. They can turn round and walk
back out until they reach the porch. There they hear something in the dark, one lamp catches and goes
out, then all of them light, and behind them the porch's own wall closes over the end of the hall. From
then on there is no way back and nothing of the hall or the front room to be seen: only wall, with one
word across it in gold. It opens again when the Pallbearer is beaten, or before that for anybody who has
read what Odra said on her niche in the gallery and says it to the wall. The alcove is empty when they
go back to look. `keepers_door.py` runs all of this, and
`prepare_tomb_door.py` makes its pictures and sounds.

Teaching stones by the walls each teach one glyph: take a rubbing
and Retri can read it. The way on is shut by four seals, each a slab with a
row of empty sockets. Turn the sockets through the glyphs you know and press
the seal; every glyph that is right lights blue, and when they all do it
parts down its seam. What to set is on the walls: the inscription, the great
mural, the keepers' law, and the first keeper's own words on her niche.

On the way: the keepers' niches, the scriptorium, the hall of the waking, the
singers' ring, the niche of the keeper whose name was cut away (Veskar), and
the Red Night in four panels. In the vault, Odra's testament says what
Granina is, and what cutting the song does. Six chests hold new gear (the
Keeper's Band, the Chisel Charm, the Lullaby Veil and Odra's Chime). The
Servants of the Buried Sun walk it, everywhere past the keepers' door, at level 25
and up (`TOMB_ENEMIES` in `battle.py`). `tomb_map.py` holds the map, the seals and every word
on the walls; `tomb.py` runs the visit, `seal.py` the puzzle, and
`prepare_tomb.py` paints it (`assets/tomb/ART.md`).

Reading Odra's lid wakes the Pallbearer. He leaves her flute behind, and the River Key, which
opens the low door at her back (`river_key.py`). For testing, `LENT` in that file is `True`, so the
party has the key from the start. Set it to `False` to have to win it.

### Who somebody is, and undoing a binding

Everybody levels up as themselves. `GROWTH` in `stats.py` says what each person gains, and `KNACK`
puts it in a few words; a class adds its own on top, for every level they have, whenever they take it. So the same class suits two people differently, and nobody is behind for having waited.
Seren, Rando and Larvel join unbound. Temur always comes, and so does Seren.

On the west road, the first time the party goes that way with Temur, a man on a maroon bird
overtakes them: Emeric, who used to be an enchanter of the High Order. In Windehus the bird, Claret, is
tied outside the red house on the mill ridge, and he is at home. He can undo a binding, for 100 gold
a level every time (`GOLD_A_LEVEL` in `bindings.py`). What the class gave goes, its gear goes back in
the pack, and what was learned sleeps until that class is taken again. `emeric.py` has all of it;
`prepare_rider.py` draws the two of them on the road. His own sprite is a stand-in until he is imported
(`import_townsfolk.py`).

### Velakanta, the sunken city

Under the tomb. The paving, the statue and the dry fountain in the Sunrest fields
are the top of it, and the rest went under on the Red Night. Three keepers' lamps
hold the river back. Light one and it drops a terrace, and the next street comes up
out of it:

- **The avenue:** two teaching stones, river and lamp. The first lamp wants the two
  glyphs on the key.
- **The market:** the second lamp wants what is cut on the wall behind it.
- **The songhouse:** the third has no sockets. It wants five bells rung in the order
  of the verse on the walls. That verse is the start of the keepers' song, which
  nobody had. Ringing it wakes the Drowned Colossus, and once that is answered Temur
  has the five notes the black thorn wants.
- **The low road:** the keepers' store, and a long stair up. It opens from below into
  the floor of the fallen chapel in the fields, and after that it goes both ways.

Every open doorway on the avenue and off the market can be walked in at: nine houses,
from the river watch to the lampwrights. What is in them says who lived there and what they
were doing when they stopped, and nobody explains it. SEARCH means there is something to
find: potions, gold, a little RP, the Riverweave Sash and the Ferryman's Knot
(`city_rooms.py`).

Five chests hold new gear (the Lampwright's Lantern, the Songhouse Mantle, the
Velakantan Mail and the Riverglass) and an arm for somebody in the party. A great door
at the top of the city wants the shabti from Den Mother's Lair, and stays shut for now. Nobody
has to open it: a sixth bell answers the songhouse's five from behind it, and the door, the river
watch's night book and the shabti's own page in the Story items all point there. `city_map.py` holds the map, the answers and every word on the walls; `city.py`
runs the visit, and `prepare_city.py` paints it (`assets/city/ART.md`).

### Astral Hollow

The timber door in the north wall of the northeastern quarry room leads to Astral Hollow.
Face the door and confirm. Shalehorn stamps beside Ondastela and draws blue energy
from the stone. The second quake sends Temur crashing down if Retri is searching for him.
Confirm during the entrance to skip ahead to the dialogue.
Guard with the charge target to expose its flank. Physical attacks then deal
triple damage until Shalehorn's next action. Quarry Tremor hits
all standing fighters. During Burrow, use the turn to guard or heal. First Boss plays for
this encounter. The gate's far side is in the south wall, open and lit: walk out of it, or face it and
confirm. After victory, approach or face the stone to see its reveal and open
its classes. The first time, Theo comes in to say what a stone does to people before
anybody touches it (`stone_warning.py`). Use L1/R1 to choose a party member and
left/right to choose a class: each page has what it is for, what every level in it adds, what
it carries, the member's stats with it, and every ability with its level and cost. The
confirmation defaults to Go Back: select Bind only when ready. A binding holds. Select Not
today or press Back to decide later, and come back to the stone.

**Sync**, in the menu, is a book of every stone in the game, to read and compare; classes are
only ever taken at the stones. A stone nobody has found yet shows as ??, and so do its classes
(`sync_book.py`; `class_page.py` draws the pages for both).
Seer ignores armor, Sollers earns bonus victory gold, and Saint restores 3 HP on Guard.
Retri and Temur appear in class-specific outfits during battles after attunement.
The southern door returns to the quarry. Saving a journey is not yet implemented.

In **Formation**, confirm a member to switch between fighting and resting.
Highlight a standing member who fights and press **Right** to set the field leader.
Everybody else follows one tile behind, including around corners. The
leader choice travels with the save. Up to three members fight at once.

Run the regression checks with:

    python -m unittest discover

This project reuses three existing Ipi assets, copied into this project:

- assets/retri-overworld.png — Retri's directional walking atlas
- assets/portraits/allsprites.png — supplied pixel-art portrait atlas; the dialogue panel crops Retri from it
- assets/cobble_floor.png — cavern floor tile
- assets/wall_brick.png — cavern wall tile
- assets/audio/cavern-travel.mp3 — cavern exploration music

The title menu reuses the main Caldrona title, copied byte-for-byte from https://github.com/dcbaughman/Caldrona:

- assets/title/sky-*.png — from assets/caldrona-title/sky-*.png (day, sunset, crescent night, and orange-moon blends)
- assets/title/logo-384-*.png — from assets/caldrona-title/logo-384-*.png (384-wide wordmark; the home menu shows alpha step 15)
- assets/audio/gold.mp3 — encoded at 128 kbps from assets/music/gold.wav (title theme, about 150 seconds, looped)

The bundled VT323 and Press Start 2P fonts are from Google Fonts, with their SIL Open Font Licenses in fonts/. This project has its own local Git repository, separate from the full game in PycharmProjects/Ipi.

### Tabulae

**Tabulae**, in the menu, is the book of every creature met so far: one stone tablet each, a page to a place, 45 of them on
eight pages. Up and Down go through the creatures, Left and Right (or L1 and R1) through the places.

- **Met once**, a creature shows its picture, its level and HP, what it is weak to, resists and shrugs off, and a line about
  it. That is what the fight itself shows, kept for before the next one.
- **Beaten once**, its tablet is written: somebody in the party adds a line, and the page after the fight says *TABULAE +1*.
- **What it leaves** starts as ?? and is filled in as the party comes by it, off the ground or out of its pocket.
- **A page with every tablet written** can be read over, once, for RP for everybody aboard: 4 on the first page, 14 on the
  last. The menu puts *+RP* beside the book while one is waiting.
- Nobody met yet is a dark shape and ??, and a place nobody has been to doesn't give its name.
- **Nothing can be missed.** A creature the story has left behind is written up in full from what people say, and a journey
  saved before there was a book starts with the places it has been through written from memory.

`tabulae.py` is the book and its record (`cave_story["tabulae"]`), `tabulae_notes.py` has the pages and every word on them, and
`prepare_tabulae.py` paints the stone. Whoever adds a foe to `battle.ENEMY_ROSTER` adds it to `tabulae_notes.py`; `test_tabulae.py`
asks after it.

### Saving and continuing

A floating save sphere stands outside Shalehorn's room, two tiles left of the
entrance approach. Face it and press Enter/Cross, or walk toward it, to choose
one of four files. Occupied files require an overwrite confirmation; Go Back
is selected by default. Escape/Circle closes the panel. Mouse selection works
in both the file list and the overwrite prompt. A successful save restores
the roster's full HP and MP and revives fallen allies, both in play and in
the saved file. Standing allies keep their existing ailments.

Continue on the home menu opens the same four files for loading, with party,
level, gold, location, and save time. Files live beside the game in
`saves/slot_1.json` through `saves/slot_4.json`. Each stores party statistics,
classes, attunement, equipment, research, consumables, gear, analects, material
and bazaar progress, recruitment, opened chests, boss/world flags, and position.
New Journey leaves existing save files intact. Writes use an atomic replacement;
an unreadable file does not prevent using the other slots. Saves occur only
when selected at the sphere.

### Crescendo

Each party member has a Crescendo meter and one equipped move. A damaging action
earns 16 charge. Healing, applying a stronger ward, or marking an enemy with a
lesson earns 12 when it changes the battle. Surviving a direct hit adds 8 plus
30 times the HP lost as a fraction of maximum HP, up to 20 for that action.
Charge carries between battles and through saves. KO clears it.

Open **Crescendo** in the field menu to equip one of four moves for the selected
member. Use Left/Right or L1/R1 to switch members. At 100%, the meter turns gold
and the equipped move appears under **Abilities**. It spends the full meter and
uses a rank-5 CTB turn without spending MP. Defaults are Rising Edge for Unbound,
Starbreak for Seer, Gilded Strike for Sollers, Dawn Chorus for Saint, and Onyx
Sever for the planned Weaver class.

Each Crescendo has its own two- to three-second animation. The cavern goes
gray during the cast so the colored effects stay readable. Damage and recovery
numbers appear at the move's impact, including green healing and blue MP gains.

### Ability balance

Strength and Magic both climb as a cube (`combat_math.py`), so a move is priced as
a number of plain Attacks or plain spells and keeps that worth at every level:

- **Weapon moves** are "N times an Attack" (`research.ATTACK_MULTIPLIERS`), and
  **spells** are "N times twice Magic plus 4, plus the curve" (`magic_damage`).
- **The spells of weapon classes** (Salt Spark, Smoke Spark, Hollow Tithe) use
  Strength or Magic, whichever is higher.
- **Saint's healing** adds a share of the ally's own maximum HP. A Potion restores
  30 HP or a fifth of the maximum, whichever is more.
- **Crescendos** are worth three Attacks, or nearly three spells, for a full meter.
- **Set-up moves** (marks, links, guards) are quick, so using one costs less time
  than a blow.

`test_balance.py` holds these: no damaging move may fall below its price between
levels 5 and 25, and no class may run away from the others.

### Elements and icons

There are eight elements: Fire, Water, Ice, Earth, Wind, Light, Dark and Ancient
(yellow). `elements.py` is the one place that says which move carries which;
battle and every menu read the same table, so an icon can't disagree with the
damage. Change a move there and both follow.

- The icon beside a move is its **element**. Weapon moves take the element of the
  weapon in hand; a plain weapon shows a small grey ring.
- The **sword** marks a physical attack and the **wand** a magical one. A move
  that does no damage has neither, and shows the ailment it lays or what it is
  for: healing, guard, strengthen, weaken or plunder.
- Ailments have icons too, beside whoever has them, with the turns left when the
  ailment is timed.
- The foe's panel shows the elements it is weak to, and beside "Next:" the element
  of the blow it is about to land, with a sword or a wand. No mark means no blow.
- A hit a foe minds shows WEAK! over the number, and one it shrugs off RESIST.
- Older gear words belong to the eight: holy is Light; nox and onyx are Dark;
  starlight and topaz are Ancient.

Every foe fears something and shrugs something off, mostly by its nature:

| Nature | Fears | Shrugs off |
| --- | --- | --- |
| Spiders and silk | Fire, Light | Dark |
| Ember beasts | Water | Fire |
| Whatever flies | Wind | Earth |
| Stone and shell | Water | Earth |
| Touched by the red stone | Ancient | |

A weakness is 150%, a boss's is 125%, and 175-200% gets through armor, which already
gives any spell 150%. They live on each foe in `battle.py`: fire, water and ice in
their own fields, the rest in `elements`. Retribution and Vetch follow the same chart.

Elemental off-hands cut damage of their own element by 25%, and the Equip page shows
the icon. Fire-resistant armor still adds to that.

The pictures are drawn by `prepare_icons.py` into `assets/icons`: 9x9 drawings in a frame
of their own colour, about as tall as the words. They are only ever enlarged by whole
numbers (`ScaledCanvas.keep_whole`), so they stay crisp in any window. `test_elements.py`
casts every move and checks its icon against the damage it really dealt.

#### Elemental spells

Every path can research one, beside its seven moves, for 3 RP. They cost 3 MP and are
always under Magic. Whichever stone a hero is attuned to, one of its three paths has fire.

| Stone | Spells |
| --- | --- |
| Ondastela | Seer: Gale (wind) · Tidecaller: Hoarfrost (ice) · Corsair: Powder Flash (fire) |
| Noktakoro | Weaver: Winter Weft (ice) · Sollers: Fox Fire (fire) · Riqizaurkeis: Open Grave (earth) |
| Senbranka | Saint: Votive Flame (fire) · Ensifer: Crosswind (wind) · Warden: Bedrock (earth) |

Seer, Tidecaller and Weaver cast theirs from Magic; the others use the higher of Strength
or Magic. `research.ELEMENTAL` names them. `prepare_element_fx.py` draws them into
`assets/battle/fx/element_moves`, in the element's colours whatever stone the caster has.

#### Elemental arms

- **Harl's forge**, the weapon shop in Windehus: one elemental weapon for every path (120
  gold), and the rest (240) once the river runs clean. The page shows what a piece would change
  for whoever it's for, and ENTER again puts it in their hand. Harl has a stand-in's sprite
  (`smith-stand-in.png`, Bram's in his colours) until `smith.png` comes in.
- **Brisa's armour shop**: elemental off-hands, which take a quarter off their element.
- **Four chests**, one each in the spider lair, the waterway, the tomb and the sunken city, also hold an
  arm for somebody in the party who can use it.

`arms.py` holds the stock, the prices and the shop; `equipment.LIVE_ARMS` what each does.
`test_arms.py` checks that every path can buy an element and that nobody is sold a thing
they can't hold.

### CTB battle order

The slim right-edge queue shows the current combatant (muted gold pointer) and
five upcoming turns. Party members use small portraits; monster entries use
MON A/B/C and bosses use BOSS, unless they have a face of their own
(`assets/portraits/cast/<name>-22.png`). Enemy letters also appear in the selected enemy
name in the bottom panel; there are no overhead nameplates. The turn number counts individual combatant actions, including
monster turns. HP and current/maximum MP remain visible throughout battle.
Choosing actions and targets does not advance battle ticks. Preview assumes
rank-3 actions for later turns and uses the currently selected action for the
current actor, so it is a forecast, not a guarantee of every future action.

Recovery is `ceil(tick_speed(Agility) * action_rank * status_modifier)` using
effective equipment-adjusted Agility. Breakpoints are implemented in `ctb.py`:
0:28, 1:26, 2:24, 3:22, 4:20, 5–6:16, 7–9:15, 10–11:14, 12–14:13,
15–16:12, 17–18:11, 19–22:10, 23–28:9, 29–34:8, 35–43:7, 44–61:6,
62–97:5, 98–169:4, 170–255:3. Values outside 0–255 clamp to the endpoints.

Attack, Flee, and Steal use rank 3. Items, Guard, marks, wards, Quick Cut,
Knife Flick, Swell and Lid Shut use rank 2. Sheath Step uses rank 1.
Healing/MP recovery lessons use rank 3. Moves that only set something up use
rank 2 or 3 (`research.MOVE_RANKS`). Other offensive lessons use rank 4,
or rank 6 when learned at level 12 or later. Guard and wards expire at the
recipient's next turn; they can cover multiple intervening enemy actions.
Shalehorn's telegraphed sequence advances on its own CTB turns.

The opening is deterministic: each actor starts with `tick_speed * 3` wait;
equal counters resolve in party/enemy registration order. A separate randomized
opening formula was not supplied. Every living monster has its own counter.
Dead combatants are excluded from forecasts and future turns.

The scheduler supports Haste (half recovery) and Slow (double recovery). Applying
Haste immediately floors the remaining wait divided by two; Slow doubles it.
Removing either leaves the existing wait alone. This provides timing support
for future status moves; no new Haste/Slow spells have been added here.

### First ailment and enemy-skill set

These are Caldrona's own balance rules, inspired by the supplied status reference:

| Ailment | Effect | Duration |
| --- | --- | --- |
| Poison | Loses 8% of equipment-adjusted maximum HP, rounded up, after each own turn; can cause KO. Shalehorn takes 2%. | Until cured |
| Frozen | Loses one CTB turn; recovery still uses rank 3. Physical damage thaws the target. Thawing or curing grants resistance for two own turns. | 1 affected turn |
| Darkness | Physical hit chance drops to 25–65%, based on Accuracy versus Evasion. Magic is unaffected. | Until cured |
| Silence | Blocks commands classified as Magic, without spending MP or a turn. Items, Guard, Attack, and Abilities remain available. | Until cured |
| Webbed | Halves Evasion and blocks party escape while any standing ally is webbed. Other commands remain available. | 3 own turns, or 1 from Web Shot |

Poison, Darkness, and Silence persist on standing characters through
battle exit, exploration, and saves. KO clears all ailments. Continuing after
a party defeat clears the entire roster's ailments at the entrance. Frozen and
Webbed count down on the affected combatant's own turns. Reapplying never
stacks intensity. Poison damage ticks once per resolved turn in battle.
Shalehorn is immune to Frozen and Silence; Darkness still affects its direct
physical attacks but not its ground-wide Tremor.

Enemy signature skills alternate with basic attacks and require finite MP:
Ivory Spider can poison with Venom Bite. Echo Bat’s Echo Screech and Rock Crawler’s
Dust Ram deal damage with their own animations.
Silenced enemies fall back to basic attacks when their planned skill is Magic.
Quarry Tremor can also inflict Darkness through shale dust. The enemy panel
shows the next planned move, and skill attacks reuse the existing effect art.

Players gain ailments through existing research moves, keeping class pool sizes:
Venom Edge (85% Poison), Smoke Spark (75% Darkness), Mind Flare (75% Silence),
Mist Ray (65% Frozen), Unbound Spark (40% Silence), and Flint Burst (50% Darkness).
Mend also cures Poison. Litany cleanses ailments while restoring MP.
Research descriptions show these additions.

Remedy cures ailments on a standing ally, costs 12 gold at Merren, and
uses the existing antidote icon. New journeys start with two Remedies; existing
save inventories are preserved. Healthy targets do not consume a Remedy.
The battle item list scrolls four rows to keep its panel compact.

PSN/FRZ/DRK/SIL labels show remaining turns in the bottom party/status panels.
The selected enemy's ailments replace its next-move hint while afflicted.
Permanent ailments show PSN/DRK/SIL without countdown numbers. A translucent faceted ice shell pops up at impact and stays until thaw; it then
breaks into shards. The overlay follows camera movement and larger monsters, and a small colored edge marks afflicted CTB entries.
Shalehorn's tell uses the existing message box while choosing a command. Poison damage has its own brief green damage number.

### Frozen crystal animation

Frozen uses `assets/battle/fx/frozen-shell/`, generated from the supplied frozen
adventurer GIF. The ice is an overlay over the current class/monster sprite,
not a replacement character. It grows from foot-level shards at the hit contact,
closes into a translucent crystal, shimmers for as long as Frozen remains active,
and breaks apart when the status expires, is cured, or physical damage thaws it.
KO, victory, defeat, battle restart, and battle exit clear the overlay. This is
a visual update; freeze duration and resistance rules remain unchanged.

`prepare_frozen_fx.py` rebuilds the packed transparent frames and preview GIF
from the preserved generated source. Exact ImageGen prompt and asset details
are in `assets/battle/fx/frozen-shell/art-notes.md`.

### Persistent poison animation and cures

Poison now uses `assets/battle/fx/poison-aura/`: purple fumes, green bubbles, and
a brief application puff inspired by the supplied Poison Progression GIF. The
application animation waits for impact, then loops until Poison is actually
removed. Already-poisoned party members resume the held loop in the next battle.
The overlay follows characters, larger enemies, and camera movement. A KO
clears Poison and its overlay. A revived character can be poisoned again.

Party records store permanent ailments in the optional `ailments` dictionary
using `-1` for until-cured. Old save files without that dictionary still load.
Standing characters carry these ailments through saving, loading, winning,
and fleeing. Reviving a party member and continuing after a defeat clear ailments.
Remedy works in both field and battle; Saint's Mend removes Poison, and Litany
removes all ailments. HP recovery alone does not cure them. The Status menu lists
current ailments. Frozen retains its existing one-turn/thaw behavior and is not
written into persistent party records.

`prepare_poison_fx.py` exports the transparent native overlay frames and preview
from the preserved ImageGen source. The exact prompt and art notes are in
`assets/battle/fx/poison-aura/art-notes.md`.

### Darkness and Silence visuals

Darkness gives the actual combatant sprite a near-black tint while preserving its
transparent silhouette and faint internal detail. Cached tint variants follow
guard/standing poses, and curing Darkness restores the correct original sprite.
Poison fumes and Frozen remain independent overlays, so combined ailments are
visible together. KO clears Darkness and its tint. A standing character retains
Darkness between battles until it is cured.

Silence uses a small muted-violet hex over the mouth with three crossed stitches.
It follows the actual sprite during camera motion, lunges, and hit blinking.
It disappears on cure/KO/exit. These are native Tk shapes and cached in-memory
tints; they do not replace character artwork or add overhead nameplates.

### Sunrest cave story and route

The main route is now a linear backbone through the existing entry room, lower
workings, blue-seam room, and Shalehorn forecourt. The first chest, Temur, save
shrine, and boss door retain their established locations. Mining carts, discarded
tools, a damaged support, and a lantern/ledger can be inspected by facing them
and pressing Enter/Cross. Props do not obstruct the corridor backbone.

Retri lights the trail for Ena before following Temur into the excavation.
He takes two steps into the room, pauses to look left and
right, and takes another step before the cave-in. Falling debris, drifting dust,
the supplied rock-fall sound, and Retri's startled jump mark the collapse. The
stone shoulders stay joined to the cave wall as rubble plugs the tunnel. After
the dust settles, Larvel points Retri along the rails toward the blue seam.
The old landing off the entry shaft holds Temur's survey sketch. Inspecting
it changes what Retri notices at the damaged inscription.


At the forecourt, speak to Theo for a clue about the sealed stair. The gate
leads into Shalehorn's chamber. The separate passage southeast of the gate
leads to the optional level 20 rescue. Follow the four red warning boards
east, north and east again. Larvel calls out once at the landing. The signal
rope moves twice each way. Descending takes a separate interaction and
the return stair brings the party back beside Larvel.

Saves preserve collapse, miner-warning, and inspected-object progress in the
optional `cave_story` field. Older saves load after the opening without replaying
it. Positions in removed legacy corridors move to the nearest current floor
tile; malformed/out-of-map positions still fail validation.

Shalehorn's neck hinges into a slower Charge toward the center of the
battlefield. The cave dims to gray for the blue tusk shimmer, and loose shale
flies backward along his path. Tremor ripples the
existing floor pixels from the impact toward the party. During Burrow, the
surrounding shale forms a recessed opening that stays visible until Eruption.
The battlefield lighting cycles through the effect while the battle UI stays
still.

Press **T** at the title screen, then use **L1/R1** or **Q/E** to cycle through
Character Skins, Test Animation, Crescendos, and Player Moves. In an animation
tab, select a move with Left/Right, step frames with Up/Down, and replay with Enter/Cross.
**C** compares the previous and revised Burrow, Tremor, or Charge at the same
frame in Test Animation. Crescendos previews all 20 moves in a practice battle,
including the four planned Weaver moves.

Player Moves previews both fighters' equipment poses, bare-handed strikes, magic
casts, and critical kneeling. **C/Triangle** switches outfits. In battle, basic
attacks and weapon-tagged lessons use the equipped weapon's motion. Magic holds
the focus or hand in front for a short glimmer before release. Fighters kneel at
25% HP or lower and use the fainted pose at zero HP.

In Player Moves, select a weapon strike or cast with Left/Right. **W** cycles
Retri’s weapon and **S** cycles Temur’s without moving the playhead. Staff
and rod selections follow the item between physical strikes and casts.
**C** changes outfits. The preview allows any outfit. Battles use equipped
items and retain normal gear restrictions. Weaver shears use the dagger
motion. Greatsword, pike, halberd and bow have standard preview art only.
Throwing knives leave the hand at release. The combat effect owns their flight.

The live renderer layers the selected weapon between a character pose and
the foreground hands. For ordinary strikes and casts, each item has a row of
five poses shared by all outfits. The first row is the standard art used
when no weapon matches. The existing battle clock selects a single column
for all layers. Swords use a separate 27-pose grip track.

- Run `python prepare_sword_layers.py` for `assets/battle/sword-layers`.
- Run `python prepare_equipment_layers.py` for `assets/battle/equipment-layers`.
  Add new weapon designs in that script and check `action_motion` when adding types.
- Run `python judge_equipment_layers.py` to check standard composites against
  the party atlases, grip alignment, floor clearance, release and distinct art.
  Run `python -m unittest test_equipment_layers test_sword_layers test_attack_fx`
  to include the lab and battle paths. Unbound Retri’s Training Sword is
  compared pixel for pixel against the current party atlas.

In Player Moves, **P** opens a same-frame comparison for the selected outfit.
**C/Triangle** cycles the seven outfits, **B** toggles original/live art,
and **V** switches between inspection and battle size. **H** cycles older
Unbound studies when they exist for the current pose. Left/Right selects
standing, idle, guard, critical, sword or KO. Up/Down pauses and steps,
and Enter replays. Press **P** again to return to the weapon list.

Live art for Retri and Temur is in `assets/battle/party-profiles`. One PNG
per hero and outfit contains eight 80×40 cells across, read from zero.
Standing, guard and critical use slots 0–2. Idle uses 3–18, sword uses
19–45 and KO uses 46. The remaining 15 equipment and casting styles use
five poses each starting at 47, in the order of `STYLES[1:-1]` in
`player_motion.py`. The central 32×32 crops share a ground line.
The weapon paths and contact timing come from the existing combat rig.

Rebuild with `python prepare_party_profiles.py` and check with
`python judge_party_profiles.py`. These use the Python standard library.
The judge compares Retri's 47 approved cells against the untouched
`assets/battle/retri-profile/retri.png` reference, allowing only the live
sleeve recoloring. Sleeves use each outfit's cloth palette. After edits to
costumes or poses, rebuild all three sets of layers and rerun both judges.
Inspect the lineup at both scales for face, silhouette, costume and motion.
The legacy PNGs and earlier comparison studies remain separate.

The standard sword keeps its blade length from windup through recovery.
Player Moves also previews the greatsword, pike, halberd, bow, and whip. The
bow preview shoots at two practice targets at different heights. Battle uses
the same flight effect, aimed at the selected enemy.

### Den Mother's Lair

A short eastern spur off the lower workings ends at a webbed gate. The gate is
sealed in normal play. The planned unlock is to burn the webbing with fire magic.
The lair beyond it contains the Den Mother encounter
and the Black Stone, which can be picked up after victory. Save data records
the gate, victory, and Black Stone progress.

A dead soldier sits in the far corner of the Feeding Tunnels, off the way down; his
shield, helm and spear are by the shrine. The figure in his ribs is a shabti, kept
on the Story page (`shabti.py`). It is there for the mummy's dungeon, which isn't
built yet: that is to open only for a party that has it, so its door should ask
`shabti.carried(app.cave_story)`. Whoever misses it can come back for it.

Flee starts at 75%, adds the fastest standing ally's Agility, then subtracts
the largest Agility-plus-Pursuit value among living enemies. The result is
clamped to 1–100% unless Webbed blocks the attempt. Den Mother has 14 Agility
and 65 Pursuit, giving an Agility 8 party a 4% chance when clear of webs.

Den Mother starts with Spin Web and can summon two Spiderlings. At 60% HP she
adds Silk Shroud, Feast, and Venom Spray. Below 25% she can consume the remaining
brood, telegraph Death Embrace, and enter a temporary fury when hit with fire.
Guard or clear the targeted ally's Webbed status to counter Death Embrace.
Merren's Bazaar carries the Webbed-immune Silkweave Coat and the Embersteel Blade.
Fire deals 1.5× damage to Ivory Spiders and Den Mother and 2× to Spiderlings.
