# GLIDE-NEXUS-001 · Security review

## Scope and decision

Synthetic data only. The trust boundary includes the local OS, installed
client and executor, sibling binaries, database and policy inputs. No assertion
of containment against a compromised same-user process. Managed production
use remains blocked.

| Entry point | Current protection | Gap or residual risk |
|---|---|---|
| [CLI](../../src/glide/cli.py), [local gate](../../src/glide/safety/gate.py) | Dry-run default, live monitor required, mandatory prompts survive legacy switches | Standalone heuristics cannot identify every consequential action or spoofed label |
| [Brain](../../src/glide/brain/loop.py), [CAP](../../src/glide/authority/session.py) | Managed activation, writes and unqualified shortcuts can become effect.unknown even after local allow. Check command digest, grant and fresh observation before execution. Disable fallback for authority-bound actions | JPEG digest and a two-second freshness check cannot establish native window identity or prevent every race |
| [Wire dispatch](../../src/glide/server/dispatch.py) | Managed mode blocks unsupported mutating wire commands. Prompt floor preserved on shared routes | No equivalent state-bound end-to-end grants for every server, MCP, instant, routine and native path. Profile enforcement differs across entry points |
| [Swift headless](../../app/Sources/glide-client/Connect.swift), [Rust](../../clients/core/src/session.rs) | Reject static approvals for mandatory prompts. Python and Rust gate parity exercised | Privileged clients remain trusted. No native attestation of every OS action |
| [Synthetic workspace](../../src/glide/semantic/) | Session references, revision checks, policy and stop checks | Volatile synthetic document operations have no native driver and no general MAPLE authorization |
| [Receiving](../../src/glide/semantic/stock.py) | Bound plan and effect ID, separate approval, fresh single-use grant, locked revision check, effect record and independent read | Assumes an honest fixture database. Receipt loss requires reconciliation. No general distributed exactly-once guarantee |
| [Hermon](../../src/glide/providers/hermon.py) | Pinned SDK and model, short text only, policy checked outside model, no tool or media delegation | Local native provider is trusted. Other configured providers can send context off-device. No measured network isolation guarantee |

### What was tested

[Authority tests](../../tests/test_authority.py) and [fixture tests](../../tests/test_nexus.py)
cover missing or mismatched authority, stale references, refusal, changed state,
untrusted labels, extra instructions, interruption and lost replies. The
[service run](../../benchmarks/nexus-001/stock-proof.json) denied a declined
request and revocation during approval. A separate process checked the stock,
revision, plan and grant against the receipt. The MAPLE witness ran under the
same OS user. The test Secure Enclave key required no Touch ID. Scripted approval
is restricted to the built-in disposable scenario.

Session snapshots omit raw labels. The integration report retains digests,
model counts and synthetic outcomes. The wrapper uses a private temporary
directory and a local PostgreSQL socket. A hard kill can leave temporary data.
Do not export service directories, tokens, signing material or raw session logs.

### Supply chain and packaging

No new dependency was added. The [CI gate](../../scripts/ci/gate.py) and
Makefile run pinned dependency checks, Python advisory scans, Rust advisory,
license and source checks, leak detection and workflow checks. They passed.
The pip scan covers the supplied pins with --no-deps. Zizmor ran offline with
one suppression. Advisory data and configured scans provide bounded coverage.

The [download check](../install.sh) rejects empty files. A checksum hosted next
to a binary cannot authenticate the publisher by itself. The production
[update key registry](../../src/glide/update_keys.json) is empty. Provision
verified release and recovery keys out of band, test signed updates, downgrade
and rollback protection, and qualify platform packages before distribution.
