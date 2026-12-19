# GLIDE-NEXUS-001 · Baseline and discovery

## R00 · Local scope

Glide was clean on feat/nexus-005-go at `ad29d84ee3ce6b1001474438b12a5b5c8351642d`
with https://github.com/mapleaiorg/glide.git as origin and no submodules.
The local main reference 37b47f7 predates that work. The feature branch
preserves it and the Freefall ancestor 67d375713405aab12cea4bc5eadab121d822af71.
[License](../../LICENSE), [notice](../../NOTICE.md) and upstream records remain intact.

### Sibling source revisions

| Repository | Local HEAD | Use |
|---|---|---|
| mapleaiorg/maple | 24d0d0eeabed32f875a68720526508083813c3cc | CAP v1, witness, trust suite |
| mapleaiorg/platform | 07fa164e5dc0ed82d0d940cc0d4ad6daa434799e | Platform boundary |
| hermonai/hermon | 59bcb6292739811cbe2ad3dee9852b3048f81bbe | Local SDK and CPU harness |
| hermonai/hermon-infra | ce1c1d2df4a6800da1f25ef9ebe4a552a95ad030 | Identity and revocation |
| hermonai/knowledge | 6d17ac9c6080935a6c439fa89913179cd4d34003 | Native kni compiler and verifier |
| hermonai/packs | 6e55e4adebb471d6ca0625d0c9831c11f8fd3023 | Catalog reference |
| hermonai/specs | 06fe4fec2d33fdf56afeeb0b4cc75e17a445b21c | Specification reference |
| hermonai/wish | 1992ddc3e3aaa2ef5d6dbdc93829d3c0090504dd | Product boundary |

Organization discovery also located hermonai/wishcode and mapleaiorg/code.
Neither was checked out or qualified. No sibling source edits were needed.

MAPLE references included the UIF03 MapleAI-Hermon Master Blueprint v1.0,
ADR 006 Local Mission Kernel, docs/audit/nexus/REPORT.md, R01 and R02 reports,
NEXUS-003 stack architecture, NEXUS-004 trust closure and the local NEXUS-005
directive. The blueprint catalogs MHA. Separate MHA texts and a standalone
005 qualification report were unavailable for this review. Only the local
implemented CAP contract was used for effects.

## What the entry points actually do

| Surface | Finding at baseline |
|---|---|
| [Python brain](../../src/glide/brain/loop.py) | Streams decisions, uses capture, accessibility and grounding, then dispatches guarded commands. A successful driver return alone cannot prove a business result. |
| [Authority](../../src/glide/authority/) | Existing CAP path primarily covered locally escalated commands. A permitted click could still cause a write. |
| [Server](../../src/glide/server/dispatch.py), [MCP](../../src/glide/mcp/) | Wire and tool paths need separate coverage from CLI dispatch. Native clients retain OS privileges. |
| [Swift](../../app/Sources/) and [Rust](../../clients/) | Headless approval and preference handling required review. Language parity tests cover portions of policy and grammar. |
| [Profiles](../../src/glide/profiles/) and [providers](../../src/glide/providers/) | Profile routing and safety enforcement lagged the product architecture. No qualified native Hermon stock path existed. |
| [Packaging](../../packaging/) | Installer integrity and update trust are separate. See the [security review](GLIDE-NEXUS-001-SECURITY.md). |

## Reproduction

Apple M6, macOS 27.3 (26C62), Darwin 27.3.0 arm64. Run the base in a separate
worktree with the repository development environment and Python 3.15.3. Keep
the default speed harness isolated. The detached worktree under /tmp did not
have adjacent MAPLE sources. Counts therefore differ from the primary checkout.

| Base target | Observation |
|---|---|
| make test-brain | 5,263 passed, 48 skipped, 2 failed |
| make ci | 5,261 passed, 50 skipped, 2 failed in Python |
| make test-gate-parity, test-protocol, test-clients | Passed |
| make test-lines-parity | Failed at U+1C89 and U+1C8A in accessibility element tables |
| make test-macos | VoiceOver onboarding expectation differed on this host |
| make bench-speed | Default port conflict. Isolated five-run [baseline](../../benchmarks/nexus-001/baseline.speed.json) passed |

The download stub could return success without a nonempty artifact. The
[installer](../install.sh) now rejects that case before hashing. Python 3.15
Unicode 17 and the pinned Rust tables disagreed. The CI interpreter 3.13.18
passes the unchanged corpus. Python 3.15 support remains open. Swift onboarding
now checks the actual OS permission name. The speech test waits for completion
with a bounded timeout. See [current results](GLIDE-NEXUS-001-CONFORMANCE.md).
