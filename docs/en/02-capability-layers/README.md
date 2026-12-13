# Part II: five capability layers

[简体中文](../../01-deployment-foundations/02-capability-layers/README.md) | **English**

[Contents](../SUMMARY.md) · [Device engineering examples](../engineering/README.md)

Start with a service you can already launch. Can you tell where it runs, whether a different model would answer correctly, and how a second user changes response time? Each layer answers a different part of that question. Follow the [counting experiment](../practice/first-service/output-study.md) through the five chapters.

| Layer | Sections | Question to answer | Evidence to keep |
| --- | --- | --- | --- |
| [Hardware and runtime](01-hardware-backends.md) | 1.1–1.4 | Where did computation run? | Device, driver, backend, memory placement and a real output |
| [Model formats and quantization](02-model-formats-quantization.md) | 2.1–2.6 | What exactly did you load? | Artifact identity, tokenizer, chat template and quality checks |
| [Inference frameworks](03-inference-frameworks.md) | 3.1–3.6 | Why did generation stop? | Effective commands, stopping conditions and complete stream |
| [Memory and performance](04-memory-performance.md) | 4.1–4.6 | How many useful results did the service deliver? | Per-request answers, time windows, load and peak memory |
| [Engineering delivery](05-engineering-delivery.md) | 5.1–5.3 | Can the next component consume the result? | Acceptance rules, failures, recovery and rollback |

## Choose the first check

When a long answer ends early, inspect the original response. If the server rejected the request, compare the input and reserved output against the slot length. If generation reached its output cap, change the request budget first. If the server returned the full answer but the interface omitted part of it, replay the stream through the client.

Compare the requested settings, the values in the startup log and the user-visible outcome side by side. Use the [device records](../engineering/README.md) for platform-specific execution and the [measurement notes](../evidence/README.md) for limitations.

[Begin with hardware and runtimes](01-hardware-backends.md)
