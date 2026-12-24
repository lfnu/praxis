"""Versioned desktop dispatch policy. No raw line can carry a MAPLE grant."""

import os


def managed_environment() -> bool:
    # Partial configuration, even an empty token path, must not enable local input.
    return any(k.startswith("PRAXIS_MAPLE_") or k == "PRAXIS_HERMON_TOKEN_FILE" for k in os.environ)


def negotiate(capabilities: set[str], required: bool) -> str:
    if any(c.startswith("operation.") and c not in {"operation.v1", "operation.v1.managed"} for c in capabilities):
        raise ValueError("unsupported operation contract")
    if "operation.v1.managed" in capabilities:
        if "operation.v1" not in capabilities:
            raise ValueError("managed client missing operation.v1")
        required = True
    return "managed/v1" if required else "local/v1"


def managed_wire(session) -> bool:
    return getattr(session, "operation_contract", None) == "managed/v1" or managed_environment()
