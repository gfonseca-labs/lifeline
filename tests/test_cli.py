import hashlib

from lifeline.cli import main


def test_check_ok(example_dir, capsys):
    assert main(["check", str(example_dir)]) == 0
    assert "complete" in capsys.readouterr().out


def test_build_writes_file(example_dir, tmp_path, capsys):
    out = tmp_path / "site" / "guide.html"
    assert main(["build", str(example_dir), "--out", str(out)]) == 0
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    assert digest in capsys.readouterr().out


def test_bad_content_exits_2_without_writing(edit, tmp_path, capsys):
    content = edit("guide.toml", 'dial = "5550100"', 'dial = "call us"')
    out = tmp_path / "guide.html"
    assert main(["build", str(content), "--out", str(out)]) == 2
    assert not out.exists()
    assert "dial must be" in capsys.readouterr().err
