"""Only in-memory campus fixtures, HTTP transport and synthetic provider output."""

import asyncio
import io
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import httpx
import jsonschema
import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from praxis import athena, native, studio
from praxis.providers.base import Delta
from praxis.studio import server

HOST = "127.0.0.1:8766"
URL = "http://" + HOST
AUTH = {"Authorization": "Bearer example", "Origin": URL}
SCHEMA = json.loads(Path("protocol/praxis-learning.v1.schema.json").read_text())
NOTE = "demo note about a classroom"
A = {"at": 0, "kind": "attempt", "case": 1, "concept": "load", "note": NOTE, "estimate": 240, "support": "solo"}
H = {"at": 1, "kind": "hint", "case": 2, "concept": "load"}
BOOK = {"schema": "lfnu.praxis.solar.v1", "revision": 2, "events": [A, H]}
requires_rust = pytest.mark.skipif(not hasattr(native.engine, "study"), reason="Studio requires make native")


def test_request_contract():
    jsonschema.Draft202012Validator.check_schema(SCHEMA)
    jsonschema.validate(
        {"book": BOOK, "action": {"kind": "reflect", "at": 2, "concept": "load", "target": 1, "note": "time"}}, SCHEMA
    )
    for event in [dict(A, grade=5), dict(H, target=2), dict(H, case=0), dict(A, support="verified")]:
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate({"action": event}, SCHEMA)


def test_missing_native_has_no_side_effects(monkeypatch):
    monkeypatch.setattr(native, "engine", None)
    with pytest.raises(ValueError, match="make native"):
        studio.pathway()


@pytest.mark.parametrize("name", ["openai:external", "ollama:", "ollama:model:cloud", "https://outside", "fake:model"])
def test_only_selected_mentor_routes(name):
    with pytest.raises(ValueError):
        server.mentor(name)


def test_no_environment_override(monkeypatch):
    monkeypatch.setenv("OLLAMA_API_KEY", "fixture")
    monkeypatch.setenv("PRAXIS_OLLAMA_BASE_URL", "https://example.invalid")
    m = server.mentor("ollama:local")
    assert m.base_url == "http://127.0.0.1:11434/v1"
    assert "Authorization" not in m.headers()


def test_loopback_origin_and_session_required():
    async def check():
        app = server.build(HOST, "example")
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=URL) as client:
            for path in server.ASSETS:
                response = await client.get(path)
                assert (
                    response.status_code == 200
                    and "frame-ancestors 'none'" in response.headers["content-security-policy"]
                )
            assert (await client.get("/", headers={"host": "unrelated"})).status_code == 403
            for headers in [
                {},
                dict(AUTH, Origin="null"),
                dict(AUTH, Authorization="wrong"),
                dict(AUTH, host="unrelated"),
            ]:
                assert (await client.post("/study", headers=headers, json={})).status_code == 403
            assert (await client.post("/study", headers=AUTH, content="{}")).status_code == 403
            assert (await client.post("/study", headers=AUTH, json={"x": "a" * studio.LIMIT})).status_code == 413

    asyncio.run(check())


@requires_rust
def test_guidance_and_provider_failure(monkeypatch):
    calls = []

    class Mentor:
        async def stream(self, messages, *, max_tokens):
            calls.append(messages)
            if len(calls) > 1:
                raise RuntimeError("unrelated provider detail")
            yield Delta("What", 0)
            yield Delta("What", 0)
            yield Delta(" if?", 4)

    async def check():
        app = server.build(HOST, "example", "ollama:local")
        monkeypatch.setattr(server, "mentor", lambda spec: Mentor())
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=URL, headers=AUTH) as client:
            context = {"book": BOOK}
            assert (await client.post("/study", json={"grade": 5})).status_code == 400
            r = await client.post("/study", json=context)
            assert r.json()["observations"][0]["probe"] and not calls
            headers = {"x-mentor": "ask"}
            action = {"kind": "consult", "case": 2, "at": 2, "role": "question", "concept": "load"}
            context["action"] = action
            assert (await client.post("/study", headers=headers, json={})).status_code == 400
            r = await client.post("/study", headers=headers, json=context)
            assert r.json()["suggestion"] == "What if?" and r.json()["book"]["events"] == [A, H, action]
            assert NOTE not in str(calls) and "solar-v1/Load" in str(calls)
            r = await client.post("/study", headers=headers, json=context)
            assert r.json()["unavailable"] and "unrelated provider detail" not in r.text
            replay = await client.post("/study", json={"book": r.json()["book"]})
            assert replay.status_code == 200 and "suggestion" not in replay.json()
            assert len(calls) == 2

    asyncio.run(check())


@requires_rust
def test_bound_campus_preview():
    key = Ed25519PrivateKey.generate()
    scope = athena.Scope("test", "u1", "C", "M")
    payload = json.dumps(
        dict(vars(scope), aud="org.lfnu.praxis.snapshot.v1", revision=3, cursor=17, expires=300)
    ).encode()
    opts = dict(campus_key=key.public_key(), expected=scope, book=BOOK, now=100)
    snapshot, preview = athena.learning_preview(payload, key.sign(payload), **opts)
    assert preview["campus_revision"] == snapshot.revision == 3
    assert preview["unsigned_practice"]["revision"] == 2
    assert NOTE not in str(preview) and "u1" not in str(preview)
    with pytest.raises(InvalidSignature):
        athena.learning_preview(payload, key.sign(b"different"), **opts)
    with pytest.raises(ValueError, match="expiry"):
        athena.learning_preview(payload, key.sign(payload), **dict(opts, now=301))
    with pytest.raises(ValueError, match="scope"):
        athena.learning_preview(payload, key.sign(payload), **dict(opts, expected=athena.Scope("test", "u2", "C", "M")))


@requires_rust
def test_replay_emits_only_practice(monkeypatch, capsys):
    args = SimpleNamespace(replay=True, mentor=None)
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps(BOOK).encode())))
    assert studio.command(args) == 0
    result = capsys.readouterr().out
    assert json.loads(result)["inference"]["state"] == "explore" and NOTE not in result
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(b"null")))
    assert studio.command(args) == 2


def test_interrupt_stops_local_studio_without_a_traceback(monkeypatch, capsys):
    def interrupt(spec):
        raise KeyboardInterrupt

    monkeypatch.setattr(server, "serve", interrupt)
    assert studio.command(SimpleNamespace(replay=False, mentor=None)) == 0
    assert capsys.readouterr().out == "Studio stopped.\n"
