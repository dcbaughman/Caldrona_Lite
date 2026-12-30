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
    fx: str = ""                 # Optional bespoke cue ID in enemy_skill_fx.ENEMY_SKILL_CUES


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
    "Briar Shrike": (EnemySkill("Thorn Skew", "sollers_venom_edge", "poison", .45),),
    "Crag Lynx": (EnemySkill("Cutting Wind", "seer_gale", magic=True, element="wind"),
                  EnemySkill("Raking Lunge", "unbound_hard_edge", rank=3)),
    "Marker Golem": (EnemySkill("Rockfall Charge", "unbound_quarry_echo", rank=5, element="earth"),),
    "Burr Crow": (EnemySkill("Burr Dive", "sollers_venom_edge", "poison", .40),),
    "Winnowing Owl": (EnemySkill("Chaff in the Eyes", "sollers_smoke_spark", "darkness", .40, rank=3),
                      EnemySkill("Winnow Lash", "sollers_venom_edge", "poison", .45)),
    **dict.fromkeys(("Ditch Badger", "Scarecrow Stalk", "Harrow"), (EnemySkill("Run Down", "unbound_hard_edge", rank=3),)),
    **dict.fromkeys(("Bracken Boar", "Hay-Golem"), (EnemySkill("Charge", "unbound_quarry_echo", rank=5, element="earth"),)),
    **dict.fromkeys(("Dreg Rustler", "Burr", "Tick"),
                    (EnemySkill("Trip Rope", "unbound_quick_cut", rank=3, fx="trip_rope"),
                     EnemySkill("Handful of Peat", "sollers_smoke_spark", "darkness", .50, element="earth"))),
    "Cinder Scarab": (
        EnemySkill("Solar Carapace", "unbound_ember_arc", magic=True, palette="ember", element="fire", fx="solar_carapace"),
        EnemySkill("Rending Horn", "unbound_hard_edge", rank=3, element="earth", fx="rending_horn"),
    ),
    "Votive": (
        EnemySkill("Buried Flame", "unbound_ember_arc", "darkness", .35, magic=True, palette="ember", element="fire", fx="buried_flame"),
        EnemySkill("Wick Lash", "seer_mist_ray", "silence", .35, magic=True, element="light", fx="wick_lash"),
    ),
    "Gravehand": (
        EnemySkill("Knuckle Crush", "unbound_quarry_echo", rank=5, element="earth", fx="knuckle_crush"),
        EnemySkill("Seal Grip", "seer_farseal", "webbed", .45, magic=True, element="dark", fx="seal_grip"),
    ),
    "Sepulcher Hound": (
        EnemySkill("Tomb Fang", "sollers_venom_edge", "darkness", .45, fx="tomb_fang"),
        EnemySkill("Gilded Pounce", "unbound_hard_edge", rank=3, element="earth", fx="gilded_pounce"),
    ),
    "Chime Wraith": (
        EnemySkill("Sunken Toll", "seer_farseal", "silence", .45, magic=True, element="water", fx="sunken_toll"),
        EnemySkill("Cold Echo", "seer_mist_ray", magic=True, element="light", fx="cold_echo"),
    ),
    "Kiln-Drowned": (
        EnemySkill("Amphora Slam", "unbound_quarry_echo", rank=5, element="earth", fx="amphora_slam"),
        EnemySkill("Silt Surge", "sollers_smoke_spark", "darkness", .45, element="water", fx="silt_surge"),
    ),
    "Sluice Eel": (
        EnemySkill("Quay Lash", "sollers_venom_edge", "poison", .45, element="water", fx="quay_lash"),
        EnemySkill("Lamp Lure", "seer_mist_ray", "darkness", .40, magic=True, element="water", fx="lamp_lure"),
    ),
    "Watch-Husk": (
        EnemySkill("Boat-Hook Thrust", "unbound_hard_edge", rank=4, fx="boat_hook_thrust"),
        EnemySkill("Undertow Sweep", "seer_mist_ray", magic=True, element="water", fx="undertow_sweep"),
    ),
    "Blind Mason": (
        EnemySkill("True Up", "unbound_quarry_echo", rank=5, element="earth", fx="true_up"),
        EnemySkill("Stone Dust", "sollers_smoke_spark", "darkness", .50, element="earth", fx="stone_dust"),
    ),
    "Unlit Bearer": (
        EnemySkill("Cold Lamp", "unbound_ember_arc", "darkness", .40, magic=True, element="dark", fx="cold_lamp"),
        EnemySkill("Crook", "unbound_hard_edge", rank=4, fx="crook"),
    ),
    "Hushed Chorister": (
        EnemySkill("Hush", "seer_farseal", "silence", .50, magic=True, element="water", fx="hush"),
        EnemySkill("The River's Part", "seer_mist_ray", magic=True, element="water", fx="rivers_part"),
    ),
    "Spate Hound": (
        EnemySkill("Break Over", "seer_mist_ray", element="water", rank=4, fx="break_over"),
        EnemySkill("Snowmelt", "seer_mist_ray", "frozen", .30, magic=True, element="ice", fx="snowmelt"),
    ),
}
