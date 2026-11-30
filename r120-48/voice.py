"""r120-48 probe: a voice's roster of room keys (scope `key`, kind voice) at kernel-v0.5.0: the first room key evicted,
a later room key evicted; person_keys and the person map. python3 -I voice.py <src>/models/causal_kernel"""
import sys
sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
import seat as ST
CK = ST.CK
def found(i, k, scope): return ST.offer(i, k, (k,), scope, "@", "self")
def add(i, roster, k, signers, heads, scope):
    return ST.offer(i, signers[0], k, scope, roster, "group", tuple(heads), head=tuple(heads), policy="self_roster_add",
                    counted=scope, cosigners=tuple(signers[1:]) + (k,))
def evict(i, roster, k, signers, heads, scope):
    return ST.unseat(i, signers[0], k, scope, roster, "group", tuple(heads), head=tuple(heads), policy="self_roster_evict",
                     counted=scope, cosigners=tuple(signers[1:]))
for scope in ("self", "key"):
    R = [found("V", "v1", scope), add("a2", "V", "v2", ("v1",), ("V",), scope), add("a3", "V", "v3", ("v1", "v2"), ("a2",), scope)]
    for name, extra in (("no eviction", []),
                        ("first key v1 evicted by v2, v3", [evict("e1", "V", "v1", ("v2", "v3"), ("a3",), scope)]),
                        ("later key v3 evicted by v1, v2", [evict("e3", "V", "v3", ("v1", "v2"), ("a3",), scope)])):
        rows = R + extra
        S = CK.concluded(CK.kept(rows), ST.seat_rule)
        concl = {r["id"]: bool(S.C.get(r["id"])) for r in rows}
        P = [q for q in S.Cs]
        print("%-4s %-34s concl=%s person_keys(v1)=%s rep_of: v1=%s v2=%s v3=%s" % (scope, name, concl,
              sorted(ST.person_keys(S, "v1")) if hasattr(ST, "person_keys") else "-",
              ST.rep_of(P, "v1"), ST.rep_of(P, "v2"), ST.rep_of(P, "v3")))
# person_of (the reference of seat::person_at) at a row after the eviction of the first room key
R = [found("V", "v1", "key"), add("a2", "V", "v2", ("v1",), ("V",), "key"), add("a3", "V", "v3", ("v1", "v2"), ("a2",), "key"),
     evict("e1", "V", "v1", ("v2", "v3"), ("a3",), "key"), CK.row("at", "note", "x", ("e1",))]
S = CK.concluded(CK.kept(R), ST.seat_rule)
print("person_of at a row after e1: v1 ->", ST.person_of(S, "at", "v1"), " v2 ->", ST.person_of(S, "at", "v2"))
print("members_at(vhead=e1, key): ", sorted(ST.members_at([q for q in S.Cs], lambda a, b: a in S.anc[b], "V", ("e1",), "key")))
