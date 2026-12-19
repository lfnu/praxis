# Hermon integration

The inherited CLI adapter can bind an optional MAPLE session to a Hermon Infra credential. A private token file is supplied with `--hermon-token-file` alongside a MAPLE socket and agent identity. The daemon resolves the principal and tenant. A conflict with supplied flags stops the launch. See [session binding and attestation](docs/ecosystem/CONSEQUENCE-AUTHORITY.md). This path does not authenticate an ATHENA course.

Dedicated [Hermon Engine](integrations/hermon-engine/README.md) and [Infra](integrations/hermon-infra/README.md) inference providers and [Knowledge Packs](integrations/hermon-knowledge/README.md) are planned. Qualify each against offline provider fixtures, scoped credential handling, destination disclosure, result provenance and unavailable-service behavior before enabling it in a campus deployment.
