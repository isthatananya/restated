"""Run against a local Next.js production server with Playwright and Chrome."""
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page()
    page.set_default_timeout(60000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto("http://localhost:3510/c/JNJ")
    page.locator("summary").first.wait_for()
    assert page.locator("summary").count() == 14
    page.get_by_text("Show all revisions").click()
    assert page.locator("summary").count() == 58
    page.get_by_text("Show all revisions").click()
    assert "2024-02-16" in page.locator("summary").first.inner_text()
    assert "Kenvue" in page.locator("details[open]").first.inner_text()
    page.get_by_text("Largest first").click()
    page.get_by_text("Newest first").click()
    page.locator("summary").first.click()
    page.locator("summary").first.click()
    assert page.locator("details[open] table").is_visible()
    page.get_by_text("Time machine", exact=True).click()
    assert page.locator("[data-tip]").count()
    page.locator("select").last.select_option("2023-01-01|2022-01-03")
    page.get_by_text("$94,943,000,000", exact=True).wait_for()
    page.get_by_role("button", name="2024-02-16 10-K").click()
    page.get_by_text("$79,990,000,000", exact=True).wait_for()
    page.get_by_role("button", name="sales", exact=True).click()
    page.locator(".pair").get_by_text("2024-02-16", exact=False).first.wait_for()
    assert "79,990,000,000" in page.locator(".pair").inner_text()
    page.set_viewport_size({"width":390,"height":844})
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors, errors
    print("JNJ events, annual sales, slider and mobile width passed")
    browser.close()
