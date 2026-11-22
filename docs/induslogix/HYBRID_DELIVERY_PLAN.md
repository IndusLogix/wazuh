# Hybrid platform delivery plan

Status: Architecture direction selected; implementation gates remain open.

Decision: Wazuh owns endpoint collection and base detection. Siemint owns the
tenant-scoped product experience and workflows across documented interfaces.

This is the execution view of the [product blueprint](PRODUCT_BLUEPRINT.md).
It does not approve a live deployment or replace the M0 and M1 evidence gates.

## Repository boundary

| Checkout | Responsibility |
| --- | --- |
| `IndusLogix/wazuh` (public) | Wazuh-derived agent, manager, rules, build, tests, notices and public interface documentation. |
| `Siemint` (separate private checkout) | Gateway, contracts, intake, tenant model, operations services and, initially, the product backend. |
| Future repositories | Split UI, deployment or shared contracts only when ownership and release cadence justify it. |

The working checkouts are siblings: `/workspaces/wazuh` and
`/workspaces/siemint`. The public fork ignores `/siemint/` as a second guard.
The policy check rejects an embedded Git directory and unapproved top-level
directories before a public-fork change is proposed.

## Target data flow

```text
Wazuh agents -> Manager/Engine -> Indexer
                    |              |
                    +-- supported --+
                         HTTPS reads
                              |
                     Siemint gateway
                              |
                  authenticated intake
                              |
                   durable event transport
                       /             \
              normalization       audit trail
                 /      \
         fleet state    detections -> incidents
                 \          /
                  product API and UI
```

The gateway must bind each Wazuh source to a configured tenant and source
instance. It must query within that source scope, verify the returned agent
scope, and never derive the tenant from telemetry. Intake must independently
recompute event identity and provenance before accepting a record. Consumers
must be idempotent because source polling and transport retries can duplicate
delivery. Raw evidence stays immutable; normalized records identify the parser
version and source record.

The current Siemint gateway is a single-run, read-only poller. It scans the
findings index on each run and the platform uses SQLite on one host. These are
M1 development choices, not the target transport and storage topology. Select
the production queue and databases after the M0 baseline, live Wazuh contract
validation and measured pilot load. The intended data roles are a transactional
store for tenants, endpoints and incidents; retained immutable raw evidence;
and a search projection for analyst queries. Keep audit evidence independently
retained and verifiable.

## Build order

1. **Repository and baseline:** keep the two histories separate; land the fork
   setup and boundary guard; reproduce clean manager and Linux-agent builds and
   tests in CI. Record the source and artifact identities.
2. **M1 hardening:** fix the open intake-integrity, malformed-document, and
   cross-tenant-scope findings; add a reviewed threat model, negative contract
   tests, dependency pinning, and live 5.1.x lab evidence. The synthetic M1
   demonstration alone is insufficient.
3. **Read-only operations MVP:** add checkpointed incremental ingestion and
   recovery; replace single-host persistence; introduce managed identity,
   secrets and backups; deliver endpoint inventory, a detection queue, an
   incident timeline and tenant-scoped API/UI.
4. **Controlled response:** add one allowlisted low-risk action with separate
   authorization, approval, expiry, replay prevention, status and audit. Keep
   response disabled until lab and security gates pass.
5. **Differentiation and pilot:** add replay-tested correlation, tuning,
   monitoring, recovery drills, supply-chain evidence and release review.

## Decisions still open

- Polling with durable checkpoints versus a supported event output for each
  data class, based on freshness and Indexer load measured in the lab.
- Queue and storage products, partitions, retention and recovery targets,
  based on expected events per second and tenant count.
- Deployment topology and service split, based on ownership and independent
  scaling needs. Start with a modular private backend rather than many repos.

Record these choices as architecture decisions before implementing the affected
components. Do not infer production readiness from a clean Git worktree.
