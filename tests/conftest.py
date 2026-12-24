import shutil
from pathlib import Path

import pytest

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "synthetic"


@pytest.fixture
def example_dir():
    return EXAMPLE


@pytest.fixture
def edit(tmp_path):
    """Copy the example to a temp dir and apply text replacements to one file."""
    target = tmp_path / "content"
    shutil.copytree(EXAMPLE, target)

    def _edit(name, old, new, count=1):
        path = target / name
        text = path.read_text(encoding="utf-8")
        assert old in text, f"{old!r} not found in {name}"
        path.write_text(text.replace(old, new, count), encoding="utf-8")
        return target

    _edit.dir = target
    return _edit
