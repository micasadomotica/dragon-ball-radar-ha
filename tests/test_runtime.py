"""Exercise integration behaviour with mocked HA boundary APIs.

These are not a substitute for an installed-HA lifecycle test.
"""

import asyncio
import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace as NS
from unittest.mock import AsyncMock, Mock

import pytest

BASE = Path(__file__).parents[1] / "custom_components" / "dragon_ball_radar"


@pytest.fixture
def runtime(monkeypatch):
    modules = {}
    def module(name, **attrs):
        value = ModuleType(name)
        value.__dict__.update(attrs)
        value.__path__ = []
        monkeypatch.setitem(sys.modules, name, value)
        modules[name] = value
        return value

    class HAError(Exception):
        pass

    class SelectEntity:
        def async_write_ha_state(self):
            pass

    class ConfigFlow:
        def __init_subclass__(cls, **kwargs):
            pass
        async_set_unique_id = AsyncMock()
        _abort_if_unique_id_configured = Mock()
        def async_create_entry(self, **kwargs):
            return {"type": "create_entry", **kwargs}
        def async_show_form(self, **kwargs):
            return {"type": "form", **kwargs}

    module("homeassistant")
    module("homeassistant.components")
    module("homeassistant.components.select", SelectEntity=SelectEntity)
    module("homeassistant.const", Platform=NS(SELECT="select"), EVENT_STATE_CHANGED="state_changed", EntityCategory=NS(CONFIG="config"))
    module("homeassistant.core", callback=lambda f: f)
    module("homeassistant.exceptions", ConfigEntryNotReady=HAError, HomeAssistantError=HAError)
    module("homeassistant.helpers")
    registry = NS(entities=[])
    module("homeassistant.helpers.entity_registry", EVENT_ENTITY_REGISTRY_UPDATED="entity_registry_updated",
           async_get=lambda hass: registry, async_entries_for_device=lambda reg, device: [e for e in reg.entities if e.device_id == device])
    module("homeassistant.helpers.device_registry", async_get=lambda hass: NS(async_get=lambda did: device if did == device.id else None))
    module("homeassistant.helpers.entity", DeviceInfo=lambda **kwargs: kwargs)
    module("homeassistant.helpers.event", async_call_later=Mock(return_value=Mock()), async_track_time_interval=Mock(return_value=Mock()))
    module("homeassistant.helpers.dispatcher", async_dispatcher_send=Mock(), async_dispatcher_connect=Mock())
    module("homeassistant.util", slugify=lambda value: value.replace("-", "_").lower())
    module("homeassistant.config_entries", ConfigFlow=ConfigFlow, OptionsFlow=ConfigFlow)
    module("homeassistant.helpers.selector",
           EntitySelector=lambda config: str, EntitySelectorConfig=lambda **kw: kw,
           DeviceSelector=lambda config: str, DeviceSelectorConfig=lambda **kw: kw)
    name = "radar_under_test"
    for existing in list(sys.modules):
        if existing == name or existing.startswith(name + "."):
            monkeypatch.delitem(sys.modules, existing)
    spec = importlib.util.spec_from_file_location(name, BASE / "__init__.py", submodule_search_locations=[str(BASE)])
    integration = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, name, integration)
    spec.loader.exec_module(integration)
    select = importlib.import_module(name + ".select")
    flow = importlib.import_module(name + ".config_flow")
    states = {}
    device = NS(id="physical-device", connections={("mac", "aa:bb:cc:dd:ee:ff")}, identifiers=set(), name="Radar", name_by_user=None)
    entry = NS(entry_id="entry", unique_id=device.id, options={}, data={"device_id": device.id})
    hass = NS(states=NS(get=states.get, async_all=lambda domain=None: [v for k, v in states.items() if not domain or k.startswith(domain + ".")]),
              services=NS(has_service=lambda domain, service: service == "test_radar_radar_sync", async_call=AsyncMock()),
              config_entries=NS(async_update_entry=lambda e, **kw: e.__dict__.update(kw)))
    coordinator = integration.RadarCoordinator(hass, entry, device)
    def add_state(eid, value="home", **attributes):
        states[eid] = NS(entity_id=eid, state=value, attributes=attributes)
    def add_bridge():
        registry.entities.append(NS(platform="esphome", domain="sensor", unique_id="AA:BB/0/text_sensor/Radar API", device_id=device.id, entity_id="sensor.renamed_bridge"))
        add_state("sensor.renamed_bridge", "test-radar")
    return NS(integration=integration, select=select, flow=flow, coordinator=coordinator,
              hass=hass, entry=entry, device=device, states=states, add=add_state, bridge=add_bridge, modules=modules)


def test_six_selects_link_physical_device_and_keep_ids(runtime):
    for key in ("person", "tracker_1", "tracker_2", "tracker_3", "tracker_4", "tracker_5"):
        entity = runtime.select.RadarSelect(runtime.coordinator, key)
        assert entity._attr_device_info["connections"] == runtime.device.connections
        assert entity._attr_device_info["via_device_id"] == runtime.device.id
        assert entity._attr_device_info["identifiers"] == {("dragon_ball_radar", runtime.device.id)}
        assert entity._attr_unique_id.endswith(key)


def test_select_labels_duplicate_prevention_and_clear(runtime):
    runtime.add("device_tracker.keys", friendly_name="Keys")
    runtime.add("device_tracker.pet", friendly_name="Pet")
    first = runtime.select.RadarSelect(runtime.coordinator, "tracker_1")
    second = runtime.select.RadarSelect(runtime.coordinator, "tracker_2")
    first.hass = second.hass = runtime.hass
    asyncio.run(first.async_select_option("Keys (device_tracker.keys)"))
    assert runtime.entry.options["tracker_1"] == "device_tracker.keys"
    assert "Keys (device_tracker.keys)" not in second.options
    with pytest.raises(Exception, match="no longer available"):
        asyncio.run(second.async_select_option("Keys (device_tracker.keys)"))
    del runtime.states["device_tracker.keys"]
    assert first.current_option == "No disponible (device_tracker.keys)"
    asyncio.run(first.async_select_option("Ninguno"))
    assert runtime.entry.options["tracker_1"] == ""


def test_rename_updates_saved_references(runtime):
    runtime.entry.options = {"person": "person.old", "tracker_1": "device_tracker.keys"}
    runtime.coordinator._registry_changed(NS(data={"entity_id": "person.new", "changes": {"entity_id": "person.old"}}))
    assert runtime.entry.options["person"] == "person.new"
    assert runtime.entry.options["tracker_1"] == "device_tracker.keys"


def test_transport_reconnect_and_latest_catalog(runtime):
    asyncio.run(runtime.coordinator.async_send())
    runtime.hass.services.async_call.assert_not_called()
    runtime.bridge()
    runtime.add("person.a", friendly_name="A", device_trackers=["device_tracker.phone"])
    runtime.entry.options = {"person": "person.a"}
    asyncio.run(runtime.coordinator.async_send())
    args = runtime.hass.services.async_call.call_args
    assert args.args[:2] == ("esphome", "test_radar_radar_sync")
    packet = json.loads(args.args[2]["payload"])
    assert packet["owner"]["id"] == "person.a"
    assert packet["targets"][0]["id"] == "person.a"
    runtime.states["person.a"].attributes["device_trackers"] = []
    asyncio.run(runtime.coordinator.async_send())
    assert json.loads(runtime.hass.services.async_call.call_args.args[2]["payload"])["targets"] == []


def test_transport_failure_recovers_and_stop_prevents_sends(runtime):
    runtime.bridge()
    runtime.hass.services.async_call.side_effect = runtime.modules["homeassistant.exceptions"].HomeAssistantError()
    asyncio.run(runtime.coordinator.async_send())
    assert runtime.coordinator._failed
    runtime.hass.services.async_call.side_effect = None
    asyncio.run(runtime.coordinator.async_send())
    assert not runtime.coordinator._failed
    runtime.coordinator.stop()
    count = runtime.hass.services.async_call.call_count
    asyncio.run(runtime.coordinator.async_send())
    assert runtime.hass.services.async_call.call_count == count


def test_setup_requires_marker_and_saves_optional_carrier(runtime):
    flow = runtime.flow.RadarConfigFlow()
    flow.hass = runtime.hass
    result = asyncio.run(flow.async_step_user({"device_id": runtime.device.id}))
    assert result["errors"]["base"] == "firmware_required"
    runtime.bridge()
    result = asyncio.run(flow.async_step_user({"device_id": runtime.device.id, "person": "person.a"}))
    assert result["type"] == "create_entry"
    assert result["options"]["person"] == "person.a"


def test_options_reject_duplicate_slots_and_allow_clearing(runtime):
    flow = runtime.flow.RadarOptionsFlow()
    flow.config_entry = runtime.entry
    result = asyncio.run(flow.async_step_init({"tracker_1": "device_tracker.a", "tracker_5": "device_tracker.a"}))
    assert result["errors"]["base"] == "duplicate_tracker"
    result = asyncio.run(flow.async_step_init({}))
    assert result["type"] == "create_entry"
    assert result["data"] == {}
