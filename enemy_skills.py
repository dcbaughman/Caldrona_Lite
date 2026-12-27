"""Enemy signature skills, alternating with basic attacks and using finite MP."""
from dataclasses import dataclass


@dataclass(frozen=True)
class EnemySkill:
    name: str
    animation: str
    status: str | None = None
    chance: float = 0
    mp: int = 2
    magic: bool = False
    rank: int = 4
    palette: str = ""
    element: str = ""
    harm: bool = True            # False for a move that lands no blow (webs, summons, wind-ups)


SKILLS = {
    "Ivory Spider": (EnemySkill("Venom Bite", "sollers_venom_edge", "poison", .65),),
    "Echo Bat": (EnemySkill("Echo Screech", "seer_mind_flare", magic=True, element="wind"),),
    "Rock Crawler": (EnemySkill("Dust Ram", "unbound_quarry_echo", element="earth"),),
    "Cinder Hornet": (EnemySkill("Ember Sting", "sollers_venom_edge", "poison", .30, element="fire"),),
    "Ashmane Wolf": (EnemySkill("Raking Lunge", "unbound_hard_edge", rank=3),),
    "Torshield Ram": (EnemySkill("Stone-Crown Charge", "unbound_quarry_echo", rank=5, element="earth"),),
    "Hollow Weaver": (EnemySkill("Silk Snare", "seer_mist_ray", "webbed", .45),),
    "Emberwraith": (EnemySkill("Broodfire", "unbound_ember_arc", magic=True, palette="ember", element="fire"),),
    "Silk Sarcophagus": (EnemySkill("Spiral Seal", "seer_farseal", "webbed", .30, magic=True, element="dark"),),
    "Brood Stalker": (EnemySkill("Blackfang", "sollers_venom_edge", "poison", .55, element="dark"),),
    "Drain Toad": (EnemySkill("Foul Spit", "sollers_venom_edge", "poison", .45),),
    "Bilge Rat": (EnemySkill("Gnaw", "sollers_venom_edge", rank=3),),
    "Murkling": (EnemySkill("Bad Water", "seer_mist_ray", "poison", .35, magic=True, element="water"),),
    "Dreg Lookout": (EnemySkill("Fistful of Grit", "sollers_smoke_spark", "darkness", .55, element="earth"),),
    "Dreg Bruiser": (EnemySkill("Barrel Toss", "unbound_quarry_echo", rank=5),),
    "Vetch": (EnemySkill("Four-Gold Water", "seer_mist_ray", "poison", .60, magic=True, element="water"),
              EnemySkill("Boat Hook", "unbound_hard_edge")),
    "Den Mother": (
        EnemySkill("Venom Fang", "sollers_venom_edge", "poison", .70),
        EnemySkill("Rime Howl", "seer_mist_ray", "frozen", .60, magic=True, element="ice"),
    ),
    "Cinder Scarab": (
        EnemySkill("Solar Carapace", "unbound_ember_arc", magic=True, palette="ember", element="fire"),
        EnemySkill("Rending Horn", "unbound_hard_edge", rank=3, element="earth"),
    ),
    "Votive": (
        EnemySkill("Buried Flame", "unbound_ember_arc", "darkness", .35, magic=True, palette="ember", element="fire"),
        EnemySkill("Wick Lash", "seer_mist_ray", "silence", .35, magic=True, element="light"),
    ),
    "Gravehand": (
        EnemySkill("Knuckle Crush", "unbound_quarry_echo", rank=5, element="earth"),
        EnemySkill("Seal Grip", "seer_farseal", "webbed", .45, magic=True, element="dark"),
    ),
    "Sepulcher Hound": (
        EnemySkill("Tomb Fang", "sollers_venom_edge", "darkness", .45),
        EnemySkill("Gilded Pounce", "unbound_hard_edge", rank=3, element="earth"),
    ),
    "Chime Wraith": (
        EnemySkill("Sunken Toll", "seer_farseal", "silence", .45, magic=True, element="water"),
        EnemySkill("Cold Echo", "seer_mist_ray", magic=True, element="light"),
    ),
    "Kiln-Drowned": (
        EnemySkill("Amphora Slam", "unbound_quarry_echo", rank=5, element="earth"),
        EnemySkill("Silt Surge", "sollers_smoke_spark", "darkness", .45, element="water"),
    ),
    "Sluice Eel": (
        EnemySkill("Quay Lash", "sollers_venom_edge", "poison", .45, element="water"),
        EnemySkill("Lamp Lure", "seer_mist_ray", "darkness", .40, magic=True, element="water"),
    ),
    "Watch-Husk": (
        EnemySkill("Boat-Hook Thrust", "unbound_hard_edge", rank=4),
        EnemySkill("Undertow Sweep", "seer_mist_ray", magic=True, element="water"),
    ),
}
