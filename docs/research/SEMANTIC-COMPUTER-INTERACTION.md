# Praxis research: semantic computer interaction

**Status: research programme.** Parts of the ladder below ship today
(accessibility actions, verified grounding, guarded coordinates); the semantic
layers are the direction of travel.

## The problem

Today's computer-use agents act through a mix of screenshots, accessibility
trees and mouse and keyboard coordinates. It works, and it is fragile:

- A button moves, and a coordinate now points at something else.
- A dialog opens between "plan" and "act", and the click lands on it.
- The app's state changes, and a correct step becomes a wrong one.
- The agent cannot say *what* it did, only *where* it clicked, so nobody can
  verify the outcome or authorise the effect.

## The idea

Understand an application in terms of **semantic objects, user objectives,
available operations, state transitions, preconditions, consequences and
verification conditions**, and keep the mission in those terms. Pixels and
coordinates become an execution detail, chosen last.

Instead of:

> click 640 380

Praxis should prefer an operation like:

> Find the active document's **Save** operation. Check that the intended
> document is the active one. Request authority for `document.save` on it.
> Invoke the supported save mechanism. Confirm that the document's revision
> changed.

### An operation, typed

```text
operation   document.save
target      document(title="Q4 plan.docx", app="com.microsoft.Word")
requires    capability document.save · authority interaction
pre         target.isActive && target.isDirty
effect      target.revision += 1
verify      target.revision > before.revision && !target.isDirty
fallbacks   native-api → adapter(word.save) → ax(press "Save") → vision("Save button") → keys(cmd+s)
```

The mission (what and why) is independent of the mechanism (how). If the
button moves, only the last rungs change.

## The interaction ladder

| Rung | Mechanism | Today |
|---|---|---|
| 1 | Qualified **native application API** (AppleScript and App Intents, COM and UI Automation patterns, D-Bus, app REST APIs) | `open` for apps, folders, links and mail drafts |
| 2 | Qualified **semantic capability adapter**, shipped by a profile or a Hermon Knowledge Pack | Planned |
| 3 | **Accessibility tree**: `press #N`, `type #N`, `focus #N`, re-checked right before acting | Shipping (macOS; Windows UIA and Linux AT-SPI in preview) |
| 4 | **Verified visual grounding**: the pointer lane (Dexter), `find`, grounding models; raw coordinates accepted only near something `find` returned in Live mode | Shipping |
| 5 | **Coordinates**, as a controlled fallback through the gate | Shipping |

A higher rung is **not** automatically safer. A native API can do more damage,
faster, than a click. Every rung passes the same authority and effect checks
(see [AUTHORITY-MODEL.md](../security/AUTHORITY-MODEL.md)).

## Research questions

1. **App models.** How small can a useful semantic model of an app be? Start
   from accessibility roles and labels, enrich with per-app knowledge, and
   measure how often the model predicts the next state correctly.
2. **Effect classification.** Given an operation and its context, can Praxis
   name its effect (`external.send`, `payment.submit`, `data.delete`) before it
   happens, with fewer false negatives than today's keyword and decision-model
   risk checks?
3. **Verification conditions.** Which conditions can be checked from
   accessibility alone, which need vision, and which need the app's API?
4. **State binding.** How does a mission bind to "this document" or "this
   account" robustly when windows, tabs and titles change?
5. **Adapters from demonstrations.** Can a qualified adapter be compiled from
   recorded demonstrations plus the accessibility tree, then qualified by
   Hermon Knowledge?
6. **Latency.** Semantic interaction must not cost the speed users feel. The
   budget: instant commands stay under 50 ms p95; a semantic operation adds no
   model round trip when an adapter already knows it.

## How we will measure it

- **Robustness suite.** FixtureApp scenarios with moved buttons, surprise
  dialogs, slow loads and changed labels. Metric: task success and wrong-target
  actions per 100 operations, per rung.
- **Effect accuracy.** A labelled corpus of operations with known effects.
  Metric: missed consequential effects (must trend to zero) and needless
  confirmations.
- **Verification coverage.** Share of operations whose outcome Praxis can verify
  without asking the user.
- **Six clocks.** Every change is measured with the existing timing pipeline
  (`praxis bench`, `make bench-speed`) so speed regressions show up.

## Milestones

| Milestone | Deliverable |
|---|---|
| S1 | Operation records: every executed line is logged with its target element, rung, and observed effect |
| S2 | Effect classifier v0 feeding the gate, measured against the corpus |
| S3 | Adapter interface and two adapters (a document editor, a browser form), loaded only through profiles |
| S4 | Verification conditions for the top 20 operations, checked automatically |
| S5 | MIR operations emitted for missions (with MAPLE) |
