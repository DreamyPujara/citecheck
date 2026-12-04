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


def load_manifest(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, list):
        ids = data
    elif isinstance(data, dict) and isinstance(data.get("sources"), list):
        ids = [item.get("id") if isinstance(item, dict) else item for item in data["sources"]]
    else:
        raise ValueError("manifest must be a JSON list of IDs or an object with sources")
    clean = []
    for sid in ids:
        if not isinstance(sid, str) or not sid.strip():
            raise ValueError("source IDs must be non-empty strings")
        clean.append(sid.strip())
    return clean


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
    parser.add_argument("answer", help="UTF-8 text file containing the answer to check")
    parser.add_argument("manifest", help="JSON manifest: list of IDs or {'sources':[{'id':'S1'}]}")
    args = parser.parse_args(argv)
    try:
        answer = Path(args.answer).read_text(encoding="utf-8")
        report = analyze(answer, load_manifest(args.manifest))
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
