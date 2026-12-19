# LFNU Praxis · Review a plan before sharing a screen

Start with a question the user can answer. In the pendulum lab, ask which variable should stay fixed when changing the angle. Let the agent propose a hint, then check whether its plan leaves the decision with the person at the keyboard.

## Run a local rehearsal

From a source checkout with Python 3.13 and Rust 1.98.1 available, build the engine in the project environment. No account or running desktop client is needed for review.

```sh
make native
.venv/bin/praxis review --status
printf '%s\n' 'say "What should stay fixed?"' 'point 20 60 "Angle"' 'click 20 60' |
  .venv/bin/praxis review --mode guide
```

The first two lines get **preview**. The click gets **revise** because Guide leaves the action to the user. Remove that line and ask the user to set the angle. The coordinates above are illustrative. Review never checks whether the control is actually there.

For a second example, try a close shortcut. The reviewer tracks held keys across lines. Remove the final line to see the reminder to release them.

```sh
printf '%s\n' 'hold cmd' 'press w' 'release all' |
  .venv/bin/praxis review --platform macos --json
```

## Connect an agent

With the native engine installed, restart `praxis mcp` and call **`praxis_review`**. It takes the same request as the standalone Rust executable. The CLI above takes plain command lines instead. Use screenshot pixels and specify the target platform even when the agent runs on a different machine.

```json
{"platform":"macos","mode":"dry-run","width":1280,"height":800,"lines":["hold cmd","press w","release all"]}
```

| Checkpoint | How the harness should respond |
|---|---|
| `preview` | Show the hint or observation for review. |
| `observe` | Obtain a fresh, permitted observation and check the intended target. |
| `ask` | Explain the effect and request the person's decision. Check for unsaved changes before closing. |
| `revise` | Change the proposed step, then review the whole plan again. |

`first_checkpoint` is the first step beyond preview, counting from one, or null. Check every step. `next` prioritizes revision, then release of held input, then inspection. A successful command means the report was produced. All reports have `authorized: false` and `preview_only: true`. Never pipe the report into an executor. Any actual action still requires the live safety checks, current permissions and confirmations.

The review tool never opens a desktop session, takes a screenshot, posts input or calls a model. It cannot validate a live element ID, focus, a profile grant, a recipient or the meaning of a sequence of edits. Reports omit argument text. The caller and its logs may still have the original request. Keep sensitive content out of prompts.

Use 1–64 lines, up to 8,192 UTF-8 bytes each and 64 KiB for the entire JSON request. Dimensions are 1–65,536 pixels per axis. Supported platforms are `macos`, `windows` and `linux`. Only `guide` and `dry-run` are valid preview modes.

## Embed without Python

```sh
cargo build --locked --release --manifest-path clients/Cargo.toml --bin praxis-review
echo '{"platform":"linux","mode":"guide","width":1280,"height":800,"lines":["click 20 60"]}' |
  clients/target/release/praxis-review
```

Send one JSON object on stdin. Read the report on stdout. Invalid requests exit with code 2. This binary has no desktop executor.

## Runtime and compatibility

The [Rust runtime](../clients/brain/runtime/) handles streamed reply ordering and retries, line parsing, accessibility tables and target matching, drawing budgets, common voice shortcuts, coordinates, key combinations, event planning and deterministic rule checks. Python still manages model providers, live sessions, capture and audio integrations, persistence, ATHENA integration, higher-level policy and the execution handoff. The Python safety checks retain an independent veto. Dry-run remains the default.

The adapter uses PyO3 0.30.1 with the stable CPython 3.11 ABI for in-process calls. The project pins this dependency in the Rust workspace lockfile. Rebuild after updating the source or changing Python versions, then restart running sessions.

- `make app` builds the extension when Cargo is available. A Python-only package installation omits it.
- `PRAXIS_ENGINE=auto` uses the extension installed in the active interpreter's package directory when present. Incompatible builds need `make native`.
- `PRAXIS_ENGINE=rust` requires the engine. A few Python-only values such as unpaired surrogates still use the reference implementation.
- `PRAXIS_ENGINE=python` runs the reference path. All pre-existing commands remain available. The new review tool requires Rust.
- `make test-native` checks the adapter, fixtures, streaming retries, live target selection, MCP and Guide. Run `PRAXIS_ENGINE=python make test-gate-parity test-lines-parity` with Python 3.13 for the reference Unicode tables.
