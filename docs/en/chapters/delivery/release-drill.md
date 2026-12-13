# Release and rollback drill

[简体中文](../../../01-deployment-foundations/chapters/delivery/release-drill.md) · [Deployment path](../../deployment-path.md) · [Review template](../../templates/deployment-review.md)

Use this exercise to decide whether a candidate can receive traffic. The CPU evidence is real. The cluster steps below are a proposed rehearsal.

## Prepare the fallback

Record the serving version A and candidate B with image digest, engine build, model and tokenizer revisions, shard hashes, chat template, routing alias, request limits and dashboard filters. Verify A can take the load and its artifacts remain available. For a first release, document how to stop new traffic or route to a tested fallback.

## Decide whether to proceed

| Check | What to compare | December CPU example |
| --- | --- | --- |
| Identity and readiness | Loaded model, alias and a valid request | Alias present, requests answered |
| Quality and protocol | Critical prompts, malformed payload, recovery | [Two answers out of three and HTTP 500](../../practice/first-service/review-guide.md). Stop here |
| Performance | Matched load, latency-qualified throughput and errors | Insufficient samples for tail estimates |
| Stability | Queue drains and latency recovers after a burst | Untested |
| Rollback | Version A restores traffic and passes regression checks | Untested |

Keep the two failed CPU recordings as learning material. Neither is a known-good fallback.

## Rehearse under controlled traffic

Use a sanitized replay set with request IDs, task types, rendered input lengths, output limits and scoring rules. Match A and B by ID. Count user requests and retries separately. Keep failures in the denominator and report missing quality scores. Separate cold start, warm traffic, mixed prompt lengths, arrival-rate steps, bursts and steady load. Record actual arrival rate, memory pressure, restart counts and recovery time.

Agree on minimum sample size, observation windows and pause criteria before increasing traffic. Compare the same task mix on both versions. Inspect [vLLM waiting requests](https://docs.vllm.ai/en/stable/usage/metrics/) alongside time to first visible text. Track truncation and empty responses separately. Use [startup, readiness and liveness probes](https://kubernetes.io/docs/concepts/workloads/pods/probes/) for their distinct purposes. Expensive liveness checks under load can cause unnecessary restarts.

## Verify the rollback

Freeze exposure and save the incident window, failing IDs and logs. Check A's available capacity, route new work to A and drain B's open streams within an agreed limit. Verify the live image, artifact digest and configuration. [Deployment revision history](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) must still be available for a Kubernetes rollback, and mutable external model directories require a separate restore. Replay the failing input, a valid input and a deliberate error. Report the time to recovery and any unresolved checks.
