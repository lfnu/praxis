"""Build a session's ConsequenceAuthority from command-line flags and the
`glide maple` subcommand (enroll, status)."""

from __future__ import annotations

import os
import uuid
from pathlib import Path

from .. import profiles
from . import ApproverKey, ConsequenceAuthority, Identity, MapleClient, MapleError, SessionPolicy


def add_run_flags(r) -> None:
    g = r.add_argument_group("profile and MAPLE consequence authority (docs/ecosystem/CONSEQUENCE-AUTHORITY.md)")
    g.add_argument("--profile", help="load a Glide Profile into this session (*.glide.toml or *.glide.json)")
    g.add_argument(
        "--trusted-key",
        action="append",
        default=[],
        metavar="ID=BASE64",
        help="require the profile to be signed by this key",
    )
    g.add_argument("--maple-socket", default=os.environ.get("GLIDE_MAPLE_SOCKET"), help="maple-effectd agent socket")
    g.add_argument("--maple-tenant", default=os.environ.get("GLIDE_MAPLE_TENANT"))
    g.add_argument("--maple-principal", default=os.environ.get("GLIDE_MAPLE_PRINCIPAL"))
    g.add_argument(
        "--maple-agent", default=os.environ.get("GLIDE_MAPLE_AGENT"), help="this Glide's agent name in the policy"
    )


def approver_path(data_dir: str) -> Path:
    return Path(data_dir) / "maple-approver.key"


def from_args(args, data_dir: str, mode: str) -> ConsequenceAuthority | None:
    """None when neither a profile nor MAPLE is configured (the gate is then
    exactly the shipping gate). Raises ProfileError or MapleError on a
    configuration that cannot be honoured: Glide refuses to start rather
    than run with less authority checking than asked for."""
    profile = getattr(args, "profile", None)
    socket_path = getattr(args, "maple_socket", None)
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
        missing = [n for n in ("maple_tenant", "maple_principal", "maple_agent") if not getattr(args, n, None)]
        if missing:
            raise MapleError("--maple-socket also needs " + ", ".join("--" + m.replace("_", "-") for m in missing))
        client = MapleClient(socket_path)
        client.hello()
        authority.maple = client
        authority.identity = Identity(args.maple_tenant, args.maple_principal, args.maple_agent, uuid.uuid4().hex)
        authority.approver = ApproverKey.load_or_create(approver_path(data_dir))
    return authority


def add_parser(sub) -> None:
    p = sub.add_parser("maple", help="MAPLE consequence authority: enroll this Glide's approver key, check the daemon")
    psub = p.add_subparsers(dest="maple_cmd", required=True)
    e = psub.add_parser("enroll", help="print the approver public key to put in the MAPLE policy")
    e.add_argument("--config", help="TOML config path")
    s = psub.add_parser("status", help="say hello to maple-effectd")
    s.add_argument("--maple-socket", default=os.environ.get("GLIDE_MAPLE_SOCKET"), required=False)
    p.set_defaults(func=cmd_maple)


def cmd_maple(args) -> int:
    if args.maple_cmd == "enroll":
        from ..config import load_config

        cfg = load_config(getattr(args, "config", None))
        key = ApproverKey.load_or_create(approver_path(cfg.data_dir))
        print(key.public_hex)
        return 0
    if not args.maple_socket:
        print("error: --maple-socket or GLIDE_MAPLE_SOCKET is required")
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
