"""Hermon-bound sessions and Secure Enclave approvals (MAPLE-NEXUS-004).

The offline tests always run. The live test runs only inside MAPLE's
`scripts/qualify-trust`, which starts real PostgreSQL, hermon-introspect,
maple-witnessd and maple-effectd and passes their coordinates in
PRAXIS_TRUST_E2E (a JSON file path).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path

import pytest

from praxis.authority import EnclaveApproverKey, Identity, MapleError
from praxis.authority.setup import from_args, read_token
from praxis.commands import parse_line
from praxis.safety.gate import SafetyGate, Verdict


def test_identity_without_binding_sends_the_old_intent_fields():
    i = Identity("acme", "alice", "praxis@mac", "s1")
    assert i.fields() == {"tenant": "acme", "principal": "alice", "agent": "praxis@mac", "session": "s1"}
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
    path = os.environ.get("PRAXIS_TRUST_E2E")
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


# --- attested approver keys (MAPLE-NEXUS-005 G2) -----------------------------


def test_enrollment_bytes_match_maple_and_hermon():
    import hashlib

    from praxis.authority.maple import canonical_json, enroll_pop_message

    device = {"platform_uuid": "U", "model": "M", "helper_sha256": "0" * 64}
    # The same pinned vector as hermon_auth::enroll and maple_kernel_effect::enrollment.
    text = '{"helper_sha256":"' + "0" * 64 + '","model":"M","platform_uuid":"U"}'
    assert canonical_json(device) == text.encode()
    digest = hashlib.sha256(text.encode()).hexdigest()
    assert enroll_pop_message("c", "o", "u", "se-p256:k", device) == (
        f"maple-approver-enroll-v1\nc\no\nu\nse-p256:k\n{digest}".encode()
    )


def test_attest_refuses_software_keys():
    from praxis.authority.maple import ApproverKey, MapleClient, attest

    class Soft:
        public_hex = "ab" * 32

    with pytest.raises(MapleError, match="only Secure Enclave keys"):
        attest(MapleClient("/tmp/none"), "hk_" + "a" * 64, Soft())
    assert ApproverKey  # imported for the public surface


def test_device_record_reads_this_mac():
    import sys

    from praxis.authority.maple import device_record

    if sys.platform != "darwin":
        pytest.skip("macOS only")
    d = device_record()
    assert set(d) == {"platform_uuid", "model", "helper_sha256"}
    assert len(d["helper_sha256"]) == 64


def test_live_attested_enrollment():
    """The real ceremony: Hermon's challenge, a proof by the Secure Enclave
    key, Hermon's certificate, the witness's countersignature."""
    cfg = live()
    from praxis.authority.maple import MapleClient, attest
    from praxis.authority.setup import load_approver

    key = load_approver(cfg["data_dir"])
    cert = attest(MapleClient(cfg["socket"]), read_token(cfg["token_file"]), key)
    assert cert["body"]["approver_key"] == key.public_hex
    assert cert["witness"]["sig"]
    Path(cfg["out"]).with_suffix(".cert.json").write_text(json.dumps(cert))
