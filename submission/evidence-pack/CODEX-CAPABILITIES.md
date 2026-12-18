# Codex capability evidence

The examples describe recorded coding-session activities. They do not establish the use of every available Codex feature.

| Activity | Why it fit | Evidence |
| --- | --- | --- |
| Repository initialization and inspection | File and Git inspection established a reproducible starting point | [Initialization](../../evidence/CL-D01-001-FIX.md) |
| Requirements documentation | Stable identifiers connected scope to checks | [Requirements](../../evidence/CL-D01-002.md) |
| Architecture design | Contracts and ownership reduced cross-track conflicts | [Freeze](../../evidence/CL-D01-005C.md) |
| Implementation and test authoring | Focused code and fixtures exercised job and authorization boundaries | [Backend](../../backend/evidence/CL-D01-006A.md) |
| Shell execution | Commands produced observable runtime and test outcomes | [Foundation](../../evidence/CL-D01-006D.md) |
| Real-data experiments | Bounded windows tested actual data access and scientific assumptions | [Water](../../evidence/CL-D01-003D.md), [Flood](../../evidence/CL-D01-003F-02-GEOMETRY.md) |
| Debugging | Exact failures guided corrections to tolerances and callback routing | [GeoTIFF](../../evidence/CL-D01-003A.md), [OIDC](../../evidence/CL-D02-011-R2.md) |
| Git operations and parallel worktrees | Separate ownership and merges preserved integration boundaries | [Parallel plan](../../docs/architecture/parallel-development.md), [integration](../../evidence/CL-D03-019.md) |
| Cross-module integration | Runtime checks tested shared persistence and authorization | [Batch 2](../../evidence/CL-D03-015.md), [all domains](../../evidence/CL-D03-019.md) |
| Browser validation | Real navigation and review checks exposed interaction defects | [UX acceptance](../../evidence/CL-D04-026.md) |
| Security remediation | Bounded audits drove provider controls and dependency fixes | [Remediation](../../evidence/CL-D05-027B.md) |
| Performance measurement | Timed requests and sampled resources characterized the local configuration | [Benchmark](../../docs/testing/performance-benchmark.md) |
| Release automation and documentation | Scripts and fresh extraction made the evaluator path repeatable | [Packaging](../../evidence/CL-D06-029A.md), [independent install](../../evidence/CL-D06-029B.md) |

The owner supplied priorities, approved scope and performed some manual environment and test steps. The CL-D01-003D continuation explicitly attributes the tolerance correction and test results to manual execution. CL-D01-006A environment fixes were also reported manually. Treat these as owner reports unless a subsequent record independently verifies them. Git merges demonstrate branch integration, not proof of autonomous subagent orchestration.

## Attribution and quick checks

The task ledger records Codex involvement in implementation, integration and release work. The execution records show outcomes and commands, with varying detail about who ran each command. Treat the following as evidence of activity and scope, not complete session transcripts.

| Inspect | Attribution and boundary |
| --- | --- |
| `evidence/CL-D01-003A.md` | Records a reproduced cleanup assertion and regression. The record explicitly says no model was used in that execution; it supports debugging history, not a Codex model claim. |
| `evidence/CL-D01-003F-02-GEOMETRY.md` | Records bounded provider calls and a replacement baseline. The owner supplied provider access; acquisition results do not identify every command operator. |
| `evidence/CL-D04-023.md` | Records Codex integration in the ledger, runtime checks, corrections and limits. Model effort is unknown. |
| `evidence/CL-D06-029A.md` | Records Codex implementation and verification of release work, including a corrected endpoint and repeat-run checks. The owner controls publication and credentials. |
| `evidence/CL-D06-029B.md` | Records independent extraction and browser acceptance. The host and cached layers were reused; the record does not prove autonomous agent coordination. |
