"""Praxis SDK preview for offline ATHENA fixtures. No network, execution or write path.

The caller pins the campus public key and expected identity out of band.
A verified snapshot is for display only. It carries no execution grants.
"""

from dataclasses import dataclass
import json
import re

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


@dataclass(frozen=True)
class Scope:
    tenant: str
    subject: str
    course: str
    mission: str


@dataclass(frozen=True)
class Snapshot:
    scope: Scope
    revision: int
    cursor: int
    expires: int


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate field")
    return result


def read_snapshot(
    payload: bytes,
    signature: bytes,
    *,
    campus_key: Ed25519PublicKey,
    expected: Scope,
    now: int,
    previous: Snapshot | None = None,
) -> Snapshot:
    """Verify a short-lived, signed read-only snapshot. A revision change requires reconciliation."""
    if len(payload) > 4096:
        raise ValueError("oversized snapshot")
    campus_key.verify(signature, payload)
    doc = json.loads(payload.decode("utf-8"), object_pairs_hook=_unique)
    names = ("tenant", "subject", "course", "mission")
    if not isinstance(doc, dict) or set(doc) != {*names, "aud", "revision", "cursor", "expires"}:
        raise ValueError("unexpected fields")
    if doc["aud"] != "org.lfnu.praxis.snapshot.v1":
        raise ValueError("wrong audience")
    for name in names:
        if not isinstance(doc[name], str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", doc[name]):
            raise ValueError("invalid identifier")
    scope = Scope(*(doc[k] for k in names))
    if scope != expected or (previous and previous.scope != scope):
        raise ValueError("scope mismatch")
    for key in ("revision", "cursor", "expires"):
        if type(doc[key]) is not int or not 0 <= doc[key] < 2**53:
            raise ValueError("invalid counter or expiry")
    snapshot = Snapshot(scope, doc["revision"], doc["cursor"], doc["expires"])
    if not now < snapshot.expires <= now + 300:
        raise ValueError("expiry outside the five-minute window")
    if previous and (snapshot.revision != previous.revision or snapshot.cursor < previous.cursor):
        raise ValueError("reconcile revision or cursor with ATHENA")
    return snapshot


def learning_preview(
    payload: bytes,
    signature: bytes,
    *,
    campus_key: Ed25519PublicKey,
    expected: Scope,
    now: int,
    book: dict,
    previous: Snapshot | None = None,
) -> tuple[Snapshot, dict]:
    """Verify a fresh campus scope before attaching a *local* recommendation.

    The authenticated caller selects this solar exercise and the learner's own
    draft. A campus signature covers only the snapshot, never the draft.
    """
    from .studio import pathway

    snapshot = read_snapshot(payload, signature, campus_key=campus_key, expected=expected, now=now, previous=previous)
    return snapshot, {
        "campus_revision": snapshot.revision,
        "campus_cursor": snapshot.cursor,
        "unsigned_practice": pathway(book),
    }
