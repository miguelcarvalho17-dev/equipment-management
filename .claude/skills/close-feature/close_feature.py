#!/usr/bin/env python3
"""Build, and optionally post, the closing comments of a feature issue.

Usage:
  close_feature.py <feature> --summary <file> --out <dir>            build only (dry run)
  close_feature.py <feature> --summary <file> --out <dir> --post <n>  build, then post in order

<feature> is the file stem shared by the docs, e.g. FR-066-demo-data:
  docs/plans/<feature>.md, docs/features/<feature>.md, docs/help/<feature>.md,
  optional docs/plans/<feature>-events.md.

Writes, in posting order:
  1-summary.md                      the delivery summary you wrote (copied as is)
  2-technical-plan.md               "## Technical plan (full text)" + the plan in <details>
  3-feature-docs.md                 "## Feature documentation and user help (full text)" + feature doc,
                                    user help and the events report (if it exists), each in <details>
A part over the GitHub limit is split into numbered continuation files (2-technical-plan-part2.md, ...).
Posting uses one `gh issue comment` per file, in that order, and stops at the first failure.
Stdlib only.
"""
import argparse
import subprocess
import sys
from pathlib import Path

LIMIT = 65536
MARGIN = 500  # room for the continuation heading
ROOT = Path(__file__).resolve().parents[3]


def details(path):
    text = (ROOT / path).read_text(encoding="utf-8").rstrip("\n")
    return f"<details><summary>{path}</summary>\n\n{text}\n\n</details>\n"


def split(heading, blocks):
    """Return one or more comment bodies; split between blocks, or inside a block by lines."""
    first = f"{heading}\n\n"
    bodies, current = [], first
    pieces = []
    for block in blocks:
        if len(block) + len(first) <= LIMIT - MARGIN:
            pieces.append(block)
            continue
        # One block alone is too long: cut it by lines, closing and reopening <details>.
        lines = block.splitlines(keepends=True)
        summary, inner = lines[0], lines[1:-1]
        chunk = summary
        for line in inner:
            if len(chunk) + len(line) + 20 > LIMIT - MARGIN - len(first):
                pieces.append(chunk.rstrip("\n") + "\n\n</details>\n")
                chunk = summary.replace("</summary>", " (continued)</summary>") + "\n"
            chunk += line
        pieces.append(chunk.rstrip("\n") + "\n\n</details>\n")
    for piece in pieces:
        if len(current) + len(piece) + 1 > LIMIT - MARGIN and current != first:
            bodies.append(current)
            current = f"{heading} (part {len(bodies) + 1})\n\n"
        current += piece + "\n"
    bodies.append(current)
    return [b.rstrip("\n") + "\n" for b in bodies]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("feature")
    ap.add_argument("--summary", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--post", type=int, metavar="ISSUE")
    a = ap.parse_args()

    plan = f"docs/plans/{a.feature}.md"
    docs = [f"docs/features/{a.feature}.md", f"docs/help/{a.feature}.md"]
    events = f"docs/plans/{a.feature}-events.md"
    if (ROOT / events).exists():
        docs.append(events)
    missing = [p for p in [plan, *docs] if not (ROOT / p).exists()]
    summary = Path(a.summary)
    if missing or not summary.exists():
        sys.exit(f"Missing: {', '.join(missing + ([] if summary.exists() else [str(summary)]))}")
    summary_text = summary.read_text(encoding="utf-8")
    if not summary_text.lstrip().startswith("## Delivery summary"):
        sys.exit("The summary must start with '## Delivery summary'.")
    if len(summary_text) > LIMIT:
        sys.exit(f"The summary is {len(summary_text)} characters; the limit is {LIMIT}. Shorten it.")

    parts = [("1-summary", [summary_text.rstrip("\n") + "\n"]),
             ("2-technical-plan", split("## Technical plan (full text)", [details(plan)])),
             ("3-feature-docs", split("## Feature documentation and user help (full text)",
                                      [details(p) for p in docs]))]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for name, bodies in parts:
        for i, body in enumerate(bodies, start=1):
            f = out / (f"{name}.md" if i == 1 else f"{name}-part{i}.md")
            f.write_text(body, encoding="utf-8")
            files.append(f)
            print(f"{f}  {len(body)} chars")
    print(f"{len(files)} comment(s), in this order. Included docs: {', '.join([plan, *docs])}")

    if a.post is None:
        print("Dry run: nothing posted.")
        return
    for f in files:
        r = subprocess.run(["gh", "issue", "comment", str(a.post), "--body-file", str(f)],
                           cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f"Posting {f.name} failed, later comments not posted:\n{r.stderr}")
        print(f"Posted {f.name}: {r.stdout.strip()}")


if __name__ == "__main__":
    main()
