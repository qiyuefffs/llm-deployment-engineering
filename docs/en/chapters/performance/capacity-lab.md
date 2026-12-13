# Capacity lab: explain a 224 MiB KV allocation

[简体中文](../../../01-deployment-foundations/chapters/performance/capacity-lab.md) · [Memory concepts](../../02-capability-layers/04-memory-performance.md) · [Deployment path](../../deployment-path.md)

The recorded b9557 command sets 2048 total context tokens and two slots. The [log](../../../01-deployment-foundations/practice/first-service/results/2026-12-13-windows-cpu/server.log) shows 1024 tokens per slot. The training context of 40960 is a separate limit. A rendered 900-token conversation with 160 tokens reserved for output exceeds one slot by 36. Check the actual server allocation before sizing the workload.

## Read the dimensions from the loaded artifact

The [Qwen configuration](https://huggingface.co/Qwen/Qwen3-0.6B/blob/c1899de289a04d12100db370d81485cdf75e47ca/config.json) specifies 28 layers, 16 query heads, 8 KV heads and a head dimension of 128. Using hidden size divided by query heads gives 64 and would halve this estimate. The Q8_0 weights use a separate precision from the two f16 caches.

For identical full-attention layers, the [K and V tensors](https://github.com/ggml-org/llama.cpp/blob/b9557/src/llama-kv-cache.cpp) require 2 × 28 × 8 × 128 × 2 = 114688 bytes per cached token. This gives 112 MiB per slot and 224 MiB for two. Run the [estimator](../../../01-deployment-foundations/examples/kv_budget.py) from the repository root.

```bash
python docs/01-deployment-foundations/examples/kv_budget.py --layers 28 --kv-heads 8 --head-dim 128 --tokens 1024 --sequences 2 --budget-mib 224
```

The log confirms two 112 MiB components, one each for K and V. The model mapping (604.15 MiB), compute buffer (27.01 MiB) and output buffer (1.16 MiB) are separate allocations. Peak resident memory requires independent sampling.

## Test a boundary

```bash
python docs/01-deployment-foundations/examples/kv_budget.py --layers 28 --kv-heads 8 --head-dim 128 --tokens 1025 --sequences 2 --block-size 16 --budget-mib 224
```

The second example assumes hypothetical 16-token blocks. Each sequence rounds up to 1040 tokens. Two require 227.5 MiB, so the KV budget alone fits one. The recorded server would still reject the length under its 1024-token slot limit. Supply only the residual KV budget to the calculator.

Measure loading, warm-up, long prompts and concurrency separately. Check alignment, allocation policy and per-rank duplication when estimates disagree. Sliding windows, prefix sharing, hybrid layers, MLA, quantization metadata and offloading require engine-specific accounting. See [cache strategies](https://huggingface.co/docs/transformers/kv_cache) and [vLLM capacity reporting](https://docs.vllm.ai/en/stable/serving/parallelism_scaling/).
