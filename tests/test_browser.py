"""Open built files from disk in three browser engines.

Run with ``pytest -m browser`` after ``playwright install chromium firefox webkit``.
Pages: the bilingual synthetic example and the bilingual New York City set.
"""

import datetime as dt
from pathlib import Path

import pytest

from lifeline.content import load
from lifeline.render import render

sync_api = pytest.importorskip("playwright.sync_api")

pytestmark = pytest.mark.browser
ROOT = Path(__file__).resolve().parents[1]
ENGINES = ["chromium", "firefox", "webkit"]
PAGES = {
    "example": (ROOT / "examples" / "synthetic", None, "Example step three."),
    "nyc": (ROOT / "content" / "nyc", None, "Press firmly and steadily"),
}
# axe-core rule tags for WCAG 2.0, 2.1 and 2.2 at levels A and AA.
WCAG_AA = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]


@pytest.fixture(scope="module", params=sorted(PAGES))
def built(request, tmp_path_factory):
    directory, only, phrase = PAGES[request.param]
    content = load(directory, only=only)
    path = tmp_path_factory.mktemp(request.param) / "guide.html"
    path.write_bytes(render(content))
    return {"url": path.as_uri(), "languages": content.languages, "phrase": phrase}


@pytest.fixture(scope="module")
def playwright():
    with sync_api.sync_playwright() as p:
        yield p


@pytest.fixture(scope="module", params=ENGINES)
def browser(request, playwright):
    engine = getattr(playwright, request.param).launch()
    yield engine
    engine.close()


def open_page(browser, url, **context_options):
    context = browser.new_context(**context_options)
    page = context.new_page()
    requests, errors = [], []
    page.on("request", lambda r: requests.append(r.url))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    return context, page, requests, errors


def test_no_network_requests_and_no_policy_errors(browser, built):
    url = built["url"]
    context, page, requests, errors = open_page(browser, url)
    page.goto(url)
    for button in page.locator("#language button").all():
        button.press("Enter")
    # An outside resource shows up in one of two ways: Chromium reports the request,
    # Firefox and WebKit block it under the policy first and log a console error.
    # Firefox does not report the file:// navigation itself, so it is filtered out.
    assert [u for u in requests if u != url] == []
    assert errors == []
    context.close()


def test_guidance_readable_without_javascript(browser, built):
    context, page, _, _ = open_page(browser, built["url"], java_script_enabled=False)
    page.goto(built["url"])
    for lang in built["languages"]:
        assert page.locator(f"#guide-{lang}").is_visible()
    assert page.get_by_text(built["phrase"]).first.is_visible()
    assert page.locator("#language button").count() == 0
    context.close()


@pytest.mark.parametrize(
    ("today", "stale"),
    [
        (dt.datetime(2026, 12, 2, 12), False),
        (dt.datetime(2027, 6, 1, 12), False),
        (dt.datetime(2027, 6, 2, 12), True),
    ],
)
def test_review_by_warning(browser, built, today, stale):
    context, page, _, _ = open_page(browser, built["url"])
    page.clock.set_fixed_time(today)
    page.goto(built["url"])
    assert page.locator("#stale").is_visible() is stale
    context.close()


def test_language_follows_browser_then_switches(browser, built):
    if len(built["languages"]) < 2:
        pytest.skip("single-language preview")
    context, page, _, _ = open_page(browser, built["url"], locale="es-ES")
    page.goto(built["url"])
    assert page.locator("#guide-es").is_visible()
    assert not page.locator("#guide-en").is_visible()
    assert page.evaluate("document.documentElement.lang") == "es"
    # Use the keyboard. Mouse clicks miss buttons in some macOS WebKit test builds.
    page.get_by_role("button", name="English").press("Enter")
    assert page.locator("#guide-en").is_visible()
    assert not page.locator("#guide-es").is_visible()
    assert page.get_by_role("button", name="English").get_attribute("aria-pressed") == "true"
    context.close()


def test_no_horizontal_scroll_at_320px(browser, built):
    context, page, _, _ = open_page(browser, built["url"], viewport={"width": 320, "height": 640})
    page.goto(built["url"])
    overflow = page.evaluate(
        "document.documentElement.scrollWidth - document.documentElement.clientWidth"
    )
    assert overflow <= 0
    context.close()


@pytest.mark.parametrize("lang", ["en", "es"])
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_no_wcag_a_or_aa_violations(browser, built, scheme, lang):
    if lang not in built["languages"]:
        pytest.skip(f"no {lang} text in this page")
    axe_module = pytest.importorskip("axe_playwright_python.sync_playwright")
    # axe runs its own script in the page, so this context allows it past the page's policy.
    # The browser language picks which text is shown; axe checks only what is visible.
    context, page, _, _ = open_page(
        browser,
        built["url"],
        bypass_csp=True,
        color_scheme=scheme,
        locale={"en": "en-US", "es": "es-ES"}[lang],
    )
    page.goto(built["url"])
    assert page.locator(f"#guide-{lang}").is_visible()
    results = axe_module.Axe().run(page, options={"runOnly": {"type": "tag", "values": WCAG_AA}})
    assert results.violations_count == 0, results.generate_report()
    context.close()
