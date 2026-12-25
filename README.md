# Group 09 Trading Engine

![Group 09 banner](docs/banner.png)

Course project (Group 09): a trading data pipeline in C that reads Binance-format trades, computes VWAP, OHLC, SMA (short 15 / long 100) and signals, and replays the stream against a rival bot. Six implementations of the same logic are timed on the same data.

Benchmark dashboard: https://mohammadharrisbin.github.io/group9_combinedproject/

## Screenshot

![Benchmark dashboard](docs/screenshots/01-benchmark.jpg)

## It runs out of the box now

The course datasets are not in the repo (`Datasets/` is gitignored), so every engine used to stop with "cannot open Datasets/...". Two scripts fix that:

- `scripts/gen_sample_data.py` writes `test20.csv`, `dev_1M.csv` and `stress_full.csv` in the format `common/trade_io.h` expects (`id,price,qty,quoteQty,time,isBuyerMaker,isBestMatch`).
- `scripts/bench.py` runs `make`, prepares data if missing, times every engine, parses the result and writes `web/results.json`. Stage C runs at high replay speed so the sweep finishes in seconds.

`web/index.html` is a static dashboard that reads `web/results.json`: throughput per engine, speed-up, Stage C latency and the rival bot sweep.

## Run it

Needs `gcc`, `make` and Python 3.

```bash
make -j4
python3 scripts/gen_sample_data.py --dev 200000 --stress 100000
python3 scripts/bench.py --skip-data
```

Then open `web/index.html` through any static server, for example `python3 -m http.server -d web 8000`.

Stage C replay in real time (default 1000x, use a bigger number to finish faster):

```bash
./bin/stageC_engine 10000000
```

## Sample run

On a 4-core Intel Xeon runner, 100,000 stress trades:

| Implementation | Throughput | Time per trade |
| --- | --- | --- |
| Stage A streaming, sscanf reader | 1.13M trades/s | 888 ns |
| Stage A+ streaming, fast reader | 4.66M trades/s | 214 ns |
| Stage B in RAM, naive SMA | 12.9M trades/s | 78 ns |
| Stage B in RAM, running-sum SMA | 32.0M trades/s | 31 ns |
| Stage B in RAM, fixed-point | 31.6M trades/s | 32 ns |
| Stage B in RAM, malloc buffer | 15.2M trades/s | 66 ns |

All six engines emit the same 178 BUY and 179 SELL signals. Your machine will differ; rerun `scripts/bench.py` to get your own numbers.

## What is here

- `stage0/` to `stageC/`: pipeline stages and their requirements
- `indicators/`: SMA, VWAP, OHLC and signal code
- `common/`: trade_io, fast_reader, timing and LED helpers
- `scripts/`: sample data generator and benchmark runner
- `web/`: static benchmark dashboard
- `perfstats/`, `stageA+/`, `pseudo/`: older benchmark scripts and logs

## Stack

C, gcc, Make, Python 3 (scripts only), plain HTML/JS dashboard.

## License

MIT
