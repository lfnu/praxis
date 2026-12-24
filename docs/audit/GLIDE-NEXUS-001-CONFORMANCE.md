# GLIDE-NEXUS-001 · Conformance and measurements

[Structured results](GLIDE-NEXUS-001-results.json) include JUnit totals and
skip counts by module, per-run Rust and Swift counts, tested revisions and
speed summaries. No raw credentials or private host logs are included.
[Reproduction instructions](../architecture/MIGRATION.md) cover the two environments.

## Test evidence

| Check | Result and scope |
|---|---|
| make ci at runtime revision 6c63ed8 | PASS on Python 3.13.18. 5,298 passed, 48 skipped, 544.06 seconds, 88.90% coverage against an 80.11% floor |
| make test-protocol, schema in CI | Pass, 10 schema tests. Desktop v1 fields retained. [Stock proposal v1](../../protocol/stock-proposal.v1.json) separately exercised in [fixture tests](../../tests/test_nexus.py) |
| make test-clients, test-gate-parity, test-lines-parity | Pass on CI toolchain. First lines parity attempt failed with Python 3.15.3. Rust CI recorded 336 passes including repeated release checks. One debug ignore covered in release |
| make test-macos | Passed after speech completion and OS-specific label fixes. Swift runs recorded 310, 290 and 102 passes |
| make check-windows, check-linux | Both cross-compilation checks passed. No native qualification |
| make test-brain | Standalone intermediate run had 5,295 passes, 48 skips and three failures. Windows and Linux dialog expectations and keyless provider registration fixed in 6c63ed8. Full Python suite passed in subsequent CI |
| Final focused rerun at 2436840 | 169 passed, no skips. Authority, Nexus, providers, profiles, Rust dialogs and vendor aliases. Includes malformed witness counts. Ran lint, schema and security again |
| MAPLE scripts/qualify-trust | 10/10 local service scenarios passed, including the Glide subrun requiring 8 passing tests. The three live trust checks skipped in offline CI ran separately here |
| Hermon Knowledge and Engine | Native kni 25/25, suite and knowledge digests checked. Five additional [real model previews](../../benchmarks/nexus-001/previews.json) for quantities 1 through 5 |
| Stock qualification | [Initial run](../../benchmarks/nexus-001/stock-proof.json) and [stricter verifier rerun](../../benchmarks/nexus-001/stock-recheck.json) each observed 52, a single receipt, 11 entries and 11 witness checkpoints |

Full CI preceded the independent verifier, benchmark and final ledger-count test.
Those additions were checked separately. Do not add overlapping counts to
estimate unique tests. The remaining skips include platform, packaging,
local speech, migration and unavailable documentation fixtures. Mypy reports
138 errors in src as an advisory check. No all-platform green claim.

## GlideBench v1 measurements

Host Apple M6 macOS 27.3 arm64. Nearest-rank elapsed times in ms. Rows have
different boundaries. Only the first two are a matched comparison.
The [inherited harness](../../scripts/bench_speed.py) uses Python 3.15.3,
seed 1, VAD, simulated speech recognition 300 ms, first token 1200 ms, decision
400 ms and 15% jitter. Five repeats of each of five scenarios ran on port 18906.

| Boundary | n | p50 | p95 | p99 |
|---|---:|---:|---:|---:|
| [Base](../../benchmarks/nexus-001/baseline.speed.json) simulated completion | 25 | 2968 | 3999 | 4026 |
| [Candidate](../../benchmarks/nexus-001/candidate.speed.json) simulated completion | 25 | 2967 | 4005 | 4028 |
| Instant scroll recognition and plan | 500 | 0.002250 | 0.002500 | 0.005041 |
| Synthetic document observe and edit | 500 | 0.011500 | 0.011875 | 0.012333 |

[Raw samples](../../benchmarks/nexus-001/glidebench.json) for the last two rows
come from [GlideBench](../../scripts/glidebench.py) on Python 3.13.18 after
20 warmups per path. They exclude capture, device I/O, inference and CAP.
A separate 200-edit sample peaked at 7,026 traced Python bytes. These paths
need no model. No end-to-end speedup or process memory bound follows.
The [contended run](../../benchmarks/nexus-001/contended.speed.json) finished
145 of 150 successfully. Five simulated clicks encountered agent_acting while
other tests were running. Retain the refusals separately from isolated timings.

| Dimension | Evidence and limits |
|---|---|
| Intent and ambiguity | 5/5 narrow grammar cases, including ambiguous and appended instructions |
| Grounding, changes and wrong targets | Fixed point hit 2/4, missed both moved targets. Unique accessibility label selected 2/4 and abstained twice on duplicates. Synthetic geometry only |
| Consequence detection | All six sampled unqualified actions required confirmation under managed policy. Unmeasured recall on arbitrary applications |
| Authorization and recovery | Decline and revoked principal both denied per service run. One committed effect per lost-reply run. No duplicate observed |
| Task success | Each managed run independently verified one bin revision. The in-memory document adapter has separate unit tests |
| Model and efficiency | Qwen3 0.6B Q4_K_M, 74 input and 29 output tokens per managed proposal, 646.91 and 622.50 ms. Five preview calls ranged from 695.71 to 793.06 ms. Startup, pack checks and authorization excluded |
| Privacy | Four synthetic snapshots had no sampled raw label or app marker. Zero network bytes in microbenchmark is a harness assumption. No process-wide egress measurement |
| Knowledge and missions | Pinned policy used for both runs. No measured reuse benefit, model-call reduction or compiled MAPLE mission comparator |

These tests do not establish industrial latency, privacy or universal safety targets.
