# 从部署需求到上线决定

[目录](SUMMARY.md) · [English](../en/deployment-path.md) · [复盘模板](templates/deployment-review.md) · [本轮资料索引](evidence/2026-12-review.md)

接到“在现有机器上部署一个问答模型”时，先把问题改写成一次可以否决的实验。谁来使用，什么输入必须答对，最长等待多久，峰值有几条请求同时在生成，哪些条件一旦失败就不能上线？先把答案写入[实验记录](templates/experiment-record.md)，再挑模型。本页把原有五层知识按一次项目的实际决策顺序串起来。

## 先选一条可完成的路线

| 手里有什么 | 先完成什么 | 可以交付的东西 |
| --- | --- | --- |
| 只有 Python 3.10+ | [复核已公开的两次运行](practice/first-service/review-guide.md)，[核算 224 MiB KV](chapters/performance/capacity-lab.md) | 一份有依据的拒绝上线结论，附失败请求和下一轮试验 |
| Windows x64 CPU | 按[固定版本演练](practice/first-service/README.md)从零启动服务 | 一份新结果目录，含制品摘要、命令、逐请求输出与验收 |
| 有加速器和目标模型 | 先做下表的设备验证，再按[硬件实例](engineering/README.md)对照 | 后端日志、单请求质量基线、分阶段内存峰值 |
| 已有在线服务 | [设计负载](chapters/performance/benchmarking.md)，再做[上线与回滚演练](chapters/delivery/release-drill.md) | 同一批请求的质量、达标吞吐和回退证据 |

## 1. 定义验收单位

先写一条真实任务所需的字段。下面是**教学合同**，阈值为展示计算方法所选，不能直接套用为业务指标。

| 维度 | 示例约定 | 容易漏掉的反例 |
| --- | --- | --- |
| 输入 | 中文单轮，保存消息及渲染后 token 数，输出另留预算 | 只按字符数估计，忽略系统提示和历史轮次 |
| 质量 | 三道冒烟题逐项通过，JSON 要求布尔值 | `{"ready":1}` 可以解析，类型仍不符合约定 |
| 流式 | 收到正文、结束原因、正数用量与终止标记 | 只收到角色或部分正文，连接提前关闭 |
| 时延 | 同一请求首段正文 ≤200 ms 且端到端 ≤800 ms | 两个平均值都合格，逐请求可能只过 1/4 |
| 异常 | 畸形 JSON 返回约定的客户端错误，随后健康检查正常 | 服务依旧存活，但对该请求返回 500 |
| 稳定性 | 另行指定目标到达率、运行时间和恢复时限 | 每组四个样本只能做连通性演练 |

面向用户的成功比例要先定义分母。参阅 [Google SRE 的 SLO 方法](https://sre.google/workbook/implementing-slos/)。本例把畸形请求归入独立协议测试，正常负载中的超时和错误仍留在请求总数里。未采集的质量指标填“未测”。

## 2. 用最小实验筛选硬件和后端

先记录系统、处理器架构、设备型号、驱动、运行时与引擎版本。下面的官方资料用于核验候选路线。本轮只有 Windows CPU 重新实跑，其他行给出上机时应收集的证据。

| 平台 | 先查的兼容关系 | 最小验证与停止条件 |
| --- | --- | --- |
| [NVIDIA](chapters/hardware/nvidia.md) | [CUDA 兼容性](https://docs.nvidia.com/deploy/cuda-compatibility/latest/)与目标 GPU 架构、wheel 的运行时依赖 | 运行目标精度小算子并同步，再查引擎加载日志。出现架构或指令错误时先查对应 kernel |
| [AMD](chapters/hardware/amd.md) | [ROCm 兼容表](https://rocm.docs.amd.com/en/latest/compatibility/compatibility-matrix.html)对应的 GPU、系统和驱动组合 | 分开记录物理内存、后端可见量和可分配量。Linux 表不能给 Windows HIP 下结论 |
| [Apple](chapters/hardware/apple.md) | [MLX 统一内存](https://ml-explore.github.io/mlx/build/html/index.html)与模型制品，另查 Metal/GGUF 路线 | 固定一条路线，记录内存压力和换页，分别验证文本与图片请求 |
| [Intel](chapters/hardware/intel.md) | [OpenVINO 设备与执行模式](https://docs.openvino.ai/2025/openvino-workflow/running-inference/inference-devices-and-modes.html)及目标插件 | 分别记录枚举、编译和首次生成。自动选择时核实实际执行设备 |
| [昇腾](chapters/hardware/ascend.md) | [vLLM Ascend 安装说明](https://docs.vllm.ai/projects/ascend/en/latest/getting_started/installation.html)对应硬件、驱动、CANN 与插件组合 | 单卡先完成同一请求，跨卡前单测通信。不要外推到文档未覆盖的型号 |
| [MUSA](engineering/musa.md) | 按设备页准备版本与制品清单 | 当前缺设备实测，暂不填支持结论和性能值 |

若候选后端无法执行目标算子，先保留最小失败输入和首条报错。切换 CPU 或其他精度只作为定位对照，结果要单独标注。

## 3. 固定模型和请求，再选择引擎

1. 记录源仓库、revision、许可、每个分片摘要、tokenizer、聊天模板、停止符和推理模式。[模板文档](https://huggingface.co/docs/transformers/chat_templating)提醒先渲染文本再分词时可能重复加入特殊 token。用一次固定对话核对 token ID 和生成起点。
2. 本机 GGUF 可从 [llama.cpp](chapters/frameworks/llama-cpp.md) 开始；已经有服务端并发需求的任务，先查[服务引擎](chapters/frameworks/serving-engines.md)支持的模型、精度和接口。检查目标版本的[量化兼容表](https://docs.vllm.ai/en/stable/features/quantization/)，再看实际加载日志。
3. 先测未改变精度的基线。换量化候选时固定问题、模板、采样、输出上限与判分规则，记录逐题从对到错和从错到对。不同引擎或不同模板同时变化时，结论仅适用于整组配置。没有原精度对照时不能把答错归因于量化。
4. 用[容量实验](chapters/performance/capacity-lab.md)检查单序列长度和总 KV，再做加载、预热、长输入、并发四阶段测量。单设备容量不足时才评估卸载或[切分](chapters/performance/parallelism.md)，用每个 rank 的峰值验证。

## 4. 用同一条失败请求决定下一步

| 结果 | 下一次只改变什么 | 保留什么证据 |
| --- | --- | --- |
| 就绪但短题答错 | 固定制品与题目，只改变一个模板或推理选项 | [功能明细](practice/first-service/results/2026-12-13-windows-cpu/functional.json)、原始正文和停止原因 |
| 长输入失败 | 固定并发为 1，逐级增加输入长度 | 每槽上限、输入加输出、首次失败长度与峰值 |
| 并发越大吞吐越高但用户等待更久 | 固定长度，扫描并发，再单独扫描到达率 | [逐请求复核](practice/first-service/review-guide.md)、队列、资源采样和错误 |
| 异常请求返回 500 | 同一请求分别测试本机直连和网关 | 状态码、错误体、后续健康与合法请求 |
| 单机通过，多机退化 | 固定总资源，先测通信再测相同模型 | 拓扑、单机基线、每个 rank 和端到端时间 |

最后把结果写进[复盘模板](templates/deployment-review.md)，按[发布演练](chapters/delivery/release-drill.md)作决定。没有证据的环节保留为待验项。本文的 CPU 演练在质量和协议两项已失败，后面的性能分析用于定位与教学。
