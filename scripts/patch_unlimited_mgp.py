#!/usr/bin/env python3
"""Remove the on-field count limit for Merged Mega Gatling Peas (evolved plants)
in PvZ2 Gardendless docs/assets/main/index.js.

Works across minified releases by matching the addEvolvedPlant() MaxCount guard
regardless of Rollup/Babel mangled variable names.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

PATTERN = re.compile(
    r"(addEvolvedPlant=function\((?P<arg>[A-Za-z_$][\w$]*)\)\{"
    r"var [A-Za-z_$][\w$]*=this\.evolvedPlants\.filter\("
    r"\(function\([A-Za-z_$][\w$]*\)\{return [A-Za-z_$][\w$]*\.Name&&(?P=arg)\.Name&&"
    r"[A-Za-z_$][\w$]*\.Name==(?P=arg)\.Name\}\)\)\.concat\((?P=arg)\),"
    r"(?P<limit>[A-Za-z_$][\w$]*)=)"
    r"(?P=arg)\.MaxCount>0\?(?P=arg)\.MaxCount:1/0"
)


def patch_index_js(docs_dir: Path, report_path: Path | None = None) -> dict:
    index_js = docs_dir / "assets" / "main" / "index.js"
    if not index_js.is_file():
        raise FileNotFoundError(f"Missing expected bundle: {index_js}")

    original = index_js.read_text(encoding="utf-8")
    matches = list(PATTERN.finditer(original))
    if len(matches) != 1:
        raise RuntimeError(
            f"Expected exactly 1 addEvolvedPlant MaxCount guard in {index_js}, found {len(matches)}"
        )

    m = matches[0]
    before_snippet = m.group(0)
    patched = PATTERN.sub(r"\g<1>1/0", original, count=1)
    after_snippet = PATTERN.sub(r"\g<1>1/0", before_snippet, count=1)

    if patched == original:
        raise RuntimeError("Patch produced no changes")

    index_js.write_text(patched, encoding="utf-8")

    node_bin = shutil.which("node")
    syntax_checked = False
    if node_bin:
        subprocess.run([node_bin, "--check", str(index_js)], check=True)
        syntax_checked = True

    report = {
        "file": str(index_js),
        "match_offset": m.start(),
        "before": before_snippet,
        "after": after_snippet,
        "node_syntax_checked": syntax_checked,
    }
    if report_path is not None:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


def main(argv: list[str]) -> int:
    if len(argv) not in (2, 3):
        print(f"Usage: {argv[0]} <docs_dir> [report_json]", file=sys.stderr)
        return 2
    docs_dir = Path(argv[1])
    report_path = Path(argv[2]) if len(argv) == 3 else None
    report = patch_index_js(docs_dir, report_path)
    print(f"Patched {report['file']} at offset {report['match_offset']} (node --check: {report['node_syntax_checked']})")
    print(f"  BEFORE: {report['before']}")
    print(f"  AFTER:  {report['after']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
