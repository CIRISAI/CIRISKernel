#!/usr/bin/env python3
"""
parent_paths.py: the paths these pages cite in the parent repository, listed and checked.

A page here writes a path and then "(parent repository)" where the file it means is not carried: it lives in the
Constitution's repository (https://github.com/CIRISAI/CIRISConstitution, public; PROVENANCE.md). This script lists every
such citation in the tracked `*.md` files and records, for each path, whether it exists in that repository at the
commits PROVENANCE.md names: the carry (`60c741e`) and the edition the extract was checked at (`ee06cae`).

Writes `data/parent_paths.tsv`, one row a citation:
    path        the cited path, as written
    file, line  where it is cited
    at_carry    yes / no: the path is in the parent's tree at the carry commit (a file or a directory)
    at_checked  yes / no: the same at the checked edition's commit
A cited name that is not a path (no `/` and no known directory) is listed with `name` in both columns.

    python3 -I tools/parent_paths.py            list the citations; keep the two columns of each path already in the table
    python3 -I tools/parent_paths.py --verify   ask GitHub for the two trees (`gh api`, network) and fill the two columns
    python3 -I tools/parent_paths.py --check    exit 1 if the table's citations are not the pages' (no network)
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "parent_paths.tsv")
REPO = "CIRISAI/CIRISConstitution"
CARRY = "60c741e97cffab9fd3522eaeff1d493f9393c852"
CHECKED = "ee06cae20819c987c6572300b9513c62e1f0941c"
CITE = re.compile(r"`([^`]+)` \(parent repository\)")
HEAD = ["path", "file", "line", "at_carry", "at_checked"]


def citations():
    files = subprocess.run(["git", "-C", ROOT, "ls-files", "*.md"], capture_output=True, text=True, check=True).stdout.split()
    out = []
    for f in sorted(files):
        with open(os.path.join(ROOT, f), encoding="utf-8") as h:
            for n, line in enumerate(h, 1):
                for m in CITE.finditer(line):
                    out.append((m.group(1), f, str(n)))
    return out


def tree(commit):
    r = subprocess.run(["gh", "api", "repos/%s/git/trees/%s?recursive=1" % (REPO, commit), "--jq", ".tree[].path"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("parent_paths: could not list %s at %s: %s" % (REPO, commit, r.stderr.strip()))
    return set(r.stdout.split("\n"))


def known():
    if not os.path.exists(OUT):
        return {}
    with open(OUT, encoding="utf-8") as h:
        rows = [l.rstrip("\n").split("\t") for l in h][1:]
    return {r[0]: (r[3], r[4]) for r in rows if len(r) == 5}


def table(verify):
    old = known()
    trees = (tree(CARRY), tree(CHECKED)) if verify else None
    rows = []
    for path, f, n in citations():
        if trees is None:
            a, b = old.get(path, ("", ""))
        elif "/" not in path and path not in trees[0] and path not in trees[1]:
            a = b = "name"
        else:
            a, b = ("yes" if path in t else "no" for t in trees)
        rows.append([path, f, n, a, b])
    return rows


def main():
    rows = table("--verify" in sys.argv)
    text = "\n".join("\t".join(r) for r in [HEAD] + rows) + "\n"
    if "--check" in sys.argv:
        have = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        if have != text:
            print("parent_paths: data/parent_paths.tsv is not the pages' citations: run tools/parent_paths.py")
            sys.exit(1)
    else:
        with open(OUT, "w", encoding="utf-8") as h:
            h.write(text)
    paths = {r[0] for r in rows}
    print("parent_paths: ok: %d citations of %d paths; at the carry %d yes, %d no, %d names, %d not verified"
          % (len(rows), len(paths), sum(r[3] == "yes" for r in rows), sum(r[3] == "no" for r in rows),
             sum(r[3] == "name" for r in rows), sum(r[3] == "" for r in rows)))


if __name__ == "__main__":
    main()
