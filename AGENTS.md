# AGENTS.md

Instructions for AI coding agents (Claude Code, Codex, Cursor, Maple Code,
Wish Code and others) and for the people who drive them. Read this before
changing anything in this repository. [CONTRIBUTING.md](CONTRIBUTING.md) has the
full contributor rules; this file is the short, strict version.

## What this repository is

LFNU Praxis is a computer-use agent: it sees the user's screen and can move
their mouse and type on their keyboard. A bug here does not fail a request; it
clicks the wrong button on someone's real computer. Act accordingly.

- Python brain: `src/praxis` (planner, decision models, providers, safety gate,
  tasks, MCP, Praxis Profiles).
- macOS client: `app/` (Swift, macOS only).
- Windows and Linux clients and the Rust brain: `clients/` (Rust workspace).
- Wire contract: `protocol/praxis-protocol.v1.json`.
- Architecture and invariants: [ARCHITECTURE.md](ARCHITECTURE.md).

## Hard rules

1. **Never weaken the safety floor.** Do not remove or relax confirmations for
   sending, deleting, paying, entering credentials, quitting apps or closing
   windows. Do not add a code path that reaches an executor without the safety
   gate (`src/praxis/safety/gate.py`, `clients/brain/gate`). If a task seems to
   require it, stop and ask the human.
2. **Never skip, disable or loosen a test to get green.** Fix the code or
   report the failure.
3. **Tests stay offline.** No network, no real screen capture, no real input.
   Use the fakes (`providers/fake.py`, `decide/fake.py`, `httpx.MockTransport`,
   synthetic frames, the Rust fake backends).
4. **Dry-run stays the default.** Anything that injects input goes through
   `act/executor.py`, the gate and the kill switch.
5. **No telemetry, no keys on disk, no secrets in code, fixtures or history.**
6. **Pin exact versions** for any new dependency and say why it is needed.
   Prefer the standard library and the dependencies already pinned.
7. **Change the protocol schema first**, then the brain, the Swift client and
   the Rust crates, and run `make test-protocol`.
8. **Parity before replacement.** Porting Python to Rust? Keep both until the
   generated parity cases agree (`make test-gate-parity`,
   `make test-lines-parity`).
9. **Keep upstream attribution.** Do not edit `LICENSE` except to add
   copyright lines, and do not rewrite files under `docs/upstream/`.
10. **Do not rewrite working architecture to match a diagram.** The target
    shape in ARCHITECTURE.md is reached by small, tested steps.

## Commands

```bash
make venv                     # .venv with the brain and dev tools
make test-brain               # Python tests (offline)
make test-clients             # Rust client and Rust brain tests (any OS)
make test-protocol            # the wire contract against every implementation
make test-macos               # Swift tests (macOS only)
make ci                       # the merge gate: lint, tests, security
.venv/bin/praxis profile validate profiles/reference/research-assistant.praxis.toml
```

Running only what you changed is fine while iterating; run the relevant
`make` target before you hand work back.

## Naming

- Product: **LFNU Praxis** on first mention and in titles, **Praxis** after.
- Code: `praxis` (Python package and command), `Praxis*` (Swift targets),
  `praxis-*` (Rust crates), `PRAXIS_*` (environment variables),
  `org.lfnu.praxis.*` (bundle and package identifiers).
- Ecosystem names: MapleAI, MAPLE (Runtime, Harness, Guard, Resonance,
  WorldLine), Hermon (Engine, Infra, Knowledge, Studio), Wish, Wish Code,
  Maple Code. Use them exactly as written.
- "Freefall" appears only where it credits the upstream project.

## Where new work goes

| Work | Place |
|---|---|
| A new model provider | `src/praxis/providers/<vendor>.py` + `VENDORS` + mocked test |
| A new decision backend | `src/praxis/decide/<name>.py` + registry + mocked test |
| A new command line | `src/praxis/commands.py`, the Rust `lines` crate, the protocol, all clients |
| Praxis Profile format | `src/praxis/profiles/` (schema and validator) and `docs/profiles/` |
| A reference profile | `profiles/<tier>/<name>.praxis.toml`, validated by `tests/test_profiles.py` |
| MAPLE or Hermon integration | `integrations/<target>/` contract first, then code |
| A product or design decision | `docs/` with its status (Shipping, Preview, Planned) stated |

## Writing style for docs and user-facing text

Plain, direct sentences. Say what is shipping and what is planned, and never
present a plan as a feature. Name what leaves the user's computer and where it
goes. No marketing claims without a measurement or a source.
