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
