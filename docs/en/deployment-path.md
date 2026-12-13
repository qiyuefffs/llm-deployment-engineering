# From a deployment request to a release decision

[Contents](SUMMARY.md) · [简体中文](../01-deployment-foundations/deployment-path.md) · [Evidence](evidence/2026-12-review.md) · [Review template](templates/deployment-review.md)

Start with an actual request, the answer a user should receive, and the conditions under which you would withhold a release. Record the maximum rendered input length, reserved output, arrival pattern, latency limits and failure policy in the [experiment record](templates/experiment-record.md).

| Starting point | First task | Evidence to keep |
| --- | --- | --- |
| Any computer with Python 3.10+ | [Review a saved run](practice/first-service/review-guide.md) and [reproduce its KV allocation](chapters/performance/capacity-lab.md) | Failed requests and a release decision |
| Windows x64 CPU | [Run the pinned exercise](practice/first-service/README.md) | Fresh artifact checksums, logs and responses |
| An accelerator and a model | Select a backend below, then consult the [hardware matrix](engineering/README.md) | Actual device, kernel path, baseline answers and peak memory |
| A running service | [Design the load](chapters/performance/benchmarking.md) and [rehearse a release](chapters/delivery/release-drill.md) | Paired outcomes, latency-qualified throughput and recovery checks |

## 1. Define a successful request

The teaching example checks the exact arithmetic answer, city name and JSON boolean separately. A stream needs visible text, usage, a finish reason and its terminal event. A request can complete the protocol and still give a truncated answer. For a latency experiment, test both limits on the same request. Keep timeouts in the denominator. Score deliberately malformed inputs separately. See the [Google SRE workbook](https://sre.google/workbook/implementing-slos/).

## 2. Verify the execution path

Record the OS, architecture, device, driver, runtime, engine and model revisions before testing. Only the Windows CPU run was repeated for this update.

| Platform | Check first | Minimum evidence |
| --- | --- | --- |
| [NVIDIA](chapters/hardware/nvidia.md) | [CUDA compatibility](https://docs.nvidia.com/deploy/cuda-compatibility/latest/) and target architecture | Synchronize a small operation and verify the kernels used for the actual model |
| [AMD](chapters/hardware/amd.md) | [ROCm matrix](https://rocm.docs.amd.com/en/latest/compatibility/compatibility-matrix.html) for the exact device and OS | Compare physical, visible and allocatable memory. Check Windows support separately |
| [Apple](chapters/hardware/apple.md) | [MLX unified memory](https://ml-explore.github.io/mlx/build/html/index.html) and artifact format | Monitor memory pressure and swap. Test text and vision independently |
| [Intel](chapters/hardware/intel.md) | [OpenVINO devices and modes](https://docs.openvino.ai/2025/openvino-workflow/running-inference/inference-devices-and-modes.html) | Record discovery, compilation, generation and actual execution device |
| [Ascend](chapters/hardware/ascend.md) | [Plugin installation](https://docs.vllm.ai/projects/ascend/en/latest/getting_started/installation.html), driver and CANN | Run one device before testing collectives |
| [MUSA](engineering/musa.md) | Collect versions and artifacts | Device measurements remain pending |

## 3. Freeze the baseline

Record the artifact hashes and license, tokenizer, chat template, stop conditions and reasoning mode. Check the rendered tokens for a fixed conversation. [Chat template documentation](https://huggingface.co/docs/transformers/chat_templating) explains how a separate tokenization step can duplicate special tokens.

For local GGUF start with [llama.cpp](chapters/frameworks/llama-cpp.md). For a serving workload check [engine support](chapters/frameworks/serving-engines.md) and the [quantization table](https://docs.vllm.ai/en/stable/features/quantization/). Compare identical prompts and scoring rules against the original precision. Save both regressions and improvements. If the engine or template also changes, report the combined configuration.

## 4. Pick the next controlled test

When short prompts fail, freeze the task and change a single template or reasoning setting. For long-input failures, keep concurrency at one and sweep input length. If throughput increases while latency degrades, compare per-request outcomes and queueing at fixed lengths. For a bad HTTP status compare the same payload directly and through the gateway. For multi-node regressions measure communication separately and compare against a single-node baseline with explicit resource counts.

Document any missing evidence before a [release review](chapters/delivery/release-drill.md). The CPU example already fails two required checks.
