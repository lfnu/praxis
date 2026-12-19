# Glide Profiles

**One Glide runtime. Many intelligence profiles. Independent domain ecosystems.**

A Glide Profile is a versioned, optionally signed declaration of how one deployment of
MapleAI Glide behaves: what it calls itself, which knowledge it uses, which
capabilities it may exercise, which effects need confirmation, which models it
prefers, and how it is evaluated. Profiles let Demeter, Athena, Pheme, Themis
or any organisation specialise Glide without forking a security-critical
desktop agent.

Status: **Preview.** The format, its JSON Schema, the validator, signatures and
the `glide profile` command ship in this tree. Use `glide run --profile FILE` to enforce capability, confirmation and mode restrictions in a CLI session. Add `--trusted-key ID=BASE64` to require a trusted signature. Capture restrictions are planned. See [consequence authority](../ecosystem/CONSEQUENCE-AUTHORITY.md).

---

## 1. Principles

1. **A profile declares; it is never authority.** Loading a profile cannot
   grant an OS permission, turn a confirmation off or bypass the safety gate.
2. **Deny by default.** `authority.denyByDefault` must be `true`. A capability
   a profile does not list is not available under it.
3. **The safety floor is out of reach.** Sending, deleting, paying, entering
   credentials, quitting apps and closing windows always ask, whatever a
   profile says (`glide.profiles.SAFETY_FLOOR`). A profile can add to this
   list, never remove from it.
4. **Unknown fields are errors.** A new field that tries to switch something
   off fails validation instead of being ignored.
5. **Specialise, don't fork.** Domain logic lives in knowledge packs,
   capability adapters and evaluation suites that the domain owns. Glide owns
   interaction, execution and the floor.

## 2. Format

Profiles are TOML (`*.glide.toml`, the same format as Glide's config) or JSON
(`*.glide.json`). YAML in design documents is the same structure; the
validator reads TOML and JSON. The schema is
[`src/glide/profiles/glide-profile.v0alpha1.schema.json`](../../src/glide/profiles/glide-profile.v0alpha1.schema.json).

```toml
apiVersion = "mapleai.org/glide/v0alpha1"
kind = "GlideProfile"

[metadata]
id = "org.example.research-assistant"   # reverse-DNS, unique per publisher
version = "0.1.0"                       # semver
publisher = "org.example"

[experience]
displayName = "Research Assistant"
interactionModes = ["voice", "text", "screen"]   # voice | text | screen | live

[intelligence]
providerPolicy = "hermon-preferred"     # any | hermon-preferred | hermon-only | local-only
preferredModels = ["openrouter:anthropic/claude-haiku-5.5"]
knowledgePacks = [{ id = "org.example.research-methods", version = "^1.0.0" }]

[capabilities]
required = ["browser.read", "document.prepare"]
optional = ["document.export"]

[authority]
denyByDefault = true                    # required, and must be true
confirmationRequired = ["document.publish"]
deny = ["system.settings"]

[observation]
capture = "screen"                      # screen | app (Private mode, needs targetApps)
excludeApps = ["com.1password.1password"]

[execution]
dryRunFirst = true
allowedModes = ["dry-run", "background", "guide"]
defaultMode = "background"
maxMissionDurationSeconds = 900
missionPath = "never"                   # never | consequential | always (MAPLE, phase 5)

[evidence]
requireExecutionRecord = true
requireArtifactReferences = true

[economy]
budgetProfile = "org.example.default-budget"

[[evaluation.suites]]
id = "research-assistant.smoke"
minPassRate = 0.9

[lifecycle]
minGlideVersion = "0.3.0"
updateChannel = "stable"
rollback = true
```

### Sections

| Section | Responsibility | Enforced today |
|---|---|---|
| `metadata` | Identity, version, publisher, provenance | Schema |
| `experience` | Name, interaction modes, domain vocabulary, greeting | Schema |
| `intelligence` | Provider policy, preferred models, decider, Hermon Knowledge Packs | Schema and policy consistency (local-only and hermon-only) |
| `capabilities` | Capabilities the profile needs or may use | Schema; required, optional and denied must not overlap |
| `authority` | Deny-by-default, extra confirmations, denials | Schema; the floor is always added |
| `observation` | Whole screen or Private mode, target and excluded apps, remote frames | Schema; Private mode needs a target; local-only forbids remote frames |
| `execution` | Allowed and default modes, dry run first, duration, mission path | Schema; the default mode must be allowed |
| `evidence` | Execution records, artifact references, retention | Schema |
| `economy` | Budget profile, cost ceiling per mission | Schema |
| `evaluation` | Domain test suites and pass thresholds | Schema |
| `lifecycle` | Minimum Glide version, update channel, rollback | Schema |

### Capability names

`domain.verb`, lower case, at least two parts: `browser.read`,
`document.prepare`, `external.send`, `instrument.control`. The safety floor
uses `app.quit`, `credential.enter`, `data.delete`, `external.send`,
`payment.submit` and `window.close`. The capability registry that maps names to
concrete adapters and gate rules arrives in phase 4; until then names are
declarations checked for shape and consistency.

## 3. Effective policy

`glide profile show PROFILE` prints what a valid profile means once Glide's own
rules are applied:

```bash
glide profile show profiles/reference/research-assistant.glide.toml
```

```json
{
  "id": "org.mapleai.reference.research-assistant",
  "alwaysConfirm": ["app.quit", "credential.enter", "data.delete", "document.publish",
                    "external.send", "payment.submit", "window.close"],
  "providerPolicy": "hermon-preferred",
  "allowedModes": ["dry-run", "background", "guide"],
  "...": "..."
}
```

## 4. Signatures

Profiles are signed with Ed25519 by their publisher. The signature is
detached (`PROFILE.sig`, JSON with `algorithm`, `keyId`, `value`) and covers the
**canonical form** of the parsed profile: sorted keys, compact separators,
UTF-8. A TOML profile and its JSON spelling therefore share one signature.

```bash
glide profile keygen --out publisher.key            # prints the public key (base64); the file is 0600
glide profile sign my.glide.toml --key publisher.key --key-id org.example/2026-12
glide profile validate my.glide.toml --trusted-key org.example/2026-12=<public key>
```

Signature states: `unsigned` (no `.sig`), `verified`, `untrusted` (a valid
record by a key the caller did not trust) and `invalid` (a broken or altered
signature, which fails validation). Trust distribution (organisation key
lists, Maple Guard-managed trust, revocation) is part of phase 4. Keep private
keys off the repository and off GitHub, like the update-signing key.

## 5. Lifecycle

1. **Author** the profile next to the domain's knowledge packs and evaluation
   suites.
2. **Validate** with `glide profile validate` in the domain's CI.
3. **Evaluate** against the declared suites (phase 4 adds a runner that drives
   Glide in dry-run against fixture apps and reports the pass rate).
4. **Sign** with the publisher key.
5. **Distribute** through an organisation's managed channel or a profile
   registry (phase 6).
6. **Update or roll back** as declared in `lifecycle`; a profile that fails
   validation or signature checks is never loaded, and the previous version
   stays active.

## 6. Reference profiles

| Profile | Tier | Shows |
|---|---|---|
| [`reference/research-assistant`](../../profiles/reference/research-assistant.glide.toml) | Reference | The generic profile from the Glide plan |
| [`reference/field-lab-assistant`](../../profiles/reference/field-lab-assistant.glide.toml) | Domain reference | A Demeter-style field and lab profile: Private mode, instrument control denied, mission path for consequential effects |
| [`personal/private-local`](../../profiles/personal/private-local.glide.toml) | Personal | Local models only, no frame leaves the machine |
| [`developer/coding-companion`](../../profiles/developer/coding-companion.glide.toml) | Developer | Next to a coding agent, `git.push` denied |
| [`enterprise/governed-operations`](../../profiles/enterprise/governed-operations.glide.toml) | Enterprise | Hermon-only, Private mode in approved browsers, full evidence |

All of them are validated by `tests/test_profiles.py`.

## 7. What profiles must never be able to do

- Grant or broaden OS permissions (Screen Recording, Accessibility, Microphone,
  Input Monitoring).
- Disable or weaken the safety gate, the kill switch or the confirmation floor.
- Enable Drive mode without the user's own "Allow Drive mode" setting.
- Read password fields or send their contents anywhere.
- Send frames to a remote model when the user chose Private or local-only
  operation.
- Execute code shipped inside the profile. Profiles are data.

A change to the schema or validator that would allow any of these is a
security bug.
