"""What a class is, on one panel: how it plays, what it adds each level, what it carries, everything it can
learn, and what it would make of whoever is asking. The stones show it before anybody binds (astral_scene.py),
and the Sync book shows it for every stone found so far (sync_book.py).
"""
from classes import current_job
from crescendo import LOADOUTS
from elements import badge, draw_icon
from research import moves_for, researched_ids
from stats import CLASS_GROWTH, class_gains

LEFT, TOP, RIGHT, BOTTOM = 222, 124, 930, 476
SPLIT = 492
GOLD, CREAM, PALE, SKY, GREEN, ROSE = "#ffe37e", "#f2f4fb", "#c3dded", "#8bcbe5", "#9ad5a7", "#f0a08c"
# {class: (what it leans on, how it plays, what it carries)}
NOTES = {
    "Seer": ("Magic", "Blows and spells both go through armor. Sees a foe's next move coming, and can call it off.",
             "Wands and rods. A glass off-hand."),
    "Tidecaller": ("Magic", "Mends the whole party at once, washes off what ails them, and pushes foes down the turn order.",
                   "Rope and chain whips."),
    "Corsair": ("Strength", "Plain, heavy cutlass work. Marks a foe, then hits it harder than anybody else can.",
                "Cutlasses and sabers."),
    "Weaver": ("Magic", "Ties two foes together, so a spell on one hurts both. Snares them, and takes their voices.",
               "Shears."),
    "Sollers": ("Agility", "The quickest there is. Steals, poisons, slips out of sight, and finds a little more gold.",
                "Knives. A cosh off-hand."),
    "Riqizaurkeis": ("HP", "Takes in the harm done to the party, holds it, and gives it all back at once.",
                     "Grave wands."),
    "Saint": ("HP and Defense", "Keeps everybody standing. Heals, shields, lifts silence and darkness. Guard mends a little.",
              "Crooks and cudgels. A book off-hand."),
    "Ensifer": ("Strength", "Many cuts, and few of them miss. Turns blades aside, and builds to one long flurry.",
                "Two-handed swords."),
    "Warden": ("HP and Defense", "Stands in front. Draws the blows meant for others, softens them, and answers.",
               "Hammers and polearms."),
}
# What a move does, where its own words are too long for a line here.
SHORT = {
    "seer_mind_flare": "Twice Magic + 6, ignoring armor. 75%: Silence.",
    "tidecaller_spring_tide": "Party mends 8 + Magic for 3 turns, plus a 40% Ebb.",
    "weaver_black_thread": "Link two foes. The next spell on one echoes 40% to the other.",
    "weaver_closing_verse": "2.0x magic to both linked foes. No thread: 2.4x to one.",
    "reliquary_retribution": "Store half the party's harm for 3 phases, then release it.",
    "reliquary_twin_reliquary": "Once a battle: the next Retribution stores 75%.",
    "saint_mend": "Restore 18 HP + Magic + 8% of max to one ally. Cures Poison.",
    "saint_restoration": "Restore 39 HP + Magic + 15% of max to one ally.",
    "saint_benediction": "Heal party 14 + Magic + 8% of max, then a little each turn.",
    "warden_vigil": "Until your next turn, take allies' hits, 25% softer.",
}
STATS = (("HP", "max_hp"), ("MP", "max_mp"), ("STRENGTH", "strength"), ("DEFENSE", "defense"),
         ("MAGIC", "magic"), ("MAGIC DEF", "magic_defense"), ("AGILITY", "agility"), ("LUCK", "luck"))
WORDS = {stat: word if word in ("HP", "MP") else word.capitalize().replace(" def", " Defense") for word, stat in STATS}
WORDS["accuracy"] = "Accuracy"


def each_level(job):
    """What the class adds as its people level, in words."""
    rates = CLASS_GROWTH.get(job)
    if not rates:
        return "Nothing on top. Its strength is in what it can do."
    every = [f"+{rate // 10} {WORDS[stat]}" for stat, rate in rates.items() if rate >= 10]
    other = [WORDS[stat] for stat, rate in rates.items() if rate < 10]
    return ", ".join(every) + ("" if not other else f". Every other level, +1 {' and '.join(other)}") + "."


def would_be(member, job):
    """{stat: what it would be} for this person with that class, and nothing else changed."""
    level = member.get("level", 1)
    now, then = class_gains(current_job(member), 1, level), class_gains(job, 1, level)
    return {stat: member.get(stat, 0) - now.get(stat, 0) + then.get(stat, 0) for _, stat in STATS}


def panel(canvas, tag):
    canvas.create_rectangle(LEFT, TOP, RIGHT, BOTTOM, fill="#0f1838", outline="#63749b", width=2, tags=tag)


def draw(canvas, font, tag, job, member, icon):
    """The whole panel for one class. icon: its emblem."""
    text = lambda x, y, words, size, color=CREAM, bold=False, **more: canvas.create_text(
        x, y, text=words, fill=color, font=font(size, bold), tags=tag, **{"anchor": "nw", **more})
    panel(canvas, tag)
    canvas.create_line(SPLIT, TOP + 14, SPLIT, BOTTOM - 14, fill="#3a4a78", width=2, tags=tag)
    leans, plays, carries = NOTES[job]
    x, wide = LEFT + 14, SPLIT - LEFT - 24
    canvas.create_image(x + 16, TOP + 28, image=icon, tags=tag)
    text(x + 44, TOP + 8, job.upper(), 20, GOLD, True)
    text(x + 44, TOP + 33, f"Leans on {leans}", 13, SKY)
    text(x, TOP + 54, plays, 13, CREAM, width=wide)
    text(x, TOP + 130, "EACH LEVEL", 12, SKY)
    text(x, TOP + 145, each_level(job), 13, CREAM, width=wide)
    text(x, TOP + 194, "CARRIES", 12, SKY)
    text(x, TOP + 209, carries, 13, CREAM)
    now = {stat: member.get(stat, 0) for _, stat in STATS}
    then = would_be(member, job)
    who = member["name"].upper()
    text(x, TOP + 240, f"{who} NOW" if current_job(member) == job else f"{who} WITH THIS CLASS", 12, SKY)
    for i, (word, stat) in enumerate(STATS):
        left, y = x + 128 * (i // 4), TOP + 257 + 21 * (i % 4)
        change = then[stat] - now[stat]
        color = GREEN if change > 0 else ROSE if change < 0 else CREAM
        text(left, y, word, 12, PALE)
        text(left + 116, y, f"{then[stat]}" + (f" ({change:+d})" if change else ""), 12, color, anchor="ne")

    x = SPLIT + 14
    known = researched_ids(member)
    text(x, TOP + 9, "WHAT IT CAN LEARN", 12, SKY)
    text(RIGHT - 14, TOP + 9, "LEVEL   MP", 12, SKY, anchor="ne")
    for i, move in enumerate(moves_for(job)):
        y = TOP + 27 + 36 * i
        mark = badge(move, member)
        draw_icon(canvas, x + 8, y + 10, mark.icon, tag)
        text(x + 26, y, move.name, 15, GREEN if move.id in known else CREAM)
        text(RIGHT - 46, y, f"{move.level}", 14, PALE, anchor="ne")
        text(RIGHT - 14, y, f"{move.mp}", 14, PALE, anchor="ne")
        note, size = text(x + 26, y + 17, SHORT.get(move.id, move.description), 11, PALE), 11
        while size > 7 and canvas.bbox(note)[2] > canvas._value(RIGHT - 6):
            size -= 1                                        # without the game's own font, the one there is runs wider
            canvas.itemconfigure(note, font=font(size))
    text(x, BOTTOM - 24, "CRESCENDOS", 12, SKY)
    text(RIGHT - 14, BOTTOM - 25, " · ".join(move.name for move in LOADOUTS[job]), 13, GOLD, anchor="ne")
