# IndusLogix Wazuh + EDR Product Blueprint

Status: Initial architecture baseline

Audience: Product, engineering, security, operations, and compliance

Scope: IndusLogix commercial platform built around the open-source Wazuh base

This document is the source of truth for product boundaries, component
responsibilities, build order, and integration requirements. Update it through
reviewed pull requests whenever a component boundary, contract, or milestone
changes.

## 1. Product objective

Build a multi-tenant endpoint security product that uses Wazuh for its
open-source endpoint, collection, and manager capabilities while delivering
commercial workflow, analytics, orchestration, and user experience through
separately developed IndusLogix services.

The product must:

- preserve all applicable Wazuh and third-party license obligations;
- prevent proprietary implementation from entering the public Wazuh fork;
- communicate across documented, versioned external interfaces;
- enforce tenant isolation and authorization at every service boundary;
- make every security-sensitive action attributable and auditable;
- allow Wazuh and proprietary services to be upgraded independently; and
- deliver features in vertical, testable increments.

## 2. Non-goals for the initial product

The initial product will not:

- replace the Wazuh agent with a new proprietary endpoint sensor;
- modify Wazuh Dashboard into a closed-source commercial interface;
- build proprietary functionality directly into the Wazuh manager;
- support every Wazuh event or every third-party integration immediately;
- perform autonomous destructive response without explicit policy and audit;
- claim regulatory certification based only on Wazuh mappings; or
- provide advanced ML-based behavioral analytics in the MVP.

## 3. Legal and repository boundary

`IndusLogix/wazuh` is a public GPLv2 Wazuh fork. Some contained components or
dependencies carry other licenses, including AGPL terms. The exact license of
every modified or distributed component must be checked before release.

The following belong in the public fork:

- Wazuh agent and manager modifications;
- Wazuh-derived rules, decoders, data files, and build scripts;
- required notices and corresponding source;
- Wazuh-side adapters that incorporate or derive from Wazuh code; and
- tests and documentation for those changes.

The following belong in separate private repositories when independently
implemented:

- commercial control plane;
- ingestion and normalization services;
- proprietary correlation and detection logic;
- incident and investigation workflows;
- response orchestration;
- commercial web application;
- entitlement and billing services; and
- private deployment and operations automation.

No repository boundary by itself guarantees license independence. Interfaces,
linking, packaging, installers, distribution, and combined operation require
legal review before an external release. Automated checks are guardrails, not
legal advice.

## 4. Target system architecture

```text
Endpoints
   |
   v
Wazuh agents -------------------------------------------------+
   |                                                         |
   v                                                         |
Wazuh manager --> Wazuh indexer/dashboard                    | Open-source plane
   |                                                         |
   +------ supported APIs, webhooks, and event outputs -------+
                             |
======================= trust boundary =============================
                             |
                             v
                  Integration gateway
                             |
               +-------------+-------------+
               |                           |
               v                           v
        Event/message bus           Control-plane API
               |                           |
        +------+------+          +---------+---------+
        |             |          |                   |
        v             v          v                   v
  Normalization   Detection   Fleet/policy       Response
        |             |          management      orchestration
        +------+------+                |              |
               |                       +------+-------+
               v                              |
        Incident service                      v
               |                      Audit/event ledger
               +---------------+--------------+
                               |
                               v
                      Commercial web API/UI
                               |
                     Analysts and administrators
```

## 5. Architectural rules

1. Proprietary services must not read or depend on Wazuh private memory,
   internal databases, or undocumented internal functions.
2. All cross-boundary communication uses versioned network APIs or events.
3. Every message carries tenant, source, schema version, event ID, and time.
4. Consumers must tolerate duplicates and process messages idempotently.
5. A response command must never be inferred from an ordinary telemetry event.
6. Authorization is enforced by the service executing the operation, not only
   by the UI or API gateway.
7. Raw source events are immutable; normalization and enrichment produce new
   records with provenance.
8. Secrets are referenced through a secret manager and never committed.
9. All externally observable interfaces are documented and contract-tested.
10. Each component is independently deployable, observable, and reversible.

## 6. Core components

### C01. Wazuh open-source plane

Purpose: Provide endpoint collection, Wazuh detections, inventory, manager
functions, supported response primitives, and the open-source data plane.

Responsibilities:

- maintain the IndusLogix fork close to upstream;
- build supported manager and agent artifacts;
- preserve licenses, notices, and corresponding source;
- expose only supported integration points; and
- publish compatibility and modification records per release.

Must not contain:

- private commercial algorithms;
- customer-specific secrets or data;
- private service credentials; or
- commercial entitlement enforcement.

Dependencies: Upstream Wazuh and its documented dependencies.

MVP exit: Reproducible manager and Linux-agent builds with baseline tests.

### C02. Integration gateway

Purpose: Isolate proprietary services from Wazuh versions and implementation
details.

Responsibilities:

- receive or retrieve supported Wazuh alerts and inventory;
- validate, deduplicate, checkpoint, and forward events;
- translate external commands into supported Wazuh API operations;
- map Wazuh identities to product tenant and endpoint identities;
- expose compatibility and connection health; and
- redact secrets and sensitive fields from logs.

Dependencies: C01, C03, C04, C12.

MVP exit: One alert and one endpoint-inventory flow delivered end to end, plus
one read-only API operation.

### C03. Event transport and ingestion

Purpose: Reliably accept and distribute telemetry between services.

Responsibilities:

- authenticated event intake;
- schema validation and size limits;
- partitioning by tenant and entity;
- retry, backpressure, dead-letter, and replay support;
- event ID and idempotency enforcement;
- ingestion health and usage metrics; and
- retention appropriate to transport, not long-term evidence storage.

Dependencies: C08, C10, C12.

MVP exit: Durable delivery, retry, dead-letter handling, and tenant-isolation
tests at the expected pilot load.

### C04. Normalization and enrichment

Purpose: Convert source-specific Wazuh events into the stable IndusLogix data
model.

Responsibilities:

- preserve the immutable raw event reference;
- convert to versioned canonical entities and events;
- attach endpoint, tenant, user, asset, and threat context;
- record parser version and transformation provenance; and
- quarantine invalid or unsupported events.

Dependencies: C02, C03, C05, C08.

MVP exit: Versioned schemas for endpoints, detections, software inventory, and
response results with golden contract fixtures.

### C05. Fleet, tenant, and policy control plane

Purpose: Own the commercial product's organizations, endpoints, policies, and
service state.

Responsibilities:

- tenants, organizations, sites, groups, and endpoints;
- enrollment and ownership lifecycle;
- desired policy and configuration state;
- fleet health and version visibility;
- feature entitlements and usage limits; and
- product-facing APIs for administration.

Dependencies: C08, C09, C10, C12.

MVP exit: Tenant-scoped endpoint inventory and policy assignment with complete
authorization and audit coverage.

### C06. Detection and correlation

Purpose: Add proprietary commercial detections above normalized source events.

Responsibilities:

- rules and correlation across endpoints and time;
- versioned detection content and test fixtures;
- suppression, exceptions, allowlists, and tuning;
- severity, confidence, risk, and ATT&CK metadata;
- threat-intelligence matching; and
- feedback and false-positive measurement.

Dependencies: C03, C04, C08, C13.

MVP exit: A small, testable detection pack with deterministic replay results;
advanced behavioral analytics are deferred.

### C07. Incident and investigation service

Purpose: Turn detections into an analyst workflow and evidence timeline.

Responsibilities:

- alert grouping and incident lifecycle;
- assignment, status, severity, notes, and SLA timestamps;
- endpoint, identity, process, file, and network relationships;
- immutable evidence references and analyst activity history;
- investigation timeline and exports; and
- response-action linkage.

Dependencies: C04, C06, C08, C09, C10.

MVP exit: Analysts can triage a detection, create or update an incident, inspect
its timeline, and close it with an auditable resolution.

### C08. Product data platform

Purpose: Store control-plane state, normalized security data, evidence, search
indexes, and audit records using explicitly separated data classes.

Responsibilities:

- transactional database for product state;
- search store for investigation data;
- object storage for evidence and exports;
- tenant-scoped encryption and access paths;
- retention, deletion, backup, and recovery policies;
- data lineage and migration tooling; and
- capacity and cost controls.

Dependencies: C09, C10, C12.

MVP exit: Tested tenant isolation, backup/restore, retention, and migration for
every MVP data store.

### C09. Identity, authorization, and tenant isolation

Purpose: Authenticate identities and enforce access at every boundary.

Responsibilities:

- OIDC initially, with SAML when required;
- users, groups, roles, service identities, and scoped API credentials;
- tenant-context validation;
- endpoint and incident permissions;
- privileged-action approval policy;
- session and credential revocation; and
- break-glass access with enhanced audit.

Dependencies: C10, C12.

MVP exit: Negative authorization and cross-tenant tests demonstrate that data
and actions cannot cross tenant boundaries.

### C10. Audit and security ledger

Purpose: Provide immutable attribution for administrative, investigative, and
response actions.

Responsibilities:

- actor, tenant, action, resource, decision, request ID, and timestamps;
- authentication and authorization decisions;
- before/after references for mutable resources;
- append-only protected storage;
- integrity verification and controlled export; and
- retention independent from ordinary application logs.

Dependencies: C08, C09, C12.

MVP exit: Every privileged action produces a traceable record that cannot be
modified through product APIs.

### C11. Response orchestration

Purpose: Safely translate an authorized analyst intention into an endpoint
operation and a verified result.

Responsibilities:

- allowlisted action catalog;
- validation, authorization, and optional approval;
- idempotency keys, timeouts, retry limits, and cancellation;
- command signing and correlation;
- execution status and result verification;
- rollback guidance where technically possible; and
- emergency disable switch.

Dependencies: C02, C05, C07, C09, C10, C12.

MVP exit: One low-risk response action completes through the full approval,
execution, result, audit, and failure path in a controlled lab.

High-impact actions such as endpoint isolation, process termination, and file
quarantine remain disabled until their threat models and approval policies are
accepted.

### C12. Platform foundation and operations

Purpose: Provide secure, repeatable deployment and reliable operation.

Responsibilities:

- environments, configuration, and secret management;
- service discovery, certificates, and workload identity;
- CI/CD, signed artifacts, SBOMs, and provenance;
- logs, metrics, traces, alerts, and service-level objectives;
- backup, recovery, migration, upgrade, and rollback;
- vulnerability and dependency management; and
- customer onboarding and support diagnostics.

Dependencies: None; it enables all components.

MVP exit: Repeatable staging deployment, monitored health, backup/restore, and
rollback exercise.

### C13. Threat-intelligence service

Purpose: Manage indicator sources and enrich detections and investigations.

Responsibilities:

- feed ingestion and source provenance;
- indicator normalization, confidence, expiration, and deduplication;
- tenant allowlists and blocklists;
- current and historical matching; and
- later STIX/TAXII support.

Dependencies: C03, C08, C09, C12.

MVP exit: Optional; one curated source can enrich events with provenance. This
component must not delay the core MVP.

### C14. Commercial API and web application

Purpose: Provide the supported customer and analyst experience.

Responsibilities:

- API gateway or backend-for-frontend;
- endpoint inventory and health;
- detection queue and incident investigation;
- evidence timeline and search;
- response initiation and status;
- policy and administrative workflows;
- reporting and product health; and
- accessibility and secure-session behavior.

Dependencies: C05, C07, C09, C10, C11, C12.

MVP exit: A tenant administrator and analyst can complete their MVP workflows
without using Wazuh Dashboard directly.

### C15. External integrations and reporting

Purpose: Exchange findings and workflow state with customer systems.

Responsibilities:

- versioned public API and webhooks;
- SIEM/data-lake export;
- ticketing and messaging integrations;
- scheduled and on-demand reports;
- rate limiting, scoped credentials, and delivery audit; and
- integration health and replay.

Dependencies: C07, C08, C09, C10, C12, C14.

MVP exit: Defer except for one generic outbound webhook or export required by
the pilot customer.

## 7. Canonical integration envelope

Every asynchronous message should include at least:

```json
{
  "id": "globally-unique-event-id",
  "type": "endpoint.inventory.updated",
  "schema_version": "1.0",
  "occurred_at": "RFC-3339 timestamp",
  "observed_at": "RFC-3339 timestamp",
  "tenant_id": "stable-tenant-id",
  "source": {
    "system": "wazuh",
    "version": "source-version",
    "instance_id": "source-instance-id"
  },
  "subject": {
    "type": "endpoint",
    "id": "stable-product-endpoint-id"
  },
  "correlation_id": "request-or-workflow-id",
  "data": {}
}
```

Rules:

- IDs must not contain secrets or mutable display names.
- Unknown fields are tolerated within the same major schema version.
- Breaking changes require a new major schema version.
- Producers publish schema and compatibility tests before deploying changes.
- Sensitive fields are classified and governed by retention policy.

## 8. Response command contract

Every response request must contain:

- unique command and idempotency IDs;
- tenant, endpoint, requested action, and validated parameters;
- requesting actor and authorization decision reference;
- approval reference when required;
- creation and expiration times;
- reason and linked incident;
- integrity protection; and
- expected result schema.

The lifecycle is:

```text
requested -> authorized -> approved (when required) -> dispatched
          -> acknowledged -> running -> succeeded | failed | expired | cancelled
```

Terminal results are immutable. Retrying creates a new execution linked to the
original request; it does not rewrite the previous result.

## 9. Repository plan

| Repository | Visibility | Primary components |
| --- | --- | --- |
| `IndusLogix/wazuh` | Public | C01 and any Wazuh-derived adapter |
| `edr-contracts` | Private initially; publishable later | Event and API schemas |
| `edr-gateway` | Private | C02 |
| `edr-platform` | Private monorepo initially | C03-C11, C13 |
| `edr-web` | Private | C14 |
| `edr-integrations` | Private | C15 |
| `edr-infrastructure` | Private | C12 deployment and operations code |

A private monorepo is recommended for the early backend to reduce versioning
and deployment complexity. Split services into separate repositories only when
independent ownership or release cadence justifies it.

## 10. Build sequence and dependency gates

### M0. Open-source baseline

Components: C01, initial C12

Deliverables:

- reproducible Ubuntu 24.04 manager and Linux-agent builds;
- baseline unit and smoke-test report;
- upstream synchronization procedure;
- corresponding-source and notices procedure; and
- architecture and threat-model review schedule.

Gate: No product feature work begins until the baseline can be reproduced by a
second developer or CI runner.

### M1. Contracts and platform skeleton

Components: C02, C03, C04, C08, C09, C10, C12

Deliverables:

- endpoint, detection, and health schemas;
- tenant and endpoint identity model;
- authenticated gateway-to-platform connection;
- raw and normalized event persistence;
- service health, metrics, tracing, and audit foundation; and
- contract-test harness.

Gate: One synthetic event travels end to end with tenant isolation,
provenance, replay, and audit evidence.

### M2. Read-only security operations MVP

Components: C05, C07, C14

Deliverables:

- endpoint inventory and health;
- Wazuh detection ingestion;
- detection queue and incident lifecycle;
- investigation timeline;
- OIDC, tenant roles, and administrative audit; and
- staging deployment and backup/restore.

Gate: An analyst can investigate and close a real lab detection without direct
access to Wazuh internals.

### M3. Controlled response

Components: C02, C11, extensions to C07 and C14

Deliverables:

- one low-risk allowlisted action;
- authorization and approval workflow;
- complete command state machine;
- endpoint result verification;
- timeout, duplicate, failure, and cancellation tests; and
- emergency disable control.

Gate: Security review and lab exercise demonstrate that cross-tenant,
unauthorized, expired, replayed, and malformed commands cannot execute.

### M4. Detection differentiation

Components: C06 and optional C13

Deliverables:

- initial proprietary correlation pack;
- deterministic replay tests;
- suppression and tuning workflow;
- detection performance metrics; and
- optional curated threat-intelligence enrichment.

Gate: Detection quality targets and false-positive review are met on pilot
data without exposing proprietary logic in the public fork.

### M5. Pilot readiness

Components: All MVP components; minimal C15

Deliverables:

- onboarding and offboarding runbooks;
- upgrade, rollback, backup, and recovery exercises;
- data retention and deletion controls;
- SBOM, artifact signing, provenance, and vulnerability reports;
- support diagnostics and service-level objectives;
- external penetration test or equivalent independent assessment; and
- final license, notices, trademark, packaging, and distribution review.

Gate: Product, engineering, security, operations, and legal owners sign off on
the release checklist.

## 11. Cross-cutting requirements

Every component must address:

### Security

- threat model and trust boundaries;
- authentication and least-privilege authorization;
- input validation and output encoding;
- secret handling and credential rotation;
- encryption in transit and at rest;
- dependency and container scanning; and
- security logging without secret leakage.

### Tenant isolation

- mandatory tenant context at ingress;
- tenant-scoped database and search queries;
- tenant-aware cache keys and queues;
- negative cross-tenant tests; and
- controlled support access.

### Reliability

- idempotency and duplicate handling;
- bounded retries and dead-letter behavior;
- timeouts, circuit breakers, and backpressure;
- health and readiness checks;
- backup and recovery objectives; and
- documented degradation modes.

### Observability

- structured logs with request and correlation IDs;
- service and business metrics;
- distributed tracing across asynchronous boundaries;
- dashboards and actionable alerts; and
- privacy-safe diagnostic bundles.

### Compliance

- component license inventory and SBOM;
- corresponding source where required;
- copyright and third-party notices;
- data classification, retention, deletion, and export;
- immutable privileged-action audit; and
- release approval evidence.

## 12. Definition of ready

A feature may enter implementation only when it has:

- a named component owner;
- user outcome and acceptance criteria;
- documented data classification;
- API or event contract changes identified;
- tenant-isolation impact identified;
- threat-model impact identified;
- license and repository placement decided;
- migration and rollback approach; and
- test plan and observable success metrics.

## 13. Definition of done

A feature is complete only when:

- implementation and automated tests are reviewed;
- contract, negative authorization, and failure-path tests pass;
- relevant documentation and schemas are versioned;
- logs, metrics, traces, dashboards, and alerts exist;
- security and privacy considerations are resolved;
- migration and rollback are exercised where applicable;
- license, notices, SBOM, and source obligations are satisfied;
- no secrets or customer data are committed;
- deployment succeeds in staging; and
- acceptance evidence is linked to the work item.

## 14. Change-control rules

1. Each work item must name one primary component (`C01`-`C15`) and milestone.
2. A change spanning more than three components requires an architecture note.
3. New synchronous dependencies require explicit review; prefer events for
   workflows that do not require an immediate response.
4. Schema changes require compatibility fixtures and consumer review.
5. No production response action is enabled by default.
6. No feature may bypass tenant context, authorization, or audit to meet a
   delivery date.
7. Any Wazuh modification must state why an external adapter was insufficient.
8. Product-scope changes must update this blueprint before implementation.

## 15. Decision log

| ID | Decision | Status |
| --- | --- | --- |
| D001 | Keep Wazuh-derived work in the public fork | Accepted |
| D002 | Integrate through versioned external APIs and events | Accepted |
| D003 | Build the commercial UI separately from Wazuh Dashboard | Accepted |
| D004 | Start the private backend as a modular monorepo | Accepted; see [hybrid delivery plan](HYBRID_DELIVERY_PLAN.md) |
| D005 | Deliver a read-only operations MVP before response actions | Accepted |
| D006 | Require explicit authorization and audit for every response | Accepted |
| D007 | Use OIDC as the initial interactive identity protocol | Proposed |
| D008 | Select transport, databases, and cloud runtime after M0 measurements | Open |

Proposed and open decisions must be resolved through architecture decision
records before the affected implementation begins.

## 16. Immediate backlog

1. Complete M0 manager and Linux-agent baseline builds in the dev container.
2. Record baseline test results and artifact checksums.
3. Create the private `edr-contracts` and `edr-platform` repositories.
4. Assign owners for C02, C04, C05, C09, C10, C12, and C14.
5. Inventory supported Wazuh alert, inventory, health, and response interfaces.
6. Define tenant, endpoint, source-instance, and event identity semantics.
7. Draft schemas for endpoint inventory, detection, and platform health.
8. Produce the first system threat model and data-classification table.
9. Select the M1 technology stack using documented decision criteria.
10. Implement a synthetic end-to-end contract test before connecting Wazuh.

## 17. Progress tracking template

Use this table in milestone issues or planning documents:

| Component | Owner | Milestone | Status | Contract | Threat model | Tests | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C02 | TBD | M1 | Not started | Draft | Required | Planned | — |
| C03 | TBD | M1 | Not started | Draft | Required | Planned | — |
| C04 | TBD | M1 | Not started | Draft | Required | Planned | — |

Allowed status values are `Not started`, `Design`, `Implementation`,
`Validation`, `Blocked`, and `Done`. A component is `Done` only when its
milestone exit criteria and the global definition of done are satisfied.
