"""Client for MAPLE's consequence authority (CAP v1, `maple-effectd`).

JSON lines over a Unix socket the user owns. Every call is fail-closed: a
MAPLE that cannot be reached, answers garbage or times out means the
consequential line does not run (docs/ecosystem/CONSEQUENCE-AUTHORITY.md).
"""

from __future__ import annotations

import json
import os
import socket
import stat
from pathlib import Path
from typing import Any

PROTOCOL = "maple-cap-v1"


class MapleError(Exception):
    """MAPLE refused the request or could not be reached."""


def approval_message(intent_digest: str, challenge: str, pre_state_digest: str, standing_secs: int) -> bytes:
    """The exact bytes an approval signs. Must match
    maple_kernel_effect::authority::approval_message."""
    return f"maple-cap-v1/approve\n{intent_digest}\n{challenge}\n{pre_state_digest}\n{int(standing_secs)}".encode()


class MapleClient:
    def __init__(self, path: str | os.PathLike[str], timeout_s: float = 5.0):
        self.path = str(path)
        self.timeout_s = timeout_s

    def call(self, request: dict[str, Any]) -> dict[str, Any]:
        """One request on a fresh connection; returns the response with ok=true."""
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                s.settimeout(self.timeout_s)
                s.connect(self.path)
                s.sendall(json.dumps(request, separators=(",", ":")).encode() + b"\n")
                buf = b""
                while not buf.endswith(b"\n"):
                    chunk = s.recv(65536)
                    if not chunk:
                        break
                    buf += chunk
                    if len(buf) > 1 << 20:
                        raise MapleError("MAPLE response too large")
        except OSError as exc:
            raise MapleError(f"MAPLE unreachable at {self.path}: {exc}") from None
        try:
            response = json.loads(buf)
        except ValueError:
            raise MapleError("MAPLE answered something that is not JSON") from None
        if not isinstance(response, dict) or response.get("ok") is not True:
            error = response.get("error") if isinstance(response, dict) else None
            raise MapleError(str(error or "MAPLE refused the request"))
        return response

    def hello(self) -> dict[str, Any]:
        r = self.call({"op": "hello"})
        if r.get("protocol") != PROTOCOL:
            raise MapleError(f"MAPLE speaks {r.get('protocol')!r}, not {PROTOCOL}")
        return r


class ApproverKey:
    """The Ed25519 key whose signature is this user's approval.

    T1 custody: a 0600 file in Glide's data folder, used only after the user
    answers yes to a confirmation. The T2 target is a platform authenticator
    (Secure Enclave, TPM) with user presence; see the authority model doc.
    """

    def __init__(self, secret: bytes):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

        self._key = Ed25519PrivateKey.from_private_bytes(secret)

    @classmethod
    def load_or_create(cls, path: str | os.PathLike[str]) -> "ApproverKey":
        p = Path(path)
        if p.exists():
            mode = stat.S_IMODE(p.stat().st_mode)
            if os.name == "posix" and mode & 0o077:
                raise MapleError(f"{p} is readable by other users (mode {mode:o}); chmod 600 it")
            return cls(bytes.fromhex(p.read_text().strip()))
        secret = os.urandom(32)
        p.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(secret.hex())
        return cls(secret)

    @property
    def public_hex(self) -> str:
        from cryptography.hazmat.primitives import serialization

        return self._key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()

    def sign(self, message: bytes) -> str:
        return self._key.sign(message).hex()
