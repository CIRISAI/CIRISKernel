#!/usr/bin/env python3
"""Every registered family has one answer to the lock (CC 4.5.13: a community with no duty holder): data/lock_table.tsv against
data/family_model.json and data/family_placement.json. A family registered without an answer fails here.

    python3 -I models/causal_kernel/check_lock_table.py
"""
import json
import os
import sys

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data")
VALUES = ("free", "exempt", "door", "stopped", "by_act")
TEXT_EXEMPT = ("ballot:moderator", "ballot:moderator_acceptance", "ballot:moderator_decline", "ballot:moderation_action", "objection:{state}")


def rows(text):
    return [ln.split("\t") for ln in text.splitlines() if ln.strip() and not ln.startswith("#")][1:]


def problems(table, families, allowed):
    out, seen = [], {}
    for r in table:
        if len(r) != 4: out.append("a row of %d cells: %s" % (len(r), r[:1])); continue
        f, v, basis, _ = r
        if f in seen: out.append("two rows: " + f)
        seen[f] = v
        if f not in families: out.append("not registered: " + f)
        if v not in VALUES: out.append("%s: no value %r" % (f, v))
        if not basis.strip(): out.append(f + ": no basis")
        if v == "by_act":
            parts = [x.split("=") for x in basis.split("; ")]
            if len(parts) < 2 or any(len(x) != 2 or not x[0].strip() or x[1] not in VALUES[:4] for x in parts):
                out.append(f + ": by_act is `label=value; label=value`")
        if v == "free" and "targeted_room" in allowed.get(f, ()) and not basis.startswith(("P1 ", "P2 ", "P3 ")):
            out.append(f + ": free in a room, and no principle named")
        if v == "door" and "targeted_room" not in allowed.get(f, ()): out.append(f + ": a post, and never placed in a room")
    out += ["no answer to the lock: " + f for f in families if f not in seen]
    out += ["the text exempts it: " + f for f in TEXT_EXEMPT if seen.get(f) != "exempt"]
    return out


def main():
    fams = [r["family"] for r in json.load(open(os.path.join(DATA, "family_model.json"), encoding="utf-8"))["rows"]]
    pl = json.load(open(os.path.join(DATA, "family_placement.json"), encoding="utf-8"))["families"]
    allowed = {f["family"]: f.get("allowed") or [] for f in (pl.values() if isinstance(pl, dict) else pl)}
    table = rows(open(os.path.join(DATA, "lock_table.tsv"), encoding="utf-8").read())
    bad = problems(table, fams, allowed)
    first = next(r for r in table if r[1] == "free")
    plants = {
        "a family with no row": (table[1:], fams),
        "a new family registered": (table, fams + ["new:family"]),
        "a family twice": (table + [table[0]], fams),
        "a value of its own": ([[first[0], "maybe"] + first[2:]] + [r for r in table if r is not first], fams),
        "a post that is never in a room": ([[r[0], "door"] + r[2:] if r[0] == "community:listing" else r for r in table], fams),
        "a by_act without values": ([[r[0], r[1], "it depends", r[3]] if r[1] == "by_act" else r for r in table], fams),
        "free in a room without a principle": ([[r[0], r[1], "no act", r[3]] if r[0] == "custody:{kind}" else r for r in table], fams),
        "a ballot stopped": ([[r[0], "stopped"] + r[2:] if r[0] == "ballot:moderator" else r for r in table], fams),
    }
    caught = sum(bool(problems(t, f, allowed)) for t, f in plants.values())
    for b in bad: print("  " + b)
    count = {v: sum(r[1] == v for r in table) for v in VALUES}
    ok = not bad and caught == len(plants)
    print("RESULT: %s: %d families, %s; %d ask the text; %d of %d planted breaks caught" % (
        "ok" if ok else "%d problems" % len(bad), len(fams), ", ".join("%d %s" % (count[v], v) for v in VALUES),
        sum(bool(r[3].strip()) for r in table), caught, len(plants)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
