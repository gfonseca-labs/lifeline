import pytest

from lifeline.content import ContentError, load


def problems_for(path):
    with pytest.raises(ContentError) as caught:
        load(path)
    return caught.value.problems


def test_example_loads(example_dir):
    content = load(example_dir)
    assert content.languages == ["en", "es"]
    assert len(content.guide["shelters"]) == 3


@pytest.mark.parametrize(
    ("name", "old", "new", "expected"),
    [
        (
            "guide.toml",
            'source = "s-ex1"\nreviewed = 2026-12-01\n\n[[contacts]]',
            "reviewed = 2026-12-01\n\n[[contacts]]",
            "source None is not a listed source",
        ),
        (
            "guide.toml",
            'source = "s-ex2"',
            'source = "s-missing"',
            "'s-missing' is not a listed source",
        ),
        ("guide.toml", "retrieved = 2026-12-01\n", "", "missing retrieved"),
        (
            "guide.toml",
            'text = "5550100"\nsource = "s-ex1"\nreviewed = 2026-12-01\n',
            'text = "5550100"\nsource = "s-ex1"\n',
            "missing reviewed",
        ),
        (
            "guide.toml",
            "review_by = 2027-06-01",
            "review_by = 2026-11-01",
            "review_by must be after reviewed",
        ),
        (
            "guide.toml",
            "reviewed = 2026-12-01\nreview_by",
            'reviewed = "soon"\nreview_by',
            "reviewed must be a non-empty date",
        ),
        ("guide.toml", 'id = "center-2"', 'id = "center-1"', "duplicate id center-1"),
        ("guide.toml", 'dial = "5550101"', 'dial = "555-0101"', "dial must be"),
        ("guide.toml", 'text = "5550100"', 'text = "text me"', "text must be"),
        ("guide.toml", 'pages = "1-2"', "pages = 12", "pages must be a non-empty str"),
        (
            "guide.toml",
            'also = "s-ex1"',
            'also = "s-nowhere"',
            "also 's-nowhere' is not a listed source",
        ),
        ("guide.toml", 'also_pages = "3"\n', "", "missing also_pages"),
        (
            "en.toml",
            'note = "Example note: text only if you cannot call."',
            'note = ""',
            "note must be a non-empty str",
        ),
        (
            "guide.toml",
            "accessible = false",
            'accessible = "no"',
            "accessible must be true or false",
        ),
        (
            "guide.toml",
            'url = "https://example.org/source-one"',
            'url = "http://example.org/source-one"',
            "url must start with https://",
        ),
        (
            "es.toml",
            '[first_aid.topic-b]\ntitle = "Tema de ejemplo B"',
            '[first_aid.topic-c]\ntitle = "Tema de ejemplo B"',
            "es.toml: no text for first_aid.topic-b",
        ),
        (
            "es.toml",
            '[first_aid.topic-b]\ntitle = "Tema de ejemplo B"',
            '[first_aid.topic-c]\ntitle = "Tema de ejemplo B"',
            "first_aid.topic-c has no matching item",
        ),
        (
            "en.toml",
            'steps = ["Example step one.", "Example step two."]',
            "steps = []",
            "steps must be a non-empty list",
        ),
        (
            "es.toml",
            'help_heading = "Pida ayuda ahora"\n',
            "",
            "es.toml [page]: missing help_heading",
        ),
    ],
)
def test_refuses_incomplete_content(edit, name, old, new, expected):
    problems = problems_for(edit(name, old, new))
    assert any(expected in p for p in problems), problems


def test_empty_text_is_refused(edit):
    problems = problems_for(edit("en.toml", 'help_heading = "Get help now"', 'help_heading = "  "'))
    assert any("help_heading must be a non-empty str" in p for p in problems)


def test_missing_language_file(edit):
    (edit.dir / "es.toml").unlink()
    assert "es.toml: file not found" in problems_for(edit.dir)


def test_every_problem_is_reported(edit):
    edit("guide.toml", 'dial = "5550101"', 'dial = "x"')
    problems = problems_for(edit("es.toml", 'help_heading = "Pida ayuda ahora"\n', ""))
    assert len(problems) == 2


def test_missing_directory(tmp_path):
    assert problems_for(tmp_path / "nowhere") == ["guide.toml: file not found"]
