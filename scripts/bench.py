#!/usr/bin/env python3
"""Build the pipeline, time every engine on sample data and write web/results.json.

Usage:
    python3 scripts/bench.py                 # build, run, write web/results.json
    python3 scripts/bench.py --rows-dev 500000 --rows-stress 200000
    python3 scripts/bench.py --skip-data     # reuse Datasets/ if it already exists

The numbers on the dashboard come from this run, not from old logs.
"""
import argparse
import json
import os
import platform
import re
import subprocess
import sys
import time
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ENGINES = [
    ("stageA", "bin/stageA_engine", "Streaming, sscanf reader"),
    ("stageA_plus", "bin/stageA_plus_engine", "Streaming, custom fast reader"),
    ("stageB_naive", "bin/stageB_naive_engine", "In RAM, naive SMA"),
    ("stageB_running", "bin/stageB_running_engine", "In RAM, running-sum SMA"),
    ("stageB_fp", "bin/stageB_fp_engine", "In RAM, fixed-point (long long)"),
    ("stageB_malloc", "bin/stageB_malloc_engine", "In RAM, exact malloc buffer"),
]


def run(cmd, cwd=ROOT, timeout=180):
    t0 = time.time()
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return p, time.time() - t0


def num(pattern, text, cast=float, default=None):
    m = re.search(pattern, text)
    if not m:
        return default
    return cast(m.group(1))


def parse_engine(stderr):
    return {
        "trades": num(r"Total Trades Processed\s*:\s*(\d+)", stderr, int),
        "buy": num(r"BUY Signals Raised\s*:\s*(\d+)", stderr, int),
        "sell": num(r"SELL Signals Raised\s*:\s*(\d+)", stderr, int),
        "total_ns": num(r"Total Run Time\s*:\s*(\d+)\s*ns", stderr, int),
        "total_ms": num(r"Total Run Time\s*:\s*\d+\s*ns\s*\(([\d.]+)\s*ms\)", stderr, float),
        "ns_per_trade": num(r"Time Per Trade\s*:\s*([\d.]+)\s*ns/trade", stderr, float),
        "trades_per_sec": num(r"Throughput\s*:\s*([\d.]+)\s*trades/sec", stderr, float),
    }


def parse_stage_c(stderr):
    out = {
        "trades": num(r"Total Trades Processed\s*:\s*(\d+)", stderr, int),
        "buy": num(r"BUY / SELL Signals\s*:\s*(\d+)\s*BUY", stderr, int),
        "sell": num(r"\d+\s*BUY\s*/\s*(\d+)\s*SELL", stderr, int),
        "avg_latency_ns": num(r"Average Trade Latency\s*:\s*([\d.]+)\s*ns", stderr, float),
        "worst_latency_ns": num(r"Worst-Case Latency\s*:\s*(\d+)\s*ns", stderr, int),
        "rival_sweep": [],
    }
    for m in re.finditer(r"^([\d.]+)\s*us\s+([-\d.]+)\s+(\d+)\s+(\d+)\s*$", stderr, re.M):
        out["rival_sweep"].append(
            {"r_us": float(m.group(1)), "pnl_usdt": float(m.group(2)), "wins": int(m.group(3)), "losses": int(m.group(4))}
        )
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows-dev", type=int, default=200_000)
    ap.add_argument("--rows-stress", type=int, default=100_000)
    ap.add_argument("--speed", default="10000000", help="Stage C replay speed multiplier")
    ap.add_argument("--skip-data", action="store_true")
    ap.add_argument("--out", default=os.path.join(ROOT, "web", "results.json"))
    args = ap.parse_args()

    test_csv = os.path.join(ROOT, "Datasets", "Group09", "test20.csv")
    dev_csv = os.path.join(ROOT, "Datasets", "Group09", "dev_1M.csv")
    stress_csv = os.path.join(ROOT, "Datasets", "stress_full.csv")

    if not args.skip_data or not (os.path.exists(test_csv) and os.path.exists(dev_csv) and os.path.exists(stress_csv)):
        print("generating sample data ...")
        p, _ = run([sys.executable, "scripts/gen_sample_data.py", "--dev", str(args.rows_dev), "--stress", str(args.rows_stress)])
        print(p.stdout.strip() or p.stderr.strip())

    print("building (make -j4) ...")
    p, _ = run(["make", "-j4"])
    if p.returncode != 0:
        print(p.stderr[-2000:])
        sys.exit("make failed")

    engines = []
    for key, binary, label in ENGINES:
        print("running", key, "...")
        p, wall = run([os.path.join(ROOT, binary)])
        res = parse_engine(p.stderr)
        res.update({"key": key, "label": label})
        res["wall_s"] = round(wall, 2)
        engines.append(res)

    print("running stageC ...")
    p, wall = run([os.path.join(ROOT, "bin", "stageC_engine"), args.speed], timeout=300)
    stage_c = parse_stage_c(p.stderr)
    stage_c["wall_s"] = round(wall, 2)
    stage_c["replay_speed"] = args.speed

    fastest = max((e for e in engines if e.get("trades_per_sec")), key=lambda e: e["trades_per_sec"])
    slowest = min((e for e in engines if e.get("trades_per_sec")), key=lambda e: e["trades_per_sec"])
    sizes = {}
    for name, path in (("test20", test_csv), ("dev", dev_csv), ("stress", stress_csv)):
        sizes[name] = {"rows": (args.rows_dev if name == "dev" else args.rows_stress if name == "stress" else 20),
                       "mb": round(os.path.getsize(path) / 1e6, 1) if os.path.exists(path) else None}

    try:
        cpu = [l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")][0]
    except Exception:
        cpu = platform.processor() or platform.machine()

    result = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "machine": {"cpu": cpu, "cores": os.cpu_count(), "arch": platform.machine(), "system": platform.system()},
        "datasets": sizes,
        "engines": engines,
        "stage_c": stage_c,
        "summary": {
            "fastest": fastest["key"],
            "fastest_trades_per_sec": fastest["trades_per_sec"],
            "slowest": slowest["key"],
            "slowest_trades_per_sec": slowest["trades_per_sec"],
            "speedup": round(fastest["trades_per_sec"] / slowest["trades_per_sec"], 2) if slowest["trades_per_sec"] else None,
            "signals_match": len({(e.get("buy"), e.get("sell")) for e in engines}) == 1,
            "buy_signals": engines[0].get("buy"),
            "sell_signals": engines[0].get("sell"),
        },
    }

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(result, f, indent=2)
    print("wrote", args.out)
    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()
