# Offline review: why higher throughput can serve fewer requests on time

[简体中文](../../../01-deployment-foundations/practice/first-service/review-guide.md) · [Run the service](README.md) · [Benchmarking](../../chapters/performance/benchmarking.md)

Run these commands from the repository root with Python 3.10+. The [reviewer](../../../01-deployment-foundations/practice/first-service/review.py) needs no model, network or third-party packages.

```bash
python docs/01-deployment-foundations/practice/first-service/review.py
python docs/01-deployment-foundations/practice/first-service/review.py docs/01-deployment-foundations/practice/first-service/results/2026-10-18-windows-cpu
```

The reviewer checks the recorded hashes against the manifest, recomputes the functional outcomes and group statistics, and compares them with the saved decision. It cannot verify the bytes of an absent model. The October data lacks an explicit stream terminator field. Exit 0 means the checked evidence agrees. Exit 1 indicates missing or inconsistent evidence. With `--strict`, a valid report with failed acceptance exits 2. Argument errors also exit 2 without a report.

**Follow-up experiment**  [Why did the model stop at 14 when asked to count to 30?](output-study.md)

## Read the decision before the performance numbers

On December 13, 2026, the [same CPU model and artifacts](../../../01-deployment-foundations/practice/first-service/results/2026-12-13-windows-cpu/environment.json) reproduced the two failures seen in October. The model answered 2 for 2+2. The city and JSON tasks passed. A body containing only an opening brace returned 500, followed by a healthy response. See the [original answers](../../../01-deployment-foundations/practice/first-service/results/2026-12-13-windows-cpu/functional.json), [HTTP error](../../../01-deployment-foundations/practice/first-service/results/2026-12-13-windows-cpu/invalid-request.json) and [RFC 9110 on malformed requests](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5.1). Withhold release.

The December command uses `--reasoning off` and verbose logging. The October command used a template option. OS versions also differ. Neither run isolates the performance impact of these settings.

## Apply both latency limits to each successful request

Illustrative limits are 200 ms to first visible text and 800 ms to the end of the stream. The calculations use the December [individual responses](../../../01-deployment-foundations/practice/first-service/results/2026-12-13-windows-cpu/requests.jsonl) and [wall-clock windows](../../../01-deployment-foundations/practice/first-service/results/2026-12-13-windows-cpu/http-summary.json).

| Concurrency | Output tokens/s | Mean TTFT | Mean E2E | Both limits met | Latency-qualified requests/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 53.38 | 142.78 ms | 599.33 ms | 4/4 | 1.67 |
| 2 | 80.38 | 199.01 ms | 792.13 ms | 1/4 | 0.63 |

At concurrency two, both means meet the limits. Only `c2-r2` meets both individually. Divide one qualifying request by 1.592489 seconds to obtain 0.63 requests/s. Raising the first limit to 250 ms admits all four without changing the server.

```bash
python docs/01-deployment-foundations/practice/first-service/review.py --ttft-ms 250 --e2e-ms 800
```

The original prompts included the concurrency level in their text. These measurements describe the two observed windows. See the [matched replay](output-study.md) for results with identical input sets.

All eight responses hit the 32-token cap. Their protocol success does not establish task quality. The recorded TPOT is an approximation based on elapsed time after first visible text. Four samples cannot establish a reliable P99. For the next test keep the failed prompt, add held-out tasks, compare gateway and direct errors, and repeat matched workloads in alternating order before the [release drill](../../chapters/delivery/release-drill.md).
