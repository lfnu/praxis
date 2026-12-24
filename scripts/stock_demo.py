"""Praxis — Intent to Verified Outcome. Requires sibling builds for integration only."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import importlib.util
import json
import multiprocessing
import os
import signal
import sqlite3
import subprocess
import sys
import time
import uuid
from contextlib import closing
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace

from praxis.authority import ConsequenceAuthority, EnclaveApproverKey, MapleClient, SessionPolicy
from praxis.authority.setup import bind_session
from praxis.providers import get_provider
from praxis.safety.killswitch import KillSwitch
from praxis.semantic.stock import CAP, DEFAULT_INTENT, ReceivingDesk, proposal, qualify, resolve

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


FAULTS = ("before_redeem", "after_redeem", "before_commit", "after_commit", "before_report", "after_report")


def interrupted_receipt(pipe, path, authority, evidence, stage):
    """Only run in a fresh fixture process. Block at the selected boundary."""
    retained = {}

    def stop_at(point):
        if point == stage:
            pipe.send((point, plan, retained["grant_id"], retained["intent_digest"]))
            pipe.recv()  # The supervisor kills this process without unwinding.
            raise RuntimeError("unexpected worker resume")

    class Client(MapleClient):
        def call(self, request):
            op = request["op"]
            if op == "redeem":
                retained.update(request)
            stop_at("before_" + op)
            result = super().call(request)
            stop_at("after_" + op)
            return result

    class Desk(ReceivingDesk):
        def _commit(self, *args):
            stop_at("before_commit")
            super()._commit(*args)
            stop_at("after_commit")

    async def approve(preview):
        return preview == plan and preview.units == 12 and preview.expected.stock == 52

    authority.maple = Client(authority.maple.path)
    desk = Desk(path)
    plan = desk.compile(desk.observe()[0], 12, evidence)
    asyncio.run(desk.apply(plan, authority, approve, KillSwitch()))
    raise RuntimeError("worker missed requested boundary")


def exercise_interruptions(trust, stack, authority, evidence):
    """Scope every interruption to a distinct synthetic bin, identity session and grant."""
    ctx = multiprocessing.get_context("spawn")
    rows = []
    pending = set()
    for stage in FAULTS:
        path = WORK / f"{stage}.sqlite"
        parent, child = ctx.Pipe()
        proc = ctx.Process(target=interrupted_receipt, args=(child, path, authority(stack.alice), evidence, stage))
        proc.start()
        child.close()
        try:
            if not parent.poll(30):
                raise RuntimeError(f"worker stalled at {stage}")
            point, plan, gid, intent = parent.recv()
            if point != stage:
                raise RuntimeError("incorrect fault location")
        finally:
            if proc.is_alive():
                proc.kill()
            proc.join(5)
            parent.close()
        if proc.exitcode != -signal.SIGKILL:
            raise RuntimeError("worker did not stop at the requested boundary")
        proc.close()
        # Reopen only for reading. Never reissue the operation, even when the
        # database has no effect. A redeemed grant still requires reconciliation.
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
            db.execute("BEGIN")
            effects = db.execute("SELECT id,args,result,grant_id FROM effects").fetchall()
            stock = db.execute("SELECT stock,revision,active FROM bin").fetchall()
        committed = stage in ("after_commit", "before_report", "after_report")
        expected = plan.expected if committed else plan.before
        row = (plan.effect_id, hashlib.sha256(plan.operation().arguments).hexdigest(), expected.digest(), gid)
        if stock != [(expected.stock, expected.revision, 1)] or effects != ([row] if committed else []):
            raise RuntimeError(f"unexpected post-crash state at {stage}")
        if stage not in ("before_redeem", "after_report"):
            pending.add(gid)
        observed = trust.call(stack.effectd_home / "admin.sock", {"op": "pending"})
        if {g["grant_id"] for g in observed["pending"]} != pending:
            raise RuntimeError("unresolved grants do not match crash history")
        rows.append(
            dict(
                stage=stage,
                stock=expected.stock,
                effects=len(effects),
                pending=gid in pending,
                outcome="reported" if stage == "after_report" else "unresolved",
            )
        )
    # Only the last trial reported. Recover the signed receipt from the ledger
    # without asking the killed client for an acknowledgement.
    entries = (stack.effectd_home / "ledger.jsonl").read_text().splitlines()
    matches = []
    for line in entries:
        entry = json.loads(line)
        body = entry["body"]
        if body.get("grant_id") == gid and body.get("outcome") == "done" and body.get("intent_digest") == intent:
            matches.append(entry)
    if len(matches) != 1:
        raise RuntimeError("missing or duplicate final receipt")
    return path, plan, matches[0], rows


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
        if args.faults:
            path, plan, receipt, report["faults"] = exercise_interruptions(trust, stack, authority, plan.evidence)
        else:
            receipt = await desk.apply(plan, authority(stack.alice), human, stop)
            path = desk.path
        # A fresh, read-only process gets no identity or signing material.
        # It cannot reuse the connection or the application adapter.
        subprocess.run(
            [sys.executable, "-IB", Path(__file__).with_name("check_stock.py"), path],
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
            status="faults_qualified" if args.faults else "verified",
            restart="reconciled in fresh read-only process",
            stock=plan.expected.stock if args.faults else desk.read().stock,
            cap_receipt_sha256=hashlib.sha256(json.dumps(receipt, sort_keys=True).encode()).hexdigest(),
            witness=verified,
            lost_reply_injected=args.qualify,
            approval="scripted fixture" if args.qualify or args.faults else "terminal",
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
    mode.add_argument("--faults", action="store_true")
    args = parser.parse_args()
    if (args.qualify or args.faults) and args.intent != DEFAULT_INTENT:
        parser.error("scripted qualification only permits the built-in scenario")
    print("Praxis — Intent to Verified Outcome", flush=True)
    desk = (LostReplyDesk if args.qualify else ReceivingDesk)(WORK / "stock.sqlite")
    ref, state = desk.observe()
    stop = KillSwitch()
    evidence = qualify(ROOT / "knowledge/target/debug/kni", Path(__file__).resolve().parents[1] / "fixtures/stock")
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
    if args.apply or args.qualify or args.faults:
        await execute(args, desk, plan, stop, report)
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    asyncio.run(main())
