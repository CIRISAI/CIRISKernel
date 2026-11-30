#!/usr/bin/env python3
"""count_shape_moves.py: how many of the seat fixture's answers move under a changed reading, without regenerating.

Reads crates/ciris-kernel/tests/fixtures/seat.json, decodes each scenario's rows back to the model's own rows (the
references through the scenario's `refs`), concludes them under the scenario's rule and recomputes the answer
`seat_answers` gives, under the reading named, and compares it with the fixture's stored answer. A scenario that
carries a `holds` table, `stands`, `closed`, `founder` or `in_force` is compared on `a` only.

Readings (one per run):
  base          the model unchanged: every scenario should match (a check of the decoder itself)
  strict        Part 1: a table fraction other than 1/2 met by strictly more than its fraction (the decider's
                enact_votes = n * base // d + 1), never over an empty base; cancel and floor are not read here
  both          shape and strict together
  shape         Part 2: a counted admission (offer of member or agent, conf group, not a merge) stating
                community_invite is counted under cosigned_act (the room's declared consensus_protocol): the policy
                in force (seat.in_force) is rewritten; the row's own word is left (final_by_ack reads it)

Each run takes a slice of the scenarios, so no one run is long:
  python3 tools/count_shape_moves.py READING START STOP          (seat.json, scenarios START..STOP)
  python3 tools/count_shape_moves.py READING FIXTURE             (another fixture: its generator rerun and compared;
                                                                  FIXTURE one of ALL below)
prints one line per moved scenario (index, name of its first moved field) and a total. Nothing is written.
"""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import kernel_fixtures as KF  # noqa: E402  (puts the models on the path)
import attacks as A  # noqa: E402
import seat as ST  # noqa: E402
import window as WN  # noqa: E402
import cut as CUT  # noqa: E402
import checkpoint as CP  # noqa: E402
import check_duty_seats as DS  # noqa: E402
import causal_kernel as CK  # noqa: E402

FIX = os.path.join(ROOT, "crates", "ciris-kernel", "tests", "fixtures", "seat.json")


def tup(v):
    if isinstance(v, list):
        return tuple(tup(x) for x in v)
    if isinstance(v, dict):
        return {k: tup(x) for k, x in v.items()}
    return v


def decode(rows, refs):
    out = []
    for r in rows:
        e = {}
        for k, v in r.items():
            if k in KF.REF_FIELDS and v is not None:
                key = "|".join(map(str, v)) if isinstance(v, list) else v
                e[k] = refs[key]
            else:
                e[k] = tup(v)
        out.append(e)
    return out


def reading(name):
    if name == "both":
        reading("shape")
        reading("strict")
        return
    if name == "strict":
        orig = ST.met

        def met(policy, yes, n, declared=None, table=None):
            e = ST.K.rule(table or ST.POLICY, policy, ("unknown", 0, 0))
            if e[0] == "atleast" and e[1] != e[2]:  # n/n (all of them) stays: strictly more than all is no count
                return n > 0 and yes * e[2] > e[1] * n
            return orig(policy, yes, n, declared, table)
        ST.met = met
    elif name == "shape":
        # the policy in force (every count reads it: count_met, the fold's recount) of a counted admission stating
        # community_invite is cosigned_act; a merge (merge_concludes reads it as an admission to "__merge__") keeps
        # its reading
        orig = ST.in_force

        def in_force(r, by):
            if (r.get("kind") == "offer" and r.get("policy") == "community_invite" and r.get("conf") == "group"
                    and r.get("scope") in ("member", "agent") and not r.get("merge")
                    and tuple(r.get("to", ())) != ("__merge__",)):
                r = dict(r, policy="cosigned_act")
            return orig(r, by)
        ST.in_force = in_force
    elif name == "pre_floor":
        # the reference as it read before the floor hardening (both of its new readings switched off)
        ST.MUT.update({"removal_floor_cell_only", "unbound_removal_floor_unread"})
    elif name == "floorcheck":
        # no change: report every counted removal of a roster seat that concludes with fewer than two distinct
        # voices besides the keys it removes (by key; a person's two devices would show as two here)
        orig = ST.count_met

        def count_met(r, P, past, table=None):
            got = orig(r, P, past, table)
            if got and r.get("kind") == "unseat" and r.get("conf") == "group" and r.get("scope") in ST.ROSTER_SEATS:
                v = set(ST.voices(r, P)) - set(r.get("to", ()))
                if len(v) < 2:
                    by = {q["id"]: q for q in P}
                    g = by.get(r.get("obj")) or {}
                    print("   ONE-VOICE REMOVAL %s signer=%s voices=%s to=%s policy=%s kind=%s protocol=%s" % (
                        r["id"], r["signer"], sorted(v), r.get("to"), r.get("policy"), ST.kind_of(by, r.get("obj")),
                        g.get("consensus_protocol")))
            return got
        ST.count_met = count_met
    elif name != "base":
        raise SystemExit("unknown reading %r" % name)


def _unbound(fn):
    with ST.binding(False):   # as kernel_fixtures.main: the roster instances carry no acts table
        return fn()


ALL = ("election_close key_end_counts key_person resignation acts room_keys roster_change roster_merge trust_rows "
       "charter consent audience purge versions key_end window_bound epoch route_row route_row_worlds conferral_two "
       "conferral_end conferral_content conferral_content_worlds tables").split()


def other(fixture):
    """Another fixture: its generator run under the reading, compared element by element with the stored file."""
    gens = {
        "election_close": lambda: KF.election_close_cases(),
        "key_end_counts": lambda: KF.key_view_cases(),
        "key_person": lambda: KF.key_person_cases(),
        "resignation": lambda: KF.resignation_cases(),
        "acts": lambda: KF.acts_cases(),
        "room_keys": lambda: KF.enc(__import__("room_key_vectors").fixture()),
        "roster_change": lambda: __import__("check_roster_change").fixture(KF.with_refs),
        "roster_merge": lambda: __import__("check_roster_merge").fixture(KF.with_refs),
        "trust_rows": lambda: (lambda CTR: CTR.fixture(
            lambda rows, refs: KF.with_refs(rows, refs, KF.REF_FIELDS + CTR.REF_FIELDS)))(__import__("check_trust_rows")),
        "charter": lambda: __import__("check_charter").fixture(KF.with_refs),
        "consent": lambda: KF.consent_cases(),
        "audience": lambda: KF.audience_cases(),
        "purge": lambda: KF.purge_cases(),
        "versions": lambda: KF.versions_cases(),
        "key_end": lambda: KF.key_end_cases(),
        "window_bound": lambda: KF.window_bound_cases(),
        "epoch": lambda: __import__("check_epoch").fixture(),
        "route_row": lambda: __import__("route_row").fixture(),
        "route_row_worlds": lambda: __import__("check_route_row").worlds_fixture(3),
        "conferral_two": lambda: __import__("check_conferral_two").fixture(),
        "conferral_end": lambda: __import__("conferral_end").fixture(),
        "conferral_content": lambda: __import__("conferral_content").fixture(),
        "conferral_content_worlds": lambda: __import__("check_conferral_content").worlds_fixture(),
        "tables": lambda: _unbound(KF.table_cases),
    }
    t0 = time.time()
    got = json.loads(json.dumps(gens[fixture](), sort_keys=True))
    have = json.load(open(os.path.join(os.path.dirname(FIX), fixture + ".json"), encoding="utf-8"))
    moved = total = 0
    if isinstance(got, list):
        got, have = {"_": got}, {"_": have}
    for k in sorted((set(got) | set(have)) - {"law", "windows"}):   # the law and window tables carry other generators' rows (R:*): no answer
        a, b = got.get(k), have.get(k)
        if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
            for j, (x, y) in enumerate(zip(a, b)):
                total += 1
                if x != y:
                    moved += 1
                    nm = x.get("name") if isinstance(x, dict) else None
                    print("moved %s[%d] %s" % (k, j, nm))
        else:
            total += 1
            if a != b:
                moved += 1
                print("moved %s (whole)" % k)
    print("fixture=%s answers=%d moved=%d secs=%.1f" % (fixture, total, moved, time.time() - t0))


def main():
    name = sys.argv[1]
    reading(name)
    if len(sys.argv) == 3:
        return other(sys.argv[2])
    lo, hi = int(sys.argv[2]), int(sys.argv[3])
    d = json.load(open(FIX, encoding="utf-8"))
    rulefn = {"seat": A.SEAT, "window": A.WIN, "route": A.ROUTE}
    moved, t0 = 0, time.time()
    for i in range(lo, min(hi, len(d["scenarios"]))):
        sc = d["scenarios"][i]
        rows = decode(sc["rows"], sc["refs"])
        with DS.table("persist" if "holds" in sc else None):
            S = CK.concluded(CK.kept(list(rows)), rulefn[sc["rule"]])
            rd = [k for k in sc["a"]["readers"] if k != "-"]
            got = KF.enc(KF.seat_answers(S, ST, WN, CUT, CP, rd))
            # the scenario's other answers, as seat_cases writes them
            extra = {}
            if "stands" in sc:
                Q = ST.Seats(S)
                extra["stands"] = [[k, s_, o, Q.stands(k, s_, tup(o) if isinstance(o, list) else o)]
                                   for k, s_, o, _ in sc["stands"]]
            if "founder" in sc:
                extra["founder"] = [[k, o, at, ST.is_founder(S, k, o, at)] for k, o, at, _ in sc["founder"]]
            if "in_force" in sc:
                extra["in_force"] = [[a, ST.act_in_force(S, a)] for a, _ in sc["in_force"]]
            if "closed" in sc:
                import check_election as EL
                extra["closed"] = [sc["closed"][0], EL.closed(rows, sc["closed"][0])]
        for k, v in extra.items():
            if KF.enc(v) != sc[k]:
                moved += 1
                print("moved %d %s %s: %s -> %s" % (i, sc["rule"], k, json.dumps(sc[k])[:200], json.dumps(KF.enc(v))[:200]))
        if got != sc["a"]:
            moved += 1
            diff = [k for k in got if got[k] != sc["a"].get(k)]
            print("moved %d %s %s" % (i, sc["rule"], ",".join(diff)))
            if os.environ.get("DETAIL"):
                for j, r in enumerate(rows):
                    if got["c"][j] != sc["a"]["c"][j]:
                        print("   row %s %s %s %s signer=%s co=%s heads=%s: %s -> %s" % (
                            r["id"], r["kind"], r.get("scope"), r.get("policy"), r["signer"], r.get("cosigners"),
                            r.get("head"), sc["a"]["c"][j], got["c"][j]))
                for r in rows:
                    if r.get("consensus_protocol"):
                        print("   room %s protocol=%s to=%s" % (r["id"], r["consensus_protocol"], r.get("to")))
                for rd_, v in got["readers"].items():
                    w = sc["a"]["readers"].get(rd_, {})
                    for o, ro in v["roster"].items():
                        if ro != w.get("roster", {}).get(o):
                            print("   reader %s roster %s: %s -> %s" % (rd_, o, w.get("roster", {}).get(o), ro))
    print("reading=%s scenarios %d..%d moved=%d secs=%.1f" % (name, lo, hi, moved, time.time() - t0))


if __name__ == "__main__":
    main()
