from homeassistant.core import callback
from .stations import DEFAULTS
import probatio
from homeassistant import config_entries
from homeassistant.helpers import selector


class FrontGardenFlow(config_entries.ConfigFlow, domain="front_garden_bridge"):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id("front_garden")
        self._abort_if_unique_id_configured()
        if user_input and user_input.get("password"):
            return self.async_create_entry(title="Front Garden", data=user_input)
        return self.async_show_form(step_id="user", data_schema=probatio.Schema({
            probatio.Required(probatio.Secret("password")): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD))
        }))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return StationOptions()


class StationOptions(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        stations = self.config_entry.options.get("stations", DEFAULTS)
        if user_input:
            self.number = user_input["station"]
            return await self.async_step_edit()
        options = [{"value": n, "label": f"Zone {n} — {s['name']}"}
                   for n, s in stations.items()]
        return self.async_show_form(step_id="init", data_schema=probatio.Schema({
            probatio.Required("station"): selector.SelectSelector(
                selector.SelectSelectorConfig(options=options))
        }))

    async def async_step_edit(self, user_input=None):
        stations = self.config_entry.options.get("stations", DEFAULTS)
        station = stations[self.number]
        errors = {}
        if user_input:
            channel = int(user_input["channel"])
            if channel and any(n != self.number and s["channel"] == channel
                               for n, s in stations.items()):
                errors["channel"] = "duplicate"
            else:
                updated = dict(stations)
                updated[self.number] = dict(name=user_input["name"], channel=channel,
                                            minutes=int(user_input["minutes"]))
                return self.async_create_entry(data={"stations": updated})
        channels = [{"value": str(i), "label": f"Relay {i}" if i else "Unassigned"}
                    for i in range(9)]
        return self.async_show_form(step_id="edit", errors=errors, data_schema=probatio.Schema({
            probatio.Required("name", default=station["name"]): str,
            probatio.Required("channel", default=str(station["channel"])): selector.SelectSelector(
                selector.SelectSelectorConfig(options=channels)),
            probatio.Required("minutes", default=str(station["minutes"])): selector.SelectSelector(
                selector.SelectSelectorConfig(options=[str(i) for i in range(1, 16)])),
        }))
