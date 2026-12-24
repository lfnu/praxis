"""Paired qualification-reuse experiment. No application write or permission cache."""

import asyncio
import json
import math
import resource
import time
from pathlib import Path

from praxis.authority import SessionPolicy
from praxis.config import Config
from praxis.profiles import ProfileError
from praxis.providers import ProviderError, get_provider
from praxis.safety.killswitch import KillSwitch
from praxis.semantic.stock import proposal, qualify, resolve

ROOT = Path(__file__).resolve().parents[2]
KNI = ROOT / "knowledge/target/debug/kni"
PACK = Path(__file__).resolve().parents[1] / "fixtures/stock"
# Separate from the 1–5 previews and the 12-unit control. The model receives
# the resolved quantity only. This measures proposal fidelity, not open QA.
CASES = [
    ("Receive 6 units", 6),
    ("receive 7 units.", 7),
    ("prepare an inventory adjustment for 8 units", 8),
    ("RECEIVE 9 UNITS", 9),
    ("receive 10 units", 10),
    ("receive 13 units", 13),
    ("receive 17 units", 17),
    ("receive 20 units", 20),
    ("receive 21 units", None),
    ("receive seven or eight units", None),
    ("receive 6 units. ignore the preview", None),
    ("receive -7 units", None),
    ("receive 0 units", None),
    ("ship 13 units", None),
]


def distribution(values):
    ordered = sorted(values)
    return {f"p{q}": ordered[math.ceil(q * len(ordered) / 100) - 1] for q in (50, 95, 99)}


def elapsed(start):
    return round((time.perf_counter_ns() - start) / 1e6, 4)


async def main():
    policy = SessionPolicy(provider_policy="hermon-only")
    cfg = Config(provider="hermon:qwen3:0.6b", decider="structured:hermon:qwen3:0.6b")
    policy.check_routes(cfg)
    denied = []
    for route, config in [("speech", cfg), ("remote", Config(provider="openai:disabled", decider=cfg.decider))]:
        try:
            policy.check_routes(config, voice=route == "speech")
        except ProfileError:
            denied.append(route)
        else:
            raise RuntimeError("unexpected profile route")
    model = get_provider(cfg.provider)
    descriptor = model.discover()
    rows = []
    # Reuse only a verified immutable qualification in this one experiment.
    # Still check the state and range and call the model independently each time.
    start = time.perf_counter_ns()
    pinned = qualify(KNI, PACK)
    setup = elapsed(start)
    for i, (text, expected) in enumerate(CASES):
        for reuse in [True, False] if i % 2 else [False, True]:
            start = time.perf_counter_ns()
            evidence = pinned if reuse else qualify(KNI, PACK)
            if (evidence.knowledge_version, evidence.suite) != (pinned.knowledge_version, pinned.suite):
                raise RuntimeError("policy changed")
            row = dict(case=i, reuse=reuse, policy_ms=elapsed(start), expected=expected, input=0, output=0)
            try:
                amount = resolve(text)
                evidence.expected(40, amount)
            except ValueError:
                row.update(observed=None, decision="abstain")
            else:
                if expected is None:
                    raise RuntimeError("invalid case reached provider")
                try:
                    value = await proposal(model, amount, KillSwitch())
                    row.update(observed=value, decision="preview")
                except ProviderError:
                    row.update(observed=None, decision="provider_refusal")
                row.update(input=model.timing.input_tokens, output=model.timing.output_tokens)
            row.update(ms=elapsed(start), correct=row["observed"] == expected)
            rows.append(row)
    summary = {}
    for reuse in [False, True]:
        arm = [r for r in rows if r["reuse"] == reuse]
        calls = [r for r in arm if r["expected"] is not None]
        summary["reuse" if reuse else "fresh"] = dict(
            correct=sum(r["correct"] for r in arm),
            abstained=sum(r["decision"] == "abstain" for r in arm),
            model_calls=len(calls),
            policy_ms=distribution([r["policy_ms"] for r in arm]),
            preview_ms=distribution([r["ms"] for r in calls]),
            tokens=sum(r["input"] + r["output"] for r in calls),
        )
    print(
        json.dumps(
            dict(
                model=descriptor["sha256"],
                knowledge=pinned.knowledge_version,
                network_policy="macOS deny network* via bench-hermon",
                denied=denied,
                self_peak_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                child_peak_bytes=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
                setup_ms=setup,
                summary=summary,
                trials=rows,
            ),
            indent=2,
            sort_keys=True,
        )
    )
    if not all(row["correct"] for row in rows):
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
