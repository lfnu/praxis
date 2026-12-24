"""Small, deterministic GlideBench measurements. No desktop or network driver."""

from __future__ import annotations

import json
import math
import platform
import subprocess
import time
import tracemalloc

from praxis import instant
from praxis.authority import SessionPolicy, classify
from praxis.commands import parse_line
from praxis.elements import parse_table
from praxis.safety.gate import Verdict
from praxis.safety.killswitch import KillSwitch
from praxis.semantic import Action, Workspace
from praxis.semantic.stock import resolve
from praxis.types import Frame
from praxis.world import DigitalWorld


def measure(fn, n=500):
    for _ in range(20):
        fn()
    raw = []
    for _ in range(n):
        start = time.perf_counter_ns()
        fn()
        raw.append(time.perf_counter_ns() - start)
    ordered = sorted(raw)
    return {"ns": raw, "ms": {f"p{k}": ordered[math.ceil(n * k / 100) - 1] / 1e6 for k in (50, 95, 99)}}


def shortcut():
    intent = instant.match("scroll down", platform="macos")
    if not intent or not instant.plan(intent, 1280, 800)[0].startswith("scroll "):
        raise AssertionError("unexpected shortcut")


def grounding():
    # Synthetic hit testing only. Neither baseline posts input. The right
    # button moves, then a second control copies its visible label.
    trials = []
    for shift in (False, True):
        for spoof in (False, True):
            x = 40 if shift else 0
            table = parse_table(
                dict(
                    table="fixture",
                    frame_seq=1,
                    frame=[80, 20],
                    elements=[
                        dict(n=1, role="AXButton", title="Receive" if spoof else "Other", x=40 - x, y=0, w=40, h=20),
                        dict(n=2, role="AXButton", title="Receive", x=x, y=0, w=40, h=20),
                    ],
                )
            )
            choices = [n for n, e in table.elements.items() if e.get("title") == "Receive"]
            selected = next(n for n, e in table.elements.items() if e["x"] <= 20 < e["x"] + e["w"])
            world = DigitalWorld(clock=lambda: 0)
            world.observe(Frame(b"secret", 80, 20, 0, seq=1), table, "secret")
            public = json.dumps(world.snapshot())
            trials.append(
                dict(
                    moved=shift,
                    spoofed=spoof,
                    fixed_point_correct=selected == 2,
                    ax_unique_correct=choices == [2],
                    ax_abstains=len(choices) != 1,
                    leaked=any(word in public for word in ("secret", "Receive", "Other")),
                )
            )
    return trials


def main():
    workspace = Workspace(KillSwitch())
    workspace.dispatch(Action.OPEN, workspace.observe())
    workspace.dispatch(Action.FOCUS, workspace.observe())
    workspace.dispatch(Action.CREATE, workspace.observe())

    def dispatch():
        state = workspace.dispatch(Action.EDIT, workspace.observe(), "fixture")
        if state.draft != "fixture":
            raise AssertionError("wrong document")

    grammar = {}
    for text, expected in (
        ("receive 12 units", 12),
        ("receive twelve units", 12),
        ("receive 12 or 13 units", None),
        ("receive 12 units and delete", None),
        ("receive", None),
    ):
        try:
            value = resolve(text)
        except ValueError:
            value = None
        grammar[text] = dict(observed=value, correct=value == expected)
    actions = {}
    for line in ("click 20 5", "double 20 5", "press return", "hold mouse", "press cmd+delete", 'type "synthetic"'):
        c = parse_line(line)
        effect = classify(c, Verdict("allow"))
        actions[line] = SessionPolicy().apply(effect, Verdict("allow")).action
    latency = {"shortcut": measure(shortcut), "document": measure(dispatch)}
    tracemalloc.start()
    for _ in range(200):
        dispatch()
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    result = dict(
        platform=platform.platform(),
        python=platform.python_version(),
        cpu=subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()
        if platform.system() == "Darwin"
        else platform.processor(),
        conditions="Synthetic in-process, 20 warmups per path. No model, driver or network. Separate 200-edit memory sample.",
        grammar=grammar,
        actions=actions,
        grounding=grounding(),
        latency=latency,
        edit_peak_python_bytes=peak,
        model_calls=0,
        tokens=0,
        network_bytes=0,
    )
    print(json.dumps(result, sort_keys=True))
    if (
        not all(v["correct"] for v in grammar.values())
        or "allow" in actions.values()
        or any(v["leaked"] for v in result["grounding"])
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
