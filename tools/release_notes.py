#!/usr/bin/env python3
"""Gibt die Release-Notizen fuer eine Version aus (Changelog-Eintrag aus README.en.md und README.md).

Aufruf (im Repo-Root):  python3 tools/release_notes.py v1.3
Bricht ab, wenn die Version in einem der beiden Changelogs fehlt.
"""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/conty1337/Kobra-S1-Z-Offset"


def entry(readme, version):
    """Changelog-Eintrag "- **vX.Y** ..." samt eingerueckter Unterpunkte, ohne das Versions-Praefix."""
    text = (ROOT / readme).read_text(encoding="utf-8")
    log = text.split("## Changelog", 1)[1].split("\n## ", 1)[0]
    m = re.search(rf"^- \*\*{re.escape(version)}\*\*(.*?)(?=^- \*\*v|\Z)", log, re.M | re.S)
    if not m:
        sys.exit(f"{version} fehlt im Changelog von {readme}.")
    body = re.sub(r"^ – ", "", m.group(1).rstrip())                     # einzeilig: "- **vX** – Text"
    return re.sub(r"^  - ", "- ", body, flags=re.M).strip()             # mehrzeilig: Unterpunkte ausruecken


def notes(version):
    return f"""**Download:** `Kobra_S1_Z-Offset.en.json` (English) or `Kobra_S1_Z-Offset.json` (German), same function. Import only one of them in Node-RED (*Menu → Import*). Setup: [README (English)]({REPO}/blob/{version}/README.en.md) · [README (Deutsch)]({REPO}/blob/{version}/README.md)

## What's new in {version}
{entry("README.en.md", version)}

---

## Neu in {version}
{entry("README.md", version)}
"""


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Aufruf: python3 tools/release_notes.py vX.Y")
    print(notes(sys.argv[1]), end="")
