# Run a local inference service on a Windows CPU

[简体中文](../../../01-deployment-foundations/practice/first-service/README.md) · [Contents](../../SUMMARY.md) · [Offline evidence review](review-guide.md) · [Capacity lab](../../chapters/performance/capacity-lab.md)

Use the pinned binaries and model to test a complete service, inspect failures and run an isolated engine benchmark. **Both recorded runs failed acceptance.** Two of three functional checks passed, and malformed JSON returned HTTP 500. You can [review both records offline](review-guide.md) on any platform without downloading the model.

**Follow-up experiment**  [Why did the model stop at 14 when asked to count to 30?](output-study.md)

## 1. Check prerequisites

Use Windows x64, Python 3.10+, a CPU compatible with the release binary and an available loopback port 18080. Allow about 2 GiB of disk and preferably at least 8 GiB of RAM. No GPU, CUDA or PyTorch installation is needed.

| Component | Pinned configuration |
| --- | --- |
| Engine | [llama.cpp b9557](https://github.com/ggml-org/llama.cpp/releases/tag/b9557), build 0f7fada56, Windows x64 CPU |
| Model | Qwen/Qwen3-0.6B-GGUF, revision `23749fefcc72300e3a2ad315e1317431b06b590a` |
| File | `Qwen3-0.6B-Q8_0.gguf`, 639446688 bytes |
| Server | `127.0.0.1:18080`, alias `book-qwen3-06b`, 4 threads, no GPU layers |
| Context | 2048 total, two slots of 1024 tokens in this build |

Check the shared [manifest](../../../01-deployment-foundations/practice/first-service/manifest.json) for URLs and checksums. Model weights are downloaded separately under the model's license.

## 2. Prepare and run

The English edition shares the executable files in the Chinese edition's directory. Start in the repository root in PowerShell.

```powershell
cd docs/01-deployment-foundations/practice/first-service
python prepare.py --runtime-dir .runtime
python run_exercise.py --runtime-dir .runtime --output output/run-01
python review.py output/run-01
```

[prepare.py](../../../01-deployment-foundations/practice/first-service/prepare.py) checks the engine archive digest and the GGUF size and SHA256. Keep the extracted DLLs with the executables. If verification fails, inspect the download before continuing. Re-running preparation reuses verified downloads.

[run_exercise.py](../../../01-deployment-foundations/practice/first-service/run_exercise.py) refuses to overwrite a nonempty directory. It checks the port, starts its own server, waits for health and verifies the model alias. It sends three fixed prompts, malformed JSON and two groups of four streaming requests. It samples metrics and stops its own server before measuring pp64 and tg32. The original Chinese test prompts remain unchanged for comparison.

By default exit 0 signals completion. Check `exercise_passed` in `acceptance.json` for the decision. To return exit code 2 on failed acceptance use a fresh directory.

```powershell
python run_exercise.py --runtime-dir .runtime --output output/run-strict --strict
```

## 3. Inspect the server manually

Run the following from the same directory with the automated exercise stopped. Stop this foreground process with Ctrl+C before running another exercise.

```powershell
& ./.runtime/llama-server.exe -m .runtime/Qwen3-0.6B-Q8_0.gguf --host 127.0.0.1 --port 18080 --alias book-qwen3-06b -c 2048 -np 2 -t 4 -tb 4 -ngl 0 --metrics --reasoning off -lv 4
```

In a second PowerShell session, check readiness, model discovery and a regular completion.

```powershell
$base = 'http://127.0.0.1:18080'
Invoke-RestMethod "$base/health"
Invoke-RestMethod "$base/v1/models"
$body = @{model='book-qwen3-06b'; messages=@(@{role='user';content='What is 2+2? Reply with one digit.'}); temperature=0; max_tokens=64} | ConvertTo-Json -Depth 5
Invoke-RestMethod "$base/v1/chat/completions" -Method Post -ContentType 'application/json' -Body $body
```

The English request is a manual smoke test. Use the original exercise to compare published answers.

## 4. Inspect the evidence

| Run | Files | Decision |
| --- | --- | --- |
| October 18 | [Responses](../../../01-deployment-foundations/practice/first-service/results/2026-10-18-windows-cpu/functional.json), [HTTP groups](../../../01-deployment-foundations/practice/first-service/results/2026-10-18-windows-cpu/http-summary.json), [acceptance](../../../01-deployment-foundations/practice/first-service/results/2026-10-18-windows-cpu/acceptance.json) | Failed arithmetic and malformed request |
| December 13 | [Responses](../../../01-deployment-foundations/practice/first-service/results/2026-12-13-windows-cpu/functional.json), [HTTP groups](../../../01-deployment-foundations/practice/first-service/results/2026-12-13-windows-cpu/http-summary.json), [acceptance](../../../01-deployment-foundations/practice/first-service/results/2026-12-13-windows-cpu/acceptance.json) | Both failures reproduced |

For either run, inspect `server-command.json`, `environment.json`, `download-hashes.json` and `models.json` before comparing throughput. Check `requests.jsonl` for truncated responses and `invalid-request.json` for recovery. The [December engine benchmark](../../../01-deployment-foundations/practice/first-service/results/2026-12-13-windows-cpu/engine-benchmark.json) reports 337.58 tokens/s for prompt processing and 70.28 tokens/s for generation. These exclude HTTP queueing and measure different work.

Use the [offline review](review-guide.md) for per-request calculations and the [release drill](../../chapters/delivery/release-drill.md) for the follow-up plan.
