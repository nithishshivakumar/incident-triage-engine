import time
from app.api.routes import ingest_runbook
from app.schemas.runbook import RunbookIngestRequest

SAMPLE_RUNBOOKS = [
    RunbookIngestRequest(
        title="Redis High Memory Usage",
        service_name="checkout-service",
        markdown_content="""# Overview
Triggered when Redis memory utilization exceeds 85% for more than 5 minutes.

## Diagnosis
Run `redis-cli info memory` to check `used_memory_human` and `evicted_keys`. Inspect large prefixes using `redis-cli --bigkeys`.

## Mitigation
Flush temporary session keys with `redis-cli --scan --pattern 'sess:tmp:*' | xargs redis-cli del`. If eviction continues, scale the cache node tier.""",
    ),
    RunbookIngestRequest(
        title="PostgreSQL Connection Pool Exhaustion",
        service_name="checkout-service",
        markdown_content="""# Overview
Triggered when active database connections exceed 90% of `max_connections` or API threads time out waiting for a pool connection.

## Diagnosis
Query active sessions using `SELECT state, count(*) FROM pg_stat_activity GROUP BY state;` to check for leaked `idle in transaction` connections.

## Mitigation
Terminate idle transactions older than 10 minutes: `SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE state = 'idle in transaction' AND state_change < now() - interval '10 minutes';`.""",
    ),
    RunbookIngestRequest(
        title="Stripe Webhook Timeout Spike",
        service_name="payment-service",
        markdown_content="""# Overview
Triggered when webhook processing latency p99 exceeds 3000ms or HTTP 504 responses spike on `/webhooks/stripe`.

## Diagnosis
Check worker queue depth via `celery -A worker inspect active` and verify downstream ledger DB latency.

## Mitigation
Increase webhook consumer concurrency from 4 to 8 replicas and replay failed events from the dead-letter queue.""",
    ),
]


if __name__ == "__main__":
    for rb in SAMPLE_RUNBOOKS:
        result = ingest_runbook(rb)
        print(f"Ingested '{result.title}' ({rb.service_name}) -> {result.chunks_created} chunks")
        time.sleep(0.5)