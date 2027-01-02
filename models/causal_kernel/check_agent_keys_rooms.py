#!/usr/bin/env python3
"""AGENT_KEYS.md K4, K10, K11, K12 in a room: an added key of an agent acts as the agent, through the ONE reading `seat.agent_keys_at_row` (by `_rep`,
so by `signs_as` and `acts_for`), in the three places that read an agent's keys: a deputy's act, a duty seat (a lone act of a duty holder, and the
seat's own conferral accepted by the agent), and a conferred seat's acceptance by the agent; and in the places K11 and K12 name: a removal of the
agent's seat reaches every key that signs as it, and an added key is an agent's key in no count.

Every case is read as a batch and in arrival orders (seat.py's `arrive`, the rows of one case in every order up to six, else the reverse and forty
shuffles). A case states an answer by hand. The planted breaks are those of seat.py (`added_key_unread`, `add_word_unread`, `agent_person_unread`,
`agent_keys_of_unread`) and those of agent_keys.py (each rule the page states), each of which must change a case here or in check_agent_keys.py's.

    python3 -I check_agent_keys_rooms.py      exit 1 on any difference
"""
import itertools
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402
import agent_keys as AK  # noqa: E402
import check_agent_seat as CS  # noqa: E402
import check_agent_deputy as CD  # noqa: E402
import agent_consent as AC  # noqa: E402

CK = ST.CK
T, F = True, False
NEEDS = ("rag", "oag")                                   # what the add names: the agent's record, the binding
ADD = lambda i="dAK", by="OW", k="AK", binding="oag", **kw: ST.R(i, "add", by, NEEDS if binding == "oag" else ("rag", binding), agent="AG", key=k, cls="agent",
                                                                 own=True, binding=binding, head="rag", **kw)
EVICT = lambda i="ev", by="OW", names=(), tt=(), a="AG": ST.R(i, "evict", by, ("dAK",) + tuple(names), agent=a, key="AK", tt=tt)
ORV = lambda i, names=(), by="OW": ST.withdraw(i, by, "oag", ("oag",) + tuple(names))     # the owner ends its binding
NAME = lambda r, *ids: dict(r, names=tuple(r.get("names", ())) + tuple(i for i in ids if i not in r.get("names", ())))
W3 = CS.W3
CASES = []           # (name, rows, {row: concludes}, [(key, scope, stands)])


def case(name, rows, concl, stands=()):
    CASES.append((name, rows, concl, tuple(stands)))


# ---- 1. a duty seat: the agent holds `moderate` and an added key removes another agent's key alone (CC 4.5.13), as the agent's first key does -------------------
AG2 = CS.admit("ag2", "AG2", ("p1", "p2", "p3"), ("ag",), "agent")
CM = CS.aconfer("cm", "moderate", ("p1", "p2"), ("ag2",))
LONE = lambda by, *names: NAME(CS.lone("x", by, "AG2", ("cm",)), *names)
D = W3 + [AG2, CM]
case("duty: the agent's first key removes another agent's key alone", D + [LONE("AG")], {"cm": T, "x": T})
case("duty: an added key does, the add in the row's past", D + [ADD(), LONE("AK", "dAK")], {"cm": T, "x": T})
case("duty: the add is not in the row's past: the key is nobody's there", D + [ADD(), LONE("AK")], {"cm": T, "x": F})
case("duty: the add is not held", D + [LONE("AK", "dAK")], {"cm": T, "x": F})
case("duty: the add is by a key that is no owner", D + [ADD(by="p1"), LONE("AK", "dAK")], {"cm": T, "x": F})
case("duty: the add states another class", D + [dict(ADD(), cls="phone"), LONE("AK", "dAK")], {"cm": T, "x": F})
case("duty: the add has no statement of the added key", D + [dict(ADD(), own=False), LONE("AK", "dAK")], {"cm": T, "x": F})
case("duty: the owner's eviction is in the row's past", D + [ADD(), EVICT(), LONE("AK", "dAK", "ev")], {"cm": T, "x": F})
case("duty: the eviction is concurrent with the row and does not name it", D + [ADD(), EVICT(), LONE("AK", "dAK")], {"cm": T, "x": F})
case("duty: the eviction names the row in `trusted_through`", D + [ADD(), EVICT(tt=("x",)), LONE("AK", "dAK")], {"cm": T, "x": T})
case("duty: the eviction is by a key that is no owner", D + [ADD(), EVICT(by="p1"), LONE("AK", "dAK", "ev")], {"cm": T, "x": T})
case("duty: the owner ends the binding, the end in the row's past", D + [ADD(), ORV("orv"), LONE("AK", "dAK", "orv")], {"cm": T, "x": F})
case("duty: the owner ends the binding, the end beside the row", D + [ADD(), ORV("orv"), LONE("AK", "dAK")], {"cm": T, "x": F})
case("duty: the agent's first key revoked by its owner under the binding: the added key goes on",
     D + [ADD(), ST.R("rv", "revoke", "OW", ("oag",), key="AG", tt=()), LONE("AK", "dAK", "rv")], {"cm": T, "x": T})
# the binding as the text writes it (CC 2.6.1.4, "The owner: an adult person, and any live key of their roster signs... that key's own statement over the same payload is the first-binding cosign"): signed by the
# owner, cosigned by the agent's first key. The end of the first key that does not reach the binding ends it, because the binding stands on that key's statement (AGENT_KEYS.md K5); where the binding is
# signed by the first key itself (`oag`) that statement is the signature and is read once, so only this form separates a break that leaves the first key's end unread (`first_key_end_unread`)
OBO = ST.offer("obo", "OW", "OW", "owner", "AG", "self", ("rag",), cosigners=("AG",))
case("duty: the binding signed by the owner, the first key revokes itself naming nothing, the revocation in the row's past: the binding falls with it",
     D + [OBO, ADD(binding="obo"), ST.R("rv", "revoke", "AG", ("rag",), key="AG", tt=()), LONE("AK", "dAK", "rv")], {"cm": T, "x": F})
case("duty: the same, the revocation naming the binding in `trusted_through`: the binding stands",
     D + [OBO, ADD(binding="obo"), ST.R("rv", "revoke", "AG", ("rag",), key="AG", tt=("obo",)), LONE("AK", "dAK", "rv")], {"cm": T, "x": T})
case("duty: the binding signed by the owner, no end: the added key goes on (the control)", D + [OBO, ADD(binding="obo"), LONE("AK", "dAK")], {"cm": T, "x": T})
case("duty: the added key is added to a second agent too, both adds in the row's past", D + [
    CS.RAG2, ST.offer("oag2b", "AG2", "OV", "owner", "AG2", "self", ("rag2",), cosigners=("OV",)),
    ST.R("dAK2", "add", "OV", ("rag2", "oag2b"), agent="AG2", key="AK", cls="agent", own=True, binding="oag2b", head="rag2"),
    ADD(), LONE("AK", "dAK", "dAK2")], {"cm": T, "x": F})
case("duty: a person's key is no agent's: the room's moderator signs the same row as itself", D + [LONE("p1")], {"cm": T, "x": T})
# ---- 2. an agent's acceptance of a conferred duty: the agent accepts by its own row, its owner cosigning (CC 4.5.4) ---------------------------------------------------
ACC = lambda by="AG", *names: dict(ST.accept("acr", by, "cr", ("cr", "oag") + tuple(names)), cosigners=("OW",))
case("acceptance: the agent's first key accepts, the owner cosigning", W3 + [CS.CRA, ACC()], {"cr": T}, [("AG", "review", T)])
case("acceptance: an added key accepts, the add in the row's past", W3 + [ADD(), CS.CRA, ACC("AK", "dAK")], {"cr": T}, [("AG", "review", T)])
case("acceptance: an added key accepts, the add not in the row's past", W3 + [ADD(), CS.CRA, ACC("AK")], {"cr": T}, [("AG", "review", F)])
case("acceptance: an added key accepts, the add evicted in the row's past", W3 + [ADD(), EVICT(), CS.CRA, ACC("AK", "dAK", "ev")], {"cr": T}, [("AG", "review", F)])
case("acceptance: an added key accepts, the owner not cosigning", W3 + [ADD(), CS.CRA, dict(ACC("AK", "dAK"), cosigners=())], {"cr": T}, [("AG", "review", F)])
case("acceptance: a key no add names accepts", W3 + [ADD(), CS.CRA, ACC("AX", "dAK")], {"cr": T}, [("AG", "review", F)])
# ---- 2b. the two limits (the Constitution's answers of 2027-01-02, CIRISConstitution#338) -------------------------------------------------------------------------------
# in a private room each room key of an agent is a voice of its own: an added key does not accept a duty conferred on another key of the agent
PRIV3 = [ST.found("g", "p1", ("p1", "p2", "p3"), {"moderate": ("p1", "p2")}, cosigners=("p2", "p3"), membership="private")] + W3[1:]
case("private room: an added key accepts a duty conferred on the agent's first key: another voice, the seat does not stand", PRIV3 + [ADD(), CS.CRA, ACC("AK", "dAK")], {"cr": T}, [("AG", "review", F)])
case("private room: the first key accepts it, as before", PRIV3 + [CS.CRA, ACC()], {"cr": T}, [("AG", "review", T)])
# an added key's signature on an owner-binding is not the agent's statement on it: only the first key's is (CC 3.3.6: the binding stands on the first key's cosignature)
BIND2 = dict(ST.offer("oag2", "OW", "OW", "owner", "AG", "self", ("rag",), cosigners=("AK",)), cosigned=False)
ADD2 = ST.R("dAK2", "add", "OW", ("rag", "oag2"), agent="AG", key="AK", cls="agent", own=True, binding="oag2", head="rag")
case("binding: a second binding signed by an added key and not the first key: an add under it counts for nothing", W3 + [ADD(), BIND2, ADD2, NAME(CS.lone("x", "AK", "AG2", ("cm",)), "dAK2")] if False else D + [ADD(), BIND2, ADD2, LONE("AK", "dAK2")], {"cm": T, "x": F})
# ---- 3. K11, a removal of the agent's seat reaches every key that signs as it -------------------------------------------------------------------------------------------
RM = lambda names=(): NAME(CS.lone("rm", "p1", "AG", ("cm",)), *names)
D3 = W3 + [AG2, CS.aconfer("cm", "moderate", ("p1", "p2"), ("ag2",)), ADD()]
LONE3 = lambda *names: NAME(CS.lone("x", "AK", "AG2", ("cm",)), "dAK", *names)
case("room: the removal of the agent's seat is not in the row's past: the added key acts", D3 + [RM(), LONE3()], {"cm": T, "rm": T, "x": T})
case("room: the agent is removed from the room, the removal in the added key's row's past: nothing, as for the first key",
     D3 + [RM(), NAME(CS.lone("x", "AK", "AG2", ("rm",)), "dAK")], {"cm": T, "rm": T, "x": F}, [("AG", "moderate", F)])
case("room: the same row signed by the first key: nothing", D3 + [RM(), CS.lone("x", "AG", "AG2", ("rm",))], {"cm": T, "rm": T, "x": F})
# ---- 4. K12, an added key is an agent's key, in no count -------------------------------------------------------------------------------------------------------
case("kind: one person and the agent's added key sign an admission, one voice of three: nothing", W3 + [ADD(), NAME(CS.admit("j", "N", ("p1", "AK"), ("ag",)), "dAK")],
     {"j": F}, [("N", "member", F)])
case("kind: two persons sign it: admitted", W3 + [ADD(), NAME(CS.admit("j", "N", ("p1", "p2"), ("ag",)), "dAK")], {"j": T}, [("N", "member", T)])
case("kind: the added key and two persons sign it: admitted, the key no voice and not counted over",
     W3 + [ADD(), NAME(CS.admit("j", "N", ("p1", "p2", "AK"), ("ag",)), "dAK")], {"j": T}, [("N", "member", T)])


def ans(rows, concl, stands, arrive=None):
    """The answers over the rows, the reader holding all of them (the ends beside a row are read: K4); `arrive`: the rows as they came."""
    with ST.holding_agent(rows):
        S = CK.concluded(CK.kept(list(rows)), CS.RULE) if arrive is None else CK.arrive(arrive, CS.RULE)
        Q = ST.Seats(S)
        return ({i: bool(S.C.get(i)) for i in concl}, [Q.stands(k, sc, CS.OBJ) for k, sc, _ in stands])


def orders(rows):
    tail = rows[1:]
    if len(tail) <= 6: return [list(p) for p in itertools.permutations(tail)]
    rnd = random.Random(len(tail))
    out = [tail[::-1]]
    for _ in range(40):
        p = list(tail); rnd.shuffle(p); out.append(p)
    return out


def want(c):
    return (c[2], [x for _, _, x in c[3]])


# ---- 5. a deputy's act (DEPUTY_ACT.md): the agent's edge is accepted by the agent, an added key acts under it ----------------------------------------------------------
DADD = lambda i="dAK", by="o9", **kw: ST.R(i, "add", by, ("rag", "bAG"), agent="AG", key="AK", cls="agent", own=True, binding="bAG", head="rag", **kw)
DEVICT = lambda i="ev", by="o9", tt=(): ST.R(i, "evict", by, ("dAK",), agent="AG", key="AK", tt=tt)
DUN = lambda i="ub", by="o9": ST.withdraw(i, by, "bAG", ("bAG",))


def dact(i="a", signer="AK", *names, cited=True, **kw):
    r = CD.act("quarantine:withhold", i, signer="AG", edge_id="e1", target="p4", cited=cited)
    return dict(r, signer=signer, names=tuple(r["names"]) + tuple(names), **kw)


DEP = []         # (name, rows, want)
def dep(name, rows, w): DEP.append((name, CD.BASE + CD.AGENT + [CD.E_SL, CD.ACC1] + rows, w))
dep("deputy: the agent's first key (control)", [CD.qw()], T)
dep("deputy: an added key, the add in the act's past", [DADD(), dact("a", "AK", "dAK")], T)
dep("deputy: an added key, the add not in the act's past", [DADD(), dact()], F)
dep("deputy: an added key, the add not held", [dact("a", "AK", "dAK")], F)
dep("deputy: the add made by a key that is no owner", [DADD(by="p2"), dact("a", "AK", "dAK")], F)
dep("deputy: the add of another class", [dict(DADD(), cls=None), dact("a", "AK", "dAK")], F)
dep("deputy: evicted, the eviction in the act's past", [DADD(), DEVICT(), dact("a", "AK", "dAK", "ev")], F)
dep("deputy: evicted, the eviction beside the act", [DADD(), DEVICT(), dact("a", "AK", "dAK")], F)
dep("deputy: evicted, the act named in `trusted_through`", [DADD(), DEVICT(tt=("a",)), dact("a", "AK", "dAK")], T)
dep("deputy: the owner withdraws the binding, the end in the act's past", [DADD(), DUN(), dact("a", "AK", "dAK", "ub")], F)
dep("deputy: the owner withdraws the binding, the end beside the act", [DADD(), DUN(), dact("a", "AK", "dAK")], F)
dep("deputy: the first key revoked by its owner under the binding: the added key's act counts",
    [DADD(), ST.R("rv", "revoke", "o9", ("bAG",), key="AG", tt=()), dact("a", "AK", "dAK", "rv")], T)
dep("deputy: the first key revokes itself, naming nothing: the binding falls with it", [DADD(), ST.R("rv", "revoke", "AG", ("rag",), key="AG", tt=()), dact("a", "AK", "dAK", "rv")], F)
BO = ST.offer("bO", "AG", "o9", "owner", "AG", "self", ("rag",), cosigners=("o9",))            # a second binding of the same owner, signed by the agent's first key and cosigned by the owner (as bAG is; the row was written signed by the owner and never stood)
DO = ST.R("dO", "add", "o9", ("rag", "bO"), agent="AG", key="AK", cls="agent", own=True, binding="bO", head="rag")
dep("deputy: a binding signed by its owner: the first key revokes itself, naming nothing: the binding falls", [BO, DO, ST.R("rv", "revoke", "AG", ("rag",), key="AG", tt=()), dact("a", "AK", "dO", "rv")], F)
dep("deputy: the same, naming the binding", [BO, DO, ST.R("rv", "revoke", "AG", ("rag",), key="AG", tt=("bO",)), dact("a", "AK", "dO", "rv")], T)
dep("deputy: the first key revokes itself, naming the binding", [DADD(), ST.R("rv", "revoke", "AG", ("rag",), key="AG", tt=("bAG",)), dact("a", "AK", "dAK", "rv")], T)
dep("deputy: two owners: an add that has a rival binding of the same agent beside its own in its past adds nothing", [
    ST.offer("bZ", "AG", "o8", "owner", "AG", "self", ("rag",), cosigners=("o8",)), dict(DADD(), names=("rag", "bAG", "bZ")), dact("a", "AK", "dAK")], F)
dep("deputy: the add's own term has passed at the act's instant", [DADD(until=5), dact("a", "AK", "dAK", at=6)], F)
dep("deputy: a key that another agent also holds, both adds in the act's past", [
    ST.offer("rag2", "AG2", "AG2", "registered", "AG2", "self", identity=("agent",)), ST.offer("bAG2", "AG2", "o8", "owner", "AG2", "self", ("rag2",), cosigners=("o8",)),
    ST.R("dAK2", "add", "o8", ("rag2", "bAG2"), agent="AG2", key="AK", cls="agent", own=True, binding="bAG2", head="rag2"),
    DADD(), dact("a", "AK", "dAK", "dAK2")], F)
dep("deputy: a key that is no agent's key signs the act", [dact("a", "p2", "dAK")], F)
N_SEAT = len(DEP)         # the cases above read who counts as the agent (the seat layer); they are asked again with the consent not asked (D5 would otherwise mask a break of that layer)
# the consent of an agent is read for the agent a key signs as at the row, never for the signing key (CC 3.3.6 "What an added key signs": "the key needs no owner-binding of its own")
dep("deputy: an added key, the owner's grant cited and in force: the act counts (the consent is the agent's)", [DADD(), dact("a", "AK", "dAK")], T)
dep("deputy: an added key, no grant cited: nothing (deputy_owner_consent)", [DADD(), dact("a", "AK", "dAK", cited=False)], F)
dep("deputy: the first key, no grant cited: nothing (the control of the one above)", [CD.qw(cited=False)], F)
dep("deputy: an added key, the grant recanted in the act's past: nothing", [DADD(), CD.RECANT, dact("a", "AK", "dAK", "rc")], F)
dep("deputy: the first key, the grant recanted in the act's past: nothing (the control of the one above)", [CD.RECANT, CD.qw(names=("rc",))], F)
dep("deputy: an added key, the binding withdrawn and a later owner's grant beside the first owner's: the first owner's only is cited: nothing",
    [DADD(), CD.WB] + CD.LATER + [dact("a", "AK", "dAK", "wb", "bAG2")], F)
dep("deputy: an added key of the first owner's, the later owner's grant cited after the binding moved: the add is silenced, the key is itself: nothing",
    [DADD(), CD.WB] + CD.LATER + [dict(dact("a", "AK", "dAK", "wb", "bAG2", "gr2", cited=False), cites=("gr2",), room="g")], F)


def dans(rows, arrive=False):
    with ST.holding_agent(rows):
        S = CD.state(rows, arrive=arrive)
        return bool(S.C.get("a")) and bool(ST.act_in_force(S, "a", None))


def problems(collect=None):
    bad = []
    for c in CASES:
        got = ans(c[1], c[2], c[3])
        if got != want(c): bad.append((c[0], got, want(c)))
    for name, rows, w in DEP:
        got = dans(rows)
        if got != w: bad.append((name, got, w))
    ST.MUT.add("deputy_consent_unread")
    try:
        for name, rows, w in DEP[:N_SEAT]:
            got = dans(rows)
            if got != w: bad.append((name + " (consent not asked)", got, w))
    finally: ST.MUT.discard("deputy_consent_unread")
    return bad


def arrivals():
    bad, n = [], 0
    for c in CASES:
        base = ans(c[1], c[2], c[3])
        for p in orders(c[1]):
            n += 1
            if ans(c[1], c[2], c[3], [c[1][0]] + p) != base:
                bad.append((c[0], [r["id"] for r in p])); break
    for name, rows, w in DEP:
        n += 1
        if dans(rows, True) != w: bad.append((name, "arrival"))
        rnd = random.Random(len(rows))
        for _ in range(6):
            p = list(rows); rnd.shuffle(p); n += 1
            if dans(p, True) != w: bad.append((name, "shuffle")); break
    return bad, n


def stated(rows):
    """A row's stated instant `at` is `asserted_at` to the crate (SeatRow::asserted); an end of a key that names the rows it holds good is `key_end` there
    (`SeatRow::key_end_through`), which the key lane's own `revoke` (revoke-all) is not."""
    rows = [dict(r, asserted_at=r["at"]) if r.get("at") is not None else r for r in rows]
    return [dict(r, kind="key_end") if r["kind"] == "revoke" else r for r in rows]


def fixture(with_refs):
    """The room cases (a duty seat, an acceptance, a removal, a count) and the deputy cases, as the crate replays them (tests/agent_keys.rs): each case's rows, the
    conclusion of every row (`c`) and the asks (`stands`: key, scope, answer; `f`: the act is in force)."""
    assert not problems()
    out = []
    for name, rows, concl, stands in CASES:
        got, st = ans(rows, concl, stands)
        refs = {}
        out.append({"name": name, "rows": stated(with_refs(rows, refs)), "refs": refs, "c": got,
                    "asks": [["stands", k, sc, g] for (k, sc, _), g in zip(stands, st)]})
    for name, rows, w in DEP:
        refs = {}
        with ST.holding_agent(rows):
            S = CD.state(rows)
            c = {r["id"]: bool(S.C.get(r["id"])) for r in rows}
        out.append({"name": name, "rows": stated(with_refs(rows, refs)), "refs": refs, "c": c, "asks": [["f", "a", dans(rows)]]})
    return {"source": "models/causal_kernel/check_agent_keys_rooms.py", "cases": out}


SEAT_PLANTS = ("added_key_unread", "agent_keys_of_unread", "agent_private_unread", "cosign_added_unread") + tuple(sorted(ST.AGENT_PLANTS - {"add_beside"}))         # add_word_unread and agent_person_unread are check_agent_keys_seat.py's
RULE_PLANTS = ("consent_by_signer", "added_owner_by_key")         # the consent of an agent read for the signing key and not for the agent it signs as (agent_consent.signs_as): the deputy cases of an added key


def main():
    bad = problems()
    arr, n = arrivals()
    bad += arr
    for b in bad[:20]: print("DIFF", b)
    missed = 0
    for p in SEAT_PLANTS + RULE_PLANTS:
        mod = ST if p in SEAT_PLANTS else AC if p in ("consent_by_signer", "added_owner_by_key") else AK
        mod.MUT.add(p)
        try: hit = problems()
        finally: mod.MUT.discard(p)
        print("  plant %-22s %s" % (p, "caught by %d cases, first: %s" % (len(hit), hit[0][0]) if hit else "NOT CAUGHT"))
        missed += not hit
    total = len(SEAT_PLANTS) + len(RULE_PLANTS)
    print("RESULT: %s: %d room cases and %d deputy cases, %d arrival orders, %d of %d planted breaks caught"
          % ("ok" if not bad and not missed else "%d problems" % (len(bad) + missed), len(CASES), len(DEP), n, total - missed, total))
    return 1 if bad or missed else 0


if __name__ == "__main__":
    sys.exit(main())
