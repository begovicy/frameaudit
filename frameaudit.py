"""Analyze offline game and rendering frame-time captures."""
import argparse
import csv
import json
import math
import statistics
import sys

def percentile(sorted_values, q):
    i = (len(sorted_values)-1)*q
    lo = int(i)
    hi = min(lo+1,len(sorted_values)-1)
    return sorted_values[lo]+(sorted_values[hi]-sorted_values[lo])*(i-lo)

def summarize(values, budgets=(16.6666666667, 33.3333333333, 50)):
    values = list(values)
    if not values or any(type(v) not in (float,int) or not math.isfinite(v) or v <= 0 or v > 1_000_000 for v in values):
        raise ValueError("frame times must be finite positive milliseconds")
    if any(type(b) not in (float,int) or not math.isfinite(b) or b <= 0 for b in budgets):
        raise ValueError("invalid budget")
    ordered = sorted(values)
    mean = statistics.fmean(values)
    tail_count = max(1, math.ceil(len(values)*.01))
    return {
        "frames":len(values),
        "mean_ms":mean,
        "median_ms":percentile(ordered,.5),
        "p95_ms":percentile(ordered,.95),
        "p99_ms":percentile(ordered,.99),
        "max_ms":ordered[-1],
        "throughput_fps":1000/mean,
        "slowest_1pct_fps":1000/statistics.fmean(ordered[-tail_count:]),
        "budgets":[{"ms":b,"over_count":sum(v>b for v in values),"over_fraction":sum(v>b for v in values)/len(values)} for b in budgets]
    }

def load_csv(path, column):
    with open(path,encoding="utf-8-sig",newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or column not in reader.fieldnames or reader.fieldnames.count(column)!=1:
            raise ValueError("missing or duplicate frame-time column")
        for i,row in enumerate(reader,2):
            try:
                yield float(row[column])
            except (TypeError,ValueError) as exc:
                raise ValueError(f"invalid frame time at row {i}") from exc

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture")
    parser.add_argument("--column",default="frame_ms")
    parser.add_argument("--baseline")
    args=parser.parse_args(argv)
    try:
        current=summarize(load_csv(args.capture,args.column))
        if args.baseline:
            baseline=summarize(load_csv(args.baseline,args.column))
            current={"candidate":current,"baseline":baseline,"delta":{"mean_ms":current["mean_ms"]-baseline["mean_ms"],"p99_ms":current["p99_ms"]-baseline["p99_ms"],"throughput_fps":current["throughput_fps"]-baseline["throughput_fps"]}}
        print(json.dumps(current,indent=2,allow_nan=False))
        return 0
    except (ValueError,OSError,OverflowError) as exc:
        print(f"frameaudit: {exc}",file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
