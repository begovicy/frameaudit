<p align="center">
  <img src="assets/cover.png" width="100%" alt="frameaudit research project cover" />
</p>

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

## Actual command-line output

![Captured output from a real execution of the CLI](assets/cli-preview.png)

This image renders an excerpt of actual output, not a separate graphical interface. [Full captured output](assets/cli-output.txt) · [Reproduction script and example fixtures](https://github.com/begovicy/begovicy/blob/main/tools/capture_cli.py). The capture uses public or fabricated example inputs; temporary directory paths are redacted.
