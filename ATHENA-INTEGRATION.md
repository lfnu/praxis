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
