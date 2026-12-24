"""Load a content set and refuse it unless every item is sourced, dated and translated.

A content set is a directory with ``guide.toml`` (facts shared by every language:
sources, phone numbers, evacuation centers, review dates) and one ``<lang>.toml``
per language listed in ``guide.toml`` (all words a reader sees).
"""

from __future__ import annotations

import datetime as dt
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

ITEM_KINDS = ("contacts", "first_aid", "shelters")
# Evacuation center names and addresses are proper names, the same in every language.
TEXT_KINDS = ("contacts", "first_aid")
PAGE_KEYS = (
    "title",
    "intro",
    "reviewed",
    "review_by",
    "stale_warning",
    "help_heading",
    "first_aid_heading",
    "shelters_heading",
    "shelter_notice",
    "accessible_yes",
    "accessible_no",
    "about_heading",
    "version",
    "source",
    "retrieved",
    "license",
    "needs_connection",
    "language_name",
    "send_text",
    "pages",
)
_ID = re.compile(r"^[a-z0-9][a-z0-9-]*$")
_DIAL = re.compile(r"^\+?[0-9]{3,15}$")


class ContentError(ValueError):
    """The content set is incomplete or inconsistent. ``problems`` lists every issue found."""

    def __init__(self, problems: list[str]):
        self.problems = problems
        super().__init__("\n".join(problems))


@dataclass(frozen=True)
class Content:
    guide: dict
    text: dict[str, dict]

    @property
    def languages(self) -> list[str]:
        return list(self.guide["guide"]["languages"])


def _read(path: Path, problems: list[str]) -> dict:
    try:
        with path.open("rb") as handle:
            return tomllib.load(handle)
    except FileNotFoundError:
        problems.append(f"{path.name}: file not found")
    except tomllib.TOMLDecodeError as error:
        problems.append(f"{path.name}: {error}")
    return {}


def _need(table: dict, key: str, kind: type, where: str, problems: list[str]) -> None:
    value = table.get(key)
    if value is None:
        problems.append(f"{where}: missing {key}")
    elif not isinstance(value, kind) or (kind is str and not value.strip()):
        problems.append(f"{where}: {key} must be a non-empty {kind.__name__}")


def _check_guide(guide: dict, problems: list[str]) -> set[str]:
    head = guide.get("guide", {})
    for key, kind in [
        ("place", str),
        ("version", str),
        ("reviewed", dt.date),
        ("review_by", dt.date),
    ]:
        _need(head, key, kind, "guide.toml [guide]", problems)
    langs = head.get("languages")
    if not isinstance(langs, list) or not langs or not all(isinstance(x, str) for x in langs):
        problems.append("guide.toml [guide]: languages must be a non-empty list of codes")
    reviewed, review_by = head.get("reviewed"), head.get("review_by")
    if isinstance(reviewed, dt.date) and isinstance(review_by, dt.date) and review_by <= reviewed:
        problems.append("guide.toml [guide]: review_by must be after reviewed")

    sources: set[str] = set()
    for i, src in enumerate(guide.get("sources", [])):
        where = f"guide.toml sources[{i}]"
        for key, kind in [
            ("id", str),
            ("title", str),
            ("url", str),
            ("license", str),
            ("retrieved", dt.date),
        ]:
            _need(src, key, kind, where, problems)
        url = src.get("url", "")
        if isinstance(url, str) and url and not url.startswith("https://"):
            problems.append(f"{where}: url must start with https://")
        if src.get("id") in sources:
            problems.append(f"{where}: duplicate id {src['id']}")
        sources.add(src.get("id"))
    if not sources:
        problems.append("guide.toml: at least one source is required")

    for kind in ITEM_KINDS:
        seen: set[str] = set()
        items = guide.get(kind, [])
        if not items:
            problems.append(f"guide.toml: no {kind}")
        for i, item in enumerate(items):
            where = f"guide.toml {kind}[{i}]"
            item_id = item.get("id")
            if not isinstance(item_id, str) or not _ID.match(item_id):
                problems.append(f"{where}: id must be lowercase letters, digits and hyphens")
            elif item_id in seen:
                problems.append(f"{where}: duplicate id {item_id}")
            seen.add(item_id)
            if item.get("source") not in sources:
                problems.append(f"{where}: source {item.get('source')!r} is not a listed source")
            _need(item, "reviewed", dt.date, where, problems)
            if kind == "contacts":
                _need(item, "number", str, where, problems)
                if not _DIAL.match(str(item.get("dial", ""))):
                    problems.append(
                        f"{where}: dial must be 3 to 15 digits, optionally starting with +"
                    )
                if "text" in item and not _DIAL.match(str(item["text"])):
                    problems.append(
                        f"{where}: text must be 3 to 15 digits, optionally starting with +"
                    )
            if kind == "first_aid" and "pages" in item:
                _need(item, "pages", str, where, problems)
            if kind == "first_aid" and ("also" in item or "also_pages" in item):
                # A second source the topic was checked against, cited with its own pages.
                if item.get("also") not in sources:
                    problems.append(f"{where}: also {item.get('also')!r} is not a listed source")
                _need(item, "also_pages", str, where, problems)
            if kind == "shelters":
                for key in ("name", "address", "postcode", "area"):
                    _need(item, key, str, where, problems)
                if not isinstance(item.get("accessible"), bool):
                    problems.append(f"{where}: accessible must be true or false")
    return sources


def _check_text(lang: str, text: dict, guide: dict, problems: list[str]) -> None:
    name = f"{lang}.toml"
    page = text.get("page", {})
    for key in PAGE_KEYS:
        _need(page, key, str, f"{name} [page]", problems)
    for kind in TEXT_KINDS:
        wanted = {item.get("id") for item in guide.get(kind, [])}
        given = set(text.get(kind, {}))
        for missing in sorted(wanted - given, key=str):
            problems.append(f"{name}: no text for {kind}.{missing}")
        for extra in sorted(given - wanted):
            problems.append(f"{name}: {kind}.{extra} has no matching item in guide.toml")
    for item_id, entry in text.get("contacts", {}).items():
        _need(entry, "label", str, f"{name} contacts.{item_id}", problems)
        if "note" in entry:
            _need(entry, "note", str, f"{name} contacts.{item_id}", problems)
    for item_id, entry in text.get("first_aid", {}).items():
        where = f"{name} first_aid.{item_id}"
        _need(entry, "title", str, where, problems)
        steps = entry.get("steps")
        if (
            not isinstance(steps, list)
            or not steps
            or not all(isinstance(s, str) and s.strip() for s in steps)
        ):
            problems.append(f"{where}: steps must be a non-empty list of text")


def _check_step_counts(text: dict, problems: list[str]) -> None:
    # Every language must give each first aid topic the same number of steps,
    # so a translation cannot drop or merge one.
    langs = list(text)
    if len(langs) < 2:
        return
    first = langs[0]
    for lang in langs[1:]:
        for item_id, entry in text[lang].get("first_aid", {}).items():
            other = text[first].get("first_aid", {}).get(item_id, {})
            a, b = other.get("steps"), entry.get("steps")
            if isinstance(a, list) and isinstance(b, list) and len(a) != len(b):
                problems.append(
                    f"{lang}.toml first_aid.{item_id}: {len(b)} steps, {first}.toml has {len(a)}"
                )


def load(directory: Path | str, only: list[str] | None = None) -> Content:
    """Read and validate a content set. Raises ContentError listing every problem.

    ``only`` restricts the set to some of its languages, for a preview while a
    translation is still missing. Those languages must still be complete.
    """
    directory = Path(directory)
    problems: list[str] = []
    guide = _read(directory / "guide.toml", problems)
    if not guide:
        raise ContentError(problems or ["guide.toml: empty"])
    if only:
        listed = guide.get("guide", {}).get("languages", [])
        unknown = [lang for lang in only if lang not in listed]
        if unknown:
            raise ContentError([f"guide.toml [guide]: languages has no {', '.join(unknown)}"])
        guide["guide"] = dict(guide["guide"], languages=[lang for lang in listed if lang in only])
    # Evacuation centers may live in their own file, generated from a dated snapshot.
    if (directory / "shelters.toml").exists():
        extra = _read(directory / "shelters.toml", problems)
        guide["shelters"] = list(guide.get("shelters", [])) + list(extra.get("shelters", []))
    _check_guide(guide, problems)
    text = {}
    for lang in guide.get("guide", {}).get("languages", []) or []:
        text[lang] = _read(directory / f"{lang}.toml", problems)
        _check_text(lang, text[lang], guide, problems)
    _check_step_counts(text, problems)
    if problems:
        raise ContentError(problems)
    return Content(guide=guide, text=text)
