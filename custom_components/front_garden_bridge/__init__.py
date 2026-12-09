"""Local Rain Bird endpoint for the dedicated Front Garden relay."""
import asyncio
from contextlib import suppress
import logging

from aiohttp import web
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.exceptions import ConfigEntryNotReady

from .protocol import application
from .zone import Zone

ENTITY = "switch.kmtronic_serial_relay_2"
_LOG = logging.getLogger(__name__)


class Relay:
    def __init__(self, hass):
        self.hass = hass

    def state(self):
        state = self.hass.states.get(ENTITY)
        return {"on": True, "off": False}.get(state.state) if state else None

    async def set(self, enabled):
        async with asyncio.timeout(12):
            await self.hass.services.async_call(
                "switch", "turn_on" if enabled else "turn_off",
                {"entity_id": ENTITY}, blocking=True)
            for _ in range(10):
                if self.state() is enabled:
                    return
                await asyncio.sleep(0.1)
        raise RuntimeError(f"{ENTITY} did not confirm the requested state")


async def async_setup_entry(hass, entry):
    zone = Zone(Relay(hass))
    runner = web.AppRunner(application(entry.data["password"], zone))
    await runner.setup()
    try:
        await web.TCPSite(runner, "127.0.0.1", 18443).start()
    except OSError as err:
        await runner.cleanup()
        raise ConfigEntryNotReady("Port 18443 unavailable. Stop the test simulator.") from err

    task = asyncio.create_task(zone.monitor())

    async def stop(event=None):
        zone.closing = True
        try:
            await runner.cleanup()
            await zone.stop()
        except Exception:
            _LOG.exception("Front Garden shutdown could not confirm OFF")
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task

    entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, stop))
    entry.runtime_data = stop
    return True


async def async_unload_entry(hass, entry):
    await entry.runtime_data()
    return True
