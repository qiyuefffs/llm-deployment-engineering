# 离线复核：为什么吞吐更高，达标请求却更少

[部署路线](../../deployment-path.md) · [启动服务](README.md) · [压测方法](../../chapters/performance/benchmarking.md) · [English](../../../en/practice/first-service/review-guide.md)

**延伸实验**　[为什么让模型数到 30，它却停在了 14？](output-study.md)

## 1. 不下载模型也能完成的实验

从仓库根目录运行。Python 3.10+，无需安装依赖或访问网络。将路径换成自己的新输出目录即可复核同一固定演练。

```bash
python docs/01-deployment-foundations/practice/first-service/review.py
python docs/01-deployment-foundations/practice/first-service/review.py docs/01-deployment-foundations/practice/first-service/results/2026-10-18-windows-cpu
```

先读 `acceptance` 和 `failed_tasks`，再看每组 `length_stops` 与 `latency_hits`。[复核脚本](review.py)按[同一套规则](acceptance.py)重算功能题、异常状态、分组计数、平均时延、吞吐和验收结论。它比对清单和记录中的制品摘要，无法重新校验未下载的模型字节。10 月未单独记录流终止标记，该项在旧记录里不可复核。

| 退出码 | 判定 |
| --- | --- |
| 0 | 所查证据一致，仍要看 `exercise_passed` |
| 1 | 文件缺失、数据损坏或复算与记录不符，先修复证据 |
| 2 | 使用 `--strict` 且演练验收失败，或命令行参数有误。前者有完整 JSON 报告 |

## 2. 先看质量与协议

2026-12-13，Windows x64、i5-12600KF、4 线程、llama.cpp b9557、Qwen3-0.6B Q8_0。本次使用 [b9557 原生选项](https://github.com/ggml-org/llama.cpp/blob/b9557/tools/server/README.md) `--reasoning off`，并开启 `-lv 4` 记录[内存分配](../../chapters/performance/capacity-lab.md)。[环境](results/2026-12-13-windows-cpu/environment.json)和[命令](results/2026-12-13-windows-cpu/server-command.json)均已保存。旧运行使用模板选项，详见[旧命令](results/2026-10-18-windows-cpu/server-command.json)。系统版本、启动参数及运行时负载存在差异，不计算跨日期的优化收益。

| 验收项 | 10 月 18 日 | 12 月 13 日 | 判定 |
| --- | --- | --- | --- |
| 计算 2+2，输出一个数字 | 2 | 2 | 两次都答错，原题保留 |
| 首都、指定 JSON | 两项通过 | 两项通过 | 新脚本另核对布尔类型及正常停止 |
| 请求体只有一个左花括号 | HTTP 500 | HTTP 500 | 客户端输入错误未按约定处理 |
| 之后的健康检查 | ok | ok | 存活检查通过，协议仍失败 |
| 流式请求 | 8/8 达到长度限制 | 8/8 达到长度限制 | 只评测流式链路，未完成列举任务 |

逐项核对[功能原文](results/2026-12-13-windows-cpu/functional.json)、[错误体](results/2026-12-13-windows-cpu/invalid-request.json)与[总判定](results/2026-12-13-windows-cpu/acceptance.json)。[RFC 9110 §15.5.1](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5.1)将请求语法错误列为 400 的适用情形；演练只要求 4xx 且随后健康。生产测试应进一步断言指定错误码和错误体，避免把鉴权失败或限流误当成解析器正确拒绝。

## 3. 用逐请求记录判断时延

以下仅分析 12 月这一次运行。[每组 4 个请求](results/2026-12-13-windows-cpu/requests.jsonl)，分别受并发上限 1、2 约束。每条最多生成 32 token。TTFT 从发出请求前计到首个非空正文片段，E2E 包含读取终止事件。`tpot_s` 按首段之后的时间除以剩余生成 token 数近似，包含客户端与收尾开销，不能当作逐 token 到达间隔。

**教学阈值**取 TTFT ≤200 ms 且 E2E ≤800 ms，两个条件必须落在同一条成功请求上。这个阈值用于回看样本，没有参与原始验收。

| 并发 | 输出 token/s | 平均 TTFT | 平均 E2E | 同时达标 | 仅计时延的达标吞吐 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 53.38 | 142.78 ms | 599.33 ms | 4/4 | 1.67 请求/s |
| 2 | 80.38 | 199.01 ms | 792.13 ms | 1/4 | 0.63 请求/s |

以并发 2 为例，[分组窗口](results/2026-12-13-windows-cpu/http-summary.json)为 1.592489 秒，128 个输出 token 除以窗口约为 80.38。四条请求中只有 `c2-r2` 的 TTFT 约 111 ms，其余三条为 225–234 ms。虽然两列均值都在门槛内，逐条检查只剩 1 条，故 `1 / 1.592489 ≈ 0.63`。若任务要求完整列举 1 至 30，这批截断回答不能计作业务成功。

```bash
python docs/01-deployment-foundations/practice/first-service/review.py --ttft-ms 250 --e2e-ms 800
```

放宽首段阈值后，并发 2 变为 4/4，说明结论依赖验收目标。改动的是离线判定条件，服务没有变快。每组只有四条样本，无法据此推断稳定的 P99 或生产最大并发。[vLLM 的 goodput 参数](https://docs.vllm.ai/en/stable/cli/bench/serve/)也按请求组合时延约束；不同客户端的计时起点与输出定义仍需对齐。

**比较并发时有个限制。** 原脚本把并发档位写进了提示词，两组读到的文字不同。这里比较的是两个已发生的运行窗口。要单独观察并发的作用，先看[用相同四条输入重放的试验](output-study.md)。

## 4. 下一轮实验怎么做

1. 保留原算术题作为回归样本，加入未用于调参的同类题。先固定模板、模式与输出上限复测，再单独切换推理模式，分别记录正文、推理 token、结束原因和时延。只看到一次错答无法定位到量化或模板。
2. 在同一引擎上保留原始畸形请求和一个合法对照。若增加网关校验，同时保存直连与经网关的响应。只有网关改成 400 时，结论限定为入口完成拦截。
3. 固定输入与输出分布，增加重复轮次、交替测试顺序，测量队列和资源。[引擎基准](results/2026-12-13-windows-cpu/engine-benchmark.json)的 pp64 为 337.58、tg32 为 70.28 token/s，不含 HTTP 服务排队，不能当作线上请求吞吐。

**本轮决定：保留教学样例，暂不通过交付验收。** 失败依据是功能答错与异常响应。后续按[上线与回滚演练](../../chapters/delivery/release-drill.md)重新取证。
