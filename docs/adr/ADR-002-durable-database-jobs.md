# ADR-002: PostgreSQL-backed durable asynchronous jobs

- Status: Proposed
- Context: Satellite and visual work can outlive HTTP timeouts; the project disallows mandatory paid queues.
- Decision: Persist jobs, outbox/dispatch state, attempts, leases, cancellation and execution IDs in PostgreSQL. Workers claim bounded work; outputs use opaque checksummed artifact refs. Use idempotency, capped retry and lease recovery.
- Consequences: Reuses PostgreSQL and supports local Compose; DB polling/locking throughput and multi-worker recovery must be load-tested. No external broker is required for the initial slice.
- Requirements: COMMON async/job and NFR-006–008. Detailed schema belongs to CL-D01-005B.
