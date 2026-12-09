"""Own a dedicated valve and enforce a bounded, non-renewable run."""
import asyncio
import logging
from time import monotonic

_LOG = logging.getLogger(__name__)
MAX_SECONDS = 15 * 60


class Zone:
    def __init__(self, relay, clock=monotonic, maximum_minutes=15):
        self.relay = relay
        self.clock = clock
        self.maximum_seconds = min(MAX_SECONDS, maximum_minutes * 60)
        self.lock = asyncio.Lock()
        self.deadline = None
        self.needs_off = True
        self.closing = False

    async def _off(self):
        self.needs_off = True
        await self.relay.set(False)
        self.deadline = None
        self.needs_off = False

    async def stop(self):
        async with self.lock:
            await self._off()

    async def start(self, minutes):
        if minutes <= 0:
            return await self.stop()
        async with self.lock:
            if self.closing or self.needs_off:
                raise RuntimeError("Awaiting confirmed OFF")
            if self.deadline is not None:
                if self.clock() >= self.deadline:
                    await self._off()
                    raise RuntimeError("Previous run expired")
                if self.relay.state() is True:
                    return  # A repeated START cannot extend the existing limit.
                await self._off()
                raise RuntimeError("Previous run lost relay confirmation")
            if self.relay.state() is not False:
                raise RuntimeError("Relay must be available and off before starting")
            self.deadline = self.clock() + min(minutes * 60, self.maximum_seconds)
            try:
                await self.relay.set(True)
            except BaseException:
                self.needs_off = True
                raise

    async def check(self):
        async with self.lock:
            state = self.relay.state()
            expired = self.deadline is not None and self.clock() >= self.deadline
            if (self.needs_off or expired or
                (self.deadline is None and state is True) or
                (self.deadline is not None and state is not True)):
                await self._off()

    async def monitor(self):
        while True:
            try:
                await self.check()
            except Exception as err:
                _LOG.warning("Front Garden OFF unconfirmed, retrying: %s", err)
                await asyncio.sleep(4)
            await asyncio.sleep(0.25)
