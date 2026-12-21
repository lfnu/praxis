# GLIDE-NEXUS-001 · Release readiness

**Production NO-GO.** Suitable for local engineering review with synthetic
records on the tested host. No release version, signed distribution, merge,
deployment or public push is authorized by this report.

| Platform | Verified | Still required |
|---|---|---|
| macOS 27.3 Apple silicon | Swift tests, Python and Rust, local text inference, CAP and witness with test key, synthetic application | Attended Touch ID, permissions, real desktop takeover, speech in the stock workflow, signing, notarization, update and rollback |
| Windows | Cross-build and simulated protocol and safety tests | Native UI Automation, display and hook paths, input, MSI install, upgrade, kill and recovery |
| Linux | Cross-build and simulated protocol and safety tests | Native X11 and Wayland, permissions, real focus and stop behavior, AppImage lifecycle |
| Other CPU and OS combinations | No qualification | Reproduce the full platform suite |

R00 discovery is complete for the available environment. R01–R03 have working
increments. Release still requires coverage across every executor, trusted
object identity, hostile-content and egress measurements, independently held
witness state, verified human consent and recovery under process and service
failure. R04–R06 remain open. Mypy findings, Python 3.15 Unicode parity,
dependency provenance and update keys require disposition.

See [security](GLIDE-NEXUS-001-SECURITY.md), [conformance](GLIDE-NEXUS-001-CONFORMANCE.md)
and the [next directive](GLIDE-NEXUS-001-NEXT-DIRECTIVE.md).
