"""LFNU Praxis Studio. Local, replayable drafts with no desktop or registrar operations."""

from __future__ import annotations

import json
import sys

from .. import native

LIMIT = 512 * 1024


def evaluate(data: str) -> dict:
    if not hasattr(native.engine, "study"):
        raise ValueError("Studio needs the current Rust engine. Run make native.")
    return json.loads(native.engine.study(data))


def pathway(book: dict | None = None) -> dict:
    """Expose a scoped next step to other agents. Never return learner writing."""
    report = evaluate(native.encode({"book": book} if book is not None else {}))
    card = next(c for c in report["concepts"] if c["id"] == report["next"])
    return {
        "course": report["course"],
        "revision": report["book"]["revision"],
        "goal": report["goal"],
        "next": card["id"],
        "inference": card["inference"],
        "case": card["trial"],
        "question": card["question"],
        "source": card["source"],
        "authority": "local-draft",
    }


def command(args):
    try:
        if args.replay:
            if args.mentor:
                raise ValueError("Replay runs without a model.")
            data = sys.stdin.buffer.read(LIMIT + 1)
            if len(data) > LIMIT:
                raise ValueError("Maximum request size is 512 KiB.")
            book = json.loads(data)
            if not isinstance(book, dict):
                raise ValueError("Expected a saved notebook.")
            print(json.dumps(pathway(book), ensure_ascii=False))
        else:
            from .server import serve

            try:
                serve(args.mentor)
            except KeyboardInterrupt:
                print("Studio stopped.")
    except (ValueError, NotImplementedError, RecursionError) as exc:
        print(f"Cannot start Studio. {exc}", file=sys.stderr)
        return 2
    return 0


def add_parser(sub):
    p = sub.add_parser("studio", help="start a local learning studio or replay a saved notebook")
    p.add_argument("--replay", action="store_true", help="read a notebook on stdin and print the next case as JSON")
    p.add_argument("--mentor", help="enable optional hints through a local ollama:MODEL, lmstudio:MODEL or vllm:MODEL")
    p.set_defaults(func=command)
