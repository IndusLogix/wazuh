# IndusLogix Wazuh Development

This repository is the IndusLogix fork of the Wazuh core project. It remains
an open-source, GPLv2-licensed fork. IndusLogix-specific proprietary services
must not be added to this repository.

The [product blueprint](PRODUCT_BLUEPRINT.md) is the source of truth for the
commercial platform's components, dependencies, integration contracts,
milestones, and delivery gates.
The [hybrid delivery plan](HYBRID_DELIVERY_PLAN.md) turns the selected
Wazuh-plus-Siemint direction into repository boundaries and near-term gates.

Track baseline evidence and remaining gates in [M0 baseline](M0_BASELINE.md).
The [maintenance procedure](MAINTENANCE.md) covers upstream synchronization
and corresponding-source and notices handling.
See the [M1 interface inventory](M1_INTERFACES.md) and
[M1 local completion report](M1_REPORT.md) for the integration skeleton.
The [M1 security and robustness review](SECURITY_REVIEW.md) records findings
that gate live use, including intake-integrity and availability defects. The
separate Siemint checkout is now beside this public fork.

## Repository boundaries

| Area | Repository | License/visibility |
| --- | --- | --- |
| Wazuh agent and manager changes | `IndusLogix/wazuh` | Public, GPLv2 |
| Wazuh rules or decoders derived from this repository | `IndusLogix/wazuh` | Public, GPLv2 |
| Proprietary EDR control plane | Separate repository | Private, proprietary |
| Proprietary analytics and detection services | Separate repository | Private, proprietary |
| Proprietary web application | Separate repository | Private, proprietary |
| Deployment integration | Review case-by-case | Preserve component boundaries and notices |

Proprietary components should integrate with Wazuh through versioned network
APIs or event streams. Do not copy Wazuh source, rules, decoders, or other
GPL-covered data into a proprietary repository. Distribution and packaging
plans require a license review before release.

## Local development

Wazuh recommends Ubuntu 24.04. On Windows, use WSL 2 with Ubuntu 24.04 or a
Linux development host. Follow the upstream guides:

- [Toolchain setup](../dev/setup.md)
- [Build from sources](../dev/build-sources.md)
- [Run from sources](../dev/run-sources.md)
- [Test execution](../dev/test-execution.md)

Typical manager build:

```bash
make -C src TARGET=manager deps
make -C src TARGET=manager DEBUG=1 -j4
```

Typical Linux agent build:

```bash
make -C src TARGET=agent deps
make -C src TARGET=agent DEBUG=1 -j4
```

The manager and agent share one build tree. Run
`make -C src clean-internals` before switching targets.

### Reproducible development container

The repository root contains `.devcontainer/devcontainer.json`. It builds the
upstream Ubuntu 24.04 Wazuh development image recipe locally, so it does not
depend on access to Wazuh's private prebuilt container image.

Requirements:

- Docker Desktop with WSL 2 integration, or Docker Engine on Linux;
- Visual Studio Code with the Dev Containers extension; and
- enough disk space for the compiler toolchain and Wazuh dependencies.

Open the repository in VS Code and select **Dev Containers: Reopen in
Container**. The first build installs GCC 14, CMake, CMocka, Python, Go,
Docker-in-Docker, coverage tools, and the recommended editor extensions. The
post-create step initializes Git submodules and runs the repository policy
checks.

Do not place credentials in `devcontainer.json`, VS Code settings, source
files, or committed environment files. Supply development secrets at runtime
through an approved secret manager or an untracked local environment file.

### Compliance checks

Run the local fork-boundary check with:

```bash
python3 tools/induslogix/check_repository_policy.py --all
```

The `IndusLogix compliance` GitHub Actions workflow also runs the upstream SPDX
classifier tests, checks SPDX headers on changed files, verifies the
third-party notices table, and rejects obvious proprietary material or private
product directories. These checks are guardrails and do not replace release
license review.

## Git workflow

The remotes should be:

```text
origin    https://github.com/IndusLogix/wazuh.git
upstream  https://github.com/wazuh/wazuh.git
```

Use short-lived branches based on `main`:

```text
feature/<issue>-<description>
fix/<issue>-<description>
chore/<description>
```

Keep upstream synchronization commits separate from IndusLogix changes. Avoid
large reformatting commits because they make future upstream merges harder.

## Initial roadmap

### Phase 0: Governance and baseline

1. Protect `main`; require pull requests and passing checks.
2. Record the upstream commit used for every release.
3. Establish CODEOWNERS after team GitHub handles are confirmed.
4. Produce a clean manager and Linux-agent build from Ubuntu 24.04.
5. Run the relevant unit and integration smoke tests without modifications.

Exit criterion: a reproducible, documented baseline build and test report.

### Phase 1: Integration contracts

1. Inventory supported Wazuh APIs and event outputs.
2. Define versioned schemas for endpoint inventory, detections, response
   requests, and response results.
3. Build a small open-source adapter here only if Wazuh-side changes are
   required; otherwise keep the integration in the proprietary control plane.
4. Add contract tests and compatibility/version negotiation.

Exit criterion: an end-to-end event and response proof of concept with no
proprietary code inside this repository.

### Phase 2: EDR minimum viable product

1. Endpoint and agent inventory.
2. Detection ingestion and normalization.
3. Investigation timeline and evidence retention.
4. Audited response actions with explicit authorization and rollback where
   possible.
5. Tenant isolation, RBAC, secrets management, and signed communications.

Exit criterion: a controlled internal pilot on test endpoints.

### Phase 3: Production hardening

1. Threat modeling and secure code review.
2. Upgrade, rollback, disaster-recovery, and data-retention testing.
3. Performance, scale, and failure-injection testing.
4. SBOM, dependency scanning, artifact signing, and release provenance.
5. Legal review of licenses, notices, trademarks, packaging, and distribution.

Exit criterion: a release candidate supported by operational runbooks and
security evidence.

## First development milestone

The first milestone should make no product behavior changes. Deliver:

- a pinned Ubuntu 24.04 development environment;
- successful manager and Linux-agent debug builds;
- a baseline unit-test report;
- an architecture decision record for the GPL/proprietary boundary;
- an API/event inventory for the first EDR integration proof of concept.
