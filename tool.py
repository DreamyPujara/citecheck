#!/usr/bin/env python3
"""Offline citation manifest checker.

Checks bracket citations like [S1] in an answer against a local JSON manifest.
It reports structural reference issues only; it does not verify factual claims.
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

CITE_RE = re.compile(r"\[([A-Za-z0-9_-]+)\]")
ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")


class InputError(ValueError):
    """User-facing input problem safe to print from the CLI."""


def load_manifest(path):
    try:
        raw = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise InputError(f"cannot read manifest: {exc}") from exc
    if not raw.strip():
        raise InputError("manifest is empty; expected a JSON list or {'sources': [...]}")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise InputError(f"manifest is not valid JSON at line {exc.lineno} column {exc.colno}") from exc
    if isinstance(data, list):
        ids = data
    elif isinstance(data, dict) and isinstance(data.get("sources"), list):
        ids = [item.get("id") if isinstance(item, dict) else item for item in data["sources"]]
    else:
        raise InputError("manifest must be a JSON list of IDs or an object with a sources list")
    if not ids:
        raise InputError("manifest contains no source IDs")
    clean = []
    for index, sid in enumerate(ids):
        if not isinstance(sid, str) or not sid.strip():
            raise InputError(f"source ID at index {index} must be a non-empty string")
        sid = sid.strip()
        if not ID_RE.fullmatch(sid):
            raise InputError(f"source ID {sid!r} contains unsupported characters")
        clean.append(sid)
    duplicates = sorted(sid for sid, count in Counter(clean).items() if count > 1)
    if duplicates:
        raise InputError("manifest contains duplicate source IDs: " + ", ".join(duplicates))
    return clean


def read_answer(path):
    if path == "-":
        return sys.stdin.read()
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise InputError(f"cannot read answer: {exc}") from exc


def context(text, start, end, radius=35):
    left = max(0, start - radius)
    right = min(len(text), end + radius)
    return text[left:right].replace("\n", " ")


def analyze(answer, manifest_ids):
    manifest_set = set(manifest_ids)
    cites = []
    for match in CITE_RE.finditer(answer):
        cites.append({
            "id": match.group(1),
            "start": match.start(),
            "end": match.end(),
            "context": context(answer, match.start(), match.end()),
        })
    counts = Counter(c["id"] for c in cites)
    cited_ids = set(counts)
    missing = [c for c in cites if c["id"] not in manifest_set]
    duplicate_ids = sorted([sid for sid, count in counts.items() if count > 1])
    duplicates = {sid: [c for c in cites if c["id"] == sid] for sid in duplicate_ids}
    unreferenced = [sid for sid in manifest_ids if sid not in cited_ids]
    ok = not missing and not duplicate_ids and not unreferenced
    return {
        "ok": ok,
        "summary": {
            "citation_count": len(cites),
            "manifest_count": len(manifest_ids),
            "missing_count": len(missing),
            "duplicate_id_count": len(duplicate_ids),
            "unreferenced_count": len(unreferenced),
        },
        "missing": missing,
        "duplicates": duplicates,
        "unreferenced": unreferenced,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check answer citations against a local source manifest.")
    parser.add_argument("answer", help="UTF-8 answer file, or '-' to read the answer from stdin")
    parser.add_argument("manifest", help="JSON manifest: list of IDs or {'sources':[{'id':'S1'}]}")
    args = parser.parse_args(argv)
    try:
        report = analyze(read_answer(args.answer), load_manifest(args.manifest))
    except InputError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
