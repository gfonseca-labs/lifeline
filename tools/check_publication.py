"""Check tracked files for personal paths, private links and unfinished notes."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

RULES = {
    "personal path": re.compile(r"/(?:Users|home)/\w|[A-Z]:\\Users\\\w|/private/var/folders/"),
    "private link": re.compile(r"(?:docs|drive)\.google\.com"),
    "unfinished note": re.compile(r"\b(?:TODO|FIXME)\b"),
}


def main() -> int:
    names = subprocess.check_output(["git", "ls-files", "-z"], text=True).split("\0")
    found = 0
    for name in filter(None, names):
        if Path(name) == Path("tools/check_publication.py"):
            continue
        text = Path(name).read_text(encoding="utf-8", errors="replace")
        for label, pattern in RULES.items():
            if pattern.search(text):
                print(f"{name}: {label}")
                found += 1
    print(f"{found} problem(s) found")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
