"""Consequence authority: effect classification, profile-bound sessions and
MAPLE grants (docs/ecosystem/CONSEQUENCE-AUTHORITY.md).

The end-to-end tests at the bottom drive the real `maple-effectd` from the
MAPLE repository when it is built (MAPLE_EFFECTD, or ../maple/target/debug);
they are skipped otherwise. Everything else is offline.
"""

from __future__ import annotations

import asyncio
import itertools
import json
import os
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import pytest

from praxis.authority import (
    ApproverKey,
    ConsequenceAuthority,
    Identity,
    MapleClient,
    MapleError,
    SessionPolicy,
    classify,
)
from praxis.authority.effects import UNKNOWN
from praxis.authority.session import RANK
from praxis.commands import parse_line
from praxis.safety.gate import SafetyGate, Verdict

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "profiles/reference/research-assistant.praxis.toml"


def cmd(line: str = "press cmd+return"):
    return parse_line(line)


# --- effect classification -------------------------------------------------


@pytest.mark.parametrize(
    "reason,capability",
    [
        ("sends: cmd+return", "external.send"),
        ('the focused element is text area "Message", where Return may send', "external.send"),
        ("deletes: cmd+delete", "data.delete"),
        ("quits or closes: cmd+q", "app.quit"),
        ("quits or closes: cmd+w", "window.close"),
        ('target is button "Pay now"', "payment.submit"),
        ('target is button "Delete selected"', "data.delete"),
        ('target is button "Submit"', "external.send"),
        ('target is text field "Password"', "credential.enter"),
        ('target is button "Bestätigen"', UNKNOWN),
        ("risk 0.91 >= 0.6", UNKNOWN),
        ("no usable risk score: local", UNKNOWN),
        ("opens Run or locks the PC: win+r", "system.settings"),
        ("dangerous shell text", "shell.execute"),
    ],
)
def test_classify_names_the_effect(reason, capability):
    effect = classify(cmd(), Verdict("confirm", reason))
    assert effect is not None and effect.capability == capability


def test_plain_allowed_interaction_has_no_consequence():
    assert classify(cmd("press space"), Verdict("allow", "")).capability == UNKNOWN
    assert classify(cmd("press space"), Verdict("allow", "fast path: x", fast=True)).capability == UNKNOWN
    assert classify(cmd("press down"), Verdict("allow")) is None


def test_confirmed_line_keeps_its_effect():
    e = classify(cmd(), Verdict("allow", "sends: cmd+return (confirmed by user)"))
    assert e is not None and e.capability == "external.send"


# --- profile-bound sessions ------------------------------------------------


def test_research_profile_becomes_session_policy():
    p = SessionPolicy.from_profile(RESEARCH)
    assert p.profile_id == "org.lfnu.reference.research-assistant@0.1.0"
    assert p.verification == "unsigned"
    assert "account.settings" in p.denied
    assert p.check_mode("drive") and not p.check_mode("background")

    def act(reason, action="confirm"):
        v = Verdict(action, reason)
        return p.apply(classify(cmd(), v), v).action

    assert act("sends: cmd+return") == "confirm"  # confirmationRequired + floor
    assert act("deletes: cmd+delete") == "deny"  # floor, not granted: deny by default
    assert act('target is button "Pay now"') == "deny"
    assert act("risk 0.9 >= 0.6") == "confirm"  # unknown effects ask, never silently deny
    assert act("opens Run or locks the PC: win+r") == "deny"


def test_profile_only_escalates():
    """Property: for every effect and starting verdict, the profile never
    lowers the verdict (authority model rule 2/3)."""
    p = SessionPolicy.from_profile(RESEARCH)
    reasons = [
        "sends: x",
        "deletes: x",
        "quits or closes: cmd+q",
        'target is button "Pay"',
        "risk 1 >= 0.6",
        "dangerous shell text",
    ]
    for reason, action in itertools.product(reasons, ["allow", "confirm", "deny"]):
        v = Verdict(action, reason + (" (confirmed by user)" if action == "allow" else ""))
        out = p.apply(classify(cmd(), v), v)
        assert RANK[out.action] >= RANK[v.action], (reason, action, out)


def test_signed_profile_needs_matching_trusted_key(tmp_path):
    from praxis import profiles

    priv, pub = profiles.new_keypair()
    target = tmp_path / "r.praxis.toml"
    shutil.copy(RESEARCH, target)
    record = profiles.sign(profiles.load(target), priv, "org.lfnu")
    profiles.signature_path(target).write_text(json.dumps(record))
    assert SessionPolicy.from_profile(target, {"org.lfnu": pub}).verification == "verified"
    _, other = profiles.new_keypair()
    with pytest.raises(profiles.ProfileError):
        SessionPolicy.from_profile(target, {"org.lfnu": other})
    # A tampered profile with a signature next to it is refused even without trusted keys.
    target.write_text(target.read_text().replace("Research Assistant", "Research  Assistant"))
    with pytest.raises(profiles.ProfileError):
        SessionPolicy.from_profile(target, {"org.lfnu": pub})


# --- gate integration with a fake MAPLE ------------------------------------


class FakeMaple:
    """A scripted CAP server on a Unix socket."""

    def __init__(self, decision="grant", approve_ok=True, redeem_ok=True):
        self.dir = tempfile.mkdtemp(prefix="gm", dir="/tmp")
        self.path = os.path.join(self.dir, "s")
        self.calls: list[dict] = []
        self.decision, self.approve_ok, self.redeem_ok = decision, approve_ok, redeem_ok
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.bind(self.path)
        self.sock.listen()
        threading.Thread(target=self._serve, daemon=True).start()

    def grant(self, key):
        return {
            "grant_id": key * 32,
            "expires_at": int(time.time()) + 30,
            "intent_digest": "d" * 64,
            **{k: self.intent[k] for k in ("tenant", "principal", "agent", "capability", "target")},
        }

    def _answer(self, req):
        op = req["op"]
        if op == "hello":
            return {"protocol": "maple-cap-v1", "runtime_key": "00", "policy_revision": "0" * 64, "head": {}}
        if op == "intend":
            self.intent = req["intent"]
            r = {"decision": self.decision, "intent_digest": "d" * 64, "reason": "scripted"}
            if self.decision == "grant":
                r["grant"] = self.grant("g")
            if self.decision == "approval_required":
                r |= {"challenge": "c" * 32, "standing_secs": 0}
            return r
        if op == "approve":
            return {"grant": self.grant("a")} if self.approve_ok else None
        if op == "redeem":
            return {"grant_id": req["grant_id"]} if self.redeem_ok else None
        if op == "report":
            return {"receipt": {"seq": 7}}
        return None

    def _serve(self):
        while True:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                return
            with conn:
                data = b""
                while not data.endswith(b"\n"):
                    data += conn.recv(65536)
                req = json.loads(data)
                self.calls.append(req)
                out = self._answer(req)
                body = {"ok": True, **out} if out is not None else {"ok": False, "error": "scripted refusal"}
                conn.sendall(json.dumps(body).encode() + b"\n")

    def close(self):
        self.sock.close()
        shutil.rmtree(self.dir, ignore_errors=True)


def gate_with(authority, answer=True):
    asked = []

    async def confirm(c, v):
        asked.append(v.reason)
        return answer

    g = SafetyGate(None, confirm=confirm, live=True)
    g.authority = authority
    return g, asked


def authority_for(fake, tmp_path, policy=None):
    a = ConsequenceAuthority(policy=policy or SessionPolicy(), maple=MapleClient(fake.path))
    a.state = "b" * 64
    a.identity = Identity("acme", "alice", "praxis@test", "s1")
    a.approver = ApproverKey.load_or_create(tmp_path / "approver.key")
    return a


def run(coro):
    return asyncio.run(coro)


def test_grant_path_redeems_then_reports(tmp_path):
    fake = FakeMaple("grant")
    try:
        a = authority_for(fake, tmp_path)
        g, asked = gate_with(a)
        c = cmd()
        v = run(g.finalize(c, Verdict("confirm", "sends: cmd+return")))
        assert v.action == "allow" and "MAPLE grant" in v.reason
        assert asked, "the local floor still asks when MAPLE grants (CAP-12)"
        run(a.after(c, None))
        assert [r["op"] for r in fake.calls] == ["intend", "redeem", "report"]
        assert fake.calls[0]["intent"]["capability"] == "external.send"
        assert fake.calls[2]["outcome"] == "done"
    finally:
        fake.close()


def test_maple_can_require_more_than_the_floor(tmp_path):
    """Local and MAPLE approval survive the legacy flag."""
    fake = FakeMaple("approval_required")
    try:
        a = authority_for(fake, tmp_path)
        g, asked = gate_with(a)
        g.confirmations = False
        v = run(g.finalize(cmd(), Verdict("confirm", "sends: cmd+return")))
        assert asked and "MAPLE requires your approval" in asked[0]
        assert v.action == "allow"
        approve = next(r for r in fake.calls if r["op"] == "approve")
        assert approve["approver_key"] == a.approver.public_hex and len(approve["signature"]) == 128
    finally:
        fake.close()


def test_user_no_means_no_approval_is_sent(tmp_path):
    fake = FakeMaple("approval_required")
    try:
        a = authority_for(fake, tmp_path)
        g, _ = gate_with(a, answer=False)
        v = run(g.finalize(cmd(), Verdict("confirm", "sends: cmd+return")))
        assert v.action == "deny"
        assert [r["op"] for r in fake.calls] == ["intend"]
    finally:
        fake.close()


@pytest.mark.parametrize(
    "fake_kw", [{"decision": "deny"}, {"redeem_ok": False}, {"decision": "approval_required", "approve_ok": False}]
)
def test_maple_refusals_deny(tmp_path, fake_kw):
    fake = FakeMaple(**fake_kw)
    try:
        g, _ = gate_with(authority_for(fake, tmp_path))
        assert run(g.finalize(cmd(), Verdict("confirm", "sends: cmd+return"))).action == "deny"
    finally:
        fake.close()


def test_unreachable_maple_fails_closed(tmp_path):
    a = ConsequenceAuthority(
        state="a" * 64, maple=MapleClient("/tmp/no-such-maple-socket"), identity=Identity("t", "p", "a", "s")
    )
    g, asked = gate_with(a)
    v = run(g.finalize(cmd(), Verdict("confirm", "sends: cmd+return")))
    assert v.action == "deny" and "MAPLE could not authorize" in v.reason and not asked


def test_interaction_lines_never_call_maple(tmp_path):
    fake = FakeMaple("grant")
    try:
        g, asked = gate_with(authority_for(fake, tmp_path))
        assert run(g.finalize(cmd("press down"), Verdict("allow"))).action == "allow"
        assert fake.calls == [] and asked == []
    finally:
        fake.close()


def test_dry_run_never_calls_maple(tmp_path):
    fake = FakeMaple("grant")
    try:
        g, _ = gate_with(authority_for(fake, tmp_path))
        g.live = False
        assert run(g.finalize(cmd(), Verdict("confirm", "sends: cmd+return"))).action == "confirm"
        assert fake.calls == []
    finally:
        fake.close()


def test_no_authority_is_the_shipping_gate():
    g = SafetyGate(None, live=False)
    assert g.authority is None
    assert run(g.finalize(cmd(), Verdict("confirm", "sends: cmd+return"))).action == "confirm"


# --- end to end with the real maple-effectd --------------------------------


def effectd() -> str | None:
    for candidate in (os.environ.get("MAPLE_EFFECTD"), str(ROOT.parent / "maple/target/debug/maple-effectd")):
        if candidate and os.access(candidate, os.X_OK):
            return candidate
    return None


@pytest.fixture
def maple(tmp_path):
    exe = effectd()
    if exe is None:
        pytest.skip("maple-effectd is not built (cargo build -p maple-kernel-effect in ../maple)")
    work = Path(tempfile.mkdtemp(prefix="gme", dir="/tmp"))
    os.chmod(work, 0o700)
    approver = ApproverKey.load_or_create(work / "approver.key")
    runtime_pub = subprocess.check_output([exe, "keygen", str(work / "runtime.key")], text=True).strip()
    witness_pub = subprocess.check_output([exe, "keygen", str(work / "witness.key")], text=True).strip()
    rule = {"mode": "approval", "fresh_secs": 60}
    policy = {
        "label": "praxis-e2e",
        "grant_ttl_secs": 30,
        "tenants": {
            "acme": {
                "profiles": ["org.lfnu.reference.research-assistant@0.1.0"],
                "principals": {
                    "alice": {
                        "approver_keys": [approver.public_hex],
                        "capabilities": {
                            "external.send": rule,
                            "effect.unknown": rule,
                            "data.delete": {"mode": "deny"},
                        },
                        "agents": {
                            "praxis@test": {
                                "capabilities": ["external.send", "effect.unknown", "data.delete"],
                                "expires_at": int(time.time()) + 3600,
                            }
                        },
                    }
                },
            }
        },
    }
    (work / "policy.json").write_text(json.dumps(policy))
    sock, admin = work / "agent.sock", work / "admin.sock"
    proc = subprocess.Popen(
        [
            exe,
            "serve",
            "--policy",
            str(work / "policy.json"),
            "--ledger",
            str(work / "ledger.jsonl"),
            "--key",
            str(work / "runtime.key"),
            "--socket",
            str(sock),
            "--admin-socket",
            str(admin),
        ],
        stderr=subprocess.PIPE,
        text=True,
    )
    for _ in range(100):
        if sock.exists() and admin.exists():
            break
        time.sleep(0.05)
    a = ConsequenceAuthority(
        policy=SessionPolicy.from_profile(RESEARCH),
        maple=MapleClient(sock),
        identity=Identity("acme", "alice", "praxis@test", "s-e2e"),
        approver=approver,
    )
    try:
        yield {
            "exe": exe,
            "work": work,
            "authority": a,
            "runtime_pub": runtime_pub,
            "witness_pub": witness_pub,
            "admin": admin,
            "proc": proc,
        }
    finally:
        proc.terminate()
        proc.wait(timeout=5)
        shutil.rmtree(work, ignore_errors=True)


def test_e2e_send_with_fresh_approval_then_witnessed_receipt(maple):
    a = maple["authority"]
    g, asked = gate_with(a)

    class Frame:
        jpeg = b"mail compose window with Send button"

    a.observe(Frame())
    c = cmd()
    v = run(g.finalize(c, Verdict("confirm", "sends: cmd+return")))
    assert v.action == "allow", v.reason
    assert "MAPLE requires your approval for external.send" in asked[0]
    receipt = run(a.after(c, None))
    assert receipt["kind"] == "receipt" and receipt["body"]["outcome"] == "done"
    assert receipt["body"]["capability"] == "external.send"

    # Deny by policy, and the profile's own deny-by-default, never reach the user.
    v = run(g.finalize(cmd("press cmd+delete"), Verdict("confirm", "deletes: cmd+delete")))
    assert v.action == "deny" and "does not grant data.delete" in v.reason

    exe, work = maple["exe"], maple["work"]
    out = subprocess.check_output(
        [
            exe,
            "witness",
            "--ledger",
            str(work / "ledger.jsonl"),
            "--runtime-pub",
            maple["runtime_pub"],
            "--key",
            str(work / "witness.key"),
            "--checkpoints",
            str(work / "cps.jsonl"),
        ],
        text=True,
    )
    assert out.startswith("witnessed")
    out = subprocess.check_output(
        [
            exe,
            "verify",
            "--ledger",
            str(work / "ledger.jsonl"),
            "--runtime-pub",
            maple["runtime_pub"],
            "--witness-pub",
            maple["witness_pub"],
            "--checkpoints",
            str(work / "cps.jsonl"),
        ],
        text=True,
    )
    assert "1 receipts" in out, out


def test_e2e_screen_change_and_revocation(maple):
    a = maple["authority"]
    g, _ = gate_with(a)

    class Frame:
        def __init__(self, b):
            self.jpeg = b

    a.observe(Frame(b"before"))
    c = cmd()
    asked_then_changed = False

    async def confirm(c_, v_):
        nonlocal asked_then_changed
        a.observe(Frame(b"a different window took focus while the user read the question"))
        asked_then_changed = True
        return True

    g.confirm = confirm
    v = run(g.finalize(c, Verdict("confirm", "sends: cmd+return")))
    assert asked_then_changed and v.action == "deny" and "observed state changed" in v.reason

    # Revoke this Praxis's delegation on the admin socket: the next intent is denied.
    admin = MapleClient(maple["admin"])
    admin.call({"op": "revoke", "tenant": "acme", "principal": "alice", "agent": "praxis@test", "reason": "test"})
    g.confirm = None
    a.observe(Frame(b"x"))
    v = run(g.finalize(cmd(), Verdict("confirm", "sends: cmd+return")))
    assert v.action == "deny" and "agent revoked" in v.reason
    # The agent socket cannot revoke.
    with pytest.raises(MapleError, match="admin operation"):
        a.maple.call({"op": "revoke", "tenant": "acme", "principal": "alice"})


@pytest.mark.parametrize("line", ["click 2 4", "press return", 'type "private note"', "hold mouse", "press space"])
def test_allowed_activation_still_needs_authority(tmp_path, line):
    fake = FakeMaple("deny")
    try:
        g, asked = gate_with(authority_for(fake, tmp_path))
        assert run(g.finalize(cmd(line), Verdict("allow"))).action == "deny"
        intent = fake.calls[0]["intent"]
        assert intent["capability"] == UNKNOWN and not asked
        assert line not in json.dumps(intent)
    finally:
        fake.close()


@pytest.mark.parametrize("change", ["expired", "principal", "argument", "state", "missing", "mismatch"])
def test_recheck_grant_at_boundary(tmp_path, change):
    fake = FakeMaple()
    try:
        a = authority_for(fake, tmp_path)
        c = cmd()
        v = run(a.before(c, Verdict("confirm", "sends: x"), True))
        assert v.action == "confirm"
        grant = a.tickets[id(c)].grant
        if change == "expired":
            grant["expires_at"] = 0
        elif change == "principal":
            grant["principal"] = "bob"
        elif change == "argument":
            c.args["keys"].append("w")
        elif change == "missing":
            a.current_state = lambda: ""
        elif change == "mismatch":
            fake._answer = lambda _: {"grant_id": "wrong"}
        else:
            a.current_state = lambda: "f" * 64
        assert run(a.settle(c, Verdict("allow", "(confirmed by user)"))).action == "deny"
        assert not a.tickets
    finally:
        fake.close()


def test_no_fallback_with_incomplete_identity():
    from praxis.authority.setup import from_args
    from types import SimpleNamespace

    with pytest.raises(MapleError):
        from_args(SimpleNamespace(hermon_token_file="unused"), ".", "drive")
    a = ConsequenceAuthority(maple=MapleClient("/no-socket"))
    assert run(a.before(cmd("click 2 4"), Verdict("allow"), True)).action == "deny"


def test_managed_wire_refuses_before_dispatch(monkeypatch):
    from praxis.config import Config
    from praxis.server.dispatch import WireGate
    from praxis.server.session import Session

    monkeypatch.setenv("PRAXIS_MAPLE_SOCKET", "/unused")
    s = Session(Config(decider="fake"))
    try:
        s.mode = "background"
        s.cmd_id = "test"
        g = WireGate(s, None)
        v = run(g.finalize(cmd("click 2 4"), Verdict("allow")))
        assert v.action == "deny" and "identity" in v.reason
    finally:
        s.tasks.close()


def test_boundary_consumes_grant_only_once(tmp_path):
    fake = FakeMaple("grant")
    try:
        authority = authority_for(fake, tmp_path)
        gate, _ = gate_with(authority)
        c = cmd("click 2 4")
        assert run(gate.finalize(c, Verdict("allow"))).action == "allow"
        who = authority.identity
        authority.identity = Identity("acme", "alice", "praxis@test", "other-session")
        with pytest.raises(MapleError, match="identity changed"):
            authority.begin_dispatch(c)
        authority.identity = who
        authority.begin_dispatch(c)
        with pytest.raises(MapleError, match="replayed"):
            authority.begin_dispatch(c)
        run(authority.after(c, None))
        with pytest.raises(MapleError, match="missing redeemed"):
            authority.begin_dispatch(c)
    finally:
        fake.close()
