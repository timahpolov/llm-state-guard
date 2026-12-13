import copy
import json
from pathlib import Path
 
 
class CanonError(ValueError):
    pass
 
 
def _get_character(state: dict, key: str | None, field: str) -> dict:
    if not key or key not in state["characters"]:
        raise CanonError(f"Unknown character in '{field}': {key}")
    return state["characters"][key]
 
 
def _get_item(state: dict, key: str | None) -> dict:
    if not key or key not in state["items"]:
        raise CanonError(f"Unknown item: {key}")
    return state["items"][key]
 
 
def load_world(path: str | Path) -> dict:
    raw = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    raw_locs = raw["locations"]
    if isinstance(raw_locs, list):
        locations = {loc: {"connected_to": []} for loc in raw_locs}
    else:
        locations = copy.deepcopy(raw_locs)
 
    characters = copy.deepcopy(raw["characters"])
    for char in characters.values():
        char.setdefault("known_facts", [])
 
    return {
        "step": raw.get("step", 0),
        "locations": locations,
        "characters": characters,
        "items": copy.deepcopy(raw["items"]),
        "relations": {
            tuple(sorted(entry["pair"])): entry["status"]
            for entry in raw.get("relations", [])
        },
        "history": copy.deepcopy(raw.get("history", [])),
    }
 
 
def apply_event(state: dict, event: dict) -> None:
    if not isinstance(event, dict):
        raise CanonError("Event must be an object")
 
    kind = event.get("type")
 
    if kind == "move":
        actor = _get_character(state, event.get("actor"), "actor")
        if actor["status"] != "alive":
            raise CanonError("Dead character cannot move")
        destination = event.get("to")
        if destination not in state["locations"]:
            raise CanonError(f"Unknown location: {destination}")
 
        current_loc = actor["location"]
        if current_loc == destination:
            raise CanonError(f"Character is already in '{destination}'")
 
        allowed_paths = state["locations"][current_loc].get("connected_to", [])
        if allowed_paths and destination not in allowed_paths:
            raise CanonError(f"No direct path from '{current_loc}' to '{destination}'")
 
        actor["location"] = destination
 
    elif kind == "pick_up_item":
        item = _get_item(state, event.get("item"))
        actor_id = event.get("actor")
        actor = _get_character(state, actor_id, "actor")
        if actor["status"] != "alive":
            raise CanonError("Dead character cannot pick up items")
        if item["owner"] is not None:
            raise CanonError(f"Item is already owned by '{item['owner']}'")
        if item.get("location") != actor["location"]:
            raise CanonError("Item is not in the character's current location")
        item["owner"] = actor_id
        item["location"] = None
 
    elif kind == "transfer_item":
        item = _get_item(state, event.get("item"))
        from_id = event.get("from_actor")
        to_id = event.get("to_actor")
        if from_id == to_id:
            raise CanonError("Cannot transfer item to the same character")
        giver = _get_character(state, from_id, "from_actor")
        receiver = _get_character(state, to_id, "to_actor")
        if giver["status"] != "alive" or receiver["status"] != "alive":
            raise CanonError("Dead character cannot transfer items")
        if giver["location"] != receiver["location"]:
            raise CanonError("Characters are in different locations")
        if item["owner"] is None:
            raise CanonError("Item has no owner; pick it up first")
        if item["owner"] != from_id:
            raise CanonError("Sender does not own the item")
        item["owner"] = to_id
        item["location"] = None
 
    elif kind == "share_fact":
        from_id = event.get("from_actor")
        to_id = event.get("to_actor")
        fact = event.get("fact")
        if not fact:
            raise CanonError("Fact cannot be empty")
        if from_id == to_id:
            raise CanonError("Cannot share a fact with oneself")
        speaker = _get_character(state, from_id, "from_actor")
        listener = _get_character(state, to_id, "to_actor")
        if speaker["status"] != "alive" or listener["status"] != "alive":
            raise CanonError("Dead character cannot share or learn facts")
        if speaker["location"] != listener["location"]:
            raise CanonError("Characters must be in the same location to share facts")
        if fact not in speaker.get("known_facts", []):
            raise CanonError(f"'{from_id}' does not know fact '{fact}'")
        if fact not in listener.setdefault("known_facts", []):
            listener["known_facts"].append(fact)
 
    elif kind == "kill":
        actor_id = event.get("actor")
        target_id = event.get("target")
        if actor_id == target_id:
            raise CanonError("Self-kill is not supported by 'kill'")
        actor = _get_character(state, actor_id, "actor")
        target = _get_character(state, target_id, "target")
        if actor["status"] != "alive" or target["status"] != "alive":
            raise CanonError("Both characters must be alive")
        if actor["location"] != target["location"]:
            raise CanonError("Characters are in different locations")
        target["status"] = "dead"
        pair = tuple(sorted([actor_id, target_id]))
        state["relations"][pair] = "hostile"
 
    else:
        raise CanonError(f"Unsupported event type: {kind}")
 
    state["step"] += 1
    state["history"].append({"step": state["step"], "event": copy.deepcopy(event)})
 
 
def apply_scene(state: dict, events: list[dict]) -> dict:
    draft = copy.deepcopy(state)
    for event in events:
        apply_event(draft, event)
    return draft
 