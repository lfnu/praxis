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


def canonical_json(value: Any) -> bytes:
    """Keys sorted at every depth, no whitespace: the bytes MAPLE and Hermon
    hash (maple_kernel_effect::codec::canonical)."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def device_record(helper_source: Path | None = None) -> dict[str, str]:
    """What this Mac reports about itself at approver enrollment
    (MAPLE-NEXUS-005 G2). Self-reported: Hermon records it, it cannot verify
    it without Apple Managed Device Attestation."""
    import hashlib
    import re
    import subprocess

    src = helper_source or ENCLAVE_SOURCE
    try:
        io = subprocess.run(
            ["ioreg", "-rd1", "-c", "IOPlatformExpertDevice"], capture_output=True, text=True, timeout=10
        ).stdout
        model = subprocess.run(["sysctl", "-n", "hw.model"], capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise MapleError(f"cannot read this Mac's identity: {exc}") from None
    m = re.search(r'"IOPlatformUUID" = "([0-9A-F-]+)"', io)
    if not m or not model:
        raise MapleError("cannot read this Mac's platform UUID or model")
    return {"platform_uuid": m.group(1), "model": model, "helper_sha256": hashlib.sha256(src.read_bytes()).hexdigest()}


def enroll_pop_message(challenge: str, org: str, user: str, approver_key: str, device: dict[str, str]) -> bytes:
    """The proof-of-possession bytes the new key signs. Must match
    maple_kernel_effect::enrollment::pop_message and hermon_auth::enroll."""
    import hashlib

    digest = hashlib.sha256(canonical_json(device)).hexdigest()
    return f"maple-approver-enroll-v1\n{challenge}\n{org}\n{user}\n{approver_key}\n{digest}".encode()


def attest(client: "MapleClient", token: str, key: Any, device: dict[str, str] | None = None) -> dict[str, Any]:
    """The enrollment ceremony (MAPLE-NEXUS-005 G2): Hermon issues a
    single-use challenge for the user behind ``token``; the new key signs
    the proof of possession (Touch ID when it needs presence); Hermon
    certifies, MAPLE's witness countersigns, MAPLE ledgers it. Returns the
    certificate to put in the policy next to the key."""
    if not key.public_hex.startswith("se-p256:"):
        raise MapleError("only Secure Enclave keys are attested; enroll with --enclave")
    device = device or device_record()
    begin = client.call({"op": "enroll_begin", "token": token})
    msg = enroll_pop_message(begin["challenge"], begin["hermon_org"], begin["hermon_user"], key.public_hex, device)
    r = client.call(
        {
            "op": "enroll",
            "token": token,
            "approver_key": key.public_hex,
            "device": device,
            "challenge": begin["challenge"],
            "pop_sig": key.sign(msg),
        }
    )
    cert = r.get("cert")
    if not isinstance(cert, dict) or cert.get("body", {}).get("approver_key") != key.public_hex:
        raise MapleError("MAPLE answered enroll without a certificate for this key")
    return cert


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

    T1 custody: a 0600 file in Praxis's data folder, used only after the user
    answers yes to a confirmation. T2 is ``EnclaveApproverKey`` below: a
    Secure Enclave key with user presence (``praxis maple enroll --enclave``).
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


ENCLAVE_SOURCE = Path(__file__).with_name("enclave.swift")


def enclave_helper(data_dir: str | os.PathLike[str]) -> str:
    """Path to the Secure Enclave helper: $PRAXIS_ENCLAVE, or built once from
    the bundled Swift source into Praxis's data folder (keyed by its digest,
    so an edited source never runs an old binary)."""
    import hashlib
    import shutil
    import subprocess
    import sys

    explicit = os.environ.get("PRAXIS_ENCLAVE")
    if explicit:
        return explicit
    if sys.platform != "darwin":
        raise MapleError("hardware approver keys need the Secure Enclave (macOS)")
    digest = hashlib.sha256(ENCLAVE_SOURCE.read_bytes()).hexdigest()[:16]
    out = Path(data_dir) / "bin" / f"praxis-enclave-{digest}"
    if not out.exists():
        swiftc = shutil.which("swiftc")
        if not swiftc:
            raise MapleError("building the Secure Enclave helper needs swiftc (xcode-select --install)")
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".tmp")
        r = subprocess.run([swiftc, "-O", str(ENCLAVE_SOURCE), "-o", str(tmp)], capture_output=True, text=True)
        if r.returncode != 0:
            raise MapleError(f"could not build the Secure Enclave helper: {r.stderr.strip()[-400:]}")
        tmp.replace(out)
    return str(out)


class EnclaveApproverKey:
    """A P-256 approver key generated inside the Secure Enclave. The private
    key never leaves the hardware; Praxis keeps only the enclave's wrapped
    blob (useless on any other Mac). Enrolled with user presence, each
    approval needs Touch ID or the login password at the moment of signing.

    MAPLE sees it as ``se-p256:<x9.63 hex>``; a principal with
    ``hardware_approval`` accepts only such keys (MAPLE-NEXUS-004 §6)."""

    PREFIX = "se-p256:"

    def __init__(self, blob: Path, helper: str, public: str):
        self.blob = blob
        self.helper = helper
        self._public = public

    @staticmethod
    def _run(*args: str, timeout: float = 120.0) -> str:
        import subprocess

        try:
            r = subprocess.run(list(args), capture_output=True, text=True, timeout=timeout)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise MapleError(f"Secure Enclave helper failed: {exc}") from None
        if r.returncode != 0:
            raise MapleError(r.stderr.strip() or "Secure Enclave helper failed")
        return r.stdout.strip()

    @classmethod
    def load(cls, blob: str | os.PathLike[str], data_dir: str | os.PathLike[str]) -> "EnclaveApproverKey":
        p = Path(blob)
        if os.name == "posix" and stat.S_IMODE(p.stat().st_mode) & 0o077:
            raise MapleError(f"{p} is readable by other users; chmod 600 it")
        helper = enclave_helper(data_dir)
        return cls(p, helper, cls._run(helper, "public", str(p)))

    @classmethod
    def create(
        cls, blob: str | os.PathLike[str], data_dir: str | os.PathLike[str], presence: bool = True
    ) -> "EnclaveApproverKey":
        p = Path(blob)
        p.parent.mkdir(parents=True, exist_ok=True)
        helper = enclave_helper(data_dir)
        args = [helper, "create", str(p)] + (["--presence"] if presence else [])
        return cls(p, helper, cls._run(*args))

    @property
    def public_hex(self) -> str:
        return self.PREFIX + self._public

    def sign(self, message: bytes) -> str:
        return self._run(self.helper, "sign", str(self.blob), message.hex())
