# MapleAI Glide editions and commercial model

**Status: proposal.** None of the paid editions below exist yet. This document
records the intended shape so that engineering decisions today keep it
possible.

## Principles

1. **Basic local computer use stays free and open source.** No paid cloud
   account is needed to talk to your computer, see it act and stop it.
2. **We do not charge per mouse click.** Sustainable revenue comes from
   governance, managed intelligence, private deployment, specialised
   integrations and support.
3. **Safety is never a paid feature.** The safety floor, disclosure, Private
   mode and the kill switch are in every edition.

## Editions

| Edition | For | Adds | Model |
|---|---|---|---|
| **Glide Community** | Everyone | The full open-source agent: macOS app, Windows and Linux clients, any model, MCP, Glide Profiles | Free, MIT |
| **Glide Pro** | Power users | Advanced personal workflows, personal profile library, optional managed Hermon intelligence | Subscription |
| **Glide Teams** | Small teams | Shared profiles, team knowledge packs, collaborative configuration, shared evaluation | Per seat |
| **Glide Enterprise** | Organisations | Identity integration, central policy through Maple Guard, audit and evidence through WorldLine, private deployment, signed managed profiles | Annual contract |
| **Glide SDK** | Developers and ecosystems | Adapters, profile tooling, evaluation runner, embedding Glide as a capability | Free core, commercial support |
| **Glide Managed Intelligence** | Any edition | Hermon-hosted planner, decision and grounding models tuned for computer use | Usage based, metered by Hermon Infra |

## What keeps this honest

- Community remains a complete product, not a demo: the feature table above is
  additive.
- Enterprise restrictions are profiles and Guard policies on top of the same
  runtime; there is no separate "enterprise fork".
- Usage metering lives in Hermon Infra, never in Glide. Glide has no telemetry,
  in any edition.
- Pricing, packaging and trademark clearance are open decisions for MapleAI
  leadership; this page is not an offer.
