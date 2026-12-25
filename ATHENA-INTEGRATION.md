# Praxis for ATHENA

The [Praxis SDK preview](src/praxis/athena.py) reads signed fixtures in memory. It cannot log in, launch an app, synchronize events, record a grade or call a registrar. Its schema is proposed by LFNU and requires agreement with ATHENA before deployment.

```mermaid
flowchart LR
  A["ATHENA ONE · planned client"] --> B["Signed read-only snapshot"]
  B --> C["Praxis SDK · check key, identity and expiry"]
  C --> D["Display mission revision and cursor"]
  C --> E["Reject mismatch or request reconciliation"]
  F["Local lab"] --> G["Draft evidence on learner device"]
```

Call `read_snapshot` with the original UTF-8 JSON bytes, detached Ed25519 signature, externally pinned campus public key, previously authenticated `Scope`, trusted current Unix time in seconds, and optionally the previous snapshot. The verifier accepts only the exact fields in this synthetic example.

```json
{"aud":"org.lfnu.praxis.snapshot.v1","tenant":"test-campus","subject":"user-1","course":"physics","mission":"experiment-1","revision":3,"cursor":21,"expires":1100}
```

At test time 1000 this fixture has 100 seconds left. A different subject, course, mission or tenant fails. Expiry must be within five minutes. A cursor may repeat or increase within a revision. Revision changes and backwards cursors require authoritative reconciliation. Never take the expected scope or verification key from the message. Test with `pytest tests/test_athena.py`.

ATHENA owns academic state. Hosted identity, role and course binding, key rotation, replay protection across process restarts, evidence upload and cross-client synchronization remain planned. A verified snapshot conveys no execution rights. Lab JSON remains an unsigned local draft.

## Local learning preview

With the current native engine, call `learning_preview(payload, signature, campus_key=key, expected=scope, now=now, previous=previous, book=draft)`. The host must authenticate the learner, select the appropriate course exercise and obtain a draft the learner chose to share. The SDK verifies the campus message first, then computes the [Solar Commons](docs/learning-studio.md) recommendation in memory.

It returns the verified snapshot and a separate summary containing `campus_revision`, `campus_cursor` and `unsigned_practice`. Draft revisions belong only to the notebook. The campus signature never covers the exercise, draft, self-reported assistance or inferred next step. A local file has no authenticated subject. Never infer enrollment or ownership from it. The summary omits learner prose. No model request, upload, grade, execution grant or review decision occurs.
