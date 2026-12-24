"""Effect classification: from a gate verdict to a consequence capability.

The gate already knows *why* a line is risky ("sends: cmd+return", "target
is button \"Delete selected\"", "quits or closes: cmd+q"). This module names
the effect behind that reason with a Maple capability name, so the same
effect gets the same decision whatever button, shortcut or field triggers
it (docs/security/AUTHORITY-MODEL.md, phase 3).

Rule 4 of the authority model: when the effect cannot be named, it is
``effect.unknown``, which is on the floor and always asks.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ..commands import Command
from ..safety.gate import CLOSE_REASON, DEFENDER_REASON, SAFE_KEYS, SYSTEM_REASON, Verdict

UNKNOWN = "effect.unknown"

# Floor capabilities (mirrors praxis.profiles.SAFETY_FLOOR plus effect.unknown
# and maple-kernel-effect's FLOOR). A grant for these always needs a fresh
# human approval, wherever it comes from.
FLOOR = frozenset(
    {"app.quit", "credential.enter", "data.delete", "external.send", "payment.submit", "window.close", UNKNOWN}
)

# English-first vocabulary for naming the effect of a risky target. The
# gate's multilingual `risky()` decides *whether* a target is risky; a risky
# target none of these name is classified UNKNOWN (and asks).
_WORDS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "payment.submit",
        re.compile(r"\b(pay|payment|purchase|buy|checkout|check out|place order|transfer|wire)\b", re.I),
    ),
    ("credential.enter", re.compile(r"\b(password|passcode|sign in|log ?in|credential|2fa|one-time code)\b", re.I)),
    ("data.delete", re.compile(r"\b(delete|remove|trash|erase|discard|destroy|wipe|empty bin)\b", re.I)),
    ("external.send", re.compile(r"\b(send|submit|post|publish|share|reply|tweet|invite|upload)\b", re.I)),
    ("app.quit", re.compile(r"\bquit\b", re.I)),
    ("window.close", re.compile(r"\bclose\b", re.I)),
)


_ASKED = (" (confirmed by user)", " (not confirmed)", " (confirmations off)")


@dataclass(frozen=True)
class Effect:
    capability: str
    target: str
    reason: str

    @property
    def floor(self) -> bool:
        return self.capability in FLOOR


def name_target(text: str) -> str | None:
    for capability, rx in _WORDS:
        if rx.search(text):
            return capability
    return None


def classify(cmd: Command, verdict: Verdict) -> Effect | None:
    """The consequence behind a verdict, or None for interaction only.

    Unqualified activation, writing, shortcuts and pointer gestures can have
    an external effect even if a risk scorer allowed them. Only navigation
    and non-acting commands have no consequence contract here.
    """
    asked = any(verdict.reason.endswith(s) for s in _ASKED)
    if verdict.action == "allow" and not asked:
        key = cmd.args.get("key")
        if cmd.verb == "press" and set(cmd.args["keys"]) <= SAFE_KEYS:
            return None
        if cmd.verb == "hold" and (cmd.args.get("modifier") or key in SAFE_KEYS):
            return None
        if cmd.verb == "release" and key not in {"mouse", "all"}:
            return None
        if cmd.verb not in {
            "move",
            "scroll",
            "el_focus",
            "click",
            "double",
            "drag",
            "el_press",
            "el_type",
            "type",
            "press",
            "hold",
            "release",
            "open",
            "copy",
        }:
            return None
        return Effect(UNKNOWN, cmd.verb, "unqualified activation or write")
    reason = verdict.reason
    for suffix in _ASKED:
        reason = reason.removesuffix(suffix)
    target = cmd.verb  # Raw text and untrusted labels stay off the CAP socket.
    if reason.startswith("deletes:"):
        return Effect("data.delete", target, reason)
    if reason.startswith("sends:") or "where Return may send" in reason:
        return Effect("external.send", target, reason)
    if reason.startswith(CLOSE_REASON):
        keys = reason.split(":", 1)[-1]
        return Effect("app.quit" if re.search(r"(^|\+)q\b", keys.strip()) else "window.close", target, reason)
    if reason.startswith(SYSTEM_REASON):
        return Effect("system.settings", target, reason)
    if reason.startswith(DEFENDER_REASON):
        return Effect("system.security", target, reason)
    if reason.startswith("dangerous shell text"):
        return Effect("shell.execute", target, reason)
    if "another Praxis agent" in reason:
        return Effect("agent.spawn", target, reason)
    if reason.startswith("target is "):
        described = reason[len("target is ") :]
        return Effect(name_target(described) or UNKNOWN, target, reason)
    return Effect(UNKNOWN, target, reason)
