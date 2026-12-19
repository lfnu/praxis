# Deploying a source preview

1. Use an isolated account with synthetic files and no access to student records. Build from a reviewed commit. See [Mac setup](../README.md#install) and [Windows and Linux](../clients/README.md).
2. Run `make ci` on a prepared build host. Review skipped platform cases and test on native systems. Check disclosure, recipient selection, stop behavior, profile rejection and recovery before approving use.
3. Start with Dry-run or Guide. Keep Live off and confirmations on. Configure local planner, decision and speech services when data must stay on the device. Verify destinations independently. Do not assume an example profile changes routing.
4. Keep logs and evidence under local access control. Delete synthetic history, notes and exports after the pilot. Revoke permissions and credentials when retiring a machine.

The [release workflow](../.github/workflows/release.yml) checks version tags, builds the three installers, gathers SHA-256 checksums and a GitHub dependency-graph SPDX SBOM, requests provenance and prepares a draft. A maintainer must review the artifacts. Ad-hoc signing supports development only. Keep production keys off the repository, configure the release environment, review dependencies and publish a trusted update key before distributing managed updates. No LFNU update key is bundled here.
