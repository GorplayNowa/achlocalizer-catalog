"""Stdlib-only helpers shared by the catalog validation and index tools.

Keep this file in sync with `achlocalizer.catalog` (format v1).  The catalog
repository intentionally has no dependency on the editor package, so GitHub
Actions can validate pull requests with plain Python.
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from typing import Any

TRANSLATION_FORMAT = "achlocalizer-translation"
CATALOG_FORMAT = "achlocalizer-catalog"
FORMAT_VERSION = 1


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class CatalogError(ValueError):
    pass


def validate_translation(data: Any, *, expected_app_id: str | None = None, expected_language: str | None = None) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise CatalogError("translation must be a JSON object")
    if data.get("format") != TRANSLATION_FORMAT:
        raise CatalogError(f"unknown format: {data.get('format')!r} (expected {TRANSLATION_FORMAT!r})")
    if data.get("format_version") != FORMAT_VERSION:
        raise CatalogError(f"unsupported format_version: {data.get('format_version')!r}")
    app_id = str(data.get("app_id") or "").strip()
    if not app_id.isdigit() or len(app_id) > 12:
        raise CatalogError(f"invalid app_id: {data.get('app_id')!r}")
    if expected_app_id is not None and app_id != expected_app_id:
        raise CatalogError(f"app_id {app_id} does not match directory {expected_app_id}")
    language = str(data.get("language") or "").strip().lower()
    if not language or language == "token" or any(not (c.isalnum() or c == "_") for c in language):
        raise CatalogError(f"invalid language: {data.get('language')!r}")
    if expected_language is not None and language != expected_language:
        raise CatalogError(f"language {language} does not match filename {expected_language}.json")
    game = data.get("game")
    if not isinstance(game, str) or not game.strip():
        raise CatalogError("game must be a non-empty string")
    title = data.get("game")
    if "\x00" in title:
        raise CatalogError("game contains NUL")
    version = data.get("version")
    if not isinstance(version, str) or not version.strip():
        raise CatalogError("version must be a non-empty string")
    schema = data.get("schema_sha256") or []
    if isinstance(schema, str):
        schema = [schema]
    if not isinstance(schema, list) or not all(isinstance(s, str) and len(s) == 64 for s in schema):
        raise CatalogError("schema_sha256 must be a list of SHA-256 hex strings")
    entries = data.get("entries")
    if not isinstance(entries, dict) or not entries:
        raise CatalogError("entries must be a non-empty object")
    for key, value in entries.items():
        if not isinstance(key, str) or not key.strip():
            raise CatalogError("entries contains an empty key")
        if not isinstance(value, dict) or set(value) - {"title", "description"}:
            raise CatalogError(f"entry {key}: only title/description are allowed")
        if not any(isinstance(value.get(f), str) and value.get(f).strip() for f in ("title", "description")):
            raise CatalogError(f"entry {key}: no non-empty title or description")
        for field in ("title", "description"):
            text = value.get(field, "")
            if not isinstance(text, str):
                raise CatalogError(f"entry {key}.{field} must be a string")
            if "\x00" in text:
                raise CatalogError(f"entry {key}.{field} contains NUL")
    return data


def scan_catalog(catalog_root: str) -> tuple[list[dict[str, Any]], list[str]]:
    root = os.path.abspath(catalog_root)
    games_dir = os.path.join(root, "games")
    if not os.path.isdir(games_dir):
        raise CatalogError(f"games directory not found: {games_dir}")
    entries: list[dict[str, Any]] = []
    errors: list[str] = []
    for app_dir in sorted(os.listdir(games_dir)):
        app_path = os.path.join(games_dir, app_dir)
        if not os.path.isdir(app_path):
            continue
        for filename in sorted(os.listdir(app_path)):
            if not filename.endswith(".json"):
                continue
            file_path = os.path.join(app_path, filename)
            rel_path = f"games/{app_dir}/{filename}"
            try:
                raw = open(file_path, "rb").read()
                data = json.loads(raw.decode("utf-8"))
                language = filename[:-5]
                validate_translation(data, expected_app_id=app_dir, expected_language=language)
            except (OSError, UnicodeDecodeError, json.JSONDecodeError, CatalogError) as exc:
                errors.append(f"{rel_path}: {exc}")
                continue
            fields = sum(len(v) for v in data["entries"].values())
            entries.append(
                {
                    "app_id": str(data["app_id"]),
                    "game": data["game"],
                    "language": language,
                    "version": str(data["version"]),
                    "updated_at": str(data.get("updated_at") or ""),
                    "path": rel_path,
                    "sha256": hashlib.sha256(raw).hexdigest(),
                    "size": len(raw),
                    "achievements": len(data["entries"]),
                    "fields": fields,
                    "schema_sha256": data.get("schema_sha256") or [],
                    "authors": data.get("authors") or [],
                    "license": str(data.get("license") or ""),
                }
            )
    entries.sort(key=lambda e: (e["app_id"], e["language"], e["path"]))
    return entries, errors
