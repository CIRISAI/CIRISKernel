#!/usr/bin/env python3
"""
claims_table.py: list every status claim in the prose as one row of a table code can read.

The prose of this repository marks what each statement rests on with a label: PROVED, RUN, MEASURED, RULE,
CONCEDED, OPEN, WAGER (in `kernel/KERNEL.md` the bold lower-case forms `**proved**`, `**run**`, ...). The labels
are defined in OBJECT.md. This script finds every use of a label in the tracked `*.md` files and writes one row a
label occurrence to `data/claims.tsv`. It never rewords anything: the `clause` and `claim` cells are verbatim
pieces of the file at the stated lines, and `--check` verifies that for every row.

Not scanned: `crates/ciris-kernel/CHANGELOG.md` and `data/divergences/*.md`.

The columns (tab-separated, header row, UTF-8, `\\n` line ends, no quoting). Inside a cell a newline is written
as the two characters `\\n`, a tab as `\\t`, and a backslash as `\\\\` (so a cell decodes without doubt):

     1 id            `C-` and the first 10 hex of sha256 over file, label, clause joined by NUL. A repeat of the
                     same (file, label, clause) in one file adds a NUL and its ordinal (2, 3, ...) to the hash
                     input, so ids stay unique (the attack tables repeat the clause `CONCEDED |`).
     2 file          repo-relative path
     3 line          1-based line of the label token
     4 label         lower case: proved run measured rule conceded open wager
     5 section       the nearest heading above (text only; a heading that carries the label is its own section)
     6 clause        from the label token to the next label token in the same block, or to the end of the block.
                     A block is a paragraph, a list item, a heading or one table row.
     7 claim         the same block from its start up to the label token. For a table row, the whole row. Where
                     the label starts its block (a "**Status.**" paragraph, or a list item that begins with the
                     label), the claim is the nearest earlier block under the same heading that does not itself
                     start with a label (a table is taken whole); every label of that block shares it.
     8 claim_lines   `start-end` lines of the claim text
     9 theorems      for proved: each backticked name in the clause that resolves against `proofs/*.lean`, as
                     `File.lean:LINE:Full.name` (a `(def)` suffix marks a def, abbrev, structure or inductive).
                     A name may be written in full, or bare after a name or a file (`Settled.lean`, a link to
                     `proofs/Settled.lean`) earlier in the clause; a bare name is read in that namespace or
                     file first, then anywhere if exactly one declaration has it.
       lean_files    for every label: each `.lean` file the clause names (backticked or as a link target),
                     resolved to `proofs/X.lean` where that file exists, else as written with `(missing)`.
    10 unresolved    names in a proved clause that look like Lean names and did not resolve, `; `-separated;
                     a name with more than one candidate lists all of them in `theorems` and appears here
                     as `name (ambiguous)`.
    11 commands      for run and measured: backticked scripts and commands in the clause, resolved to the
                     tracked path; one that matches no tracked file stays as written with `(missing)`; one
                     that matches several files and nothing in the text picks one is `a|b (ambiguous)`.
    12 outputs       for run and measured: the other backticked strings in the clause, verbatim.
    13 first_commit  only with `--history`: the oldest commit on the current branch whose version of the file
                     contains the probe text (see `probe`), 12 hex. Without `--history` the value already in
                     `data/claims.tsv` for the id is kept.

Commands:

    python3 -I tools/claims_table.py                regenerate data/claims.tsv; one summary line
    python3 -I tools/claims_table.py --history      also fill first_commit (one git call a row; slow)
    python3 -I tools/claims_table.py --check        exit 1 if data/claims.tsv differs from what the prose gives
                                                    (first_commit ignored), or if a clause or claim is not a
                                                    verbatim piece of its file, or if an exclusion matches nothing
    python3 -I tools/claims_table.py --list-skipped print each label occurrence not made a row, with the reason

Which occurrences are not rows (every one is printed by `--list-skipped`):
  - legend: a block that defines the labels (EXCLUDED_BLOCKS below: the status list in OBJECT.md, the first
    paragraph of CHARACTERISTICS.md, the second paragraph of kernel/KERNEL.md). `--check` fails if one of these
    patterns no longer matches a block.
  - code span: the word is inside backticks (an output line or an identifier, not a status).
  - file name: `RULE.md` and the like.
  A name written `Seat.name` where `Seat` is a proofs file (not a namespace) is read in that file.
  - attack-class vocabulary: CONCEDED next to HOLDS / BROKEN / NOT EXPRESSIBLE, the names of the classes an
    attack is put in, counted or listed (REVIEW.md, models/README.md, an output line).
  - label as a noun: "each CONCEDED attack" names the label and states nothing.
  - case verdict: "2 OPEN" cases, "no OPEN row left": a count in a model's output vocabulary.
A row of an attack table whose last cell is CONCEDED is a row: attack N is conceded.

Standard library only. Nothing here runs cargo or lean.
"""
import hashlib
import re
import subprocess
import sys
from collections import Counter, OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "claims.tsv"

LABELS = ["proved", "run", "measured", "rule", "conceded", "open", "wager"]
COLUMNS = ["id", "file", "line", "label", "section", "clause", "claim", "claim_lines", "theorems", "lean_files", "unresolved",
           "commands", "outputs", "first_commit"]
NOT_SCANNED = ("crates/ciris-kernel/CHANGELOG.md",)
NOT_SCANNED_PREFIX = ("data/divergences/",)

TOKEN_RE = re.compile(r"\b(PROVED|RUN|MEASURED|RULE|CONCEDED|OPEN|WAGER)\b|\*\*(proved|run|measured|rule|conceded|open|wager)\*\*")

# Blocks that define the labels (file, regex searched in the block text, why). Each must match a block.
EXCLUDED_BLOCKS = [
    ("OBJECT.md", r"^- \*\*(PROVED|RUN|MEASURED|WAGER|OPEN)\*\*: ", "status legend (list item defining a label)"),
    ("CHARACTERISTICS.md", r"Statuses are as in \[`OBJECT.md`\]", "status legend (paragraph defining the labels)"),
    ("kernel/KERNEL.md", r"^This page is the specification an implementation builds to", "status legend (paragraph defining the labels)"),
]
# Context rules for a token that is vocabulary, not a status: (name, regex on the text around the token, labels it applies to).
CONTEXT_SKIPS = [
    ("attack-class vocabulary", re.compile(r"(HOLDS|BROKEN|NOT EXPRESSIBLE)[\s\d;,/]{0,8}$|^[\s\d;,/]{0,8}(HOLDS|BROKEN|NOT EXPRESSIBLE)", re.S), "before-or-after", {"conceded"}),
    ("label as a noun", re.compile(r"\beach $"), "before", {"conceded"}),
    ("case verdict (a count of cases in a model's output vocabulary)", re.compile(r"(\d+ |no )$"), "before", {"open"}),
]


def tracked_md():
    out = subprocess.run(["git", "ls-files", "*.md"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [f for f in out.splitlines() if f not in NOT_SCANNED and not f.startswith(NOT_SCANNED_PREFIX)]


def tracked_all():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return out.splitlines()


# ---------------------------------------------------------------- blocks

def parse_blocks(text):
    """Split into blocks. Each: dict(kind, start, end, l0, l1, section, tgroup). Offsets index `text`."""
    lines = text.split("\n")
    offs = []
    o = 0
    for ln in lines:
        offs.append(o)
        o += len(ln) + 1
    blocks = []
    cur = None
    section = ""
    in_fence = False
    tgroup = 0
    last_table_line = -2

    def close():
        nonlocal cur
        if cur is not None:
            blocks.append(cur)
            cur = None

    for i, ln in enumerate(lines):
        end = offs[i] + len(ln)
        if re.match(r"\s*(```|~~~)", ln):
            close()
            in_fence = not in_fence
            blocks.append(dict(kind="fence", start=offs[i], end=end, l0=i + 1, l1=i + 1, section=section, tgroup=None))
            continue
        if in_fence:
            blocks.append(dict(kind="fence", start=offs[i], end=end, l0=i + 1, l1=i + 1, section=section, tgroup=None))
            continue
        if not ln.strip():
            close()
            continue
        m = re.match(r"(#{1,6})\s+(.*?)\s*#*\s*$", ln)
        if m:
            close()
            section = m.group(2)
            blocks.append(dict(kind="heading", start=offs[i], end=end, l0=i + 1, l1=i + 1, section=section, tgroup=None))
            continue
        if re.match(r"\s*\|", ln):
            close()
            if last_table_line != i - 1:
                tgroup += 1
            last_table_line = i
            blocks.append(dict(kind="table", start=offs[i], end=end, l0=i + 1, l1=i + 1, section=section, tgroup=tgroup))
            continue
        if re.match(r"\s*([-*+]|\d+\.)\s", ln):
            close()
            cur = dict(kind="list", start=offs[i], end=end, l0=i + 1, l1=i + 1, section=section, tgroup=None)
            continue
        if cur is None:
            cur = dict(kind="para", start=offs[i], end=end, l0=i + 1, l1=i + 1, section=section, tgroup=None)
        else:
            cur["end"] = end
            cur["l1"] = i + 1
    close()
    blocks.sort(key=lambda b: b["start"])
    return blocks


def code_spans(s):
    return [(m.start(), m.end()) for m in re.finditer(r"`[^`]*`", s, re.S)]


def in_spans(pos, spans):
    return any(a <= pos < b for a, b in spans)


def strip_lead(prefix):
    """True when nothing but markers precedes the label: list bullet, '**Status.**', quote mark, bold opener."""
    p = prefix
    p = re.sub(r"^\s*([-*+]|\d+\.)\s+", "", p)
    p = re.sub(r"^\s*>\s*", "", p)
    p = re.sub(r"\*\*Status\.\*\*", "", p)
    return p.strip(" \t\n(*") == ""


# ---------------------------------------------------------------- lean index

def lean_index():
    idx = OrderedDict()  # full name -> list of (file, line, kind)
    decl = re.compile(r"^\s*(?:@\[[^\]]*\]\s*)*(?:(?:private|protected|noncomputable|partial|unsafe)\s+)*"
                      r"(theorem|lemma|def|abbrev|structure|inductive|class)\s+([^\s:({\[]+)")
    for p in sorted((ROOT / "proofs").glob("*.lean")):
        stack = []  # entries: namespace string or None
        for n, ln in enumerate(p.read_text(encoding="utf-8").split("\n"), 1):
            m = re.match(r"\s*namespace\s+(\S+)", ln)
            if m:
                stack.append(m.group(1))
                continue
            if re.match(r"\s*(section|mutual)\b", ln):
                stack.append(None)
                continue
            if re.match(r"end(\s|$)", ln):
                if stack:
                    stack.pop()
                continue
            m = decl.match(ln)
            if m:
                name = m.group(2)
                ns = ".".join(s for s in stack if s)
                if name.startswith("_root_."):
                    full = name[len("_root_."):]
                else:
                    full = (ns + "." if ns else "") + name
                kind = "theorem" if m.group(1) in ("theorem", "lemma") else "def"
                idx.setdefault(full, []).append((p.name, n, kind))
    return idx


NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_'.]*$")
FILE_EXT_RE = re.compile(r"\.(py|sh|rs|md|tsv|json|tla|cfg|lean|toml|yml|txt|ts|lock)$")


def looks_like_lean_name(tok):
    if not NAME_RE.match(tok) or FILE_EXT_RE.search(tok):
        return False
    return "_" in tok or "." in tok or re.search(r"[a-z][A-Z]", tok) is not None


def resolve_theorems(clause, idx):
    """Return (theorems, unresolved) for a proved clause."""
    found, unres = [], []
    contexts = []  # most recent last: ("file", name) or ("ns", name)
    by_last = {}
    for full in idx:
        by_last.setdefault(full.rsplit(".", 1)[-1], []).append(full)
    tok_re = re.compile(r"`([^`]+)`|\]\((?:\.\./)*proofs/(\w+\.lean)\)")
    for m in tok_re.finditer(clause):
        if m.group(2):
            contexts.append(("file", m.group(2)))
            continue
        tok = m.group(1).strip()
        fm = re.match(r"^(?:.*/)?(\w+\.lean)$", tok)
        if fm and "(" not in tok:
            contexts.append(("file", fm.group(1)))
            continue
        if not looks_like_lean_name(tok):
            continue
        tok = tok.removeprefix("Kernel.")
        cands = [f for f in by_last.get(tok.rsplit(".", 1)[-1], []) if f == "Kernel." + tok or f.endswith("." + tok) or f == tok]
        if "." not in tok and len(cands) > 1:
            for kind, val in reversed(contexts):
                if kind == "file":
                    sub = [f for f in cands if any(e[0] == val for e in idx[f])]
                else:
                    sub = [f for f in cands if f.rsplit(".", 1)[0] == val]
                if sub:
                    cands = sub
                    break
        if not cands and "." in tok:
            # a file stem as qualifier: `Seat.name` for a name declared in Seat.lean
            stem, rest = tok.split(".", 1)
            cands = [f for f in by_last.get(rest.rsplit(".", 1)[-1], [])
                     if (f == "Kernel." + rest or f.endswith("." + rest) or f == rest) and any(e[0] == stem + ".lean" for e in idx[f])]
        if not cands:
            if tok not in unres:
                unres.append(tok)
            continue
        for f in cands:
            for (fl, ln, kind) in idx[f]:
                ent = "%s:%d:%s%s" % (fl, ln, f, "" if kind == "theorem" else " (def)")
                if ent not in found:
                    found.append(ent)
        if len(cands) > 1 or len(idx[cands[0]]) > 1:
            if tok + " (ambiguous)" not in unres:
                unres.append(tok + " (ambiguous)")
        else:
            contexts.append(("ns", cands[0].rsplit(".", 1)[0]))
    return found, unres


# ---------------------------------------------------------------- commands

CMD_START = re.compile(r"^(python3?|\./|tools/|models/|cargo|lake|lean|bash|sh)\b|^\./")
PATH_IN = re.compile(r"[\w./-]+\.(?:py|sh)\b")


def resolve_commands(clause, block_text, files, fileset):
    cmds, outs = [], []
    for m in re.finditer(r"`([^`]+)`", clause):
        tok = m.group(1)
        pm = PATH_IN.search(tok)
        is_cmd = bool(pm) and (tok == pm.group(0) or CMD_START.match(tok) is not None)
        if not is_cmd and CMD_START.match(tok) and not pm:
            is_cmd = False  # e.g. a bare `cargo` word is not a script
        if not is_cmd:
            outs.append(tok)
            continue
        path = pm.group(0)
        if path.startswith("./"):
            path = path[2:]
        if path in fileset:
            res = path
        else:
            base = path.rsplit("/", 1)[-1]
            cands = [f for f in files if f.endswith("/" + path) or f == path] or [f for f in files if f.rsplit("/", 1)[-1] == base and f.endswith(path)]
            if not cands:
                res = path + " (missing)"
            elif len(cands) == 1:
                res = cands[0]
            else:
                named = [f for f in cands if f.rsplit("/", 1)[0] + "/" in block_text]
                if len(named) == 1:
                    res = named[0]
                else:
                    res = "|".join(cands) + " (ambiguous)"
        if res not in cmds:
            cmds.append(res)
    return cmds, outs


# ---------------------------------------------------------------- rows

def lean_files(clause, fileset):
    out = []
    for m in re.finditer(r"[\w./-]+\.lean\b", clause):
        w = m.group(0)
        if w in fileset:
            r = w
        elif "proofs/" + w.rsplit("/", 1)[-1] in fileset:
            r = "proofs/" + w.rsplit("/", 1)[-1]
        else:
            r = w + " (missing)"
        if r not in out:
            out.append(r)
    return "; ".join(out)


def enc(s):
    return s.replace("\\", "\\\\").replace("\n", "\\n").replace("\t", "\\t")


def dec(s):
    out, i = [], 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            out.append({"n": "\n", "t": "\t", "\\": "\\"}.get(s[i + 1], s[i + 1]))
            i += 2
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


def scan_file(rel, text, idx, files, fileset, rows, skipped, excl_hits):
    blocks = parse_blocks(text)
    line_of = lambda off: text.count("\n", 0, off) + 1
    for bi, b in enumerate(blocks):
        if b["kind"] == "fence":
            continue
        bt = text[b["start"]:b["end"]]
        legend = None
        for k, (ef, pat, why) in enumerate(EXCLUDED_BLOCKS):
            if ef == rel and re.search(pat, bt.lstrip()):
                excl_hits[k] += 1
                legend = why
        spans = code_spans(bt)
        toks = []
        for m in TOKEN_RE.finditer(bt):
            label = (m.group(1) or m.group(2)).lower()
            ln = line_of(b["start"] + m.start())
            if legend:
                skipped.append((rel, ln, label, legend))
                continue
            if bt[m.end():m.end() + 3] == ".md":
                skipped.append((rel, ln, label, "file name (RULE.md, not a status)"))
                continue
            if in_spans(m.start(), spans):
                skipped.append((rel, ln, label, "code span (output or identifier, not a status)"))
                continue
            why = None
            for name, rx, where, labs in CONTEXT_SKIPS:
                if label not in labs:
                    continue
                before = bt[max(0, m.start() - 24):m.start()]
                after = bt[m.end():m.end() + 24]
                if where == "before" and rx.search(before):
                    why = name
                elif where == "before-or-after" and (rx.search(before) or rx.search(after)):
                    why = name
                if why:
                    break
            if why:
                skipped.append((rel, ln, label, why))
                continue
            toks.append((m.start(), m.end(), label))
        if not toks:
            continue
        first_starts = b["kind"] != "table" and strip_lead(bt[:toks[0][0]])
        shared = None
        if first_starts:
            shared = previous_claim(text, blocks, bi, line_of)
        for ti, (s, e, label) in enumerate(toks):
            nxt = toks[ti + 1][0] if ti + 1 < len(toks) else len(bt)
            clause = bt[s:nxt].rstrip()
            line = line_of(b["start"] + s)
            if b["kind"] == "table":
                claim, cl = bt.strip(), "%d-%d" % (b["l0"], b["l1"])
            elif shared is not None:
                claim, cl = shared
            else:
                pre = bt[:s]
                claim = pre.strip()
                cl = "%d-%d" % (b["l0"], line)
            lstart = text.rfind("\n", 0, b["start"] + s) + 1
            lend = text.find("\n", b["start"] + s)
            full = text[lstart: lend if lend != -1 else len(text)]
            from_tok = text[b["start"] + s: lend if lend != -1 else len(text)]
            pr = (from_tok if len(from_tok.strip()) >= 40 else full).strip()[:60]
            row = dict(file=rel, line=line, label=label, section=b["section"], clause=clause, claim=claim,
                       claim_lines=cl, theorems="", lean_files=lean_files(clause, fileset), unresolved="", commands="", outputs="", first_commit="",
                       _pos=b["start"] + s, _probe=pr)
            if label == "proved":
                th, un = resolve_theorems(clause, idx)
                row["theorems"], row["unresolved"] = "; ".join(th), "; ".join(un)
            elif label in ("run", "measured"):
                cm, ou = resolve_commands(clause, bt, files, fileset)
                row["commands"], row["outputs"] = "; ".join(cm), "; ".join(ou)
            rows.append(row)


def previous_claim(text, blocks, bi, line_of):
    """The nearest earlier block under the same heading that does not itself start with a label."""
    sec = blocks[bi]["section"]
    j = bi - 1
    while j >= 0:
        b = blocks[j]
        if b["kind"] in ("heading",) or b["section"] != sec:
            return ("", "")
        if b["kind"] == "fence":
            j -= 1
            continue
        if b["kind"] == "table":
            k = j
            while k - 1 >= 0 and blocks[k - 1]["kind"] == "table" and blocks[k - 1]["tgroup"] == b["tgroup"]:
                k -= 1
            seg = text[blocks[k]["start"]:b["end"]]
            return (seg.strip(), "%d-%d" % (blocks[k]["l0"], b["l1"]))
        bt = text[b["start"]:b["end"]]
        m = TOKEN_RE.search(bt)
        if (m and strip_lead(bt[:m.start()])) or "**Status.**" in bt[:20]:
            j -= 1
            continue
        return (bt.strip(), "%d-%d" % (b["l0"], b["l1"]))
    return ("", "")


def build():
    idx = lean_index()
    files = tracked_all()
    fileset = set(files)
    rows, skipped = [], []
    excl_hits = Counter()
    for rel in tracked_md():
        text = (ROOT / rel).read_text(encoding="utf-8")
        scan_file(rel, text, idx, files, fileset, rows, skipped, excl_hits)
    rows.sort(key=lambda r: (r["file"], r["line"], r["_pos"]))
    seen = Counter()
    for r in rows:
        key = (r["file"], r["label"], r["clause"])
        seen[key] += 1
        raw = "\x00".join(key) + ("" if seen[key] == 1 else "\x00%d" % seen[key])
        r["id"] = "C-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:10]
    skipped.sort()
    stale = [EXCLUDED_BLOCKS[k] for k in range(len(EXCLUDED_BLOCKS)) if excl_hits[k] == 0]
    return rows, skipped, stale


def row_cells(r):
    return [enc(str(r[c])) for c in COLUMNS]


def read_existing():
    old = {}
    if OUT.exists():
        hdr = OUT.read_text(encoding="utf-8").split("\n")[0].split("\t")
        for ln in OUT.read_text(encoding="utf-8").split("\n")[1:]:
            if ln:
                c = ln.split("\t")
                d = dict(zip(hdr, c))
                old[c[0]] = [d.get(k, "") for k in COLUMNS]
    return old


def probe(r):
    """The text searched for in history: the 60 characters from the label token to the end of its physical line
    (the first 60 of the whole line where that is under 40 characters, e.g. a table row ending `CONCEDED |`).
    Whitespace is kept as it stands, since a search matches the file's own bytes."""
    return r["_probe"]


def first_commit(r):
    p = probe(r)
    if not p:
        return ""
    out = subprocess.run(["git", "log", "--reverse", "--format=%H", "-S" + p, "--", r["file"]], cwd=ROOT,
                         capture_output=True, text=True).stdout.split()
    return out[0][:12] if out else ""


def write(rows, history):
    old = read_existing()
    lines = ["\t".join(COLUMNS)]
    for r in rows:
        if history:
            r["first_commit"] = first_commit(r)
        else:
            r["first_commit"] = old.get(r["id"], [""] * len(COLUMNS))[-1]
        lines.append("\t".join(row_cells(r)))
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def summary(rows):
    c = Counter(r["label"] for r in rows)
    unres = sum(1 for r in rows if r["unresolved"])
    miss = sum(1 for r in rows if "(missing)" in r["commands"] or "(ambiguous)" in r["commands"])
    return "%d rows (%s); %d proved rows with unresolved names; %d run/measured rows with a missing or ambiguous command" % (
        len(rows), ", ".join("%s %d" % (l, c[l]) for l in LABELS if c[l]), unres, miss)


def verify_verbatim(rows_cells):
    """Every clause starts at its stated line and is a verbatim piece of the file; every claim is a verbatim
    piece of the lines it states."""
    bad = []
    cache = {}
    for c in rows_cells:
        d = dict(zip(COLUMNS, c))
        f = d["file"]
        if f not in cache:
            cache[f] = (ROOT / f).read_text(encoding="utf-8").split("\n")
        L = cache[f]
        line = int(d["line"])
        clause = dec(d["clause"])
        seg = "\n".join(L[line - 1: line - 1 + clause.count("\n") + 1])
        if clause not in seg:
            bad.append((d["id"], f, line, "clause is not verbatim at its stated line"))
        if d["claim"]:
            a, b = (int(x) for x in d["claim_lines"].split("-"))
            if dec(d["claim"]) not in "\n".join(L[a - 1:b]):
                bad.append((d["id"], f, line, "claim is not verbatim at claim_lines"))
    return bad


def main(argv):
    flags = set(argv)
    known = {"--history", "--check", "--list-skipped"}
    if flags - known:
        print("usage: claims_table.py [--history] [--check] [--list-skipped]", file=sys.stderr)
        return 2
    rows, skipped, stale = build()
    if "--list-skipped" in flags:
        for f, ln, label, why in skipped:
            print("%s:%d: %s: %s" % (f, ln, label.upper(), why))
        return 0
    if "--check" in flags:
        problems = []
        for ef, pat, why in stale:
            problems.append("exclusion matches no block: %s %r (%s)" % (ef, pat, why))
        old = read_existing()
        for r in rows:
            r["first_commit"] = ""
        new = {r["id"]: row_cells(r) for r in rows}
        if len(new) != len(rows):
            problems.append("duplicate ids in regenerated table")
        if not OUT.exists():
            problems.append("data/claims.tsv is missing")
        else:
            oldk = {k: v[:-1] for k, v in old.items()}
            newk = {k: v[:-1] for k, v in new.items()}
            added = [k for k in new if k not in oldk]
            removed = [k for k in oldk if k not in new]
            changed = [k for k in new if k in oldk and oldk[k] != newk[k]]
            if added or removed or changed:
                problems.append("data/claims.tsv differs from the prose: %d new, %d gone, %d changed" % (len(added), len(removed), len(changed)))
                for k in (added + changed)[:5]:
                    problems.append("  now: %s %s:%s" % (k, new[k][1], new[k][2]))
                for k in removed[:5]:
                    problems.append("  was: %s %s:%s" % (k, oldk[k][1], oldk[k][2]))
            hdr = OUT.read_text(encoding="utf-8").split("\n")[0]
            if hdr != "\t".join(COLUMNS):
                problems.append("header differs")
            disk_cells = [v for v in old.values()]
            for k, f, ln, why in verify_verbatim(disk_cells):
                problems.append("%s %s:%d: %s" % (k, f, ln, why))
        if problems:
            print("claims_table: FAILED")
            print("\n".join(problems))
            return 1
        print("claims_table: ok: %d rows (%s)" % (len(rows), ", ".join("%s %d" % (l, sum(1 for r in rows if r["label"] == l)) for l in LABELS if any(r["label"] == l for r in rows))))
        return 0
    if stale:
        print("claims_table: an exclusion matches nothing: %r" % (stale,), file=sys.stderr)
        return 1
    write(rows, "--history" in flags)
    print("claims_table: wrote %s: %s" % (OUT.relative_to(ROOT), summary(rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
