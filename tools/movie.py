"""Capture actual offset-case states at 10 fps. Run the local server first."""

from pathlib import Path
from shutil import which

from playwright.sync_api import sync_playwright

dest = Path("build/frames")
dest.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=which("chromium"), args=["--enable-unsafe-swiftshader"]
    )
    page = browser.new_page(viewport={"width": 1152, "height": 720})
    page.goto("http://127.0.0.1:8787")
    page.set_default_timeout(60000)
    page.locator("#scenario").select_option("offset")
    timeline = page.locator("#scrub")
    last = int(timeline.get_attribute("max"))
    for i, j in enumerate([*range(0, last, 10), last]):
        if j in (160, 560):
            page.locator("#view").select_option("tool")
        if j in (380, 780):
            page.locator("#view").select_option("cell")
        timeline.fill(str(j))
        timeline.evaluate("(el)=>el.blur()")
        page.screenshot(path=dest / f"{i:03}.png")
        if i % 10 == 0:
            print(i, flush=True)
    browser.close()
