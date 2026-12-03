import asyncio
import json
import secrets
from pathlib import Path

from aiohttp import WSMsgType, web

PAGE = Path(__file__).resolve().parent / "face_page"
STATES = ["sleeping", "idle", "listening", "thinking", "working", "needs approval", "done", "error"]


def state(name):
    if name not in STATES:
        raise ValueError(f"unknown face state: {name}")
    return {"type": "state", "state": name}


def text(line):
    return {"type": "text", "text": line}


def sound(name):
    return {"type": "sound", "name": name}


def ask(request_id, line):
    return {"type": "ask", "id": str(request_id), "text": line}


def encode(message):
    return json.dumps(message)


def decode(raw):
    try:
        message = json.loads(raw)
    except (TypeError, ValueError):
        return None
    if not isinstance(message, dict):
        return None
    if message.get("type") == "answer":
        request_id, approve = message.get("id"), message.get("approve")
        if isinstance(request_id, str) and len(request_id) <= 40 and isinstance(approve, bool):
            return {"type": "answer", "id": request_id, "approve": approve}
    if message == {"type": "button", "name": "stop", "action": "press"}:
        return message
    return None


class Face:
    def __init__(self, port, on_message):
        self.port = port
        self.on_message = on_message
        self.token = secrets.token_urlsafe(16)
        self.sockets = set()
        self.latest = {}
        self.sending = set()
        self.runner = None

    async def start(self):
        app = web.Application()
        app.router.add_get("/", self._index)
        app.router.add_get("/ws", self._socket)
        for name in ("face.css", "face.js"):
            app.router.add_get("/" + name, lambda request, name=name: web.FileResponse(PAGE / name))
        self.runner = web.AppRunner(app)
        await self.runner.setup()
        await web.TCPSite(self.runner, "127.0.0.1", self.port).start()

    async def stop(self):
        for socket in list(self.sockets):
            await socket.close()
        if self.runner:
            await self.runner.cleanup()

    def send(self, message):
        # Remembered so a page that connects later shows the current state.
        self.latest[message["type"]] = message
        if message["type"] == "state" and message["state"] != "needs approval":
            self.latest.pop("ask", None)
        for socket in list(self.sockets):
            sending = asyncio.ensure_future(self._deliver(socket, message))
            self.sending.add(sending)
            sending.add_done_callback(self.sending.discard)

    async def _deliver(self, socket, message):
        try:
            await socket.send_str(encode(message))
        except Exception:
            self.sockets.discard(socket)

    async def _index(self, request):
        page = (PAGE / "index.html").read_text(encoding="utf-8").replace("__TOKEN__", self.token)
        return web.Response(text=page, content_type="text/html", headers={"Cache-Control": "no-store"})

    async def _socket(self, request):
        # Only the page this program served may connect: same origin plus a token made at start.
        allowed = {f"http://127.0.0.1:{self.port}", f"http://localhost:{self.port}"}
        if request.headers.get("Origin") not in allowed or request.query.get("token") != self.token:
            return web.Response(status=403)
        socket = web.WebSocketResponse(heartbeat=20)
        await socket.prepare(request)
        self.sockets.add(socket)
        for kind in ("state", "text", "ask"):
            if kind in self.latest:
                await socket.send_str(encode(self.latest[kind]))
        try:
            async for raw in socket:
                if raw.type == WSMsgType.TEXT:
                    message = decode(raw.data)
                    if message:
                        self.on_message(message)
        finally:
            self.sockets.discard(socket)
        return socket
