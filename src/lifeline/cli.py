"""Command line: ``lifeline check DIR`` and ``lifeline build DIR --out FILE``."""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

from . import __version__
from .content import ContentError, load
from .render import render


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="lifeline", description=__doc__)
    parser.add_argument("--version", action="version", version=f"lifeline {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="validate a content set")
    build = commands.add_parser("build", help="validate a content set and write the HTML file")
    for command in (check, build):
        command.add_argument("content", type=Path)
        command.add_argument(
            "--only",
            action="append",
            metavar="LANG",
            help="use only this language (repeatable), for a preview before a translation is done",
        )
    build.add_argument("--out", type=Path, required=True, help="output .html file")
    args = parser.parse_args(argv)

    try:
        content = load(args.content, only=args.only)
    except ContentError as error:
        print(f"lifeline: {len(error.problems)} problem(s) in {args.content}:", file=sys.stderr)
        for problem in error.problems:
            print(f"  {problem}", file=sys.stderr)
        return 2

    if args.command == "check":
        print(f"{args.content}: content set is complete")
        return 0

    page = render(content)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(page)
    digest = hashlib.sha256(page).hexdigest()
    print(f"wrote {args.out.name}: {len(page)} bytes, sha256 {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
