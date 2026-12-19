"""Check the installed bridge against Python, including non-JSON API callers."""

from __future__ import annotations

import io
import json
import os
import sys
from types import SimpleNamespace

import pytest

from praxis import commands, draw, instant, native, review
from praxis.act.events import HeldState, plan_events, release_all
from praxis.act.mapping import Mapping
from praxis.safety.gate import SafetyGate, Verdict


def test_explicit_backend_selection(monkeypatch):
    if os.environ.get("PRAXIS_ENGINE") == "rust":
        assert native.engine.PRODUCT == "praxis"
    monkeypatch.setenv("PRAXIS_ENGINE", "python")
    assert native._load() is None
    monkeypatch.setenv("PRAXIS_ENGINE", "rust")
    monkeypatch.setattr(native.sysconfig, "get_path", lambda _: "/missing/engine")
    with pytest.raises(RuntimeError, match="missing"):
        native._load()
    monkeypatch.setenv("PRAXIS_ENGINE", "auto")
    assert native._load() is None


def test_python_only_never_advertises_an_unavailable_review(monkeypatch):
    monkeypatch.setattr(native, "engine", None)
    with pytest.raises(ValueError, match="make native"):
        review.review(["wait 5"], "macos", 100, 100)
    assert commands.parse_line('type "text"').args == {"text": "text"}


def test_independent_python_veto(monkeypatch):
    from brain_host import as_brain_host

    as_brain_host(monkeypatch, "macos")
    gate = SafetyGate(platform="macos")
    monkeypatch.setattr(native, "engine", SimpleNamespace(rules=lambda *args: (None, False)))
    monkeypatch.setattr(gate, "_python_rules", lambda *a: Verdict("deny", "new rule"))
    action = commands.Command("click", {"x": 2, "y": 3}, "click 2 3")
    assert gate.rule_check(action).action == "deny"
    assert gate.needs_risk_check(action)


requires_rust = pytest.mark.skipif(native.engine is None, reason="run make test-native for the CPython adapter")


@requires_rust
def test_text_never_leaves_a_preview_and_no_input_is_posted(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO('say "sample answer"\ntype "sample credential"\n'))
    args = SimpleNamespace(status=False, platform="macos", mode="guide", width=40, height=40, json=True)
    assert review.command(args) == 0
    output = capsys.readouterr().out
    assert "sample" not in output
    report = json.loads(output)
    assert report["preview_only"] and report["authorized"] is False
    assert [step["checkpoint"] for step in report["steps"]] == ["preview", "revise"]
    assert report["first_checkpoint"] == 2


@requires_rust
def test_review_is_bounded_and_accounts_for_platform_and_held_keys():
    for platform, key in [("macos", "cmd"), ("windows", "ctrl"), ("linux", "ctrl")]:
        report = review.review([f"hold {key}", "press w", "release all"], platform, 800, 600)
        assert report["steps"][1]["checkpoint"] == "ask"
        assert not report["release_required"]
        assert review.review(["press w"], platform, 800, 600)["steps"][0]["checkpoint"] == "observe"
    for lines in ([], ["wait 1"] * 65, ["say hi\npress w"], ["say " + "界" * 4000]):
        with pytest.raises(ValueError):
            review.review(lines, "macos", 800, 600)
    with pytest.raises(ValueError):
        review.review(["click 1 1"], "macos", 800, 600, "drive")


@requires_rust
def test_native_custom_table_and_surrogates_keep_python_contract():
    item = {"role": "AXButton", "title": "Test"}
    table = SimpleNamespace(table="t", get=lambda n: item if n == 1 else None)
    assert commands.parse_line("press #1", elements=table).args["element"] is item
    assert commands.parse_line("press #1", elements={1: item}).args["element"] is item
    assert commands.quote("\ud800") == '"\ud800"'


@requires_rust
def test_same_native_and_reference_streams_and_events(monkeypatch):
    def run():
        p = commands.LineParser(width=700, height=400, space="norm1000")
        actions = []
        for chunk in ("\u0060\u0060\u0060text\ncl", "ick 80 31\nhold shift\n", 'type "two words"\n', "press a"):
            actions.extend(p.feed(chunk))
        actions.extend(p.flush())
        held = HeldState()
        frame = Mapping(700, 400, -321.1, 50.0, 1400, 800)
        events = [e for c in actions for e in plan_events(c, frame, held)]
        events.extend(release_all(held))
        return actions, events, held, p.prose, p.in_fence, p.count

    result = run()
    monkeypatch.setattr(native, "engine", None)
    assert run() == result


@requires_rust
def test_instant_recognition_and_planning_match_reference(monkeypatch):
    phrases = [
        "the next tab",
        "scroll down by ３ lines",
        "scroll up by half a page",
        "click",
        "press the shift+f keys",
        'type "do not change me"',
        "open the Downloads folder",
        "scroll down and then click",
        "another",
        "a tiny bit more",
        "zoom in",
        "undo",
        "previous tab",
        "page up",
        "click here",
        "open it",
        "type a letter to Sam",
    ]
    phrases.extend(f"scroll {d} {n}" for d in ("up", "down") for n in range(35))

    def plans():
        for platform in ("macos", "linux", "windows"):
            for text in phrases:
                for now in (15, 15.01):
                    intent = instant.match(text, platform=platform, last_scroll=(0.0, -1, 120), now=now)
                    yield intent, instant.plan(intent, 321, 199, (0, 1)) if intent else None

    result = list(plans())
    monkeypatch.setattr(native, "engine", None)
    assert result == list(plans())


@requires_rust
def test_draw_quota_keeps_state():
    budget = draw.DrawBudget(per_turn=1)
    cmd = commands.parse_line("box 1 1 30 40 keep @a")
    assert budget.check(cmd, 0) is None
    assert budget.check(cmd, 1)
    budget.new_turn()
    budget.dismissed(["a"])
    assert budget.check(cmd, 2) is None
    assert budget.times == [0.0, 2.0] and budget.kept == {"a"}


@requires_rust
def test_retry_guard_preserves_every_prefix_and_can_handoff(monkeypatch):
    from praxis.brain.stream_guard import StreamGuard
    from praxis.providers.base import Delta

    def run(chunks):
        guard = StreamGuard()
        for chunk in chunks:
            yield (
                guard.feed(chunk),
                guard.text,
                guard.attempt,
                guard.restarts,
                guard.repeats,
                guard.reordered,
                guard.missing,
                guard.diverged,
            )

    cases = [
        [Delta("ab", 1), Delta("📚a", 0), Delta("📚", 0, 1), Delta("abc", 1, 1)],
        [Delta("abc", 1), Delta("ab", 1), "unreachable"],
        [Delta("abc", 1), Delta("xba", 0), "unreachable"],
        [Delta("a", 0), Delta("c", 2), Delta("\ud800", 1), Delta("d", 3)],
        [Delta("a", 0), Delta("b", 1, 1 << 80), Delta("a", 0, 1 << 80)],
        [Delta("a", 0), Delta("ab", 0, 1), Delta("a", 0, 0), Delta("ax", 0, 2)],
        ["same", "same", Delta("same", 0, 1), Delta("same", 4, 1), "!"],
    ]
    results = [list(run(case)) for case in cases]
    monkeypatch.setattr(native, "engine", None)
    assert results == [list(run(case)) for case in cases]


@requires_rust
def test_spoken_target_ranking_and_identity(monkeypatch):
    from random import Random

    from praxis.live.resolve import match_ax

    rng = Random(3981)
    candidates = [
        dict(
            role=rng.choice(["AXButton", "AXRow", "AXLink", "AXStaticText", "AXTextField", "unknown"]),
            title=rng.choice(["Archive", "Result", "Search results", "Camera", "Search"]),
            layer=rng.randrange(3),
            x=rng.randrange(4),
            y=rng.randrange(44),
            w=rng.randrange(4),
        )
        for _ in range(60)
    ]

    def results():
        for target in ("first result", "third link", "last result", "archive", "search field", "the button", "camera"):
            for count in (0, 1, 3, 8, 30, 60):
                hit = match_ax(target, candidates[:count])
                yield (id(hit[0]), hit[1]) if hit else None

    result = list(results())
    monkeypatch.setattr(native, "engine", None)
    assert result == list(results())


@requires_rust
def test_macos_extension_does_not_embed_the_checkout():
    if sys.platform == "darwin":
        from pathlib import Path

        library = Path(native.engine.__file__).read_bytes()
        assert os.fsencode(Path(__file__).resolve().parents[1]) not in library, "check the Mach-O install name"
