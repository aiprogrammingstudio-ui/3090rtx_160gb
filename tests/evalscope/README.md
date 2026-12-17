# DeepSeek-V4.1-Flash in 2-bit on one RTX 3090: standard benchmarks vs frontier models

**16 December 2026.** The [daily DeepSeek setup](../../README.md#deepseek-v41-flash-1017-and-1214-160-gb-1516-december)
of this box (one RTX 3090, 160 GB of DDR4, two PCIe 3.0 NVMe drives) ran a standard benchmark suite overnight:
285 questions from five public benchmarks, through [EvalScope](https://github.com/modelscope/evalscope).

The model: DeepSeek-V4.1-Flash **1214**, a 748B MoE, in Unsloth's **UD-Q2_K_XL** (199.6 GB of weights, about 2.1 bits per weight on
average), served by [Project Maya](https://github.com/mw00/project-maya) 1.2.19 (the speed tests on the main page used 1.2.17). Part of the experts are read from the
NVMe while it runs.

## Result

| Benchmark | What it tests | Questions | Score | ±95% | Answers cut off |
|---|---|---|---|---|---|
| AIME 2026 | competition math (newest set) | 15 | **100%** (15/15) | ≥78% | 0 of 15 (32K cap) |
| IFEval | following format instructions | 80 | **92.5%** | ±6 | 0 |
| Global-MMLU nl + vi | general knowledge in Dutch and Vietnamese | 60 | **91.7%** (nl 27/30, vi 28/30) | ±7 | 0 |
| GPQA Diamond | graduate-level biology, physics, chemistry | 60 | **90.0%** | ±8 | 3 of 60 (16K cap) |
| MMLU-Pro | 14 subjects, 10 answer options | 70 | **85.7%** | ±8 | 0 |
| **All** | | **285** | **90.5%** | ±3 | |

Each question was asked once, at the same settings as our other tests (see "How it was run"). The full output of
the summary script is in [`summary_deepseek_1214_ud-q2_k_xl.md`](summary_deepseek_1214_ud-q2_k_xl.md).

- **GPQA Diamond matches the full-precision model.** DeepSeek reports 90.9%. AMD measured 90.15% for the original
  weights and 88.64% for its 4-bit MXFP4 build. At 2 bits we measured 90.0%: no loss we can see at this sample size.
- **The 3 GPQA answers cut off at 16K tokens count as wrong.** One of them had already reached the right answer and
  was writing its explanation. The other two were still undecided, not looping. With that one counted it would be ~91.7%.
- **AIME 2026, 15 of 15**, against 97.5% for the full model (AMD, mean of 16 runs). It used ~4,500 tokens per problem.
- **MMLU-Pro** per subject (5 each): 5/5 in biology, chemistry, computer science, engineering, health and math;
  4/5 in business, economics, law, other, philosophy, physics and psychology; **2/5 in history**. Five questions per
  subject is a hint, not a finding.
- **Dutch and Vietnamese are equally good** (27/30 and 28/30).

## Compared with frontier models from 2025 and 2026

Published numbers, collected on 16 December 2026. Each lab measures with its own setup (number of attempts,
thinking budget, tools for math), so read these as rough positions. Differences below ~3 points mean nothing, and our
own margin is ±6–8 points.

| Model (release) | GPQA Diamond | MMLU-Pro | AIME 2026 | AIME 2025 | IFEval | Source |
|---|---|---|---|---|---|---|
| **DeepSeek-V4.1-Flash 1214, UD-Q2_K_XL, one RTX 3090** | **90.0 (±8)** | **85.7 (±8)** | **100 (15/15)** | – | **92.5 (±6)** | this run |
| *DeepSeek-V4.1-Flash, original weights* | *90.9* | – | *97.5* | – | – | DeepSeek report; AMD |
| *DeepSeek-V4.1-Flash, MXFP4 (4-bit)* | *88.6* | – | *97.7* | – | – | AMD |
| **Late 2026, closed** | | | | | | |
| GPT-6.2 Astra | 96.8–97.0 | – | – | – | – | Epoch; BenchLM (Dec 2026) |
| Gemini 4 Hydrogen | 96.8 | – | – | – | – | Epoch (Dec 2026) |
| GPT-6 Astra | 96.0 | 89.8 | – | – | – | BenchLM |
| Gemini 3.1 Pro | 95.5 | 91.0–91.3 | – | – | – | Vals (Nov 2026); Kaggle |
| GPT-5.6 Sol | 95.2 | 89.1 | – | – | – | Vals |
| Grok 4.6 | 94.7 | – | – | – | – | Vals |
| Claude Fable 5.1 | – | **92.4** | – | – | – | Vals (Sept 2026) |
| Claude Opus 5 | – | 91.6–91.7 | – | – | – | Vals; Kaggle |
| Claude Fable 5 | – | 91.5 | – | – | – | Vals |
| Claude Opus 4.6 | – | – | – | – | 94.0 | arXiv 2605.18840 |
| **2026, open weights** | | | | | | |
| GLM-5.2 | – | – | 99.2 | – | – | model card (llm-stats) |
| DeepSeek V4 Pro | – | – | 96.7 | – | – | model card |
| Kimi K2.6 | – | – | 96.4 | – | – | model card |
| Kimi K2.5 | – | – | – | – | 93.9–94.0 | OpenCompass; arXiv 2605.18840 |
| Qwen3.5 (several sizes) | – | – | 90–93 | – | – | model cards |
| Gemma 4 31B | – | – | 89.2 | – | – | model card |
| Qwen3.7 Max | – | 89.6 | – | – | – | BenchLM |
| **Late 2025, closed** | | | | | | |
| Gemini 3 Pro | 91.9 | 90.1 | – | 95.0 | – | Google; DeepSeek-V3.2 paper |
| GPT-5.1 | 87.3–87.6 | – | – | – | – | aggregators |
| Grok 4 | 87.5 | – | – | ~91.7 | – | xAI |
| Claude Opus 4.5 | ~87.0 | 89.5 | – | – | – | Anthropic; Artificial Analysis |
| GPT-5 (Aug 2025) | 85.7 | – | – | 94.6 | – | OpenAI (Epoch measured 84.5) |
| Gemini 2.5 Pro | 84.0–86.4 | – | – | 88.0 | – | Google (Epoch measured 84.8) |
| Claude Opus 4 | 83.3 | – | – | – | – | aggregator |
| o3 | 83.3 | – | – | – | – | OpenAI |
| Claude Sonnet 4.5 | 82.3–83.4 | – | – | – | – | Anthropic |
| **2025, open weights** | | | | | | |
| Kimi K2 Thinking | 84.5 | 84.6 | – | 94.5 | – | Moonshot |
| DeepSeek V3.2 | 82.4 | 85.0 | – | 93.1 | – | DeepSeek-V3.2 paper |
| DeepSeek R1-0528 | 81.0 | 85.0 | – | 87.5 | – | DeepSeek |
| Qwen3-235B Thinking-2507 | 80–81 | 84.4 | – | 92.3 | – | Qwen |
| Qwen3-235B Instruct-2507 | – | – | – | – | 88.7 | Qwen |
| **2024, for scale** | | | | | | |
| o1 | ~78 | – | – | – | – | OpenAI |
| DeepSeek-R1 (Jan 2025) | 71.5 | 84.0 | – | – | – | R1 paper |
| Claude 3.5 Sonnet (Oct 2024) | ~65 | ~78 | – | – | – | Anthropic; TIGER-Lab |
| DeepSeek-V3 | 59.1 | 75.9 | – | – | – | V3 paper |
| GPT-4o | ~50–54 | ~73 | – | – | – | OpenAI simple-evals; TIGER-Lab |

"–" means we found no reliable published number. No lab publishes Global-MMLU per language, so the Dutch and
Vietnamese result has no outside reference; the fair one would be a cloud model run through this same suite.

**Where the 2-bit model on one 3090 stands:**
- **GPQA 90.0:** above every 2025 model except Gemini 3 Pro (91.9, within our margin). The newest closed models are
  5–7 points higher (95–97).
- **MMLU-Pro 85.7:** level with the best 2025 open models (Kimi K2 Thinking, DeepSeek V3.2, R1-0528, all ~85),
  4–7 points below Gemini 3 Pro, Claude Opus 4.5 and the 2026 leaders, within or near our ±8.
- **AIME 2026 and IFEval:** at the top of what is published. AIME no longer separates models at this level.

In short: on these benchmarks, a 2-bit quant on a used 2016 workstation with one consumer GPU scores like the best
cloud models of 2025, and a few points behind the newest ones.

## How it was run

- **EvalScope 1.16.0** (pinned), OpenAI-compatible API mode, **one request at a time**, streaming.
- **Sampling:** temperature 0.6, top_p 0.95, top_k 20, thinking on, **one attempt per question** (labs often report
  the mean of 8–16 attempts), zero-shot.
- **Output cap:** 16K tokens, 32K for AIME. We keep 16K as the default on purpose: a quant or engine that struggles
  tends to think longer, and the cut-off count shows it. A test gets 32K only when the full model needs it for correct
  answers (from the next run on, GPQA too).
- **Same questions for every model:** each benchmark is shuffled with seed 42 before taking the first N, so a
  smaller N is always a subset of a bigger one.
- **Engine:** Project Maya 1.2.19 (`maya-ds4 1.2.19`, build f8cbd3e0) in its daily configuration for this box, with DSpark speculative decoding on
  (drafts are verified by the full model, so the answers don't change).
- **Time:** about 9 hours for the 285 questions, at 13–19 tok/s. GPQA was the slowest at 3.4 min per question, Global-MMLU
  the fastest at 0.6 min. Maya returns the thinking inside the answer text, so the "Thinking tok/item" column in the
  summary reads 0 and "Out tok/item" includes the thinking.

We don't publish the raw answers: GPQA's authors ask that its questions not be posted online in plain text.

## Rerun it

```bash
python3 -m venv /data/evalscope/.venv
/data/evalscope/.venv/bin/pip install "evalscope[ifeval]==1.16.0"
# serve a model on an OpenAI-compatible endpoint at port 8080, then:
cd /tmp && /data/evalscope/.venv/bin/python -I run_suite.py mylabel trial   # ~19 questions: check settings first
cd /tmp && /data/evalscope/.venv/bin/python -I run_suite.py mylabel night   # the 285 questions above
/data/evalscope/.venv/bin/python -I summarize.py mylabel [otherlabel]      # two labels: paired comparison
```

[`run_suite.py`](run_suite.py) is exactly the suite used for this run; [`summarize.py`](summarize.py) makes the table.
Paths under `/data/evalscope` are ours; change them at the top of both scripts. Rerunning the same label resumes
where it stopped.

## Caveats

- **Small samples:** 285 questions in all, so ±3 points overall and ±6–8 per benchmark. Fine for big differences
  (a broken quant, a bad engine), too coarse for 1–2 point quant losses.
- **One run, one machine, one night.** Published scores use other prompts, budgets and attempt counts.
- **AIME 2026 is from February 2026** and may be in the training data of models released after that.
- **The comparison table comes from many sources:** lab reports, papers and leaderboard aggregators, which disagree
  with each other by 1–3 points (one even lists 99.8% on GPQA for a model Epoch measures at 96.8%). Where they differ we
  show a range or the more careful source (Epoch, Vals). Some 2025 numbers are the labs' launch figures as widely
  reported; some 2026 model names appear on a single aggregator only.
- **Project Maya is a young project.** Treat it as an experiment.

## Sources

- DeepSeek-V4.1-Flash technical report: [arXiv 2609.19969](https://arxiv.org/html/2609.19969v1)
- AMD MXFP4 build with full-precision reference scores:
  [amd/DeepSeek-V4.1-Flash-Quark-MXFP4](https://huggingface.co/amd/DeepSeek-V4.1-Flash-Quark-MXFP4)
- GPQA Diamond: [Epoch AI data via BenchLeader](https://www.benchleader.com/benchmarks/gpqa_diamond),
  [Vals via BenchLeader](https://www.benchleader.com/benchmarks/vals_gpqa),
  [BenchLM](https://benchlm.ai/benchmarks/gpqa-diamond),
  [Epoch: self-reported vs measured GPQA](https://epoch.ai/data-insights/self-reported-gpqa),
  [Artificial Analysis](https://www.artificialanalysis.ai/evaluations/gpqa-diamond),
  [neosignal](https://neosignal.io/benchmarks/gpqa-diamond),
  [Pydantic model registry](https://pydantic.dev/models/benchmarks/gpqa/)
- MMLU-Pro: [Vals.ai](https://www.vals.ai/benchmarks/mmlu_pro), [BenchLM](https://benchlm.ai/benchmarks/mmlu-pro),
  [PricePerToken](https://pricepertoken.com/leaderboards/benchmark/mmlu-pro),
  [MMLU-Pro paper](https://arxiv.org/pdf/2406.01574)
- AIME 2026: [llm-stats](https://llm-stats.com/benchmarks/aime-2026),
  [benchmarklist](https://benchmarklist.com/benchmarks/aime_2026/)
- IFEval: [arXiv 2605.18840](https://arxiv.org/pdf/2605.18840),
  [OpenCompass via BenchGecko](https://benchgecko.ai/benchmark/oc-ifeval)
- DeepSeek-V3.2 paper (V3.2 and Gemini 3 Pro rows): [arXiv 2512.02556](https://arxiv.org/pdf/2512.02556)
- Benchmark harness: [EvalScope](https://github.com/modelscope/evalscope)
