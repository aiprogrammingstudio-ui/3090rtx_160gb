#!/usr/bin/env python3
"""EvalScope runs against whatever model is served on an OpenAI-compatible endpoint at port 8080.

usage:  /data/evalscope/.venv/bin/python -I run_suite.py LABEL [SUITE] [--judge local|cloud] [--rescore]
  SUITE: trial (default, ~19 items: checks settings and timing) | night (one night, ~290 items)
  Rerunning the same LABEL resumes: answers already saved are reused, only missing items are generated.
  --judge: only for judge-scored benchmarks (none in these suites yet); config in judge_<name>.json next to this file.
  --rescore: score the saved answers of LABEL again (with --judge: let that judge score them), no new generation.

Settings are the same as our own answer test: temperature 0.6, top_p 0.95, top_k 20, 16K output cap,
ONE request at a time, 30 min timeout per request. Outputs: /data/evalscope/outputs/<LABEL>/<benchmark>/.
EvalScope is pinned (1.16.0 in /data/evalscope/.venv): results are only comparable between runs on the same version
and the same suite definition below.
"""
import json, os, sys, time, urllib.request

os.environ.setdefault("MODELSCOPE_CACHE", "/data/evalscope/cache/modelscope")
os.environ.setdefault("HF_HOME", "/data/evalscope/cache/hf")

from evalscope import TaskConfig, run_task  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
LABEL = args[0]
SUITE = args[1] if len(args) > 1 and not args[1].startswith("--") else "trial"
JUDGE = args[args.index("--judge") + 1] if "--judge" in args else None
BASE = "http://127.0.0.1:8080/v1"
MODEL = json.load(urllib.request.urlopen(BASE + "/models", timeout=30))["data"][0]["id"]

# (benchmark, items per subset, extra dataset_args). Few-shot off: these are chat/reasoning models.
SUITES = {
    "trial": [  # ~19 items
        ("ifeval", 4, {}),
        ("gpqa_diamond", 3, {"few_shot_num": 0}),
        ("mmlu_pro", 2, {"subset_list": ["law", "health"], "few_shot_num": 0}),
        ("global_mmlu", 3, {"subset_list": ["nl", "vi"], "few_shot_num": 0}),
        ("aime26", 1, {"max_tokens": 32768}),
    ],
    "night": [  # ~290 items; calibrate from the trial's minutes per item
        ("ifeval", 80, {}),
        ("gpqa_diamond", 60, {"few_shot_num": 0}),
        ("mmlu_pro", 5, {"few_shot_num": 0}),  # 14 subjects x 5 = 70
        ("global_mmlu", 30, {"subset_list": ["nl", "vi"], "few_shot_num": 0}),
        ("aime26", 15, {"max_tokens": 32768}),  # AIME 2026 (switched 2026-12-16 before any night run reached AIME)
    ],
}

RESCORE = "--rescore" in args  # score saved answers again (e.g. with a judge), no new generation

judge = {}
if JUDGE:
    with open(os.path.join(HERE, f"judge_{JUDGE}.json")) as f:
        jc = {k: v for k, v in json.load(f).items() if not k.startswith("_")}
    for m in jc["models"]:
        if "api_key_env" in m:
            m["api_key"] = os.environ[m.pop("api_key_env")]
        if m.get("model_id") == "AUTO":  # local judge: the model loaded now on port 8080
            m["model_id"] = MODEL
    judge = {"judge": jc}

for name, limit, extra in SUITES[SUITE]:
    extra = dict(extra)
    max_tokens = extra.pop("max_tokens", 16384)  # per-benchmark output cap; 16K = our answer test's cap
    work_dir = f"/data/evalscope/outputs/{LABEL}/{name}"
    t0 = time.time()
    print(f"=== {name}: limit {limit}/subset, model {MODEL}, {time.strftime('%H:%M:%S')}", flush=True)
    cfg = TaskConfig(
        model=MODEL,
        api_url=BASE,
        api_key="EMPTY",
        eval_type="openai_api",
        datasets=[name],
        # shuffle with the fixed seed BEFORE the limit: without it, limit takes the first N items (e.g. Global-MMLU's
        # first 30 are all abstract algebra). Same seed = same items for every model.
        dataset_args={name: {**extra, "shuffle": True}},
        limit=limit,
        eval_batch_size=1,  # one request at a time (EvalScope's default for API mode is 8)
        stream=True,
        timeout=1800,
        generation_config={"temperature": 0.6, "top_p": 0.95, "max_tokens": max_tokens, "extra_body": {"top_k": 20}},
        dataset_dir="/data/evalscope/cache/datasets",
        work_dir=work_dir,
        no_timestamp=True,
        use_cache=work_dir if os.path.isdir(work_dir) else None,  # resume
        rerun_review=RESCORE and os.path.isdir(work_dir),
        ignore_errors=True,
        seed=42,
        **judge,
    )
    run_task(task_cfg=cfg)
    print(f"=== {name} done in {(time.time() - t0) / 60:.1f} min", flush=True)
