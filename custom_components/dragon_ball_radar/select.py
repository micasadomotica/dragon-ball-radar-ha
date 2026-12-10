"""Persistent dropdowns on a configuration device linked to ESPHome."""

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import DeviceInfo

from .catalog import display_name
from .const import CONF_PERSON, DOMAIN, NONE, SLOTS


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(RadarSelect(entry.runtime_data, key) for key in (CONF_PERSON, *SLOTS))


class RadarSelect(SelectEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:radar"

    def __init__(self, coordinator, key):
        self.coordinator, self.key = coordinator, key
        self._attr_unique_id = f"{coordinator.entry.unique_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            connections=coordinator.device.connections,
            identifiers={(DOMAIN, coordinator.device.id)},
            name=f"{coordinator.device.name_by_user or coordinator.device.name or 'Radar'} Configuración",
            manufacturer="micasadomotica",
            model="Radar configuration",
            via_device_id=coordinator.device.id,
        )

    async def async_added_to_hass(self):
        self.async_on_remove(async_dispatcher_connect(
            self.hass, self.coordinator.signal, self._updated
        ))

    @callback
    def _updated(self):
        self.async_write_ha_state()

    def _choices(self):
        domain = "person" if self.key == CONF_PERSON else "device_tracker"
        chosen = self.coordinator.entry.options.get(self.key)
        used = {self.coordinator.entry.options.get(key) for key in SLOTS if key != self.key}
        states = {s.entity_id: s for s in self.hass.states.async_all(domain)
                  if self.key == CONF_PERSON or s.entity_id not in used}
        if chosen and chosen not in states:
            states[chosen] = None
        return {f"{display_name(s, eid)} ({eid})" if s else f"No disponible ({eid})": eid
                for eid, s in sorted(states.items())}

    @property
    def options(self):
        return [NONE, *self._choices()]

    @property
    def current_option(self):
        selected = self.coordinator.entry.options.get(self.key)
        return next((label for label, eid in self._choices().items() if eid == selected), NONE)

    async def async_select_option(self, option):
        choices = self._choices()
        if option != NONE and option not in choices:
            raise HomeAssistantError("Selection is no longer available")
        try:
            self.coordinator.set_option(self.key, choices.get(option, ""))
        except ValueError as err:
            raise HomeAssistantError("A tracker can only occupy one slot") from err
        self.async_write_ha_state()

