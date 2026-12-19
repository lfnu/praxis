"""Glide — Intent to Verified Outcome. Requires sibling builds for integration only."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import time
import uuid
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace

from glide.authority import ConsequenceAuthority, EnclaveApproverKey, MapleClient, SessionPolicy
from glide.authority.setup import bind_session
from glide.providers import get_provider
from glide.safety.killswitch import KillSwitch
from glide.semantic.stock import CAP, DEFAULT_INTENT, ReceivingDesk, proposal, qualify, resolve

ROOT = Path(os.environ["TRUST_ROOT"])
WORK = Path(os.environ["TRUST_WORK"])


def trust_fixture():
    # Reuse MAPLE's own disposable tenant, service-specific identities,
    # witnessed enrollment and isolated Unix socket orchestration.
    path = ROOT / "maple/scripts/trust_e2e.py"
    if (
        hashlib.sha256(path.read_bytes()).hexdigest()
        != "7ba92d200def02b2d1d8d6893263c102c3d4b631720a0a84f442279256601cde"
    ):
        raise RuntimeError("MAPLE fixture changed, review before running")
    spec = importlib.util.spec_from_file_location("trust_e2e", path)
    trust = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trust)

    class StockStack(trust.Stack):
        @classmethod
        def write_policy(cls, cert):
            super().write_policy(cert)
            if cert:
                policy = cls.effectd_home / "policy.json"
                doc = json.loads(policy.read_text())
                user = doc["tenants"]["acme"]["principals"]["alice"]
                user["capabilities"] = {CAP: {"mode": "approval", "fresh_secs": 60}}
                user["agents"]["glide@mac"]["capabilities"] = [CAP]
                policy.write_text(json.dumps(doc))

    return trust, StockStack


class LostReplyDesk(ReceivingDesk):
    def _commit(self, *args):
        super()._commit(*args)
        raise ConnectionError("fixture dropped its reply after commit")


def check_witness(home: Path, receipt: dict, verified: str) -> None:
    """Require a fully witnessed ledger with exactly our one effect."""
    entries = (home / "ledger.jsonl").read_text().splitlines()
    count = len(entries)
    if (
        count != len((home / "cps.jsonl").read_text().splitlines())
        or sum(json.loads(entry) == receipt for entry in entries) != 1
    ):
        raise RuntimeError("receipt does not match the witnessed ledger")
    # Match the entire pinned CLI response. A substring would accept 11 receipts.
    if verified != f"ok: {count} entries, 1 receipts, {count} covered by witness checkpoints":
        raise RuntimeError("unexpected receipt count or incomplete witness coverage")


async def execute(args, desk, plan, stop, report):
    trust, stack = trust_fixture()
    try:
        stack.setUpClass()
        client = MapleClient(stack.agent)
        key = EnclaveApproverKey(
            stack.glide_data / "maple-approver.se",
            str(stack.helper),
            stack.se_key.removeprefix(EnclaveApproverKey.PREFIX),
        )

        def authority(token):
            identity = bind_session(client, token, SimpleNamespace(maple_agent="glide@mac"), uuid.uuid4().hex)
            policy = SessionPolicy(
                profile_id="org.mapleai.receiving@0.1.0",
                deny_by_default=True,
                capabilities=frozenset({CAP}),
                allowed_modes=("background",),
            )
            return ConsequenceAuthority(policy, client, identity, key)

        async def human(p):
            if args.qualify:
                # Scripted consent applies exclusively to the disposable default case.
                return p.units == 12 and p.expected.stock == 52
            return (
                await asyncio.to_thread(input, f"Type APPLY to receive {p.units} fixture units in bin A. ") == "APPLY"
            )

        if args.qualify:

            async def refuse(_):
                return False

            token, kid = trust.issue(trust.USERS["alice"], "maple:effect:v1")

            async def revoke(_):
                trust.sql(f"UPDATE api_keys SET revoked_at=now() WHERE id='{kid}';")
                return True

            for label, auth, review in (
                ("declined", authority(stack.alice), refuse),
                ("revoked", authority(token), revoke),
            ):
                try:
                    await desk.apply(plan, auth, review, stop)
                except PermissionError as exc:
                    if label == "revoked" and "Hermon session no longer valid: denied by Hermon Infra" not in str(exc):
                        raise
                    if desk.read() != plan.before:
                        raise RuntimeError("unexpected write") from exc
                    report[label] = "denied"
                else:
                    raise RuntimeError(f"unexpected grant on {label}")
        receipt = await desk.apply(plan, authority(stack.alice), human, stop)
        # A fresh, read-only process gets no identity or signing material.
        # It cannot reuse the connection or the application adapter.
        subprocess.run(
            [sys.executable, "-IB", Path(__file__).with_name("check_stock.py"), desk.path],
            input=json.dumps({"plan": asdict(plan), "receipt": receipt["body"]}),
            text=True,
            env={},
            timeout=10,
            check=True,
        )
        stack.stop("effectd")
        h = stack.effectd_home
        verified = subprocess.check_output(
            [
                trust.EFFECTD,
                "verify",
                "--ledger",
                h / "ledger.jsonl",
                "--runtime-pub",
                stack.runtime_pub,
                "--witness-pub",
                stack.witness_pub,
                "--checkpoints",
                h / "cps.jsonl",
            ],
            text=True,
            timeout=10,
        ).strip()
        check_witness(h, receipt, verified)
        report.update(
            status="verified",
            restart="reconciled in fresh read-only process",
            stock=desk.read().stock,
            cap_receipt_sha256=hashlib.sha256(json.dumps(receipt, sort_keys=True).encode()).hexdigest(),
            witness=verified,
            lost_reply_injected=args.qualify,
            approval="scripted fixture" if args.qualify else "terminal",
        )
        # Evidence is local. Do not export identity bindings, keys or the service database.
    finally:
        stack.tearDownClass()


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--intent", default=DEFAULT_INTENT)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--qualify", action="store_true")
    args = parser.parse_args()
    if args.qualify and args.intent != DEFAULT_INTENT:
        parser.error("scripted qualification only permits the built-in scenario")
    print("Glide — Intent to Verified Outcome", flush=True)
    desk = (LostReplyDesk if args.qualify else ReceivingDesk)(WORK / "stock.sqlite")
    ref, state = desk.observe()
    stop = KillSwitch()
    evidence = qualify(ROOT / "knowledge/target/debug/kni", ROOT / "glide/fixtures/stock")
    units = resolve(args.intent)
    evidence.expected(state.stock, units)
    model = get_provider("hermon:qwen3:0.6b")
    descriptor = model.discover()
    start = time.monotonic()
    amount = await proposal(model, units, stop)
    elapsed = (time.monotonic() - start) * 1000
    plan = desk.compile(ref, amount, evidence)
    report = dict(
        knowledge=asdict(evidence),
        model=descriptor["model"],
        model_sha256=descriptor["sha256"],
        model_ms=round(elapsed, 2),
        input_tokens=model.timing.input_tokens,
        output_tokens=model.timing.output_tokens,
        preview=[state.stock, plan.expected.stock],
        status="preview",
    )
    print(f"Receiving desk · Bin A · {state.stock} + {amount} → {plan.expected.stock} · Policy passed", flush=True)
    if args.apply or args.qualify:
        await execute(args, desk, plan, stop, report)
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    asyncio.run(main())
