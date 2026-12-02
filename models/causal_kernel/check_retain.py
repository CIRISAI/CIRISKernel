#!/usr/bin/env python3
"""
check_retain.py: what a store may drop beneath its own checkpoint (K29; CC 2.7.10).

    "It MAY then drop the bytes of rows beneath a checkpoint, as this section allows."
    "For every row whose bytes it drops, a node keeps the row's digest, the digests it names, the fields a rule
     reads, and its conclusion."
    "Any other act is kept whole, with its receipts and every cut of it."
    "A checkpoint binds nobody."

For each history of purge.py (the rows, and its pool held too, above or concurrent with the checkpoint) and each
checkpoint (the node's own over the history's tips, its own over the tips of each prefix, and another node's over the
same tips), purge.may_drop answers for every row, and the answer is held to these:

    (i)   a row not beneath the node's own checkpoint is kept; another node's checkpoint licenses nothing;
    (ii)  a row under a duty of the never-purge list (a deletion duty outranking it) is kept; a deleted one beneath is stubbed;
    (iii) a counted act not final at the node's own head is kept whole, with its receipts and cuts;
    (iv)  a stub keeps the digest, the named digests, the rule fields and the conclusion of the row;
    (v)   nothing beneath a prefix checkpoint is stubbed that purge at the whole store keeps (a smaller licence is a smaller drop);
    (vi)  each MUTATION is caught: others_checkpoint_drops, concurrent_drops, unfinal_dropped, stub_drops_names, kept_set_unread.

    python3 -I check_retain.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import purge as P  # noqa: E402


def tips(rows):
    named = {n for r in rows for n in r["names"]}
    return tuple(sorted(r["id"] for r in rows if r["id"] not in named))


def cases(reading="broad"):
    """(label, history, store, own, ck row id) for each checkpoint variant of each history."""
    for h in P.HISTORIES:
        rows, own = h["rows"], h["own"]
        for label, signer, k in [("own, over every row", own, len(rows)), ("another node's, over every row", "Z", len(rows))] + [
                ("own, over the first %d rows" % k, own, k) for k in range(len(rows))]:
            held = rows[:k]
            ck = {"id": "ck", "kind": "checkpoint", "signer": signer, "names": tips(held), "digest": "d", "body": 1}
            for held_pool, extra in (("with the pool held", h["pool"]), ("without the pool", [])):
                yield label + ", " + held_pool, h, dict(P.full_store(rows + extra), ck=ck), own, ck


def violations(plant=None, reading="broad"):
    bad, stubs = [], 0
    for label, h, store, own, ck in cases(reading):
        got = P.may_drop(store, own, h["now"], "ck", reading, plant)
        rows = {i: r for i, r in store.items() if i != "ck"}
        V = P.View(rows, (), own, reading)
        whole = P.purge(rows, own, h["now"], reading)
        beneath, todo = set(), list(ck["names"])
        while todo:
            n = todo.pop()
            if n not in beneath:
                beneath.add(n); todo.extend(rows[n]["names"])
        mine = ck["signer"] == own
        where = "%s: %s [%s]" % (h["name"], "%s", label)
        for i, r in rows.items():
            g, d = got[i], P.duty_of(rows[i])
            deleted = r.get("delete") and "hold" not in d
            stub = g != "keep"
            stubs += stub
            if stub and not (mine and i in beneath):
                bad.append(where % ("%s dropped, not beneath the node's own checkpoint" % i))
            if stub and d and not deleted:
                bad.append(where % ("%s dropped under a duty of the kept set" % i))
            if mine and i in beneath and deleted and not stub:
                bad.append(where % ("%s kept against its deletion" % i))
            act = i if r["kind"] == "act" else r.get("of") if r["kind"] in ("ack", "cut") else None
            if act in V.rec and V.rec[act]["kind"] == "act" and V.C[act] and not (V.settled(act) or V.closed_for_me(act)) and stub:
                bad.append(where % ("%s dropped, an act not final at the node's own head (or its receipt or cut)" % i))
            if stub:
                kept = g[1]
                if any(kept.get(k) != r.get(k) for k in P.STUB_KEEPS if k in r) or kept.get("concl") != V.C[i]:
                    bad.append(where % ("%s: the stub does not keep the digest's names, the rule fields and the conclusion" % i))
                if not whole[i].get("stub"):
                    bad.append(where % ("%s dropped, kept whole by purge at the whole store" % i))
    return bad, stubs


def main():
    ok = True
    for reading in ("broad", "narrow"):
        bad, stubs = violations(None, reading)
        print("  [%s] %d variants over %d histories; %d row answers of Stub; %d violations" % (
            reading, sum(1 for _ in cases(reading)), len(P.HISTORIES), stubs, len(bad)), flush=True)
        for b in bad[:20]:
            print("      " + b)
        ok &= not bad and stubs > 0
    for m in P.MAY_DROP_PLANTS:
        bad, _ = violations(m)
        print("  mutation %s: %s (%d violations)" % (m, "caught" if bad else "NOT CAUGHT", len(bad)), flush=True)
        ok &= bool(bad)
    print("RESULT: %s" % ("ok" if ok else "NOT OK"))
    return 0 if ok else 1


def fixture():
    """The cases tests/retain.rs replays (tools/kernel_fixtures.py): per history and checkpoint, every row's answer."""
    out = []
    for reading in ("broad", "narrow"):
        for label, h, store, own, ck in cases(reading):
            got = P.may_drop(store, own, h["now"], "ck", reading)
            rows = [r for i, r in store.items() if i != "ck"]
            out.append({"name": h["name"], "label": label, "reading": reading, "own": own, "now": h["now"],
                        "rows": rows, "ck": {"id": "ck", "signer": ck["signer"], "names": list(ck["names"])},
                        "want": {i: ("keep" if g == "keep" else {"stub": {"names": list(g[1]["names"]), "concl": g[1]["concl"]}})
                                 for i, g in got.items() if i != "ck"}})
    return out


if __name__ == "__main__":
    sys.exit(main())
