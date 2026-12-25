"""With the server running, exercise the bundled client in Chromium."""

import json
from pathlib import Path
from shutil import which

from playwright.sync_api import expect, sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path=which("chromium"), args=["--enable-unsafe-swiftshader"]
    )
    page = b.new_page(viewport={"width": 1400, "height": 870})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(60000)
    page.goto("http://127.0.0.1:8787")

    def el(name):
        return page.locator("#" + name)

    expect(el("phase")).to_have_text("Ready", timeout=60000)
    expect(page.locator("#scenario option")).to_have_count(7, timeout=60000)
    expect(el("fail")).to_be_hidden()

    def seek(value):
        el("scrub").fill(str(value))
        el("scrub").evaluate("(el)=>el.blur()")

    def shot(name):
        page.screenshot(path=str(Path("docs") / name))

    shot("workcell.png")
    el("scenario").select_option("offset")
    seek(738)
    expect(el("attempt")).to_have_text("Attempt 02")
    el("view").select_option("tool")
    shot("verification.png")
    el("view").select_option("cell")
    el("scenario").select_option("partial")
    el("speed").select_option("2")
    el("run").click()
    expect(el("phase")).to_have_text("Hold", timeout=40000)
    assert el("elec").inner_text() == "Closed"
    shot("false-lock.png")
    for tab in ["joints", "events", "signals"]:
        page.locator('[data-tab="' + tab + '"]').click()
    assert page.locator(".joint").count() == 31
    el("results").click()
    assert page.locator("table tr").count() == 8
    el("close").click()
    el("download").click()
    for kind in ["json", "csv"]:
        with page.expect_download() as result:
            el(kind).click()
        text = result.value.path().read_text()
        if kind == "json":
            assert json.loads(text)["decision"] == "hold"
        else:
            assert (
                "RArm_y_rad" in text
                and len(text.splitlines()) == int(el("scrub").get_attribute("max")) + 2
            )
    el("close").click()
    el("tune").click()
    el("newSeed").fill("217")
    el("gen").click()
    expect(el("seed")).to_contain_text("217", timeout=20000)
    el("reset").click()
    page.set_viewport_size({"width": 360, "height": 770})
    assert page.evaluate("document.body.scrollWidth") <= 360
    expect(el("run")).to_be_visible()
    assert not errors, errors
    b.close()
    print("UI, camera, controls, data, local solver and mobile layout passed.")
