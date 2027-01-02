#!/usr/bin/env python3
"""
check_token_reasons.py: the reasons a yes-or-no function of the crate gives as the Constitution's own token (evidence/missing_tokens.tsv,
class `decided`): the model's function gives the same token for each case, and the crate's typed sibling must give it too
(tests/token_reasons.rs replays `token_reasons.json`).

    key_end.WF_WHY    a key record refused at the door: `key_record_out_of_window` (CC 2.6.1.8) and the crate's own words for the other breaks
    accord_halt.admission_why   the halt that refuses an admitted unit's effect: `admission_halted` (CC 2.7.11)

`fixture()` is the case table. Run `python3 -I -B check_token_reasons.py`: each case, and each planted break must change a case.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import accord_halt as AH  # noqa: E402
import key_end as KE  # noqa: E402

CEIL = KE.CEIL


def rec(name, typ, vf, vu, room=False, succ_of=None, sigs=("A",), want=None):
    return {"name": name, "row": {"id": "r", "kind": "rec", "key": "A", "signer": "A", "names": [], "typ": typ, "room": room, "vf": vf, "vu": vu,
                                  "succ_of": succ_of, "at_old": None, "sigs": list(sigs), "family": "rec"}, "want": want}


OUT, START, SIG = "key_record_out_of_window", "end_not_after_start", "signature_missing"
RECORDS = [
    rec("a node's record with no end is refused", "node", 0, None, want=OUT),
    rec("a person's record with no end stands", "user", 0, None, want=None),
    rec("a person's record that states an end is refused", "user", 0, 5, want=OUT),
    rec("a node's record inside the ceiling stands", "node", 0, 5, want=None),
    rec("a node's record at exactly the ceiling stands", "node", 0, CEIL, want=None),
    rec("a node's record one over the ceiling is refused", "node", 0, CEIL + 1, want=OUT),
    rec("an end at the start covers nothing", "node", 3, 3, want=START),
    rec("an end before the start covers nothing", "node", 3, 2, want=START),
    rec("a record not signed by its key", "node", 0, 5, sigs=("B",), want=SIG),
    rec("a rotation signed by the new key alone", "node", 0, 5, succ_of="B", sigs=("A",), want=SIG),
    rec("a rotation signed by both keys stands", "node", 0, 5, succ_of="B", sigs=("A", "B"), want=None),
    rec("a room key with no end stands", "node", 0, None, room=True, want=None),
    rec("an end over the ceiling is refused before a missing signature", "node", 0, CEIL + 1, sigs=("B",), want=OUT),
    rec("an end at the start is read before a missing signature", "node", 2, 2, sigs=("B",), want=START),
]
STATES = [(("unreached",), None), (("waits",), None), (("latch",), "admission_halted"), (("stands", None), "admission_halted"),
          (("stands", 90), "admission_halted"), (("lapsed",), None), (("resumed",), None)]


def problems():
    bad = []
    for c in RECORDS:
        row = dict(c["row"])
        row["_fed_binding_held"] = False
        got = KE.WF_WHY(row)
        if got != c["want"] or KE.WF(row) != (c["want"] is None):
            bad.append((c["name"], got, c["want"]))
    for st, want in STATES:
        if AH.admission_why(st) != want:
            bad.append((st, AH.admission_why(st), want))
    return bad


def fixture():
    return {"ceil": CEIL, "required": sorted(KE.END_REQUIRED), "forbidden": sorted(KE.END_FORBIDDEN),
            "records": [{"name": c["name"], "row": c["row"], "want": c["want"]} for c in RECORDS],
            "halts": [{"state": list(st), "want": want} for st, want in STATES]}


PLANTS = ("no_ceiling", "end_on_person", "end_closed", "rotation_one_sig")


def main():
    bad = problems()
    for b in bad[:12]:
        print("DIFF", b)
    missed = 0
    for p in PLANTS:
        KE.MUT.add(p)
        try:
            hit = problems()
        finally:
            KE.MUT.discard(p)
        if not hit:
            missed += 1
            print("PLANT NOT CAUGHT", p)
    print("token_reasons: %d record cases, %d halt states, %d plants, %d differences, %d missed" % (len(RECORDS), len(STATES), len(PLANTS), len(bad), missed))
    return 1 if bad or missed else 0


if __name__ == "__main__":
    sys.exit(main())
