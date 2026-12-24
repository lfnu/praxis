# Running the NEXUS-001 source preview

Use the [tested revisions](../audit/GLIDE-NEXUS-001-BASELINE.md) in adjacent
directories under MapleProjects. Start in glide. Use a clean development
environment. Dependency installation may require a network connection.
Runtime qualification uses synthetic records and local processes only.

## Prepare the preview

The measured host used macOS arm64, Python 3.13.18 and the Rust toolchains
pinned by the projects. Keep the 3.13 environment separate if the default uses
3.15. Their Unicode tables differ on the existing Rust parity corpus.

```bash
uv venv --python 3.13.18 .scratch/nexus/py313
export GLIDE_PYTHON="$PWD/.scratch/nexus/py313/bin/python"
make venv PY="$GLIDE_PYTHON"
(cd ../knowledge && cargo build --locked --bin kni)
(cd ../hermon && cargo build --locked --release -p hermon-cli --features engine-cpu --bin hermon-harness-provider)
scripts/stock-demo --intent "receive 12 units"
```

Use an already provisioned Qwen3 0.6B Q4_K_M GGUF. The wrapper looks under
`~/.ollama/models/blobs/sha256-7f4030143c1c477224c5434f8272c662a8b042079a0a584f0a27a1684fe2e1fa`.
Set GLIDE_HERMON_MODEL to an absolute path to the identical file if necessary.
No model server is required. The [adapter](../../src/glide/providers/hermon.py)
checks the SDK and model. Review the local executable and build it from the
pinned source. A changed pack, missing provider or incomplete qualification
must stop the workflow. Never substitute a remote provider for this test.

## Exercise the managed path

Use a non-root macOS account with Secure Enclave, Swift and PostgreSQL tools
(initdb, pg_ctl and psql). The script creates a private disposable cluster
on a Unix socket, applies Hermon Infra migrations and tears the fixture down.
No production tenant, credential or desktop permission is required.

```bash
(cd ../maple && cargo build --locked -p maple-kernel-effect --bins)
(cd ../hermon-infra && cargo build --locked -p hermon-auth --bin hermon-introspect)
scripts/stock-demo --qualify
scripts/stock-demo --intent "receive 12 units" --apply
```

Qualification exercises the built-in case with scripted approval. For manual
use, review the preview and enter APPLY when prompted. Every invocation starts
at 40. A successful run reports 52, one receipt and witness coverage. The
scenario tests loss of an application reply within one run. It does not restore
a deleted fixture. If verification fails, treat the effect as unresolved.
Do not retry an uncertain write against a real application.

## Existing users and automation

Dry-run remains the default. Remove headless auto-approval flags and route
prompts to an attended client. A request to disable monitoring cannot authorize
live input. An unanswered prompt ends the action. Configure a trusted profile
key explicitly when required. Unqualified managed writes can now require
additional authority or fail closed. Do not disable the policy to regain access.
Use [the coverage review](../audit/GLIDE-NEXUS-001-SECURITY.md) before enabling
any managed surface. There is no production data migration or v1 wire upgrade.

## Validate

```bash
make ci PY="$GLIDE_PYTHON"
make test-lines-parity test-gate-parity PY="$GLIDE_PYTHON"
"$GLIDE_PYTHON" scripts/glidebench.py
make bench-speed ARGS="--runs 5 --label candidate --port 18906"
```

Run the speed harness alone on a free port. The sibling trust suite has its
own prerequisites and is separate from offline CI. See the [test record](../audit/GLIDE-NEXUS-001-CONFORMANCE.md).
