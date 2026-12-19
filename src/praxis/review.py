"""Read-only plan review. No app session, providers or input backend."""

import json
import sys

from . import native


def review(lines: list[str], platform: str, width: int, height: int, mode: str = "dry-run") -> dict:
    if native.engine is None:
        raise ValueError("Plan review needs the Rust engine. Run make native.")
    if not 1 <= len(lines) <= 64 or any(len(line) > 8192 for line in lines):
        raise ValueError("Provide 1 to 64 lines of up to 8192 bytes each.")
    request = dict(lines=lines, platform=platform, width=width, height=height, mode=mode)
    return json.loads(native.engine.review(native.encode(request)))


def command(args) -> int:
    if args.status:
        print("rust" if native.engine else "python")
        return 0
    try:
        text = sys.stdin.read(65537)
        if len(text) > 65536:
            raise ValueError("Plan exceeds 64 KiB")
        lines = text.removesuffix("\n").split("\n")
        report = review(lines, args.platform, args.width, args.height, args.mode)
    except ValueError as exc:
        print(f"Cannot review plan. {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report))
    else:
        print(f"Praxis · {report['mode']} preview · no actions authorized")
        for step in report["steps"]:
            print(f"{step['step']:2}. {step['verb']:<12} {step['checkpoint']:<9} {step['reason']}")
        if report["release_required"]:
            print("Include a release for the held keys or mouse button.")
    return 0


def add_parser(sub):
    from .platforms import PLATFORMS

    parser = sub.add_parser("review", help="check a proposed plan on stdin without seeing or controlling the desktop")
    parser.add_argument("--status", action="store_true", help="report the active runtime and exit")
    parser.add_argument(
        "--platform", choices=PLATFORMS, default={"win32": "windows", "darwin": "macos"}.get(sys.platform, "linux")
    )
    parser.add_argument("--width", type=int, default=1280, help="preview frame width in pixels (default 1280)")
    parser.add_argument("--height", type=int, default=800, help="preview frame height in pixels (default 800)")
    parser.add_argument("--mode", choices=("guide", "dry-run"), default="dry-run")
    parser.add_argument("--json", action="store_true")
    parser.set_defaults(func=command)
