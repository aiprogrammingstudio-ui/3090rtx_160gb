"""Speed sweep v2 for DeepSeek-V4.1-Flash on Project Maya (maya-ds4), one RTX 3090 + 160 GB (2026-12-15).

    python3 ds4_sweep2.py PLAN.json OUT.jsonl

Why v2 (what made v1, ds4_sweep.py, unreliable):
- the engine adds every run's expert choices to the pack's expert-profile.bin, which decides which experts start in
  VRAM: 45 minutes of v1 grew it 100.3M -> 132.6M selections, mostly the prefill test's repeated filler paragraph, so
  each later variant started with a VRAM placement tuned to the sweep's own prompts;
- the first start of a new build has no cached calibration (lane-times.txt, vram-late.txt) and plans VRAM
  conservatively (516 experts in VRAM instead of 872): phase 1 measured two such starts;
- single runs stacked greedily on the "best so far" turn noise into the foundation.
v2: before every start the pack's state files are restored from STATE (the profile as it was at 18:26, before any
sweep), every run uses --profile-readonly, every variant is applied to the plain config (no stacking), and the plan
repeats the foundation (F1, F2, F3) to measure the noise that is left.

PLAN.json: {"variants": [{"name": str, "args": {"--flag": "value" | true (bare flag) | null (remove)},
                          "env": {...}, "ctx": [32] or [32, 128]}]}
Per variant: warm-up (200 tokens, not counted); decode of 4 prompts (prose, code, maths, code edit), greedy;
prefill 8K and 32K (filler text, max_tokens 1); then for each K in "ctx": a real document of ~K thousand tokens
(Maya's own docs) and a question, max_tokens 1100: its TTFT (prefill at that depth) and decode tok/s at that depth.
Decode tok/s = (completion_tokens - 1) / (last token - first token). Greedy texts go to <name>.texts.json and their
hashes into OUT.jsonl, to check that "lossless" settings really give the same answers.
Only settings that do not change the answers belong here.
"""
import glob
import hashlib
import json
import os
import random
import re
import shutil
import signal
import statistics
import struct
import subprocess
import sys
import time
import urllib.request

MAYA = os.path.expanduser("~/maya-src/project-maya")
# (DS4_* environment variables point the sweep at another model: the defaults are 1017 Maya-S, as run on 2026-12-15)
BASE_CFG = os.environ.get("DS4_BASE_CFG", f"{MAYA}/maya-ds4.json")
SWEEP_CFG = os.environ.get("DS4_SWEEP_CFG", f"{MAYA}/maya-ds4-sweep.json")
PACK = os.environ.get("DS4_PACK", "/data/models/maya/DeepSeek-V4.1-Flash-1017-GGUF/Maya-S/maya-ds4")
STATE = os.environ.get("DS4_STATE", os.path.expanduser("~/qwen4_test/maya_2026-12-15/sweep_state"))
STATE_FILES = ("expert-profile.bin", "lane-times.txt", "vram-late.txt")
LOGDIR = os.environ.get("DS4_LOGDIR", os.path.expanduser("~/qwen4_test/maya_2026-12-15/sweep2"))
DISKS = ("nvme0n1", "nvme1n1")
URL = "http://127.0.0.1:8080"
GREEDY = {"temperature": 0}

EDIT_SRC = open(os.path.expanduser("~/qwen4_test/answer_test/run_answer_test.py")).read().splitlines()[:160]
PROMPTS = [
    ("prose", "Write an 800-word short story about a lighthouse keeper in Zeeland during the 1953 flood.", 900),
    ("code", "Write a complete Python module that implements a thread-safe LRU cache with a per-entry TTL, with "
             "docstrings, type hints and a pytest test suite.", 900),
    ("maths", "How many integers n with 1 <= n <= 10000 make n^2 + n + 41 divisible by 43? Explain your reasoning, "
              "then give the number.", 900),
    ("edit", "Here is a Python file:\n\n```python\n" + "\n".join(EDIT_SRC) + "\n```\n\nRename the function `chat` "
             "to `call_model` everywhere, add type hints to it, and output the complete updated file.", 1800),
]
PARA = ("The municipal archive of a mid-sized Dutch town keeps records of bridges, canals, windmills and bicycle "
        "paths, together with council minutes, budgets and letters from residents about drainage and road works. ")
DOCS = "\n\n".join(open(p, errors="replace").read() for p in sorted(glob.glob(f"{MAYA}/docs/*.md")))
CTX_QUESTION = ("\n\nWhich three of the settings described above matter most for decode speed on a PC with one GPU "
                "and most experts in RAM, and why? Answer in about 250 words.")


def post(body, timeout=3600):
    req = urllib.request.Request(f"{URL}/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=timeout)


def stream(messages, max_tokens, **extra):
    body = {"model": "deepseek-v4.1-flash", "messages": messages, "max_tokens": max_tokens, "stream": True,
            "stream_options": {"include_usage": True}, **extra}
    t0, first, last, usage, parts = time.time(), None, None, {}, []
    for line in post(body):
        if not line.startswith(b"data: {"):
            continue
        d = json.loads(line[6:])
        if d.get("usage"):
            usage = d["usage"]
        for c in d.get("choices") or []:
            delta = c.get("delta") or {}
            piece = (delta.get("reasoning_content") or delta.get("reasoning") or "") + (delta.get("content") or "")
            if piece:
                now = time.time()
                first = first or now
                last = now
                parts.append(piece)
    return t0, first, last, usage, "".join(parts)


def rate(ct, first, last):
    return round((ct - 1) / (last - first), 2) if first and last and last > first and ct > 1 else 0.0


def disk_read_bytes():
    total = 0
    for line in open("/proc/diskstats"):
        p = line.split()
        if p[2] in DISKS:
            total += int(p[5]) * 512
    return total


def decode(name, prompt, max_tokens, texts):
    d0 = disk_read_bytes()
    t0, first, last, usage, text = stream([{"role": "user", "content": prompt}], max_tokens, **GREEDY)
    ssd = (disk_read_bytes() - d0) / 1e6
    texts[name] = text
    ct = usage.get("completion_tokens", 0)
    wall = (last or t0) - t0
    return {"prompt": name, "tokens": ct, "ttft_s": round((first or t0) - t0, 2), "decode_tps": rate(ct, first, last),
            "wall_s": round(wall, 1), "ssd_mb_s": round(ssd / wall, 1) if wall > 0 else 0,
            "sha": hashlib.sha1(text.encode()).hexdigest()[:12]}


def prefill(k):
    words = int(k * 1000 / 1.25 / len(PARA.split()))
    text = f"[{random.random():.12f}] " + PARA * words + "\nSummarise the archive in one word."
    t0, first, last, usage, _ = stream([{"role": "user", "content": text}], 1, temperature=0)
    pt = usage.get("prompt_tokens", 0)
    ttft = (first or last or time.time()) - t0
    return {"k": k, "prompt_tokens": pt, "ttft_s": round(ttft, 1), "prefill_tps": round(pt / ttft, 1) if ttft else 0}


def ctx_decode(k, texts):
    doc = DOCS[: int(k * 1000 * 3.3)]
    d0 = disk_read_bytes()
    t0, first, last, usage, text = stream(
        [{"role": "user", "content": f"[{random.random():.12f}]\n" + doc + CTX_QUESTION}], 1100, **GREEDY)
    ssd = (disk_read_bytes() - d0) / 1e6
    texts[f"ctx{k}"] = text
    pt, ct = usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)
    ttft = (first or last or time.time()) - t0
    return {"k": k, "prompt_tokens": pt, "ttft_s": round(ttft, 1), "prefill_tps": round(pt / ttft, 1) if ttft else 0,
            "tokens": ct, "decode_tps": rate(ct, first, last), "ssd_gb": round(ssd / 1000, 1),
            "sha": hashlib.sha1(text.encode()).hexdigest()[:12]}


def make_cfg(variant):
    cfg = json.load(open(BASE_CFG))
    args, env = list(cfg["args"]), dict(cfg.get("env") or {})
    for flag, val in (variant.get("args") or {}).items():
        if val is True:
            if flag not in args:
                args.append(flag)
            continue
        if flag in args:
            i = args.index(flag)
            del args[i:i + 2]
        if val is not None:
            args += [flag, str(val)]
    if "--profile-readonly" not in args:
        args.append("--profile-readonly")
    env.update(variant.get("env") or {})
    cfg["args"], cfg["log"] = args, f"{LOGDIR}/{variant['name']}.engine.log"
    if env:
        cfg["env"] = env
    json.dump(cfg, open(SWEEP_CFG, "w"), indent=1)


def restore_state():
    for f in STATE_FILES:
        if os.path.exists(f"{STATE}/{f}"):
            shutil.copy2(f"{STATE}/{f}", f"{PACK}/{f}")


def profile_total():
    try:
        b = open(f"{PACK}/expert-profile.bin", "rb").read()
    except FileNotFoundError:   # (a new pack before its first run)
        return 0
    return sum(struct.unpack("<%dI" % (len(b) // 4), b))


def port_free():
    try:
        urllib.request.urlopen(f"{URL}/v1/models", timeout=3)
        return False
    except Exception:
        return True


def engine_running():
    return subprocess.run(["pgrep", "-f", "build/[m]aya-ds4"], capture_output=True).returncode == 0


def stop(proc):
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    for _ in range(90):
        if proc.poll() is not None and not engine_running():
            break
        time.sleep(1)
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        subprocess.run(["pkill", "-9", "-f", "build/[m]aya-ds4"])
    for _ in range(60):
        if port_free() and not engine_running():
            return
        time.sleep(1)


def mem_now():
    out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True).stdout.strip()
    free = subprocess.run(["free", "-g"], capture_output=True, text=True).stdout.splitlines()[1].split()
    return {"vram_mib": int(out or 0), "ram_used_gb": int(free[2]), "ram_cache_gb": int(free[5])}


def engine_facts(log):
    facts = {"drafts_kept": 0, "drafts_offered": 0, "dspark_kept": 0, "dspark_offered": 0, "vram_experts": []}
    try:
        for line in open(log, errors="replace"):
            m = re.search(r"drafts (\d+) of (\d+) kept \(DSpark (\d+) of (\d+)\)", line)
            if m:
                for key, val in zip(("drafts_kept", "drafts_offered", "dspark_kept", "dspark_offered"), m.groups()):
                    facts[key] += int(val)
            m = re.search(r"experts ([\d.]+) GB \((\d+) of (\d+) in VRAM\)", line)
            if m:
                facts["vram_experts"].append(int(m[2]))
            m = re.search(r"holds (\d+) % of the CPU lane's experts", line)
            if m:
                facts["ram_share_pct"] = int(m[1])
    except FileNotFoundError:
        pass
    return facts


def run(variant, out):
    restore_state()
    before = profile_total()
    make_cfg(variant)
    log = open(f"{LOGDIR}/{variant['name']}.maya.log", "w")
    t0 = time.time()
    proc = subprocess.Popen([f"{MAYA}/.venv/bin/python", f"{MAYA}/maya.py", "--config", SWEEP_CFG, "--port", "8080"],
                            cwd=MAYA, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                            start_new_session=True)
    rec = {"name": variant["name"], "args": variant.get("args") or {}, "env": variant.get("env") or {},
           "time": time.strftime("%m-%d %H:%M")}
    texts = {}
    try:
        while time.time() - t0 < 900:
            if proc.poll() is not None:
                raise RuntimeError("maya.py exited during load")
            if not port_free():
                break
            time.sleep(3)
        stream([{"role": "user", "content": "Say hi."}], 8, temperature=0)   # loads the engine if it waits for one
        rec["load_s"] = round(time.time() - t0)
        rec["mem"] = mem_now()
        decode("warmup", PROMPTS[0][1], 200, {})                             # not counted
        rec["decode"] = [decode(*p, texts) for p in PROMPTS]
        rec["decode_mean"] = round(statistics.mean(d["decode_tps"] for d in rec["decode"]), 2)
        rec["prefill"] = [prefill(k) for k in (8, 32)]
        rec["ctx"] = [ctx_decode(k, texts) for k in variant.get("ctx", [32])]
        rec["mem_after"] = mem_now()
    except Exception as e:  # a variant that fails is recorded, the sweep goes on
        rec["error"] = repr(e)[:300]
    finally:
        stop(proc)
    rec.update(engine_facts(f"{LOGDIR}/{variant['name']}.engine.log"))
    rec["profile_added"] = profile_total() - before      # 0 when --profile-readonly works
    json.dump(texts, open(f"{LOGDIR}/{variant['name']}.texts.json", "w"), indent=1)
    out.write(json.dumps(rec) + "\n")
    out.flush()
    print(f"{rec['time']} {variant['name']}: decode {rec.get('decode_mean')} "
          f"{[d['decode_tps'] for d in rec.get('decode', [])]} ssd MB/s {[d.get('ssd_mb_s') for d in rec.get('decode', [])]}"
          f" prefill {[p['prefill_tps'] for p in rec.get('prefill', [])]}"
          f" ctx {[(c['k'], c['prefill_tps'], c['decode_tps']) for c in rec.get('ctx', [])]}"
          f" vram {rec.get('vram_experts')} profile+{rec['profile_added']} {rec.get('error', '')}", flush=True)
    return rec


def main():
    plan, out_path = json.load(open(sys.argv[1])), sys.argv[2]
    os.makedirs(LOGDIR, exist_ok=True)
    with open(out_path, "a") as out:
        for v in plan["variants"]:
            run(v, out)
    restore_state()
    print("SWEEP DONE", flush=True)


if __name__ == "__main__":
    main()
