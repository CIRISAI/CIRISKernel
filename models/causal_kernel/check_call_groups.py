#!/usr/bin/env python3
"""
check_call_groups.py: which MLS rows of a room's OTHER call groups a store may leave out (ADOPTING.md, "Which MLS rows of a room's OTHER calls a
store may leave out"; the rule holds from 0.12.1).

Every reader world of check_commit.py (the M13 lists, each distinct set of rows once) and every world of check_mls_ended.py (0.17.0; the answers are read with the
ends of the senders' leaves, `waiting` included) is cloned under another call id: its Commits, KeyPackages and
Welcomes are copied (ids suffixed `~z`, the Commits' `call` is `Z`), so the reader is a member of both groups. Each answer about the original group
is read with and without the clone: `welcome_starts`, `commit_head_from`, `branch_standing_from`, `commit_delta_from`, `welcome_counts`,
`key_package_spent_by` (commits of the original group). Each world is put in a class, for the reader's device keys:
    N  no held Welcome cites a Commit that spends one of its KeyPackages
    A  it signed nothing on the group and acknowledged no Commit that spends one of its KeyPackages
    C  every Commit such a Welcome cites is another's and is acknowledged by a row the reader signed
    X  otherwise (a member added again to a call it took part in)
N, A and C must not differ. X is the rule's exception: at least one X world MUST differ, or the exception is empty.
`key_package_served` of a last-resort package: the store gives every held KeyPackage of the device (the clone's included) and no other row of
the other group; that must equal the answer over the whole clone. For each KeyPackage made last-resort, leaving the device's uncited KeyPackages out (with their clones) must change it in some world.
Forms: as the worlds are, and "ACK" (the reader acknowledges every Commit a Welcome cites by a KeyPackage of its own naming it). Two package
variants: the clone has its own KeyPackages, or shares the originals. For key_package_served each KeyPackage is made last-resort and its device's other KeyPackages are dropped and one uncited KeyPackage of the device is added. Deterministic: no sampling inside a world, every world, every device key
of its KeyPackages, every room a vouch names. About 5 minutes.
Planted breaks: x_as_c (the exception is not made: an X world is held to the N/A/C test), served_leftout (an uncited KeyPackage is left out).
"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import check_commit as C  # noqa: E402
import check_mls_ended as CE  # noqa: E402
import mls as M  # noqa: E402
import mls_ended as E  # noqa: E402

MLSK = ("commit", "welcome", "key_package")


def clones(rows, share_kp):
    ids = {r["id"] for r in rows if r["kind"] in MLSK and not (share_kp and r["kind"] == "key_package")}

    def m(x):
        return x + "~z" if isinstance(x, str) and x in ids else x
    out = []
    for r in rows:
        if r["id"] not in ids:
            continue
        q = dict(r, id=m(r["id"]))
        for f in ("names", "further", "further_prev", "cites", "prev", "head"):
            v = q.get(f)
            if isinstance(v, str):
                q[f] = m(v)
            elif isinstance(v, (list, tuple)):
                q[f] = type(v)(m(x) for x in v)
        if q["kind"] == "commit":
            q["call"] = "Z"
        out.append(q)
    return out


def classify(S, me):
    me = set(me)
    Y = [r for r in S.Cs if r["kind"] == "commit"]
    mine = [r for r in S.Cs if r["signer"] in me]
    kp = {r["id"] for r in S.Cs if r["kind"] == "key_package" and r["signer"] in me}
    W = {w["cites"] for w in S.Cs if w["kind"] == "welcome" and w.get("cites") in S.by and set((S.by[w["cites"]] or {}).get("cites") or ()) & kp}
    if not W:
        return "N"

    def named(y):
        if y["kind"] == "commit":
            out = set(M._names(y))
            at = y.get("prev")
            while at in S.by and at not in out - {y.get("prev")}:
                out.add(at)
                at = S.by[at].get("prev")
            return out
        if y["kind"] == "welcome":
            return {y.get("cites")}
        return set(y.get("names", ())) if y["kind"] == "key_package" else set()
    ack = set().union(*[named(y) for y in mine]) if mine else set()
    if not any(c["signer"] in me for c in Y) and not any(set(c.get("cites") or ()) & kp and c["id"] in ack for c in Y):
        return "A"
    if all(S.by[w]["signer"] not in me and w in ack for w in W):
        return "C"
    return "X"


def answers(S, rm, me, rows, kinds_only=False):
    """Every answer about the original group (the ids of `rows`)."""
    ids = [r["id"] for r in rows if r["kind"] == "commit"]
    return {
        "starts": sorted(s for s in E.welcome_starts(S, rm, me) if not s.endswith("~z")),
        "head": repr(E.heads(S, rm, ids, me)),
        "standing": repr([E.branch_standing(S, rm, i, me) for i in ids] + [E.branch_standing(S, rm, i) for i in ids]),
        "delta": repr([M.commit_delta_from(S, rm, me, i) for i in ids]),
        "welcome": repr([M.welcome_counts(S, rm, r["id"]) for r in rows if r["kind"] == "welcome"]),
        "spent": repr([sorted(E.spent_by(S, rm, ids, r["id"])) for r in rows if r["kind"] == "key_package"]),
    }


def worlds():
    seen, out = set(), []
    for nm in sorted(dir(C)):
        v = getattr(C, nm)
        if nm.startswith("M13") and isinstance(v, list):
            for c in v:
                rows = next((x for x in c if isinstance(x, list) and x and isinstance(x[0], dict)), None)
                if rows is None:
                    continue
                key = tuple(sorted(r["id"] for r in rows))
                if key in seen:
                    continue
                seen.add(key)
                room = next((x for x in c if isinstance(x, str) and x in {r["id"] for r in rows}), None)
                out.append((nm, c, rows, room))
    # the worlds of a leaf that has ended (check_mls_ended.py): the ends are the room's, a realiser is the group's own
    for nm, rows, *_ in list(CE.CASES) + list(CE.FROM) + CE.random_groups(40):
        out.append(("ended", (nm,), list({r["id"]: r for r in CE.BASE + CE.KPS + list(rows)}.values()), "f"))
    return out


def measure():
    """-> records (class, what changed, form, share), served records (changed with the whole clone's rows left out, changed with an uncited
    package left out), and the count of worlds per class."""
    recs, served, tot = [], [], collections.Counter()
    for nm, c, rows0, room in worlds():
        keys = sorted({r["signer"] for r in rows0 if r["kind"] == "key_package"})
        for form in ("plain", "ACK"):
            rows = list(rows0)
            if form == "ACK":
                kps = [r for r in rows if r["kind"] == "key_package"]
                ws = tuple(sorted({w["cites"] for w in rows if w["kind"] == "welcome" and w.get("cites") in {r["id"] for r in rows}}))
                if not kps or not ws:
                    continue
                rows = rows + [dict(q, id="ak" + q["id"], names=tuple(q.get("names", ())) + ws) for q in kps]
            for share in (False, True):
                zs = clones(rows, share)
                try:
                    A = C.conclude(list(rows))
                    B = C.conclude(list(rows) + zs)
                except Exception:
                    continue
                rms = {r.get("room") or r.get("obj") for r in rows if r["kind"] in ("vouch", "leaf_vouch")} or {room}
                for me in [(k,) for k in keys]:
                    k = classify(A, me)
                    E._MEMO.clear()
                    for rm in rms:
                        a, b = answers(A, rm, me, rows), answers(B, rm, me, rows)
                        tot[k] += 1
                        recs.append((k, frozenset(w for w in a if a[w] != b[w]), form, share, nm))
        # key_package_served of a last-resort package: for each KeyPackage made last-resort (the plain form, the clone has its own packages)
        for kp0 in [r for r in rows0 if r["kind"] == "key_package"]:
            # (the world gains one more KeyPackage of the same device that no Commit cites, so the clause has something to leave out)
            rv = [dict(r, last_resort=True) if r["id"] == kp0["id"] else r for r in rows0
                  if not (r["kind"] == "key_package" and r["signer"] == kp0["signer"] and r["id"] != kp0["id"])] \
                + [dict(kp0, id=kp0["id"] + "x", last_resort=False)]
            zs = clones(rv, False)
            ids = [r["id"] for r in rv if r["kind"] == "commit"]
            cited = {x for r in rv if r["kind"] == "commit" for x in (r.get("cites") or ())}
            uncited = {r["id"] for r in rv if r["kind"] == "key_package" and r["signer"] == kp0["signer"] and r["id"] != kp0["id"] and r["id"] not in cited}
            rm = room or next(iter({r.get("room") or r.get("obj") for r in rv}), None)
            try:
                full = C.conclude(rv + zs)
                ruled = C.conclude(rv + [z for z in zs if z["kind"] == "key_package"])
                f = M.key_package_served(full, rm, ids, kp0["id"])
                ruled_changed = f != M.key_package_served(ruled, rm, ids, kp0["id"])
                left_changed = False
                if uncited:                                   # the store leaves the device's uncited packages out
                    left = C.conclude([r for r in rv + zs if r["id"] != kp0["id"] + "~z" and r["id"] not in uncited
                                   and r["id"].replace("~z", "") not in uncited])
                    left_changed = f != M.key_package_served(left, rm, ids, kp0["id"])
            except Exception:
                continue
            served.append((ruled_changed, left_changed, nm))
    return recs, served, tot


def problems(recs, served, plant=None):
    bad = []
    for k, what, form, share, nm in recs:
        if k in ("N", "A", "C") or plant == "x_as_c":
            if what:
                bad.append("class %s (%s, shared packages %s) of %s: %s changed with another group's rows held" % (k, form, share, nm, sorted(what)))
    if not any(k == "X" and what for k, what, *_ in recs) and plant != "x_as_c":
        bad.append("no X world differs: the rule's exception is empty")
    for ruled_changed, left_changed, nm in served:
        if ruled_changed:
            bad.append("key_package_served of a last-resort package changed with the other group's Commits left out (%s)" % nm)
    if plant == "served_leftout":
        bad = [b for b in bad if not b.startswith("key_package_served")]
    if plant != "served_leftout" and not any(left for _, left, _ in served):
        bad.append("leaving an uncited KeyPackage of the device out changes no key_package_served: the rule's clause is empty")
    return bad


def main():
    recs, served, tot = measure()
    bad = problems(recs, served)
    for k in ("N", "A", "C", "X"):
        n = sum(1 for r in recs if r[0] == k)
        d = sum(1 for r in recs if r[0] == k and r[1])
        print("  class %s: %d answers sets compared, %d differ" % (k, n, d))
    # planted breaks
    caught = 0
    # x_as_c: an X world held to the N/A/C test must fail
    h = problems(recs, served, "x_as_c")
    caught += bool(h)
    print("  plant x_as_c           %s" % ("caught: %s" % h[0][:80] if h else "NOT CAUGHT"))
    if not h:
        bad.append("plant x_as_c not caught")
    # served_leftout: the answer with an uncited package left out differs from the whole clone's in some world
    hit = any(left for _, left, _ in served)
    caught += hit
    print("  plant served_leftout   %s" % ("caught in %d worlds" % sum(1 for s in served if s[1]) if hit else "NOT CAUGHT"))
    if not hit:
        bad.append("plant served_leftout not caught")
    for p in bad[:20]:
        print(p)
    print("RESULT: %s: %d worlds x forms x packages x devices x rooms = %d comparisons (%s), %d last-resort worlds, %d of 2 planted breaks caught"
          % ("ok" if not bad else "%d problems" % len(bad), len(worlds()), len(recs), ", ".join("%s %d" % kv for kv in sorted(tot.items())),
             len(served), caught))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
