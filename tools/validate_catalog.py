#!/usr/bin/env python3
"""Validate all translation files in a catalog directory (stdlib only)."""

from __future__ import annotations

import sys

from index_common import CatalogError, scan_catalog


def main(argv: list[str] | None = None) -> int:
    args = list(argv if argv is not None else sys.argv[1:])
    if len(args) != 1:
        print("usage: python tools/validate_catalog.py <catalog-dir>", file=sys.stderr)
        return 2
    catalog_dir = args[0]
    try:
        entries, errors = scan_catalog(catalog_dir)
    except CatalogError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if errors:
        print(f"Catalog validation failed ({len(errors)} errors):", file=sys.stderr)
        for error in errors:
            print("  - " + error, file=sys.stderr)
        return 1
    print(f"Catalog OK: {len(entries)} translations, {sum(e['achievements'] for e in entries)} achievements, "
          f"{sum(e['fields'] for e in entries)} fields")
    for entry in entries:
        print(f"  {entry['app_id']}  {entry['game']}  [{entry['language']}]  v{entry['version']}  "
              f"{entry['achievements']} achievements")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
