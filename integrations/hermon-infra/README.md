# Hermon Infra provider

**Status: Planned (roadmap phase 3).**

Hermon Infra serves Hermon models from MapleAI-managed or private
infrastructure. For Praxis it is the `hermon-infra` vendor: the same wire
contract as [Hermon Engine](../hermon-engine/README.md), with deployment
concerns on top.

## Contract additions

- **Endpoint pinning.** Enterprise profiles name the exact host; Praxis refuses
  any other host, redirect or proxy for this provider (the same rule
  `whisper-local` uses for loopback).
- **Region and residency.** The consent screen names the region the endpoint
  declares, and profiles can require one.
- **Private deployment.** A customer-operated Hermon Infra on a private network
  is treated like a local model for disclosure purposes only when it is on a
  loopback or explicitly trusted private address.
- **Metering.** Usage is reported by Hermon Infra, not by Praxis. Praxis adds no
  telemetry; a profile's `economy` section sets ceilings Praxis enforces locally.
