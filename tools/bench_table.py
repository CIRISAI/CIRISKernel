#!/usr/bin/env python3
"""
bench_table.py: criterion 4 of the 1.0 freeze, "a bench for every costly function".

  --check          fail where a public function of the costly kind has no line in evidence/bench.tsv and no stated reason in
                   evidence/bench_exceptions.tsv (and where either file names a function that is not in the source)
  --fill OUT       write evidence/bench.tsv from the BENCH lines in OUT (the output of
                   `cargo test --release --test cost -- --ignored --nocapture`), with the date and the machine
  --init-exceptions  append a line to evidence/bench_exceptions.tsv for each function with neither (a reason to be read and edited)

The costly kind: a public function of crates/ciris-kernel/src whose parameters take a `Concluded`, a `Past`, a `Seats` or a slice of
rows (`&[R]`, `&[&R]`, `&[G]`, `&[&G]`): what a host calls per row or per read. A function is named `module::name` (the file's module,
then the function; a method is named by its method and its file, so two methods of one file with one name are one line).
The bench's own function column may say `module::Type::name`; it is read by its first and last parts.
"""
import datetime
import glob
import os
import platform
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "crates/ciris-kernel/src")
BENCH = os.path.join(ROOT, "evidence/bench.tsv")
EXC = os.path.join(ROOT, "evidence/bench_exceptions.tsv")
HEAD = "function\tshape\tsizes_ms\tgrowth\tdate\tmachine\n"
SIG = re.compile(r"\n[ \t]*pub fn (\w+)\s*(?:<[^{;]*?>)?\s*\(([^{;]*?)\)\s*(?:->[^{;]*)?[{;]", re.S)
KIND = re.compile(r"Concluded<|Past\b|Seats<|&\[&?(?:'\w+ )?[RG]\]")


def module_of(path):
    rel = os.path.relpath(path, SRC)[:-3]
    return rel.replace(os.sep, "::")


def costly():
    out = {}
    for f in sorted(glob.glob(SRC + "/**/*.rs", recursive=True)):
        mod = module_of(f)
        s = open(f).read()
        # a test module's functions are no host's
        cut = s.find("\n#[cfg(test)]")
        if cut >= 0:
            s = s[:cut]
        for m in SIG.finditer(s):
            if KIND.search(m.group(2)):
                out.setdefault(mod + "::" + m.group(1), f)
    return out


def key(name):
    parts = name.split("::")
    return parts[0] + "::" + parts[-1] if len(parts) > 2 else name


def read_tsv(path):
    if not os.path.exists(path):
        return []
    rows = [l.rstrip("\n").split("\t") for l in open(path) if l.strip()]
    return rows[1:] if rows and rows[0][0] == "function" else rows


def fill(out):
    lines = []
    date = datetime.date.today().isoformat()
    machine = "%s %s, %s cores" % (platform.system(), platform.machine(), os.cpu_count())
    for l in open(out):
        if l.startswith("BENCH\t"):
            _, fn, shape, times, growth = l.rstrip("\n").split("\t")
            lines.append("\t".join([fn, shape, times, growth, date, machine]))
    open(BENCH, "w").write(HEAD + "\n".join(lines) + "\n")
    print("bench_table: wrote %s: %d lines" % (os.path.relpath(BENCH, ROOT), len(lines)))


def check():
    c = costly()
    benched = {key(r[0].split(" (")[0]) for r in read_tsv(BENCH)}
    excused = {r[0]: r[1] if len(r) > 1 else "" for r in read_tsv(EXC)}
    bad = []
    for name, f in c.items():
        if name not in benched and name not in excused:
            bad.append("%s (%s) has no line in evidence/bench.tsv and no reason in evidence/bench_exceptions.tsv" % (name, os.path.relpath(f, ROOT)))
    for name, why in excused.items():
        if name not in c:
            bad.append("evidence/bench_exceptions.tsv names %s, which is no public function of the costly kind" % name)
        elif not why.strip():
            bad.append("evidence/bench_exceptions.tsv: %s has no reason" % name)
        elif name in benched:
            bad.append("%s is benched and also excused: drop the exception" % name)
    for name in benched:
        if name.split("::")[0] in {k.split("::")[0] for k in c} and name not in c and name.count("::") == 1:
            # a benched function that is not of the costly kind (a bench of any public function is allowed)
            pass
    if bad:
        print("bench_table --check: FAILED")
        for b in bad:
            print(" - " + b)
        return 1
    print("bench_table --check: ok (%d costly public functions: %d benched, %d excused with a reason)"
          % (len(c), len([n for n in c if n in benched]), len([n for n in c if n in excused])))
    return 0


def init_exceptions():
    c = costly()
    benched = {key(r[0].split(" (")[0]) for r in read_tsv(BENCH)}
    have = {r[0] for r in read_tsv(EXC)}
    add = [n for n in c if n not in benched and n not in have]
    if not os.path.exists(EXC):
        open(EXC, "w").write("function\treason\n")
    with open(EXC, "a") as f:
        for n in add:
            mod = n.split("::")[0]
            f.write("%s\t%s\n" % (n, REASONS.get(mod, DEFAULT)))
    print("bench_table: added %d exceptions" % len(add))


DEFAULT = "not benched yet: no generator of its worst case in tests/cost.rs; it is a read over rows whose cost is that of the rows it reads"
REASONS = {
    "seat": "not benched separately: a read through a Concluded, so its cost is that of layers::conclude and the seat reading over the same rows (tests/cost.rs, a chain of lone admissions); the device list with n changes (CIRISKernel#203) has no generator yet",
    "window": "not benched separately: a read through a Concluded over the window rows; the chain of lone admissions in tests/cost.rs reads window::lone_admission",
    "key_end": "not benched yet: a per-key read of its key records; no generator of many key ends in tests/cost.rs",
    "mls": "not benched yet: a read of the rows of one room's commits; no generator of a long commit chain in tests/cost.rs",
    "consent": "not benched yet: a read of the consent rows of one person; no generator of many grants in tests/cost.rs",
    "moderation": "not benched yet: a read over the reports of one room; no generator of n ballots in tests/cost.rs",
    "blob": "not benched yet: a read over the holding claims of one file; no generator of many claims in tests/cost.rs",
}

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--check"]:
        sys.exit(check())
    if a[:1] == ["--fill"] and len(a) == 2:
        fill(a[1])
    elif a[:1] == ["--init-exceptions"]:
        init_exceptions()
    else:
        print(__doc__)
        sys.exit(2)
