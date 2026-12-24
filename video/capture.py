"""Real screenshots of the running app, using throwaway keys on a test server."""

from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).parent / "build"


def sign_in(page, key):
    page.goto("http://localhost:8123")
    page.fill("#key", key)
    page.click("#login button")
    page.wait_for_selector("#app:not([hidden])")


with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge")
    page = browser.new_page(
        viewport={"width": 1000, "height": 900},
        device_scale_factor=2,
        color_scheme="light",
        bypass_csp=True,
    )
    sign_in(page, "demo-engineer")
    page.select_option("#equipment", "CH6")
    page.fill("#problem", "Low condenser water flow")
    page.fill("#action", "Check the pump and strainer")
    page.click("#draft-form button")
    page.wait_for_selector("#drafts li")
    page.click("#drafts button:has-text('Approve')")
    page.wait_for_function(
        "document.querySelector('#decision-message').textContent.includes('403')"
    )
    waiting = page.locator("section", has=page.locator("#drafts"))
    waiting.screenshot(path=OUT / "refused.png")
    print("refused:", page.inner_text("#decision-message"))
    page.fill("#question", "How many work orders does Pump 1 have?")
    page.click("#ask-button")
    try:
        page.wait_for_function("!document.querySelector('#ask-button').disabled", timeout=150_000)
        page.locator("section", has=page.locator("#ask-form")).screenshot(path=OUT / "answer.png")
        print(
            "answer:",
            page.inner_text("#answer") if page.is_visible("#result") else "none",
            "|",
            page.inner_text("#ask-status"),
        )
    except Exception as error:
        print("no answer:", type(error).__name__)
    page.evaluate("sessionStorage.clear()")
    sign_in(page, "demo-approver")
    page.click("#drafts button:has-text('Approve')")
    page.wait_for_function(
        "document.querySelector('#decision-message').textContent.includes('saved')"
    )
    waiting.screenshot(path=OUT / "approved.png")
    print("approved:", page.inner_text("#decision-message"))
    browser.close()
