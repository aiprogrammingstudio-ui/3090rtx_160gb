# Three local models, one RTX 3090: scores, speed and time (December 2026)

Three models that run on this box (one RTX 3090 24 GB, 160 GB RAM) answered the same 285 questions from five public
benchmarks, with the same settings. This page is the short version; the details are in [README.md](README.md#three-local-models-side-by-side-17-december).

## The three setups

| | DeepSeek | Flash-Next | Qwen4 |
|---|---|---|---|
| Model | DeepSeek-V4.1-Flash 1214 (748B MoE) | Qwen3.8-Flash-Next (125B MoE) | Qwen4-35B-A3B (MoE) |
| Precision of the weights | **2-bit** (Unsloth UD-Q2_K_XL) | **5-bit** (Unsloth UD-Q5_K_XL) | **4-bit** experts (NVFP4), 8-bit dense layers |
| Engine | Project Maya 1.2.19 | Strata 0.2.33 | HyperQwen (patched vLLM) |
| Where the model sits | GPU + RAM + part read from SSD | GPU + RAM | GPU only |

## Scores: how many answers were right

The models think before they answer, and each answer has a length limit (the **answer cap**, in tokens, thinking
included). An answer that is still thinking when it reaches the cap is **cut off**: it gives no answer and counts as
wrong. The numbers in brackets are those cut-offs.

| Benchmark | What it tests | Questions | Answer cap | DeepSeek | Flash-Next | Qwen4 |
|---|---|---|---|---|---|---|
| IFEval | following format instructions | 80 | 16K tokens | **92.5%** | **92.5%** | 77.5% (1 cut off) |
| GPQA Diamond | graduate-level science | 60 | 16K tokens | 90.0% (3 cut off) | **93.3%** | 75.0% (10 cut off) |
| MMLU-Pro | 14 subjects, 10 options each | 70 | 16K tokens | **85.7%** | 80.0% | 84.3% |
| Global-MMLU | knowledge in Dutch and Vietnamese | 60 | 16K tokens | **91.7%** | 90.0% | 85.0% |
| AIME 2026 | competition math | 15 | 32K tokens | **100%** | **100%** | 86.7% (2 cut off) |
| **All** | | **285** | | **90.5%** (3 cut off) | **89.5%** (none) | **80.7%** (13 cut off) |

With this many questions, differences under ~4 points overall (~8 per benchmark) can be chance.
**DeepSeek and Flash-Next are level; Qwen4 is about 10 points behind**, mostly on instructions and science.

## Speed and time to finish

| | DeepSeek | Flash-Next | Qwen4 |
|---|---|---|---|
| Writing speed during the tests (decode) | 13–20 tokens/s | 51–63 tokens/s | 253–365 tokens/s |
| Reading speed for a long prompt (prefill, 8K / 30K tokens) | 625 / 1,140 tokens/s | ~980 / ~2,990 tokens/s | ~6,150 / ~5,900 tokens/s |
| Average time per GPQA question | 3.4 min | 1.7 min | 13 s |
| **Time for all 285 questions** | **~9 hours** | **4.6 hours** | **34 minutes** |

The prompts here are short (at most ~1,600 tokens), so reading takes a second or two; almost all the time is writing.
Flash-Next writes 3× faster than DeepSeek but thinks about twice as long, so it finishes only ~2× sooner.

## Context: how long the answers got

The models think before answering; the thinking counts toward the answer length. Answers were capped at 16K
tokens (32K for AIME); an answer still thinking at the cap counts as wrong.

| | DeepSeek | Flash-Next | Qwen4 |
|---|---|---|---|
| Context the server allows | 128K | 256K | 48K |
| Average answer, GPQA / AIME | 3.7K / 4.5K tokens | 6.3K / 13.6K tokens | 4.4K / 8.1K tokens |
| Longest question + answer | 16.8K | 25.8K | 33.0K |
| **Answers cut off at the cap** | 3 | **0** | 13 |

No test came near a server's context limit; the answer cap is what limits. Most of Qwen4's cut-offs were still
undecided (one looped), so a higher cap would win it only 1–3 GPQA questions.

## In one line each

- **DeepSeek 2-bit:** top scores, slowest (~9 hours for the set). For hard questions when you can wait.
- **Flash-Next 5-bit:** same level as DeepSeek, twice as fast, thinks the longest and never ran out of room.
- **Qwen4:** 16× faster than DeepSeek, ~10 points lower. For quick, simple and well-defined work.

All three engines are young projects, so treat these setups as experiments. How it was run, the per-test tables and
the comparison with cloud models: [README.md](README.md).
