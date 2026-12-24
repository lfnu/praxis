"""Profile-bound sessions: a Praxis Profile becomes the session's policy.

Roadmap phase 4, item 1. A validated (and, where keys are trusted, verified)
profile turns into a ``SessionPolicy``:

- a capability the profile denies is refused;
- floor capabilities and the profile's ``confirmationRequired`` always ask;
- with ``denyByDefault`` (always true in v0alpha1) a named consequence the
  profile neither lists nor asks for is refused; ``effect.unknown`` asks;
- the session's mode must be one the profile allows.

A profile can only escalate a verdict (allow → confirm → deny). It never
turns a deny or a confirm into an allow.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .. import profiles
from ..safety.gate import Verdict
from .effects import FLOOR, UNKNOWN, Effect

RANK = {"allow": 0, "confirm": 1, "deny": 2}


def escalate(v: Verdict, action: str, why: str, note: bool = False) -> Verdict:
    """Raise `v` to `action` (never lower it). `note`: also add `why` to the
    reason when `v` is already at that level, so a question names it."""
    if RANK[action] < RANK[v.action] or (RANK[action] == RANK[v.action] and not note):
        return v
    reason = f"{v.reason}; {why}" if v.reason else why
    return Verdict(action, reason, v.risk, v.decision_ms, v.backend, fast=v.fast)


@dataclass
class SessionPolicy:
    profile_id: str = "none"
    provider_policy: str = "any"
    capabilities: frozenset[str] = frozenset()
    denied: frozenset[str] = frozenset()
    always_confirm: frozenset[str] = field(default_factory=lambda: frozenset(profiles.SAFETY_FLOOR))
    # Capabilities the profile names in confirmationRequired: permitted, asking.
    confirm_required: frozenset[str] = frozenset()
    allowed_modes: tuple[str, ...] = ("dry-run", "background", "drive", "guide")
    deny_by_default: bool = False
    verification: str = "none"  # verified | untrusted | unsigned | none

    @classmethod
    def from_profile(cls, path: str | Path, trusted: dict[str, str] | None = None) -> "SessionPolicy":
        """Load a profile file. Raises ProfileError when it is invalid, or
        when trusted keys are given and its signature does not verify."""
        report = profiles.validate_file(path, trusted)
        if report.errors or report.profile is None:
            raise profiles.ProfileError("; ".join(report.errors) or "profile did not load")
        status = report.signature
        if status == "invalid":
            raise profiles.ProfileError("profile signature is invalid")
        if trusted and status != "verified":
            raise profiles.ProfileError(f"profile signature is {status}; refusing to load it with trusted keys set")
        eff = profiles.effective_policy(report.profile)
        return cls(
            profile_id=f"{eff['id']}@{eff['version']}",
            provider_policy=report.profile.get("intelligence", {}).get("providerPolicy", "any"),
            capabilities=frozenset(eff["capabilities"]),
            denied=frozenset(eff["denied"]),
            always_confirm=frozenset(eff["alwaysConfirm"]) | frozenset(profiles.SAFETY_FLOOR),
            confirm_required=frozenset(report.profile.get("authority", {}).get("confirmationRequired", [])),
            allowed_modes=tuple(eff["allowedModes"]),
            deny_by_default=bool(report.profile.get("authority", {}).get("denyByDefault", True)),
            verification=status,
        )

    def check_routes(self, cfg, voice: bool = False) -> None:
        from ..safety.egress import is_local, stt_is_local

        if self.provider_policy not in ("hermon-only", "local-only"):
            return
        for kind, spec in (("provider", cfg.provider), ("decider", cfg.decider)):
            if self.provider_policy == "hermon-only":
                allowed = spec == ("hermon:qwen3:0.6b" if kind == "provider" else "structured:hermon:qwen3:0.6b")
            else:
                allowed = is_local(kind, spec, cfg)
            if not allowed:
                raise profiles.ProfileError(f"{kind} conflicts with {self.provider_policy}")
        if voice and (self.provider_policy == "hermon-only" or not stt_is_local(cfg.stt, cfg)):
            raise profiles.ProfileError("speech route conflicts with the profile")

    def check_mode(self, mode: str) -> str | None:
        if mode not in self.allowed_modes:
            return f"profile {self.profile_id} does not allow {mode} mode (allowed: {', '.join(self.allowed_modes)})"
        return None

    def apply(self, effect: Effect | None, v: Verdict) -> Verdict:
        if effect is None:
            return v
        cap = effect.capability
        if cap in self.denied:
            return escalate(v, "deny", f"profile {self.profile_id} denies {cap}")
        if cap in self.always_confirm or cap in FLOOR:
            permitted = cap in self.capabilities or cap in self.confirm_required or cap == UNKNOWN
            if self.deny_by_default and not permitted:
                return escalate(v, "deny", f"profile {self.profile_id} does not grant {cap}")
            return escalate(v, "confirm", f"{cap} always asks")
        if self.deny_by_default and cap not in self.capabilities:
            return escalate(v, "deny", f"profile {self.profile_id} does not grant {cap}")
        return v
