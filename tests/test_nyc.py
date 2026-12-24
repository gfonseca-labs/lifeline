"""Checks on the New York City content set and its evacuation center snapshot."""

import importlib.util
import tomllib
from collections import Counter
from pathlib import Path

import pytest

from lifeline.content import ContentError, load

ROOT = Path(__file__).resolve().parents[1]
NYC = ROOT / "content" / "nyc"
SNAPSHOT = ROOT / "data" / "nycem" / "2026-12-02"


def _importer():
    spec = importlib.util.spec_from_file_location(
        "import_nycem", ROOT / "tools" / "import_nycem.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_full_set_is_complete():
    content = load(NYC)
    assert content.languages == ["en", "es"]


def test_spanish_matches_english_step_for_step():
    content = load(NYC)
    en, es = content.text["en"], content.text["es"]
    for kind in ("contacts", "first_aid"):
        assert set(en[kind]) == set(es[kind])
    for item_id, entry in en["first_aid"].items():
        assert len(es["first_aid"][item_id]["steps"]) == len(entry["steps"]), item_id


def test_a_dropped_step_is_refused(tmp_path):
    for name in ("guide.toml", "en.toml", "shelters.toml"):
        (tmp_path / name).write_bytes((NYC / name).read_bytes())
    es = (NYC / "es.toml").read_text(encoding="utf-8")
    es = es.replace('  "Ayúdela a acostarse.",\n', "", 1)
    (tmp_path / "es.toml").write_text(es, encoding="utf-8")
    with pytest.raises(ContentError) as caught:
        load(tmp_path)
    assert caught.value.problems == ["es.toml first_aid.stop-bleeding: 9 steps, en.toml has 10"]


def test_english_preview_is_complete():
    content = load(NYC, only=["en"])
    assert content.languages == ["en"]
    assert len(content.guide["shelters"]) == 60


def test_unknown_preview_language_is_refused():
    with pytest.raises(ContentError, match="languages has no fr"):
        load(NYC, only=["fr"])


def test_shelters_file_is_generated_from_the_snapshot():
    assert (NYC / "shelters.toml").read_text(encoding="utf-8") == _importer().convert(SNAPSHOT)


def test_snapshot_counts():
    shelters = tomllib.loads((NYC / "shelters.toml").read_text(encoding="utf-8"))["shelters"]
    assert len(shelters) == 60
    assert Counter(s["area"] for s in shelters) == {
        "Brooklyn": 18,
        "Queens": 15,
        "Bronx": 12,
        "Manhattan": 10,
        "Staten Island": 5,
    }
    assert all(len(s["postcode"]) == 5 and s["postcode"].isdigit() for s in shelters)


def test_snapshot_hash_is_checked(tmp_path):
    bad = tmp_path / "snapshot"
    bad.mkdir()
    (bad / "manifest.toml").write_bytes((SNAPSHOT / "manifest.toml").read_bytes())
    (bad / "rows.json").write_bytes((SNAPSHOT / "rows.json").read_bytes() + b" ")
    with pytest.raises(SystemExit, match="does not match"):
        _importer().convert(bad)


def test_contact_numbers_match_the_sources_checked_on_2026_12_02():
    guide = tomllib.loads((NYC / "guide.toml").read_text(encoding="utf-8"))
    numbers = {c["id"]: (c["dial"], c.get("text")) for c in guide["contacts"]}
    assert numbers == {
        "e911": ("911", "911"),
        "lifeline988": ("988", "988"),
        "poison": ("18002221222", None),
        "nyc311": ("311", "311692"),
        "nyc311-outside": ("2126399675", None),
    }


def test_full_file_is_within_the_size_budget():
    from lifeline.render import render

    assert len(render(load(NYC))) <= 500 * 1024
