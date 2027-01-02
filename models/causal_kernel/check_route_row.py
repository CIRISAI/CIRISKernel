#!/usr/bin/env python3
"""
check_route_row.py: the route row in force for a node key (route_row.py; CC 3.3.6.2, CC 5.3.4). Checked three ways.

    case table   every case of route_row.CASES: the reference gives the hand-written answer, in every arrival
                 order up to 120 per case
    fixture      crates/ciris-kernel/tests/fixtures/route_row.json: the reference, run on each case's rows, gives
                 the answer the fixture states (kernel_fixtures.py --check compares the bytes)
    every world  every history to a bound (`--rows N`, default 3), built row by row, every row naming only earlier
                 rows (every subset of them, a target among them): a binding of N by N (live, or past its end, its
                 identity not stated; live under N's own identity), a binding of N signed by X alone, one signed by
                 X with N's statement on it (its identity not stated, or under X's identity), a binding of X
                 signed by N, a supersession by N, by X alone or by X with N's statement, a withdrawal by N, by X,
                 or by X said to conclude, another row by N, and at most one eviction of N's occurrence (by X
                 concluded, by X waiting on a row not held, or N's own; of the genesis pair by X concluded) or of
                 X's (by X concluded). Every history
                 is compared:

        shape           in_force and contested name held bindings of N with N's statement on them, not
                        withdrawn and not past their end; a contested set has two or more, pairwise concurrent;
                        undecided only on the row a held eviction's conclusion waits on
        foreign_inert   taking out every row without N's statement, but a withdrawal by a binding's voice or
                        one said to conclude, changes nothing
                        (the causal past stays what the rows name: a row of X between two of N's still orders them)
        one_in_force    where no binding is withdrawn or past its end and no eviction is held, the answer is in
                        force exactly where the
                        bindings of N by N have one greatest among them in the causal past, and it is that one
        settles         a further binding of N by N, live, naming every held row, is in force; where the genesis
                        pair is evicted by another key, no binding under N's identity or one not stated is in
                        force and nothing comes back (never_again), while a further binding under X naming every
                        held row is in force
        no_revival      no further row puts in force, or into a contest, a binding that was in the past of a
                        binding of N, or withdrawn
        withdraw_only_takes  a further withdrawal by N leaves in force only a row that was in force or contested
                        (where the answer was decided)
        pinned_wins     with any held binding of N pinned, the answer is that row, whatever else is held, the key
                        live or lapsed; with the key revoked, none
        key_end         with the node key lapsed or revoked and nothing pinned, none
        derived_alike   each eviction presented instead as another row, with a withdrawal said to conclude of
                        each binding of N it reaches (one without it in its past), gives the same answer: the
                        presentation before 0.5.6
        waits_sound     an eviction waiting on a row gives the answer the eviction gives concluded and not
                        concluded where they agree, and undecided naming that row where they differ
        undecided_sound with any one row not held and the past unable to tell through it, the answer is
                        undecided naming that row, or the answer over the rows held with a past that stops there;
                        the run reports how often it is undecided

    ever_bound, linked_bound   the case tables route_row.EVER and route_row.LINKED (CC 5.4.6 item 1, ruled 2026-12-13): a key
                 ever bound at a scope that is not `self`, and a key from which a key ever bound is reached through
                 the links, each key once, the closure followed to its end

    Plants in the reference (PLANTS, route_row.MUT), each caught by the case it names.

    python3 -I check_route_row.py [--rows N]      exit 1 on any difference
"""
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import route_row as RR  # noqa: E402

N, X = RR.N, RR.X
FIXTURE = os.path.join(ROOT, "crates", "ciris-kernel", "tests", "fixtures", "route_row.json")

# planted breaks in the reference, each with the case that catches it
PLANTS = [
    ("foreign_read", "other_signer_route"),            # a binding of N signed by X is read
    ("pinned_unread", "pinned_held"),                  # the bundle's row is not read
    ("key_end_unread", "key_lapsed"),                  # a lapsed key's binding is in force
    ("revocation_as_lapse", "pinned_key_revoked"),     # a revoked key's pinned seat stands
    ("cosigner_unread", "cosigned_by_the_node"),       # only the signer's statement is read
    ("withdraw_any", "other_signer_withdraws"),        # any withdrawal takes a binding out
    ("concludes_unread", "eviction_withdraws"),        # a concluded withdrawal by another key is not read
    ("withdrawn_stands", "withdrawn_only"),            # a withdrawal takes nothing out
    ("past_unread", "later_names_earlier"),            # only a supersession's target is replaced
    ("replacer_must_stand", "withdrawn_after_rotation"),   # a withdrawn binding replaces nothing
    ("expired_counts", "expired_alone"),               # a binding past its end is in force
    ("contest_least", "two_concurrent"),               # a contest is settled by the least id
    ("eviction_unread", "evicted_route"),              # an eviction ends nothing
    ("concurrent_spared", "concurrent_binding_ended"),  # a binding concurrent with the eviction stands
    ("eviction_cuts_later", "new_binding_after_eviction"),   # a binding after the eviction is ended too
    ("unconcluded_eviction_read", "eviction_not_concluded"),   # an eviction that has not concluded ends bindings
    ("waits_unread", "eviction_undecided"),            # an eviction waiting on its conclusion is read as not concluded
    ("own_revocation_unread", "own_revocation_retires"),   # the key's own revocation of its occurrence ends nothing
    ("eviction_beats_pin", "pinned_evicted"),          # an eviction ends a pinned seat's binding
    ("pair_not_final", "genesis_pair_never_again"),    # the genesis pair re-established by a later binding
    ("own_pair_final", "own_pair_revocation_not_final"),   # the key's own pair revocation is final
    ("pair_blanket", "genesis_pair_later_add_under_another_identity"),   # the pair's eviction ends X's later seat
    ("rebind_must_bind", "pinned_rebind"),             # a re-bind is read as a binding of the key (it is none)
    ("ever_bound_in_force_only", "ever_bound withdrawn_binding"),    # a binding that ended is forgotten
    ("ever_bound_self_counts", "ever_bound self_scoped_only"),       # a binding at scope `self` announces
    ("ever_bound_foreign_read", "ever_bound other_signer_alone"),    # a row of the key without its own statement counts
    ("ever_bound_owner_binding_unread", "ever_bound owner_binding"),  # an owner-binding is not read
    ("ever_bound_owner_counts", "ever_bound owner_binding_owner_side"),  # an owner-binding binds its owner's key too
    ("linked_bound_one_hop", "linked_bound chain_of_two"),           # the closure stops at the first link
    ("linked_bound_key_counts", "linked_bound key_itself_bound"),    # the key's own binding is a link's
]


def ids():
    for i in itertools.count():
        yield "r%d" % i


def choices(prev):
    """Every row that may come next after the rows `prev` (ids only), with id `i`."""
    earlier = [r["id"] for r in prev]
    subsets = [s for k in range(len(earlier) + 1) for s in itertools.combinations(earlier, k)]
    out = []
    for s in subsets:
        out.append(lambda i, s=s: RR.route(i, s))
        out.append(lambda i, s=s: RR.route(i, s, expired=True))
        out.append(lambda i, s=s: RR.route(i, s, signer=X, of=N))
        out.append(lambda i, s=s: RR.route(i, s, signer=X, of=N, cosigners=(N,)))
        out.append(lambda i, s=s: RR.route(i, s, identity=N))
        out.append(lambda i, s=s: RR.route(i, s, signer=X, of=N, cosigners=(N,), identity=X))
        out.append(lambda i, s=s: RR.route(i, s, of=X))
        out.append(lambda i, s=s: RR.other(i, s))
        for t in s:
            rest = tuple(x for x in s if x != t)
            out.append(lambda i, t=t, rest=rest: RR.sup(i, t, rest))
            out.append(lambda i, t=t, rest=rest: RR.sup(i, t, rest, signer=X, of=N))
            out.append(lambda i, t=t, rest=rest: RR.sup(i, t, rest, signer=X, of=N, cosigners=(N,)))
            if not rest:
                out.append(lambda i, t=t: RR.wd(i, t))
                out.append(lambda i, t=t: RR.wd(i, t, signer=X))
                out.append(lambda i, t=t: RR.wd(i, t, signer=X, concludes=True))
        if not any(r["kind"] == "evicts" for r in prev):
            out.append(lambda i, s=s: RR.ev(i, N, s))
            out.append(lambda i, s=s: RR.ev(i, N, s, concludes=False, waits="L"))
            out.append(lambda i, s=s: RR.ev(i, N, s, signer=N, concludes=False))
            out.append(lambda i, s=s: RR.ev(i, N, s, pair=True))
            out.append(lambda i, s=s: RR.ev(i, X, s))
    return out


def histories(max_rows):
    """Every history of up to `max_rows` rows, built row by row."""
    def go(rows):
        yield rows
        if len(rows) >= max_rows:
            return
        for mk in choices(rows):
            yield from go(rows + [mk("r%d" % len(rows))])
    yield from go([])


def is_binding(r):
    return r["kind"] in RR.BINDS and N in r["voices"] and r["of"] == N


class Run:
    def __init__(self):
        self.bad = {}
        self.worlds = 0
        self.undecided = 0

    def fail(self, prop, rows, note):
        self.bad.setdefault(prop, (note, rows))

    def world(self, rows):
        self.worlds += 1
        a = RR.answer(rows)
        past = RR.past_of(rows)
        by = {r["id"]: r for r in rows}
        bs = [r for r in rows if is_binding(r)]
        gone = {w["target"] for w in rows if w["kind"] == "withdraws" and w["target"] in by
                and is_binding(by[w["target"]]) and (w["signer"] in by[w["target"]]["voices"] or w["concludes"])}
        in_any_past = {u["id"] for u in bs if any(v["id"] != u["id"] and past(u["id"], v["id"]) for v in bs)}
        # shape
        named = [] if a[0] in ("none", "undecided") else (a[1] if a[0] == "contested" else [a[1]])
        waiting = {r["waits"] for r in rows if r["kind"] == "evicts" and r["waits"] is not None}
        if a[0] not in ("in_force", "contested", "none") and not (a[0] == "undecided" and a[1] in waiting):
            self.fail("shape", rows, "answer %s" % (a,))
        for i in named:
            r = by.get(i)
            if r is None or not is_binding(r) or i in gone or r["expired"]:
                self.fail("shape", rows, "%s names %s" % (a, i))
        if a[0] == "contested":
            if len(named) < 2 or any(past(p, q) or past(q, p) for p, q in itertools.combinations(named, 2)):
                self.fail("shape", rows, "contested %s" % (named,))
        # foreign_inert
        mine = [r for r in rows if N in r["voices"] or r["concludes"] or r["kind"] == "evicts"
                or (r["kind"] == "withdraws" and r["target"] in by and r["signer"] in by[r["target"]]["voices"])]
        if RR.answer(mine, past=past) != a:
            self.fail("foreign_inert", rows, "%s without X's rows: %s" % (a, RR.answer(mine, past=past)))
        # one_in_force
        if not gone and not any(r["expired"] for r in bs) and not any(r["kind"] == "evicts" for r in rows):
            top = [u["id"] for u in bs if all(v["id"] == u["id"] or past(v["id"], u["id"]) for v in bs)]
            want = ("in_force", top[0]) if len(top) == 1 and bs else None
            if (a[0] == "in_force") != (want is not None) or (want is not None and a != want):
                if not (len(bs) == 0 and a == ("none",)):
                    self.fail("one_in_force", rows, "%s, greatest %s" % (a, top))
        # settles, never_again
        z = RR.route("z", [r["id"] for r in rows])
        zx = RR.route("z", [r["id"] for r in rows], signer=X, of=N, cosigners=(N,), identity=X)
        final = [e for e in rows if e["kind"] == "evicts" and e["of"] == N and e.get("pair") and e["signer"] != N]
        if any(e["concludes"] and e["waits"] is None for e in final):
            # never_again holds over the bindings under the pair's identity (own, or not stated); a binding under
            # another identity with the eviction in its past is that roster's, and settles
            if any(by[i].get("identity") in (None, N) for i in named) or RR.answer(rows + [z]) != ("none",):
                self.fail("never_again", rows, "%s; after a binding naming all: %s" % (a, RR.answer(rows + [z])))
            if RR.answer(rows + [zx]) != ("in_force", "z"):
                self.fail("settles", rows, "a binding under X naming all: %s" % (RR.answer(rows + [zx]),))
        elif final:
            pass
        elif RR.answer(rows + [z]) != ("in_force", "z"):
            self.fail("settles", rows, "a binding naming all: %s" % (RR.answer(rows + [z]),))
        # no_revival, withdraw_only_takes
        dead = in_any_past | gone
        for mk in choices(rows):
            nr = mk("z")
            b = RR.answer(rows + [nr])
            got = [] if b[0] in ("none", "undecided") else (b[1] if b[0] == "contested" else [b[1]])
            if any(i in dead for i in got):
                self.fail("no_revival", rows, "after %s: %s" % (nr, b))
            if (nr["kind"] == "withdraws" and nr["signer"] == N and a[0] != "undecided" and b[0] == "in_force"
                    and b[1] not in named):
                self.fail("withdraw_only_takes", rows, "after %s: %s, before %s" % (nr, b, a))
        # pinned_wins, key_end
        for st in ("lapsed", "revoked"):
            if RR.answer(rows, key_state=st) != ("none",):
                self.fail("key_end", rows, "%s: %s" % (st, RR.answer(rows, key_state=st)))
        for p in bs:
            for st in RR.KEY_STATES:
                want = ("none",) if st == "revoked" else ("pinned", p["id"])
                if RR.answer(rows, key_state=st, pinned=p["id"]) != want:
                    self.fail("pinned_wins", rows, "pinned %s, key %s" % (p["id"], st))
        # derived_alike, waits_sound
        for e in rows:
            if e["kind"] != "evicts":
                continue
            rest = [r for r in rows if r["id"] != e["id"]]
            if e["waits"] is not None:
                yes = RR.answer(rest + [dict(e, waits=None, concludes=True)])
                no = RR.answer(rest + [dict(e, waits=None, concludes=False)])
                if a != (yes if yes == no else ("undecided", e["waits"])):
                    self.fail("waits_sound", rows, "%s; concluded %s, not %s" % (a, yes, no))
                continue
            derived = rest + [RR.other(e["id"], e["names"], signer=e["signer"])]
            if e["of"] == N and (e["concludes"] or e["signer"] == N):
                fin = e.get("pair") and e["signer"] != N
                derived += [RR.wd("w" + b["id"], b["id"], signer=X, concludes=True)
                            for b in bs if (fin and b.get("identity") in (None, N)) or not past(e["id"], b["id"])]
            if RR.answer(derived) != a:
                self.fail("derived_alike", rows, "%s; derived %s" % (a, RR.answer(derived)))
        # undecided_sound: a row not held, the past unable to tell through it
        for h in rows:
            held = [r for r in rows if r["id"] != h["id"]]
            dark = RR.answer(held, past=RR.past_of(held, hidden=h["id"]))
            plain = RR.answer(held)
            if dark == ("undecided", h["id"]):
                self.undecided += 1
            elif dark != plain:
                self.fail("undecided_sound", rows, "without %s: %s, plain %s" % (h["id"], dark, plain))


def gap_problems():
    """A chain r1 to r5, each superseding the one before, held in part (kernel 0.15.0). (the rows held, the answer)."""
    chain = [RR.route("r1")] + [RR.sup("r%d" % i, "r%d" % (i - 1)) for i in range(2, 6)]
    bad = []
    for ids_, want in GAPS:
        held = [r for r in chain if r["id"] in ids_]
        gone = {r["id"] for r in chain} - set(ids_)

        def past(a, b, by={r["id"]: r for r in held}, gone=gone):
            todo, seen, need = [b], set(), None
            while todo:
                x = todo.pop()
                if x in gone:
                    need = need or x
                    continue
                for n in by[x]["names"]:
                    if n == a:
                        return True
                    if n not in seen:
                        seen.add(n)
                        todo.append(n)
            if need:
                raise RR.Need(need)
            return False
        for o in (held, held[::-1]):
            got = RR.answer(o, past=past)
            if got != want:
                bad.append("chain held as %s: %s, wants %s" % (" ".join(ids_), got, want))
    return bad


GAPS = [(("r5",), ("in_force", "r5")), (("r4", "r5"), ("in_force", "r5")), (("r3", "r4", "r5"), ("in_force", "r5")),
        (("r1", "r5"), ("undecided", "r4")), (("r1", "r4", "r5"), ("undecided", "r3")), (("r1", "r2", "r3", "r4", "r5"), ("in_force", "r5"))]


def worlds_fixture(max_rows=2):
    """Every history of up to `max_rows` rows with the reference's answer, for tests/route.rs (the crate's run
    over them, in each order and reversed)."""
    out = []
    for rows in histories(max_rows):
        if rows:
            out.append({"rows": rows, "answer": RR.enc_answer(RR.answer(rows))})
    return {"about": "every history of up to %d rows check_route_row.py builds, with route_row.answer for N"
                     % max_rows, "key": N, "worlds": out}


def main():
    rows_max = 3
    if "--rows" in sys.argv:
        rows_max = int(sys.argv[sys.argv.index("--rows") + 1])
    problems = []
    n, ps = RR.check_cases()
    problems += ps
    if os.path.exists(FIXTURE):
        fx = json.load(open(FIXTURE, encoding="utf-8"))
        for c in fx["cases"]:
            got = RR.enc_answer(RR.answer(c["rows"], key=c["key"], key_state=c["key_state"], pinned=c["pinned"],
                                              pin_kind=c.get("pin_kind", "cited")))
            if got != c["answer"]:
                problems.append("fixture %s: %s, reference %s" % (c["name"], c["answer"], got))
    else:
        problems.append("fixture not found: %s" % FIXTURE)
    run = Run()
    for rows in histories(rows_max):
        run.world(rows)
    for prop, (note, rows) in sorted(run.bad.items()):
        problems.append("%s: %s\n    %s" % (prop, note, "\n    ".join(map(str, rows))))
    if run.undecided == 0:
        problems.append("undecided_sound: no history was undecided")
    problems += gap_problems()
    RR.MUT.add("order_unread")
    caught = int(bool(gap_problems()))
    RR.MUT.clear()
    if not caught:
        problems.append("plant order_unread: not caught by the chains held in part")
    for mut, case in PLANTS:
        RR.MUT.clear()
        RR.MUT.add(mut)
        try:
            _, got = RR.check_cases()
        finally:
            RR.MUT.clear()
        if any(g.startswith(case + ":") for g in got):
            caught += 1
        else:
            problems.append("plant %s: not caught by %s" % (mut, case))
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases; %d histories of up to %d rows, undecided with one row not held %d times; "
          "plants caught %d of %d"
          % ("ok" if not problems else "%d problems" % len(problems), n, run.worlds, rows_max, run.undecided,
             caught, len(PLANTS) + 1))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
