# MAPLE GLIDE · NEXUS-002 · Verified execution across clients

**Production NO-GO.** Local engineering evidence is reproducible. No second
desktop application is admitted. The reservation exercise uses MAPLE's existing
disposable reference tenant. It does not activate a desktop integration.

## Scope and repository state

Glide started clean at 3615f025f4b0366ad68c4691b42fdea4d46222e6.
Branch `feat/glide-nexus-002-verified-execution` contains the work.
Implementation through 88c74e1468c268031afe429433bc44a174cd9ef4.
See the [ledger](../../ENGINEERING-LEDGER.md) for the local commit sequence.
Only Glide was edited. No merge, push, deployment, release tag or signing
key publication occurred. The public verification key in the synthetic proof
belongs to an ephemeral test signer.

These sibling checkouts advanced independently during the work. The relevant
mission, trust and inference interfaces did not change across these revisions.
The changes concerned audit tooling, qualification orchestration and records,
and a MAPLE account test. The separate MAPLE NEXUS-005 release gates remain open.

| Checkout | Starting reference | Last reviewed HEAD |
|---|---|---|
| mapleaiorg/maple | 24d0d0ee | 84ea41422573743ca8c355302ea665f5d520f1ab |
| mapleaiorg/platform | 07fa164e | 63b9e3c3c544f22a57eda44b3c2a733801e17b8d |
| hermonai/hermon | 59bcb629 | e48e4354510feb69c52209820a02f246887b0fab |
| hermonai/hermon-infra | ce1c1d2d | de9455a68e251cdfa6def72546977409e18c1b02 |
| hermonai/knowledge | 6d17ac9c | 6d17ac9c6080935a6c439fa89913179cd4d34003 |
| hermonai/packs | 6e55e4ad | 6e55e4adebb471d6ca0625d0c9831c11f8fd3023 |

## Enforcement and native identity

See [GLA-016](../architecture/GLA-016.md) for the entry-point inventory,
operation.v1 negotiation, opt-in document checks and failure behavior.
Managed native clients refuse raw live commands. The Python CLI consumes
a matching redeemed CAP grant only once. Unqualified movement, scrolling
and accessibility focus now receive consequence checks. Existing emergency
release and safe key navigation are preserved. Session replay checks required
fresh IDs for distinct operations in three Rust fixtures. The prior behavioral
assertions remain in place, with separate duplicate-delivery tests.

The [common corpus](../../protocol/managed-refusals.v1.json) tests raw input
refusal. [Session tests](../../tests/test_operations.py) drive the real MCP
dispatch method, Live, Insert, instant scroll and a saved Send routine with
synthetic frames and a simulated client. No named managed write reached the
client. The [Swift document cases](../../app/Tests/GlideClientTests/DocumentBindingTests.swift)
rejected ten changed or unavailable targets, cancellation during observation,
a second use and raw fallbacks. The positive control consumed a matching
binding without operating a real application.

**Open** — a signed operation format that native clients can verify independently,
equivalent Windows and Linux document binding, native takeover testing and
cross-session replay guarantees outside the transactional fixtures. Raw refusal
alone is insufficient to qualify universal authorization. Local standalone
operation still relies on the original safety floor and a trusted client.

## Recovery results

The [receiving control](../../benchmarks/nexus-002/control.json) used real local
Hermon inference, declined approval, revoked identity, lost-response injection,
an independent read and a single verified CAP receipt. Bin A moved from 40 to 52.
The approval was scripted on a disposable account. No Touch ID interaction.

[Six worker terminations](../../benchmarks/nexus-002/faults.json) used separate
synthetic bins. Each terminated worker was killed at the chosen boundary.
No action was replayed. All 25 CAP ledger entries were witnessed.

| Worker interrupted | Stock | Effects | CAP reconciliation |
|---|---:|---:|---|
| Before redemption | 40 | 0 | No redemption, unresolved |
| After redemption | 40 | 0 | Pending |
| Before commit | 40 | 0 | Pending |
| After commit | 52 | 1 | Pending |
| Before report | 52 | 1 | Pending |
| After report response | 52 | 1 | Receipt recovered and verified |

The four pending grants are expected test results. Their databases were
disposable. Losing a report is unsafe evidence on which to authorize a retry.

The [separate compiled mission](../../scripts/mission_demo.py) converted two
one-box lines into a three-node mir/dag-1 graph and invoked the qualified
convert, eligibility and reserve chain. The expected transition is 60 to 48
units, one revision. [Five process interruptions](../../benchmarks/nexus-002/recovery.json)
produced three unresolved states without a commit and two independently
verified results after commit. The verifier rejected stale snapshots, a wrong
signer, a changed retained grant, a changed result and a deliberately inconsistent
WorldLine outcome re-signed using the fixture key. The [signed example](../../benchmarks/nexus-002/worldline.json)
also passed offline verification after the database was removed.

**Open** — independent administrative custody of checkpoints and signing keys.
The verifier has no private key but runs on the same host and user account.
The WorldLine demonstration covers a local MAPLE reservation. The receiving
desk remains a separate CAP effect. No general distributed exactly-once claim.

## Local inference and policy reuse

[Raw measurements](../../benchmarks/nexus-002/hermon.json) and
[reproduction instructions](../../integrations/maple-runtime/MISSIONS.md)
cover Apple M6 arm64, macOS 27.3, Python 3.13.18 and the pinned Hermon
Qwen3 0.6B Q4_K_M CPU model. The paired experiment ran during other tests.
Each arm attempted 14 held-out cases. Eight valid quantities went to the model,
six invalid texts or out-of-range requests stopped before inference. The model
received normalized quantities. This tests bounded parsing and proposal
fidelity. It does not measure open-ended language understanding.

| Metric | Fresh qualification | Opt-in in-memory reuse |
|---|---:|---:|
| Correct decisions | 14/14 | 14/14 |
| Calls / total tokens | 8 / 816 | 8 / 816 |
| Median policy lookup, ms | 10.3916 | 0.0005 |
| Median preview, ms | 834.18 | 851.33 |
| Preview p95 / p99, ms | 989.56 / 989.56 | 934.76 / 934.76 |

One-time qualification was 21.43 ms. Nearest-rank preview percentiles use
eight samples per arm, so both tails are the maximum. No evidence for faster
median previews or fewer calls. Peak resident memory was 31,457,280 bytes for
the parent and 955,252,736 bytes for the largest child. These are separate
high-water marks. The macOS wrapper denied network operations. No packet-level
egress or bandwidth measurement was made. Hermon-only profile checks rejected
a cloud provider and voice input. The local Hermon adapter is text-only.
No installed local speech runtime or model was found in the test environment.

## Validation and platform matrix

[Machine-readable results](GLIDE-NEXUS-002-results.json) include checked
artifact hashes, per-module skips and non-additive run counts. The full CI run
started at 0e97acc while subsequent implementation work continued. Its Python
collection predates later test additions. Final focused checks cover the changes.

| Check | Observed |
|---|---|
| make ci | PASS. 5,308 Python passes, 48 skips, 88.71% coverage, 10 protocol cases, 338 Rust test executions and 708 Swift test executions |
| Focused suite | 327 passed on 3.13. Final subset of 140 passed including all 60 update cases, authority, Nexus and operations. Rust core rerun passed 62 tests |
| Python 3.15.3 | 47 passed across line parity, accessibility elements and operations. The generated AX role classes mirror Rust's pinned Unicode tables. Full 3.15 CI remains unqualified |
| MAPLE trust | 10/10 local service scenarios passed separately, including the eight-test Glide subrun |
| Supply chain | Pinned dependencies, workflow and leak checks passed. Zizmor used offline mode with one suppression. Mypy remains advisory with 138 errors |
| macOS arm64 | Native build and tests, test Secure Enclave key, disposable local services. No live target input, attended identity check, notarized package or installed rollback |
| Windows x86_64 MSVC | Cross-compiled workspace and targets, simulated sessions. UI Automation, actual input and MSI lifecycle unverified |
| Linux x86_64 GNU | Cross-compiled client and core tests. Native Wayland, X11 and AppImage lifecycle unverified |

Signed-manifest downgrade, wrong key, signature, download and integrity tests use
the existing synthetic feed. The production update registry remains empty.
No release key was provisioned and no system application was replaced.

## Next admission gate

Require a verifiable managed operation and a positive native control on each
supported OS. Repeat the denial corpus against that working path, verify
crash evidence outside the operator account and qualify attended approval,
real speech, egress and signed package rollback. Keep additional applications
out of the managed allowlist until those checks pass.
