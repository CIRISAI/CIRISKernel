#!/usr/bin/env python3
"""
cc_impl.py: the kernel's evidence manifest for the Constitution, `evidence/cc_impl.tsv` (CIRISKernel#184).

One row for each (Constitution section, kernel function) where the function's own doc comment cites the section
("CC 4.5.13"), tied to the claims the Constitution's register holds at that section, and one row for each test file
that calls the function. The function list, the model reference, the runs and the tests come from `data/ties.tsv`
(`tools/ties_table.py`); this tool adds the CC numbers read from the doc comments and the span hash of each function.

Columns (tab separated, header row, UTF-8, "\\n" line ends, no quoting):
    decimal_id     the Constitution section the doc comment cites
    claim_id       a claim of `constitution/claims.tsv` at that section, or `-` where the register holds none
    repo           CIRISKernel
    path#symbol    `crates/ciris-kernel/src/<file>.rs#<name>` or `#<Type>::<name>`; for a test row the test file and the
                   function it calls
    crate@version  ciris-kernel@<version of crates/ciris-kernel/Cargo.toml>
    span_sha256    SHA-256 of the item's own text, from `fn` to its closing `}` or `;` (doc comments, attributes and
                   `pub` excluded; CRLF read as LF); empty on a test row
    kind           impl | test
    model          the Python reference (`models/causal_kernel/file.py:LINE:function`), empty if none
    check          the check and run the conformance list names for the function, empty if none
    status         cited: the function's own doc comment names the section. It does NOT say the paragraph was read
                   against the function: that reading is the register's and the maintainers'.

A kernel row shows that a rule is decided right for the facts a host hands in. It does not show that a host asks.

    python3 -I tools/cc_impl.py --gen --claims PATH   write evidence/cc_impl.tsv (PATH: claims.tsv of the Constitution)
    python3 -I tools/cc_impl.py --check               exit 1 where a row's function or test file no longer exists, or
                                                      its span hash differs, or the file differs from a re-generation
                                                      (the claims column is kept from the file, not re-read)
"""
import functools
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import ties_table as T  # noqa: E402

OUT = os.path.join(ROOT, 'evidence/cc_impl.tsv')
HEADER = ['decimal_id', 'claim_id', 'repo', 'path#symbol', 'crate@version', 'span_sha256', 'kind', 'model', 'check', 'status']
CCREF = re.compile(r'\bCC\s+(\d+(?:\.\d+)*)')


def crate_version():
    for l in T.rd('crates/ciris-kernel/Cargo.toml').split('\n'):
        m = re.match(r'version\s*=\s*"([^"]+)"', l)
        if m:
            return 'ciris-kernel@' + m.group(1)
    raise SystemExit('no version in Cargo.toml')


@functools.lru_cache(maxsize=None)
def lexed(rel):
    src = T.rd(rel).replace('\r\n', '\n')
    clean, _ = T.lex_rust(src)
    return src, clean


@functools.lru_cache(maxsize=None)
def occurrences(rel, name):
    """Every `pub fn name` of a file, found in the source itself (data/ties.tsv line numbers may be older):
    a list of (line, doc, span hash). The span runs from `fn` to the closing `}` or `;`."""
    src, clean = lexed(rel)
    lines = src.split('\n')
    out = []
    for m in re.finditer(r'\bpub\s+(?:const\s+)?(?:unsafe\s+)?(?:async\s+)?(fn)\s+%s\b' % re.escape(name), clean):
        i = m.start(1)
        depth = 0
        k = i
        while k < len(clean):
            c = clean[k]
            if c in '([':
                depth += 1
            elif c in ')]':
                depth -= 1
            elif depth == 0 and c == ';':
                break
            elif depth == 0 and c == '{':
                d = 0
                while k < len(clean):
                    if clean[k] == '{':
                        d += 1
                    elif clean[k] == '}':
                        d -= 1
                        if d == 0:
                            break
                    k += 1
                break
            k += 1
        line = src[:m.start()].count('\n') + 1
        out.append((line, T.doc_block_above(lines, line), hashlib.sha256(src[i:k + 1].encode('utf-8')).hexdigest()))
    return out


def read_ties():
    rows = []
    lines = T.rd('data/ties.tsv').split('\n')
    hdr = lines[0].split('\t')
    for l in lines[1:]:
        if l:
            rows.append(dict(zip(hdr, l.split('\t'))))
    return rows


def read_claims(path):
    by = {}
    with open(path, encoding='utf-8') as f:
        hdr = f.readline().rstrip('\n').split('\t')
        for l in f:
            r = dict(zip(hdr, l.rstrip('\n').split('\t')))
            by.setdefault(r['decimal_id'], []).append(r['claim_id'])
    return by


def symbol(fid):
    parts = fid.split('::')
    return '::'.join(parts[1:]) if len(parts) > 1 else fid


def generate(claims_path):
    claims = read_claims(claims_path)
    ver = crate_version()
    out = []
    seen = set()
    for r in read_ties():
        rel = r['src'].rsplit(':', 1)[0]
        sym = symbol(r['function'])
        name = sym.split('::')[-1]
        if (rel, sym) in seen:
            continue
        seen.add((rel, sym))
        model = r['reference'] if r['reference_status'] == 'ok' else ''
        check = r['runs']
        for line, doc, h in occurrences(rel, name):
            ids = sorted(set(CCREF.findall(doc)), key=lambda s: [int(x) for x in s.split('.')])
            for d in ids:
                for cid in claims.get(d, ['-']):
                    out.append([d, cid, 'CIRISKernel', '%s#%s' % (rel, sym), ver, h, 'impl', model, check, 'cited'])
                    for t in [x.strip() for x in r['tests'].split(';') if x.strip()]:
                        out.append([d, cid, 'CIRISKernel', 'crates/ciris-kernel/tests/%s#%s' % (t, name), ver, '', 'test', model, check, 'cited'])
    out.sort(key=lambda x: ([int(y) for y in x[0].split('.')], x[1], x[3]))
    return out


def render(rows):
    return '\n'.join('\t'.join(r) for r in [HEADER] + rows) + '\n'


def check():
    path = OUT
    if not os.path.exists(path):
        print('missing', path)
        return 1
    lines = open(path, encoding='utf-8').read().split('\n')
    bad = []
    ver = crate_version()
    for n, l in enumerate(lines[1:], 2):
        if not l:
            continue
        c = l.split('\t')
        rel, _, sym = c[3].partition('#')
        if not os.path.exists(os.path.join(ROOT, rel)):
            bad.append('line %d: %s does not exist' % (n, rel))
            continue
        name = sym.split('::')[-1]
        src = T.rd(rel)
        if c[6] == 'test':
            if not re.search(r'\b%s\b' % re.escape(name), src):
                bad.append('line %d: %s no longer names %s' % (n, rel, name))
            continue
        if not re.search(r'\bfn\s+%s\b' % re.escape(name), src):
            bad.append('line %d: no function %s in %s' % (n, name, rel))
            continue
        if c[4] != ver:
            bad.append('line %d: version %s, crate is %s' % (n, c[4], ver))
        hashes = {h for _, _, h in occurrences(rel, name)}
        if c[5] not in hashes:
            bad.append('line %d: span of %s differs (re-read the claim and regenerate)' % (n, c[3]))
    for b in bad:
        print(b)
    print('cc_impl: %d rows, %d problems' % (len([x for x in lines[1:] if x]), len(bad)))
    return 1 if bad else 0


def main():
    a = sys.argv[1:]
    if '--gen' in a:
        if '--claims' not in a:
            print('--gen needs --claims PATH')
            return 2
        rows = generate(a[a.index('--claims') + 1])
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, 'w', encoding='utf-8') as f:
            f.write(render(rows))
        fns = len({r[3] for r in rows if r[6] == 'impl'})
        print('wrote %d rows, %d functions, %d sections' % (len(rows), fns, len({r[0] for r in rows})))
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
