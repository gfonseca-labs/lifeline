"""Render a validated content set as one self-contained HTML file.

The output depends only on the content set and this package: no clock, no
environment, no network. Inline style and script are allowed by hash in a
Content Security Policy, so the browser itself refuses any other resource.
"""

from __future__ import annotations

import base64
import hashlib
from html import escape
from importlib.resources import files

from .content import Content

_ASSETS = files("lifeline")


def _asset(name: str) -> str:
    return _ASSETS.joinpath(name).read_text(encoding="utf-8")


def _csp_hash(code: str) -> str:
    digest = hashlib.sha256(code.encode("utf-8")).digest()
    return "'sha256-" + base64.b64encode(digest).decode("ascii") + "'"


def content_security_policy(css: str, js: str) -> str:
    return (
        f"default-src 'none'; style-src {_csp_hash(css)}; script-src {_csp_hash(js)}; "
        "base-uri 'none'; form-action 'none'"
    )


def _sources_by_id(content: Content) -> dict[str, dict]:
    return {src["id"]: src for src in content.guide["sources"]}


def _section(slug: str, lang: str, heading: str) -> str:
    anchor = f"{slug}-{escape(lang)}"
    return f'<section aria-labelledby="{anchor}"><h2 id="{anchor}">{escape(heading)}</h2>'


def _article(content: Content, lang: str) -> str:
    g = content.guide
    head = g["guide"]
    page = content.text[lang]["page"]
    t = content.text[lang]
    sources = _sources_by_id(content)
    e = escape
    name = e(page["language_name"])
    out = [f'<article lang="{e(lang)}" id="guide-{e(lang)}" data-language-name="{name}">']
    out.append(f"<h1>{e(page['title'])}</h1>")
    if page.get("notice"):
        out.append(f'<p class="notice"><strong>{e(page["notice"])}</strong></p>')
    out.append(f"<p>{e(page['intro'])}</p>")
    out.append(
        f'<p class="dates">{e(page["reviewed"])} <time>{head["reviewed"].isoformat()}</time>. '
        f"{e(page['review_by'])} <time>{head['review_by'].isoformat()}</time>.</p>"
    )

    out.append(_section("help", lang, page["help_heading"]) + '<ul class="contacts">')
    for item in g["contacts"]:
        words = t["contacts"][item["id"]]
        line = (
            f'<li><a href="tel:{e(item["dial"])}">{e(item["number"])}</a> <span>{e(words["label"])}'
        )
        if "text" in item:
            line += f' (<a href="sms:{e(item["text"])}">{e(page["send_text"])}</a>)'
        line += "</span>"
        if "note" in words:
            line += f'<br><span class="note">{e(words["note"])}</span>'
        out.append(line + "</li>")
    out.append("</ul></section>")

    out.append(_section("aid", lang, page["first_aid_heading"]))
    for item in g["first_aid"]:
        entry = t["first_aid"][item["id"]]
        out.append(f'<h3 id="{e(item["id"])}-{lang}">{e(entry["title"])}</h3><ol>')
        out.extend(f"<li>{e(step)}</li>" for step in entry["steps"])
        cite = e(sources[item["source"]]["title"])
        if "pages" in item:
            cite += f", {e(page['pages'])} {e(item['pages'])}"
        if "also" in item:
            cite += (
                f"; {e(sources[item['also']]['title'])}, {e(page['pages'])} {e(item['also_pages'])}"
            )
        out.append(f'</ol><p class="source">{e(page["source"])}: {cite}</p>')
    out.append("</section>")

    out.append(_section("shelters", lang, page["shelters_heading"]))
    out.append(f'<p class="notice">{e(page["shelter_notice"])}</p>')
    areas: dict[str, list[dict]] = {}
    for item in g["shelters"]:
        areas.setdefault(item["area"], []).append(item)
    for area in sorted(areas):
        out.append(f'<h3>{e(area)}</h3><ul class="shelters">')
        for item in sorted(areas[area], key=lambda s: (s["name"], s["id"])):
            access = page["accessible_yes"] if item["accessible"] else page["accessible_no"]
            out.append(
                f'<li data-shelter="{e(item["id"])}"><strong>{e(item["name"])}</strong><br>'
                f"{e(item['address'])}, {e(item['postcode'])}<br>{e(access)}</li>"
            )
        out.append("</ul>")
    out.append("</section>")

    out.append(_section("about", lang, page["about_heading"]))
    out.append(f"<p>{e(page['version'])}: {e(head['version'])}</p><ul>")
    for src in g["sources"]:
        out.append(
            f'<li><a href="{e(src["url"])}">{e(src["title"])}</a> ({e(page["needs_connection"])}). '
            f"{e(page['license'])}: {e(src['license'])}. "
            f"{e(page['retrieved'])}: <time>{src['retrieved'].isoformat()}</time>.</li>"
        )
    out.append("</ul></section></article>")
    return "".join(out)


def render(content: Content) -> bytes:
    """Return the page as UTF-8 bytes with LF line endings."""
    css = _asset("page.css")
    js = _asset("page.js")
    head = content.guide["guide"]
    first = content.languages[0]
    title = escape(content.text[first]["page"]["title"])
    stale = "".join(
        f'<p lang="{escape(lang)}">{escape(content.text[lang]["page"]["stale_warning"])}</p>'
        for lang in content.languages
    )
    articles = "\n".join(_article(content, lang) for lang in content.languages)
    csp = content_security_policy(css, js)
    html = (
        "<!doctype html>\n"
        f'<html lang="{escape(first)}">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f'<meta http-equiv="Content-Security-Policy" content="{csp}">\n'
        f"<title>{title}</title>\n<style>{css}</style>\n</head>\n"
        f'<body data-review-by="{head["review_by"].isoformat()}">\n'
        f'<div id="stale" class="stale" role="alert" hidden>{stale}</div>\n'
        '<nav id="language" aria-label="Language"></nav>\n'
        f"<main>\n{articles}\n</main>\n"
        f"<script>{js}</script>\n</body>\n</html>\n"
    )
    return html.encode("utf-8")
