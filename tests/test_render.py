import hashlib
import re
from html.parser import HTMLParser
from pathlib import Path

import pytest

from lifeline.content import load
from lifeline.render import _asset, _csp_hash, render

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "synthetic"
EXPECTED = EXAMPLE / "expected.sha256"


class Collector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


@pytest.fixture(scope="module")
def page():
    return render(load(EXAMPLE))


@pytest.fixture(scope="module")
def tags(page):
    collector = Collector()
    collector.feed(page.decode("utf-8"))
    return collector.tags


def test_build_is_deterministic(example_dir):
    assert render(load(example_dir)) == render(load(example_dir))


def test_build_matches_recorded_hash(page):
    recorded = EXPECTED.read_text(encoding="ascii").split()[0]
    assert hashlib.sha256(page).hexdigest() == recorded


def test_lf_line_endings_and_no_build_paths(page):
    assert b"\r" not in page
    assert b"/Users/" not in page and b"/home/" not in page


def test_no_resource_is_loaded_from_anywhere(tags):
    for tag, attrs in tags:
        assert "src" not in attrs, tag
        assert tag not in {"link", "iframe", "object", "embed", "img", "base", "form"}, tag
        assert "style" not in attrs, tag


def test_only_phone_and_https_links(tags):
    hrefs = [attrs["href"] for tag, attrs in tags if tag == "a"]
    assert hrefs
    assert all(h.startswith(("tel:", "sms:", "https://")) for h in hrefs), hrefs


def test_text_links_match_contacts(example_dir, tags):
    content = load(example_dir)
    texts = sorted(f"sms:{c['text']}" for c in content.guide["contacts"] if "text" in c)
    assert texts
    found = sorted(a["href"] for t, a in tags if t == "a" and a["href"].startswith("sms:"))
    assert found == sorted(texts * len(content.languages))


def test_css_has_no_external_references():
    css = _asset("page.css")
    assert "@import" not in css and "url(" not in css


def test_csp_hashes_match_inline_code(page, tags):
    csp = next(a["content"] for t, a in tags if t == "meta" and a.get("http-equiv"))
    text = page.decode("utf-8")
    style = re.search(r"<style>(.*?)</style>", text, re.S).group(1)
    script = re.search(r"<script>(.*?)</script>", text, re.S).group(1)
    assert "default-src 'none'" in csp
    assert f"style-src {_csp_hash(style)}" in csp
    assert f"script-src {_csp_hash(script)}" in csp


def test_phone_links_match_contacts(example_dir, tags):
    content = load(example_dir)
    dials = sorted(f"tel:{c['dial']}" for c in content.guide["contacts"])
    found = sorted(a["href"] for t, a in tags if t == "a" and a["href"].startswith("tel:"))
    assert found == sorted(dials * len(content.languages))


def test_each_shelter_appears_once_per_language(example_dir, tags):
    content = load(example_dir)
    ids = [a["data-shelter"] for t, a in tags if "data-shelter" in a]
    for shelter in content.guide["shelters"]:
        assert ids.count(shelter["id"]) == len(content.languages)


def test_languages_have_the_same_structure(page):
    text = page.decode("utf-8")
    articles = re.findall(r"<article lang=\"(\w+)\".*?</article>", text, re.S)
    assert articles == ["en", "es"]
    bodies = re.findall(r"<article .*?</article>", text, re.S)
    shape = [re.findall(r"<(h[1-3]|li|ol|ul|section)\b", body) for body in bodies]
    assert shape[0] == shape[1]


def test_guidance_is_visible_without_script(page):
    text = page.decode("utf-8")
    assert "<article" in text and "<article hidden" not in text
    assert "Example step three." in text and "Paso de ejemplo tres." in text


def test_second_source_is_cited(page):
    text = page.decode("utf-8")
    assert "Example Source Two (fictional); Example Source One (fictional), pages 3" in text


def test_size_budget(page):
    assert len(page) <= 500 * 1024
