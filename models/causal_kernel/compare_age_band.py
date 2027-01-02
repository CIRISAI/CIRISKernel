#!/usr/bin/env python3
"""compare_age_band.py: this model (age.py) and the Constitution's own (formal/age_assurance/age_band.py, branch rc26) on the same sets.

It reads every set of up to four age entries (the universe and the ways to take them back are theirs: `run_all`) and every set of up to three guardian
bindings with any step-downs (theirs: `run_guardians`), asks both models the same questions, and prints every difference with the smallest set that
shows it. It also runs their written answers (BANDS, READS, GUARDIANS, ACTS) through this model. It decides nothing: a difference is listed with
the answer whose wording decides it, or with the word "none" (AGE_BANDS.md section 5, "against the Constitution's model").

    python3 -I compare_age_band.py [PATH_TO_age_band.py] [--quick]

PATH defaults to $CIRIS_CONSTITUTION/formal/age_assurance/age_band.py, else ../../../CIRISConstitution/formal/age_assurance/age_band.py.
"""
import importlib.util
import itertools
import multiprocessing
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import age as A  # noqa: E402
import seat as ST  # noqa: E402
import causal_kernel as CK  # noqa: E402

ST.PRESENT.append(False)
AS = frozenset({"w1", "w2", "w3"})


def load(path):
    spec = importlib.util.spec_from_file_location("age_band", path)
    m = importlib.util.module_from_spec(spec)
    sys.modules["age_band"] = m
    spec.loader.exec_module(m)
    return m


def default_path():
    base = os.environ.get("CIRIS_CONSTITUTION") or os.path.join(HERE, "..", "..", "..", "CIRISConstitution")
    return os.path.join(base, "formal", "age_assurance", "age_band.py")


CB = None


def reg(k): return ST.offer("reg" + k, k, k, "registered", k, "self", identity=("user",))


def ward_rows():
    """A standing guardian's binding over T: the ward's own adult raises nothing while it stands."""
    return [reg("T"), reg("Gw"), A.age("gw_a", "w1", "Gw", "provider", "adult", 1),
            ST.offer("bw", "T", "Gw", "owner", "T", "self", ("regT",), cosigners=("Gw",), **A.statements())]


# ---- the band over entries -------------------------------------------------------------------------------------------
def entry_rows(es):
    rows = []
    for e in es:
        if e.level == 0: rows.append(A.age(e.id, "T", "T", "self", e.band, e.at))
        else: rows.append(A.age(e.id, e.signer, "T", "provider" if e.level == 1 else "government", e.band, e.at))
        if e.wd:
            who = "T" if (e.level == 0 or e.wd == "subject") else e.signer
            rows.append(A.retract("x_" + e.id, who, e.id, 999))
    return rows


def mine_entries(es, ward):
    rows = [reg("T")] + entry_rows(es) + (ward_rows()[1:] if ward else [])
    S = A.arrived(rows)
    b = A.band_of(S, "T", AS)
    lv = {A.NONE: 0, "self": 0, "provider": 1, "government": 2}[A.assured_level(S, "T", AS)]
    x = CK.row("x_act", "note", "T")
    S2 = A.arrived(rows + [x])
    return dict(band=(None if b == A.NONE else b, lv), reading=A.reading(b), placed=A.placed_minor(S, "T", AS),
                alone=A.cosigned(S2, "x_act", "T", AS), gate=A.gate_open(S, "T", "adult", "provider", AS),
                barred=A.bars_duty_seat(S, "T", AS), counts=A.guardianship_counts(S, "T", AS))


def theirs_entries(es, ward):
    b = CB.band(es, ward)
    return dict(band=b, reading=CB.reading(es, ward), placed=CB.placed_minor(es, ward), alone=CB.acts_alone(es, ward), gate=CB.gate_open(es, ward),
                barred=CB.barred(es), counts=CB.guardianship_counts(es))


def universe():
    own = [("adult", 1), ("16_17", 2), ("13_15", 3), ("adult", 4)]
    wit = [("w1", 1, "adult", 2), ("w1", 1, "13_15", 4), ("w2", 1, "adult", 4), ("w2", 1, "16_17", 2), ("w3", 2, "adult", 1), ("w3", 2, "16_17", 3)]
    return [CB.P(f"o{i}", b, t) for i, (b, t) in enumerate(own)] + [CB.W(f"w{i}", s, lv, b, t) for i, (s, lv, b, t) in enumerate(wit)]


def entry_job(args):
    pick, wds, ward = args
    es = [CB.E(e.id, e.signer, e.level, e.band, e.at, wd=("author" if e.level == 0 and w else w)) for e, w in zip(pick, wds)]
    a, b = theirs_entries(es, ward), mine_entries(es, ward)
    diffs = [(k, a[k], b[k]) for k in a if a[k] != b[k] and not (ward and k in ("barred",))]
    return (es, ward, diffs) if diffs else None


# ---- the guardians ----------------------------------------------------------------------------------------------------
def guardian_rows(rows, down_by=()):
    """Their rows (bindings, step-downs, orders) as this model's rows. A binding names the bindings of its past."""
    out = [reg("T")]
    for g in sorted({r.by for r in rows if r.kind == "bind"}):
        out += [reg("g" + g), A.age("aa_" + g, "w1", "g" + g, "provider", "adult", 1)]
    bid = {r.by: "b" + r.id for r in rows if r.kind == "bind"}
    for r in rows:
        if r.kind == "bind":
            names = tuple("b" + p for p in sorted(r.past) if any(x.id == p and x.kind == "bind" for x in rows))
            sup = bid.get(r.repl) if r.repl else None
            if sup and sup not in names: names += (sup,)
            out.append(ST.offer("b" + r.id, "T", "g" + r.by, "owner", "T", "self", ("regT",) + names, cosigners=("g" + r.by,),
                                **A.statements(ward=r.ward, adult=True, yes=tuple("g" + y for y in sorted(r.yes)), supersedes=sup)))
    for r in rows:
        if r.kind == "down": out.append(ST.unseat("d" + r.id, "g" + r.by, "g" + r.by, "owner", "T", "seat", (bid[r.by],), under=bid[r.by]))
        if r.kind == "order":
            out += [A.court("o1" + r.id, "g" + r.by, "T", "g" + r.by, "g" + r.repl), A.court("o2" + r.id, "g" + r.repl, "T", "g" + r.by, "g" + r.repl)]
    return out


def mine_guardians(rows):
    S = A.arrived(guardian_rows(rows))
    return "".join(sorted(g[1:] for g in A.guardians_of(S, "T", AS)))


def seat_model_holds_it(rows):
    """True where the set has a step-down of a binding that has another binding in its past: the kernel's seat model (`seat.py`) concludes no step-down
    of such a binding (the guardian stays live there), so the difference is the seat model's and not this file's (AGE_BANDS.md section 8, difference 1)."""
    names = {r.by: r for r in rows if r.kind == "bind"}
    return any(r.kind == "down" and r.by in names and names[r.by].past for r in rows)


def guardian_job(rows):
    a, b = "".join(sorted(CB.guardians(rows))), mine_guardians(rows)
    return (rows, [("guardians", a, b)]) if a != b else None


def guardian_sets():
    F, T = False, True
    who = "abc"
    opts = [(g, ward, yes, past) for g in who for ward in (F, T) for yes in ("", "a", "b", "ab") for past in ("", "1", "12") if g not in yes]
    for k in (1, 2, 3):
        for pick in itertools.product(opts, repeat=k):
            if len({p[0] for p in pick}) < k or [p[0] for p in pick] != sorted(p[0] for p in pick): continue
            rows = [CB.B(str(i + 1), g, ward=w, yes=y, past="".join(c for c in past if int(c) <= i)) for i, (g, w, y, past) in enumerate(pick)]
            for downs in itertools.product((F, T), repeat=k):
                yield rows + [CB.G(f"d{i}", "down", rows[i].by) for i in range(k) if downs[i]]


def cosign_job(args):
    rows, signed, widens = args
    A_rows = guardian_rows(rows)
    downs = [r["id"] for r in A_rows if r["kind"] == "unseat"]
    bid = {r.by: "b" + r.id for r in rows if r.kind == "bind"}
    x = CK.row("x_act", "note", "T")
    cs = [A.gcosign("c_" + g, "g" + g, "x_act", bid.get(g), tuple(downs)) for g in sorted(signed)]
    S = A.arrived(A_rows + [x] + cs)
    mine = A.cosigned(S, "x_act", "T", AS, widens)
    theirs = CB.cosigned(rows, set(signed), widens)
    return (rows, [("cosigned", theirs, mine, "signed by %s, widening %s" % ("".join(sorted(signed)), widens))]) if mine != theirs else None


def written():
    """Their written answers, through this model. Returns (name, theirs, mine) for each difference."""
    out = []
    for n, es, ward, want, lv in CB.BANDS:
        m = mine_entries(es, ward)["band"]
        if m != (want, lv): out.append(("BANDS " + n, (want, lv), m))
    for n, es, ward, alone, gate, bar, guard in CB.READS:
        m = mine_entries(es, ward)
        g = (m["alone"], m["gate"], m["barred"], m["counts"])
        if g != (alone, gate, bar, guard): out.append(("READS " + n, (alone, gate, bar, guard), g))
    for n, rs, want in CB.GUARDIANS:
        g = mine_guardians(rs)
        if g != want: out.append(("GUARDIANS " + n, want, g))
    for n, rs, by, widens, want in CB.ACTS:
        r = cosign_job((rs, set(by), widens))
        if r: out.append(("ACTS " + n, want, r[1][0][2]))
    return out


def main():
    global CB
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    CB = load(args[0] if args else default_path())
    quick = "--quick" in sys.argv
    print("their model:", CB.__file__)
    bad = written()
    print("their written answers through this model: %d differences" % len(bad))
    for b in bad: print("  ", b)
    with multiprocessing.Pool(4, initializer=_init, initargs=(CB.__file__,)) as pool:
        uni = universe()
        jobs = []
        for k in range(5):
            for pick in itertools.combinations(uni, k):
                for wds in itertools.product(("", "author", "subject"), repeat=k):
                    for ward in (False, True):
                        jobs.append((pick, wds, ward))
        if quick: jobs = jobs[::40]
        res = [r for r in pool.imap_unordered(entry_job, jobs, chunksize=50) if r]
        print("entries: %d sets x ward (no, yes): %d sets differ" % (len(jobs) // 2, len(res)))
        report("entries", res, lambda es: ", ".join(f"{e.id}:{e.signer}/{e.level}/{e.band}@{e.at}{'/wd=' + e.wd if e.wd else ''}" for e in es))
        gs = list(guardian_sets())
        if quick: gs = gs[::40]
        res = [r for r in pool.imap_unordered(guardian_job, gs, chunksize=50) if r]
        print("bindings: %d sets: %d sets differ; %d of them have a step-down of a binding with another binding in its past (the seat model's); %d have none"
              % (len(gs), len(res), sum(1 for r in res if seat_model_holds_it(r[0])), sum(1 for r in res if not seat_model_holds_it(r[0]))))
        res_un = [r for r in res if not seat_model_holds_it(r[0])]
        for r in res_un[:5]: print("  unexplained:", r)
        report("bindings", res, lambda rs: "; ".join(f"{r.kind}:{r.id}:{r.by}" + (f" ward={r.ward} yes={''.join(sorted(r.yes))} past={''.join(sorted(r.past))}" if r.kind == "bind" else "") for r in rs))
        cj = [(rows, sg, w) for rows in gs if sum(1 for r in rows if r.kind == "bind") <= 2 for sg in ("", "a", "b", "ab") for w in (False, True)]
        if quick: cj = cj[::40]
        res = [r for r in pool.imap_unordered(cosign_job, cj, chunksize=50) if r]
        print("co-signatures: %d sets: %d differ; %d of them have that step-down; %d have none"
              % (len(cj), len(res), sum(1 for r in res if seat_model_holds_it(r[0])), sum(1 for r in res if not seat_model_holds_it(r[0]))))
        for r in [r for r in res if not seat_model_holds_it(r[0])][:5]: print("  unexplained:", r)
        report("co-signatures", res, lambda rs: "; ".join(f"{r.kind}:{r.id}:{r.by}" + (f" ward={r.ward} yes={''.join(sorted(r.yes))} past={''.join(sorted(r.past))}" if r.kind == "bind" else "") for r in rs))


def _init(path):
    global CB
    CB = load(path)


def report(what, res, show):
    """Every kind of difference, with the smallest set that shows it (the fewest rows; among them the first in reading order)."""
    groups = {}
    for r in res:
        es, diffs = (r[0], r[2]) if len(r) == 3 else (r[0], r[1])
        for d in diffs:
            key = (d[0], str(d[1]), str(d[2])) + ((("ward" if r[1] else "no ward"),) if len(r) == 3 else ())
            cur = groups.get(key)
            if cur is None or len(es) < len(cur[0]): groups[key] = (es, d, len(res))
    for key in sorted(groups):
        es, d, _ = groups[key]
        n = sum(1 for r in res if any((x[0], str(x[1]), str(x[2])) == key[:3] for x in (r[2] if len(r) == 3 else r[1])))
        print(f"  [{what}] {key[0]}: theirs {d[1]!r}, mine {d[2]!r}{' (' + key[3] + ')' if len(key) > 3 else ''}; {n} sets; smallest ({len(es)}): {show(es)}" + (f"  [{d[3]}]" if len(d) > 3 else ""))


if __name__ == "__main__":
    main()
