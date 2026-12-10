"""Build transport-independent catalogues without assuming GPS freshness."""

import math

from .const import MAX_TARGETS, PROTOCOL_VERSION, SLOTS


def display_name(state, entity_id):
    """Keep names suitable for a single display row."""
    name = state.attributes.get("friendly_name", entity_id) if state else entity_id
    return " ".join(str(name).split())[:64]


def target(entity_id, states):
    """An assigned tracker does not imply usable or recent coordinates."""
    state = states.get(entity_id)
    item = {"id": entity_id, "name": display_name(state, entity_id), "located": False}
    if not state or state.state in ("unknown", "unavailable"):
        return item
    lat, lon = (state.attributes.get(key) for key in ("latitude", "longitude"))
    if (isinstance(lat, bool) or isinstance(lon, bool)
        or not isinstance(lat, (float, int)) or not isinstance(lon, (float, int))
        or not math.isfinite(lat) or not math.isfinite(lon)
        or not -90 <= lat <= 90 or not -180 <= lon <= 180):
        return item
    item.update(located=True, latitude=lat, longitude=lon)
    accuracy = state.attributes.get("gps_accuracy")
    if isinstance(accuracy, (int, float)) and not isinstance(accuracy, bool) and math.isfinite(accuracy) and accuracy >= 0:
        item["accuracy"] = accuracy
    # last_updated can change for battery/name updates. Never call it GPS time.
    item["position_time"] = None
    return item


def build_catalog(states, options):
    """Include tracked persons and the five independent, optional slots."""
    people = sorted(
        (eid for eid, state in states.items()
         if eid.startswith("person.") and state.attributes.get("device_trackers")),
        key=lambda eid: (display_name(states[eid], eid).casefold(), eid),
    )
    extras = list(dict.fromkeys(options.get(key) for key in SLOTS if options.get(key)))
    ids = list(dict.fromkeys(people + extras))
    person = options.get("person")
    return {
        "version": PROTOCOL_VERSION,
        "owner": target(person, states) if person else None,
        "targets": [target(eid, states) for eid in ids[:MAX_TARGETS]],
        "overflow": max(0, len(ids) - MAX_TARGETS),
    }


def validate_options(options):
    """Reject duplicate slots and entities from the wrong domain."""
    values = [options.get(key) for key in SLOTS if options.get(key)]
    if len(set(values)) != len(values):
        raise ValueError("duplicate_tracker")
    if any(not value.startswith("device_tracker.") for value in values):
        raise ValueError("invalid_tracker")
    if options.get("person") and not options["person"].startswith("person."):
        raise ValueError("invalid_person")

