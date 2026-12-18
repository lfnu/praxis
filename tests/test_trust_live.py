"""Hermon-bound sessions and Secure Enclave approvals (MAPLE-NEXUS-004).

The offline tests always run. The live test runs only inside MAPLE's
`scripts/qualify-trust`, which starts real PostgreSQL, hermon-introspect,
maple-witnessd and maple-effectd and passes their coordinates in
GLIDE_TRUST_E2E (a JSON file path).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path

import pytest

from glide.authority import EnclaveApproverKey, Identity, MapleError
from glide.authority.setup import from_args, read_token
from glide.commands import parse_line
from glide.safety.gate import SafetyGate, Verdict


def test_identity_without_binding_sends_the_old_intent_fields():
    i = Identity("acme", "alice", "glide@mac", "s1")
    assert i.fields() == {"tenant": "acme", "principal": "alice", "agent": "glide@mac", "session": "s1"}
    assert Identity("a", "p", "g", "s", "b1").fields()["binding"] == "b1"


def test_token_file_must_be_private_and_well_formed(tmp_path):
    p = tmp_path / "token"
    p.write_text("hk_" + "a" * 64)
    p.chmod(0o644)
    with pytest.raises(MapleError, match="mode 600"):
        read_token(str(p))
    p.chmod(0o600)
    assert read_token(str(p)).startswith("hk_")
    p.write_text("not-a-key")
    with pytest.raises(MapleError, match="Hermon API key"):
        read_token(str(p))


def live() -> dict:
    path = os.environ.get("GLIDE_TRUST_E2E")
    if not path:
        pytest.skip("runs inside maple/scripts/qualify-trust")
    return json.loads(Path(path).read_text())


def args(cfg: dict, **over) -> argparse.Namespace:
    base = dict(
        profile=None,
        trusted_key=[],
        maple_socket=cfg["socket"],
        maple_tenant=None,
        maple_principal=None,
        maple_agent=cfg["agent"],
        hermon_token_file=cfg["token_file"],
    )
    base.update(over)
    return argparse.Namespace(**base)


def test_live_hermon_bound_session_approves_with_the_enclave():
    cfg = live()
    authority = from_args(args(cfg), cfg["data_dir"], "act")
    assert authority is not None and authority.identity is not None
    # Tenant and principal came from Hermon Infra, not from flags.
    assert (authority.identity.tenant, authority.identity.principal) == ("acme", "alice")
    assert authority.identity.binding
    assert isinstance(authority.approver, EnclaveApproverKey)
    assert authority.approver.public_hex.startswith("se-p256:")

    asked = []

    async def confirm(c, v):
        asked.append(v.reason)
        return True

    gate = SafetyGate(None, confirm=confirm, live=True)
    gate.authority = authority

    class Frame:
        jpeg = b"compose window, Send button focused"

    authority.observe(Frame())
    c = parse_line("press cmd+return")
    v = asyncio.run(gate.finalize(c, Verdict("confirm", "sends: cmd+return")))
    assert v.action == "allow", v.reason
    assert "MAPLE requires your approval for external.send" in asked[0]
    receipt = asyncio.run(authority.after(c, None))
    assert receipt["kind"] == "receipt" and receipt["body"]["outcome"] == "done"
    assert receipt["body"]["principal"] == "alice"
    Path(cfg["out"]).write_text(json.dumps({"receipt_seq": receipt["seq"]}))


def test_live_flags_cannot_override_hermon():
    cfg = live()
    with pytest.raises(MapleError, match="Hermon says this session is principal 'alice'"):
        from_args(args(cfg, maple_principal="mallory"), cfg["data_dir"], "act")
