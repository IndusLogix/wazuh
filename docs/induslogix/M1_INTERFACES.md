# M1 public integration interface inventory

Verified against checkout `bbd1cea999dd661483c3e5f51345385caa853319`,
version `5.1.0 alpha0`, on 2026-11-04. This is a public Wazuh-side inventory;
independently implemented product services and contracts remain separate.

## Read-only manager API

The authoritative endpoint contract is `api/api/spec/spec.yaml`. The API runs
on the master and normally serves HTTPS on port 55000. Verify its certificate
using the configured CA; do not copy documentation examples that disable TLS
verification. Use a dedicated least-privilege account, not a default administrator.

| Interface | Authentication/authorization | M1 use |
| --- | --- | --- |
| POST `/security/user/authenticate` | HTTP Basic over verified HTTPS | Obtain JWT; response `data.token` |
| GET `/` | Bearer JWT; no extra RBAC action | Check `data.api_version` and source reachability |
| GET `/agents` | Bearer JWT and `agent:read` | Endpoint inventory, `data.affected_items` and pagination totals |
| GET `/overview/agents` | Bearer JWT, `agent:read` and `group:read` | Optional aggregate health; outside the initial adapter |
| GET `/cluster/healthcheck` | Bearer JWT; see endpoint RBAC in the spec | Optional cluster health; outside the initial adapter |

The initial adapter selects `id,name,status,version,os,lastKeepAlive`, sorts by
ID and paginates with `offset`/`limit`. It also filters to explicitly configured
agent IDs and rejects unexpected IDs. An empty page before the reported total,
or a nonzero failure count, is an incomplete poll. Offset pagination is not an
atomic fleet snapshot: enrollment/deletion during a cycle may change its pages;
repeat polls reconcile current inventory. Deletion reconciliation is deferred.

Refresh an expired JWT once after a 401; do not repeatedly retry a bad password
or treat a 403 as a refresh request. The initial compatibility allowlist is
5.1.x; other versions require contract fixtures and explicit compatibility work.
`GET /` reachability is not a claim that every daemon or endpoint is healthy.
See [API authentication](../ref/modules/server-api/authentication.md) and
[API reference](../ref/modules/server-api/api-reference.md).

## Findings and events through the Indexer

In 5.x the Engine normalizes/enriches events into `wazuh-events-v5-*`.
Indexer detectors evaluate rules and produce findings in `wazuh-findings-v5-*`.
The manager API is not an alerts search API. A 4.x `alerts.json` or
`wazuh-alerts-*` integration must not be assumed valid for this checkout.
See [manager description](../ref/description.md) and
[rule migration](../guide/migration/rules-4x-to-5x.md).

The initial adapter reads a scoped snapshot through the Indexer's public
OpenSearch-compatible search API:

1. POST `/wazuh-findings-v5-*/_search?scroll=1m`, with a terms filter on
   `wazuh.agent.id`, a bounded page size and `_doc` sorting.
2. POST `/_search/scroll` with the latest returned scroll ID until the hit
   array is empty. Reject timeouts and failed shards.
3. DELETE `/_search/scroll` to release that cursor, including on failure.

Use separate Indexer read credentials restricted to the findings indices and
the search/scroll/clear operations. Verify the Indexer CA. The scroll endpoints
and cursor lifecycle are described in the
[OpenSearch Scroll API](https://docs.opensearch.org/latest/api-reference/search-apis/scroll/).

The adapter retains `_index`, `_id` and the complete `_source` object. It maps
the documented WCS agent identity and event timestamp, and leaves finding
severity `unknown` until its real deployed schema is validated. Synthetic
fixtures are not proof of every Indexer build's finding shape. Missing required
identity/timestamp fields fail ingestion rather than silently assigning an
endpoint or guessing a severity scale.

For the small M1 lab each poll scans all retained scoped findings and deduplicates
durably. After a failed or interrupted poll, restarting the scan does not skip
an event behind a timestamp checkpoint. This trades efficiency for a simple
recovery model. Pilot-scale incremental pagination/checkpointing, retention and
live schema validation remain subsequent integration work.

## Boundaries

- Tenant/source/agent mapping comes from trusted operator configuration.
  Agent groups and event fields do not establish product tenant ownership.
- Inventory polling and finding retrieval are read-only. Search cursor
  creation/deletion does not change source security records.
- Do not use private manager databases, Unix sockets, internal memory,
  undocumented functions or Wazuh Python package imports in the gateway.
- No response action is part of M1. Task admission must not be interpreted as
  successful endpoint execution; see [Task Manager](../ref/modules/task_manager/README.md).
- Software inventory, deployment-wide health and response-result schemas are
  future contracts; they are not implemented by the three initial M1 event types.
