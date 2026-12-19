# MAPLE GLIDE — NEXUS-001

## 1. Starting repository state

Clean feat/nexus-005-go, base ad29d84ee3ce6b1001474438b12a5b5c8351642d.
The [R00 baseline](GLIDE-NEXUS-001-BASELINE.md) records ancestry, exact sibling
revisions, unavailable references, initial failures and toolchain differences.

## 2. Architecture findings

The Python brain and native clients already support guarded interaction.
Previously, a locally allowed action could escape consequence classification.
An OS input return alone cannot verify an application outcome. The
[architecture series](../architecture/README.md) and [decision](../architecture/ADR-001.md)
separate the existing desktop protocol from the typed experiment.

## 3. Implemented capabilities

[DigitalWorld](../../src/glide/world.py) tracks bounded session observations
from frames and accessibility tables with stale-reference rejection. The
[workspace](../../src/glide/semantic/__init__.py) exercises fourteen typed
operations on volatile synthetic data. A [receiving desk](../../src/glide/semantic/stock.py)
adds a transactional SQLite effect, preview and reconciliation. R01–R03 are partial.

## 4. Security improvements

Retained mandatory confirmations across legacy switches and headless clients.
Extended managed consequence checks to unqualified activations and writes.
Recheck the command and observation before execution. Block unsupported live
managed wire mutations. See [entry points and limits](GLIDE-NEXUS-001-SECURITY.md).

## 5. MAPLE integration

The [CAP v1 experiment](../../integrations/maple-runtime/STOCK.md) uses an
independent daemon, fresh challenge, state-bound single-use grant, signed ledger
and separate witness process. A [read-only verifier](../../scripts/check_stock.py)
compares the database with the plan and receipt. This is a single CAP effect.
Compiled MIR missions and WorldLine evidence remain open.

## 6. Hermon integration

The [local text provider](../../integrations/hermon-engine/LOCAL.md) uses a
pinned Qwen3 0.6B model and Hermon CPU harness. The [receiving policy](../../integrations/hermon-knowledge/STOCK.md)
checks a native 25-case qualification and limits the receipt to 1–20 units
from 40. Hermon Infra supplies disposable identity and revocation checks.
The model has no authority to select a new capability, target or quantity.

## 7. Working reference demonstration

[Glide — Intent to Verified Outcome](../../scripts/stock-demo) accepts typed
input. Follow [setup](../architecture/MIGRATION.md) and run
`scripts/stock-demo --intent "receive 12 units"` for a preview. Manual application
requires APPLY after the preview. The scripted qualification run used temporary
data and test identity. Both accepted trials observed 40 → 52 in bin A.
No business records, desktop input or external messages were involved.

## 8. Test results

Full CI passed with 5,298 Python passes, 48 skips and 88.90% coverage. Swift
and Rust runs passed. The final focused run passed 169 tests. MAPLE trust passed
10/10 separately. See [test scope and earlier failures](GLIDE-NEXUS-001-CONFORMANCE.md)
and [machine-readable results](GLIDE-NEXUS-001-results.json).

## 9. Benchmark results

Under [synthetic conditions](GLIDE-NEXUS-001-CONFORMANCE.md), p95 planning
was 0.0025 ms and p95 in-memory editing was 0.011875 ms. Simulated session
p95 was 3,999 ms at baseline and 4,005 ms on this branch. No speedup claim.
Local model proposals in the two service runs took 646.91 and 622.50 ms.

## 10. Failure and recovery results

The [latest run](../../benchmarks/nexus-001/stock-recheck.json) denied refusal
and revocation. It dropped the application reply after commit, verified one
effect from a new process and confirmed one receipt with 11/11 witnessed
entries. [Fault tests](../../tests/test_nexus.py) cover stale targets, human
takeover, malicious text, stalled inference, lost reporting and wrong witness
counts. No general machine-restart or multi-host recovery claim.

## 11. Known limitations

No universal executor coverage, native target binding, qualified speech in
this workflow, measured egress isolation, user-presence proof, learned skill
publication or independent witness host. Python 3.15 parity and 138 advisory
type errors remain open. The full CI run preceded verifier-only and benchmark
additions, which received separate checks.

## 12. Platform qualification matrix

[Matrix](GLIDE-NEXUS-001-RELEASE-READINESS.md) covers macOS arm64 synthetic
and local-service execution. Windows and Linux cross-compile. Native operation
and packages on both remain unqualified.

## 13. Modified repositories and commits

Only mapleaiorg/glide changed. Branch feat/glide-nexus-001-knowledge-native-interaction.
Final implementation 24368405ba419cde333eb43f42f6ca4b32ad56bc. The
[ledger](../../ENGINEERING-LEDGER.md) records the sequence and how to resolve
the subsequent report-only commit. No push, merge, release or deployment.

## 14. Remaining engineering priorities

Close the gaps across executors, bind native targets and independently verify
receipts through process failure. Then measure privacy, real speech, knowledge
reuse and native installation and rollback. R04–R06 remain open.

## 15. GO / NO-GO release decision

**GO for isolated engineering review. Production NO-GO.**
The [release gates](GLIDE-NEXUS-001-RELEASE-READINESS.md) remain open.

## 16. Proposed NEXUS-002 engineering directive

[Verified execution across clients](GLIDE-NEXUS-001-NEXT-DIRECTIVE.md)
defines the next failure corpus, mission proof and native release evidence.
