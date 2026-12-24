"""Cross-client refusal corpus with no screen, real input or authority service."""

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from brain_host import as_brain_host

from praxis.authority import MapleError
from praxis.authority.setup import from_args
from praxis.commands import parse_line
from praxis.config import Config
from praxis.safety.gate import Verdict
from praxis.server.dispatch import WireGate, WireSink
from praxis.server.session import Session

CASES = json.loads((Path(__file__).parents[1] / "protocol/managed-refusals.v1.json").read_text())


@pytest.mark.parametrize("managed_here", [True, False])
@pytest.mark.parametrize("platform", ["macos", "windows", "linux"])
def test_managed_input_has_two_independent_refusals(managed_here, monkeypatch, tmp_path, platform):
    as_brain_host(monkeypatch, platform)
    if managed_here:
        monkeypatch.setenv("PRAXIS_MAPLE_SOCKET", "")
    caps = ["operation.v1"] if managed_here else ["operation.v1", "operation.v1.managed"]

    async def exercise():
        session = Session(Config(provider="fake:demo", decider="fake", data_dir=str(tmp_path)))
        session.emit = AsyncMock()
        session.request = AsyncMock(side_effect=AssertionError("command reached wire"))
        try:
            await session.create({"platform": platform, "capabilities": caps, "modes": ["dry-run"], "mode": "dry-run"})
            assert session.emit.await_args_list[0].kwargs["operation_contract"] == "managed/v1"
            session.mode = "background"
            monkeypatch.delenv("PRAXIS_MAPLE_SOCKET", raising=False)
            gate = WireGate(session, None)
            sink = WireSink(session)
            for case in CASES:
                session.cmd_id = case["cmd_id"]
                cmd = parse_line(case["line"], elements={2: {"role": "AXButton", "title": "Synthetic"}})
                result = await gate.finalize(cmd, Verdict("allow"))
                assert result.action == "deny" and "identity" in result.reason
                for session.local in (True, False):
                    assert (await sink.execute(cmd, None)).error == "managed_input_requires_verified_operation"
            session.request.assert_not_awaited()
        finally:
            session.tasks.close()

    asyncio.run(exercise())


def test_partial_managed_configuration_cannot_downgrade_cli(monkeypatch, tmp_path):
    monkeypatch.setenv("PRAXIS_HERMON_TOKEN_FILE", "")
    with pytest.raises(MapleError, match="managed environment"):
        from_args(SimpleNamespace(), str(tmp_path), "drive")


def test_cli_corpus_requires_redeemed_ticket_before_input():
    from praxis.authority import ConsequenceAuthority, Identity

    for case in CASES:
        cmd = parse_line(case["line"], elements={2: {"role": "AXButton", "title": "Synthetic"}})
        authority = ConsequenceAuthority(maple=SimpleNamespace())
        assert asyncio.run(authority.before(cmd, Verdict("allow"), live=True)).action == "deny"
        authority.identity = Identity("t", "user", "agent", "s")
        with pytest.raises(MapleError, match="missing redeemed"):
            authority.begin_dispatch(cmd)


def test_roles_follow_rust_wire_classes_even_on_newer_hosts():
    import runpy

    from praxis.elements import _clean_role

    root = Path(__file__).parents[1]
    generated = runpy.run_path(str(root / "scripts/generate_ax_unicode.py"))["generate"]()
    assert generated == (root / "src/praxis/_ax_unicode.py").read_text()
    assert _clean_role("AX\u1c89\u1c8aB") == "AX B"
    assert _clean_role("AXTex\u200btField") == "AXTextField"
    assert _clean_role("AXΣΑΣ") == "AXΣΑΣ"


@pytest.mark.parametrize("route", ["mcp", "live", "insert", "instant", "routine"])
def test_managed_sessions_stop_before_client_delivery(tmp_path, monkeypatch, route):
    from praxis.providers.fake import FakeProvider
    from test_routines import app, send_plan

    as_brain_host(monkeypatch, "macos")
    monkeypatch.setenv("PRAXIS_MAPLE_SOCKET", "/fixture-no-authority")

    async def exercise():
        async with app(tmp_path, monkeypatch, mode="background") as client:
            session = client.session
            session.platform = "macos"
            if route in ("mcp", "live", "insert"):
                monkeypatch.setattr("praxis.server.session.get_provider", lambda *_: FakeProvider())
            if route in ("mcp", "live"):
                for case in CASES:
                    lines = [case["line"]]
                    if route == "mcp":
                        await session.call("act", lines=lines)
                    else:
                        await session.live_act(lines)
            elif route == "insert":
                await session.insert_answer("synthetic")
                if session.job:
                    await session.job
            elif route == "instant":
                await client.ask("scroll down")
            else:
                await client.register(send_plan())
                await client.ask()
            denials = [event for event in client.data("computer.safety.finished") if event.get("outcome") == "block"]
            assert len(denials) == (len(CASES) if route in ("mcp", "live") else 1)
            assert not client.commands and not session.acted and not client.data("confirm.request")

    asyncio.run(exercise())


@pytest.mark.parametrize("caps", [{"operation.v1.managed"}, {"operation.v2.managed"}, {"operation.v1", "operation.v9"}])
def test_unrecognized_operation_contract_never_downgrades(caps):
    from praxis.authority.contract import negotiate

    with pytest.raises(ValueError):
        negotiate(caps, False)
    assert negotiate({"operation.v1"}, True) == "managed/v1"
    assert negotiate(set(), False) == "local/v1"
