# /// script
# requires-python = ">=3.14"
# dependencies = ["pillow", "playwright"]
# ///
"""The captures of Swagger for the article, in light and dark mode.

Start the API, and in another terminal run: uv run communication/screens.py

It uses the Chrome of the computer.
"""

import io
from pathlib import Path

from PIL import Image
from playwright.sync_api import Page, sync_playwright

DOCS = "http://127.0.0.1:8000/docs"
OUTPUT = Path(__file__).parent / "img" / "screens"
# One field with a validator, one with a range, and one with a list of values
OPEN_FIELDS = ("season", "hr", "weekday")


def open_the_request(page: Page) -> None:
    """Expand BikeSharingRequest, and leave the other models out of the picture."""
    models = page.locator("section.models article[data-json-schema-level='0']")
    request = models.filter(has_text="BikeSharingRequest").first
    request.locator("button.json-schema-2020-12-accordion").first.click()
    for name in OPEN_FIELDS:
        field = request.locator("li.json-schema-2020-12-property").filter(
            has=page.get_by_text(name, exact=True)
        )
        field.locator("button.json-schema-2020-12-expand-deep-button").first.click()
    page.evaluate(
        """() => document.querySelectorAll("section.models > div > *").forEach(model => {
          if (!model.textContent.includes("BikeSharingRequest")) model.style.display = "none"
        })"""
    )


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        for mode in ("light", "dark"):
            page = browser.new_page(viewport={"width": 900, "height": 900}, device_scale_factor=2)
            page.goto(DOCS, wait_until="networkidle")
            if mode == "dark":
                # Swagger has a dark mode, and FastAPI doesn't show its button
                page.evaluate("document.documentElement.classList.add('dark-mode')")
            open_the_request(page)
            page.wait_for_timeout(500)  # The arrows turn when a field opens
            picture = page.screenshot(full_page=True)
            # The page has few colors. With a palette, the file has a third of the size
            image = Image.open(io.BytesIO(picture)).convert("RGB").quantize(128)
            image.save(OUTPUT / f"swagger_schema-{mode}.png", optimize=True)
        browser.close()


if __name__ == "__main__":
    main()
