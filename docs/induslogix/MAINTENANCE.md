# Fork synchronization and corresponding-source procedure

## Upstream synchronization

Keep `origin` pointed at `IndusLogix/wazuh` and `upstream` at `wazuh/wazuh`.
Disable pushes to upstream. Perform synchronization on a dedicated branch,
with a clean working tree, and keep upstream merges separate from fork changes.

Before merging, fetch upstream history and tags. If the checkout is shallow,
obtain enough history to verify the merge base first. Record both the current
fork commit and the selected upstream commit. Inspect upstream release notes,
license changes, dependency locks, API changes, and migration requirements.

Merge the reviewed upstream commit into the synchronization branch. Resolve
conflicts while preserving notices and fork boundaries. Run repository policy,
SPDX, notices validation, manager/agent builds, and the relevant test lanes.
Review the result through a pull request with the two commit IDs and evidence.
Do not rewrite shared branch history as part of routine synchronization.

The baseline environment has shallow history and no locally verified upstream
tracking branch. Its starting commit alone does not establish the fork's full
upstream ancestry.

## Source and notices for distribution

For each release, the maintainer must:

1. Record the fork commit, upstream commit, submodule commits, dependency lock
   files, toolchain/container identity, build flags, and artifact checksums.
2. Inventory the licenses of modified and distributed components. The core fork
   is GPLv2; the Engine is AGPLv3-or-later, and some shared libraries are dual
   licensed. Preserve the actual component license texts and notices.
3. Prepare corresponding source for the exact shipped artifacts, including
   modifications, applicable dependency and submodule source, and the scripts
   needed to build and install them. A top-level Git archive alone does not
   include submodule or downloaded dependency source.
4. Run the repository policy, SPDX checks and third-party table validation.
   Include `LICENSE`, Engine license files, and applicable third-party notices
   in the release materials. Review notices for bundled components beyond the
   README table.
5. Verify that a clean runner can build from the retained source and documented
   dependencies. Retain build logs, test reports, checksums, SBOM and provenance.
6. Have the release license reviewer confirm the source delivery mechanism,
   applicable network-use obligations, notices, trademarks and packaging before
   external distribution. Document the source location and retention plan in
   the release record.

Keep proprietary services and their implementation outside this repository.
Use the external API/event boundary defined in the product blueprint. Release
review must assess the actual integration and distribution, not just repository
placement. Automated policy checks do not establish license compliance.
