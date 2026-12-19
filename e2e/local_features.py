"""Run with APP_URL pointing at the local server with Delhi OSRM enabled."""

import os
from playwright.sync_api import sync_playwright, expect

base = os.getenv("APP_URL", "http://127.0.0.1:8085")
with sync_playwright() as p:
    browser = p.chromium.launch(args=["--enable-unsafe-swiftshader"])
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(base + "/control/?play=1")
    expect(page.locator(".audit")).to_have_text("✓ Plan audited", timeout=30000)
    expect(page.locator(".info")).to_contain_text("OSRM streets")
    expect(page.locator(".temp")).to_contain_text("Open-Meteo")
    expect(page.locator(".vehicle")).to_have_count(13, timeout=30000)
    page.wait_for_timeout(1900)
    moving = page.evaluate("""async()=>{for(let k=0;k<30;k++){
    const els=[...document.querySelectorAll('.vehicle')],before=els.map(e=>e.style.transform);
    await new Promise(r=>setTimeout(r,140));
    if(els.some((e,i)=>e.isConnected&&e.style.transform!==before[i]))return true;
    }return false}""")
    assert moving, "No marker moved along path"
    print("Map motion, live weather and audit passed", flush=True)
    page.get_by_label("Pause", exact=True).click()
    page.wait_for_timeout(600)
    page.screenshot(path="docs/local-streets.png")
    page.goto(base + "/report/")
    page.set_viewport_size({"width": 390, "height": 844})
    page.locator("textarea").fill(
        "Kashmere Gate ke paas ek buzurg aadmi hai, kambal nahi hai."
    )
    page.get_by_text("Extract fields", exact=True).click()
    expect(page.get_by_text("Local rules", exact=False)).to_be_visible()
    expect(page.locator("select").nth(0)).to_have_value("elderly")
    expect(page.locator("select").nth(1)).to_have_value("male")
    expect(page.get_by_role("switch", name="No blanket")).to_have_attribute(
        "aria-checked", "true"
    )
    page.screenshot(path="docs/local-report.png", full_page=True)
    page.get_by_text("Confirm simulated report").click()
    expect(page.locator(".audit")).to_have_text("✓ Plan audited", timeout=25000)
    assert not errors, errors
    print("Report extraction, editable fields and confirmed replan passed")
    browser.close()
