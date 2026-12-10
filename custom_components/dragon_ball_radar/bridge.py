"""Resolve the public ESPHome action through a firmware diagnostic entity.

No additional API connection, HA credentials on the device, or access to
ESPHome's private runtime objects is necessary.
"""

from homeassistant.helpers import entity_registry as er
from homeassistant.util import slugify

from .const import BRIDGE_NAME


def bridge_entity(hass, device_id):
    registry = er.async_get(hass)
    for entity in er.async_entries_for_device(registry, device_id):
        if entity.platform == "esphome" and entity.domain == "sensor" and (
            entity.unique_id.endswith(f"/text_sensor/{BRIDGE_NAME}")
            or entity.unique_id.endswith("-text_sensor-radar_api")
        ):
            return entity.entity_id
    return None


def bridge_service(hass, device_id):
    entity_id = bridge_entity(hass, device_id)
    state = hass.states.get(entity_id) if entity_id else None
    if not state or state.state in ("unknown", "unavailable"):
        return None
    service = slugify(f"{state.state}_radar_sync")
    return service if hass.services.has_service("esphome", service) else None

