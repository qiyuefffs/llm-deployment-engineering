# 大模型部署知识体系
**简体中文** | [English](README.en.md)

请刚部署好的模型把 1 到 30 写成一行，用逗号隔开。服务返回 HTTP 200，流也正常结束，可屏幕上最后一个数是 **14**。下一步该换模型、加内存，还是改请求里的一个参数？

[跟着这条请求读完整个过程](docs/01-deployment-foundations/practice/first-service/output-study.md)。先看停止原因，再数分词片段，最后用同一批题目做对照试验。想先了解原理，可以从[第一部分](docs/01-deployment-foundations/01-knowledge-map.md)开始。

**[六部分目录](docs/01-deployment-foundations/SUMMARY.md)　·　[五层能力](docs/01-deployment-foundations/02-capability-layers/README.md)　·　[硬件实例](docs/01-deployment-foundations/engineering/README.md)　·　[故障速查](docs/01-deployment-foundations/06-troubleshooting.md)**

## 按任务开始

| 你想解决的问题 | 先做这一步 |
| --- | --- |
| 接到部署需求，怎么选硬件和引擎？ | [按项目顺序做选型与验证](docs/01-deployment-foundations/deployment-path.md) |
| 不装模型，能看懂一次失败的交付吗？ | [复核两次 CPU 实测](docs/01-deployment-foundations/practice/first-service/review-guide.md)，看看哪道题答错了，哪条请求返回了 500 |
| 模型文件能放下，长输入为什么还会失败？ | [计算 KV 预算并核对 224 MiB 的实际分配](docs/01-deployment-foundations/chapters/performance/capacity-lab.md) |
| 怎样决定是否上线？ | [从准入检查到回滚](docs/01-deployment-foundations/chapters/delivery/release-drill.md) · [资料与验证范围](docs/01-deployment-foundations/evidence/2026-12-review.md) |

在仓库根目录用 Python 3.10+ 复核公开数据，无需下载模型。退出码 0 代表记录一致，报告中 `exercise_passed=false` 保留了真实验收失败。

```bash
python docs/01-deployment-foundations/practice/first-service/review.py docs/01-deployment-foundations/practice/first-service/results/2026-12-13-output-study
```

## 按章节阅读

![大模型部署适配知识体系框架](docs/01-deployment-foundations/assets/edge-llm-deployment-framework-original.png)

| 内容 | 入口 | 说明 |
| --- | --- | --- |
| **最新知识体系** | [大模型部署知识体系](docs/01-deployment-foundations/README.md) | 硬件与软件栈入门、五层知识框架和技术专题 |
| 硬件与运行时入门 | [CPU/GPU/NPU与软件调用关系](docs/01-deployment-foundations/02-capability-layers/01-hardware-backends.md) | 从驱动、运行时、计算库理解部署环境 |
| 完整目录 | [五层能力目录](docs/01-deployment-foundations/SUMMARY.md) | 按硬件、模型、框架、性能和交付查看全部章节 |
| 硬件工程实例 | [GPU / NPU / Apple 实例矩阵](docs/01-deployment-foundations/engineering/README.md) | 每个平台按适配、基线、优化、结果和限制组织 |
| 独立 Case | [Case 目录](cases/README.md) | Case 的教程、脚本、输入、截图和结果单独保存 |
| CPU 顺序演练 | [完整服务实跑](docs/01-deployment-foundations/practice/first-service/README.md) | 从模型校验到 API、压测和验收的可公开演练 |

## 2026-10 技术更新

按原有五层框架补充当前部署方法，包含硬件条件、完整命令、实验对照和验收方式：

- [MTP与动态推测](docs/01-deployment-foundations/chapters/performance/speculative-decoding.md)、[DSpark完整部署](docs/01-deployment-foundations/chapters/performance/dspark.md)。
- [量化工程](docs/01-deployment-foundations/chapters/models/quantization.md)：LLM Compressor、GPTQ、FP8、NVFP4/MXFP4及KV精度。
- [当前推理引擎](docs/01-deployment-foundations/chapters/frameworks/serving-engines.md)、[PD分离与MoE](docs/01-deployment-foundations/chapters/performance/disaggregated-serving.md)、[DGX Spark](docs/01-deployment-foundations/chapters/hardware/dgx-spark.md)。
- [统一压测流程](docs/01-deployment-foundations/chapters/performance/benchmarking.md)及[官方资料、源码快照与验证状态](docs/01-deployment-foundations/evidence/2026-10-refresh.md)。

## 内容范围

- 五层工程主线：硬件与运行时、模型格式与量化、推理框架、显存与性能、工程交付。
- 平台基础：[NVIDIA与CUDA](docs/01-deployment-foundations/chapters/hardware/nvidia.md)、[AMD与ROCm](docs/01-deployment-foundations/chapters/hardware/amd.md)、[Mac/Metal/MLX](docs/01-deployment-foundations/chapters/hardware/apple.md)、[Intel与OpenVINO](docs/01-deployment-foundations/chapters/hardware/intel.md)、[昇腾与CANN](docs/01-deployment-foundations/chapters/hardware/ascend.md)。
- 每个硬件入口都记录环境、模型制品、启动参数、基线、优化实验、性能数据、失败原因和验收边界。
- FlowUs 中整理出的公开技术记录保留在对应实例中；私人路径、账号、凭据和内部地址已移除。

## 获取仓库

```bash
git clone https://github.com/qiyuefffs/llm-deployment-engineering.git
cd llm-deployment-engineering
```

源码和 Markdown 页面适合直接在 GitHub 阅读。`docs/01-deployment-foundations/book.html` 是可下载后离线检索的单文件版本；模型权重和缓存不随仓库提交，公开演练保留脱敏运行日志。

## 资料状态

CPU 顺序演练有公开运行结果。GPU、NPU 和多机记录按原始测试条件保留，并在页面中标明历史测试、缺失证据和未验证项目；这些数字不能直接视为当前设备的保证值。MUSA 页面提供适配与验证流程，实测结果待补充。

更新时间：**2026-12-13**
