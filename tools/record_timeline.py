"""Record the actual HTML comparison against bundled synthetic CSV inputs."""
from pathlib import Path
import sys,subprocess,tempfile
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from frameaudit import load_csv
from report_html import make_report
def main():
    with tempfile.TemporaryDirectory() as td,sync_playwright() as p:
        d=Path(td);report=d/"report.html"
        report.write_text(make_report(load_csv(ROOT/"examples/candidate.csv","frame_ms"),load_csv(ROOT/"examples/baseline.csv","frame_ms"),16.667,120),encoding="utf-8")
        chrome=Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
        b=p.chromium.launch(executable_path=str(chrome) if chrome.exists() else None,headless=True)
        page=b.new_page(viewport={"width":1440,"height":1000})
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(report.as_uri())
        expect(page.locator("h1")).to_have_text("Capture comparison")
        assert page.locator("svg polyline").count()==2
        frames=0
        def hold(n):
            nonlocal frames
            page.wait_for_timeout(80)
            for _ in range(n):
                page.screenshot(path=str(d/f"{frames:04d}.png"),animations="disabled")
                frames+=1
        hold(12)
        page.screenshot(path=str(ROOT/"docs/timeline-report.png"))
        page.locator("summary").nth(0).click()
        expect(page.locator("details").nth(0)).to_have_attribute("open","")
        page.locator("details").nth(0).scroll_into_view_if_needed();hold(12)
        page.locator("summary").nth(0).click()
        page.locator("summary").nth(1).click()
        page.locator("details").nth(1).scroll_into_view_if_needed();hold(12)
        page.set_viewport_size({"width":390,"height":844})
        assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
        assert not errors,errors
        b.close()
        base=["ffmpeg","-hide_banner","-loglevel","error","-y","-framerate","8","-i",str(d/"%04d.png")]
        subprocess.run(base+["-vf","scale=1200:-2","-c:v","libx264","-crf","20","-pix_fmt","yuv420p","-movflags","+faststart",str(ROOT/"docs/timeline-demo.mp4")],check=True)
        subprocess.run(base+["-filter_complex","scale=960:-2,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer","-loop","0",str(ROOT/"docs/timeline-demo.gif")],check=True)
        print("Browser verification passed; recorded",frames,"frames.")
if __name__=="__main__":main()
