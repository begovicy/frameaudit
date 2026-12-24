"""Offline frame-time analysis and deterministic regression gates."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics
import struct
import sys

VERSION = "0.3.0"
MAX_FRAMES = 2_000_000
MIN_FRAME_MS = 1e-6
MAX_EPISODES = 10
DEFAULT_BUDGETS = (1000/60, 1000/30, 50)

def percentile(sorted_values, q):
    if not sorted_values or not 0 <= q <= 1:
        raise ValueError("percentile needs data and q in [0, 1]")
    i = (len(sorted_values)-1)*q
    lo = int(i)
    hi = min(lo+1,len(sorted_values)-1)
    return sorted_values[lo]+(sorted_values[hi]-sorted_values[lo])*(i-lo)

def _capture(values):
    result = []
    for v in values:
        if type(v) not in (float,int) or not MIN_FRAME_MS <= v <= 1_000_000 or not math.isfinite(v):
            raise ValueError("frame times must be finite positive milliseconds")
        if len(result) >= MAX_FRAMES:
            raise ValueError("capture exceeds frame limit")
        result.append(float(v))
    if not result:
        raise ValueError("capture is empty")
    return result

def _budget_profile(values, budget):
    count = episodes = longest = run = 0
    overrun = over_time = 0.0
    elapsed = episode_start = duration = excess = peak = 0.0
    first = 0
    top = []
    def finish(end):
        nonlocal longest
        longest = max(longest, run)
        top.append({"first_frame":first,"last_frame":end,"frames":run,
                    "start_ms":episode_start,"duration_ms":duration,
                    "overrun_ms":excess,"peak_ms":peak})
        top.sort(key=lambda e:(-e["overrun_ms"],e["first_frame"]))
        del top[MAX_EPISODES:]
    for i,v in enumerate(values,1):
        if v > budget:
            count += 1
            overrun += v-budget
            over_time += v
            if run == 0:
                episodes += 1
                first = i
                episode_start = elapsed
                duration = excess = peak = 0.0
            run += 1
            duration += v
            excess += v-budget
            peak = max(peak,v)
        elif run:
            finish(i-1)
            run = 0
        elapsed += v
    if run:finish(len(values))
    return {"ms":budget,"over_count":count,"over_fraction":count/len(values),
            "overrun_ms":overrun,"over_budget_time_fraction":over_time/math.fsum(values),
            "episodes":episodes,"longest_episode_frames":longest,
            "worst_episodes":top,"episodes_truncated":episodes>MAX_EPISODES}

def summarize(values, budgets=DEFAULT_BUDGETS):
    values = _capture(values)
    budgets = tuple(budgets)
    if not budgets or len(budgets)>32 or any(type(b) not in (float,int) or not math.isfinite(b) or b <= 0 for b in budgets) or len(set(budgets))!=len(budgets):
        raise ValueError("provide 1–32 distinct positive finite budgets")
    ordered = sorted(values)
    mean = statistics.fmean(values)
    tail_count = max(1, math.ceil(len(values)*.01))
    median = percentile(ordered,.5)
    deviations = sorted(abs(v-median) for v in values)
    h = hashlib.sha256()
    for v in values:
        h.update(struct.pack(">d",v))
    return {
        "frames":len(values),
        "capture_sha256":h.hexdigest(),
        "duration_ms":math.fsum(values),
        "mean_ms":mean,
        "median_ms":median,
        "mad_ms":percentile(deviations,.5),
        "p95_ms":percentile(ordered,.95),
        "p99_ms":percentile(ordered,.99),
        "max_ms":ordered[-1],
        "throughput_fps":1000/mean,
        "slowest_1pct_fps":1000/statistics.fmean(ordered[-tail_count:]),
        "budgets":[_budget_profile(values,b) for b in budgets]
    }

def timeline(values,budget,bins=120):
    """Partition ordered frames into nonempty contiguous bins without losing peaks."""
    if type(bins) is not int or not 1<=bins<=400:
        raise ValueError("timeline bins must be an integer in [1, 400]")
    if type(budget) not in (int,float) or not math.isfinite(budget) or budget<=0:
        raise ValueError("timeline budget must be finite and positive")
    values=_capture(values)
    n=len(values);count=min(bins,n);elapsed=0.0;out=[]
    for i in range(count):
        first=i*n//count;last=(i+1)*n//count
        chunk=values[first:last];duration=math.fsum(chunk)
        out.append({"first_frame":first+1,"last_frame":last,"start_ms":elapsed,
                    "duration_ms":duration,"mean_ms":duration/len(chunk),
                    "peak_ms":max(chunk),"over_count":sum(v>budget for v in chunk)})
        elapsed+=duration
    return out

def compare(candidate, baseline, gates=None):
    metrics = ("mean_ms","p99_ms","throughput_fps","slowest_1pct_fps")
    if [x["ms"] for x in candidate["budgets"]] != [x["ms"] for x in baseline["budgets"]]:
        raise ValueError("candidate and baseline budgets must match")
    delta = {key:candidate[key]-baseline[key] for key in metrics}
    relative = {key:100*(candidate[key]/baseline[key]-1) for key in metrics}
    budget_delta = []
    for c,b in zip(candidate["budgets"],baseline["budgets"]):
        budget_delta.append({"ms":c["ms"],"over_fraction_delta_pp":100*(c["over_fraction"]-b["over_fraction"]),
                             "over_budget_time_delta_pp":100*(c["over_budget_time_fraction"]-b["over_budget_time_fraction"]),
                             "episode_count_delta":c["episodes"]-b["episodes"],
                             "longest_episode_frames_delta":c["longest_episode_frames"]-b["longest_episode_frames"],
                             "overrun_ms_delta":c["overrun_ms"]-b["overrun_ms"]})
    checks = []
    if gates:
        allowed={"max_mean_regression_pct":"mean_ms","max_p99_regression_pct":"p99_ms",
                 "max_fps_drop_pct":"throughput_fps","max_low_fps_drop_pct":"slowest_1pct_fps"}
        for key,limit in gates.items():
            if type(limit) not in (float,int) or not math.isfinite(limit) or limit<0:
                raise ValueError("invalid regression gate")
            if key=="max_over_budget_regression_pp":
                if limit>100:raise ValueError("percentage-point gate must be in [0, 100]")
                for d in budget_delta:
                    observed=d["over_fraction_delta_pp"]
                    checks.append({"gate":key,"budget_ms":d["ms"],"limit_pp":limit,
                                   "observed_regression_pp":observed,
                                   "passed":observed<=limit or math.isclose(observed,limit,rel_tol=1e-12,abs_tol=1e-12)})
                continue
            if key not in allowed:
                raise ValueError("invalid regression gate")
            observed=relative[allowed[key]]
            if key in ("max_fps_drop_pct","max_low_fps_drop_pct"):
                observed=-observed
            checks.append({"gate":key,"limit_pct":limit,"observed_regression_pct":observed,
                           "passed":observed<=limit or math.isclose(observed,limit,rel_tol=1e-12,abs_tol=1e-12)})
    warnings=[]
    if min(candidate["frames"],baseline["frames"])<1000:
        warnings.append("Fewer than 1000 frames in a capture: tail metrics may be unstable.")
    if candidate["frames"]!=baseline["frames"]:
        warnings.append("Capture lengths differ. Confirm identical workloads and capture windows.")
    return {"version":VERSION,"candidate":candidate,"baseline":baseline,"delta":delta,
            "relative_change_pct":relative,"budget_delta":budget_delta,"gates":checks,
            "passed":all(c["passed"] for c in checks),"warnings":warnings}

def load_csv(path, column, unit="ms"):
    scales={"ms":1.0,"us":.001,"s":1000.0}
    if unit not in scales:
        raise ValueError("unknown time unit")
    with open(path,encoding="utf-8-sig",newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or column not in reader.fieldnames or reader.fieldnames.count(column)!=1:
            raise ValueError("missing or duplicate frame-time column")
        for i,row in enumerate(reader,2):
            try:
                v=float(row[column])*scales[unit]
                if not math.isfinite(v) or not MIN_FRAME_MS<=v<=1_000_000:
                    raise ValueError("invalid frame time")
                yield v
            except (TypeError,ValueError,OverflowError) as exc:
                raise ValueError(f"invalid frame time at row {i}") from exc

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version",action="version",version=VERSION)
    parser.add_argument("capture")
    parser.add_argument("--column",default="frame_ms")
    parser.add_argument("--baseline")
    parser.add_argument("--unit",choices=["ms","us","s"],default="ms")
    parser.add_argument("--budget-ms",type=float,action="append",dest="budgets")
    parser.add_argument("--max-mean-regression-pct",type=float)
    parser.add_argument("--max-p99-regression-pct",type=float)
    parser.add_argument("--max-fps-drop-pct",type=float)
    parser.add_argument("--max-low-fps-drop-pct",type=float)
    parser.add_argument("--max-over-budget-regression-pp",type=float,help="maximum increase in over-budget frame share in percentage points, for every budget")
    parser.add_argument("--output",type=Path,help="write a new JSON report; never overwrite")
    args=parser.parse_args(argv)
    try:
        gates={key:getattr(args,key) for key in ("max_mean_regression_pct","max_p99_regression_pct","max_fps_drop_pct","max_low_fps_drop_pct","max_over_budget_regression_pp") if getattr(args,key) is not None}
        if gates and not args.baseline:
            raise ValueError("regression gates require a baseline")
        budgets=args.budgets or DEFAULT_BUDGETS
        current=summarize(load_csv(args.capture,args.column,args.unit),budgets)
        if args.baseline:
            baseline=summarize(load_csv(args.baseline,args.column,args.unit),budgets)
            result=compare(current,baseline,gates)
        else:
            result={"version":VERSION,**current}
        report=json.dumps(result,indent=2,allow_nan=False)
        if args.output:
            with args.output.open("x",encoding="utf-8",newline="\n") as stream:
                stream.write(report+"\n")
        else:
            print(report)
        return 1 if result.get("passed") is False else 0
    except (ValueError,OSError,OverflowError, csv.Error) as exc:
        print(f"frameaudit: {exc}",file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
