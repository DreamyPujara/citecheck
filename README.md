# citecheck

`citecheck` is a tiny offline CLI for people drafting cited answers from a fixed local source manifest. It checks citation bookkeeping only: every bracket citation such as `[S1]` must exist in the manifest, must appear once, and every manifest source should be referenced.

It does **not** verify whether the cited source supports the claim.

## Demo

```bash
python tool.py examples/answer.txt examples/manifest.json
```

Or pipe a draft answer without creating a temporary file:

```bash
printf 'The draft cites one source [S1].\n' | python tool.py - examples/manifest.json
```

The command prints JSON and exits `0` when the report is clean, `1` when citation issues are found, and `2` for unreadable or invalid input.

## Input

Answer: UTF-8 text with citations like `[S1]`, `[paper_2]`, or `[A-3]`. Use `-` as the answer path to read the answer from standard input.

Manifest JSON can be either `["S1", "S2"]` or `{"sources": [{"id": "S1"}]}`. Source IDs must be non-empty, unique strings using letters, numbers, `_`, or `-`. Empty files, empty manifests, malformed JSON, unsupported ID characters, and duplicate IDs produce exit code `2` with a JSON error on stderr.

## Report metrics

The JSON summary includes `citation_count`, `manifest_count`, `missing_count`, `duplicate_id_count`, and `unreferenced_count`. Missing and duplicate citations include character `start`/`end` spans and nearby context as evidence.

## Tradeoffs and non-goals

The first version intentionally supports one citation syntax, local files only, and JSON output only. It does not fetch sources, parse bibliographies, score answer quality, or perform factual verification.

## AI assistance and limitations

This code and documentation were produced with AI assistance. Review before relying on it in production; malformed prose or unusual citation styles may require future parser changes.
