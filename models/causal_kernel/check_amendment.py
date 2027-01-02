#!/usr/bin/env python3
"""
check_amendment.py: an agent's identity amendments and the profile chain they derive (amendment.py; CC 3.1.5,
CC 2.7.11, CC 4.3). Checked three ways.

    case table   every case of amendment.CASES: the reference gives the hand-written answer, reversed and rotated
    fixture      crates/ciris-kernel/tests/fixtures/amendment.json: the reference, run on each case's rows, gives
                 the answer the fixture states (kernel_fixtures.py --check compares the bytes)
    every world  every history to a bound (`--rows N`, default 3), built amendment by amendment over a fixed pool of
                 responses (POOL, each labelled by hand with what it authorises), every amendment naming no
                 predecessor or an earlier amendment, citing any response of the pool (or one not held, or one whose
                 head is not held), with the approved digest or another. Every history is compared:

        oracle          against an oracle written apart from the reference: a link counts exactly where it and
                        every link on its `prev` path are authorised (the pool's hand labels and the digest),
                        that path ends at the one authorised base, and no link on it has an authorised sibling
                        (another authorised link naming the same predecessor, or a second base); the state is
                        unanchored with no authorised base, contested where a counted link (or the root) has two
                        authorised children, anchored otherwise
        undecided       the profile is undecided exactly where resolving one waiting amendment (its response held,
                        authorised, or held, rejected) gives two different chains or states; it names a row a
                        waiting amendment waits on
        order           the answer is the same with the rows reversed
        inert           a further amendment the pool's handed agent approves, naming any predecessor, changes no
                        chain and no state
        digests         the digests are the chain's links' digests, in order
        approver        every counted link's response is signed, at the head it names, by the conferrer or the
                        person in the unscoped seat (the seat table read at that head)

    Plants in the reference (PLANTS, amendment.MUT), each caught by the case it names.

    python3 -I check_amendment.py [--rows N]      exit 1 on any difference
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
import amendment as AM  # noqa: E402

FIXTURE = os.path.join(ROOT, "crates", "ciris-kernel", "tests", "fixtures", "amendment.json")
A, S, P, G, D, X = AM.A, AM.S, AM.P, AM.G, AM.D, AM.X

# planted breaks in the reference, each with the case that catches it
PLANTS = [
    ("handed_approves", "handed_agent"),          # an agent handed the answering authorises an amendment
    ("domain_approves", "domain_seat"),           # a domain seat authorises an amendment
    ("not_at_head", "earlier_head_holds"),        # the seat is read at the newest head, not the response's
    ("digest_unchecked", "digest_mismatch"),      # the amendment's digest is not compared
    ("fork_counts", "fork"),                      # a contested fork is counted (the least id)
    ("no_base_counts", "no_base"),                # with no base, a link is counted
    ("rejected_counts", "rejected"),              # a rejection authorises
    ("digest_first", "unauthorised_before_mismatch"),   # the digest is read before the seat
    ("conferrer_unlicensed", "conferrer_never_unlicensed"),   # the conferrer is read as unlicensed
    ("prev_unheld_detached", "prev_not_held"),    # a link whose predecessor is not held is detached
]

# the pool of responses, each with what it authorises by hand: "yes" (with digest d1, or d2 for rX2), "no", or
# "wait" (on the row named)
POOL = [
    (AM.resp("rS"), "yes"),                                    # the conferrer at h1
    (AM.resp("rP", signer=P), "yes"),                          # the unscoped person at h1
    (AM.resp("rP2", signer=P, head="h2"), "no"),               # the person, at h2 where it is unseated
    (AM.resp("rX2", signer=X, head="h2", digest="d2"), "yes"),  # X, unscoped at h2 only
    (AM.resp("rG", signer=G), "no"),                           # an agent handed the answering
    (AM.resp("rD", signer=D, domain="medical"), "no"),         # a domain seat, in its domain
    (AM.resp("rR", outcome="rejected"), "no"),                 # a rejection
    (AM.resp("rN", digest=None), "no"),                        # an approval carrying no digest
    (AM.resp("rH", head="h9"), "wait:h9"),                     # its head not held
]
LABEL = {r["id"]: w for r, w in POOL}
LABEL["r9"] = "wait:r9"                                        # a response not held
CITES = [r["id"] for r, _ in POOL] + ["r9"]
RESP = {r["id"]: r for r, _ in POOL}


def choices(prev):
    """Every amendment that may come next after the amendments `prev`."""
    out = []
    for p in [None] + [a["id"] for a in prev]:
        for c in CITES:
            for d in ("d1", "d2"):
                out.append(lambda i, p=p, c=c, d=d: AM.amend(i, digest=d, authorized_by=c, prev=p))
    return out


def histories(max_rows):
    """Every history of up to `max_rows` amendments, built one by one."""
    def go(rows):
        yield rows
        if len(rows) >= max_rows:
            return
        for mk in choices(rows):
            yield from go(rows + [mk("a%d" % len(rows))])
    yield from go([])


def pool_rows():
    return [r for r, _ in POOL]


def oracle_auth(a):
    """By hand: True (authorised), False, or ("wait", id)."""
    lab = LABEL[a["authorized_by"]]
    if lab.startswith("wait:"):
        return ("wait", lab[len("wait:"):])    # the seat is read before the digest (ruled 2026-12-01)
    return lab == "yes" and a["digest"] == RESP[a["authorized_by"]]["digest"]


def oracle(amends):
    """(state, counted ids in chain order) where no amendment waits, or None where one does."""
    au = {a["id"]: oracle_auth(a) for a in amends}
    if any(isinstance(v, tuple) for v in au.values()):
        return None
    good = [a for a in amends if au[a["id"]] is True]
    by = {a["id"]: a for a in good}
    bases = [a for a in good if a["prev"] is None]

    def siblings(a):
        return [b for b in good if b["id"] != a["id"] and b["prev"] == a["prev"]]

    def counts(a, seen=()):
        if a["id"] in seen or siblings(a):
            return False
        if a["prev"] is None:
            return True
        up = by.get(a["prev"])
        return up is not None and counts(up, seen + (a["id"],))

    counted = [a for a in good if counts(a)]
    chain = []
    while True:
        nxt = [a for a in counted if a["prev"] == (chain[-1]["id"] if chain else None)]
        if not nxt:
            break
        chain.append(nxt[0])
    if not bases:
        state = "unanchored"
    elif len(bases) > 1 or any(len([b for b in good if b["prev"] == c["id"]]) > 1 for c in chain):
        state = "contested"
    else:
        state = "anchored"
    if len(chain) != len(counted):
        return ("broken", [a["id"] for a in counted])
    return (state, [a["id"] for a in chain])


class Run:
    def __init__(self):
        self.bad = {}
        self.worlds = 0
        self.undecided = 0

    def fail(self, prop, rows, note):
        self.bad.setdefault(prop, (note, rows))

    def world(self, amends):
        self.worlds += 1
        rows = pool_rows() + amends
        a = AM.answer(rows)
        st = a["state"]
        # oracle
        o = oracle(amends)
        if o is not None and (st, a["chain"]) != o:
            self.fail("oracle", amends, "reference %s %s, oracle %s" % (st, a["chain"], o))
        # undecided: resolve each waiting amendment both ways
        waits = [x for x in amends if a["rows"][x["id"]][0] == "waits"]
        differs = []
        for w in waits:
            rest = [x for x in rows if x["id"] != w["id"]]
            yes = AM.answer(rest + [dict(w, authorized_by="rS", digest="d1")])
            no = AM.answer(rest + [dict(w, authorized_by="rR")])
            yes = (yes["state"], yes["chain"])
            no = (no["state"], no["chain"])
            if yes != no:
                differs.append(a["rows"][w["id"]][1])
        if isinstance(st, tuple):
            self.undecided += 1
            if not differs or st[1] not in differs:
                self.fail("undecided", amends, "%s, resolutions that differ wait on %s" % (st, differs))
        elif differs:
            self.fail("undecided", amends, "%s, yet resolving a wait on %s changes it" % (st, differs))
        # order
        if AM.answer(list(reversed(rows))) != a:
            self.fail("order", amends, "reversed differs")
        # inert
        for p in [None] + [x["id"] for x in amends]:
            b = AM.answer(rows + [AM.amend("z", authorized_by="rG", prev=p)])
            if (b["state"], b["chain"]) != (st, a["chain"]):
                self.fail("inert", amends, "a handed approval naming %s: %s %s" % (p, b["state"], b["chain"]))
        # digests
        by = {x["id"]: x for x in amends}
        if a["digests"] != [by[i]["digest"] for i in a["chain"]]:
            self.fail("digests", amends, "%s for %s" % (a["digests"], a["chain"]))
        # approver
        for i in a["chain"]:
            r = RESP[by[i]["authorized_by"]]
            if AM.SEATS.get(r["head"], {}).get(r["signer"]) not in AM.APPROVERS:
                self.fail("approver", amends, "%s counted on %s" % (i, r["id"]))


def worlds_fixture(max_rows=2):
    """Every history of up to `max_rows` amendments with the reference's answer, for tests/amendment.rs. The pool
    of responses is written once; each world lists its amendments."""
    out = []
    for amends in histories(max_rows):
        if amends:
            out.append({"amendments": amends, "answer": AM.enc(AM.answer(pool_rows() + amends))})
    return {"about": "every history of up to %d amendments check_amendment.py builds over its pool of responses, "
                     "with amendment.answer for A" % max_rows, "agent": A, "seats": AM.SEATS, "pool": pool_rows(),
            "worlds": out}


def main():
    rows_max = 3
    if "--rows" in sys.argv:
        rows_max = int(sys.argv[sys.argv.index("--rows") + 1])
    problems = []
    n, ps = AM.check_cases()
    problems += ps
    if os.path.exists(FIXTURE):
        fx = json.load(open(FIXTURE, encoding="utf-8"))
        for c in fx["cases"]:
            got = AM.enc(AM.answer(c["rows"], agent=c["agent"], seats=c["seats"]))
            if got != c["answer"]:
                problems.append("fixture %s: %s, reference %s" % (c["name"], c["answer"], got))
    else:
        problems.append("fixture not found: %s" % FIXTURE)
    run = Run()
    for amends in histories(rows_max):
        run.world(amends)
    for prop, (note, rows) in sorted(run.bad.items()):
        problems.append("%s: %s\n    %s" % (prop, note, "\n    ".join(map(str, rows))))
    if run.undecided == 0:
        problems.append("undecided: no history was undecided")
    caught = 0
    for mut, case in PLANTS:
        AM.MUT.clear()
        AM.MUT.add(mut)
        try:
            _, got = AM.check_cases()
        finally:
            AM.MUT.clear()
        if any(g.startswith(case + ":") for g in got):
            caught += 1
        else:
            problems.append("plant %s: not caught by %s" % (mut, case))
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases; %d histories of up to %d amendments, undecided %d times; plants caught %d of %d"
          % ("ok" if not problems else "%d problems" % len(problems), n, run.worlds, rows_max, run.undecided,
             caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
