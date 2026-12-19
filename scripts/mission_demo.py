"""Compile two synthetic reservation lines into one MAPLE DAG and drill recovery.

This is an isolated integration harness, never a desktop executor. Each trial
gets its own tenant database. Only the disposable supervisor child receives a
signing key, over an anonymous pipe. The detached checker gets public data.
"""

import argparse
import copy
import json
import os
import signal
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from functools import partial
from importlib import import_module
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = Path(__file__).resolve().parents[2]
os.environ["UIF_ROOT"] = str(ROOT)
sys.path.insert(0, str(ROOT / "platform/uif02"))
sys.path.insert(0, str(ROOT / "maple/crates/maple-uif/python"))

# Resolve only the local reference implementations after installing their paths.
harness = import_module("maple_harness")
recovery = import_module("maple_recovery")
tenant = import_module("maple_tenant")
reference = import_module("reference")
MAPLE, KIR = reference.MAPLE, reference.KIR
require, wire, strict, digest = tenant.require, tenant.wire, tenant.strict, tenant.digest

BEFORE = {"stock": 60, "eligible": False, "units": 0}
AFTER = {"stock": 48, "eligible": True, "units": 12}
FAULTS = ("before_claim", "after_claim", "before_commit", "after_commit", "after_report")
APPROVED = json.loads((ROOT / "platform/uif02/approved.json").read_text())[:3]


def compile_lines(lines):
    """The client selects reviewed revisions, never a model-supplied tool or effect."""
    require(len(lines) == 2 and all(type(n) is int and 1 <= n <= 10 for n in lines) and sum(lines) <= 10)
    return {
        "schema": "mir/dag-1",
        "budget": {"nodes": 3, "slots": 2},
        "invoke": {"revision": APPROVED[-1], "effect": "local-state", "argument": 3},
        "nodes": [
            {"id": 1, "op": {"input": lines[0]}},
            {"id": 2, "op": {"input": lines[1]}},
            {"id": 3, "op": {"add": [1, 2]}},
        ],
    }


def fault(point, selected):
    if point == selected:
        # Stop only this child, without running Python cleanup or returning a result.
        print(point, flush=True)
        os.kill(os.getpid(), signal.SIGKILL)


def worker():
    data = strict(sys.stdin.buffer.read())
    selected = data["fault"]

    class Interrupted(tenant.Supervisor):
        def _dispatch(self, db, user, op, args, binding=None):
            result = super()._dispatch(db, user, op, args, binding)
            if op == "execute":
                # The signed receipt and state are both staged on this connection.
                # Supervisor.handle still owns the uncommitted SQLite transaction.
                require(db.in_transaction)
                fault("before_commit", selected)
            return result

    key = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(data["key"]))
    service = Interrupted(data["path"], key, MAPLE, KIR, data["rules"])
    agent = reference.Client(service.handle, data["agent"]).call
    grant = data["grant"]
    fault("before_claim", selected)
    lease = harness.claim(agent, grant)
    fault("after_claim", selected)
    receipt = harness.execute(agent, grant, lease)
    fault("after_commit", selected)
    print(digest(receipt), flush=True)
    fault("after_report", selected)


def check(proof, public, retained):
    grant, receipt = proof["grant"], proof["receipt"]
    require(digest(grant) == retained and grant["chain"] == APPROVED)
    require(wire(grant["graph"]) == wire(compile_lines([1, 1])))
    require(grant["tenant"] == "north" and grant["principal"] == "user" and grant["agent"] == "agent")
    require(grant["schema"] == "uif/dag-1" and grant["argument"] == 2)
    require(grant["revision"] == 0 and grant["parent"] == "" and grant["before"] == digest(BEFORE))
    require(tenant.verify(MAPLE, public, receipt, grant))
    require(wire(receipt["body"]["result"]) == wire(AFTER))
    return recovery.checkpoint(MAPLE, public, receipt, grant)


def child(mode, data):
    return subprocess.run(
        [sys.executable, "-IB", __file__, mode],
        input=wire(data),
        stdout=subprocess.PIPE,
        env={"PATH": os.defpath},
        timeout=30,
    )


def trial(home, stage):
    lab = reference.Lab(home)
    rule = lab.rules["north"]
    rule["profiles"] = ["authorize_dag"]
    rule["delegations"]["user"]["dag"] = {
        "nodes": 3,
        "slots": 2,
        "reads": ["stock"],
        "steps": 384,
        "max_argument": 2,
        "permissions": ["reserve"],
    }
    lab.service = lab.open()
    lab.start()
    path = lab.home / "state.sqlite"
    user = partial(lab.call, "user")
    graph = compile_lines([1, 1])
    mission = digest(["glide.reservation.v1", stage, graph])
    grant = harness.submit(user, mission, "agent", 0, APPROVED[-1], 2, graph)
    # Retained outside the database before harness.claim, including in the reply-loss case.
    retained, public = digest(grant), lab.public
    prior = lab.home / "prior.sqlite"
    with closing(sqlite3.connect(path)) as src, closing(sqlite3.connect(prior)) as dest:
        src.backup(dest)
    result = child(
        "--worker",
        dict(
            path=str(path),
            key=lab.key.private_bytes_raw().hex(),
            rules=lab.rules,
            agent=lab.tokens["north", "agent"],
            fault=stage,
            grant=grant,
        ),
    )
    messages = result.stdout.decode().splitlines()
    require(result.returncode == -signal.SIGKILL and messages[-1:] == [stage])
    lab.service = lab.open()
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        revision, state = db.execute("SELECT revision,state FROM tenants WHERE t='north'").fetchone()
        status, receipt = db.execute(
            "SELECT status,receipt FROM missions WHERE t='north' AND mission=?", (mission,)
        ).fetchone()
        attempts = db.execute("SELECT count(*) FROM attempts WHERE t='north' AND mission=?", (mission,)).fetchone()[0]
    require(attempts == int(stage != "before_claim"))
    row = dict(fault=stage, revision=revision, status=status, attempts=attempts)
    if stage in FAULTS[:3]:
        require(revision == 0 and strict(state) == BEFORE and receipt is None)
        try:
            harness.recover(user, MAPLE, public, grant)
        except tenant.Denied:
            return dict(row, decision="unresolved", replayed=False), None
        raise RuntimeError("unexpected evidence for uncommitted state")

    require(revision == 1 and strict(state) == AFTER and status == "completed")
    recovered = harness.recover(user, MAPLE, public, grant)
    require(strict(receipt) == recovered)
    if stage == "after_report":
        require(messages == [digest(recovered), stage])
    proof = dict(grant=grant, receipt=recovered)
    pin = check(proof, public, retained)
    # A new interpreter with no identity or private key checks the signed history
    # read-only against the pin. No second execute call is ever issued.
    verified = child("--audit", dict(path=str(path), proof=proof, public=public, retained=retained, pin=pin))
    require(verified.returncode == 0 and verified.stdout.strip() == b"verified")
    try:
        recovery.verify_snapshot(prior, MAPLE, public, "north", digest(BEFORE), pin)
    except tenant.Denied:
        row["rollback"] = "denied"
    else:
        raise RuntimeError("stale database accepted against a newer checkpoint")
    wrong = copy.deepcopy(proof)
    # Re-sign a deliberately inconsistent fixture with the disposable test key.
    # Verification must reject broken WorldLine linkage even with a valid signature.
    wrong["receipt"]["body"]["ledger"]["outcome"]["commitment_id"] = "unrelated"
    wrong["receipt"]["signature"] = lab.key.sign(wire(wrong["receipt"]["body"])).hex()
    for candidate, key, expected in [
        (wrong, public, retained),
        (proof, "00" * 32, retained),
        (proof, public, "00" * 32),
    ]:
        try:
            check(candidate, key, expected)
        except tenant.Denied:
            continue
        raise RuntimeError("invalid WorldLine evidence accepted")
    return dict(row, decision="verified", replayed=False, head=pin["head"], stock=AFTER["stock"]), (
        public,
        retained,
        proof,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--qualify", action="store_true")
    mode.add_argument("--verify", nargs=2, metavar=("PUBLIC_KEY", "GRANT_SHA256"))
    mode.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    mode.add_argument("--audit", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        worker()
    elif args.audit:
        msg = strict(sys.stdin.buffer.read())
        pin = check(msg["proof"], msg["public"], msg["retained"])
        require(pin == msg["pin"])
        require(recovery.verify_snapshot(msg["path"], MAPLE, msg["public"], "north", digest(BEFORE), pin))
        print("verified")
    elif args.verify:
        print(json.dumps(check(strict(sys.stdin.buffer.read()), *args.verify), sort_keys=True))
    else:
        rows = []
        for stage in FAULTS:
            with tempfile.TemporaryDirectory(prefix="glide-dag-") as home:
                row, evidence = trial(home, stage)
                rows.append(row)
        public, retained, proof = evidence
        print(
            json.dumps(dict(trials=rows, public=public, grant_sha256=retained, proof=proof), sort_keys=True, indent=2)
        )


if __name__ == "__main__":
    main()
