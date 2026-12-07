"""Remove personal username/email from <owner> and <assignee> tags inside CVAT export ZIPs.

Usage:
    python scripts/sanitize_zips.py exports/before exports/after exports/overlap
"""
from __future__ import annotations

import re
import sys
import zipfile
from pathlib import Path

PII_BLOCK_RE = re.compile(r"<(owner|assignee)>.*?</\1>", re.DOTALL)


def sanitize_zip(zip_path: Path) -> bool:
    changed = False
    tmp_path = zip_path.with_suffix(".zip.tmp")
    with zipfile.ZipFile(zip_path, "r") as zin, zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename.endswith(".xml"):
                text = data.decode("utf-8")
                cleaned = PII_BLOCK_RE.sub(r"<\1><username>redacted</username><email></email></\1>", text)
                if cleaned != text:
                    changed = True
                    data = cleaned.encode("utf-8")
            zout.writestr(item, data)
    tmp_path.replace(zip_path)
    return changed


def main(argv: list[str]) -> int:
    if not argv:
        print("Usage: python scripts/sanitize_zips.py <dir_or_zip> [...]", file=sys.stderr)
        return 1
    total = 0
    cleaned_n = 0
    for arg in argv:
        p = Path(arg)
        if not p.exists():
            continue
        zips = [p] if p.is_file() and p.suffix == ".zip" else sorted(p.rglob("*.zip"))
        for zp in zips:
            total += 1
            if sanitize_zip(zp):
                cleaned_n += 1
                print(f"sanitized: {zp}")
            else:
                print(f"already clean: {zp}")
    print(f"done: {cleaned_n}/{total} ZIP(s) sanitized.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
