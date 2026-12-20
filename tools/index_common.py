"""Stdlib-only helpers shared by the catalog validation and index tools (v2).

Catalog v2 is team/profile oriented:

    profiles/<profile_id>.json                  # profile metadata (team, language, rules/glossary links)
    teams/<profile_id>/profile.json             # same metadata in the team's folder
    teams/<profile_id>/games/<app_id>.json      # translated strings for one game
    index.json                                  # generated, signed in release CI

A profile is one translation team/style for one language.  The same game can
have several profiles; clients pick one by user/installed/default preference
and fall back to the profile added first (``created_at`` ascending).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from typing import Any

CATALOG_FORMAT = "achlocalizer-catalog"
PROFILE_FORMAT = "achlocalizer-profile"
TRANSLATION_FORMAT = "achlocalizer-translation"
FORMAT_VERSION = 2
PROFILE_FORMAT_VERSION = 1


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


_TAG_RE = re.compile(r"<\s*/?\s*[a-zA-Z!][^>]*>")
_SCRIPT_URI_RE = re.compile(r"(?i)(javascript|vbscript)\s*:|data\s*:\s*text/html")
_FORBIDDEN_CHARS = set("\u200b\u200c\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2060\u2061\u2062\u2063\u2064\u2066\u2067\u2068\u2069\ufeff\u00ad")
_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,63}$")


class CatalogError(ValueError):
    pass


def check_text(value: str, field: str, *, max_len: int) -> None:
    if len(value) > max_len:
        raise CatalogError(f"{field}: text is too long ({len(value)} > {max_len})")
    for ch in value:
        code = ord(ch)
        if (code < 32 and ch not in "\n\t") or 0x7F <= code <= 0x9F:
            raise CatalogError(f"{field}: control character U+{code:04X}")
        if ch in _FORBIDDEN_CHARS:
            raise CatalogError(f"{field}: invisible/bidi character U+{code:04X}")
    if _TAG_RE.search(value):
        raise CatalogError(f"{field}: HTML-like markup is not allowed")
    if _SCRIPT_URI_RE.search(value):
        raise CatalogError(f"{field}: dangerous URI scheme")


def validate_profile(data: Any, *, expected_id: str | None = None) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise CatalogError("profile must be a JSON object")
    if data.get("format") != PROFILE_FORMAT:
        raise CatalogError(f"unknown profile format: {data.get('format')!r}")
    if data.get("format_version") != PROFILE_FORMAT_VERSION:
        raise CatalogError(f"unsupported profile format_version: {data.get('format_version')!r}")
    profile_id = str(data.get("id") or "").strip()
    if not _SLUG_RE.match(profile_id):
        raise CatalogError(f"invalid profile id: {profile_id!r}")
    if expected_id is not None and profile_id != expected_id:
        raise CatalogError(f"profile id {profile_id!r} does not match folder {expected_id!r}")
    team = data.get("team")
    if not isinstance(team, str) or not team.strip():
        raise CatalogError("profile team must be a non-empty string")
    check_text(team, "team", max_len=128)
    language = str(data.get("language") or "").strip().lower()
    if not language or language == "token" or any(not (c.isalnum() or c == "_") for c in language):
        raise CatalogError(f"invalid profile language: {data.get('language')!r}")
    created_at = data.get("created_at")
    if not isinstance(created_at, str) or not re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$", created_at):
        raise CatalogError("profile created_at must be an ISO UTC timestamp (YYYY-MM-DDTHH:MM:SSZ)")
    for field in ("description", "license"):
        value = data.get(field, "")
        if not isinstance(value, str):
            raise CatalogError(f"profile {field} must be a string")
        if value.strip():
            check_text(value, f"profile.{field}", max_len=2048 if field == "description" else 256)
    for field in ("rules_url", "glossary_url"):
        value = data.get(field, "")
        if not isinstance(value, str):
            raise CatalogError(f"profile {field} must be a string")
        if value.strip() and not re.match(r"^https?://", value.strip(), re.I):
            raise CatalogError(f"profile {field} must be an http(s) URL")
    return {
        "format": PROFILE_FORMAT,
        "format_version": PROFILE_FORMAT_VERSION,
        "id": profile_id,
        "team": team.strip(),
        "language": language,
        "created_at": created_at,
        "description": str(data.get("description") or "").strip(),
        "license": str(data.get("license") or "").strip(),
        "rules_url": str(data.get("rules_url") or "").strip(),
        "glossary_url": str(data.get("glossary_url") or "").strip(),
    }


def validate_translation(
    data: Any,
    *,
    expected_app_id: str | None = None,
    expected_profile_id: str | None = None,
    profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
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
        raise CatalogError(f"app_id {app_id} does not match folder {expected_app_id}")
    profile_id = str(data.get("profile_id") or "").strip()
    if not _SLUG_RE.match(profile_id):
        raise CatalogError(f"invalid profile_id: {profile_id!r}")
    if expected_profile_id is not None and profile_id != expected_profile_id:
        raise CatalogError(f"profile_id {profile_id!r} does not match profile {expected_profile_id!r}")
    language = str(data.get("language") or "").strip().lower()
    if not language or language == "token" or any(not (c.isalnum() or c == "_") for c in language):
        raise CatalogError(f"invalid language: {data.get('language')!r}")
    if profile is not None:
        if language != profile["language"]:
            raise CatalogError(f"language {language!r} does not match profile language {profile['language']!r}")
        if str(data.get("team") or "").strip() != profile["team"]:
            raise CatalogError("team does not match profile team")
    team = data.get("team")
    if not isinstance(team, str) or not team.strip():
        raise CatalogError("team must be a non-empty string")
    check_text(team, "team", max_len=128)
    game = data.get("game")
    if not isinstance(game, str) or not game.strip():
        raise CatalogError("game must be a non-empty string")
    check_text(game, "game", max_len=256)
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
            check_text(text, f"{key}.{field}", max_len=1024 if field == "title" else 8192)
    return data


def scan_catalog(catalog_root: str) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]], list[str]]:
    """Return (profiles ordered by created_at, entries, errors)."""
    root = os.path.abspath(catalog_root)
    teams_dir = os.path.join(root, "teams")
    errors: list[str] = []
    profiles: dict[str, dict[str, Any]] = {}
    if not os.path.isdir(teams_dir):
        return {}, [], [f"teams directory not found: {teams_dir}"]
    for profile_id in sorted(os.listdir(teams_dir)):
        team_path = os.path.join(teams_dir, profile_id)
        if not os.path.isdir(team_path):
            continue
        profile_path = os.path.join(team_path, "profile.json")
        rel_profile = f"teams/{profile_id}/profile.json"
        try:
            raw = open(profile_path, "rb").read()
            profile = validate_profile(json.loads(raw.decode("utf-8")), expected_id=profile_id)
            profiles[profile_id] = profile
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, CatalogError) as exc:
            errors.append(f"{rel_profile}: {exc}")
            continue
    ordered = sorted(profiles.values(), key=lambda p: (p["created_at"], p["team"], p["id"]))
    entries: list[dict[str, Any]] = []
    for profile in ordered:
        profile_id = profile["id"]
        games_dir = os.path.join(teams_dir, profile_id, "games")
        if not os.path.isdir(games_dir):
            continue
        for filename in sorted(os.listdir(games_dir)):
            if not filename.endswith(".json"):
                continue
            app_id = filename[:-5]
            file_path = os.path.join(games_dir, filename)
            rel_path = f"teams/{profile_id}/games/{filename}"
            try:
                raw = open(file_path, "rb").read()
                data = json.loads(raw.decode("utf-8"))
                validate_translation(data, expected_app_id=app_id, expected_profile_id=profile_id, profile=profile)
            except (OSError, UnicodeDecodeError, json.JSONDecodeError, CatalogError) as exc:
                errors.append(f"{rel_path}: {exc}")
                continue
            fields = sum(len(v) for v in data["entries"].values())
            entries.append(
                {
                    "app_id": app_id,
                    "game": str(data["game"]),
                    "language": str(data["language"]),
                    "profile_id": profile_id,
                    "team": str(data["team"]),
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
    entries.sort(key=lambda e: (e["app_id"], e["profile_id"]))
    return profiles, entries, errors
