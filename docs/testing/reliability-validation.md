# Reliability validation · CL-D05-028

| Control | Evidence and limit |
| --- | --- |
| Admission and timeouts | Python release-limit tests use two retained slots, one active slot and a short deadline. The third submission received 503. Only one handler entered and both deadlines expired. Production limits are 256 entries, one execution and 900 seconds. No saturation test of the running stack. |
| Replay and expiry | Same request returned prior state, conflicting content returned 409. Accelerated expiry removed lookup and idempotency state and preserved readable artifact bytes. The production hour-long TTL was not waited out. Diagnostic and Sanitation submissions also tested duplicate keys. |
| Backend recovery | Disposable PostGIS test expired a claimed lease, asserted ABANDONED and RETRY_WAIT and rejected late publication. Separate retry test verified a fresh execution ID. No forced crash during an owner's job. |
| Restart and publication | Restarted only the separate test project's idle backend and processor. After readiness, authenticated retrieval verified the 20-image Roads result, persisted review and image checksum. The main stack separately passed 60 artifact size and SHA checks and cross-user access denial. |
| Model unavailable | Isolated base deployment returned DETERMINISTIC with two cited domains and abstained on prediction. Java tests cover unreachable service, timeout and invalid ordering. No outage induced in the owner's model service. |
| Provider failure | Mocked catalogue timeout yielded a sanitized retryable error. Sparse aerosol cells, missing QA, unknown flood pixels and unavailable visual models have dedicated processor tests. No live outage or mass acquisition. |

Execution IDs fence attempts. Python task memory and duplicate suppression do not survive restart. Backend leases and durable job state govern retries. Native work may outlive cancellation. These checks establish the tested transitions and persisted retrieval, without an exactly-once or in-flight crash guarantee.
