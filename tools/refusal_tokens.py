#!/usr/bin/env python3
"""
refusal_tokens.py: the table of every refusal token of the Constitution, and what the kernel crate does with it.

Criterion 6 of the 1.0 freeze (ROADMAP.md section 9): "Named refusals: every refusal a typed token". This tool makes that
criterion a table a check holds: `evidence/refusal_tokens.tsv`, one row for every token of the Constitution's own list
(`manifests/refusal_tokens.tsv` at `rc26`), and `--check` fails when the table and the source stop agreeing.

The table's columns (tab separated, a header row, UTF-8, `\\n` line ends, no quoting):

    token      the token, as the Constitution's list writes it
    kind       the list's kind: refusal, concludes_nothing, detail, hard_case, hold, report, http_code (`a|b` where the
               list gives one token in two places with two kinds)
    section    the list's section (`a|b` likewise)
    whose      who decides it:
                 kernel       a rule over signed rows that the kernel decides or should decide
                 transport    an HTTP code, a frame, a rate, a clock skew, a canonical encoding at the wire: Edge's
                 storage      a limit or a state of the store: Persist's
                 app          something only a person's own surface shows
                 text-only    a hard case, or a detail that no code of the crate or of the models gives
                 undetermined the sentence and the section do not say (the note says why)
    served_by  for a kernel token only. One of, `; ` separated where a token has more than one place:
                 <module>::<Type>::<Variant>[#method]   the enum and variant whose `as_str` is exactly this token (`#method`
                                                        where the enum's accessor is not named `as_str`: `token`, `word`, `name`)
                 string <module>::<fn>                  a function that returns the bare string
                 untyped <module>::<fn>                 the function of the crate that decides it and returns yes or no only
                 missing                                no function of the crate decides it
    model      where the Python reference (`models/`) gives this token: `<file>:<line>:<function>`, at most three, the
               models that decide first, the checks after them; empty where no model gives it
    note       free text from the judgments file: the reason of an `undetermined`, and what a `missing` waits for

What is read, and what is written by hand:
  - `evidence/refusal_judgments.tsv` is written by hand: per token, `whose`, the function that decides it (`untyped`) and a
    note. Nothing else of the table is.
  - `served_by` (enum and string) and `model` are READ from the source each time: every accessor of an enum that returns
    `&'static str` from a match (`as_str`, `token`, `word`, `name`), and every snake_case literal returned by a function
    whose return type holds `&'static str` (or root's `Reason`). A literal on the left of a match arm is an input, not a
    served token, and is not read.
  - `evidence/crate_own_tokens.tsv` is the short list of the crate's own tokens: a token the crate serves that is not in
    the Constitution's list must be named there (by token, by type `module::Type`, or by function `module::fn`), each with
    the reason it is not the text's.

Commands:

    python3 -I tools/refusal_tokens.py            write evidence/refusal_tokens.tsv; one summary line
    python3 -I tools/refusal_tokens.py --check    exit 1 if the table differs from what the list, the judgments and the
                                                  source give; if a judged token is not in the list or a listed token has
                                                  no judgment; if an `untyped` function is not in the source or a token
                                                  judged `kernel` and served has a judgment that says otherwise; if the
                                                  crate serves a token that is neither in the list nor in the own list;
                                                  if an own-list entry names nothing the crate serves
    python3 -I tools/refusal_tokens.py --counts   print the counts by `whose` and by `served_by`
    python3 -I tools/refusal_tokens.py --own      print each token the crate serves that is not the text's, and why

The Constitution's list is found at `--constitution PATH`, at `$CIRIS_CONSTITUTION/manifests/refusal_tokens.tsv`, or at
`../CIRISConstitution/manifests/refusal_tokens.tsv` or `~/CIRISConstitution/manifests/refusal_tokens.tsv`. Where none is
there, `--check` reads the list from the first three columns of the table and says so: the other checks still run.
"""
import argparse
import collections
import glob
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC = os.path.join(ROOT, "crates", "ciris-kernel", "src")
TABLE = os.path.join(ROOT, "evidence", "refusal_tokens.tsv")
JUDGED = os.path.join(ROOT, "evidence", "refusal_judgments.tsv")
OWN = os.path.join(ROOT, "evidence", "crate_own_tokens.tsv")
MD_HEAD = "## The text's tokens, the renames owed and the names owed by the text"
REFUSALS_MD = os.path.join(ROOT, "crates", "ciris-kernel", "REFUSALS.md")
HEADER = ["token", "kind", "section", "whose", "served_by", "model", "note"]
WHOSE = ("kernel", "transport", "storage", "app", "text-only", "undetermined")
ACCESSORS = ("as_str", "token", "word", "name")


def read_tsv(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    head = lines[0].split("\t")
    for ln in lines[1:]:
        cells = ln.split("\t")
        rows.append(dict(zip(head, cells + [""] * (len(head) - len(cells)))))
    return head, rows


def find_list(explicit):
    cands = [explicit] if explicit else []
    env = os.environ.get("CIRIS_CONSTITUTION")
    if env:
        cands.append(os.path.join(env, "manifests", "refusal_tokens.tsv"))
    cands.append(os.path.join(ROOT, "..", "CIRISConstitution", "manifests", "refusal_tokens.tsv"))
    cands.append(os.path.join(os.path.expanduser("~"), "CIRISConstitution", "manifests", "refusal_tokens.tsv"))
    for c in cands:
        if c and os.path.isfile(c):
            return c
    return None


def constitution_tokens(path):
    """token -> (kinds, sections) in first-seen order, one entry a token."""
    _, rows = read_tsv(path)
    out = collections.OrderedDict()
    for r in rows:
        k, s = out.setdefault(r["token"], ([], []))
        if r["kind"] not in k:
            k.append(r["kind"])
        if r["section"] not in s:
            s.append(r["section"])
    return out


# ---- reading the Rust source ----------------------------------------------------------------------------------------

def strip_comments(s):
    out = []
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        if c == '"':
            j = i + 1
            while s[j] != '"':
                j += 2 if s[j] == "\\" else 1
            out.append(s[i:j + 1])
            i = j + 1
        elif s.startswith('r#"', i) or s.startswith('r"', i):
            j = s.index('"', i) + 1
            h = s[i + 1:j - 1]
            k = s.index('"' + h, j) + 1 + len(h)
            out.append(s[i:k])
            i = k
        elif c == "'" and re.match(r"'(\\.|[^\\'])'", s[i:i + 4]):
            m = re.match(r"'(\\.|[^\\'])'", s[i:i + 4])
            out.append(m.group(0))
            i += len(m.group(0))
        elif s.startswith("//", i):
            j = s.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i))
            i = j
        elif s.startswith("/*", i):
            j = s.index("*/", i) + 2
            out.append(re.sub(r"[^\n]", " ", s[i:j]))
            i = j
        else:
            out.append(c)
            i += 1
    return "".join(out)


def match_brace(s, i):
    d = 0
    j = i
    n = len(s)
    while j < n:
        c = s[j]
        if c == '"':
            j += 1
            while s[j] != '"':
                j += 2 if s[j] == "\\" else 1
        elif c == "'" and re.match(r"'(\\.|[^\\'])'", s[j:j + 4]):
            j += len(re.match(r"'(\\.|[^\\'])'", s[j:j + 4]).group(0)) - 1
        elif c == "{":
            d += 1
        elif c == "}":
            d -= 1
            if d == 0:
                return j
        j += 1
    raise ValueError("unbalanced braces")


def modname(f):
    return os.path.relpath(f, SRC)[:-3].replace(os.sep, "::")


IMPL = re.compile(r"^impl(?:<[^>\n]*>)?\s+(?:[\w:]+(?:<[^>\n]*>)?\s+for\s+)?(\w+)", re.M)
CONST = re.compile(r"\bconst\s+(\w+)\s*:\s*&(?:'static\s+)?str\s*=\s*\"([a-z][a-z0-9_]*)\"\s*;")
FN = re.compile(r"\bfn\s+(\w+)\s*(?:<(?:[^<>{;]|<(?:[^<>{;]|<[^<>]*>)*>)*>)?\s*\(")


def read_source():
    """-> (enum, strs, fns): enum and strs map token -> [label]; fns is the set of every `module::fn` and `module::Type::fn`."""
    enum = {}
    strs = {}
    fns = set()
    consts = {}  # NAME -> token, for `const NAME: &str = "token";`
    texts = {}
    for f in sorted(glob.glob(SRC + "/**/*.rs", recursive=True)):
        texts[f] = strip_comments(open(f, encoding="utf-8").read())
        for cm in CONST.finditer(texts[f]):
            consts[cm.group(1)] = cm.group(2)
    used = set()
    for f in sorted(texts):
        s = texts[f]
        mod = modname(f)
        impls = [(m.start(), m.group(1)) for m in IMPL.finditer(s)]
        for m in FN.finditer(s):
            name = m.group(1)
            j = m.end()
            d = 1
            while d:
                if s[j] == "(":
                    d += 1
                elif s[j] == ")":
                    d -= 1
                j += 1
            k = j
            while s[k] not in "{;":
                k += 1
            tp = None
            for p, t in impls:
                if p < m.start():
                    tp = t
            line_start = s.rfind("\n", 0, m.start()) + 1
            indented = s[line_start:line_start + 1] in (" ", "\t")
            fns.add(f"{mod}::{name}")
            if tp and indented:
                fns.add(f"{mod}::{tp}::{name}")
            if s[k] == ";":
                continue
            ret = s[j:k]
            if "&'static str" not in ret and not (mod == "root" and re.search(r"\bReason\b", ret)):
                continue
            e = match_brace(s, k)
            b = s[k + 1:e]
            selfm = re.match(r"\s*&?(?:mut\s+)?self\b", s[m.end():m.end() + 12]) is not None
            arms = list(re.finditer(r'=>\s*(?:"([^"\\]*)"|([A-Z][A-Z0-9_]{3,})\b)', b))
            arms = [a for a in arms if a.group(1) is not None or a.group(2) in consts]
            if selfm and tp and arms and re.match(r"\s*match\s+self", b):
                prev = 0
                for a in arms:
                    lhs = b[prev:a.start()]
                    prev = a.end()
                    lhs = re.sub(r"\([^()]*\)|\{[^{}]*\}", "", lhs)
                    tok = a.group(1) if a.group(1) is not None else consts[a.group(2)]
                    if a.group(2):
                        used.add(a.group(2))
                    for v in re.findall(r"(?:\w+::)*([A-Z]\w*)", lhs):
                        label = f"{mod}::{tp}::{v}" + ("" if name in ("as_str",) else "#" + name)
                        enum.setdefault(tok, []).append(label)
                continue
            where = f"{mod}::{tp}::{name}" if (tp and indented) else f"{mod}::{name}"
            for cn in re.findall(r"\b([A-Z][A-Z0-9_]{3,})\b", b):
                if cn in consts:
                    strs.setdefault(consts[cn], []).append(where)
                    used.add(cn)
            for lm in re.finditer(r'"([a-z][a-z0-9_]*)"', b):
                if re.match(r"\s*(\||=>|if\b)", b[lm.end():lm.end() + 12]):
                    continue
                strs.setdefault(lm.group(1), []).append(where)
    for f in sorted(texts):
        for cm in CONST.finditer(texts[f]):
            if cm.group(1) not in used:
                strs.setdefault(cm.group(2), []).append(f"{modname(f)}::{cm.group(1)}")
    for t in strs:
        strs[t] = list(dict.fromkeys(strs[t]))
    return enum, strs, fns


def read_models():
    """token -> [(file, line, function)], the models that are not checks first."""
    occ = collections.defaultdict(list)
    files = sorted(glob.glob(os.path.join(ROOT, "models", "**", "*.py"), recursive=True))
    for f in files:
        rel = os.path.relpath(f, os.path.join(ROOT, "models"))
        cur = None
        with open(f, encoding="utf-8") as fh:
            for i, ln in enumerate(fh, 1):
                m = re.match(r"(?:    )?def (\w+)", ln)
                if m:
                    cur = m.group(1)
                for t in re.findall(r"""["']([A-Za-z][A-Za-z0-9_:]*)["']""", ln):
                    occ[t].append((rel, i, cur or ""))
    return occ


def model_cell(occ, token):
    hits = occ.get(token, [])
    seen = []
    for tier in (False, True):
        for rel, i, fn in hits:
            is_check = os.path.basename(rel).startswith("check_") or "vectors" in rel or os.path.basename(rel).startswith("test_")
            if is_check != tier:
                continue
            key = (rel, fn)
            if key in [(a, c) for a, _, c in seen]:
                continue
            seen.append((rel, i, fn))
    return "; ".join(f"{rel}:{i}:{fn}" if fn else f"{rel}:{i}" for rel, i, fn in seen[:3])


# ---- the judgments and the own list ---------------------------------------------------------------------------------

def load_judgments():
    if not os.path.isfile(JUDGED):
        return {}
    _, rows = read_tsv(JUDGED)
    return {r["token"]: r for r in rows}


def load_own():
    if not os.path.isfile(OWN):
        return []
    _, rows = read_tsv(OWN)
    return rows


CLASSES = ("vocab", "name-owed", "rename", "message", "crate-only")


def own_entry(own, token, labels):
    """The own-list entry for a served token that is not in the list: an entry naming the token wins; else one naming
    the type (`module::Type`, for an enum's variant) or the function or constant (`module::fn`). -> (index, entry)."""
    for i, e in enumerate(own):
        if e["what"] == token:
            return i, e
    for i, e in enumerate(own):
        if "::" not in e["what"]:
            continue
        for lab in labels:
            base = lab.split("#")[0]
            if base == e["what"] or base.rsplit("::", 1)[0] == e["what"]:
                return i, e
    return None, None


# ---- building the table -----------------------------------------------------------------------------------------------

def build(listing, judged, enum, strs, fns, occ):
    problems = []
    rows = []
    for token, (kinds, sections) in listing.items():
        j = judged.get(token)
        if j is None:
            problems.append(f"{token}: no judgment in evidence/refusal_judgments.tsv")
            j = {"whose": "undetermined", "decider": "", "note": ""}
        whose = j["whose"]
        if whose not in WHOSE:
            problems.append(f"{token}: whose `{whose}` is not one of {', '.join(WHOSE)}")
        served = ""
        if whose == "kernel":
            parts = list(dict.fromkeys(enum.get(token, [])))
            parts += ["string " + x for x in dict.fromkeys(strs.get(token, []))]
            if not parts:
                if j["decider"]:
                    parts = ["untyped " + j["decider"]]
                    for fn in j["decider"].split(","):
                        if fn.strip() not in fns:
                            problems.append(f"{token}: the function `{fn.strip()}` is not in the source")
                else:
                    parts = ["missing"]
            elif j["decider"]:
                problems.append(f"{token}: a decider `{j['decider']}` is named but the crate serves this token")
            served = "; ".join(parts)
        else:
            if token in enum or token in strs:
                problems.append(f"{token}: the crate serves it but `whose` is {whose}, not kernel")
        rows.append({"token": token, "kind": "|".join(kinds), "section": "|".join(sections), "whose": whose,
                     "served_by": served, "model": model_cell(occ, token), "note": j["note"]})
    for t in judged:
        if t not in listing:
            problems.append(f"{t}: judged, but not in the Constitution's list")
    return rows, problems


def served_outside(listing, enum, strs):
    served = {}
    for t, labs in enum.items():
        served.setdefault(t, []).extend(labs)
    for t, labs in strs.items():
        served.setdefault(t, []).extend(labs)
    return {t: list(dict.fromkeys(labs)) for t, labs in served.items() if t not in listing}


def check_own(listing, enum, strs, own, refusals_md):
    """Every token the crate serves that is not in the list is in the own list, with a class and a reason; every own entry
    names something served; a rename names a token of the list; a rename and a name owed is written in REFUSALS.md."""
    problems = []
    outside = served_outside(listing, enum, strs)
    used = set()
    for t in sorted(outside):
        i, e = own_entry(own, t, outside[t])
        if e is None:
            problems.append(f"the crate serves `{t}` ({', '.join(outside[t])}): not in the Constitution's list and not in evidence/crate_own_tokens.tsv")
            continue
        used.add(i)
        if e["class"] in ("rename", "name-owed") and refusals_md is not None and f"`{t}`" not in refusals_md:
            problems.append(f"`{t}` is a {e['class']} in evidence/crate_own_tokens.tsv but REFUSALS.md does not list it")
    for i, e in enumerate(own):
        if i not in used:
            problems.append(f"evidence/crate_own_tokens.tsv: `{e['what']}` names nothing the crate serves outside the list")
        if e["class"] not in CLASSES:
            problems.append(f"evidence/crate_own_tokens.tsv: `{e['what']}` has class `{e['class']}`, not one of {', '.join(CLASSES)}")
        if not e.get("reason", "").strip():
            problems.append(f"evidence/crate_own_tokens.tsv: `{e['what']}` has no reason")
        if (e["class"] == "rename") != bool(e.get("text_token")):
            problems.append(f"evidence/crate_own_tokens.tsv: `{e['what']}`: text_token is for a rename, and only for one")
        if e.get("text_token") and e["text_token"] not in listing:
            problems.append(f"evidence/crate_own_tokens.tsv: `{e['what']}` renames to `{e['text_token']}`, which is not in the list")
    return problems, outside


def doc_of(label):
    """The first doc sentence before the variant (for `module::Type::Variant`) or the function or constant (`module::name`)."""
    base = label.split("#")[0]
    parts = base.split("::")
    docre = r"((?:[ \t]*///[^\n]*\n)+)[ \t]*(?:#\[[^\n]*\n[ \t]*)*"
    for cut in range(len(parts) - 1, 0, -1):
        f = os.path.join(SRC, *parts[:cut]) + ".rs"
        if not os.path.isfile(f):
            continue
        src = open(f, encoding="utf-8").read()
        rest = parts[cut:]
        m = None
        if len(rest) >= 2:
            em = re.search(r"\benum " + re.escape(rest[-2]) + r"\b[^{]*\{", src)
            if em:
                body = src[em.end():match_brace(src, em.end() - 1)]
                m = re.search(docre + re.escape(rest[-1]) + r"\b", body)
        if m is None:
            m = re.search(docre + r"(?:pub(?:\([a-z]+\))? )?(?:fn|const) " + re.escape(rest[-1]) + r"\b", src)
        if m:
            lines = [re.sub(r"^\s*///\s?", "", x) for x in m.group(1).strip().split("\n")]
            text = " ".join(lines).replace("`", "")
            text = re.sub(r"^[a-z0-9_]+:\s+", "", text)
            first = re.split(r"(?<=[.?!])\s", text, maxsplit=1)[0]
            return (first[:200] + " ...") if len(first) > 200 else first
    return ""


def own_md(listing, enum, strs, own):
    outside = served_outside(listing, enum, strs)
    ren, owed = [], []
    for t in sorted(outside):
        i, e = own_entry(own, t, outside[t])
        if e is None:
            continue
        where = ", ".join("`" + x + "`" for x in outside[t])
        if e["class"] == "rename":
            ren.append(f"| `{t}` | {where} | `{e['text_token']}` | {e['reason']} |")
        elif e["class"] == "name-owed":
            owed.append(f"| `{t}` | {where} | {doc_of(outside[t][0])} |")
    return ren, owed


def render(rows):
    out = ["\t".join(HEADER)]
    for r in rows:
        out.append("\t".join(r[h].replace("\t", " ").replace("\n", " ") for h in HEADER))
    return "\n".join(out) + "\n"


def counts(rows):
    by = collections.Counter(r["whose"] for r in rows)
    sb = collections.Counter()
    for r in rows:
        if r["whose"] != "kernel":
            continue
        first = r["served_by"].split("; ")[0]
        if first.startswith("string "):
            sb["string"] += 1
        elif first.startswith("untyped "):
            sb["untyped"] += 1
        elif first == "missing":
            sb["missing"] += 1
        else:
            sb["enum"] += 1
    return by, sb


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--counts", action="store_true")
    ap.add_argument("--own", action="store_true")
    ap.add_argument("--own-md", action="store_true")
    ap.add_argument("--constitution")
    a = ap.parse_args()

    path = find_list(a.constitution)
    if path:
        listing = constitution_tokens(path)
        src_note = path
    elif os.path.isfile(TABLE):
        _, old = read_tsv(TABLE)
        listing = collections.OrderedDict((r["token"], (r["kind"].split("|"), r["section"].split("|"))) for r in old)
        src_note = "the table's own first three columns (the Constitution's list is not beside this repository)"
    else:
        print("refusal_tokens: no list of the Constitution found (--constitution PATH)")
        return 2
    judged = load_judgments()
    enum, strs, fns = read_source()
    occ = read_models()
    own = load_own()
    rows, problems = build(listing, judged, enum, strs, fns, occ)
    md = None
    if os.path.isfile(REFUSALS_MD):
        full = open(REFUSALS_MD, encoding="utf-8").read()
        at = full.find(MD_HEAD)
        md = "" if at < 0 else full[at:].split("\n## ", 2)[0] if full[at:].count("\n## ") == 0 else full[at:at + 1 + full[at + 1:].find("\n## ")]
    own_problems, outside = check_own(listing, enum, strs, own, md)
    by, sb = counts(rows)

    if a.own_md:
        ren, owed = own_md(listing, enum, strs, own)
        print("| the crate's token | where | the text's token | why it is the same refusal |\n|---|---|---|---|")
        print("\n".join(ren))
        print()
        print("| the crate's token | where | the refusal (the type's or the variant's own doc line) |\n|---|---|---|")
        print("\n".join(owed))
        return 0
    if a.own:
        for t in sorted(outside):
            i, e = own_entry(own, t, outside[t])
            print(f"{t}\t{', '.join(outside[t])}\t{e['class'] if e else ''}\t{e['reason'] if e else ''}")
        return 0
    if a.counts:
        print("whose:", ", ".join(f"{k} {v}" for k, v in sorted(by.items())))
        print("kernel served_by:", ", ".join(f"{k} {v}" for k, v in sorted(sb.items())))
        return 0

    text = render(rows)
    if a.check:
        bad = list(problems) + list(own_problems)
        if not os.path.isfile(TABLE):
            bad.append("evidence/refusal_tokens.tsv is not there: run `python3 -I tools/refusal_tokens.py`")
        elif open(TABLE, encoding="utf-8").read() != text:
            old = open(TABLE, encoding="utf-8").read().split("\n")
            new = text.split("\n")
            diff = [f"  table: {o}\n  now:   {n}" for o, n in zip(old, new) if o != n][:6]
            bad.append("evidence/refusal_tokens.tsv differs from what the list, the judgments and the source give "
                       "(run `python3 -I tools/refusal_tokens.py`):\n" + "\n".join(diff))
        if bad:
            print("refusal_tokens --check: FAILED")
            for b in bad:
                print(" -", b)
            return 1
        print(f"refusal_tokens --check: ok ({len(rows)} tokens from {src_note}; "
              + ", ".join(f"{k} {v}" for k, v in sorted(by.items())) + ")")
        return 0

    if problems:
        print("refusal_tokens: the table is not written; fix first:")
        for b in problems:
            print(" -", b)
        return 1
    for b in own_problems:
        print(" - (not blocking the write)", b)
    os.makedirs(os.path.dirname(TABLE), exist_ok=True)
    with open(TABLE, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print(f"refusal_tokens: wrote evidence/refusal_tokens.tsv ({len(rows)} tokens; "
          + ", ".join(f"{k} {v}" for k, v in sorted(by.items())) + "; kernel: "
          + ", ".join(f"{k} {v}" for k, v in sorted(sb.items())) + ")")
    return 0


if __name__ == "__main__":
    sys.exit(main())
