"""Station assignments and controller-wide serialization."""
import asyncio

DEFAULTS = {
    str(i): {"name": name, "channel": channel, "minutes": 15}
    for i, (name, channel) in enumerate(
        [("Front Garden", 2), ("Rear Lawn", 1), ("Front Lawn", 3)]
        + [(f"Spare {n}", 0) for n in range(4, 9)], 1)
}


class Controller:
    def __init__(self, zones):
        self.zones = zones
        self.lock = asyncio.Lock()
        self.closing = False

    def mask(self):
        mask = 0
        for number, zone in self.zones.items():
            state = zone.relay.state()
            if state is None:
                raise RuntimeError("Assigned relay unavailable")
            if state:
                mask |= 1 << (number - 1)
        return mask

    async def start(self, number, minutes):
        async with self.lock:
            if self.closing or number not in self.zones:
                raise RuntimeError("Station unavailable or unassigned")
            for other, zone in self.zones.items():
                if other != number and (zone.needs_off or zone.deadline is not None
                                        or zone.relay.state() is not False):
                    await zone.stop()
            await self.zones[number].start(minutes)

    async def stop(self):
        async with self.lock:
            errors = await asyncio.gather(
                *(zone.stop() for zone in self.zones.values()), return_exceptions=True)
            for error in errors:
                if isinstance(error, BaseException):
                    raise error
