"""Local Rain Bird endpoint for the dedicated Front Garden relay."""
import asyncio
import logging

from aiohttp import web
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.exceptions import ConfigEntryNotReady

from .protocol import application
from .zone import Zone

from .stations import Controller, DEFAULTS

_LOG = logging.getLogger(__name__)


class Relay:
    def __init__(self, hass, channel):
        self.entity = f"switch.kmtronic_serial_relay_{channel}"
        self.hass = hass

    def state(self):
        state = self.hass.states.get(self.entity)
        return {"on": True, "off": False}.get(state.state) if state else None

    async def set(self, enabled):
        async with asyncio.timeout(12):
            await self.hass.services.async_call(
                "switch", "turn_on" if enabled else "turn_off",
                {"entity_id": self.entity}, blocking=True)
            for _ in range(10):
                if self.state() is enabled:
                    return
                await asyncio.sleep(0.1)
        raise RuntimeError(f"{self.entity} did not confirm the requested state")


async def async_setup_entry(hass, entry):
    assignments = entry.options.get("stations", DEFAULTS)
    zones = {
        int(number): Zone(Relay(hass, station["channel"]), maximum_minutes=station["minutes"])
        for number, station in assignments.items() if station["channel"]
    }
    controller = Controller(zones)
    runner = web.AppRunner(application(entry.data["password"], controller))
    await runner.setup()
    try:
        await web.TCPSite(runner, "127.0.0.1", 18443).start()
    except OSError as err:
        await runner.cleanup()
        raise ConfigEntryNotReady("Port 18443 unavailable. Stop the test simulator.") from err

    tasks = [asyncio.create_task(zone.monitor()) for zone in zones.values()]

    async def stop(event=None):
        controller.closing = True
        try:
            await controller.stop()
            await runner.cleanup()
        except Exception:
            _LOG.exception("Shutdown could not confirm all valves OFF")
            controller.closing = False
            return False
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        return True

    entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, stop))
    entry.async_on_unload(entry.add_update_listener(_reload))
    entry.runtime_data = stop
    return True


async def async_unload_entry(hass, entry):
    return await entry.runtime_data()


async def _reload(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)
