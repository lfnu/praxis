"""Build a session's ConsequenceAuthority from command-line flags and the
`praxis maple` subcommand (enroll, status)."""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path

from .contract import managed_environment
from .. import profiles
from . import ApproverKey, ConsequenceAuthority, EnclaveApproverKey, Identity, MapleClient, MapleError, SessionPolicy


def add_run_flags(r) -> None:
    g = r.add_argument_group("profile and MAPLE consequence authority (docs/ecosystem/CONSEQUENCE-AUTHORITY.md)")
    g.add_argument("--profile", help="load a Praxis Profile into this session (*.praxis.toml or *.praxis.json)")
    g.add_argument(
        "--trusted-key",
        action="append",
        default=[],
        metavar="ID=BASE64",
        help="require the profile to be signed by this key",
    )
    g.add_argument("--maple-socket", default=os.environ.get("PRAXIS_MAPLE_SOCKET"), help="maple-effectd agent socket")
    g.add_argument("--maple-tenant", default=os.environ.get("PRAXIS_MAPLE_TENANT"))
    g.add_argument("--maple-principal", default=os.environ.get("PRAXIS_MAPLE_PRINCIPAL"))
    g.add_argument(
        "--maple-agent", default=os.environ.get("PRAXIS_MAPLE_AGENT"), help="this Praxis's agent name in the policy"
    )
    g.add_argument(
        "--hermon-token-file",
        default=os.environ.get("PRAXIS_HERMON_TOKEN_FILE"),
        help="0600 file with a Hermon API key scoped to maple:effect:v1; MAPLE then takes tenant and principal "
        "from Hermon Infra instead of these flags",
    )


def approver_path(data_dir: str) -> Path:
    return Path(data_dir) / "maple-approver.key"


def enclave_path(data_dir: str) -> Path:
    return Path(data_dir) / "maple-approver.se"


def cert_path(data_dir: str) -> Path:
    return Path(data_dir) / "maple-approver.cert.json"


def load_approver(data_dir: str) -> ApproverKey | EnclaveApproverKey:
    """The enrolled approver: the Secure Enclave key when one is enrolled
    (it then wins, never silently falling back to the file key)."""
    se = enclave_path(data_dir)
    if se.exists():
        return EnclaveApproverKey.load(se, data_dir)
    return ApproverKey.load_or_create(approver_path(data_dir))


def read_token(path: str) -> str:
    p = Path(path)
    st = p.stat()
    if os.name == "posix" and (st.st_mode & 0o077 or st.st_uid != os.getuid()):
        raise MapleError(f"{p} must be owned by you and mode 600")
    token = p.read_text().strip()
    if len(token) != 67 or not token.startswith("hk_"):
        raise MapleError(f"{p} does not hold a Hermon API key")
    return token


def from_args(args, data_dir: str, mode: str) -> ConsequenceAuthority | None:
    """None when neither a profile nor MAPLE is configured (the gate is then
    exactly the shipping gate). Raises ProfileError or MapleError on a
    configuration that cannot be honoured: Praxis refuses to start rather
    than run with less authority checking than asked for."""
    profile = getattr(args, "profile", None)
    socket_path = getattr(args, "maple_socket", None)
    if socket_path is not None and not socket_path:
        raise MapleError("empty MAPLE socket")
    if not socket_path and managed_environment():
        raise MapleError("managed environment requires --maple-socket")
    if not socket_path and any(
        getattr(args, k, None) for k in ("maple_tenant", "maple_principal", "maple_agent", "hermon_token_file")
    ):
        raise MapleError("managed identity requires --maple-socket")
    if not profile and getattr(args, "trusted_key", None):
        raise profiles.ProfileError("trusted keys require --profile")
    if not profile and not socket_path:
        return None
    policy = SessionPolicy()
    if profile:
        trusted = profiles._trusted(getattr(args, "trusted_key", []) or [])
        policy = SessionPolicy.from_profile(profile, trusted or None)
        if why := policy.check_mode(mode):
            raise profiles.ProfileError(why)
    authority = ConsequenceAuthority(policy=policy)
    if socket_path:
        token_file = getattr(args, "hermon_token_file", None)
        needed = ("maple_agent",) if token_file else ("maple_tenant", "maple_principal", "maple_agent")
        missing = [n for n in needed if not getattr(args, n, None)]
        if missing:
            raise MapleError("--maple-socket also needs " + ", ".join("--" + m.replace("_", "-") for m in missing))
        client = MapleClient(socket_path)
        client.hello()
        authority.maple = client
        session = uuid.uuid4().hex
        if token_file:
            authority.identity = bind_session(client, read_token(token_file), args, session)
        else:
            authority.identity = Identity(args.maple_tenant, args.maple_principal, args.maple_agent, session)
        authority.approver = load_approver(data_dir)
    return authority


def bind_session(client: MapleClient, token: str, args, session: str) -> Identity:
    """Bind this desktop session to the Hermon credential. MAPLE answers with
    the tenant and principal Hermon Infra says this is; flags that disagree
    stop Praxis rather than act under the wrong identity."""
    r = client.call({"op": "bind", "token": token, "agent": args.maple_agent, "session": session})
    for flag, got in (("maple_tenant", r.get("tenant")), ("maple_principal", r.get("principal"))):
        want = getattr(args, flag, None)
        if want and want != got:
            raise MapleError(f"Hermon says this session is {flag.split('_')[1]} {got!r}, not {want!r}")
    if not all(isinstance(r.get(k), str) for k in ("binding", "tenant", "principal")):
        raise MapleError("MAPLE answered bind without a binding")
    return Identity(r["tenant"], r["principal"], args.maple_agent, session, r["binding"])


def add_parser(sub) -> None:
    p = sub.add_parser("maple", help="MAPLE consequence authority: enroll this Praxis's approver key, check the daemon")
    psub = p.add_subparsers(dest="maple_cmd", required=True)
    e = psub.add_parser("enroll", help="print the approver public key to put in the MAPLE policy")
    e.add_argument("--config", help="TOML config path")
    e.add_argument(
        "--enclave",
        action="store_true",
        help="generate the key inside this Mac's Secure Enclave (prints se-p256:...); it replaces the file key",
    )
    e.add_argument(
        "--attest",
        action="store_true",
        help="with --enclave: run the enrollment ceremony through MAPLE (Hermon certifies, the witness "
        "countersigns) and save the certificate; MAPLE refuses se-p256 keys without one",
    )
    e.add_argument("--maple-socket", default=os.environ.get("PRAXIS_MAPLE_SOCKET"), help="maple-effectd agent socket")
    e.add_argument(
        "--hermon-token-file",
        default=os.environ.get("PRAXIS_HERMON_TOKEN_FILE"),
        help="0600 file with your Hermon API key scoped to maple:effect:v1 (for --attest)",
    )
    e.add_argument(
        "--no-presence",
        action="store_true",
        help="with --enclave: do not require Touch ID or the password for each approval (automation only)",
    )
    s = psub.add_parser("status", help="say hello to maple-effectd")
    s.add_argument("--maple-socket", default=os.environ.get("PRAXIS_MAPLE_SOCKET"), required=False)
    p.set_defaults(func=cmd_maple)


def cmd_maple(args) -> int:
    if args.maple_cmd == "enroll":
        from ..config import load_config

        cfg = load_config(getattr(args, "config", None))
        try:
            if getattr(args, "enclave", False):
                se = enclave_path(cfg.data_dir)
                if se.exists():
                    key = EnclaveApproverKey.load(se, cfg.data_dir)
                else:
                    key = EnclaveApproverKey.create(se, cfg.data_dir, presence=not args.no_presence)
            else:
                key = load_approver(cfg.data_dir)
            if getattr(args, "attest", False):
                if not getattr(args, "enclave", False):
                    raise MapleError("--attest needs --enclave")
                if not args.maple_socket or not args.hermon_token_file:
                    raise MapleError("--attest needs --maple-socket and --hermon-token-file")
                from .maple import attest

                cert = attest(MapleClient(args.maple_socket), read_token(args.hermon_token_file), key)
                out = cert_path(cfg.data_dir)
                fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                with os.fdopen(fd, "w") as f:
                    json.dump(cert, f, indent=2, sort_keys=True)
                print(key.public_hex)
                print(f"certificate: {out}")
                print("add to the principal in the MAPLE policy:")
                print(json.dumps({"approver_keys": [key.public_hex], "approver_certs": [cert]}, sort_keys=True))
                return 0
        except MapleError as exc:
            print(f"error: {exc}")
            return 1
        print(key.public_hex)
        return 0
    if not args.maple_socket:
        print("error: --maple-socket or PRAXIS_MAPLE_SOCKET is required")
        return 2
    try:
        r = MapleClient(args.maple_socket).hello()
    except MapleError as exc:
        print(f"MAPLE: {exc}")
        return 1
    print(
        f"MAPLE {r['protocol']}: runtime key {r['runtime_key']}, policy {r['policy_revision'][:16]}, head {r['head']}"
    )
    return 0
