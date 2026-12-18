#!/usr/bin/env python3
"""
ties_table.py: the tie from model to code, function by function. One row per public function of the crate
(crates/ciris-kernel/src/*.rs), saying which Python reference it answers to, which Lean theorems are said to cover
it, which TLA+ spec checks it, and which conformance runs exercise it. A link that is not there stays empty or is
marked, so the table shows where the tie is missing.

    python3 -I tools/ties_table.py             write data/ties.tsv and print one summary line
    python3 -I tools/ties_table.py --check     regenerate in memory; exit 1 if data/ties.tsv differs from it
    python3 -I tools/ties_table.py --orphans   print what matches nothing: FORMAL_GAPS.md names with no pub fn in the
                                               crate, conformance runs no test reports, Python references that do not
                                               exist (and, last, report names that are not on the runs list)

The Lean proofs are tied to the Rust crate by a Python reference model and conformance tests, not by extraction.
This table lists the links that are written down; it does not prove them.

Columns (tab separated, header row, UTF-8, "\\n" line ends, no quoting; several values in a cell are joined by "; "):
    function          module::name or module::Type::name (module = file stem; lib.rs items are lib::name; a function in
                      an inline `pub mod` is module::inner::name)
    src               crates/ciris-kernel/src/<file>:<line> of the `pub fn`
    reference         the Python reference named by the function's own doc comment ("The reference is `...`"), as
                      models/.../file.py:LINE:function. A doc that names a file only gives the file. A function with no
                      such sentence takes the module-level `//!` reference, prefixed "module: ". Empty if none.
                      A name not found is kept as written, followed by "(missing)".
    reference_status  ok (every named function found), missing (a name or file not found), module-only (a file only,
                      or the module-level reference), none
    lean              the theorems named in the FORMAL_GAPS.md row that names this function, as
                      File.lean:LINE:Namespace.name (namespace without the root `Kernel`); a name not found in
                      proofs/*.lean is kept as written with "(unresolved)"; a cell that names no theorem but says
                      something in words is kept as "(prose) <text>" and is not counted as a theorem
    tla               that row's TLA+ cell, each spec name replaced by models/tla/<Name>.tla where the file exists
    class             that row's Class cell, verbatim; "unlisted" if FORMAL_GAPS.md has no row for the function
    tests             files in crates/ciris-kernel/tests/ that call the function
    runs              the conformance runs (report("...") names) of the test functions that call it, kept only where
                      the name is on tools/kernel_conformance_runs.txt
    fixtures          fixture files those tests load, each as <fixture>.json<-<check module>.py (the Python modules
                      imported inside the function of tools/kernel_fixtures.py that builds it, `check_*` ones if any
                      (a helper it calls for one key of the fixture, such as the shared "law", is not listed);
                      "+" joins several; "unmapped" if no dump() of
                      kernel_fixtures.py writes it)

Limits. All matching is textual. Nothing here parses Rust or Lean fully.
  * Public functions: `pub fn` (also `pub const/unsafe/async fn`) at the top of a src/*.rs file, in an inline
    `pub mod`, or in an inherent `impl` of a type declared `pub struct/enum/union/type` somewhere in src/*.rs.
    Not seen: src/seat/*.rs (a private module of seat.rs), `pub(crate)` items, trait methods and trait impls,
    functions made by macros, functions behind #[cfg(test)], generated *_table.rs files, re-exports.
  * FORMAL_GAPS.md: a name in a row's Function cell is read as a function when it is a backticked path. A bare name
    takes the module (and type) of the last qualified name before it. Names inside parentheses are skipped unless
    the parenthesis follows a type (`graph::Graph` (`in_past`, ...)). A function named in two rows takes the row
    where it stands earliest in the cell. Prose words in backticks that look like names are listed by --orphans.
  * Lean names are looked up by suffix of the declaration's namespaced name; a "(File)" after a list of names
    limits them to that file. Declarations are found by a line match on theorem/lemma/def/abbrev/structure/...
  * Calls in tests: a call is `module::name(`, `name(` where the name is imported from that module (or the module is
    imported with `*`), or `Type::name(`; a method is also `.name(` in a file that imports the Type. A call
    passed as a value (`.map(name)`), one reached through a type the file does not import, and a method whose name is
    a common standard-library method (len, get, iter, new, ...) written `.name(` are missed. A test fn that
    shares a name with a crate fn hides the bare call. Prefer a miss to a false hit.
  * Runs and fixtures: a function is tied to the report("...") names and fixture literals of every test fn that
    calls it, directly or through helper fns of the same file. A test fn with several runs ties each call to
    all of them. A report built with format! matches by its fixed text before the first `{`. A fixture loaded
    under a name built at run time is seen only if the file name is a string literal in the test file.
  * Python references: the first `The reference is` sentence of the doc comment names the reference; later items of
    "`a` and `b`" are kept, text after a comma is not. A name is looked up as `def name` or `class name` in the file.
"""
import ast
import os
import re
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRATE = 'crates/ciris-kernel'
OUT = os.path.join(ROOT, 'data/ties.tsv')
HEADER = ['function', 'src', 'reference', 'reference_status', 'lean', 'tla', 'class', 'tests', 'runs', 'fixtures']

# ---------------------------------------------------------------------------------------------------------------
# reading


def rd(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        return f.read()


def lex_rust(src):
    """(clean, literals): clean has the same length as src, with comments blanked and string and char contents
    blanked (newlines kept); literals are (start, end, raw) of every string literal's content."""
    n = len(src)
    out = list(src)
    lits = []
    i = 0

    def blank(a, b):
        for k in range(a, b):
            if out[k] != '\n':
                out[k] = ' '

    while i < n:
        c = src[i]
        if c == '/' and src.startswith('//', i):
            j = src.find('\n', i)
            j = n if j < 0 else j
            blank(i, j)
            i = j
        elif c == '/' and src.startswith('/*', i):
            depth = 1
            j = i + 2
            while j < n and depth:
                if src.startswith('/*', j):
                    depth += 1
                    j += 2
                elif src.startswith('*/', j):
                    depth -= 1
                    j += 2
                else:
                    j += 1
            blank(i, j)
            i = j
        elif c in 'rb' and (i == 0 or not (src[i - 1].isalnum() or src[i - 1] == '_')) and re.match(r'b?r#*"', src[i:i + 12]):
            m = re.match(r'b?r(#*)"', src[i:i + 12])
            hashes = m.group(1)
            a = i + m.end()
            close = '"' + hashes
            j = src.find(close, a)
            j = n if j < 0 else j
            lits.append((a, j, src[a:j]))
            blank(a, j)
            i = j + len(close)
        elif c == '"':
            j = i + 1
            while j < n and src[j] != '"':
                j += 2 if src[j] == '\\' else 1
            lits.append((i + 1, j, src[i + 1:j]))
            blank(i + 1, j)
            i = j + 1
        elif c == "'":
            m = re.match(r"'(?:\\(?:u\{[0-9a-fA-F_]+\}|x[0-9a-fA-F]{2}|.)|[^\\'])'", src[i:i + 14])
            if m:
                blank(i + 1, i + m.end() - 1)
                i += m.end()
            else:
                i += 1
        else:
            i += 1
    return ''.join(out), lits


def unescape(s):
    s = re.sub(r'\\\n\s*', '', s)
    s = s.replace('\\"', '"').replace("\\'", "'").replace('\\n', '\n').replace('\\t', '\t').replace('\\\\', '\\')
    return s


def line_of(text, pos):
    return text.count('\n', 0, pos) + 1


def strip_attrs(h):
    """(header with #[...] blanked, attribute text)."""
    out = list(h)
    attrs = []
    i = 0
    while True:
        i = h.find('#[', i)
        if i < 0:
            break
        depth = 0
        j = i + 1
        while j < len(h):
            if h[j] == '[':
                depth += 1
            elif h[j] == ']':
                depth -= 1
                if depth == 0:
                    break
            j += 1
        attrs.append(h[i:j + 1])
        for k in range(i, min(j + 1, len(h))):
            out[k] = ' '
        i = j + 1
    return ''.join(out), ' '.join(attrs)


PUBFN = re.compile(r'^\s*(?P<pub>pub)\s+(?:const\s+)?(?:unsafe\s+)?(?:async\s+)?(?:extern\s+(?:"[^"]*"\s+)?)?fn\s+(?P<name>\w+)')
TESTATTR = re.compile(r'cfg\s*\([^\]]*\btest\b|#\[\s*test\s*\]')


def impl_type(h):
    """(type name or None, is_trait_impl) of an `impl` header (attributes already blanked)."""
    m = re.match(r'\s*(?:unsafe\s+)?impl\b', h)
    rest = h[m.end():]
    rest = re.sub(r'\bwhere\b.*$', '', rest, flags=re.S)
    r = rest.lstrip()
    if r.startswith('<'):
        depth = 0
        for k, ch in enumerate(r):
            if ch == '<':
                depth += 1
            elif ch == '>' and r[k - 1] != '-':
                depth -= 1
                if depth == 0:
                    r = r[k + 1:]
                    break
    depth = 0
    for k, ch in enumerate(r):
        if ch in '<(':
            depth += 1
        elif ch in '>)' and (k == 0 or r[k - 1] != '-'):
            depth -= 1
        elif depth == 0 and re.match(r'\s+for\s', r[k:k + 6]) and ch.isspace():
            return None, True
    mm = re.match(r'\s*(?:dyn\s+)?&?\s*([\w:]+)', r)
    if not mm:
        return None, False
    return mm.group(1).split('::')[-1], False


def parse_crate_file(rel, stem, public_types):
    """The public fns of one src file: dicts with module, type, name, line, has_self."""
    src = rd(rel)
    clean, _ = lex_rust(src)
    fns = []
    stack = [('file', '', False)]     # kind, name, skip
    hstart = 0
    i = 0
    n = len(clean)
    while i < n:
        ch = clean[i]
        if ch in '{;}':
            if ch == '}':
                if len(stack) > 1:
                    stack.pop()
                hstart = i + 1
                i += 1
                continue
            raw_h = clean[hstart:i]
            h, attrs = strip_attrs(raw_h)
            is_test = bool(TESTATTR.search(attrs))
            top = stack[-1]
            if ch == '{':
                hs = h.strip()
                mod = re.match(r'(pub(?:\([^)]*\))?\s+)?mod\s+(\w+)\s*$', hs)
                if PUBFN.match(h) or re.match(r'\s*(?:pub(?:\([^)]*\))?\s+)?(?:const\s+)?(?:unsafe\s+)?(?:async\s+)?fn\s+\w+', h):
                    m = PUBFN.match(h)
                    parent_ok = False
                    mod_path = [s[1] for s in stack if s[0] == 'mod']
                    if m and not is_test and not top[2]:
                        if top[0] in ('file', 'mod'):
                            parent_ok = True
                            tname = None
                        elif top[0] == 'impl' and top[1] in public_types:
                            parent_ok = True
                            tname = top[1]
                    if parent_ok:
                        hm = re.search(r'fn\s+\w+\s*(?:<[^()]*>)?\s*\(\s*(?:&\s*(?:\'\w+\s*)?)?(?:mut\s+)?self\b', h)
                        fns.append(dict(stem=stem, mods=mod_path, type=tname, name=m.group('name'),
                                        line=line_of(clean, hstart + m.start('pub')), has_self=bool(hm),
                                        src=src.split('\n')))
                    stack.append(('fn', '', True))
                elif mod:
                    skip = top[2] or is_test or not mod.group(1) or mod.group(1).strip() != 'pub'
                    stack.append(('mod', mod.group(2), skip))
                elif re.match(r'\s*(?:unsafe\s+)?impl\b', h):
                    t, is_trait = impl_type(h)
                    skip = top[2] or is_test or is_trait or t is None or top[0] not in ('file', 'mod')
                    stack.append(('impl', t, skip))
                else:
                    stack.append(('other', '', True))
            hstart = i + 1
        i += 1
    return fns


def doc_block_above(lines, line):
    """The `///` lines directly above a 1-based line, attributes skipped, joined with spaces."""
    k = line - 2
    docs = []
    while k >= 0:
        s = lines[k].strip()
        if s.startswith('///'):
            docs.append(s[3:].strip())
        elif s.startswith('#[') or s.startswith('#!['):
            pass
        else:
            break
        k -= 1
    return ' '.join(reversed(docs))


REF = re.compile(r'The reference is\s+`([^`]+)`(?:\s+in\s+`([^`]+)`)?((?:\s+and\s+`[^`]+`)*)')


def ref_items(text):
    """Items of the first `The reference is` sentence in text: list of (name, file or None); None if no sentence."""
    m = REF.search(text)
    if not m:
        return None
    items = [(m.group(1), m.group(2))]
    for x in re.findall(r'`([^`]+)`', m.group(3)):
        items.append((x, m.group(2)))
    return items


def all_ref_sentences(text):
    return [ref_items(text[m.start():]) for m in re.finditer(r'The reference is', text)]


def comment_blocks(src, marker):
    """(first line, text) of each run of consecutive lines starting with marker."""
    blocks = []
    cur = []
    start = 0
    for no, ln in enumerate(src.split('\n'), 1):
        s = ln.strip()
        if s.startswith(marker):
            if not cur:
                start = no
            cur.append(s[len(marker):].strip())
        else:
            if cur:
                blocks.append((start, ' '.join(cur)))
            cur = []
    if cur:
        blocks.append((start, ' '.join(cur)))
    return blocks


# ---------------------------------------------------------------------------------------------------------------
# Python references


class PyIndex:
    def __init__(self):
        self.files = {}
        base = defaultdict(list)
        for d, _, fs in os.walk(os.path.join(ROOT, 'models')):
            for f in fs:
                if f.endswith('.py'):
                    rel = os.path.relpath(os.path.join(d, f), ROOT)
                    base[f[:-3]].append(rel)
        self.base = {k: sorted(v, key=lambda r: (0 if '/causal_kernel/' in r else 1, r)) for k, v in base.items()}
        self.defs = {}

    def defs_of(self, rel):
        if rel not in self.defs:
            d = {}
            top = {}
            for no, ln in enumerate(rd(rel).split('\n'), 1):
                m = re.match(r'(\s*)(?:async\s+)?(?:def|class)\s+(\w+)', ln)
                if m:
                    if not m.group(1) and m.group(2) not in top:
                        top[m.group(2)] = no
                    d.setdefault(m.group(2), no)
            d.update(top)
            self.defs[rel] = d
        return self.defs[rel]

    def resolve(self, name, file):
        """(text, ok, file_only) for one item."""
        if file:
            rel = file.strip()
            if not os.path.isfile(os.path.join(ROOT, rel)):
                return '%s in %s (missing)' % (name, rel), False, False
            fn = name.split('.')[-1]
            ln = self.defs_of(rel).get(fn)
            if ln:
                return '%s:%d:%s' % (rel, ln, fn), True, False
            return '%s:?:%s (missing)' % (rel, fn), False, False
        if name.endswith('.py') or '/' in name:
            if os.path.isfile(os.path.join(ROOT, name)):
                return name, True, True
            return name + ' (missing)', False, False
        if '.' in name:
            mod, fn = name.split('.')[0], name.split('.')[-1]
            cands = self.base.get(mod)
            if not cands:
                return name + ' (missing)', False, False
            rel = cands[0]
            ln = self.defs_of(rel).get(fn)
            if ln:
                return '%s:%d:%s' % (rel, ln, fn), True, False
            return name + ' (missing)', False, False
        hits = [(r, self.defs_of(r)[name]) for rs in self.base.values() for r in rs if name in self.defs_of(r)]
        if len(hits) == 1:
            return '%s:%d:%s' % (hits[0][0], hits[0][1], name), True, False
        return name + ' (missing)', False, False

    def resolve_all(self, items):
        texts, oks, only = [], [], []
        for name, file in items:
            t, ok, fo = self.resolve(name, file)
            texts.append(t)
            oks.append(ok)
            only.append(fo)
        status = 'missing' if not all(oks) else ('module-only' if any(only) else 'ok')
        return '; '.join(texts), status


# ---------------------------------------------------------------------------------------------------------------
# Lean


def parse_lean():
    decls = []
    stems = []
    d = os.path.join(ROOT, 'proofs')
    for f in sorted(os.listdir(d)):
        if not f.endswith('.lean'):
            continue
        stems.append(f[:-5])
        src = rd('proofs/' + f)
        out = list(src)
        i, n, depth = 0, len(src), 0
        while i < n:
            if src.startswith('/-', i):
                depth += 1
                j = i + 2
                while j < n and depth:
                    if src.startswith('/-', j):
                        depth += 1
                        j += 2
                    elif src.startswith('-/', j):
                        depth -= 1
                        j += 2
                    else:
                        j += 1
                for k in range(i, j):
                    if out[k] != '\n':
                        out[k] = ' '
                i = j
            elif src.startswith('--', i):
                j = src.find('\n', i)
                j = n if j < 0 else j
                for k in range(i, j):
                    out[k] = ' '
                i = j
            else:
                i += 1
        stack = []
        for no, ln in enumerate(''.join(out).split('\n'), 1):
            m = re.match(r'\s*namespace\s+([\w.\']+)', ln)
            if m:
                stack.append(('ns', m.group(1)))
                continue
            m = re.match(r'\s*section\b\s*([\w.\']*)', ln)
            if m:
                stack.append(('sec', m.group(1)))
                continue
            m = re.match(r'\s*end\b\s*([\w.\']*)\s*$', ln)
            if m and stack:
                stack.pop()
                continue
            m = re.match(r'\s*(?:@\[[^\]]*\]\s*)*(?:(?:private|protected|noncomputable|partial|unsafe)\s+)*'
                         r'(theorem|lemma|def|abbrev|structure|inductive|instance|axiom|opaque)\s+([^\s:({\[]+)', ln)
            if m:
                ns = []
                for k, nm in stack:
                    if k == 'ns':
                        ns += nm.split('.')
                path = ns + m.group(2).split('.')
                disp = path[1:] if path and path[0] == 'Kernel' else path
                decls.append(dict(file=f, stem=f[:-5], line=no, path=path, disp='.'.join(disp)))
    return decls, stems


def resolve_lean(tok, hint, decls, stems):
    parts = tok.split('.')
    hits = []
    for dd in decls:
        p = dd['path']
        if p[-len(parts):] == parts or (parts[0] == dd['stem'] and len(parts) > 1 and p[-(len(parts) - 1):] == parts[1:]):
            hits.append(dd)
    if hint:
        hits = [h for h in hits if h['stem'] == hint]
    if hits:
        return ['%s:%d:%s' % (h['file'], h['line'], h['disp']) for h in hits]
    if not hint and tok in stems:
        return [tok + '.lean']
    return [tok + ' (unresolved)']


def lean_cell(cell, decls, stems):
    """(text, has_theorem)."""
    c = cell.strip()
    if not c:
        return '', False
    toks = re.findall(r'`[^`]+`|\(\w+\)', c)
    first_tick = c.find('`')
    names = [t[1:-1] for t in toks if t[0] == '`']
    prose = (first_tick != 0 or c.startswith('no theorem')
             or any('::' in x for x in names) or not names
             or not all(re.match(r"^[A-Za-z_][\w.']*$", x) for x in names))
    if prose:
        return '(prose) ' + c.replace('`', ''), False
    out, pending = [], []
    for t in toks:
        if t[0] == '`':
            pending.append(t[1:-1])
        else:
            w = t[1:-1]
            if w in stems:
                for p in pending:
                    out.extend(resolve_lean(p, w, decls, stems))
                pending = []
    for p in pending:
        out.extend(resolve_lean(p, None, decls, stems))
    return '; '.join(out), True


def tla_cell(cell):
    def sub(m):
        name = m.group(1)
        if os.path.isfile(os.path.join(ROOT, 'models/tla/%s.tla' % name)):
            return 'models/tla/%s.tla' % name
        return name
    return re.sub(r'`([A-Za-z_]\w*)`', sub, cell.strip()).replace('`', '')


def split_row(line):
    cells, cur, tick = [], [], False
    for ch in line.strip().strip('|') if False else line.strip()[1:-1]:
        if ch == '`':
            tick = not tick
        if ch == '|' and not tick:
            cells.append(''.join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    cells.append(''.join(cur).strip())
    return cells


def parse_gaps():
    lines = rd(CRATE + '/FORMAL_GAPS.md').split('\n')
    k = next(i for i, l in enumerate(lines) if l.startswith('| Function | Lean | TLA+ | Class |'))
    rows = []
    k += 2
    while k < len(lines) and lines[k].startswith('|'):
        rows.append(split_row(lines[k]))
        k += 1
    return [r for r in rows if len(r) == 4]


def strip_parens(cell):
    """Remove (...) groups of the Function cell, except a group right after a type name (an initial capital)."""
    out = []
    i = 0
    prev_type = False
    while i < len(cell):
        ch = cell[i]
        if ch == '(':
            depth = 0
            j = i
            tick = False
            while j < len(cell):
                if cell[j] == '`':
                    tick = not tick
                if not tick:
                    if cell[j] == '(':
                        depth += 1
                    elif cell[j] == ')':
                        depth -= 1
                        if depth == 0:
                            break
                j += 1
            if prev_type:
                out.append(cell[i:j + 1])
            i = j + 1
            continue
        if ch == '`':
            j = cell.find('`', i + 1)
            span = cell[i:j + 1]
            out.append(span)
            last = span[1:-1].split('::')[-1]
            prev_type = bool(last[:1].isupper()) and bool(re.match(r'^[A-Z][A-Za-z0-9]*$', last)) and last != last.upper()
            i = j + 1
            continue
        if not ch.isspace() and ch not in ',;':
            prev_type = False if ch not in ' ' else prev_type
        out.append(ch)
        i += 1
    return ''.join(out)


def map_gaps(rows, ids, modules):
    """function id -> (row index, span index). Also returns the names that matched nothing."""
    best = {}
    unmatched = []
    types = {i.split('::')[-2] for i in ids if i.count('::') >= 2}
    for ri, (fcell, lean, tla, cls) in enumerate(rows):
        spans = re.findall(r'`([^`]*)`', strip_parens(fcell))
        cmod, ctype = None, None
        for si, sp in enumerate(spans):
            if not re.match(r'^[A-Za-z_]\w*(::[A-Za-z_]\w*)*$', sp):
                continue
            p = sp.split('::')
            found = None
            if len(p) >= 3:
                cmod, ctype = p[0], p[1]
                found = '::'.join(p) if '::'.join(p) in ids else None
            elif len(p) == 2:
                a, b = p
                if a in modules and '::'.join(p) in ids:
                    cmod, ctype, found = a, None, '::'.join(p)
                elif a in modules and b in types:
                    cmod, ctype = a, b
                    continue
                elif a[:1].isupper() and cmod:
                    cand = '%s::%s::%s' % (cmod, a, b)
                    ctype = a
                    found = cand if cand in ids else None
                else:
                    cand = None
            else:
                b = p[0]
                if b in types and cmod and any(i.startswith('%s::%s::' % (cmod, b)) for i in ids):
                    ctype = b
                    continue
                for cand in (('%s::%s::%s' % (cmod, ctype, b)) if ctype else None, '%s::%s' % (cmod, b) if cmod else None):
                    if cand and cand in ids:
                        found = cand
                        break
            if found:
                if found not in best or si < best[found][1]:
                    best[found] = (ri, si)
            else:
                unmatched.append((sp, ri))
    return best, unmatched


# ---------------------------------------------------------------------------------------------------------------
# fixtures -> check modules (tools/kernel_fixtures.py)


STDLIB = {'json', 'random', 'os', 'sys', 'itertools', 'collections', 'math', 'hashlib', 'functools', 're', 'copy',
          'subprocess', 'argparse', 'time', 'struct', 'binascii', 'string', 'textwrap'}


def fixture_map():
    tree = ast.parse(rd('tools/kernel_fixtures.py'))
    funcs = {f.name: f for f in tree.body if isinstance(f, ast.FunctionDef)}

    def imports(fn):
        out = {}
        for nd in ast.walk(fn):
            if isinstance(nd, ast.Import):
                for a in nd.names:
                    out[a.asname or a.name] = a.name
            elif isinstance(nd, ast.ImportFrom) and nd.module:
                out[nd.module] = nd.module
        return out

    def mods_of(fname, seen):
        if fname in seen or fname not in funcs:
            return set()
        seen.add(fname)
        fn = funcs[fname]
        res = set(imports(fn).values())
        for nd in ast.walk(fn):
            if isinstance(nd, ast.Call) and isinstance(nd.func, ast.Name):
                res |= mods_of(nd.func.id, seen)
        return res

    main = funcs['main']
    imp_main = imports(main)
    assigns = {}
    out = {}
    stmts = [nd for nd in ast.walk(main)]
    for nd in sorted((x for x in stmts if hasattr(x, 'lineno')), key=lambda x: (x.lineno, x.col_offset)):
        if isinstance(nd, ast.Assign) and len(nd.targets) == 1 and isinstance(nd.targets[0], ast.Name):
            assigns[nd.targets[0].id] = nd.value
        if isinstance(nd, ast.Call) and isinstance(nd.func, ast.Name) and nd.func.id == 'dump' and len(nd.args) >= 2 \
                and isinstance(nd.args[0], ast.Constant) and isinstance(nd.args[0].value, str):
            name = os.path.basename(nd.args[0].value)
            expr = nd.args[1]
            if isinstance(expr, ast.Name) and expr.id in assigns:
                expr = assigns[expr.id]
            mods = set()
            for sub in ast.walk(expr):
                if isinstance(sub, ast.Call):
                    if isinstance(sub.func, ast.Name):
                        direct = {m for m in (imports(funcs[sub.func.id]).values() if sub.func.id in funcs else ())
                                  if m not in STDLIB}
                        mods |= direct or mods_of(sub.func.id, set())
                    elif isinstance(sub.func, ast.Attribute) and isinstance(sub.func.value, ast.Name):
                        al = sub.func.value.id
                        if al in imp_main:
                            mods.add(imp_main[al])
            mods = {m for m in mods if m not in STDLIB}
            chk = sorted(m for m in mods if m.startswith('check_'))
            use = chk or sorted(mods)
            out[name] = '+'.join(m + '.py' for m in use) if use else None
    return out


# ---------------------------------------------------------------------------------------------------------------
# tests


STD_METHODS = set('''len get iter new contains insert push remove is_empty keys values clone first last count sum min max
map filter find next take join split sort extend entry pop union intersection difference contains_key into_iter as_str
to_string borrow get_mut cmp eq hash default from into iter_mut retain drain append clear is_some is_none unwrap expect
ok err fold any all position collect rev zip chain cloned copied'''.split())


def parse_use_tree(s):
    """Items of a `use` path tree (text after `use`): list of (path list, alias, glob)."""
    s = re.sub(r'\s+', ' ', s.strip())
    pos = 0
    res = []

    def parse(prefix):
        nonlocal pos
        while pos < len(s):
            while pos < len(s) and s[pos] in ' ,':
                pos += 1
            if pos >= len(s) or s[pos] == '}':
                return
            m = re.match(r'[A-Za-z_]\w*|\*|\{', s[pos:])
            if not m:
                pos += 1
                continue
            seg = m.group(0)
            if seg == '{':
                pos += 1
                parse(prefix)
                if pos < len(s) and s[pos] == '}':
                    pos += 1
                return_after = True
                continue
            pos += len(seg)
            path = prefix + [seg]
            if s[pos:pos + 2] == '::':
                pos += 2
                if s[pos:pos + 1] == '{':
                    pos += 1
                    parse(path)
                    if pos < len(s) and s[pos] == '}':
                        pos += 1
                elif s[pos:pos + 1] == '*':
                    pos += 1
                    res.append((path, None, True))
                else:
                    sub_start = pos
                    # continue the path
                    while True:
                        m2 = re.match(r'([A-Za-z_]\w*)', s[pos:])
                        if not m2:
                            break
                        path = path + [m2.group(1)]
                        pos += len(m2.group(1))
                        if s[pos:pos + 2] == '::':
                            pos += 2
                            if s[pos:pos + 1] == '{':
                                pos += 1
                                parse(path)
                                if pos < len(s) and s[pos] == '}':
                                    pos += 1
                                path = None
                                break
                            if s[pos:pos + 1] == '*':
                                pos += 1
                                res.append((path, None, True))
                                path = None
                                break
                            continue
                        break
                    if path is None:
                        continue
                    am = re.match(r'\s+as\s+(\w+)', s[pos:])
                    alias = None
                    if am:
                        alias = am.group(1)
                        pos += am.end()
                    res.append((path, alias, False))
            else:
                am = re.match(r'\s+as\s+(\w+)', s[pos:])
                alias = None
                if am:
                    alias = am.group(1)
                    pos += am.end()
                res.append((path, alias, False))

    parse([])
    return res


class TestFile:
    def __init__(self, rel, stems, lib_fns, fixture_names):
        self.rel = rel
        src = rd(rel)
        self.clean, self.lits = lex_rust(src)
        self.src = src
        self.stems = stems
        self.mod_alias = {}      # local -> module
        self.items = {}          # local -> (module, name)
        self.globs = set()
        self.full_paths = set()
        for m in re.finditer(r'\buse\s+(ciris_kernel\b[^;]*);', self.clean):
            for path, alias, glob in parse_use_tree(m.group(1)):
                if path[0] != 'ciris_kernel':
                    continue
                p = path[1:]
                if glob and len(p) == 1 and p[0] in stems:
                    self.globs.add(p[0])
                elif len(p) == 1 and p[0] in stems and not glob:
                    self.mod_alias[alias or p[0]] = p[0]
                elif len(p) == 1 and not glob and p[0] in lib_fns:
                    self.items[alias or p[0]] = ('lib', p[0])
                elif len(p) == 2 and p[0] in stems and not glob:
                    if p[1] == 'self':
                        self.mod_alias[alias or p[0]] = p[0]
                    else:
                        self.items[alias or p[1]] = (p[0], p[1])
        for m in re.finditer(r'\bciris_kernel::(\w+)::(\w+)', self.clean):
            self.full_paths.add((m.group(1), m.group(2)))
        self.fns = self._fns()
        self.fixture_names = fixture_names
        # string literals per fn
        for f in self.fns.values():
            f['lits'] = [l for l in self.lits if f['a'] <= l[0] < f['b']]
        self.defined = set(self.fns)
        self.calls_fn = {}
        for k, f in self.fns.items():
            body = self.clean[f['a']:f['b']]
            self.calls_fn[k] = {c for c in self.defined if c != k and re.search(r'(?<![\w.:])%s\s*\(' % re.escape(c), body)}

    def _fns(self):
        res = {}
        c = self.clean
        for m in re.finditer(r'\bfn\s+(\w+)', c):
            j = m.end()
            while j < len(c) and c[j] != '(':
                j += 1
            depth = 0
            while j < len(c):
                if c[j] == '(':
                    depth += 1
                elif c[j] == ')':
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            k = j
            while k < len(c) and c[k] not in '{;':
                k += 1
            if k >= len(c) or c[k] == ';':
                continue
            depth, e = 0, k
            while e < len(c):
                if c[e] == '{':
                    depth += 1
                elif c[e] == '}':
                    depth -= 1
                    if depth == 0:
                        break
                e += 1
            name = m.group(1)
            if name not in res or (e - k) > (res[name]['b'] - res[name]['a']):
                res[name] = dict(a=k, b=e)
        return res

    def closure(self, name):
        seen, todo = set(), [name]
        while todo:
            x = todo.pop()
            if x in seen:
                continue
            seen.add(x)
            todo.extend(self.calls_fn.get(x, ()))
        return seen

    def reports(self, name):
        """(exact names, prefixes) of the report(...) calls in the body of fn `name`."""
        f = self.fns[name]
        body = self.clean[f['a']:f['b']]
        exact, prefixes = [], []
        for m in re.finditer(r'(?<![\w.:])report\s*\(', body):
            pos = f['a'] + m.end()
            rest = self.src[pos:pos + 400]
            lit = next((l for l in f['lits'] if l[0] >= pos), None)
            if lit is None:
                continue
            between = self.src[pos:lit[0] - 1]
            if re.fullmatch(r'\s*', between):
                exact.append(unescape(lit[2]))
            elif re.fullmatch(r'\s*&?\s*format!\s*\(\s*', between):
                s = unescape(lit[2])
                prefixes.append(re.split(r'\{', s)[0])
        return exact, prefixes

    def calls(self, fn_ids_by_key, body):
        pass

    def imports_type(self, mod, typ):
        if (mod, typ) in self.items.values():
            return True
        if mod in self.globs or (mod, typ) in self.full_paths:
            return True
        for al, md in self.mod_alias.items():
            if md == mod and re.search(r'(?<![\w:])%s::%s\b' % (re.escape(al), typ), self.clean):
                return True
        return False

    def call_match(self, fn, body):
        mod, typ, name = fn['stem'], fn['type'], fn['name']
        mods = fn['mods']
        if mods:
            return False       # inline pub mod: path would be deeper than the imports parsed
        ne = re.escape(name)
        tail = r'\s*(?:::\s*<[^()]*?>)?\s*\('
        if typ is None:
            pats = []
            if mod == 'lib':
                pats.append(r'(?<![\w:])ciris_kernel::%s%s' % (ne, tail))
            else:
                pats.append(r'(?<![\w:])ciris_kernel::%s::%s%s' % (mod, ne, tail))
                for al, md in self.mod_alias.items():
                    if md == mod:
                        pats.append(r'(?<![\w:])%s::%s%s' % (re.escape(al), ne, tail))
            locs = [l for l, it in self.items.items() if it == (mod, name)]
            if mod in self.globs:
                locs.append(name)
            for l in locs:
                if l in self.fns:
                    continue
                pats.append(r'(?<![\w:.])%s%s' % (re.escape(l), tail))
            return any(re.search(p, body) for p in pats)
        if not self.imports_type(mod, typ):
            return False
        pats = []
        locs = [l for l, it in self.items.items() if it == (mod, typ)]
        if mod in self.globs:
            locs.append(typ)
        for l in locs:
            pats.append(r'(?<![\w:])%s::%s%s' % (re.escape(l), ne, tail))
        pats.append(r'(?<![\w:])ciris_kernel::%s::%s::%s%s' % (mod, typ, ne, tail))
        for al, md in self.mod_alias.items():
            if md == mod:
                pats.append(r'(?<![\w:])%s::%s::%s%s' % (re.escape(al), typ, ne, tail))
        if fn['has_self'] and name not in STD_METHODS:
            pats.append(r'\.\s*%s%s' % (ne, tail))
        return any(re.search(p, body) for p in pats)


# ---------------------------------------------------------------------------------------------------------------
# the table


def build():
    src_dir = os.path.join(ROOT, CRATE, 'src')
    files = sorted(f for f in os.listdir(src_dir) if f.endswith('.rs') and not f.endswith('_table.rs'))
    stems = {f[:-3] for f in files}
    public_types = set()
    for f in files:
        clean, _ = lex_rust(rd('%s/src/%s' % (CRATE, f)))
        public_types |= set(re.findall(r'\bpub\s+(?:struct|enum|union|type)\s+(\w+)', clean))
    fns = []
    for f in files:
        fns += parse_crate_file('%s/src/%s' % (CRATE, f), f[:-3], public_types)
    lib_fns = {x['name'] for x in fns if x['stem'] == 'lib' and x['type'] is None}
    for x in fns:
        parts = [x['stem']] + x['mods'] + ([x['type']] if x['type'] else []) + [x['name']]
        x['id'] = '::'.join(parts)
    ids = {x['id'] for x in fns}

    # python references
    py = PyIndex()
    mod_ref = {}
    all_refs = []          # (file, line, item text, status) of every reference in every doc comment, for --orphans
    for f in sorted(os.listdir(src_dir)) + ['seat/' + g for g in sorted(os.listdir(os.path.join(src_dir, 'seat')))]:
        if not f.endswith('.rs') or f.endswith('_table.rs'):
            continue
        s = rd('%s/src/%s' % (CRATE, f))
        for mk in ('//!', '///'):
            for line, text in comment_blocks(s, mk):
                for items in all_ref_sentences(text):
                    if items:
                        t, st = py.resolve_all(items)
                        all_refs.append(('%s/src/%s:%d' % (CRATE, f, line), t, st))
        if f.endswith('_table.rs') or '/' in f:
            continue
        for line, text in comment_blocks(s, '//!'):
            it = ref_items(text)
            if it:
                mod_ref[f[:-3]] = it
                break

    for x in fns:
        lines = x.pop('src')
        doc = doc_block_above(lines, x['line'])
        it = ref_items(doc)
        if it:
            x['reference'], x['rstatus'] = py.resolve_all(it)
        elif x['stem'] in mod_ref:
            t, st = py.resolve_all(mod_ref[x['stem']])
            x['reference'] = 'module: ' + t
            x['rstatus'] = 'missing' if st == 'missing' else 'module-only'
        else:
            x['reference'], x['rstatus'] = '', 'none'

    # FORMAL_GAPS.md
    decls, lean_stems = parse_lean()
    rows = parse_gaps()
    best, unmatched = map_gaps(rows, ids, stems)
    for x in fns:
        if x['id'] in best:
            fcell, lean, tla, cls = rows[best[x['id']][0]]
            x['lean'], x['has_lean'] = lean_cell(lean, decls, lean_stems)
            x['tla'] = tla_cell(tla)
            x['class'] = cls
        else:
            x['lean'], x['has_lean'], x['tla'], x['class'] = '', False, '', 'unlisted'

    # runs and tests
    runs = [l.rstrip('\n') for l in rd('tools/kernel_conformance_runs.txt').split('\n') if l.strip() and not l.startswith('#')]
    runs_set = set(runs)
    fx_map = fixture_map()
    fx_dirs = set()
    for d in ('tests/fixtures', 'tests/vectors'):
        p = os.path.join(ROOT, CRATE, d)
        if os.path.isdir(p):
            fx_dirs |= set(os.listdir(p))
    tdir = os.path.join(ROOT, CRATE, 'tests')
    tfiles = sorted(f for f in os.listdir(tdir) if f.endswith('.rs'))
    produced_exact, produced_prefix, not_listed = set(), [], []
    tests = {}
    for tf in tfiles:
        t = TestFile('%s/tests/%s' % (CRATE, tf), stems, lib_fns, fx_map)
        tests[tf] = t
        for k in t.fns:
            ex, pre = t.reports(k)
            produced_exact |= set(ex)
            produced_prefix += pre
            for e in ex:
                if e not in runs_set:
                    not_listed.append('%s: %s' % (tf, e))
            for p_ in pre:
                if not any(r.startswith(p_) for r in runs):
                    not_listed.append('%s: %s{...}' % (tf, p_))

    for x in fns:
        tl, rs, fx = set(), set(), set()
        for tf, t in tests.items():
            hit_fns = [k for k, f in t.fns.items() if t.call_match(x, t.clean[f['a']:f['b']])]
            if not hit_fns:
                continue
            tl.add(tf)
            for k in t.fns:
                clo = t.closure(k)
                if not (clo & set(hit_fns)):
                    continue
                ex, pre = t.reports(k)
                for e in ex:
                    if e in runs_set:
                        rs.add(e)
                for p_ in pre:
                    if p_:
                        rs |= {r for r in runs if r.startswith(p_)}
                for c in clo:
                    for l in t.fns[c]['lits']:
                        v = unescape(l[2])
                        b = os.path.basename(v)
                        if b.endswith('.json') and (b in fx_dirs or b in fx_map):
                            fx.add(b)
        x['tests'] = '; '.join(sorted(tl))
        x['runs'] = '; '.join(sorted(rs))
        x['fixtures'] = '; '.join('%s<-%s' % (b, fx_map.get(b) or 'unmapped') for b in sorted(fx))

    fns.sort(key=lambda x: (x['stem'], x['name'], x['type'] or '', x['line']))
    orphan_runs = [r for r in runs if r not in produced_exact and not any(r.startswith(p_) for p_ in produced_prefix if p_)]
    bad_refs = [(w, t) for (w, t, st) in all_refs if st == 'missing']
    return fns, dict(unmatched=unmatched, rows=rows, orphan_runs=orphan_runs, bad_refs=bad_refs, not_listed=not_listed)


def cell(s):
    return re.sub(r'[\t\r\n]+', ' ', s)


def render(fns):
    out = ['\t'.join(HEADER)]
    for x in fns:
        row = [x['id'], '%s/src/%s.rs:%d' % (CRATE, x['stem'], x['line']), x['reference'], x['rstatus'], x['lean'],
               x['tla'], x['class'], x['tests'], x['runs'], x['fixtures']]
        out.append('\t'.join(cell(c) for c in row))
    return '\n'.join(out) + '\n'


def summary(fns):
    n = len(fns)
    ref = sum(1 for x in fns if x['rstatus'] == 'ok')
    lean = sum(1 for x in fns if x['has_lean'])
    run = sum(1 for x in fns if x['runs'])
    none = sum(1 for x in fns if x['rstatus'] != 'ok' and not x['has_lean'] and not x['runs'])
    return '%d functions (%d with a function-level reference, %d with a Lean theorem, %d with at least one run, ' \
           '%d with none of the three)' % (n, ref, lean, run, none)


def main():
    args = sys.argv[1:]
    fns, info = build()
    text = render(fns)
    if '--orphans' in args:
        names = [(sp, rows_i) for sp, rows_i in info['unmatched']]
        print('FORMAL_GAPS.md names that match no pub fn in the crate (%d):' % len(names))
        for sp, ri in names:
            print('  row %d (%s): %s' % (ri + 1, info['rows'][ri][0][:40].replace('`', ''), sp))
        print('conformance runs no test file reports (%d):' % len(info['orphan_runs']))
        for r in info['orphan_runs']:
            print('  ' + r)
        print('Python references that do not exist (%d):' % len(info['bad_refs']))
        for w, t in info['bad_refs']:
            print('  %s: %s' % (w, t))
        print('report names in test files that are not on tools/kernel_conformance_runs.txt (%d):' % len(info['not_listed']))
        for r in info['not_listed']:
            print('  ' + r)
        return 0
    if '--check' in args:
        try:
            cur = open(OUT, encoding='utf-8', newline='').read()
        except FileNotFoundError:
            cur = None
        if cur != text:
            print('ties_table: data/ties.tsv differs from what tools/ties_table.py generates; run it and commit the file')
            return 1
        print('ties_table: ok: ' + summary(fns))
        return 0
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        f.write(text)
    print('ties_table: ' + summary(fns))
    return 0


if __name__ == '__main__':
    sys.exit(main())
