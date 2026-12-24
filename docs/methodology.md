# Measurement protocol

Frameaudit consumes an ordered sequence of positive frame durations from an external capture. It does not collect traces or hook into games.

## Definitions

- Throughput FPS: 1000 / arithmetic mean frame duration in milliseconds.
- Slowest 1% FPS: reciprocal of the arithmetic mean of the slowest ceil(n/100) frame durations, scaled by 1000. This is not necessarily the same metric as other tools' 1% low.
- Quantiles: linear interpolation at index (n-1)q in sorted samples.
- MAD: median of absolute deviations from the median.
- Budget exceedance: frame duration strictly greater than the declared threshold. Contiguous exceedances form an episode. Overrun time sums the amount above the threshold; time fraction sums the entire duration of over-budget frames.
- Capture SHA-256: ordered sequence of normalized IEEE-754 binary64 durations in network byte order. It does not hash original CSV bytes or attest to the capture's provenance.

## Comparing builds

Use the same machine, driver, resolution, rendering settings, scene and capture window. Predeclare warm-up exclusion in the capture procedure and use repeated runs when possible. Report individual captures rather than presenting the longest run as the only result.

Relative changes use the baseline as denominator. Higher duration means regression; lower FPS means regression. Gates are deterministic thresholds, not statistical hypothesis tests. Report all failed gates. The small-capture warning is heuristic. Frame durations often have temporal dependence; a single capture does not establish the distribution of performance across runs.

Data in examples and benchmark fixtures are synthetic. They demonstrate the analysis, not the performance of a real game or graphics card.
