# Hermon Knowledge integration

**Experimental fixture.** See [the receiving policy](STOCK.md). General profile resolution remains planned.

Praxis Profiles name Hermon Knowledge Packs (HKP) by id and version:

```toml
[intelligence]
knowledgePacks = [{ id = "org.demeter.field-observation", version = "^0.2.0", required = true }]
```

## Contract

1. **Resolve.** Praxis asks Hermon Knowledge to resolve each pack to a
   qualified version. A required pack that cannot be resolved stops the
   profile from loading; an optional one is skipped with a visible note.
2. **Compile.** Hermon's compiler (HKO, KIR) turns a pack into what Praxis can
   use:
   - domain vocabulary for speech and planning,
   - per-app knowledge (like today's per-app notes, but qualified and versioned),
   - semantic capability adapters for the interaction ladder (rung 2), each
     naming the capability and authority it needs,
   - verification conditions for the operations it knows.
3. **Qualify.** Every compiled artifact carries its pack id, version and
   qualification evidence. Praxis records which artifacts were used in the
   execution record.
4. **Bound.** Knowledge never carries authority. An adapter that a pack
   provides still goes through the gate and the profile's capability list.

## Tests to write first

- A profile with an unresolvable required pack does not load.
- An adapter from a pack cannot call an executor without passing the gate.
- The execution record names every pack artifact that shaped a plan.
