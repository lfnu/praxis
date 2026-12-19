"""Build the pinned Rust engine into this interpreter's virtual environment."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig
import tempfile

ROOT = Path(__file__).resolve().parents[1]
NAME = "_praxis_engine"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, help="package builder's target site-packages directory")
    stage = parser.parse_args().stage
    if stage is None and sys.prefix == sys.base_prefix:
        raise SystemExit("Use the project virtual environment to build the native engine.")
    target = ROOT / "clients/target/native"
    # Keep the user and checkout paths out of compiled panic locations.
    cargo_home = Path(os.environ.get("CARGO_HOME", Path.home() / ".cargo"))
    env = {**os.environ, "PYO3_PYTHON": sys.executable, "PYO3_BUILD_EXTENSION_MODULE": "1"}
    flags = env.get("CARGO_ENCODED_RUSTFLAGS")
    options = flags.split("\x1f") if flags else env.get("RUSTFLAGS", "").split()
    options.extend(
        f"--remap-path-prefix={path}={label}"
        for path, label in ((Path.home(), "home"), (cargo_home, "cargo"), (ROOT, "praxis"))
    )
    env["CARGO_ENCODED_RUSTFLAGS"] = "\x1f".join(options)
    subprocess.run(
        [
            "cargo",
            "build",
            "--locked",
            "--release",
            "--manifest-path",
            "clients/Cargo.toml",
            "--target-dir",
            str(target),
            "-p",
            "praxis-runtime",
            "--features",
            "python",
            "--lib",
        ],
        cwd=ROOT,
        env=env,
        check=True,
    )
    filename = {"darwin": f"lib{NAME}.dylib", "win32": f"{NAME}.dll"}.get(sys.platform, f"lib{NAME}.so")
    dest = (stage or Path(sysconfig.get_path("platlib"))) / (NAME + sysconfig.get_config_var("EXT_SUFFIX"))
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        staged = Path(tmp) / dest.name
        shutil.copyfile(target / "release" / filename, staged)
        os.replace(staged, dest)
    print(f"Installed {dest.name}")


if __name__ == "__main__":
    main()
