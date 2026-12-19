"""Opt-in import from a previous installation. No ambient trust or replacement."""

import json
import os
import tomllib
from pathlib import Path

from .app_notes import FILE_NAME, AppNotes, AppNotesError
from .config import MAX_CONFIG_BYTES, Config, _apply

# Never transfer live mode, model routing, credentials, logging or consent.
PREFERENCES = ("stt_language", "exclude_bundle_ids", "max_edge", "jpeg_quality", "fps")


def migrate(home: Path, *, apply: bool, notes: bool) -> list[Path]:
    changes = {}
    old = home / ".config" / "glide" / "config.toml"
    if old.is_file():
        if old.is_symlink() or old.stat().st_size > MAX_CONFIG_BYTES:
            raise ValueError("unsafe or oversized source configuration")
        raw = tomllib.loads(old.read_text(encoding="utf-8-sig"))
        data = {k.replace("-", "_"): v for k, v in raw.items() if k.replace("-", "_") in PREFERENCES}
        _apply(Config(), data)
        if data:
            changes[home / ".config" / "praxis" / "config.toml"] = "".join(
                f"{key} = {json.dumps(value, ensure_ascii=False, allow_nan=False)}\n" for key, value in data.items()
            )
    source = home / ".glide" / FILE_NAME
    if notes and source.is_file():
        if source.is_symlink() or source.stat().st_size > MAX_CONFIG_BYTES:
            raise ValueError("unsafe or oversized source notes")
        apps = AppNotes(source).all()
        if apps:
            changes[home / ".praxis" / FILE_NAME] = json.dumps({"version": 1, "apps": apps})
    for path in changes:
        if path.exists() or path.is_symlink() or path.parent.is_symlink():
            raise ValueError(f"refusing to overwrite or follow {path}")
    if apply:
        for path, content in changes.items():
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                stream.write(content)
    return list(changes)


def command(args):
    try:
        paths = migrate(Path.home(), apply=args.apply, notes=args.include_notes)
    except (ValueError, OSError, AppNotesError):
        print("Import stopped. Check source format, permissions and existing destinations. No files replaced.")
        return 2
    for path in paths:
        print("Created" if args.apply else "Would create", path)
    if not paths:
        print("No eligible settings found.")
    return 0
