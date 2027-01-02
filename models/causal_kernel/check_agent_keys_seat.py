#!/usr/bin/env python3
"""The cases of check_agent_keys.py read through seat.py's functions as well as through the stand-alone model (AGENT_KEYS.md, "At rc26"). Each case's
rows are written again as seat.py's rows (an `owner` offer, a `registered` key record, a withdrawal, `add`, `evict`, `revoke`) and asked of
`seat.agent_counts` (whose a row of an added key is) and `seat.agent_keys_at_row` (the keys that count as the agent at a row); both must give the
stand-alone answer on every case. `seat._rep` (rep_of's key reading) must read a standing added key as the agent's identity over the row's own past."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_agent_keys as C  # noqa: E402
import agent_keys as M  # noqa: E402
import seat as S  # noqa: E402

PLANTS = ("add_word_unread", "added_key_unread", "agent_person_unread", "agent_live_now_unread", "agent_first_kept")


def seat_rows(rows):
    """The stand-alone rows in seat.py's vocabulary."""
    out = []
    for r in rows:
        k, nm = r["kind"], tuple(r.get("names", ()))
        if k == "rec":
            out.append(S.R(r["id"], "offer", r["by"], nm, to=(r["key"],), scope="registered", obj=r["key"], conf="self", identity=(r["says"],) if r["says"] else ()))
        elif k == "bind":
            out.append(S.R(r["id"], "offer", r["by"], nm, to=(r["owner"],), scope="owner", obj=r["agent"], conf="self", target_kind=r["leaf"],
                           cosigned=r["cosign"], until=r.get("until")))
        elif k == "unbind":
            out.append(S.R(r["id"], "withdraw", r["by"], nm, target=r["binding"]))
        else:
            out.append(S.R(r["id"], k, r["by"], nm, **{a: b for a, b in r.items() if a not in ("id", "kind", "by", "names")}))
    return out


def asked(rows, who="x", person=None):
    P = seat_rows(rows)
    by = {q["id"]: q for q in P}
    return S.agent_counts(P, by[who], person or ((lambda k: k) if "agent_person_unread" in S.MUT else M.person))


def keys_at(rows, who="x", a="a", person=None):
    P = seat_rows(rows)
    person = person or ((lambda k: k) if "agent_person_unread" in S.MUT else M.person)
    return S.agent_keys_at_row(P, a, who, person)


def problems():
    bad = []
    both = [(n, r, w) for n, r, w, _ in C.CASES] + [(n, r, wt) for n, r, wt, _ in C.TWO]
    for name, rows, want in both:
        got = asked(rows)
        if got != want: bad.append((name, "seat.agent_counts", got, want))
        if any(r["id"] == "x" for r in rows) and any(r["kind"] == "x" and r["id"] == "x" for r in rows) and not any(r["id"] == "xz" for r in rows):
            # the whole set: the first key where no end of it stands against the row, and the added key where the row counts
            held = M.Held(rows)
            first = all(M.reaches(held, e, "x") for e in M.revocations(held, "a"))
            want_keys = ({"a"} if first else set()) | ({"k"} if want == C.A else set())
            got = set(keys_at(rows))
            if got != want_keys: bad.append((name, "seat.agent_keys_at_row", sorted(got), sorted(want_keys)))
    for name, rows, want, live in [(n, r, w, l) for n, r, w, l in C.CASES]:
        P = seat_rows(rows)
        person = (lambda k: k) if "agent_person_unread" in S.MUT else M.person
        got = tuple(S.agent_live(P, "k", 0, person))
        if got != live: bad.append((name, "seat.agent_live", got, live))
        if S.agent_first_live(P, "a", person) != M.first_live(M.Held(rows), "a"): bad.append((name, "seat.agent_first_live"))
    terms = [(C.RA, C.T, C.add("d", "o", "t", until=5))]
    for now, want in ((4, ("d",)), (5, ())):
        got = tuple(S.agent_live(seat_rows(list(terms[0])), "k", now, M.person))
        if got != want: bad.append(("the add's term against the caller's instant", now, got, want))
    for name, rows, wt, wz in C.TWO:
        got = asked(rows, "xz")
        if got != wz: bad.append((name, "seat.agent_counts kz", got, wz))
        got = "kz" in keys_at(rows, "xz")
        if got != (wz == C.A): bad.append((name, "seat.agent_keys_at_row kz", got, wz == C.A))
    return bad


def rep_cases():
    """_rep over the rows of a row's own past: a standing added key reads as the agent; a key no add names reads as itself or nobody as before."""
    bad = []
    rows = seat_rows(C.BASE + [C.x("x", "d")])
    past = [q for q in rows if q["id"] in ("ra", "t", "d")]
    if S._rep(past, "k") != "a": bad.append(("_rep of a standing added key", S._rep(past, "k"), "a"))
    if S._rep([q for q in rows if q["id"] in ("ra", "t")], "k") == "a": bad.append(("_rep with no add in the past", "a", "not a"))
    ended = seat_rows(C.BASE + [C.unbind("ub", "o", "t", "d")])
    if S._rep(ended, "k") == "a": bad.append(("_rep after the binding's end", "a", "not a"))
    # every subset of the two-owner world: seat.py's answer is the stand-alone model's, for the owner's row and the other side's
    allr, n = C.WORLD + [C.OWN, C.RIVAL, C.SELF], 0
    for m in range(1 << len(allr)):
        rows = [r for i, r in enumerate(allr) if m >> i & 1]
        ids = {r["id"] for r in rows}
        for who in ("x", "xz"):
            if who in ids:
                want = C.asked(rows, who)
                got = asked(rows, who)
                if got != want: bad.append(("two-owner world subset", sorted(ids), who, got, want))
        n += 1
    # K3: the added key's own statement over a class `agent` row is its word that it is a machine's key, read by the one kind reading (kinds_in, kinds_at_in)
    want = {"k": frozenset({"agent"}), "o": frozenset()}
    for who, w in want.items():
        got = S.kinds_in(rows, who)
        if got != w: bad.append(("kind of " + who + " through kinds_in", got, w))
    got = S.kinds_at_in(rows, "x", "k")
    if got != want["k"]: bad.append(("kind of k at a row of its own through kinds_at_in", got, want["k"]))
    other = seat_rows([C.RA, C.T, C.add("d", "o", "t", cls="phone"), C.x("x", "d")])
    if S.kinds_in(other, "k"): bad.append(("kind of a key added as another class", S.kinds_in(other, "k"), frozenset()))
    silent = seat_rows([C.RA, C.T, C.add("d", "o", "t", own=False), C.x("x", "d")])
    if S.kinds_in(silent, "k"): bad.append(("kind of a key that made no statement", S.kinds_in(silent, "k"), frozenset()))
    return bad


def stated(rows):
    """A row's stated instant `at` is `asserted_at` to the crate (SeatRow::asserted); an end of a key that names the rows it holds good is `key_end` there
    (`SeatRow::key_end_through`), which the key lane's own `revoke` (revoke-all) is not."""
    rows = [dict(r, asserted_at=r["at"]) if r.get("at") is not None else r for r in rows]
    return [dict(r, kind="key_end") if r["kind"] == "revoke" else r for r in rows]


def fixture(with_refs):
    """Each case of check_agent_keys.py as seat.py's rows (after `seat.present`), with the row asked, whose it is (seat.agent_counts), and the keys that count as
    agent `a` at it (seat.agent_keys_at_row); the crate replays them (tests/agent_keys.rs)."""
    assert not problems() and not rep_cases()
    out = []
    both = [(n, r, w, None, lv) for n, r, w, lv in C.CASES] + [(n, r, wt, wz, None) for n, r, wt, wz in C.TWO]
    for name, rows, want, want_z, live in both:
        P = S.present(seat_rows(rows))
        for who, w in (("x", want), ("xz", want_z)):
            if w is None or not any(r["id"] == who for r in rows): continue
            by = {q["id"]: q for q in P}
            got = S.agent_counts(P, by[who], M.person)
            assert got == w, (name, who, got, w)
            keys = sorted(S.agent_keys_at_row(P, "a", who, M.person))
            refs = {}
            out.append({"name": name + ("" if who == "x" else " (the rival's row)"), "rows": stated(with_refs(P, refs)), "refs": refs, "ask": who,
                        "want": list(w), "keys": keys,
                        "words": {q["id"]: (list(S.word_of(q))[0] if S.word_of(q) is not None and "agent" in S.word_of(q)[1] else None) for q in P if q["kind"] == "add"},
                        "live": None if live is None or who != "x" else list(live), "first_live": S.agent_first_live(P, "a", M.person)})
    # the add's own term against the caller's instant (K10): live before it, not at it
    P = S.present(seat_rows([C.RA, C.T, C.add("d", "o", "t", until=5)]))
    refs = {}
    out.append({"name": "the add's term against the caller's instant", "rows": stated(with_refs(P, refs)), "refs": refs, "ask": "d", "want": ["no"], "keys": None,
                "words": {}, "live": None, "first_live": True, "live_at": [[now, list(S.agent_live(P, "k", now, M.person))] for now in (4, 5)]})
    return {"source": "models/causal_kernel/check_agent_keys_seat.py", "cases": out}


def main():
    bad = problems() + rep_cases()
    for b in bad[:20]: print("DIFF", b)
    missed = 0
    for p in PLANTS:
        S.MUT.add(p)
        try: hit = problems() + rep_cases()
        finally: S.MUT.discard(p)
        print("  plant %-22s %s" % (p, "caught: " + str(hit[0][0]) if hit else "NOT CAUGHT"))
        missed += not hit
    n = len(C.CASES) + len(C.TWO)
    print("RESULT: %s: %d cases through seat.py and the stand-alone model, %d of %d planted breaks caught"
          % ("ok" if not bad and not missed else "%d problems" % (len(bad) + missed), n, len(PLANTS) - missed, len(PLANTS)))
    return 1 if bad or missed else 0


if __name__ == "__main__":
    sys.exit(main())
