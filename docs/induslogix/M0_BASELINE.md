# M0 baseline evidence and reproduction

Status: In progress. M0 is not approved for product feature development.

## Baseline identity

- Upstream-derived checkout: `bbd1cea999dd661483c3e5f51345385caa853319`.
- Source version: `5.1.0 alpha0` (`VERSION.json`).
- Assessment date: 2026-11-04.
- Environment: Ubuntu 24.04.3 LTS, GCC 14.2.0, CMake 3.30.5.
- History is shallow; upstream synchronization ancestry has not been verified.
- Existing build artifacts are incremental evidence, not a clean-build result.
- At the initial assessment, fork setup files (including the development
  container, compliance workflow, policy checker and IndusLogix documentation)
  were untracked. They are being placed on a review branch; record its merge
  commit before using CI results as baseline evidence.

Record the final fork commit and upstream commit separately for every release.
The checkout above identifies the starting source, not approval of its changes.

## Evidence collected

| Check | Result | Evidence |
| --- | --- | --- |
| SPDX classifier and shell integration tests | PASS, 125 tests | `python3 -m unittest discover -s .github/scripts -p 'test_*.py'` |
| Third-party README table | PASS, 50 entries | `python3 src/engine/tools/third-party-notices/generate.py readme --check README.md` |
| Fork boundary policy | PASS | `python3 tools/induslogix/check_repository_policy.py --all` |
| Fork documentation | PASS | `python3 docs/tools/check-docs.py docs/induslogix` |
| Manager configuration vectors | PASS, 6 valid and 35 invalid fixtures | Existing `src/build/bin/wazuh-manager-conf --skip-file-checks -f <fixture> validate`; expected exit codes 0 and 1 respectively |
| Python configuration-schema parity | PASS, zero discrepancies | `python3 src/shared_modules/manager_config/tests/parity.py src/shared_modules/manager_config/schema/wazuh-manager.schema.json src/shared_modules/manager_config/tests/vectors` |
| Manager debug build | PASS, exit 0 | `make -C src TARGET=manager DEBUG=1 -j2`; Engine and manager executables produced |
| Linux-agent debug build | PASS, exit 0 | Separate tracked-source copy at `/tmp/m0-agent-checkout`, sharing downloaded external dependencies; `make -C src TARGET=agent DEBUG=1 -j1`; agent executables produced |
| Manager/agent unit tests | Pending | Follow `../dev/test-execution.md` |
| Installed manager/agent smoke tests | Pending | Requires isolated lab and configured Indexer credentials/certificates |
| Second-developer or CI reproduction | Pending | Required by the M0 gate |

The initial SPDX run had seven failures because
`.github/scripts/check_spdx.sh` contained CRLF line endings. Normalizing that
script to LF made all 125 tests pass. `.gitattributes` already requires LF for
shell scripts; no product behavior was changed.

The first local agent configuration failed because the manager dependency set
lacked Berkeley DB and other agent-specific dependencies. A sandboxed fetch
failed DNS resolution. A network-enabled retry fetched the pinned libdb, popt,
lua, rpm, dbus and libbpf-bootstrap dependencies, after which the agent build
was retried. Neither this copied source tree nor the incremental manager tree
establishes a clean independent reproduction.

Working logs for this assessment are under `/tmp/m0-*.log`. They are temporary
and must be copied into a CI artifact or retained evidence bundle before a
baseline is approved. Never include secrets or customer data in that bundle.
Completed local check output is retained in
[2026-11-04 check evidence](baseline/2026-11-04-checks.txt).
Both local debug builds subsequently completed with exit status zero. The
[built artifact hashes](baseline/2026-11-04-builds.sha256) identify the Engine,
manager utilities/daemons and Linux-agent executables. This closes the local
build attempts, not the independent clean-build or unit/lab-test gates.

## Reproduction procedure

The manually dispatched `IndusLogix M0 build baseline` workflow
(`.github/workflows/induslogix_baseline.yml`) provides separate clean Ubuntu
24.04 jobs for manager and agent debug builds. It retains source/toolchain
identity, dependency/build logs, governance-check results and artifact hashes
for 30 days. It has not yet been run. A green build workflow does not replace
the unit, lab smoke, review or independent-reproduction gates below. Archive
its evidence outside expiring CI storage when accepting a baseline.

1. Use Ubuntu 24.04 and the root development container. Record the source
   commit, container image digest, tool versions, and submodule commits.
2. Run the SPDX, fork-boundary, and notices checks listed above. Retain their
   complete outputs and exit codes.
3. In a fresh manager checkout run:

   ```bash
   make -C src TARGET=manager deps
   make -C src TARGET=manager DEBUG=1 -j2
   ```

   Require exit status zero and retain the build log. Verify the Engine at
   `src/build/engine/wazuh-engine` and the manager daemons in `src/build/bin/`.
4. In a separate fresh Linux-agent checkout run:

   ```bash
   make -C src TARGET=agent deps
   make -C src TARGET=agent DEBUG=1 -j2
   ```

   Require exit status zero and retain the agent executable inventory.
   Different CMake build directories in the same checkout are insufficient:
   some output paths are fixed. If reusing a checkout, preserve evidence and
   run the documented `clean-internals` target before switching targets.
5. Use separate test checkouts, or preserve the production build artifacts
   before enabling `TEST=1`. Run the manager and agent CMocka suites, relevant
   C++ suites, Engine tests, and Python framework/API suites using
   [Test execution](../dev/test-execution.md). Record suite counts, skipped
   tests, exit codes, and failures. Zero selected tests is not a pass.
6. Install the manager and agent in an isolated lab using
   [Run from sources](../dev/run-sources.md). Provision a compatible Indexer
   and the credentials/certificates described in the reference manual.
   Verify startup, enrollment, agent connectivity, one collected event reaching
   the Indexer, inventory synchronization, API authentication, and clean stop.
   Record exact versions and commands; do not treat CLI help as an end-to-end
   smoke test.
7. Have a second developer or CI runner reproduce the clean builds and tests.
   Attach its source identity and evidence before approving M0.

## Remaining delivery gates

- Complete clean manager and Linux-agent builds and retain artifact hashes.
- Merge the reviewed fork setup and record the actual development image
  digest; a versioned base-image tag and a feature lockfile alone do not pin all
  packages installed by the Dockerfile.
- Complete unit and lab smoke tests with a reviewed baseline report.
- Validate fork branch protection and assign IndusLogix repository owners.
- Verify upstream ancestry with sufficient fetched history.
- Review the [maintenance and source procedure](MAINTENANCE.md).
- Close or explicitly accept the findings in the
  [M1 security and robustness review](SECURITY_REVIEW.md), beginning with the
  critical repository-boundary issue.
- Complete the architecture and threat-model reviews below.

## Architecture and threat-model review schedule

These are milestone-relative review gates; owners and calendar dates remain
unassigned and require the team's agreement.

| When | Review | Required participants | Evidence |
| --- | --- | --- | --- |
| Before M0 approval | Fork boundary, license inventory, build/source provenance | Engineering maintainer and license reviewer | Accepted boundary decision and baseline evidence |
| Before M1 implementation | Gateway trust boundaries, tenant identity, event authentication, replay and retention | Engineering, security, operations | Reviewed data-flow diagram, threat model, contract fixtures |
| Before M3 lab response | Command authorization, expiry, replay prevention, result verification, emergency disable | Security and response owners | Approved action threat model and negative test results |
| Before external distribution | Notices, corresponding source, packaging and operations | Engineering, operations, license reviewer | Release checklist and retained source bundle |

The [product blueprint](PRODUCT_BLUEPRINT.md) defines the architectural boundary;
this schedule does not assert that a review or approval has already happened.
