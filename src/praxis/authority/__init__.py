"""Consequence authority for Praxis: effect classification, profile-bound
sessions and MAPLE grants (MAPLE-NEXUS-003 §4, §7).

Praxis keeps three authorities apart. Observation and interaction stay on the
user's machine. Consequence, the effects a line may cause in the world, is
named (``effects.classify``), checked against the session's profile
(``session.SessionPolicy``) and, when MAPLE is configured, granted by MAPLE's
consequence authority (CAP v1) as a single-use grant bound to the exact
intent and the observed screen state. Every layer can only escalate the
gate's verdict: MAPLE can require more than the local floor, never less.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import uuid
from dataclasses import dataclass, field
from typing import Any

from ..commands import Command
from ..safety.gate import Verdict
from .effects import Effect, classify
from .maple import ApproverKey, EnclaveApproverKey, MapleClient, MapleError, approval_message
from .session import SessionPolicy, escalate

__all__ = [
    "ApproverKey",
    "ConsequenceAuthority",
    "EnclaveApproverKey",
    "Effect",
    "Identity",
    "MapleClient",
    "MapleError",
    "SessionPolicy",
    "classify",
]


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class Identity:
    tenant: str
    principal: str
    agent: str
    session: str
    # MAPLE's binding of this session to a live Hermon Infra credential.
    # Identity-bound tenants refuse intents without it (MAPLE-NEXUS-004 §3).
    binding: str | None = None

    def fields(self) -> dict[str, str]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class Ticket:
    effect: Effect
    intent: dict[str, Any]
    intent_digest: str = ""
    challenge: str | None = None
    standing_secs: int = 0
    grant: dict[str, Any] | None = None
    redeemed: bool = False


@dataclass
class ConsequenceAuthority:
    policy: SessionPolicy = field(default_factory=SessionPolicy)
    maple: MapleClient | None = None
    identity: Identity | None = None
    approver: ApproverKey | EnclaveApproverKey | None = None
    state: str = sha256_hex(b"praxis/unobserved")
    records: list[dict[str, Any]] = field(default_factory=list)
    tickets: dict[int, Ticket] = field(default_factory=dict)

    def observe(self, frame: Any) -> None:
        """The observed state the next decisions rest on: a digest of the
        frame the model saw. Never the frame itself."""
        jpeg = getattr(frame, "jpeg", None)
        if isinstance(jpeg, (bytes, bytearray)) and jpeg:
            self.state = sha256_hex(bytes(jpeg))

    def _note(self, event: str, **kw: Any) -> None:
        self.records.append({"event": event, **kw})

    async def _call(self, request: dict[str, Any]) -> dict[str, Any]:
        assert self.maple is not None
        return await asyncio.to_thread(self.maple.call, request)

    async def before(self, cmd: Command, v: Verdict, live: bool) -> Verdict:
        """Before the user is asked: profile policy, then MAPLE's decision."""
        effect = classify(cmd, v)
        v = self.policy.apply(effect, v)
        if effect is None or v.action == "deny" or not live or self.maple is None or self.identity is None:
            return v
        args = json.dumps({"raw": cmd.raw, "args": cmd.args}, sort_keys=True, default=str).encode()
        intent = {
            "request_id": uuid.uuid4().hex,
            **self.identity.fields(),
            "profile": self.policy.profile_id,
            "capability": effect.capability,
            "target": effect.target or "unknown",
            "args_digest": sha256_hex(args),
            "pre_state_digest": self.state,
        }
        ticket = Ticket(effect, intent)
        try:
            r = await self._call({"op": "intend", "intent": intent})
        except MapleError as exc:
            self._note("unavailable", capability=effect.capability, error=str(exc))
            return escalate(v, "deny", f"MAPLE could not authorize {effect.capability}: {exc}")
        ticket.intent_digest = str(r.get("intent_digest", ""))
        decision = r.get("decision")
        self._note("decision", capability=effect.capability, decision=decision, reason=r.get("reason"))
        if decision == "grant" and isinstance(r.get("grant"), dict):
            ticket.grant = r["grant"]
        elif decision == "approval_required" and isinstance(r.get("challenge"), str):
            ticket.challenge = r["challenge"]
            ticket.standing_secs = int(r.get("standing_secs") or 0)
            v = escalate(v, "confirm", f"MAPLE requires your approval for {effect.capability}", note=True)
        else:
            return escalate(v, "deny", f"MAPLE denied {effect.capability}: {r.get('reason', 'no reason')}")
        self.tickets[id(cmd)] = ticket
        return v

    async def settle(self, cmd: Command, v: Verdict) -> Verdict:
        """After the user answered: approve with the user's key, then redeem
        the grant at the consequence boundary, right before the line runs."""
        ticket = self.tickets.get(id(cmd))
        if ticket is None:
            return v
        if v.action != "allow":
            self.tickets.pop(id(cmd), None)
            self._note("abandoned", capability=ticket.effect.capability)
            return v
        cap = ticket.effect.capability
        try:
            if ticket.grant is None:
                if not v.reason.endswith("(confirmed by user)") or self.approver is None:
                    raise MapleError("approval needs the user's own yes and an enrolled approver key")
                pre = ticket.intent["pre_state_digest"]
                sig = self.approver.sign(
                    approval_message(ticket.intent_digest, ticket.challenge or "", pre, ticket.standing_secs)
                )
                r = await self._call(
                    {
                        "op": "approve",
                        "challenge": ticket.challenge,
                        "approver_key": self.approver.public_hex,
                        "pre_state_digest": pre,
                        "signature": sig,
                    }
                )
                ticket.grant = r["grant"]
                self._note("approved", capability=cap)
            await self._call(
                {
                    "op": "redeem",
                    "grant_id": ticket.grant["grant_id"],
                    "intent_digest": ticket.intent_digest,
                    "pre_state_digest": self.state,
                }
            )
        except (MapleError, KeyError, TypeError) as exc:
            self.tickets.pop(id(cmd), None)
            self._note("refused", capability=cap, error=str(exc))
            return Verdict("deny", f"{v.reason}; MAPLE refused {cap}: {exc}", v.risk, v.decision_ms, v.backend)
        ticket.redeemed = True
        self._note("redeemed", capability=cap, grant_id=ticket.grant["grant_id"])
        return Verdict(
            "allow", f"{v.reason} (MAPLE grant {ticket.grant['grant_id'][:8]})", v.risk, v.decision_ms, v.backend
        )

    async def after(self, cmd: Command, error: str | None) -> dict[str, Any] | None:
        """Report what happened. The effect already happened (or not), so a
        failure here is recorded, never raised."""
        ticket = self.tickets.pop(id(cmd), None)
        if ticket is None or not ticket.redeemed or ticket.grant is None:
            return None
        outcome = "done" if error is None else ("interrupted" if "stop" in error.lower() else "failed")
        try:
            r = await self._call(
                {
                    "op": "report",
                    "grant_id": ticket.grant["grant_id"],
                    "outcome": outcome,
                    "post_state_digest": self.state,
                    "verified": False,
                    "detail": (error or "")[:500],
                }
            )
        except MapleError as exc:
            self._note("report_failed", capability=ticket.effect.capability, error=str(exc))
            return None
        receipt = r.get("receipt")
        self._note("receipt", capability=ticket.effect.capability, outcome=outcome, seq=(receipt or {}).get("seq"))
        return receipt
