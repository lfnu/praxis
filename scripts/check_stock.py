"""Independent fixture verifier. The parent separately verifies the CAP chain."""

import hashlib
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()


def verify(path: Path, data: dict):
    p = data["plan"]
    r = data["receipt"]
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        rows = db.execute("SELECT stock,revision,active FROM bin").fetchall()
        effects = db.execute("SELECT id,args,result,grant_id FROM effects").fetchall()
    after = dict(stock=40 + p["units"], revision=2, active=True)
    if (
        p["before"] != {"stock": 40, "revision": 1, "active": True}
        or p["expected"] != after
        or p["target"]["key"] != "receiving/bin-A"
        or type(p["units"]) is not int
        or not 1 <= p["units"] <= 20
        or r["capability"] != "inventory.adjust"
        or r["verified"] is not True
        or r["outcome"] != "done"
        or r["post_state_digest"] != digest(after)
        or rows != [(after["stock"], 2, 1)]
        or effects != [(p["effect_id"], digest(p), digest(after), r["grant_id"])]
    ):
        raise ValueError("receiving record, approved plan or receipt mismatch")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), json.load(sys.stdin))
