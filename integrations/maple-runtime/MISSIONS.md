# Reproducing the local mission and crash tests

Start in Glide with the sibling directory layout, model and tools in
[the setup guide](../../docs/architecture/MIGRATION.md). Use only disposable
fixtures. The scripts require test binaries and locally cached dependencies.
No production credentials, display capture, desktop input or network service.

## Receiving control and hard interruptions

```bash
export PRAXIS_PYTHON="$PWD/.scratch/nexus/py313/bin/python"
scripts/stock-demo --qualify
scripts/stock-demo --faults
```

The second command starts a fresh PostgreSQL cluster and CAP stack. It
terminates only its own fixture workers. Each boundary gets an independent
synthetic bin, fresh session, scoped grant and the built-in scripted approval.
The supervisor reopens each SQLite database read-only and compares effects
with the daemon's pending grants. Four redeemed grants remain pending by
design. The fixture data are removed after verification.

## Compiled reservation and independent readback

Build the MAPLE reference compiler and Knowledge evaluator from the
[reviewed sources](../../docs/audit/GLIDE-NEXUS-002-REPORT.md). Use the
Python 3.13 packages pinned in the platform reference requirements. The
wrapper invokes uv offline. Relative to Glide, the expected executables are
`../maple/target/debug/maple-uif` and `../knowledge/target/pinned/debug/kir-eval`.

```bash
(cd ../maple && cargo build --offline --locked -p maple-uif)
(cd ../knowledge && cargo build --offline --locked --target-dir target/pinned --bin kir-eval)
scripts/mission-demo --qualify
```

The five trials terminate the test supervisor before claim, after claim, in
the open commit transaction, after commit and after returning a report digest.
The first three end unresolved at revision zero. The last two independently
verify a single revision with stock 48. This is MAPLE's reservation fixture.
It is separate from Glide's receiving bin starting at 40.

For a detached check of the stored example, use the public key and expected
grant digest recorded before execution. The following command illustrates the
mechanics with the [published pins](../../benchmarks/nexus-002/recovery.json).
For actual assurance, obtain both through an independent trusted channel.

```bash
scripts/mission-demo --verify \
  0b3f559327e1016e1dbb9fe42fc07fa1c3dc5e2848b2e9b7ec2e0a8bd0ad5313 \
  d760d86d1fc832d33e39830be33280dfd7f2dd09e0fce0e023ee9b81969e1f87 \
  < benchmarks/nexus-002/worldline.json
```

This reads the retained signed receipt without opening a service database.
The full qualification additionally verifies a read-only snapshot, rejects
a stale backup and changes the WorldLine outcome under a fresh test signature
to ensure the verifier actually checks linkage. New runs generate fresh keys
and IDs and therefore different pins.

## Local proposal experiment

On the measured macOS host, run `scripts/bench-hermon` with PRAXIS_PYTHON
set as above. The wrapper clears inherited environment settings and denies
network operations for the process tree. Eight valid held-out quantities
and six negative examples run in alternating order with fresh qualification
or reuse of the same verified in-memory policy. No approval, identity or
grant is cached. The benchmark never applies the proposal.
