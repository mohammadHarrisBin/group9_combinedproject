# Group 09 Trading Engine

![Group 09 banner](docs/banner.png)

Course project (Group 09) that builds a small trading data pipeline in C and compares each stage with timing benchmarks. It includes a fast trade reader, SMA, VWAP, OHLC and signal indicators, and several implementation variants (naive vs running SMA, fixed point vs floating point, malloc vs fixed buffers) measured on Windows and Raspberry Pi.

## What is here

- `stage0/` to `stageC/`: pipeline stages and their requirements
- `indicators/`: SMA, VWAP, OHLC and signal code
- `common/`: fast_reader, trade_io, timing and LED helpers
- `perfstats/`, `stageA+/`, `pseudo/`: benchmark scripts and result logs
- `Makefile`: builds every variant into `bin/`

## Build and run

Needs `gcc` and `make`.

```bash
make
```

Targets build into `bin/` and plots into `plots/`. Benchmark scripts: `run_bench.sh` (Linux / Raspberry Pi) and `benchmark_win.sh` (Windows). Existing result logs are in `stage0/`, `stageA+/`, `stageC/` and `full_bench_win.log`.

## Stack

C, gcc, Make.

## License

MIT
