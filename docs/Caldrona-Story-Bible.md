# Caldrona — Narrative & Design Handoff
December 27, 2026 | Working creative direction, not an implementation mandate

## Instructions for Codex
Use this document as a compact context reference. Inspect the existing project before changing anything. Preserve existing systems/assets and verify names against source. Items marked PROPOSED are not final canon. Work in small, reviewable tasks; start with the Sunrest expansion and narrative foreshadowing, not a rewrite or all seven arcs. Do not generate all future content or change unrelated files.

## Core direction
Original retro JRPG. Story progression, not collecting every stone, completes the game. Optional discoveries reward exploration and replayability. Retri is an ordinary lamplighter who repeatedly chooses to help others; Temur is a trainee inscriptionist seeking truth. The thematic conflict is progress versus balance; power is valuable when used for the greater good. "The stone grants the power. The traveler gives it purpose" (draft saying). The Journey is the cultural rite of seeking attunement.

## Existing opening and systems (user-described; verify in code)
- Retri is delivering bearings to Windahus. Keep the action-first cave opening, not a lengthy hometown prologue.
- Temur investigates ancient inscriptions, falls through the ceiling into Shalehorn's chamber, and is rescued from rubble.
- Shalehorn boss; blue Ondastera stone unlocks three class choices (Seer, Cutpurse, Saint per earlier design). Attunement broadly permanent; a red-mounted NPC can reset to unattuned for 100 currency units per character level (verify actual implementation).
- Each stone offers three class options; eventual target 30–40 classes. Some stone discoveries are optional; do not require all stones for story completion.
- Secret spider encounter currently near black Noctacoro stone. PROPOSED: relocate black stone later; preserve spider room with immediate optional gear/accessory plus mysterious item or inscription leading to a later optional quest.
- Level-20 Ember Drake optional cave encounter frees captives and permits recruitment of one of two brothers, mutually exclusive, according to party needs. Keep as signposted return encounter; foreshadow both twins and explain their roles.
- Short Sunrest Grasslands route (roughly 50 tiles per user) currently has weak mobs and little to do. White stone currently in Old Waterway, only about 20 minutes after blue. Improve spacing through meaningful gameplay.
- Fleece/Woolbeak (mount) quest: remove it from the mandatory main-story route; retain its existing content as an optional side quest with an appropriate optional reward. Players must be able to reach Windahus and progress the main story without completing it. Verify its present quest flags and dependencies before decoupling; preserve any existing mount functionality. This is a user-confirmed design direction.
- Windahus water crisis, Temur's father, Old Waterway, pursuit, Temur acquires song to open thorn-blocked route; preserve existing sequence where implemented.
- Cael is arrogant aristocratic rival (House Triposoni); do not turn him into the kindly introductory knight. Older prototype featured knight tournament loss; not required for revised opening.

## Immediate development priority: Sunrest
Graybox a longer main route (rough estimate 150–200 traversable tiles, not a quota); distinct meadow, wild grassland and Windahus outskirts, branches and landmarks. Target 15–25 minutes of main path plus optional exploration; tune after playtesting. Combat should test new blue classes: Woolbeaks calling allies, predators pressuring wounded targets, armored creatures encouraging magic, fast enemies rewarding defense/turn order; not merely HP inflation.
PROPOSED landmark: stranded trader refuses dangerous road because a stone-fragment beacon has failed. Retri restores it, making road safer and allowing trader to sell gear or offer discount in Windahus. Mineral repels some creatures even in daylight. Do not add night cycle solely to justify beacon. Optional encounters: abandoned caravan/tracks, roaming territorial beast, collapsed watchtower/inscription. Retri–Temur conversation on the road; first hints of hometown and duties.
Keep white stone in Old Waterway if expanded travel/encounters give the player enough experience to appreciate blue classes first. Don't gate story behind optional secrets.

## Stone / spirit mythology (proposed direction)
One mineral family, no separate resource. Rare intact stones awaken classes; ordinary fragments power infrastructure. Ancient inscriptions form covenants allowing humans and guardian spirits to coexist, not cages. Guardians regulate natural systems. Removing/corrupting a covenant can destabilize a guardian. Each region's stone shapes practical life, culture, spirituality; citizens need not all be attuned and cultures trade/migrate. 
- Blue Ondastera: flow, harmony, water/circulation; excess harmony becomes control. Windahus: irrigation, mills, food storage, healing/energy flow, songs, patience/adaptability. Temur's song can echo old spirit traditions.
- White (name TBD): vitality, renewal, preservation/restoration; excess becomes stagnation/refusal of loss.
- Black Noctacoro (spelling verify): decay, transformation, endings; excess becomes destruction. Not inherently evil.
- Red Granina: warmth/energy, willpower, courage, ambition/desire; excess becomes domination. Tempting, not inherently evil.
Guardians can die, but the underlying natural force remains. The stone's power becomes unregulated until its covenant is renewed.
Shalehorn is first warning, not necessarily the principal blue guardian. Ondastera's major guardian proposed as an ancient magnificent water spirit/whale; final design open.

## Factions & cast (proposed)
- Empire: capital Caldrona thrives through progress; not uniformly evil. The public can admire its prosperity while remote regions suffer.
- Crownwardens: recognizable elite imperial order. Directly answer to throne (proposed); Concordance has special jurisdiction over inscriptions/spirits, so honorable knights may unwittingly enforce its agenda.
- Concordance: respected scholars, inscriptionists, engineers/officials. Public aim is safe stone-powered progress, replacing unpredictable guardians with human innovation. Secretly alters covenants and draws power from spirits. Believes humanity should no longer rely on spirits; not a monolithic evil Empire.
- First post-Windahus Crownwarden encounter: genuinely helpful, impressive guest fighter, aids party and provides supplies/directions. A Concordance inscriptionist dismisses Temur's evidence. Player admires Empire but notices inconsistency. Don't make this Cael by default.
- Existing Granina underground gang: independent recurring low-tier, humorous antagonists; not masterminds.
- Keepers (working label): favor coexistence. Third faction (working concept): believes attunement is first stage toward becoming a spirit; seed lightly, sequel potential.
- Main villain: The Architect (working title), founder of Concordance and celebrated brilliant inscriptionist whose innovations genuinely saved lives. Temur may admire his work. He believes humanity can rewrite natural covenants and ultimately replace independent guardians with a single human consciousness. Political authority may be a means, not necessarily the goal. Potential earlier personal loss parallels Retri; not yet canon.
- Varrick (working name): Crownwarden rival, prioritizes obedience, eventually faces oath/conscience choice. 
- Seraphine, Hollow Saint (working): white-stone physician preserving life beyond natural limits; apparently miraculous sanctuary conceals people/creatures trapped between life and death.
- Malrec, Apostate (working): former apprentice; independent rival seeking to become a spirit, potentially uneasy temporary alliance. Distinguish his personal ascension from Architect's goal of centralizing nature.
- Antagonists disagree, betray or revise loyalties; do not reduce them to disposable bosses.

## Seven narrative arcs (working outline)
1. Awakening: delivery, cave, Shalehorn, rescue Temur, first attunement. Show suspicious damaged inscription and leave an unresolved clue. Keep action-first; hometown foreshadowed by family note, inherited tool, optional gift from Windahus, brief conversation or short triggered memory.
2. Fractured Balance: expanded Sunrest, Windahus water crisis, father, Old Waterway, white stone if pacing supports it, Temur song/thorns. Establish daily benefits of guardian spirits; legend of Ondastera's whale. Encounter helpful imperial Crownwarden afterward.
3. Fall of Home (~25–30%): Retri returns to destroyed hometown; family dead. Approach with familiar landmarks, silence, extinguished lamps. Official explanation: natural disturbance damaged seal and guardian ran amok. Concordance secretly attempted extraction and lost control (preferred genuine accident, subsequent cover-up). Imperial relief is real; propagandists blame spirits. Temur recognizes familiar altered inscription, survivor remembers researchers. Keep cause uncertain until later. Retri struggles with revenge; Temur seeks truth.
4. Greater World: other distinct stone-shaped cultures, companions and optional discoveries. Learn competing philosophies and benefits/limits of spirits. Question initial beliefs, discover hints of the third faction.
5. Imperial Capital: reach Caldrona, see genuinely flourishing society, discover darker price. Concordance's experiment kills blue whale guardian; circulation falters. Machinery restores water to capital but fails wider cycle. Expose the conspiracy gradually; don't reveal everything early.
6. Reckoning (rebirth around 80%): exposed riverbeds reveal lost ruins and a route to First Spring, the birthplace of guardian. Decipher inscriptions, traverse partly drained sanctuary, find small dormant spirit. Restore broken covenants, protect it; optional temporary party companion with water puzzles/support skills. At First Spring it assumes guardian role, transforms and renews flow. Original whale stays dead. Previously visited areas visibly recover. Retri once lost family to corrupted spirit; now saves other families by nurturing a spirit.
7. Final Journey: Architect refuses lesson of renewal; ancient mechanism beneath Caldrona threatens multiple covenants. Final dungeon beneath capital. Boss phases proposed: Architect (human, rewrites combat conditions); Ascendant (multiple stone principles); Unwritten (incomplete guardian, broken inscriptions/constellations/architecture). Retri refuses to claim central power, restores balance. Epilogue: survivors/settlers rebuild hometown, Temur restores inscription, Retri lights first lamp on rebuilt road. Ordinary heroism, full-circle ending. Keep room for sequel without making main story unresolved.

## Implementation order
1. Audit current maps, encounter tables, quest flags, progression/attunement and sequence. Produce concise gap list.
2. Expand Sunrest with one landmark/quest and tactical enemies; decouple the fleece/Woolbeak quest from mandatory progression; playtest traversal and class pacing.
3. Strengthen cave clue, hometown foreshadowing and optional spider reward; relocate black stone only with explicit approval/design finalized.
4. Complete existing Windahus/Temur arc, then prototype imperial encounter.
5. Build subsequent arcs one at a time; preserve coherent state transitions and regression tests.
Do not invent existing source filenames, class behavior, NPC status, or finalized canon. Names, distances, arc durations, mechanics and later plot details are proposals to validate with Caleb.
