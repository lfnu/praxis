"""Serve a stateless, loopback-only lab. Only selected synthetic case fields reach a mentor."""

import asyncio
import hmac
import json
import re
import secrets
import socket
from pathlib import Path

import uvicorn
from starlette.applications import Starlette
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from ..brain.stream_guard import StreamGuard
from ..learning import MISSION, STAGES
from ..providers import Message
from ..providers.openai_compatible import OpenAICompatibleProvider
from . import LIMIT, evaluate

PORTS = {"ollama": 11434, "lmstudio": 1234, "vllm": 8000}
ASSETS = {
    "/": ("index.html", "text/html"),
    "/studio.css": ("studio.css", "text/css"),
    "/studio.js": ("studio.js", "text/javascript"),
}


def mentor(spec):
    vendor, _, model = spec.partition(":")
    if vendor not in PORTS or not re.fullmatch(r"[\w./:-]{1,128}", model) or model.endswith((":cloud", "-cloud")):
        raise ValueError("Choose a local ollama:MODEL, lmstudio:MODEL or vllm:MODEL.")
    return OpenAICompatibleProvider(
        model, None, f"http://127.0.0.1:{PORTS[vendor]}/v1", vendor, think_off=vendor == "ollama"
    )


async def suggest(provider, card, role):
    """Roles share one context. Prose only. Never run the desktop command parser."""
    context = {key: card[key] for key in ("title", "source", "question", "trial", "model")}
    context["strategy"] = card["inference"]["state"]
    teaching = STAGES[role] if role != "hint" else "Invite a smaller calculation using just one of the given factors."
    system = MISSION + " Give one brief coaching question in plain text. No solution, links or commands. " + teaching
    messages = [Message("system", system), Message("user", json.dumps(context))]
    guard = StreamGuard()
    async with asyncio.timeout(25):
        async for chunk in provider.stream(messages, max_tokens=140):
            guard.feed(chunk)
            if guard.diverged or len(guard.text) > 1200:
                raise ValueError("Incomplete hint")
    if guard.missing or not guard.text.strip() or getattr(getattr(provider, "timing", None), "truncated", False):
        raise ValueError("Incomplete hint")
    return guard.text.strip()


def build(host, token, spec=None):
    # The model has a fixed loopback address and no configured key or tools.
    if spec:
        mentor(spec)
    busy = asyncio.Lock()
    headers = {
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer",
        "Content-Security-Policy": "default-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
    }

    async def asset(request):
        if request.headers.get("host") != host:
            return Response(status_code=403)
        name, mime = ASSETS[request.url.path]
        return Response(Path(__file__).with_name(name).read_bytes(), media_type=mime, headers=headers)

    async def study(request):
        if (
            request.headers.get("host") != host
            or request.headers.get("origin") != "http://" + host
            or request.headers.get("content-type") != "application/json"
            or not hmac.compare_digest(request.headers.get("authorization", "").encode(), b"Bearer " + token.encode())
        ):
            return Response(status_code=403)
        data = bytearray()
        async for chunk in request.stream():
            if len(data) + len(chunk) > LIMIT:
                return Response(status_code=413)
            data.extend(chunk)
        try:
            result = evaluate(data.decode("utf-8"))
        except (ValueError, UnicodeError) as e:
            return JSONResponse({"error": str(e)}, status_code=400, headers=headers)
        result["mentor"] = spec
        # Only an explicit request can use a provider. Replaying an imported log
        # or restoring its last event must never contact one.
        if request.headers.get("x-mentor") == "ask":
            action = json.loads(data).get("action", {})
            if action.get("kind") != "consult":
                return Response(status_code=400)
            concept, role = action["concept"], action["role"]
            card = next((c for c in result["concepts"] if c["id"] == concept), None)
            if not spec or not card or not card["hintUsed"] or role not in ("hint", "research", "question"):
                return Response(status_code=400)
            try:
                if busy.locked():
                    raise ValueError("Busy")
                async with busy:
                    result["suggestion"] = await suggest(mentor(spec), card, role)
            except Exception:
                # No remote fallback or provider error text in a student's notebook.
                result["unavailable"] = True
        return JSONResponse(result, headers=headers)

    return Starlette(routes=[*(Route(path, asset) for path in ASSETS), Route("/study", study, methods=["POST"])])


def serve(spec):
    evaluate("{}")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        host = "127.0.0.1:" + str(sock.getsockname()[1])
        token = secrets.token_urlsafe(32)
        app = build(host, token, spec)
        print(f"Open this private link on this computer\nhttp://{host}/#{token}\nPress Ctrl-C to stop.", flush=True)
        uvicorn.Server(uvicorn.Config(app, access_log=False, log_level="warning", proxy_headers=False)).run(
            sockets=[sock]
        )
