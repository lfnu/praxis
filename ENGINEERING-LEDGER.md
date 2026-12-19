# Maple Glide engineering ledger

## GLIDE-NEXUS-001 · 2026-12-19

Local branch `feat/glide-nexus-001-knowledge-native-interaction` in
mapleaiorg/glide. Base `ad29d84ee3ce6b1001474438b12a5b5c8351642d`.
Only Glide changed. Sibling revisions are in the [baseline](docs/audit/GLIDE-NEXUS-001-BASELINE.md).

| Work | Status | Evidence |
|---|---|---|
| R00 | Complete for available sources and host | [Baseline](docs/audit/GLIDE-NEXUS-001-BASELINE.md) |
| R01 | Partial, managed effect hardening | [Security](docs/audit/GLIDE-NEXUS-001-SECURITY.md) |
| R02 | Partial, bounded objects and fixture operations | [Architecture and decision](docs/architecture/README.md) |
| R03 | Partial, local text, identity and one qualified pack | [Run guide](docs/architecture/MIGRATION.md) |
| R04–R06 | Open | [Next directive](docs/audit/GLIDE-NEXUS-001-NEXT-DIRECTIVE.md) |

[Engineering report](docs/audit/GLIDE-NEXUS-001-ENGINEERING-REPORT.md) ·
[Conformance](docs/audit/GLIDE-NEXUS-001-CONFORMANCE.md) ·
[Results](docs/audit/GLIDE-NEXUS-001-results.json) ·
[Release decision](docs/audit/GLIDE-NEXUS-001-RELEASE-READINESS.md)

## Local commits through the verified implementation

- `23ebc1df950f2eda8632b75e67ec630f68de4846` Keep mandatory prompts across the Python and Rust gates and deny headless auto-approval
- `31278f2dd5d25c11903f446dbab78c68c60b5912` Reject missing and empty installer downloads before checking hashes
- `845aec2882b8524552e58fd235c553d2882970df` Route unqualified writes through CAP, recheck grants and refuse incomplete managed sessions
- `a18980d7066f61c0011f940152e56e7ff45bcb78` Define the bounded inventory proposal and qualify a native Hermon stock pack
- `247850d38ad0574e7bd75b530f7b98ac4ad04518` Recognize AVFoundation speech completion and bound missing callbacks in the audio test
- `6e97aae35011bc0e0e71730ec0db67a7155ad65f` Stream local Hermon text through the pinned harness and restrict profile routes
- `7d75f94588fa8ea5f6bbcb2f890ff74c1071c22d` Check the OS-specific permission label in VoiceOver onboarding
- `47d4795e2f078f6f03413c8b44a35dc3ac1b8722` Track session-scoped observations and guard fourteen volatile workspace operations
- `bf540571b9dec5d58a2306196fc33ae08ef792b7` Verify a typed stock receipt with Hermon, a fresh CAP decision and restart reconciliation
- `6c63ed8077654f691a6e9de8f5dec951b20f3883` Recognize keyless Hermon routes and enforce the dialog floor on every client
- `b916a29bbb80c937e5211e86ae6349faac92aef3` Verify the single committed effect in a fresh process against the witnessed receipt
- `be3c300e2189ea37127d77d16d4ce4111a4d56b0` Record GlideBench fixture timings and matched baseline and candidate traces
- `0a2c0aef94316fbe41975b141fc752a4b74f7e5a` Preserve five local Hermon preview measurements
- `aa759c0c6eec894e9da4358dcf57cd3fc0d78f38` Document the interaction architecture, safety changes and fixture migration
- `24368405ba419cde333eb43f42f6ca4b32ad56bc` Require exactly one CAP receipt and full witness coverage in the fixture verifier
- `06594c7beb3d991b2baaee75fb68f541a697729f` Index the architecture decision and migration guide

The closing audit commit contains only the ledger and docs/audit. To resolve
its exact hash after further development, run from the project root.

```bash
git log -1 --format=%H --fixed-strings --grep='Record GLIDE-NEXUS-001 audit and decision' -- ENGINEERING-LEDGER.md
```

Resume from the next directive. Retain the current local branch and unmodified
sibling sources. No production qualification, merge, push, release or tag.
