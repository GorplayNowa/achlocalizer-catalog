#!/usr/bin/env python3
"""Sign catalog/v1/index.json with the offline Ed25519 release key.

The private key is never stored in git: it comes from CATALOG_SIGNING_KEY
(base64 or hex 32-byte seed).  Writes index.json.sig (base64 signature) next
to the index and verifies it before exiting.

Usage:
    CATALOG_SIGNING_KEY=... python tools/sign_index.py catalog/v1/index.json
"""

from __future__ import annotations

import base64
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ed25519  # noqa: E402


def load_seed(value: str) -> bytes:
    text = (value or "").strip()
    if not text:
        raise ValueError("CATALOG_SIGNING_KEY is empty")
    try:
        raw = base64.b64decode(text, validate=True)
        if len(raw) == 32:
            return raw
    except Exception:
        pass
    try:
        raw = bytes.fromhex(text)
        if len(raw) == 32:
            return raw
    except ValueError:
        pass
    raise ValueError("CATALOG_SIGNING_KEY must be a base64 or hex 32-byte Ed25519 seed")


def main(argv: list[str] | None = None) -> int:
    args = list(argv if argv is not None else sys.argv[1:])
    if len(args) != 1:
        print("usage: python tools/sign_index.py <index.json>", file=sys.stderr)
        return 2
    index_path = os.path.abspath(args[0])
    seed_text = os.environ.get("CATALOG_SIGNING_KEY", "")
    try:
        seed = load_seed(seed_text)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    data = open(index_path, "rb").read()
    public = ed25519.public_key(seed)
    signature = ed25519.sign(seed, data)
    if not ed25519.verify(public, data, signature):
        print("ERROR: self-verification of signature failed", file=sys.stderr)
        return 1
    sig_path = index_path + ".sig"
    with open(sig_path, "w", encoding="ascii", newline="\n") as fh:
        fh.write(base64.b64encode(signature).decode("ascii") + "\n")
    pub_path = os.path.join(os.path.dirname(index_path), "index.pub")
    with open(pub_path, "w", encoding="ascii", newline="\n") as fh:
        fh.write(public.hex() + "\n")
    print(f"signed: {index_path} ({len(signature)} bytes) -> {sig_path}")
    print(f"public key: {public.hex()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
