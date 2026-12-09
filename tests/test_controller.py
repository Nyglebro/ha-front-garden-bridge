import asyncio
from aiohttp import ClientSession
from aiohttp.test_utils import TestServer
from pyrainbird.async_client import create_controller
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components/front_garden_bridge"))
from stations import Controller, DEFAULTS
from protocol import application
from zone import Zone

class Relay:
    active = False
    fail = False
    def state(self):
        return self.active
    async def set(self, value):
        if self.fail:
            raise RuntimeError("USB offline")
        self.active = value

async def main():
    now = [0]
    relay = Relay()
    zone = Zone(relay, lambda: now[0])
    await zone.check()
    rear = Zone(Relay())
    lawn = Zone(Relay())
    await rear.check()
    await lawn.check()
    controller = Controller({1: zone, 2: rear, 3: lawn})
    assert [s["channel"] for s in DEFAULTS.values()] == [2, 1, 3, 0, 0, 0, 0, 0]
    async with TestServer(application("demo", controller)) as server, ClientSession() as session:
        c = await create_controller(session, f"127.0.0.1:{server.port}", "demo", min_delay=0)
        assert (await c.get_available_stations()).active_set == set(range(1, 9))
        await c.irrigate_zone(1, 30)
        now[0] = 899
        await c.irrigate_zone(1, 30)
        await zone.check()
        assert (await c.get_zone_states()).active_set == {1}
        now[0] = 900
        relay.fail = True
        try:
            await zone.check()
        except RuntimeError:
            pass
        assert zone.needs_off
        relay.fail = False
        await zone.check()
        assert not (await c.get_zone_states()).active_set
        await c.irrigate_zone(1, 15)
        await c.stop_irrigation()
        assert not relay.active
        relay.active = True
        await Zone(relay).check()
        assert not relay.active
        for n in (2, 3, 1):
            await c.irrigate_zone(n, 1)
            assert (await c.get_zone_states()).active_set == {n}
        for n in range(4, 9):
            try:
                await controller.start(n, 1)
            except RuntimeError:
                pass
            else:
                raise AssertionError("Unassigned station accepted a start")
        relay.fail = True
        try:
            await controller.start(3, 1)
        except RuntimeError:
            pass
        assert not lawn.relay.active
        relay.fail = False
        await c.stop_irrigation()
        assert controller.mask() == 0
        print("Eight stations, mappings, spare rejection, interlock, start, stop, 15-minute cap, duplicate start, failed OFF retry and startup recovery passed")
asyncio.run(main())
