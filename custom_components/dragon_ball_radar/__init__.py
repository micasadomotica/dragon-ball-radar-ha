"""Per-device Radar configuration and catalogue synchronisation."""

import asyncio
from datetime import timedelta
import json
import logging

from homeassistant.const import Platform, EVENT_STATE_CHANGED
from homeassistant.core import callback
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.dispatcher import async_dispatcher_send

from .bridge import bridge_entity, bridge_service
from .catalog import build_catalog, validate_options
from .const import CONF_DEVICE, CONF_PERSON, DOMAIN, MAX_PAYLOAD_BYTES, SLOTS

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SELECT]


async def async_setup_entry(hass, entry):
    device = dr.async_get(hass).async_get(entry.data[CONF_DEVICE])
    if not device:
        raise ConfigEntryNotReady("The configured ESPHome device is missing")
    coordinator = RadarCoordinator(hass, entry, device)
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    coordinator.start()
    entry.async_on_unload(entry.add_update_listener(_options_updated))
    return True


async def _options_updated(hass, entry):
    entry.runtime_data.schedule()
    async_dispatcher_send(hass, entry.runtime_data.signal)


async def async_unload_entry(hass, entry):
    if await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        entry.runtime_data.stop()
        return True
    return False


class RadarCoordinator:
    """Debounce updates, serialise sends, and recover after reconnections."""

    def __init__(self, hass, entry, device):
        self.hass, self.entry, self.device = hass, entry, device
        self.signal = f"{DOMAIN}_{entry.entry_id}"
        self._cancel = None
        self._unsubs = []
        self._lock = asyncio.Lock()
        self._stopped = False
        self._task = None
        self._failed = False

    @callback
    def start(self):
        self._unsubs.extend([
            self.hass.bus.async_listen(EVENT_STATE_CHANGED, self._state_changed),
            self.hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, self._registry_changed),
            self.hass.bus.async_listen("service_registered", self._service_changed),
            async_track_time_interval(self.hass, self._heartbeat, timedelta(seconds=30)),
        ])
        self.schedule()

    @callback
    def stop(self):
        self._stopped = True
        if self._cancel:
            self._cancel()
            self._cancel = None
        if self._task:
            self._task.cancel()
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()

    @callback
    def _heartbeat(self, now):
        self.schedule()

    @callback
    def _service_changed(self, event):
        if event.data.get("domain") == "esphome":
            self.schedule()

    @callback
    def _state_changed(self, event):
        eid = event.data.get("entity_id", "")
        if eid.startswith(("person.", "device_tracker.")):
            async_dispatcher_send(self.hass, self.signal)
            self.schedule()
        elif eid == bridge_entity(self.hass, self.device.id):
            self.schedule()

    @callback
    def _registry_changed(self, event):
        old_id = event.data.get("changes", {}).get("entity_id")
        new_id = event.data.get("entity_id")
        if old_id and new_id:
            options = dict(self.entry.options)
            for key in (*SLOTS, CONF_PERSON):
                if options.get(key) == old_id:
                    options[key] = new_id
            if options != dict(self.entry.options):
                self.hass.config_entries.async_update_entry(self.entry, options=options)
        async_dispatcher_send(self.hass, self.signal)
        self.schedule()

    @callback
    def schedule(self):
        if self._stopped or self._cancel:
            return
        self._cancel = async_call_later(self.hass, 1, self._send_later)

    @callback
    def _send_later(self, now):
        self._cancel = None
        if not self._stopped:
            if self._task and not self._task.done():
                self.schedule()
                return
            self._task = self.entry.async_create_background_task(
                self.hass, self.async_send(), "radar_sync"
            )

    async def async_send(self):
        async with self._lock:
            if self._stopped:
                return
            service = bridge_service(self.hass, self.device.id)
            if not service:
                return  # The heartbeat retries after firmware installation/reconnect.
            states = {state.entity_id: state for state in self.hass.states.async_all()
                      if state.entity_id.startswith(("person.", "device_tracker."))}
            payload = json.dumps(build_catalog(states, self.entry.options),
                                 ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            if len(payload.encode("utf-8")) > MAX_PAYLOAD_BYTES:
                _LOGGER.error("Radar catalogue exceeds the protocol size limit")
                return
            try:
                async with asyncio.timeout(10):
                    await self.hass.services.async_call(
                        "esphome", service, {"payload": payload}, blocking=True
                    )
            except (HomeAssistantError, TimeoutError):
                if not self._failed:
                    _LOGGER.warning("Radar sync failed; retrying on the next update")
                self._failed = True
            else:
                self._failed = False

    @callback
    def set_option(self, key, value):
        options = dict(self.entry.options)
        options[key] = value
        validate_options(options)
        self.hass.config_entries.async_update_entry(self.entry, options=options)

