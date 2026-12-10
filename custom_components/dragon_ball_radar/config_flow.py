"""UI setup and options; no configuration.yaml editing."""

import probatio

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr, selector

from .bridge import bridge_entity
from .catalog import validate_options
from .const import CONF_DEVICE, CONF_PERSON, DOMAIN, SLOTS


def options_schema(options):
    return probatio.Schema({
        probatio.Optional(key, description={"suggested_value": options[key]} if options.get(key) else {}):
            selector.EntitySelector(selector.EntitySelectorConfig(
                domain="person" if key == CONF_PERSON else "device_tracker"
            )) for key in (CONF_PERSON, *SLOTS)
    })


class RadarConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            device = dr.async_get(self.hass).async_get(user_input[CONF_DEVICE])
            if not device or not bridge_entity(self.hass, device.id):
                errors["base"] = "firmware_required"
            else:
                await self.async_set_unique_id(device.id)
                self._abort_if_unique_id_configured()
                options = {CONF_PERSON: user_input.get(CONF_PERSON, "")}
                return self.async_create_entry(
                    title=device.name_by_user or device.name or "Radar",
                    data={CONF_DEVICE: device.id}, options=options,
                )
        return self.async_show_form(step_id="user", errors=errors, data_schema=probatio.Schema({
            probatio.Required(CONF_DEVICE): selector.DeviceSelector(
                selector.DeviceSelectorConfig(integration="esphome")),
            probatio.Optional(CONF_PERSON): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="person")),
        }))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return RadarOptionsFlow()


class RadarOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                validate_options(user_input)
            except ValueError as err:
                errors["base"] = str(err)
            else:
                return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(step_id="init", errors=errors,
                                   data_schema=options_schema(self.config_entry.options))
