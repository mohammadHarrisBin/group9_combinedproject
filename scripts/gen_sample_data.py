#!/usr/bin/env python3
"""Generate sample trade CSVs so the Group 09 pipeline runs out of the box.

The course datasets (Datasets/) are not in the repo. This script writes files
in the same format the readers expect:

    id,price,qty,quoteQty,time,isBuyerMaker,isBestMatch

Files (paths match common/trade_io.h):
    Datasets/Group09/test20.csv   20 trades      (TEST20)
    Datasets/Group09/dev_1M.csv   1,000,000      (DEV)
    Datasets/stress_full.csv      500,000        (STRESS)

Usage:
    python3 scripts/gen_sample_data.py                 # all three files
    python3 scripts/gen_sample_data.py --dev 200000    # smaller dev file
    python3 scripts/gen_sample_data.py --out /tmp/ds   # different folder
"""
import argparse
import os
import random

HEADER = "id,price,qty,quoteQty,time,isBuyerMaker,isBestMatch\n"


def write_trades(path, rows, seed=9, start_price=50000.0, start_time=1_700_000_000_000_000):
    rnd = random.Random(seed)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    price = start_price
    t = start_time
    with open(path, "w", newline="") as f:
        f.write(HEADER)
        for i in range(rows):
            # small trend + noise so indicators and signals have something to chew on
            price += rnd.gauss(0.0, 2.5) + (0.6 if (i // 500) % 2 == 0 else -0.6)
            price = max(price, 100.0)
            qty = round(abs(rnd.gauss(0.8, 0.4)) + 0.001, 6)
            t += rnd.randint(200_000, 3_000_000)  # microseconds
            maker = "True" if rnd.random() < 0.5 else "False"
            f.write(f"{i + 1},{price:.2f},{qty:.6f},{price * qty:.6f},{t},{maker},True\n")
    size_mb = os.path.getsize(path) / 1e6
    print(f"{path}: {rows} trades, {size_mb:.1f} MB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="Datasets", help="folder for the datasets (default: Datasets)")
    ap.add_argument("--dev", type=int, default=1_000_000, help="rows in dev_1M.csv")
    ap.add_argument("--stress", type=int, default=500_000, help="rows in stress_full.csv")
    ap.add_argument("--test", type=int, default=20, help="rows in test20.csv")
    args = ap.parse_args()

    group = os.path.join(args.out, "Group09")
    write_trades(os.path.join(group, "test20.csv"), args.test, seed=20)
    write_trades(os.path.join(group, "dev_1M.csv"), args.dev, seed=9)
    write_trades(os.path.join(args.out, "stress_full.csv"), args.stress, seed=5)


if __name__ == "__main__":
    main()
