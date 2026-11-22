# M1 security and robustness review

Date: 2026-11-16

Status: Findings recorded; repository-boundary remediation in progress. M1 remains a local synthetic
proof of concept and is not approved for live use.

Scope: Current working tree of `IndusLogix/wazuh`, the `docs/induslogix`
documentation set, and the nested `siemint/` M1 implementation.

Related: [Product blueprint](PRODUCT_BLUEPRINT.md),
[M0 baseline](M0_BASELINE.md), [M1 report](M1_REPORT.md),
[M1 interfaces](M1_INTERFACES.md).

This record captures an independent security and engineering-robustness review.
It does not replace the architecture and threat-model review gates in the
blueprint and M0 baseline. Findings are ordered by severity and must be closed
or explicitly accepted before the corresponding milestone gate.

## 1. Review method

- Read the blueprint, M0/M1 records, maintenance procedure, Siemint architecture,
  event-contract, security-architecture and validation documents.
- Inspected the fork setup, dev-container configuration, CI workflows, repository
  policy checker, Siemint source, schemas, example configuration and tests.
- Ran the available automated checks in an isolated Python 3.13 virtual
  environment with `jsonschema` installed.
- Reproduced specific integrity and availability failures with synthetic data.

## 2. Verified state

| Check | Result | Notes |
| --- | --- | --- |
| `tests.test_config`, `test_contracts`, `test_gateway`, `test_store` | PASS, 20 tests | Run in an isolated venv |
| `tests.test_transport` | NOT RUN locally | Suite shells out to `openssl`, unavailable on this Windows host; expected to run on Ubuntu CI |
| `python tools/demo.py` | PASS | Regenerated the event ID in `siemint/evidence/e2e-summary.json` |
| `python tools/induslogix/check_repository_policy.py --all` | PASS, but incomplete | Nested `siemint/` contents were not scanned (see SEC-01) |
| M0 build evidence | PARTIAL | Artifact hashes exist, but agent paths point to `/tmp/m0-agent-checkout/...` and are not independently reproducible |
| Docs vs. actual test count | MISMATCH | `M1_REPORT.md` claims 22 tests; the suite defines 25 methods, of which 20 ran locally |

## 3. Findings

Severity reflects impact on the intended multi-tenant product, assuming later
live deployment. Finding IDs are stable for tracking.

| ID | Severity | Finding | Status |
| --- | --- | --- | --- |
| SEC-01 | Critical | Proprietary `siemint/` repository was nested in the public GPL fork and invisible to the policy check | Local fix; CI unverified |
| SEC-02 | High | Intake trusts client-supplied event ID and normalized content | Open |
| SEC-03 | High | Malformed Indexer documents crash the gateway with an unhandled exception | Open |
| SEC-04 | Medium | Replay bypasses the queue cap and is not idempotent | Open |
| SEC-05 | Medium | Quarantine and audit tables are unbounded | Open |
| SEC-06 | Medium | Audit hash chain can race and does not record failed authentication | Open |
| SEC-07 | Medium | CI supply chain is not pinned and lacks security scanning | Open |
| SEC-08 | Medium | Repository policy checker has blind spots | Open |
| SEC-09 | Medium | Indexer scope by agent ID alone can cross tenant boundaries | Open |
| SEC-10 | Medium | Development container runs privileged, as root, with Docker-in-Docker | Accepted for local lab |
| SEC-11 | Low | Static bearer tokens without expiry, rotation or rate limiting | Open |
| SEC-12 | Low | HTTP service hardening and error handling gaps | Open |
| SEC-13 | Low | Persistence and operational robustness gaps | Open |
| DOC-01 | Medium | Documentation overstates the current repository and validation state | Open |

### SEC-01 (Critical): nested proprietary repository inside the public fork

**2026-11-22 update:** The Siemint checkout was moved to
`/workspaces/siemint`; its Git history and remote were preserved. The public
fork now ignores `/siemint/`, checks for embedded `.git` directories and
unapproved top-level directories, and runs regression tests for the guard in
the compliance workflow. The local guard passes. The workflow has not yet run
on a remote CI runner, so this finding remains open for CI verification.

The evidence below records the 2026-11-16 review snapshot.

Evidence:

- `git status` reports `?? siemint/`; the directory contains its own `.git`.
- `git ls-files --others --exclude-standard` lists only the directory entry
  `siemint/`, not its contents, so `check_repository_policy.py --all` passes
  without inspecting the product code.
- `siemint/.git` has origin `https://github.com/Abhisar-induslogix/Siemint.git`.
  Unauthenticated access returns HTTP 404, which is consistent with a private
  repository but cannot be confirmed from this checkout.
- `docs/induslogix/README.md` requires proprietary services to live in separate
  private repositories. `M1_REPORT.md` states the implementation is not nested
  and has no GitHub remote. Both statements are contradicted by the checkout.

Impact: an accidental `git add -A`, submodule conversion, or deletion of the
nested `.git` would publish proprietary code, contracts and potentially internal
endpoints into the public GPL repository. The automated boundary guardrail does
not prevent this.

Required remediation:

1. Move `siemint/` outside the public fork checkout, or keep it only as an
   explicitly ignored local working copy.
2. Add `/siemint/` to the root `.gitignore`.
3. Update the policy checker to fail on any embedded `.git` directory and on
   top-level directories outside an allowlist.
4. Add a CI check that detects nested repositories before any archive or release
   step.
5. Reconcile the M1 report and repository-boundary documentation with the actual
   location of the implementation.

Acceptance: the policy checker fails when a nested repository is present, and a
clean `git add -A` from the fork root cannot stage proprietary product code.

### SEC-02 (High): intake trusts producer-supplied event identity

Evidence: `siemint/domain/events.py` `check_submission()` validates the envelope
and that `raw_sha256` equals the hash of `raw`, but never recomputes `event.id`
or `correlation_id`. Reproduction results:

- An event with `id` replaced by `"a" * 64` and otherwise valid content was
  accepted.
- An event with `data.status` changed to `"compromised"` and a valid raw hash
  was accepted.

Because `raw_events` deduplicates on `(tenant, event.id)`, a principal with
`ingest` can also reuse an existing ID to suppress a legitimate event. A
compromised gateway token therefore has more authority than the design intends.

Required remediation:

1. Recompute the deterministic ID from the canonical stable event object
   (excluding `id`) and reject mismatches.
2. Validate or remove producer-supplied `correlation_id` from the trusted path.
3. Tighten `event-v1` and `submission-v1` with `additionalProperties: false`
   where compatibility permits.
4. Add negative tests for forged IDs, tampered normalized fields, and ID collision
   with a different payload.

Acceptance: forged or altered submissions are rejected with `422`, and a
replayed ID with different content cannot suppress or overwrite stored evidence.

### SEC-03 (High): malformed Indexer documents crash the gateway

Evidence: `siemint/domain/events.py` assumes `agent`, `wazuh.agent` and `rule`
are mappings when normalizing `detection.created`. A document where `agent` is a
string raises `AttributeError`. `siemint/adapters/wazuh.py` catches
`Rejected`, `RemoteFailure`, `KeyError` and `ValueError`, so the process exits
with a traceback. Reproduction:

```text
AttributeError: 'str' object has no attribute 'get'
```

Impact: one malformed or attacker-influenced Indexer document aborts a poll,
possibly after some events were already admitted, and produces no actionable
structured failure record.

Required remediation:

1. Add explicit type checks in `normalize()` and raise `Rejected` for malformed
   source shapes.
2. Catch type and attribute errors at the process boundary and log a bounded,
   secret-free failure record.
3. Add contract fixtures for malformed agent, rule, timestamp and nested objects.

Acceptance: malformed findings fail the poll cleanly without a traceback, with
an auditable error and no partial silent acceptance.

### SEC-04 (Medium): replay bypasses the queue cap

Evidence: `siemint/infrastructure/sqlite_store.py` enforces the 10,000-job queue
limit only in `ingest()`. `replay()` always inserts a new job. An authenticated
client with `replay` permission can grow the queue without bound and create
unbounded completed-job history.

Required remediation: enforce the same admission limit in `replay`, require an
idempotency key or bounded replay window, and audit replay attempts.

### SEC-05 (Medium): unbounded quarantine and audit growth

Evidence: `quarantine()` accepts one payload per invalid request up to the 1 MB
body limit and has no cap or retention. Every read writes an audit record, so
the audit table also grows without retention.

Required remediation: per-principal and per-tenant quotas, rate limiting,
retention and deletion policy, and metrics for table growth.

### SEC-06 (Medium): audit chain race and missing authentication audit

Evidence: `_audit()` reads the last hash and then inserts without an immediate
write transaction or a `UNIQUE(tenant, previous)` constraint. Concurrent
requests can contend or fork the chain. A failed authentication (`401`) is not
audited, so credential-guessing attempts are invisible.

Required remediation:

1. Serialize appends with `BEGIN IMMEDIATE` or a dedicated append procedure.
2. Add a uniqueness constraint that makes a forked chain impossible.
3. Audit authentication failures and authorization denials with reason and
   request ID.
4. Add external anchoring or WORM storage before production.

### SEC-07 (Medium): unpinned and unchecked CI supply chain

Evidence:

- `induslogix_baseline.yml` and `induslogix_compliance.yml` use actions by tag,
  not commit SHA.
- `siemint/.github/workflows/verify.yml` runs `pip install --upgrade pip` and
  `pip install -e .` with no lockfile or hashes.
- The compliance workflow executes `check_spdx.sh` from the pull-request head; a
  change can weaken its own check.
- No SAST, dependency audit, secret scanning, SBOM or artifact signing is present
  for the fork or Siemint.

Required remediation: pin actions by SHA, add a hashed dependency lockfile, run
check scripts from the base branch for pull requests, and add `pip-audit`,
`bandit`/`ruff`, CodeQL or Semgrep, secret scanning and SBOM generation. Record
artifact provenance for baseline builds.

### SEC-08 (Medium): repository policy checker blind spots

Evidence: `tools/induslogix/check_repository_policy.py` scans tracked text via
`git grep` and untracked files individually, but:

- nested repositories appear only as a directory and are not scanned;
- ignored content is not scanned;
- only a fixed suffix list is inspected;
- the `--all` option is parsed but not used to change behaviour.

Required remediation: detect embedded `.git` directories, enforce top-level
allowlists, scan all relevant untracked and ignored build inputs, and add
self-tests for the checker.

### SEC-09 (Medium): Indexer scope can cross tenant boundaries

Evidence: `siemint/adapters/wazuh.py` scopes findings only by
`wazuh.agent.id`. If one Indexer serves multiple managers or tenants and agent
IDs are not globally unique, a gateway can retrieve another tenant's finding
and label it with its own tenant.

Required remediation: include manager, cluster or source identity in the query,
or use per-tenant Indexer credentials, indices or an agent-ID namespace. Add a
negative cross-tenant contract test.

### SEC-10 (Medium, accepted): privileged development container

`.devcontainer/devcontainer.json` uses `privileged: true`, `remoteUser: root`
and Docker-in-Docker. This is acceptable only for a trusted local lab. Document
that the container must not be opened against untrusted repositories or host
secrets, and review before any shared or CI use.

### SEC-11 (Low): static bearer credentials

`siemint/api/http.py` uses static bearer tokens loaded from environment
variables, with no expiry, rotation, revocation or authentication rate limit.
The blueprint proposes OIDC for production. Track the migration and add
per-principal throttling and lockout signaling in the interim.

### SEC-12 (Low): HTTP service hardening gaps

- Default `BaseHTTPRequestHandler` server banner discloses the Python version.
- No limit on concurrent connections or threads.
- `reply()` can raise `BrokenPipeError` after a client disconnects.
- Broad `except Exception` returns `503` without logging the failure class.
- Failed authentication is not audited (overlaps SEC-06).
- `GET /v1/events` has no pagination beyond a hard limit of 100.

Required remediation: override the server banner, add connection and request
limits, handle disconnect errors, log bounded error classes, and add pagination.

### SEC-13 (Low): persistence and operational robustness

- SQLite is unencrypted and has no backup/restore or read-integrity check.
- The worker swallows all exceptions and retries at a fixed interval without
  metrics.
- Scroll cleanup in a `finally` block can mask the original failure.
- Jobs are scheduled globally, so one tenant can starve others.
- Principal configuration does not validate non-empty tenant, actor and agent
  fields or their types.

Required remediation: plan an encrypted production store, backup/restore tests,
structured worker metrics, safe cleanup error handling, tenant-fair scheduling
and strict principal validation.

### DOC-01 (Medium): documentation overstates the current state

- `M1_REPORT.md` historically located the implementation in `/tmp` and said
  it had no GitHub remote; its current-location note now corrects this.
- `M1_REPORT.md` claims 22 passing tests; the suite defines 25 methods.
- `M0_BASELINE.md` correctly says the fork setup is untracked, but the docs do
  not yet record that this remains true after the M1 work.
- `SECURITY_ARCHITECTURE.md` is a short summary, not the threat model required
  by the M1 gate.
- `EVENT_CONTRACTS.md` does not state that intake currently trusts the producer's
  event ID.

Required remediation: update the affected documents, mark the M1 report as
superseded where necessary, and add the threat model and data-flow diagram
before M1 acceptance.

## 4. Release-gating recommendation

Do not begin further product feature work, connect live customer telemetry, or
distribute artifacts until:

1. SEC-01, SEC-02 and SEC-03 are fixed and covered by regression tests;
2. the fork setup is committed and the worktree is clean;
3. the M0 unit, lab-smoke and independent-reproduction gates are complete;
4. the M1 threat model, negative authorization tests and cross-tenant tests are
   reviewed; and
5. CI pins dependencies and actions and produces SBOM/provenance evidence.

## 5. Revision log

| Date | Change |
| --- | --- |
| 2026-11-16 | Initial security and robustness review recorded |
| 2026-11-22 | Local SEC-01 repository boundary mitigation recorded; CI pending |
