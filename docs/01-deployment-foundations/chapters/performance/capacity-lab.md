# 容量实验：从模型配置算到实际 KV 缓冲区

[部署路线](../../deployment-path.md) · [显存组成](../../02-capability-layers/04-memory-performance.md) · [English](../../../en/chapters/performance/capacity-lab.md)

本例回答两个具体问题：为什么一个约 610 MiB 的 GGUF 还要分配 224 MiB 的 KV？同样的缓存预算能否同时接收两条 1025 token 的请求？以下命令在仓库根目录执行，只用 Python 3.10+ 标准库。

## 1. 先把四种长度分开

| 字段 | 本例数值 | 证据和用途 |
| --- | --- | --- |
| 模型训练上下文 | 40960 | [模型列表](../../practice/first-service/results/2026-12-13-windows-cpu/models.json) 的 `n_ctx_train`，不保证在线可用长度 |
| 服务总上下文 | 2048 | [命令](../../practice/first-service/results/2026-12-13-windows-cpu/server-command.json) 的 `-c 2048 -np 2` |
| 单个槽位 | 1024 | [日志](../../practice/first-service/results/2026-12-13-windows-cpu/server.log) 的 `n_ctx_seq`，这里只解释 b9557 本次运行 |
| 本次任务预算 | 按请求计算 | 渲染后的输入加计划输出，还要计入模型需要的特殊 token、历史和可能的思考输出 |

例如渲染后输入 900 token，计划输出 160，合计 1060，超出该槽 36。先缩短历史或调整服务上下文并重测。仅增大请求里的输出上限无法增加槽位容量。vLLM 的 [GPU KV cache size 和 Maximum concurrency](https://docs.vllm.ai/en/stable/serving/parallelism_scaling/) 采用缓存池与指定请求长度的估算，不能直接照搬此处的固定槽位算法。

## 2. 从制品读参数

以 [Qwen3-0.6B 配置](https://huggingface.co/Qwen/Qwen3-0.6B/blob/c1899de289a04d12100db370d81485cdf75e47ca/config.json)为起点，再核对[固定 GGUF](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/tree/23749fefcc72300e3a2ad315e1317431b06b590a)的实际加载日志。这里有 28 层，16 个查询头、8 个 KV 头，K 和 V 的每头维度均为 128。直接用 `hidden_size / num_attention_heads` 会得到 `1024 / 16 = 64`，在这个模型上少算一半。

本次权重为 Q8_0，运行时 K、V 各为 f16。两者精度分别查证。对形状相同、无前缀共享的全注意力层，依据 [b9557 的 K/V 张量分配](https://github.com/ggml-org/llama.cpp/blob/b9557/src/llama-kv-cache.cpp)：

```text
每 token 的 K 和 V = 2 × 28 层 × 8 个 KV 头 × 128 维 × 2 字节
                   = 114688 字节 = 112 KiB
每槽               = 112 KiB × 1024 = 112 MiB
两槽               = 224 MiB
```

```bash
python docs/01-deployment-foundations/examples/kv_budget.py --layers 28 --kv-heads 8 --head-dim 128 --tokens 1024 --sequences 2 --budget-mib 224
```

[计算器源码](../../examples/kv_budget.py)中的 `--tokens` 是每条序列的缓存长度。若误填总长度 2048 再乘两条，会重复计算。`--budget-mib` 只接受已经留给 KV 的空间。

## 3. 和日志逐项核对

在[12 月运行日志](../../practice/first-service/results/2026-12-13-windows-cpu/server.log)中搜索下列字段。`MiB` 按 2²⁰ 字节换算。

| 日志字段 | 本机记录 | 能解释什么 |
| --- | ---: | --- |
| CPU_Mapped model buffer | 604.15 MiB | 映射的模型张量，另有文件元数据 |
| CPU KV buffer | 224.00 MiB | K 和 V 各 112.00 MiB，与上式吻合 |
| CPU compute buffer | 27.01 MiB | 本次保留的计算工作区 |
| CPU output buffer | 1.16 MiB | 输出缓冲区 |

这些字段描述了分配项。内存映射的驻留页、其他分配及各阶段峰值需要单独采样。本次没有进程 RSS 或设备峰值时序，不能用四个数字相加宣称整机最低内存。

## 4. 敏感性实验：只多一个 token

下面**假设**引擎按 16 token 分块，每条序列独立向上取整。该块大小仅用于算例。

```bash
python docs/01-deployment-foundations/examples/kv_budget.py --layers 28 --kv-heads 8 --head-dim 128 --tokens 1025 --sequences 2 --block-size 16 --budget-mib 224
```

1025 向上取整到 1040，每条占 113.75 MiB，两条需 227.5 MiB。结果 `within_kv_budget=false`，仅按 KV 预算最多容纳一条。原演练还有单槽 1024 的独立限制，所以原配置连一条 1025 都不能直接放进一个槽。这个例子说明需要同时验证单条长度与总池容量。

## 5. 迁移到自己的设备

| 观察点 | 固定项 | 变化项和记录 |
| --- | --- | --- |
| 加载到就绪 | 模型与后端 | 权重映射、KV 预分配、设备空闲量 |
| 首次生成 | 最小请求 | 编译、图捕获、首个峰值与稳态差异 |
| 长输入 | 并发 1、输出预算 | 逐级增大输入，记录最先出现的拒绝、换页或 OOM |
| 并发扫描 | 代表性长度分布 | 增加活动序列数，记录队列、达标请求数与各设备峰值 |

如果实测 KV 大于估算，先查每层维度、实际 dtype、分块对齐与各 rank 复制。若分配在启动时已完成，请求变长时驻留量可能变化很小。对于不同窗口、共享前缀、MLA、混合循环状态、量化附加 scale 或跨卡切分，请回到[实际缓存实现](https://huggingface.co/docs/transformers/kv_cache)与每层日志。此[计算器](../../examples/kv_budget.py)只计算等宽 K/V 有效载荷，不能直接预测这些布局、吞吐或服务并发。
