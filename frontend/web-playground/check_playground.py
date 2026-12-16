"""Exercise the single-file playground in Chromium. See README.md."""

import os
from pathlib import Path

from playwright.sync_api import sync_playwright


URL = Path(__file__).with_name("index.html").resolve().as_uri()
EXAMPLES = {
    "circle": "Area: 78.53975",
    "hello": "🌟 Hello, neurodivergent world!",
    "math": "Product: 714",
    "loop": "All squares: [1, 4, 9, 16, 25]",
    "function": "factorial( 5 ) = 120",
}


def check(browser, width):
    page = browser.new_page(viewport={"width": width, "height": 840}, color_scheme="light")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(URL)
    editor = page.locator("#code-editor")
    output = page.locator("#output")
    assert page.locator(".keyword").count()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for name, expected in EXAMPLES.items():
        page.select_option("#example-select", name)
        page.click("#run")
        assert expected in output.inner_text(), output.inner_text()
    page.click("#theme")
    assert page.locator("#theme").inner_text() == "Light mode"
    page.click("#clear")
    assert page.locator("#status").inner_text() == "Ready"

    source = "π = 3\nprint('你好, 🌱 <b>', π + 2 × (3 - 1)²)"
    editor.fill(source)
    editor.press("Control+Enter")
    assert output.inner_text() == "你好, 🌱 <b> 11"
    assert not page.locator("#output b, #paint b").count()
    page.click("#share")
    fragment = page.locator("#link").input_value()
    assert fragment.startswith("#code=")
    page.goto(URL + fragment)
    page.wait_for_function("document.querySelector('#status').textContent === 'Ready'")
    assert editor.input_value() == source
    assert "11" not in output.inner_text()
    page.click("#run")
    assert output.inner_text().endswith("11")

    for code, message in [
        ("x = 1\nprint(y)", "Line 2"),
        ("print(5 ÷ 0)", "divisor"),
        ("print('oops'", "Expected"),
        ("a = []\na.append(a)", "one-dimensional"),
        ("function f(n) { return f(n) }\nprint(f(1))", "Call limit"),
        ("for i in [1,2,3,4,5,6] { for j in [" + "0," * 4200 + "0] {} }", "Step limit"),
        ("for i in [1,2,3,4] { print('" + "x" * 8100 + "') }", "Output limit"),
    ]:
        editor.fill(code)
        page.click("#run")
        assert message in output.inner_text(), output.inner_text()[:100]
    page.goto(URL + "#code=%ZZ")
    page.wait_for_function("document.querySelector('#notice').textContent.includes('Cannot open')")
    page.goto(URL + "#cHJpbnQoMSk=")
    page.wait_for_function("document.querySelector('textarea').value === 'print(1)'")
    assert not errors, errors
    page.close()
    print(f"{width}px passed")


if __name__ == "__main__":
    with sync_playwright() as pw:
        chromium = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        try:
            for viewport in (1280, 375):
                check(chromium, viewport)
        finally:
            chromium.close()
