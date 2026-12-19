"""Run with python e2e/smoke.py against a running local server."""

import os
from playwright.sync_api import sync_playwright, expect

base = os.getenv("APP_URL", "http://127.0.0.1:8080")
with sync_playwright() as p:
    browser = p.chromium.launch(args=["--enable-unsafe-swiftshader"])
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(base)
    page.evaluate("document.fonts.ready")
    page.screenshot(path="docs/landing.png", full_page=True)
    page.get_by_text("Watch a simulated night").click()
    page.get_by_label("Pause", exact=True).wait_for()
    page.wait_for_timeout(2500)
    page.get_by_label("Pause", exact=True).click()
    page.wait_for_timeout(1000)
    print(page.locator("body").inner_text()[:250], errors, flush=True)
    expect(page.locator(".vehicle")).to_have_count(13, timeout=30000)
    assert page.locator(".maplibregl-map").bounding_box()["height"] > 500
    page.wait_for_timeout(1500)
    page.screenshot(path="docs/control.png")
    expect(page.get_by_text("Call 102 / 112 now").first).to_be_visible()
    expect(page.locator(".vehicle")).to_have_count(13)
    page.get_by_text("Full night", exact=True).click()
    expect(page.get_by_text("Benchmark", exact=False).first).to_be_visible()
    page.locator(".queue article:not(.urgent) button").first.click()
    page.get_by_text("Manage shelter").first.click()
    page.set_viewport_size({"width": 390, "height": 844})
    page.get_by_text("Mark full", exact=True).click()
    expect(page.locator(".big")).to_have_text("0")
    page.goto(base + "/van/?id=V01")
    page.get_by_text("Van crew", exact=True).wait_for()
    page.goto(base + "/report/")
    page.locator("textarea").fill("Kashmere Gate ISBT test")
    page.get_by_text("Extract fields with Bedrock").click()
    expect(page.get_by_text("AI unavailable", exact=False)).to_be_visible()
    page.get_by_text("Unresponsive", exact=False).click()
    page.get_by_text("Confirm simulated report").click()
    expect(
        page.locator(".queue").get_by_text("Kashmere Gate ISBT test", exact=True)
    ).to_be_visible()
    page.goto(base)
    page.screenshot(path="docs/mobile.png", full_page=True)
    assert not errors, errors
    browser.close()
    print("Browser smoke passed")
