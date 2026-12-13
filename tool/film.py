"""Film a time-driven HTML page (window.setT(seconds)) into a vertical MP4.

Usage: python3 tool/film.py <page.html> <out.mp4> <duration_s> [--stills t1,t2,...]
The page is FILM_W x FILM_H (default 1080x1920); frames are JPEG q92 at 30 fps, encoded with libx264.
With --stills only the listed moments are written as PNG next to the output.
"""
import subprocess, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

page_path, out, dur = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), float(sys.argv[3])
stills = [float(x) for x in sys.argv[5].split(",")] if len(sys.argv) > 5 and sys.argv[4] == "--stills" else None
FPS = 30
import os
W=int(os.environ.get("FILM_W","1080")); H=int(os.environ.get("FILM_H","1920"))
out.parent.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
    pg.goto(page_path.as_uri()); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(300)
    if stills:
        for t in stills:
            pg.evaluate(f"setT({t})"); pg.screenshot(path=str(out.parent / f"still_{t:05.2f}.png"))
        b.close(); sys.exit(0)
    n = int(dur * FPS)
    for i in range(n):
        pg.evaluate(f"setT({i / FPS})")
        pg.screenshot(path=f"{tmp}/f{i:05d}.jpg", type="jpeg", quality=92)
    b.close()
    part = out.with_name(out.stem + ".part.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/f%05d.jpg",
                    "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", str(part)], check=True)
    part.rename(out)
print(out)
