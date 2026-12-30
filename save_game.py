"""Four versioned JSON saves. Atomic replacement keeps the previous save on write failure."""
from copy import deepcopy
from datetime import datetime
import json
import math
import os
from pathlib import Path
import tempfile
from crescendo import MAX_CHARGE, choices_for
from classes import JOBS
from cave_story import SIGNS
from stats import PARTY_NAMES
from depths import DEN_CHESTS
from old_city import CHEST_IDS as FIELD_CHEST_IDS
from lower_workings import PAGES, RUBBINGS, STAGES
import tomb_map
import city_map
import drovers_map
import mill_road_map
import tabulae
import river_key
import roost
import glasshouse_map
import lake_map
import lamp_road_map
import headwaters_map
import hushwood
import ore_seams
import townsfolk
import waterway_map
from brothers import OTHER

VERSION = 1
FIELDS = ('x','y','direction','hp','potions','gold','level','xp','party','supplies',
          'analects','materials','materials_sold','gear_inventory','temur_story',
          'in_chamber','boss_cleared','astral_sync','chest_open','outdoors',
          'grass_intro_seen','merren_hint_seen')
BOOL_FIELDS = ('in_chamber','boss_cleared','astral_sync','chest_open','outdoors','grass_intro_seen','merren_hint_seen')
MAP_FIELDS = ('supplies','analects','materials','materials_sold','gear_inventory')
DEPTHS_CHEST_IDS = frozenset(key for key, _ in DEN_CHESTS.values())

# Scenes that have played and things decided, each absent until it happens (thorn_song.py, letter.py,
# windehus_town.py, towpath.py and Merren's talk set them).
STORY_FLAGS = ('well_told', 'rando_met', 'rando_page', 'merren_stranger', 'ridge_letter', 'ridge_oil_sent',
               'freight_tag', 'thorns_answered', 'red_chip_kept', 'glade_truth', 'lamp_recut',
               'gate_key', 'town_gate_open', 'culvert_gate_open', 'brothers_asked', 'merren_haggled',
               'shabti', 'river_key', 'river_door_open', 'chapel_stair_open', 'keepers_verse',
               'pallbearer_defeated', 'colossus_defeated', 'fenn_met', 'fenn_bronze',
               'stone_warning', 'rider_seen', 'rider_home', 'emeric_met',
               'odras_flute', 'thorn_open', 'headwaters_seen')

class SaveError(ValueError):
    pass

def slot_path(directory, slot):
    if type(slot) is not int or slot not in range(1,5):
        raise SaveError('Choose a slot from 1 to 4.')
    return Path(directory) / f'slot_{slot}.json'

def capture(app):
    state = {key:deepcopy(getattr(app,key)) for key in FIELDS}
    state['field_leader'] = getattr(app, 'field_leader', 'Retri')
    state['route_map'] = getattr(app, 'route_map', False)
    state['cordon_open'] = getattr(app, 'cordon_open', False)
    state['bazaar_bought'] = sorted(app.bazaar_bought)
    state['encounter_steps'] = app.encounters.steps_left
    state['cave_story'] = deepcopy(app.cave_story)
    state['key_items'] = deepcopy(getattr(app, 'key_items', {}))
    # The Old Waterway has shrines of its own, so a journey can be kept down there.
    town = getattr(app, 'windehus', None)
    if getattr(app, 'in_town', False) and town is not None and town.deep.inside:
        state['below'] = 'waterway'
    # And so does the landing on the towpath, upriver.
    if getattr(app, 'in_town', False) and town is not None and getattr(town, 'east', None) is not None and town.east.inside:
        state['below'] = 'towpath'
    # And the keepers' tomb above it.
    if getattr(app, 'in_town', False) and town is not None and getattr(town, 'tomb', None) is not None and town.tomb.inside:
        state['below'] = 'tomb'
    # And the Hushwood, past the towpath's end.
    if getattr(app, 'in_town', False) and town is not None and getattr(town, 'hushwood', None) is not None and town.hushwood.inside:
        state['below'] = 'hushwood'
    # And the climb past it, to the Headwaters.
    if getattr(app, 'in_town', False) and town is not None and getattr(town, 'headwaters', None) is not None and town.headwaters.inside:
        state['below'] = 'headwaters'
    # And the Glasshouse, at the top of it.
    if getattr(app, 'in_town', False) and town is not None and getattr(town, 'glasshouse', None) is not None and town.glasshouse.inside:
        state['below'] = 'glasshouse'
    # And the lamp road, past it.
    if getattr(app, 'in_town', False) and town is not None and getattr(town, 'lamp_road', None) is not None and town.lamp_road.inside:
        state['below'] = 'lamp_road'
    if getattr(app, 'in_town', False) and town is not None and getattr(town, 'lake', None) is not None and town.lake.inside:
        state['below'] = 'lake'
    # And the sunken city, under the tomb.
    if getattr(app, 'in_town', False) and town is not None and getattr(town, 'city', None) is not None and town.city.inside:
        state['below'] = 'city'
    # And the Drovers' Road, out west.
    if getattr(app, 'in_town', False) and town is not None and getattr(town, 'drovers', None) is not None and town.drovers.inside:
        state['below'] = 'drovers'
    # And the Mill Road, between the fields and the town.
    if getattr(app, 'in_town', False) and town is not None and getattr(town, 'road', None) is not None and town.road.inside:
        state['below'] = 'mill_road'
    return state

def validate(state):
    if not isinstance(state,dict) or any(key not in state for key in (*FIELDS,'bazaar_bought','encounter_steps')):
        raise SaveError('Incomplete save data.')
    def count(value): return type(value) is int and 0 <= value <= 1000000000
    for key in ('hp','potions','gold','level','xp','encounter_steps'):
        if not count(state[key]): raise SaveError('Invalid journey statistics.')
    if state['level'] < 1: raise SaveError('Invalid level.')
    for key in BOOL_FIELDS:
        if type(state[key]) is not bool: raise SaveError('Invalid world progress.')
    if (any(type(state.get(key, False)) is not bool for key in ('route_map', 'cordon_open'))
            or state.get('cordon_open', False) and not state.get('route_map', False)):
        raise SaveError('Invalid cordon progress.')
    for key in ('x','y'):
        if type(state[key]) not in (int,float) or not math.isfinite(state[key]) or not 0 <= state[key] < 10000:
            raise SaveError('Invalid save position.')
    if 'below' in state and (state['below'] not in ('waterway', 'towpath', 'tomb', 'hushwood', 'headwaters', 'glasshouse', 'lamp_road', 'lake', 'city', 'drovers', 'mill_road') or not state['outdoors']):
        raise SaveError('Invalid save position.')
    if state['direction'] not in ('up','down','left','right') or state['temur_story'] not in ('waiting','joined','declined','searching'):
        raise SaveError('Invalid journey state.')
    for key in MAP_FIELDS:
        if not isinstance(state[key],dict) or any(not isinstance(k,str) or not count(v) for k,v in state[key].items()):
            raise SaveError('Invalid inventory.')
    if not isinstance(state['bazaar_bought'],list) or any(not isinstance(x,str) for x in state['bazaar_bought']):
        raise SaveError('Invalid bazaar progress.')
    keys = state.get('key_items', {})
    if not isinstance(keys, dict) or any(not isinstance(k, str) or not count(v) for k, v in keys.items()):
        raise SaveError('Invalid key items.')
    party=state['party']
    if not isinstance(party,list) or not 1 <= len(party) <= 4:
        raise SaveError('Invalid party.')
    names=[]
    # Whichever of Rando and Larvel has gone back to the inn is held to the same rules as the party.
    home = state['cave_story'].get('brother_home') if isinstance(state.get('cave_story'), dict) else None
    for person in (*party, *(() if home is None else (home,))):
        if not isinstance(person,dict) or person.get('name') not in PARTY_NAMES:
            raise SaveError('Invalid party member.')
        names.append(person['name'])
        for key in ('hp','mp','max_hp','max_mp','strength','defense','magic','magic_defense','agility','luck','evasion','accuracy','level','xp','rp'):
            if not count(person.get(key)): raise SaveError('Invalid party statistics.')
        if person['max_hp'] < 1 or person['level'] < 1: raise SaveError('Invalid member level or HP.')
        if person.get('job') not in (None, 'Unbound', 'Cutpurse', 'Saint Warrior', 'Black Reliquary', *JOBS):
            raise SaveError('Invalid class.')
        if not isinstance(person.get('equipment'),dict) or any(not isinstance(k,str) or v is not None and not isinstance(v,str) for k,v in person['equipment'].items()):
            raise SaveError('Invalid equipment.')
        for key in ('researched','observations'):
            if not isinstance(person.get(key),list) or any(not isinstance(x,str) for x in person[key]):
                raise SaveError('Invalid research.')
        ailments=person.get('ailments',{})
        if not isinstance(ailments,dict) or any(key not in ('poison','darkness','silence') or type(value) is not int or value!=-1 for key,value in ailments.items()):
            raise SaveError('Invalid persistent ailments.')
        if 'active' in person and type(person['active']) is not bool: raise SaveError('Invalid party formation.')
        if 'crescendo_charge' in person and (not count(person['crescendo_charge']) or person['crescendo_charge'] > MAX_CHARGE):
            raise SaveError('Invalid Crescendo meter.')
        # Class Crescendo counter (movesets.md). Older saves have none and read as 0.
        if 'crescendo_progress' in person and not count(person['crescendo_progress']):
            raise SaveError('Invalid Crescendo progress.')
        if 'crescendo_choice' in person and person['crescendo_choice'] not in tuple(move.id for move in choices_for(person)):
            raise SaveError('Invalid equipped Crescendo.')
    if home is not None and (home['name'] not in OTHER or OTHER[home['name']] not in names):
        raise SaveError('Invalid party member.')
    if set(OTHER) <= set(names) and home is None: raise SaveError('Invalid party.')
    if names[0]!='Retri' or len(set(names))!=len(names): raise SaveError('Invalid party order.')
    if state.get('field_leader', 'Retri') not in names: raise SaveError('Invalid field leader.')
    if 'cave_story' in state:
        story=state['cave_story']
        if not isinstance(story,dict) or type(story.get('entrance_collapsed')) is not bool or type(story.get('miner_warned')) is not bool:
            raise SaveError('Invalid cave story progress.')
        discoveries = (*SIGNS, 'corrupted_seal')
        if not isinstance(story.get('inspected'), list) or any(name not in discoveries for name in story['inspected']):
            raise SaveError('Invalid mining discoveries.')
        if type(story.get('mill_reunion', False)) is not bool:
            raise SaveError('Invalid mill reunion progress.')
        if type(story.get('trail_search', False)) is not bool:
            raise SaveError('Invalid trail search progress.')
        if any(type(story.get(flag, False)) is not bool for flag in ('call_stone_lead', 'east_trail_open', 'towpath_cut_marker', 'towpath_dregs_fled')):
            raise SaveError('Invalid upriver progress.')
        if any(type(story.get(flag, False)) is not bool for flag in STORY_FLAGS):
            raise SaveError('Invalid story progress.')
        if not ore_seams.valid_progress(story.get('dug_seams', [])) or not townsfolk.valid_gifts(story.get('rando_gifts', [])):
            raise SaveError('Invalid story progress.')
        flags = ('den_unsealed', 'den_cleared', 'black_stone_attuned', 'black_stone_claimed', 'white_stone_seen')
        if any(type(story.get(flag, False)) is not bool for flag in flags):
            raise SaveError('Invalid den progress.')
        chests = story.get('depths_chests', [])
        if not isinstance(chests, list) or any(not isinstance(chest, str) or chest not in DEPTHS_CHEST_IDS for chest in chests):
            raise SaveError('Invalid Depths treasure progress.')
        chests = story.get('field_chests', [])
        if not isinstance(chests, list) or any(not isinstance(chest, str) or chest not in FIELD_CHEST_IDS for chest in chests):
            raise SaveError('Invalid old city treasure progress.')
        if 'tomb' in story and not tomb_map.valid_progress(story['tomb']):
            raise SaveError('Invalid tomb progress.')
        if 'city' in story and not city_map.valid_progress(story['city']) or not river_key.valid(story):
            raise SaveError('Invalid sunken city progress.')
        if 'hushwood' in story and not hushwood.valid_progress(story['hushwood']):
            raise SaveError('Invalid Hushwood progress.')
        if 'headwaters' in story and not headwaters_map.valid_progress(story['headwaters']):
            raise SaveError('Invalid Headwaters progress.')
        if 'glasshouse' in story and not glasshouse_map.valid_progress(story['glasshouse']):
            raise SaveError('Invalid Glasshouse progress.')
        if 'lake' in story and not lake_map.valid_progress(story['lake']):
            raise SaveError('This save has invalid story progress.')
        if 'lamp_road' in story and not lamp_road_map.valid_progress(story['lamp_road']):
            raise SaveError('Invalid lamp road progress.')
        if 'roost' in story and not roost.valid_progress(story['roost']):
            raise SaveError('Invalid Roost progress.')
        if 'drovers' in story and not drovers_map.valid_progress(story['drovers']):
            raise SaveError("Invalid Drovers' Road progress.")
        if 'mill_road' in story and not mill_road_map.valid_progress(story['mill_road']):
            raise SaveError('Invalid Mill Road progress.')
        if 'tabulae' in story and not tabulae.valid_progress(story['tabulae']):
            raise SaveError('Invalid Tabulae.')
        if 'waterway' in story and not waterway_map.valid_progress(story['waterway']):
            raise SaveError('Invalid Old Waterway progress.')
        workings = story.get('workings')
        if workings is not None:
            if (not isinstance(workings, dict) or workings.get('stage') not in STAGES
                    or any(type(workings.get(flag)) is not bool for flag in ('knocker', 'cache'))
                    or any(type(workings.get(flag, False)) is not bool for flag in ('charcoal', 'cinder_coats'))):
                raise SaveError('Invalid Old Workings progress.')
            for key, known in (('pages', PAGES), ('rubbings', RUBBINGS)):
                found = workings.get(key)
                if not isinstance(found, list) or any(item not in known for item in found) or len(set(found)) != len(found):
                    raise SaveError('Invalid Old Workings progress.')
        if (((story.get('black_stone_attuned') or story.get('black_stone_claimed')) and not story.get('den_cleared')) or
                (story.get('den_cleared') and not story.get('den_unsealed'))):
            raise SaveError('Inconsistent den progress.')
    return state

def read_slot(directory,slot):
    path=slot_path(directory,slot)
    try:
        if path.stat().st_size > 2_000_000: raise SaveError('Save is too large.')
        data=json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(data,dict) or data.get('version') != VERSION:
            raise SaveError('Unsupported save version.')
        validate(data.get('state'))
        if not isinstance(data.get('saved_at'),str): raise SaveError('Invalid save date.')
        return data
    except FileNotFoundError:
        return None
    except (OSError,ValueError,TypeError,RecursionError) as exc:
        raise SaveError('This save could not be read. Your other slots are unaffected.') from exc

def write_slot(directory,slot,state):
    validate(state)
    path=slot_path(directory,slot);path.parent.mkdir(parents=True,exist_ok=True)
    data={'version':VERSION,'saved_at':datetime.now().astimezone().isoformat(timespec='seconds'),'state':state}
    temp=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,prefix='.saving-',suffix='.tmp',delete=False) as f:
            temp=Path(f.name)
            json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
            f.flush();os.fsync(f.fileno())
        os.replace(temp,path)
    finally:
        if temp is not None and temp.exists(): temp.unlink()
    return data
