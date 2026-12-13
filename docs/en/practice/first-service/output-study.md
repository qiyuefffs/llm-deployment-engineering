# Why did the model stop at 14 when asked to count to 30?

[简体中文](../../../01-deployment-foundations/practice/first-service/output-study.md) · [Five layers](../../02-capability-layers/README.md) · [CPU walkthrough](README.md)

The user asked for integers from 1 through 30 separated by commas. The response ended at 14, yet the client received the final stream marker. Where would you look first?

## Read the stop reason

In the [original record](../../../01-deployment-foundations/practice/first-service/results/2026-12-13-windows-cpu/requests.jsonl), request `c1-r0` reports `done=true`, `finish_reason=length`, 35 prompt tokens and 32 completion tokens. Only 67 positions were used out of the 1024 available in that slot. The request had exhausted its own 32-token output limit.

The [b9557 tokenizer endpoint](https://github.com/ggml-org/llama.cpp/blob/b9557/tools/server/README.md) split the compact reference text into individual digits and commas. Up to 14, there are nine single digits, five two-digit numbers and thirteen commas. That gives 9 + 10 + 13 = 32 tokens. Through 30 the total is 9 + 42 + 29 = 80. The service reported 81 completion tokens for the successful compact response. Retokenized visible text and server usage are separate measurements.

## Control the prompts when changing concurrency

The original benchmark put a tracking label into the actual text. Labels at concurrency one began with 1, while those at concurrency two began with 2. To separate the effects, the [new experiment](../../../01-deployment-foundations/practice/first-service/output_study.py) replays the same four prompts at both settings. The IDs identify source prompts, independently of the current concurrency.

| Output cap | Concurrency | Complete streams | Length stops | Correct lists | Duration |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 32 | 1 | 4/4 | 4 | 0/4 | 2.412 s |
| 32 | 2 | 4/4 | 4 | 0/4 | 1.643 s |
| 128 | 1 | 4/4 | 0 | 2/4 | 6.245 s |
| 128 | 2 | 4/4 | 0 | 2/4 | 4.349 s |

At 128 tokens the two prompts with labels beginning with 2 produced lists starting at 2 at both concurrency levels. All four streams stopped normally. The results show an association with the input text. They do not establish why the model omitted 1.

## Make the parser's expectations explicit

With the tracking label removed, four repetitions of the same question produced complete numbers preceded by a sentence. A person can read that answer. A strict comma-separated parser expects the first field to contain only the first number.

We compared four ranges twice each. The second prompt added a requirement to output only digits and ASCII commas without an explanation or prefix. The same checker allowed whitespace around fields but required the entire expected sequence.

| Range | Original wording | Explicit wording | Completion tokens |
| --- | --- | --- | ---: |
| 1–30 | Explanatory text | Pass | 128 → 81 |
| 3–12 | Explanatory text | Pass | 50 → 23 |
| 8–19 | Repeated list with markup | Pass | 100 → 34 |
| 11–21 | Repeated list with markup | Pass | 98 → 33 |

The prompts scored 0/4 and 4/4 under that parser. These were exploratory examples chosen after seeing the earlier failures. Each pair used the same order. Use held-out tasks and vary the order before drawing broader conclusions.

## Check the evidence

From the repository root, run the following offline command with Python 3.10 or later.

```bash
python docs/01-deployment-foundations/practice/first-service/review.py docs/01-deployment-foundations/practice/first-service/results/2026-12-13-output-study
```

Compare `study.groups`, `without_prefix`, `plain` and `explicit` with the [raw records](../../../01-deployment-foundations/practice/first-service/results/2026-12-13-output-study/output-study.json). After preparing the Windows runtime, run these commands from the shared first-service directory to collect fresh evidence.

```powershell
python run_exercise.py --runtime-dir .runtime --output output/my-study --study-output
python review.py output/my-study
```

The [server command](../../../01-deployment-foundations/practice/first-service/results/2026-12-13-output-study/server-command.json) specifies four CPU threads, two slots and reasoning off. Temperature is zero and prompt caching is disabled in the requests. The 28 extra requests run after the original HTTP groups and metrics snapshot. The [original acceptance checks](../../../01-deployment-foundations/practice/first-service/results/2026-12-13-output-study/acceptance.json) still fail arithmetic and malformed JSON handling.
