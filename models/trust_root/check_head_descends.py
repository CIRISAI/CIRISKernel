#!/usr/bin/env python3
"""head_descends.py (a manifest's head descends from the bundle its pipeline's grant names): worlds, properties and a
planted break for each rule.

    D0  with every row held, the answer is the lineage's own: descends and counts, Stands; not a descendant, Refused.
    D1  two readers holding the same rows get the same answer, whatever each acknowledged.
    D2  as rows arrive, Waits may become another answer, and Stands (by a bundle's arrival) and Refused never change.
        `counted` of a held head is checked across every arrival, a revocation's included.
    D3  a manifest that stands through m stands, for the same grant and reader, if m were a bundle the grant names.
    D4  a reader that holds a counted descendant it has not acknowledged does not wait.
    D5  a wait names a bundle that is not held, or m itself marked "voices" (held, short of voices).
    D6  the manifest stands exactly where the answer is Stands and the grant is in force at the reader's own heads.
D+ is D with "m is not void by the reader's line".
Run: python3 -I models/trust_root/check_head_descends.py          bounded: a reader acknowledges at most one bundle
     python3 -I models/trust_root/check_head_descends.py --full   every ordered pair of acknowledgements too (minutes)
The bounded run leaves out only the readers that acknowledge two bundles; D1 to D6 and every plant are still run.
"""
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import root as RT  # noqa: E402
import head_descends as HD  # noqa: E402

C0 = RT.C0
C_OPS = {"name": "c_ops", "duties": ("infra", "ops")}
C_NOINFRA = {"name": "c_noinfra", "duties": ()}


def nb(id, prev, holders, signers, v, charter=C0, family="fam", rotates=None):
    return RT.bundle(id, family, v, holders, prev=prev, charter=charter, seats=("n1",),
                     stmts=[(k, 0) for k in signers], rotates=rotates)


def template(name, bundles, revokes, grants, cosigns=(), expect_bad=()):
    return {"name": name, "bundles": bundles, "revokes": revokes, "rows": list(grants) + list(cosigns),
            "gids": [g["id"] for g in grants], "bad": tuple(expect_bad)}


def t_join():
    bs = [nb("b0", (), ("h1", "h2", "h3"), ("h1", "h2", "h3"), 0),
          nb("b1", ("b0",), ("h1", "h2", "h3"), ("h1", "h2", "h3"), 1),
          nb("s", ("b0",), ("h1", "h2", "h4"), ("h1", "h2", "h4"), 1),
          nb("c", ("b1",), ("h1", "h3", "h5"), ("h1", "h3", "h5"), 2),
          nb("j", ("b1", "s"), ("h1", "h2", "h6"), ("h1", "h2", "h6"), 2),
          nb("x0", (), ("h1", "h2", "h3"), ("h1", "h2", "h3"), 0, family="fam2")]
    gs = [RT.grant("G1", "b1", "p1", "build", ("h1", "h2")), RT.grant("G2", ("b1", "s"), "p1", "build", ("h1", "h2"))]
    return template("join", bs, [RT.revoke("h3"), RT.revoke("h1", bound="b1")], gs)


def t_leave():
    """The sibling and the descendant signed by holders who have left; the reader's heads hold others."""
    bs = [nb("b0", (), ("h1", "h2", "h3"), ("h1", "h2", "h3"), 0),
          nb("b1", ("b0",), ("h1", "h2", "h3"), ("h1", "h2", "h3"), 1),
          nb("s", ("b0",), ("h1", "h2", "h7"), ("h1", "h2", "h7"), 1, charter=C_OPS),
          nb("s2", ("b1",), ("h1", "h2", "h6"), ("h1", "h2", "h6"), 2, charter=C_OPS),
          nb("c", ("s2",), ("h6", "h8", "h9"), ("h1", "h6", "h8", "h9"), 3),
          nb("c2", ("c",), ("h6", "h8", "h9"), ("h6", "h8"), 4, charter=C_NOINFRA),
          nb("x0", (), ("h1", "h2", "h3"), ("h1", "h2", "h3"), 0, family="fam2")]
    gs = [RT.grant("G", "b1", "p1", "build", ("h1", "h2"))]
    cs = [RT.cosign("K6", "G", "h6"), RT.cosign("K8", "G", "h8")]
    return template("leave", bs, [RT.revoke("h2")], gs, cs)


def t_rotate():
    bs = [nb("b0", (), ("h1", "h2", "h3"), ("h1", "h2", "h3"), 0),
          nb("b1", ("b0",), ("h1x", "h2", "h3"), ("h1", "h2", "h3"), 1, rotates=(("h1", "h1x"),)),
          nb("b2", ("b1",), ("h1x", "h2", "h4"), ("h1x", "h2", "h4"), 2),
          nb("b3", ("b2",), ("h2", "h4", "h5"), ("h2", "h4", "h5"), 3),
          nb("s", ("b1",), ("h1x", "h3", "h6"), ("h1x", "h3", "h6"), 2),
          nb("x0", (), ("h1", "h2", "h3"), ("h1", "h2", "h3"), 0, family="fam2"),
          nb("x1", ("x0",), ("h1", "h2", "h3"), ("h1", "h2", "h3"), 1, family="fam2")]
    gs = [RT.grant("G1", "b1", "p1", "build", ("h1x", "h2")), RT.grant("G2", "b2", "p1", "build", ("h1x", "h2"))]
    return template("rotate", bs, [RT.revoke("h2", bound="b1")], gs)


def t_invalid():
    """A descendant that is Invalid (its version is not its predecessor's plus one) and one built on it; a descendant
    short of voices; the lineage's own."""
    bs = [nb("b0", (), ("h1", "h2", "h3"), ("h1", "h2", "h3"), 0),
          nb("b1", ("b0",), ("h1", "h2", "h3"), ("h1", "h2", "h3"), 1),
          nb("bad", ("b1",), ("h1", "h2", "h3"), ("h1", "h2", "h3"), 5),
          nb("bad2", ("bad",), ("h1", "h2", "h3"), ("h1", "h2", "h3"), 6),
          nb("thin", ("b1",), ("h1", "h2", "h3"), ("h1",), 2),
          nb("x0", (), ("h1", "h2", "h3"), ("h1", "h2", "h3"), 0, family="fam2")]
    return template("invalid", bs, [RT.revoke("h3")], [RT.grant("G", "b1", "p1", "build", ("h1", "h2"))],
                    expect_bad=("bad", "bad2", "thin"))


def t_fork():
    """A grant naming two tips (an antichain): the fork open, then joined, and a bundle after the join."""
    bs = [nb("b0", (), ("h1", "h2", "h3"), ("h1", "h2", "h3"), 0),
          nb("g1", ("b0",), ("h1", "h2", "h3"), ("h1", "h2", "h3"), 1),
          nb("g2", ("b0",), ("h1", "h2", "h3"), ("h1", "h2", "h3"), 1),
          nb("j", ("g1", "g2"), ("h1", "h2", "h3"), ("h1", "h2", "h3"), 2),
          nb("k", ("j",), ("h1", "h2", "h3"), ("h1", "h2", "h3"), 3),
          nb("x0", (), ("h1", "h2", "h3"), ("h1", "h2", "h3"), 0, family="fam2")]
    gs = [RT.grant("Ga", ("g1", "g2"), "p1", "build", ("h1", "h2")), RT.grant("G1", "g1", "p1", "build", ("h1", "h2"))]
    return template("fork", bs, [RT.revoke("h3")], gs)


TEMPLATES = [t_join(), t_leave(), t_rotate(), t_invalid(), t_fork()]


MAX_ACKS = [1]


def readers(held_bundles):
    acks = [()] + [(a,) for a in held_bundles] + (list(itertools.permutations(held_bundles, 2)) if MAX_ACKS[-1] > 1 else [])
    return [RT.reader(anchor="b0", acks=a) for a in acks]


class Search:
    def __init__(self, tpl, plus=False):
        self.t, self.plus = tpl, plus
        self.bids = [b["id"] for b in tpl["bundles"]]
        self.items = [("b", b["id"]) for b in tpl["bundles"]] + [("r", i) for i in range(len(tpl["revokes"]))]
        self.cache, self.vcache = {}, {}
        self.table = {b["id"]: b for b in tpl["bundles"]}

    def root(self, sub):
        if sub not in self.cache:
            bs = [b for b in self.t["bundles"] if ("b", b["id"]) in sub]
            rv = [r for i, r in enumerate(self.t["revokes"]) if ("r", i) in sub]
            self.cache[sub] = RT.Root(bs, rv, self.t["rows"])
        return self.cache[sub]

    def ans(self, sub, rd, m, G):
        R = self.root(sub)
        gs = R.grants[G]["bundles"]
        return (HD.head_descends_plus if self.plus else HD.head_descends)(R, m, gs, rd)

    def stands(self, sub, rd, m, G):
        return HD.stands_for(self.root(sub), rd, m, G, plus=self.plus)


def tpl_closure(tpl, m):
    by = {b["id"]: b for b in tpl["bundles"]}
    seen, todo = set(), [m]
    while todo:
        x = todo.pop()
        if x in seen: continue
        seen.add(x); todo.extend(by[x]["prev"])
    return seen


def descends_truth(tpl, m, gs):
    by = {b["id"]: b for b in tpl["bundles"]}
    seen, todo = set(), [m]
    while todo:
        x = todo.pop()
        if x in seen: continue
        seen.add(x); todo.extend(by[x]["prev"])
    return bool(seen & set(gs))


def run(plus, only=None):
    """The failures of every property: {property: (size, world description)}, smallest world first, and the counted
    flips and the D / D+ differences."""
    fails, flips, diffs = {}, [], []

    def fail(p, sub, desc):
        size = len(sub)
        if p not in fails or size < fails[p][0]: fails[p] = (size, desc)

    for tpl in TEMPLATES:
        S = Search(tpl, plus)
        HD.TABLE[-1] = S.table
        allsub = frozenset(S.items)
        subs = [frozenset(c) for n in range(len(S.items) + 1) for c in itertools.combinations(S.items, n)]
        for sub in subs:
            R = S.root(sub)
            held = [b for b in S.bids if ("b", b) in sub]
            rds = readers(held)
            for G in tpl["gids"]:
                gs = tpl["rows"][[r["id"] for r in tpl["rows"]].index(G)]["bundles"]
                for m in S.bids:
                    desc = lambda rd=None, extra="": "%s held=%s G=%s m=%s%s %s" % (
                        tpl["name"], sorted(sorted(i[1] if i[0] == "b" else "r%d" % i[1] for i in sub)), G, m,
                        (" acks=%s" % (rd["acks"],)) if rd else "", extra)
                    outs = {}
                    for rd in rds:
                        a = S.ans(sub, rd, m, G)
                        outs[rd["acks"]] = a
                        if a[0] == HD.WAITS and a[1] in R.by and not (len(a) == 3 and a[1] == m and not R.counted(m)[0]): fail("D5", sub, desc(rd, str(a)))
                        if m in R.by and R.counted(m)[0] and (m in gs or set(gs) & HD.named_behind(R, m)) \
                                and a[0] == HD.WAITS and m not in rd["acks"]:
                            fail("D4", sub, desc(rd, str(a)))
                        f = S.stands(sub, rd, m, G)
                        orc = a[0] == HD.STANDS and R.grant_in_force(G, rd)[0]
                        if f != orc: fail("D6", sub, desc(rd, "stands=%s oracle=%s" % (f, orc)))
                        if f:
                            for g in set(gs) & (HD.named_behind(R, m) | {m}):
                                if not S.stands(sub, rd, g, G): fail("D3", sub, desc(rd, "g=%s does not stand" % g))
                    if len(set(outs.values())) > 1: fail("D1", sub, desc(None, str(sorted(set(outs.values())))))
                    if sub == allsub:
                        a = outs[()] if not plus else S.ans(sub, RT.reader(anchor="b0"), m, G)
                        truth = "refused" if not descends_truth(tpl, m, gs) else "stands" if R.counted(m)[0] else \
                            "refused" if any(R.inconsistency(R.by[x]) not in (None, "waiting") for x in tpl_closure(tpl, m)) else "waits"
                        if not plus and a[0] != truth: fail("D0", sub, desc(None, "%s vs %s" % (a, truth)))
                        if plus:
                            a = HD.head_descends(R, m, gs)
                            if a[0] != truth: fail("D0", sub, desc(None, "%s vs %s" % (a, truth)))
                    # D vs D+ final answer
                    if not plus:
                        for rd in rds:
                            if S.ans(sub, rd, m, G)[0] == HD.STANDS and m in R.reader_void(rd) \
                                    and R.grant_in_force(G, rd)[0]:
                                diffs.append((len(sub), desc(rd)))
            # arrivals: one more row
            for it in S.items:
                if it in sub: continue
                sub2 = sub | {it}
                R2 = S.root(sub2)
                for G in tpl["gids"]:
                    for m in S.bids:
                        for rd in (rds if plus else rds[:1]):
                            a1, a2 = S.ans(sub, rd, m, G), S.ans(sub2, rd, m, G)
                            if a1[0] in (HD.STANDS, HD.REFUSED, HD.VOID) and a1 != a2 and not (
                                    a1[0] == HD.STANDS and it[0] == "r"):
                                fail("D2", sub2, "%s %s +%s G=%s m=%s acks=%s: %s -> %s" % (
                                    tpl["name"], sorted(i[1] for i in sub if i[0] == "b"), it[1], G, m, rd["acks"], a1, a2))
                            if a1[0] == HD.STANDS and a1 != a2 and it[0] == "r":
                                flips.append((len(sub2), "%s %s +revoke#%s G=%s m=%s: %s -> %s" % (
                                    tpl["name"], sorted(i[1] for i in sub if i[0] == "b"), it[1], G, m, a1, a2)))
                        if not plus and m in R.by and R.counted(m)[0] and not R2.counted(m)[0]:
                            flips.append((len(sub2), "counted(%s) %s -> %s: %s +%s answer %s -> %s" % (
                                m, R.counted(m)[0], R2.counted(m)[0], tpl["name"] + str(sorted(str(i[1]) for i in sub)),
                                it, S.ans(sub, RT.reader(anchor="b0"), m, G)[0], S.ans(sub2, RT.reader(anchor="b0"), m, G)[0])))
    return fails, flips, diffs


PROPS = ("D0", "D1", "D2", "D3", "D4", "D5", "D6")
PLANTS = [("ack_required", "the reader's acknowledgement required of m"),
          ("missing_as_no_descent", "a missing bundle read as no descent"),
          ("sibling_as_descendant", "a sibling read as a descendant"),
          ("descent_from_all", "a grant naming several read as descent from all of them"),
          ("grant_at_m", "the grant judged at m, not at the reader's heads")]


def sanity():
    bad = []
    for tpl in TEMPLATES:
        S = Search(tpl)
        R = S.root(frozenset(i for i in S.items if i[0] == "b"))
        for b in tpl["bundles"]:
            if b["id"] in tpl["bad"]: continue
            if not R.counted(b["id"])[0]: bad.append("%s: %s does not count: %s" % (tpl["name"], b["id"], R.counted(b["id"])))
        for x in tpl["bad"]:
            if R.counted(x)[0]: bad.append("%s: %s counts" % (tpl["name"], x))
        for G in tpl["gids"]:
            if not R.grant_row(G): bad.append("%s: grant %s is no row" % (tpl["name"], G))
    return bad


def extra_worlds():
    out = []
    S = Search(t_invalid()); HD.TABLE[-1] = S.table
    sub = frozenset(i for i in S.items if i[0] == "b"); R = S.root(sub)
    for m in ("b1", "bad", "bad2", "thin", "x0"):
        out.append("  invalid world, head %-4s inconsistency %-22s counted %s: D %s" % (
            m, R.inconsistency(R.by[m]), R.counted(m)[0], HD.head_descends(R, m, ("b1",))))
    S = Search(t_fork()); HD.TABLE[-1] = S.table
    for label, sub in (("fork open", {"b0", "g1", "g2"}), ("joined", {"b0", "g1", "g2", "j"}), ("after the join", {"b0", "g1", "g2", "j", "k"})):
        R = S.root(frozenset(("b", x) for x in sub))
        out.append("  grant Ga names g1 and g2, %-14s %s" % (label + ":", ", ".join(
            "%s %s" % (m, HD.head_descends(R, m, ("g1", "g2"))[0]) for m in S.bids if m in sub)))
    return out


def required_worlds():
    """A counted sibling signed by holders who have left, named by a manifest whose pipeline key is not a holder in force.
    The reader acknowledged c: the holders in force are h6, h8, h9; the grant's voices there are h6 and h8, cosigners."""
    tpl = t_leave()
    S = Search(tpl)
    HD.TABLE[-1] = S.table
    rd = RT.reader(anchor="b0", acks=("c",))
    full = frozenset(S.items)
    out = []
    for label, sub in (("with the grant cosigned", full - {("r", 0)}),
                       ("with the revocation of h2 held", full)):
        R = S.root(sub)
        out.append("  %s: heads %s, holders in force %s, grant in force at the reader's heads %s" % (
            label, R.heads(rd), sorted(R.fold(R.heads(rd))[0]), R.grant_in_force("G", rd)))
        for m, what in (("s", "sibling of g (b1), not a descendant, signed by h1 h2 h7"),
                        ("s2", "descendant of g, on the reader's line, signed by h1 h2 h6")):
            a = S.ans(sub, rd, m, "G")
            out.append("    manifest head %-2s (%s): D %s; counted %s; stands for reader %s" % (
                m, what, a, R.counted(m)[0], S.stands(sub, rd, m, "G")))
    # the grant without its cosignatures: its voices h1 h2 are not holders in force at c
    nocos = RT.Root([b for b in tpl["bundles"]], [], [r for r in tpl["rows"] if r["kind"] != "cosign"])
    out.append("  the same grant without the cosignatures: in force at the reader's heads %s; D for s2 %s; "
               "the grant read at s2 would say %s" % (nocos.grant_in_force("G", rd), HD.head_descends(nocos, "s2", ("b1",))[0],
                                                        HD.grant_at_m(nocos, "G", "s2")))
    return out


def enc(a):
    """An answer for the crate: ["stands"], ["refused"], ["waits", id] or ["voices", id]."""
    if a[0] == HD.WAITS and len(a) == 3: return ["voices", a[1]]
    return [a[0]] if a[1] is None else [a[0], a[1]]


def fixture():
    """The cases for the crate (tests/head_descends.rs): a bounded sample of the held subsets of every template, each
    with every head asked against every grant's bundles, and the model's answer. Kept: the world with everything held,
    every subset that gives an answer (by template, head and kind of answer, with the bundle a wait names) not yet
    given, and every eighth subset."""
    import check_root as CR
    cases = []
    for tpl in TEMPLATES:
        S = Search(tpl)
        HD.TABLE[-1] = S.table
        seen = set()
        subs = [frozenset(c) for n in range(len(S.items) + 1) for c in itertools.combinations(S.items, n)]
        for k, sub in enumerate(sorted(subs, key=lambda x: (len(x), sorted(map(str, x))))):
            R = S.root(sub)
            asks = []
            for G in tpl["gids"]:
                gs = list(R.grants[G]["bundles"])
                for m in S.bids + ["zz"]:
                    asks.append({"m": m, "gs": gs, "answer": enc(HD.head_descends(R, m, gs))})
            kinds = {(tpl["name"], a["m"], tuple(a["gs"]), a["answer"][0], a["answer"][-1] if len(a["answer"]) > 1 else None)
                     for a in asks}
            if sub == frozenset(S.items) or k % 8 == 0 or not kinds <= seen:
                seen |= kinds
                cases.append({"name": "%s %s" % (tpl["name"], sorted(str(i[1]) if i[0] == "b" else "r%d" % i[1] for i in sub)),
                              "bundles": [CR.benc(b) for b in tpl["bundles"] if ("b", b["id"]) in sub],
                              "revokes": [{"key": r["key"], "by": r.get("by", r["key"]), "bound": r["bound"]}
                                          for i, r in enumerate(tpl["revokes"]) if ("r", i) in sub],
                              "asks": asks})
    return {"about": "check_head_descends.py: head_descends(m, the grant's bundles) over held subsets of every template",
            "cases": cases}


def main():
    if "--full" in sys.argv: MAX_ACKS.append(2)
    bad = sanity()
    for x in bad: print("  template: " + x)
    lines = ["RESULT line below"]
    base = {}
    for plus in (False, True):
        fails, flips, diffs = run(plus)
        base[plus] = (fails, flips, diffs)
    print("property table (holds = no failing world):")
    for plus, nm in ((False, "D "), (True, "D+")):
        fails = base[plus][0]
        print("  %s %s" % (nm, "  ".join("%s:%s" % (p, "FAIL" if p in fails else "ok") for p in PROPS)))
        for p in PROPS:
            if p in fails: print("      smallest %s world (%d rows held): %s" % (p, fails[p][0], fails[p][1]))
    flips = sorted(base[False][1])
    print("arrivals that turn a held head from counted to not counted, or Stands to another answer (only a revocation does): %d" % len(flips))
    for f in flips[:4]: print("   ", f[1])
    diffs = sorted(base[False][2])
    print("worlds where D and D+ differ in the final answer: %d" % len(diffs))
    for d in diffs[:4]: print("   ", d[1])
    print("invalid, short-of-voices and antichain worlds:")
    for l in extra_worlds(): print(l)
    print("required worlds:")
    for l in required_worlds(): print(l)
    missed = []
    for p, what in PLANTS:
        HD.MUT.add(p)
        try:
            fails, _, _ = run(False)
        finally:
            HD.MUT.discard(p)
        caught = sorted(set(fails) - set(base[False][0]))
        print("  plant %-22s %s" % (p, ("caught by " + ",".join(caught)) if caught else "NOT CAUGHT"))
        if not caught: missed.append(p)
    ok = not bad and not missed and not (set(base[False][0]) - set())
    print("RESULT: %s: %d templates, D fails %s, D+ fails %s, %d of %d planted breaks caught" % (
        "ok" if ok else "problems", len(TEMPLATES), sorted(base[False][0]) or "none", sorted(base[True][0]) or "none",
        len(PLANTS) - len(missed), len(PLANTS)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
