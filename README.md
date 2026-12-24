# frameaudit

Offline frame-time analysis for rendering engineers, game development and performance QA. Compare ordered captures from two builds, quantify stutter episodes, and enforce predeclared regression thresholds. No game hooks, drivers, network services or runtime dependencies.

## Quick start

Python 3.10+.

```sh
python frameaudit.py examples/frames.csv
python frameaudit.py examples/candidate.csv --baseline examples/baseline.csv --max-p99-regression-pct 10
python -m unittest -v
```

The comparison example intentionally fails its gate. Exit code 0 means a valid report and any gates passed, 1 means regression gate failed, and 2 means invalid input or an I/O error.

CSV files contain one positive finite duration per row, default column frame_ms. Use --column for another header and --unit ms/us/s for its time unit. Default budgets correspond to 60 FPS, 30 FPS and 20 FPS. Supply repeated --budget-ms options for other budgets. Reports go to stdout by default; --output creates a new JSON file without overwriting existing files.

## Metrics

| Metric | Meaning |
| --- | --- |
| p95/p99, mean, median | Frame-duration distribution |
| MAD | Robust dispersion around median |
| throughput FPS | 1000 / mean duration |
| slowest 1% FPS | 1000 / mean duration of slowest ceil(1% of frames) |
| budget episodes | Contiguous runs exceeding a duration threshold |
| over-budget time fraction | Fraction of elapsed capture time spent in over-budget frames |
| capture SHA-256 | Digest of ordered normalized durations |

Baseline comparison returns absolute and relative changes plus budget exceedance differences in percentage points. Optional gates: --max-mean-regression-pct, --max-p99-regression-pct, --max-fps-drop-pct and --max-low-fps-drop-pct. A valid report is emitted even when a gate fails.

See [measurement protocol](docs/methodology.md) for definitions, reproducibility and limitations. This is a descriptive analysis tool, not a benchmark capture system, and the example data are synthetic.

## Source and security

The implementation, tests and MIT license are publicly available. No executable installer is required. See [SECURITY.md](SECURITY.md). Independent security review has not been established. The capture limit is two million frames; input processing and sorting consume memory proportional to capture size.

## Example output

[Captured CLI output](assets/cli-output.txt) from the documented example. [Reproduction script](https://github.com/begovicy/begovicy/blob/main/tools/capture_cli.py).

### Episode-level performance investigation

For each frame budget, the report now includes the ten worst contiguous over-budget episodes ranked by excess milliseconds, with ties resolved by frame order. Each episode has one-based first and last frame numbers, elapsed start time, duration, excess and peak. The total episode count is always reported even when the list is truncated. Frame times below 0.000001 ms are rejected as outside the supported capture range. These are offline measurements from supplied CSV, not a game overlay or a claim of real-time FPS improvement.

### Budget regression gate

Use --max-over-budget-regression-pp 5 with --baseline to fail a comparison if the share of over-budget frames increases by more than five percentage points at any configured budget. Each budget is checked separately. Comparison JSON also reports the change in episode count, longest episode length and cumulative excess milliseconds. This compares supplied offline traces; it does not establish causation or improve in-game FPS.
