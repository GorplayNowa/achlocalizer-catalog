#!/usr/bin/env python3
"""Build catalog/v1/index.json from games/<appid>/<lang>.json (stdlib only).

Usage:
    python tools/build_index.py <catalog-dir> [--base-url URL] [--output PATH] [--check]

With --check the generated index is compared to the existing index.json and
the exit code is 1 when it differs.  Without an explicit --output the index is
written to <catalog-dir>/index.json.
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any

from index_common import CATALOG_FORMAT, FORMAT_VERSION, CatalogError, now_iso, scan_catalog


def build_index(catalog_dir: str, *, base_url: str = "", generated_at: str | None = None) -> dict[str, Any]:
    entries, errors = scan_catalog(catalog_dir)
    if errors:
        raise CatalogError("; ".join(errors))
    if generated_at is None:
        stamps = [e["updated_at"] for e in entries if e.get("updated_at")]
        generated_at = max(stamps) if stamps else now_iso()
    base = (base_url or "").strip()
    if base and not base.endswith("/"):
        base += "/"
    return {
        "format": CATALOG_FORMAT,
        "format_version": FORMAT_VERSION,
        "generated_at": generated_at,
        "base_url": base,
        "entries": entries,
    }


def main(argv: list[str] | None = None) -> int:
    args = list(argv if argv is not None else sys.argv[1:])
    if not args:
        print(__doc__, file=sys.stderr)
        return 2
    catalog_dir = os.path.abspath(args[0])
    base_url = ""
    output: str | None = None
    check = False
    generated_at: str | None = None
    i = 1
    while i < len(args):
        if args[i] == "--base-url" and i + 1 < len(args):
            base_url = args[i + 1]
            i += 2
        elif args[i] == "--output" and i + 1 < len(args):
            output = args[i + 1]
            i += 2
        elif args[i] == "--generated-at" and i + 1 < len(args):
            generated_at = args[i + 1]
            i += 2
        elif args[i] == "--check":
            check = True
            i += 1
        else:
            print(f"unknown argument: {args[i]}", file=sys.stderr)
            return 2
    try:
        index = build_index(catalog_dir, base_url=base_url, generated_at=generated_at)
    except CatalogError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    text = json.dumps(index, ensure_ascii=False, indent=2) + "\n"
    path = os.path.abspath(output) if output else os.path.join(catalog_dir, "index.json")
    if check:
        try:
            existing = open(path, encoding="utf-8").read()
        except OSError:
            existing = ""
        if existing != text:
            print(f"index is out of date: {path}", file=sys.stderr)
            return 1
        print("index is up to date")
        return 0
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    os.replace(tmp, path)
    print(f"index built: {path} ({len(index['entries'])} translations)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
