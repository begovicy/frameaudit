# frameaudit

**Turn frame-time captures into actionable performance metrics.**

A dependency-free offline Python CLI for game developers, rendering engineers and performance QA. Analyze CSV frame-time captures or compare a candidate build with a baseline.

```sh
python frameaudit.py examples/frames.csv
python frameaudit.py new.csv --baseline old.csv --column frame_ms
python -m unittest -v
```

Input: one positive finite frame duration in milliseconds per CSV row (column defaults to frame_ms). Output: JSON containing frame count, mean, median, p95, p99, maximum, throughput FPS, slowest 1% FPS, and frame budget exceedance counts.

Throughput FPS is 1000 divided by mean frame duration. Slowest 1% FPS is 1000 divided by the mean duration of the slowest ceil(1% of N) frames; other tools may use different definitions. Percentiles use linear interpolation. Baseline comparisons are descriptive, not statistical significance tests. Use identical workloads and capture settings; small captures are noisy.

Frameaudit reads existing capture files only: it does not attach to games, alter game memory, bypass anti-cheat, or measure hardware directly. Example data are synthetic.

Python 3.10+, MIT license.

## Source and security

The source code, tests and MIT license are publicly available in this repository. No separate executable installer is required for the documented source-based workflow. Review [SECURITY.md](SECURITY.md) for the program's access and security limitations. Run the test suite locally before use; independent security review has not been established.
