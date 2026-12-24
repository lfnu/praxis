# Consequence authority: profiles and MAPLE grants

**Status: Preview (roadmap phases 3 and 4).** Shipping in this tree, off by
default. Without `--profile` or `--maple-socket` the gate is exactly the
shipping gate.

Praxis keeps three authorities apart ([AUTHORITY-MODEL.md](../security/AUTHORITY-MODEL.md)).
This document covers the third, **consequence**: the effects a line may cause
in the world. It is implemented in `src/praxis/authority/` and, on the MAPLE
side, by `maple-kernel-effect` and the `maple-effectd` daemon (CAP v1,
MAPLE-NEXUS-003 in the MAPLE repository).

## The three layers

Every line still goes through the safety gate first. Then, in command order:

| Layer | Module | What it does | Can it lower a verdict? |
|---|---|---|---|
| 1. Effect classification | `authority/effects.py` | Names the effect behind the gate's reason: `sends:` is `external.send`, `target is button "Pay now"` is `payment.submit`, an unnamed risk is `effect.unknown` | No |
| 2. Profile session | `authority/session.py` | The session's Praxis Profile: denied capabilities are refused, `confirmationRequired` and the floor ask, a named consequence the profile neither lists nor asks for is refused (deny by default), the run's mode must be allowed | No |
| 3. MAPLE grant | `authority/__init__.py`, `authority/maple.py` | For a consequential live line: ask `maple-effectd` for a decision, sign MAPLE's challenge with the user's approver key after the user says yes, redeem the single-use grant right before the line runs, report the outcome for a signed receipt | No |

In authority-bound sessions, unqualified activation, writes, key chords and
pointer gestures can carry `effect.unknown` even after a low risk score.
Bounded navigation retains its fast path. The local safety floor always
applies. A legacy `--no-confirm` flag cannot approve a prompt.

Desktop target metadata uses the verb and a digest. Raw text and labels stay
off the CAP socket. The frame digest is rechecked against the latest fresh
capture around redemption and before dispatch. A changed or missing state
stops the command. A matching image alone cannot prove native window identity.

The [receiving fixture](../../integrations/maple-runtime/STOCK.md) supplies a
typed target and checks a revision under a database write lock.

## Managed desktop connections

[Operation negotiation](../architecture/GLA-016.md) can only add restrictions.
An operation.v1.managed client rejects an omitted or incompatible response.
The wire server has no raw-input grant transport. It blocks managed input.
CLI sessions with a CAP binding consume the approved grant once at dispatch.
An identifier already accepted by a native client cannot be admitted again
during that same session. See [fault qualification](../../integrations/maple-runtime/MISSIONS.md).

## Running it

```bash
# Profile only: the research assistant's rules apply to this session.
praxis run --live --profile profiles/reference/research-assistant.praxis.toml --text "..."

# Signed profile: refuse to start unless it verifies against this key.
praxis run --profile p.praxis.toml --trusted-key org.example=BASE64PUB ...

# With MAPLE: print this Praxis's approver key, put it in the tenant policy,
# then point Praxis at the daemon.
praxis maple enroll
praxis maple status --maple-socket ~/.maple/agent.sock
praxis run --live --maple-socket ~/.maple/agent.sock \
  --maple-tenant acme --maple-principal alice --maple-agent praxis@macbook ...
```

The same values can come from `PRAXIS_MAPLE_SOCKET`, `PRAXIS_MAPLE_TENANT`,
`PRAXIS_MAPLE_PRINCIPAL` and `PRAXIS_MAPLE_AGENT`. A configuration Praxis cannot
honour (a missing identity flag, an unreachable daemon, a profile that does
not validate or verify, a mode the profile does not allow) refuses to start.

## The protocol, from Praxis's side

```text
gate verdict ─▶ classify ─▶ profile ─▶ intend ──grant──────────────────────────▶ redeem ─▶ run ─▶ report
                                          └─approval_required─▶ user says yes ─▶ approve ─┘
```

| Step | Sent | Bound to |
|---|---|---|
| `intend` | tenant, principal, agent, session, profile, capability, target, `args_digest`, `pre_state_digest` | The SHA-256 of the line and its arguments; the SHA-256 of the frame the model saw. No pixels or text leave the machine |
| `approve` | challenge, approver public key, Ed25519 signature over `maple-cap-v1/approve\n{intent}\n{challenge}\n{pre_state}\n{standing}` | Only after the user's own yes in this confirmation |
| `redeem` | grant id, intent digest, current state digest | MAPLE refuses if the screen changed, the grant expired or was used, or the agent or principal was revoked |
| `report` | outcome (`done`, `failed`, `interrupted`), post-state digest | The signed receipt is the evidence |

Every failure is a denial: an unreachable daemon, a refusal, a timeout or a
malformed answer stops the line. The user's Esc twice still wins; a redeemed
line that a stop skipped is reported as `interrupted` so MAPLE does not hold
it for reconciliation.

## Approver key custody

T1: an Ed25519 key in `<data_dir>/maple-approver.key`, mode 0600, used only
after the user answers yes. Anyone with the user's account can read it.

T2 on macOS (MAPLE-NEXUS-004 §6): `praxis maple enroll --enclave` creates a
P-256 key inside the Secure Enclave with user presence and prints
`se-p256:<hex>` for the MAPLE policy. Each approval then needs Touch ID or the
login password; the private key never leaves the hardware, and Praxis keeps
only the enclave's wrapped blob (`<data_dir>/maple-approver.se`). The helper
is `src/praxis/authority/enclave.swift`, built on first use with `swiftc` (or
`PRAXIS_ENCLAVE`). Once enrolled it replaces the file key. TPM on Windows is
still planned.

## Hermon-bound sessions

With `--hermon-token-file` (a 0600 file holding a Hermon API key scoped to
exactly `maple:effect:v1`), Praxis asks MAPLE to `bind` the session. MAPLE
introspects the key with Hermon Infra and answers with the tenant and
principal Hermon says this is; `--maple-tenant` and `--maple-principal` are
then optional, and a value that disagrees stops Praxis. Every intent carries
the binding, and MAPLE re-checks the key with Hermon right before each
effect, so revoking it in Hermon stops Praxis's next consequential line.

## Tests

`tests/test_authority.py`: classification table; the research profile as a
session policy; a property test that profiles only escalate; signed and
tampered profiles; MAPLE grant, approval, refusal, unreachable, dry-run and
no-authority paths against a scripted server; and two end-to-end runs against
the real `maple-effectd` (fresh approval, signed receipt, witness checkpoint
and offline verification; a screen change during the question; revocation on
the admin socket). The end-to-end tests run when `../maple/target/debug/maple-effectd`
or `MAPLE_EFFECTD` exists and are skipped otherwise.
