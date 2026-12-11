"""Loopback-only, Front Garden endpoint for the Core 2026.11.2 Rain Bird client."""
import hashlib
import hmac
import json

from aiohttp import web
from pyrainbird.encryption import decrypt, encrypt
from pyrainbird.testing.device import FakeRainbirdDevice


def application(password, controller):
    device = FakeRainbirdDevice()
    device.set_model("ESP-TM2")
    device.stations = set(range(1, 9))

    async def dispatch(method, params):
        if method == "getWifiParams":
            return {"macAddress": "02:52:42:00:00:01", "localIpAddress": "127.0.0.1"}
        if method != "tunnelSip":
            raise ValueError("Unsupported method")
        data = params["data"].upper()
        frame = bytes.fromhex(data)
        if len(frame) == 4 and frame[:2] == bytes.fromhex("3900"):
            await controller.start(frame[2], frame[3])
        elif data == "40":
            await controller.stop()
        elif data == "3F00":
            return {"data": f"BF00{controller.mask():02X}000000"}
        elif data not in {"02", "0300", "05", "36", "3E"}:
            return {"data": "00" + data[:2] + "00"}
        # pyrainbird 6.6 exposes handlers; 6.10 uses handle_sip instead.
        if hasattr(device, "handle_sip"):
            response = device.handle_sip(data)
        else:
            response = device.handlers[data[:2]](data)
        return {"data": response}

    async def handle(request):
        body = await request.read()
        try:
            clear = decrypt(body, password).rstrip(b"\0")
            if not hmac.compare_digest(hashlib.sha256(clear).digest(), body[:32]):
                raise ValueError
            message = json.loads(clear)
        except (ValueError, UnicodeError):
            raise web.HTTPForbidden() from None
        try:
            result = await dispatch(message["method"], message["params"])
        except RuntimeError as err:
            raise web.HTTPServiceUnavailable(text=str(err)) from None
        except (ValueError, TypeError, AttributeError, KeyError):
            raise web.HTTPBadRequest() from None
        payload = {"id": message["id"], "jsonrpc": "2.0", "result": result}
        return web.Response(body=encrypt(json.dumps(payload), password),
                            content_type="application/octet-stream")

    app = web.Application(client_max_size=8192)
    app.router.add_post("/stick", handle)
    return app


