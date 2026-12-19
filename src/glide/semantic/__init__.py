"""Local synthetic workspace. No desktop driver or filesystem access."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, replace
from enum import Enum
from typing import Any

from ..authority import Effect, SessionPolicy
from ..authority.maple import canonical_json
from ..safety.gate import Verdict
from ..safety.killswitch import KillSwitch
from ..world import DigitalWorld, ObjectState, Reference, Stale


class Action(str, Enum):
    OPEN = "application.open"
    INSPECT = "window.inspect"
    FOCUS = "window.focus"
    READ = "document.inspect"
    CREATE = "document.create"
    EDIT = "document.edit"
    SAVE = "document.save"
    NAVIGATE = "browser.navigate"
    FORM = "form.inspect"
    FILL = "form.fill"
    PREVIEW = "form.preview"
    FILE = "file.inspect"
    NEW = "file.create"
    EXPORT = "file.export"


@dataclass(frozen=True)
class WorkspaceState:
    opened: bool = False
    focused: bool = False
    draft: str | None = None
    saved: str | None = None
    page: str | None = None
    field: str | None = None
    file: str | None = None
    revision: int = 0


class Workspace:
    """A pure in-memory reference application. File export copies between
    two synthetic objects. Browser navigation has no URL or network sink."""

    def __init__(self, stop: KillSwitch, policy: SessionPolicy | None = None):
        self.stop = stop
        self.policy = policy or SessionPolicy()
        self.world = DigitalWorld()
        self.state = WorkspaceState()

    def observe(self) -> Reference:
        digest = hashlib.sha256(canonical_json(vars(self.state))).hexdigest()
        self.world.update(
            {"desk": ObjectState("workspace", "", digest, enabled=True, sensitive=False)}, self.world.clock()
        )
        return self.world.objects["desk"][0]

    def dispatch(self, action: Action, target: Reference, value: str = "") -> WorkspaceState:
        if not isinstance(action, Action) or self.stop.stopped or self.policy.check_mode("background"):
            raise PermissionError("operation unavailable")
        if self.policy.apply(Effect(action.value, "desk", "volatile fixture"), Verdict("allow")).action != "allow":
            raise PermissionError("requires additional authority")
        self.world.resolve(target)
        if self.observe() != target:
            raise Stale("workspace changed")
        s = self.state
        if action != Action.OPEN and not s.opened:
            raise Stale("open workspace first")
        if action not in (Action.EDIT, Action.NAVIGATE, Action.FILL) and value:
            raise ValueError("unexpected argument")
        if action in (Action.EDIT, Action.FILL) and (not value or len(value) > 256 or not value.isprintable()):
            raise ValueError("bounded single line required")
        change: dict[str, Any] = {}
        match action:
            case Action.OPEN:
                change = {"opened": True}
            case Action.FOCUS:
                change = {"focused": True}
            case Action.INSPECT:
                return s
            case Action.CREATE if s.focused and s.draft is None:
                change = {"draft": ""}
            case Action.READ if s.draft is not None:
                return s
            case Action.EDIT if s.focused and s.draft is not None:
                change = {"draft": value}
            case Action.SAVE if s.draft is not None:
                change = {"saved": s.draft}
            case Action.NAVIGATE if value == "fixture://receiving":
                change = {"page": value}
            case Action.FORM if s.page:
                return s
            case Action.FILL if s.page:
                change = {"field": value}
            case Action.PREVIEW if s.field:
                return s
            case Action.NEW if s.file is None:
                change = {"file": ""}
            case Action.FILE if s.file is not None:
                return s
            case Action.EXPORT if s.file == "" and s.saved:
                change = {"file": s.saved}
            case _:
                raise Stale("precondition failed")
        self.state = replace(s, **change, revision=s.revision + 1)
        after = self.observe()
        if after == target or any(getattr(self.state, k) != v for k, v in change.items()):
            raise Stale("postcondition failed")
        return self.state
