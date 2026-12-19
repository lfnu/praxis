"""Select a local engine once per process. Never load a library from the working directory."""

import importlib.machinery
import importlib.util
import json
import os
import sysconfig


def _load():
    mode = os.environ.get("PRAXIS_ENGINE", "auto")
    if mode == "python":
        return None
    if mode not in ("auto", "rust"):
        raise RuntimeError("PRAXIS_ENGINE must be auto, rust or python")
    spec = importlib.machinery.PathFinder.find_spec("_praxis_engine", [sysconfig.get_path("platlib")])
    if spec and isinstance(spec.loader, importlib.machinery.ExtensionFileLoader):
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        if module.ABI != 4 or module.PRODUCT != "praxis":
            raise RuntimeError("Incompatible Praxis engine. Run make native.")
        return module
    if mode == "rust":
        raise RuntimeError("Praxis Rust engine missing. Run make native.")
    return None


engine = _load()
# Legacy Python callers may pass unpaired surrogates, arbitrary-precision ints
# or custom non-JSON tables. Preserve the public Python API for those values.
UNSUPPORTED = (UnicodeEncodeError, OverflowError, NotImplementedError)


def encode(value):
    try:
        return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    except (TypeError, ValueError, RecursionError) as e:
        raise NotImplementedError("Not a native value") from e
