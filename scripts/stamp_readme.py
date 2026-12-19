#!/usr/bin/env python3
"""Stamp the image URLs in the README with the current run number.

GitHub serves README images through an image cache keyed by the whole URL. When
the URL never changes, a panel can keep showing figures from an older run while
a newly rendered panel shows the new ones, so two numbers on the page disagree.
Bumping a version query on every run makes every panel reload together.

    python3 scripts/stamp_readme.py 42
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
BASE = "https://raw.githubusercontent.com/ahmdelsayed/ahmdelsayed/main/output/"
PATTERN = re.compile(
    re.escape(BASE) + r"([a-z]+-(?:dark|light)\.svg)(?:\?v=[0-9A-Za-z._-]+)?"
)


def main():
    version = sys.argv[1] if len(sys.argv) > 1 else "1"
    text = README.read_text()
    new = PATTERN.sub(lambda m: f"{BASE}{m.group(1)}?v={version}", text)
    if new != text:
        README.write_text(new)
    print(f"stamped {len(PATTERN.findall(text))} image urls with v={version}")


if __name__ == "__main__":
    main()
