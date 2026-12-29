# Caldrona story alignment

The [December 27 story bible](Caldrona-Story-Bible.md) is the original working outline. This note records what the game actually does and which choices are still open. Both documents contain spoilers.

## The Drovers' Road

**Ramoa** is the species name, singular and plural. Nessa calls the cream bird a **fleecebeak**. Button and Admiral are the two taken from Windehus. Four other birds come home with them. The old `sheep-bird` asset path stays in place.

| Player action | Result |
| --- | --- |
| Reach Windehus from Sunrest | The north turn into town works before any mount story. |
| Receive the town's thanks for the well | The pen is broken and tracks appear west of the fields. Walking past the pen leaves the quest unstarted. |
| Follow Tobin's lead east | The watch checks `call_stone_lead`. Neither the rescue nor the ledger is needed to pursue the Call Stone or answer the thorn. |
| Talk to Nessa at the broken pen | She lends the lantern, lights the yard post with Retri and opens the west route. The main objective remains available. |
| Light the three towers | The mirrors can be aimed before or after the bells. If the party is still at the bells, the view returns there after the breakout. |
| Beat Ragwort and read the ledger | The birds go home. The ledger changes how the party understands Veskar in the tomb. The tomb also changes their reading of the ledger. |
| Bring the page back | Nessa gives the license and whistle. Burr and Tick pay 120 gold, Ragwort pays 620 and the camp chest holds 460. That covers the first cream Ramoa at 1,200 gold. Nessa lends mounts to the other riders. |

The story states live in [roost.py](../roost.py) and [drovers_road.py](../drovers_road.py). The two routes leave the fields through separate gates in [sentry.py](../sentry.py) and [drovers_gate.py](../drovers_gate.py).

## What already fits

- Retri lights the trail for Ena and takes bearings to **Windehus**. Temur follows the damaged inscription. Shalehorn's quake drops him into the chamber. Branto's letter and the oil sent home already have a visible payoff in the Hushwood. Build on those lamps when returning home.
- The party menu now identifies Retri as a lamplighter and Temur as a trainee inscriptionist. Theo's term *journeyman* still refers to someone who has set out on the Journey.
- The mill, Old Waterway, Tobin's reading, east trail, Hushwood, Odra's flute and the keepers' verse form the current main thread. Vetch knows about the red freight. Tobin distinguishes Granina from the portable glass that carries its echo. Seren's part in making it comes later.

- **Tabulae** (2026-12-28, [tabulae.py](../tabulae.py)) isn't in the story bible. It hangs on something that is: Temur is a trainee inscriptionist who logs tablets and wants to know the truth of things. Its lines keep to what the game has already shown. Who cut the seal, who was behind Vetch, and what knocks behind Velakanta's great door are left open in it.

## Differences to keep in view

| Earlier outline | Current game and open decisions |
| --- | --- |
| Windahus, Ondastera, Noctacoro | Use **Windehus**, **Ondastela** and **Noktakoro** in new material. The white stone is **Senbranka**. |
| Seer, Cutpurse and Saint at blue | [classes.py](../classes.py) gives blue Seer, Tidecaller and Corsair. Sollers is the former Cutpurse and belongs to black. Saint belongs to white. Emeric on Claret charges 100 gold per level to unbind. Granina has no playable classes yet. |
| Move the black stone later | Noktakoro still lies behind Den Mother. Revisit the reward, the shabti clue and existing attunements together before moving it. Senbranka stays in the Waterway pending a pacing test. |
| Ember Drake and a choice of brothers | The level 20 Ember Wyvern guards the crew. Rando and Larvel can trade places after the rescue. Only one travels at a time. A permanent choice would change [brothers.py](../brothers.py). |
| Guardian covenants and imperial factions | Current scenes use the High Order, the mountain's lullaby, Veskar and the Red Night. Decide how those histories connect before introducing the Concordance or identifying a principal blue guardian. Keep the cause of the future disaster open. |

## Next playable chunk — Sunrest

**Built on 2026-12-27 as the Mill Road** ([mill_road.py](../mill_road.py), [mill_road_map.py](../mill_road_map.py)), between the fields and Windehus. The fields are as they were. It has the trader, the dead beacon, a watchtower, a lost wagon, ten road lamps that Retri was sent to light, and a beast asleep round the beacon's stone. All of it but three set fights can be walked past. The trader (Cobb), the beast (Harrow) and the six animals are recolors until there are pictures for them. The README describes it. On 2026-12-28 it was gone over again for sense: what was wrong and what it does now is in [Quest-logic.md](Quest-logic.md), with the story details that were made up for it and that the user confirmed the same day. The notes below are what it was built from; the first crossings still have to be timed by somebody playing it.

The marked route in [grassland.py](../grassland.py) takes 56 steps from (32, 3) to the town transition at (7, 2), including the final attempted step. The field is 64 by 40 tiles. [battle.py](../battle.py) draws one or two enemies from the same three species across the route. The Cinder Hornet, Ashmane Wolf and Torshield Ram are levels 3–5. The Waterway targets a party around level 12.

1. Prototype the meadow, wild grass and mill outskirts with one landmark. The proposed stranded trader and failed beacon would give Retri a practical use for his trade. Keep a walkable way through for players who pass the trader.
2. Use the existing poison sting, wolf lunge and armored ram as a baseline. Try a readable charge and a predator that pressures wounded allies. Keep the Ramoa's role as a mount distinct from any proposed flock enemy.
3. Time first crossings with each blue path and an unattuned party. Compare time, encounters, supplies and level on arrival. Treat 150–200 steps and 15–25 minutes as estimates until those runs exist. Check return routes to the cave, both side gates, Branto's letter and riding before expanding again.
