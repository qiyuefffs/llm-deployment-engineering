# Deployment review template

[简体中文](../../01-deployment-foundations/templates/deployment-review.md) · [Retrospective](../04-project-review.md) · [Release drill](../chapters/delivery/release-drill.md)

Mark unmeasured values as “untested” and unavailable evidence as “missing”. Link each result to the run that produced it.

## 1. Requirements

- Users, representative tasks, quality rules and critical failure cases
- Input and output lengths, arrival pattern, target concurrency and latency limits
- Hardware, cost, resource limits, availability and recovery targets

## 2. Environment and artifacts

| Item | Baseline | Candidate | Evidence |
| --- | --- | --- | --- |
| OS, CPU, accelerators and topology | | | |
| Driver, runtime, libraries and engine build | | | |
| Image digest, model revision, precision and hashes | | | |
| Tokenizer, template and preprocessing | | | |

## 3. Execution

Record the actual commands, model alias, context, slot count, scheduler limits, KV precision, parallelism, offloading, reasoning and sampling settings. Attach readiness, valid and malformed requests.

## 4. Workload and scoring

Describe the replay set, arrival rate, repetitions, cache state, warm-up and observation windows. Define TTFT, TPOT and error handling. Include the token count source, quality scoring, resource sampling frequency and treatment of retries.

## 5. Results

| Run | Change | Success / total | P95 TTFT | P95 E2E | Output tokens/s | Peak memory | Raw data |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Baseline | | | | | | | |
| Candidate | | | | | | | |

Record paired quality changes, latency-qualified requests/s, variability and any confounding differences. Explain failed criteria and the next test.

## 6. Release decision

State the decision, owner, pause conditions, known-good artifacts, traffic recovery procedure and measured recovery time. List untested devices and workloads. Review licenses and redact private data before publication.
