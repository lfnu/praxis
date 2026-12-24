"""Bounded, content-free observations. The client owns all observation permissions."""

from __future__ import annotations

import hashlib
import math
import time
import uuid
from collections import deque
from dataclasses import dataclass
from typing import Callable

from .authority.maple import canonical_json
from .elements import ElementTable
from .types import Frame


class Stale(ValueError):
    pass


@dataclass(frozen=True)
class ObjectState:
    kind: str
    parent: str
    fingerprint: str
    enabled: bool = False
    focused: bool = False
    sensitive: bool = True
    modal: bool = False


@dataclass(frozen=True)
class Reference:
    session: str
    key: str
    version: int


class DigitalWorld:
    """Apply one complete, session-owned observation at a time.

    Diff by identity and state. Missing objects disappear immediately, and
    reappearance never revives a reference, even with identical content.
    """

    def __init__(self, *, clock: Callable[[], float] = time.monotonic):
        self.clock = clock
        self.session = uuid.uuid4().hex
        self.revision = 0
        self.observed = -math.inf
        self.objects: dict[str, tuple[Reference, ObjectState]] = {}
        self.events: deque[tuple[int, str, str]] = deque(maxlen=128)

    def update(self, objects: dict[str, ObjectState], observed: float) -> None:
        if len(objects) > 512 or not self.observed <= observed <= self.clock() or not math.isfinite(observed):
            raise Stale("invalid observation budget or timestamp")
        if any(len(k) > 192 or (v.parent and v.parent not in objects) for k, v in objects.items()):
            raise Stale("missing parent or invalid identity")
        self.observed = observed
        changes = {k for k, v in objects.items() if k not in self.objects or self.objects[k][1] != v}
        # A new window or modal invalidates otherwise identical descendants.
        remaining = set(objects)
        while remaining:
            ready = {k for k in remaining if objects[k].parent not in remaining}
            if not ready:
                self.objects.clear()
                raise Stale("cyclic observation")
            changes.update(k for k in ready if objects[k].parent in changes)
            remaining -= ready
        gone = self.objects.keys() - objects.keys()
        if changes or gone:
            self.revision += 1
        for k in sorted(gone):
            del self.objects[k]
            self.events.append((self.revision, "removed", k))
        for k in sorted(changes):
            self.events.append((self.revision, "changed" if k in self.objects else "added", k))
            self.objects[k] = (Reference(self.session, k, self.revision), objects[k])

    def resolve(self, ref: Reference, *, max_age: float = 2.0) -> ObjectState:
        item = self.objects.get(ref.key)
        if not item or item[0] != ref or not 0 <= self.clock() - self.observed <= max_age:
            raise Stale("stale or foreign reference")
        return item[1]

    def snapshot(self) -> dict:
        # Never serialize raw labels, pixels, raw identifiers or content hashes.
        return {
            "revision": self.revision,
            "objects": [
                {
                    "id": self._hash(k),
                    "kind": v.kind,
                    "parent": self._hash(v.parent) if v.parent else None,
                    "version": r.version,
                    "enabled": v.enabled,
                    "focused": v.focused,
                    "sensitive": v.sensitive,
                    "modal": v.modal,
                }
                for k, (r, v) in sorted(self.objects.items())
            ],
        }

    def _hash(self, value) -> str:
        return hashlib.sha256(canonical_json([self.session, value])).hexdigest()

    def observe(self, frame: Frame, table: ElementTable | None, app: str | None) -> None:
        """Accept the already-authorized FrameRing and AX table, on their session clock."""
        display = frame.display.display_id if frame.display else frame.meta.get("display")
        items = {
            "display": ObjectState("display", "", self._hash(display)),
            "app": ObjectState("application", "display", self._hash(app)),
            "frame": ObjectState("frame", "app", hashlib.sha256(frame.jpeg).hexdigest()),
        }
        if table and table.frame_seq == frame.seq and table.fits(frame.width, frame.height):
            table_key = self._hash(table.table)
            for n, el in table.elements.items():
                # AX ids are scoped to the client's table. Labels and values are
                # untrusted and can never enable a semantic capability.
                key = f"ax/{table_key}/{n}"
                items[key] = ObjectState(
                    "element",
                    "app",
                    self._hash(el),
                    focused=el.get("focused") is True,
                    modal=bool(el.get("dialog") or el.get("layer") in ("dialog", "sheet")),
                )
        self.update(items, frame.t)
