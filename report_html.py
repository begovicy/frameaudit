"""Generate a self-contained, script-free timeline comparison."""
import argparse
from pathlib import Path
import sys
from frameaudit import load_csv,summarize,timeline,compare,_capture

def make_report(candidate,baseline,budget=1000/60,bins=120):
    candidate=_capture(candidate);baseline=_capture(baseline)
    current=timeline(candidate,budget,bins)
    prior=timeline(baseline,budget,bins)
    c=summarize(candidate,[budget]);b=summarize(baseline,[budget])
    r=compare(c,b)
    high=max(budget,max(x["peak_ms"] for x in current+prior))
    def plot(rows,n,color):
        pts=[]
        for row in rows:
            x=70+820*(row["first_frame"]+row["last_frame"]-1)/(2*n)
            y=278-230*row["peak_ms"]/high
            pts.append(f"{x:.3f},{y:.3f}")
        dots=''.join(f'<circle cx="{x.split(",")[0]}" cy="{x.split(",")[1]}" r="2.7" fill="{color}"/>' for x in pts)
        return f'<polyline fill="none" stroke="{color}" stroke-width="2" points="{" ".join(pts)}"/>'+dots
    def table(rows,title):
        records=''.join(f'<tr><td>{x["first_frame"]}–{x["last_frame"]}</td><td>{x["start_ms"]:.2f}</td><td>{x["mean_ms"]:.3f}</td><td>{x["peak_ms"]:.3f}</td><td>{x["over_count"]}</td></tr>' for x in rows)
        return f'<details><summary>{title} · {len(rows)} bins</summary><div class="scroll"><table><thead><tr><th>Frames</th><th>Start (ms)</th><th>Mean (ms)</th><th>Peak (ms)</th><th>Over budget</th></tr></thead><tbody>{records}</tbody></table></div></details>'
    markers=''.join(f'<line x1="70" y1="{278-i*57.5}" x2="890" y2="{278-i*57.5}" stroke="#30434e"/><text x="62" y="{282-i*57.5}" text-anchor="end">{high*(i/4):.1f}</text>' for i in range(5))
    y=278-230*(budget/high)
    delta=r["budget_delta"][0]["over_fraction_delta_pp"]
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"><title>Frameaudit timeline</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#101c25;color:#e8f3f4;font:16px system-ui,sans-serif}}main{{max-width:1120px;margin:auto;padding:30px 22px}}header{{border-bottom:1px solid #39505b;padding-bottom:22px}}small,p{{color:#abc1c8}}h1{{font-size:clamp(30px,5vw,46px);margin:8px 0}}.metrics{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:24px 0}}.metric,section,details{{background:#172b36;border:1px solid #38535e;border-radius:12px;padding:18px}}.metric strong{{display:block;font-size:26px;margin-top:8px}}svg{{width:100%;height:auto}}svg text{{font-size:12px;fill:#abc1c8}}.legend{{display:flex;flex-wrap:wrap;gap:20px;font-size:14px}}.baseline{{color:#adc1d1}}.candidate{{color:#f0b56e}}.budget{{color:#62cbb1}}details{{margin:12px 0}}summary{{cursor:pointer;min-height:28px}}summary:focus-visible{{outline:2px solid #62cbb1}}.scroll{{overflow:auto}}table{{border-collapse:collapse;width:100%;text-align:right;font-variant-numeric:tabular-nums}}th,td{{padding:10px;border-bottom:1px solid #38535e;white-space:nowrap}}@media(max-width:420px){{main{{padding:18px 12px}}section{{padding:10px}}}}
</style></head><body><main><header><small>BEGOVIC / FRAME PACING LAB</small><h1>Capture comparison</h1><p>Peak frame time by normalized capture position. Each point represents one contiguous frame bin.</p></header><div class="metrics"><div class="metric"><small>Baseline frames</small><strong>{b["frames"]:,}</strong></div><div class="metric"><small>Candidate frames</small><strong>{c["frames"]:,}</strong></div><div class="metric"><small>Candidate p99</small><strong>{c["p99_ms"]:.2f} ms</strong></div><div class="metric"><small>Over-budget change</small><strong>{delta:+.2f} pp</strong></div></div><section><h2>Frame-time peaks</h2><div class="legend"><span class="baseline">Baseline</span><span class="candidate">Candidate</span><span class="budget">Budget: {budget:.3f} ms</span></div><svg viewBox="0 0 920 320" role="img" aria-label="Baseline and candidate maximum frame times per bin, with budget threshold">{markers}<line x1="70" y1="{y:.3f}" x2="890" y2="{y:.3f}" stroke="#62cbb1" stroke-dasharray="6 5"/>{plot(prior,b["frames"],"#adc1d1")}{plot(current,c["frames"],"#f0b56e")}<text x="70" y="305">0%</text><text x="480" y="305" text-anchor="middle">Frame index (%)</text><text x="890" y="305" text-anchor="end">100%</text></svg><p>Captures are not aligned by time or workload. Review identical workloads before interpreting differences.</p></section>{table(prior,"Baseline detail")}{table(current,"Candidate detail")}<p>Local computed report · no external resources · no independent performance validation.</p></main></body></html>'''

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture",type=Path);p.add_argument("--baseline",required=True,type=Path)
    p.add_argument("--budget-ms",type=float,default=1000/60);p.add_argument("--bins",type=int,default=120)
    p.add_argument("--column",default="frame_ms");p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    try:
        c=_capture(load_csv(a.capture,a.column));b=_capture(load_csv(a.baseline,a.column))
        html=make_report(c,b,a.budget_ms,a.bins)
        with a.output.open("x",encoding="utf-8") as f:f.write(html)
        return 0
    except (ValueError,OSError,OverflowError) as e:
        print("frameaudit report:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
