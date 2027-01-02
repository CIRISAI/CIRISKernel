#!/usr/bin/env python3
"""
check_count_waits.py: count_waits.py against COUNT_WAITS.md (CIRISKernel#250; CC 4.5.13 at rc27). The scene: C reports the item c1 in the room g. A moderator's withhold or
approve-to-keep, or a member's ballot, answers the report and names a row behind its own head (`h9`) that the reader does not hold: it is held and does not conclude. Four
answers (A is a moderator, B a member; each has a device on its list): A's withhold and A's approve-to-keep signed by A's device (`p1b`), B's ballot under the device's own name
(`p4b`) and under B's name (`p4`); each with the device on the list and with it removed beside the answer. Each case gives the state the report reads today and with the function.

    python3 -I check_count_waits.py      exit 1 on any difference; the table of cases is printed
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import check_acts_by_person as AP  # noqa: E402
import check_deputy_act as DA  # noqa: E402
import check_moderation as CM  # noqa: E402
import check_reports as CR  # noqa: E402
import count_waits as CW  # noqa: E402
import moderation as M  # noqa: E402
import seat as ST  # noqa: E402

SECS, OPENED = CR.SECS, CR.OPENED
CLOSED_NOW = OPENED + SECS + 1
ROOM = "g"
NONE, OUT = "none", "no_outcome"

A1B = AP.add("a1b", "S1", "p1b", ("p1",), ("S1",))
A1C = AP.add("a1c", "S1", "p1c", ("p1", "p1b"), ("a1b",))
A4B = AP.add("a4b", "S4", "p4b", ("p4",), ("S4",))
A4C = AP.add("a4c", "S4", "p4c", ("p4", "p4b"), ("a4b",))
E1B = AP.evict("e1b", "S1", "p1b", ("p1", "p1c"), ("a1c",))
E4B = AP.evict("e4b", "S4", "p4b", ("p4", "p4c"), ("a4c",))
RP = dict(CR.report("rp"), head=("g",), obj=ROOM)
BASE = CM.IW + [AP.SP[1], AP.SP[4], A1B, A1C, A4B, A4C, RP]
EDGE = ST.offer("e1", "p1", "p3", "moderate", ROOM, "seat", ("g",), under="g")
ACC = ST.accept("ae", "p3", "e1")


def held(i, kind, signer, names=(), **kw):
    """A held answer of the report that waits: it names the report and a row behind its own head (`h9`), not held."""
    return CK.row(i, kind, signer, ("h9", "rp") + tuple(names), obj=ROOM, head=("h9",), of="c1", **kw)


KIND = {"A's withhold": "content_class:harm", "A's approve-to-keep": "approve_keep", "B's ballot": "ballot"}


def scene(rows):
    S = CK.arrive(rows, AP.RULE)
    return S, [(r, S.waiting[r["id"]]) for r in rows if r["id"] in S.waiting]


def reading(rows, vote="none", keep=False):
    """(the ids waited for, the state today, the state with the function)."""
    S, waiting = scene(rows)
    waits = CW.waits_for(S, waiting, "rp")
    r = {"opened": OPENED, "vote": vote, "keep": keep}
    today = M.report_result(S, "c1", ROOM, "rp", r, SECS, CLOSED_NOW)
    return waits, today[1], CW.outcome(S, "c1", ROOM, "rp", r, SECS, CLOSED_NOW, waits)[1]


def ans(who, signer, removed=False, extra=()):
    rows = BASE + [held("w1", KIND[who], signer)] + list(extra)
    return rows + ([E1B if signer == "p1b" else E4B] if removed else [])


CASES = []   # (name, rows, vote, want waits, want state today, want state now)
for who, signer, label in (("A's withhold", "p1b", "A's withhold (A's device)"), ("A's approve-to-keep", "p1b", "A's approve-to-keep (A's device)"),
                           ("B's ballot", "p4b", "B's ballot under the device's own name"), ("B's ballot", "p4", "B's ballot under B's name")):
    CASES.append(("%s, the device on the list" % label, ans(who, signer), "none", ["w1"], "removed", OUT))
    CASES.append(("%s, the device removed beside it" % label, ans(who, signer, True), "none", ["w1"] if signer == "p4" else [], "removed",
                  OUT if signer == "p4" else "removed"))
CASES += [
    ("a stranger's held ballot: a key no held row links to a person seated there makes no wait", BASE + [held("w1", "ballot", "zz")], "none", [], "removed", "removed"),
    ("a member's held decision: a member that is no holder of `moderate` holds nothing off", ans("A's withhold", "p4"), "none", [], "removed", "removed"),
    ("a held row that names no report of the count makes no wait", BASE + [CK.row("w1", "ballot", "p4", ("h9", "g"), obj=ROOM, head=("h9",), of="c1")], "none", [], "removed", "removed"),
    ("the answer withdrawn by its signer: the wait ends, undefended again", ans("B's ballot", "p4", extra=[CK.row("wd", "flag_withdraw", "p4", ("w1",), target="w1")]),
     "none", [], "removed", "removed"),
    ("a withdrawal by another key ends nothing", ans("B's ballot", "p4", extra=[CK.row("wd", "flag_withdraw", "p3", ("w1",), target="w1")]), "none", ["w1"], "removed", OUT),
    ("the named row arrives: the row is kept and counted, no wait (a moderator's withhold answers the report)",
     BASE + [CK.row("h9", "post", "p1", ("g",), room=ROOM), CK.row("w1", "content_class:harm", "p1", ("h9", "rp"), obj=ROOM, head=("h9",), of="c1")], "none", [], "held", "held"),
    ("one counted vote beside a held answer: the gate is read from the vote that concluded", ans("B's ballot", "p4"), "against", ["w1"], "gated", "gated"),
    ("one counted vote to keep beside a held answer: kept from the vote", ans("B's ballot", "p4"), "for", ["w1"], "shown", "shown"),
    ("a moderator's own act ends it at once: a concluded withhold beside a held answer", ans("B's ballot", "p4", extra=[CK.row("f2", "content_class:harm", "p1", ("g", "c1", "rp"), obj=ROOM, head=("g",), of="c1", window="moderation_overturn")]),
     "none", ["w1"], "held", "held"),
]
DEP = [DA.G, CM.IC1, DA.EDGE("e1", "p1", "p3", "moderate"), DA.ACC(), RP]
CASES.append(("a deputy's held decision holds it off too", DEP + [held("w1", "approve_keep", "p3", ("e1", "ae"), under_edge="e1")], "none", ["w1"], "removed", OUT))
CASES.append(("a deputy's edge the deputy never accepted: no wait", DEP[:3] + [RP, held("w1", "approve_keep", "p3", ("e1",), under_edge="e1")], "none", [], "removed", "removed"))
PLANTS = ("target_unread", "ballot_any_key", "decision_any_member", "deputy_unread", "stranger_waited", "removed_unread", "withdrawn_unread", "withdrawn_any", "state_removes",
          "state_gates")


def room_rows(name, rows):
    return CM.IW + rows if name.startswith("a deputy") else rows


def check():
    bad = []
    for nm, rows, vote, waits, today, now in CASES:
        for order in (lambda r: r, lambda r: r[::-1]):
            rs = order(rows)
            got = reading(rs, vote)
            want = (waits, today, now)
            # the deputy scene is founded by its own room record: the order of arrival is read by `arrive` (a row waits for what it names)
            if got != want:
                bad.append("%s: got %s, want %s" % (nm, got, want))
                break
    return bad


def fixture(with_refs):
    """The cases for the crate (tests/count_waits.rs): the kept rows (arrived in the order given), the rows held that wait, the ids concluded, the report, the waits and the
    state today and with the function."""
    out = []
    for nm, rows, vote, waits, today, now in CASES:
        S, waiting = scene(rows)
        refs = {}
        wrows = [w for w, _ in waiting]
        out.append({"name": nm, "rows": with_refs(S.rows, refs), "waiting": with_refs(wrows, refs), "refs": refs, "concluded": sorted(r["id"] for r in S.rows if S.C.get(r["id"])),
                    "report": "rp", "room": ROOM, "waits": waits, "today": today, "now": now})
    return out


def answers():
    return [reading(rows, vote) for _n, rows, vote, *_ in CASES]


def table():
    print("%-104s %-8s %-10s %s" % ("case", "waits", "today", "with the function"))
    for nm, rows, vote, *_ in CASES:
        w, t, n = reading(rows, vote)
        print("%-104s %-8s %-10s %s" % (nm[:104], ",".join(w) or "-", t, n))


def main():
    bad = check()
    for b in bad:
        print("FAIL", b)
    base = answers()
    caught = 0
    for p in PLANTS:
        CW.MUT.add(p)
        try:
            if answers() != base:
                caught += 1
            else:
                print("planted break not caught:", p)
        finally:
            CW.MUT.discard(p)
    table()
    ok = not bad and caught == len(PLANTS)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught" % ("ok" if ok else "FAIL", len(CASES), caught, len(PLANTS)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
