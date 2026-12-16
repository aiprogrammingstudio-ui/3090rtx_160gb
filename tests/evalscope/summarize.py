#!/usr/bin/env python3
"""One table per run: score, uncertainty, tokens and time per benchmark.

usage:  /data/evalscope/.venv/bin/python -I summarize.py LABEL [LABEL2]
  With two labels: also a paired comparison on the items both runs answered (same seed = same items).
Reads /data/evalscope/outputs/<LABEL>/<benchmark>/{reviews,predictions}/<model>/*.jsonl.
"""
import glob, json, math, os, sys

ROOT = "/data/evalscope/outputs"


def score_of(rec):
    sc = rec["sample_score"]["score"]
    vals = sc.get("value") or {}
    main = sc.get("main_score_name")
    if main and main in vals:
        return float(vals[main])
    return float(next(iter(vals.values()))) if vals else 0.0


def load(label):
    """{benchmark: {item_key: {score, out_tok, reason_tok, secs, truncated}}}"""
    runs = {}
    for bench_dir in sorted(glob.glob(f"{ROOT}/{label}/*/")):
        bench = os.path.basename(bench_dir.rstrip("/"))
        items = {}
        for rf in glob.glob(f"{bench_dir}reviews/*/*.jsonl"):
            pf = rf.replace("/reviews/", "/predictions/")
            preds = {}
            if os.path.exists(pf):
                for line in open(pf):
                    p = json.loads(line)
                    preds[p["index"]] = p
            subset = os.path.basename(rf)[:-6]
            for line in open(rf):
                r = json.loads(line)
                p = preds.get(r["index"], {})
                mo = p.get("model_output") or {}
                u = mo.get("usage") or {}
                ch = (mo.get("choices") or [{}])[0]
                key = f"{subset}#{(p.get('metadata') or {}).get('sample_id', r['index'])}"
                items[key] = {"score": score_of(r), "out_tok": u.get("output_tokens") or 0,
                              "reason_tok": u.get("reasoning_tokens") or 0, "secs": mo.get("time") or 0.0,
                              "truncated": ch.get("stop_reason") in ("length", "max_tokens", "model_length")}
        if items:
            runs[bench] = items
    return runs


def table(label, runs):
    print(f"\n## {label}\n")
    print("| Benchmark | Items | Score | ±95% | Out tok/item | Thinking tok/item | Min/item | Minutes | Cut off |")
    print("|---|---|---|---|---|---|---|---|---|")
    all_s = []
    for bench, items in runs.items():
        s = [v["score"] for v in items.values()]
        n = len(s)
        m = sum(s) / n
        ci = 1.96 * math.sqrt(max(m * (1 - m), 1e-9) / n)
        secs = sum(v["secs"] for v in items.values())
        all_s += s
        print(f"| {bench} | {n} | {100*m:.1f}% | {100*ci:.0f} | {sum(v['out_tok'] for v in items.values())/n:,.0f} | "
              f"{sum(v['reason_tok'] for v in items.values())/n:,.0f} | {secs/60/n:.2f} | {secs/60:.1f} | "
              f"{sum(v['truncated'] for v in items.values())} |")
    if all_s:
        m = sum(all_s) / len(all_s)
        print(f"| **all** | {len(all_s)} | {100*m:.1f}% | {100*1.96*math.sqrt(max(m*(1-m),1e-9)/len(all_s)):.0f} | | | | | |")


def paired(a_label, a, b_label, b):
    print(f"\n## Paired: {b_label} minus {a_label} (items both answered)\n")
    print("| Benchmark | Items | Diff | ±95% | A only right | B only right |")
    print("|---|---|---|---|---|---|")
    for bench in a:
        if bench not in b:
            continue
        keys = sorted(set(a[bench]) & set(b[bench]))
        if not keys:
            continue
        d = [b[bench][k]["score"] - a[bench][k]["score"] for k in keys]
        n = len(d)
        md = sum(d) / n
        sd = math.sqrt(sum((x - md) ** 2 for x in d) / (n - 1)) if n > 1 else 0.0
        print(f"| {bench} | {n} | {100*md:+.1f} | {100*1.96*sd/math.sqrt(n):.0f} | "
              f"{sum(1 for x in d if x < 0)} | {sum(1 for x in d if x > 0)} |")


labels = sys.argv[1:]
data = [load(l) for l in labels]
for l, r in zip(labels, data):
    table(l, r)
if len(labels) == 2:
    paired(labels[0], data[0], labels[1], data[1])
