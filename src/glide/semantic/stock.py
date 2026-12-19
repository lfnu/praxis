"""Receiving desk. Only fixture data ever crosses this adapter."""

from __future__ import annotations

import asyncio
import json
import re
import sqlite3
import subprocess
import uuid
from contextlib import closing
from dataclasses import asdict, dataclass
from pathlib import Path

from ..authority import ConsequenceAuthority, Effect, Operation, sha256_hex
from ..authority.maple import canonical_json
from ..providers import Message, ProviderError
from ..safety.gate import SafetyGate, Verdict
from ..safety.killswitch import KillSwitch
from ..world import DigitalWorld, ObjectState, Reference, Stale

PACK = "ab6424eefbc00658d71911638c5a386d1758a0a02efe1c767b88c09b8439a4ce"
SUITE = "2c6137eaaecbb952d2840b7b961f0ad1c5a6e0faedd28d9848bdf382b491f344"
TARGET = "receiving/bin-A"
CAP = "inventory.adjust"
VERSION = "0.1.0"
DEFAULT_INTENT = "Prepare an inventory adjustment for twelve units, validate the change against the relevant policy, show me the result, and apply it after my approval."


def resolve(text: str) -> int:
    """Bounded R0 grammar. Refuse trailing instructions, multiple quantities and partial speech."""
    normalized = " ".join(text.casefold().split())
    match = re.fullmatch(
        r"(?:receive|prepare an inventory adjustment for) (twelve|[1-9][0-9]?) units?(?:, validate the change against the relevant policy, show me the result, and apply it after my approval)?[.]?",
        normalized,
    )
    if not match:
        raise ValueError("Specify one receipt, for example 'receive 12 units'.")
    return 12 if match[1] == "twelve" else int(match[1])


@dataclass(frozen=True)
class Qualification:
    knowledge_version: str
    suite: str
    record: str

    def expected(self, stock: int, units: int) -> int:
        # The pinned KIR suite enumerates the full accepted domain.
        if self.knowledge_version != PACK or self.suite != SUITE or not re.fullmatch("[0-9a-f]{64}", self.record):
            raise ValueError("unqualified policy")
        if stock != 40 or type(units) is not int or not 1 <= units <= 20:
            raise ValueError("outside qualified receiving policy")
        return stock + units


def qualify(kni: Path, root: Path) -> Qualification:
    def run(command):
        return subprocess.run(
            [kni.resolve(), command, root.resolve()], check=True, capture_output=True, env={}, timeout=10, text=True
        ).stdout

    descriptor = json.loads(run("compile"))
    if (descriptor.get("pack_id"), descriptor.get("pack_version"), descriptor.get("knowledge_version")) != (
        CAP,
        VERSION,
        PACK,
    ):
        raise ValueError("wrong Hermon pack")
    output = run("verify")

    def field(key):
        matches = re.findall(rf"^{key} +([^\s]+)$", output, re.M)
        if len(matches) != 1:
            raise ValueError("malformed qualification record")
        return matches[0]

    if field("cases") != "25/25" or field("pack") != CAP or field("version") != VERSION:
        raise ValueError("incomplete qualification")
    result = Qualification(field("knowledge version"), field("suite digest"), field("record digest"))
    result.expected(40, 1)
    return result


async def proposal(provider, units: int, stop: KillSwitch) -> int:
    if stop.stopped:
        raise InterruptedError("stopped")
    messages = [
        Message(
            "system",
            'Convert the request to JSON. No reasoning. Copy the integer exactly. Output only {"capability":"inventory.adjust","version":"0.1.0","input":{"units":N}} replacing N with the requested number. /no_think',
        ),
        Message("user", f"Prepare an inventory adjustment for {units} units. /no_think"),
    ]

    async def complete():
        return "".join([d async for d in provider.stream(messages, max_tokens=100)])

    task = asyncio.create_task(complete())
    try:
        async with asyncio.timeout(30):
            while not task.done():
                if stop.stopped:
                    raise InterruptedError("stopped during inference")
                await asyncio.wait({task}, timeout=0.025)
            if stop.stopped:
                raise InterruptedError("stopped before proposal")
            obj, _ = provider.sdk.parse_proposal(
                task.result(),
                CAP,
                VERSION,
                lambda arg: (
                    set(arg) == {"units"} and type(arg["units"]) is int and arg["units"] == units and 1 <= units <= 20
                ),
            )
            return obj["input"]["units"]
    except provider.sdk.GatewayError:
        raise ProviderError("Hermon proposal does not match the resolved receipt") from None
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


@dataclass(frozen=True)
class Bin:
    stock: int
    revision: int
    active: bool

    def digest(self):
        return sha256_hex(canonical_json(asdict(self)))


@dataclass(frozen=True)
class Plan:
    effect_id: str
    target: Reference
    before: Bin
    units: int
    expected: Bin
    evidence: Qualification

    def operation(self) -> Operation:
        return Operation(Effect(CAP, TARGET, "stock receipt"), canonical_json(asdict(self)))


class ReceivingDesk:
    """A single synthetic bin with transactional effect deduplication.

    A fresh connection reads the result. Closing and reopening the application
    does not discard committed IDs. No mode writes outside this fixture.
    """

    def __init__(self, path: Path):
        self.path = path
        self.world = DigitalWorld()
        with closing(sqlite3.connect(path)) as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS bin(id INTEGER PRIMARY KEY CHECK(id=1), stock INTEGER, revision INTEGER, active INTEGER);
            INSERT OR IGNORE INTO bin VALUES(1,40,1,1);
            CREATE TABLE IF NOT EXISTS effects(id TEXT PRIMARY KEY, args TEXT, result TEXT, grant_id TEXT);
            """)

    @staticmethod
    def _bin(db):
        stock, rev, active = db.execute("SELECT stock,revision,active FROM bin WHERE id=1").fetchone()
        return Bin(stock, rev, bool(active))

    def read(self):
        with closing(sqlite3.connect(self.path, timeout=1)) as db:
            return self._bin(db)

    def observe(self):
        state = self.read()
        self.world.update(
            {
                "workspace": ObjectState("application", "", "receiving"),
                TARGET: ObjectState(
                    "document", "workspace", state.digest(), enabled=state.active, focused=state.active
                ),
            },
            self.world.clock(),
        )
        return self.world.objects[TARGET][0], state

    def compile(self, ref: Reference, units: int, policy: Qualification) -> Plan:
        self.world.resolve(ref)
        current, state = self.observe()
        if ref != current or not state.active:
            raise Stale("wrong bin or human takeover")
        return Plan(
            uuid.uuid4().hex,
            ref,
            state,
            units,
            Bin(policy.expected(state.stock, units), state.revision + 1, True),
            policy,
        )

    def reconcile(self, plan: Plan) -> bool:
        with closing(sqlite3.connect(self.path, timeout=1)) as db:
            db.execute("BEGIN")
            row = db.execute("SELECT args,result FROM effects WHERE id=?", (plan.effect_id,)).fetchone()
            if row is None:
                return False
            if (
                row != (sha256_hex(plan.operation().arguments), plan.expected.digest())
                or self._bin(db) != plan.expected
            ):
                raise Stale("committed effect conflicts with observed state")
            return True

    def _commit(self, plan: Plan, grant_id: str, stop: KillSwitch):
        with closing(sqlite3.connect(self.path, timeout=1)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            state = self._bin(db)
            if state != plan.before or not state.active or stop.stopped:
                raise Stale("paused before commit")
            db.execute(
                "INSERT INTO effects VALUES(?,?,?,?)",
                (plan.effect_id, sha256_hex(plan.operation().arguments), plan.expected.digest(), grant_id),
            )
            changed = db.execute(
                "UPDATE bin SET stock=stock+?,revision=revision+1 WHERE id=1 AND revision=? AND active=1",
                (plan.units, plan.before.revision),
            ).rowcount
            if changed != 1 or self._bin(db) != plan.expected or stop.stopped:
                raise Stale("effect did not match the preview")

    async def apply(self, plan: Plan, authority: ConsequenceAuthority, approve, stop: KillSwitch) -> dict:
        if authority.current_state is not None or authority.tickets:
            raise PermissionError("another operation owns this authority")
        if stop.stopped or self.reconcile(plan):
            raise Stale("stopped or already committed, reconcile without resending")
        if not authority.maple or not authority.identity or authority.policy.check_mode("background"):
            raise PermissionError("managed receipt needs MAPLE and an allowed profile")
        self.world.resolve(plan.target, max_age=30)
        ref, state = self.observe()
        if state != plan.before:
            raise Stale("preview state changed")
        expected = Bin(plan.evidence.expected(state.stock, plan.units), state.revision + 1, True)
        if ref != plan.target or state != plan.before or not state.active or expected != plan.expected:
            raise Stale("preview no longer matches this bin")
        op = plan.operation()
        authority.state = state.digest()

        def fresh():
            if stop.stopped:
                return ""
            try:
                self.world.resolve(ref, max_age=30)
                return self.read().digest()
            except (Stale, sqlite3.Error):
                return ""

        authority.current_state = fresh

        async def review(_, verdict):
            ticket = authority.tickets.get(id(op))
            if not ticket or not ticket.challenge or fresh() != state.digest():
                return False
            async with asyncio.timeout(30):
                return await approve(plan)

        gate = SafetyGate(live=True, confirm=review)
        gate.authority = authority
        try:
            answer = await gate.review(op, Verdict("confirm", "inventory write"))
            ticket = authority.tickets.get(id(op))
            if answer.action != "allow" or not ticket or not ticket.redeemed or not ticket.grant:
                raise PermissionError(answer.reason)
            authority.begin_dispatch(op)
            try:
                self._commit(plan, ticket.grant["grant_id"], stop)
            except ConnectionError:
                # Losing a reply says nothing about whether the write committed.
                if not self.reconcile(plan):
                    raise Stale("response lost, manual reconciliation required") from None
            if not self.reconcile(plan):
                raise Stale("no independently verified effect")
            authority.state = plan.expected.digest()
            receipt = await authority.after(op, None, verified=True)
            body = (receipt or {}).get("body", {})
            if (
                not receipt
                or body.get("grant_id") != ticket.grant["grant_id"]
                or body.get("intent_digest") != ticket.intent_digest
                or body.get("verified") is not True
                or body.get("post_state_digest") != authority.state
                or body.get("outcome") != "done"
            ):
                raise Stale("committed with missing evidence, reconcile without replay")
            return receipt
        finally:
            authority.current_state = None
            pending = authority.tickets.pop(id(op), None)
            # Unknown execution outcomes must remain unresolved at MAPLE.
            # Only report interrupted when absence of a commit is observed.
            if pending and pending.redeemed and not self.reconcile(plan):
                authority.tickets[id(op)] = pending
                await authority.after(op, "stopped before commit")
