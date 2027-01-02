#!/usr/bin/env python3
"""
check_delegation.py: a delegation chain from a counted grant (CC 4.1.1, CC 3.4.7), as the seat walk reads it.

"Does key K hold scope S through a chain from a counted grant" is seat.Seats.stands: no new rule. This file
states the cases and holds the walk to them.

    the grant      a counted offer over the bundle's holders to A, of scope `infra`, carrying sub-delegation
    an onward hop  an offer by the delegator, under the offer that seats it, to the delegate, over the same
                   object, with the delegate's own acceptance (two consents)

Cases (each a hand-written answer, read in every arrival order of its rows):
    depth          the reader's cap: a seat more than DEPTH links below the grant does not stand
    attenuation    each hop bears a scope the hop above covers: equal, or narrower by a `:` segment
    the gate       an onward hop stands only where the delegator's own incoming grant carries sub-delegation
    two consents   a hop the delegate has not accepted seats nobody
    an end         a withdrawn hop ends itself and every seat under it, by causal past
    a cycle        A grants B and B grants A: each is visited once, nothing is refused, nobody gains a scope
    a self-edge    a key granting itself gains nothing and is no cycle

Planted breaks, each of which must change a case's answer:
    no_cap         the walk has no depth cap
    no_gate        an onward hop needs no sub-delegation above it
    no_attenuation a hop may bear any scope
    one_consent    the delegate's acceptance is not asked

Root chains (ROOT_CASES, cross-object rest 5): the grantee's seat from a root grant (conf `root`, `bundle` the grant)
stands while the grant resolves at the reader of the root view and the acceptance reads as the OWNER's through the
standing reading (CC 3.1.2.1, CC 2.6.1.9: the grantee is a node, nA, owned by uA; the root row is uA's acceptance, `to` nA,
citing the owner-binding; check_conferral_two.owner_of_acceptance): outcomes acceptance_by_grantee, grantee_has_no_owner,
acceptance_other_binding. Plants grantee_signs_root, no_owner_read; the onward gate reads the charter in force there
(Root.sub_delegation), and closes with no root read. Plants root_gate_unread, root_seat_unchecked, root_seat_any_duty, root_through_lone_gate (the root seat read by the
lone-holder gate, not as the one gate's other path).

Not here: the term of an edge that carries sub-delegation (a shape rule of one row, and the caller's); an act
done under the chain after an edge ends (conferral_end.py, one call per edge); the aggregate-weight cap that
CC 2.4.1.3 names, which this walk does not have; a chain across two objects.

    python3 -I check_delegation.py      exit 1 on any difference
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)

CK = ST.CK
T, F = True, False
OBJ = "b"
B0 = ST.offer("b", "h1", ("h1", "h2", "h3"), "holder", "@", "self", cosigners=("h2", "h3"))
GRANT = ST.offer("gr", "h1", "A", "infra", OBJ, "group", ("b",), head=("b",), policy="accord_majority", counted="holder",
                 cosigners=("h2", "A"), sub=True)


def hop(i, by, to, scope, under, sub=False, accepted=True, names=()):
    return ST.offer(i, by, to, scope, OBJ, "seat", (under,) + tuple(names), under=under, sub=sub,
                    cosigners=(to,) if accepted else ())


def chain(n, sub_all=True):
    """A -> k1 -> ... -> kn, each hop the same scope, each carrying sub-delegation."""
    rows, by, under = [], "A", "gr"
    for i in range(1, n + 1):
        rows.append(hop("d%d" % i, by, "k%d" % i, "infra:detect", under, sub=sub_all))
        by, under = "k%d" % i, "d%d" % i
    return rows


D1 = hop("d1", "A", "B", "infra:detect", "gr", sub=True)
D2 = hop("d2", "B", "C", "infra:detect:x", "d1")
D3 = hop("d3", "C", "D", "infra:detect:x", "d2")
# (name, rows, [(key, scope, stands)])
CASES = [
    ("the counted grant seats its grantee", [B0, GRANT], [("A", "infra", T)]),
    ("one hop: the delegate holds the narrower scope and not the wider", [B0, GRANT, D1],
     [("B", "infra:detect", T), ("B", "infra", F)]),
    ("two hops down", [B0, GRANT, D1, D2], [("C", "infra:detect:x", T), ("C", "infra:detect", F)]),
    ("the gate: an onward hop by a delegate whose own grant carries no sub-delegation", [B0, GRANT, D1, D2, D3],
     [("D", "infra:detect:x", F), ("C", "infra:detect:x", T)]),
    ("two consents: a hop the delegate has not accepted", [B0, GRANT, hop("d1", "A", "B", "infra:detect", "gr", sub=True, accepted=False)],
     [("B", "infra:detect", F)]),
    ("attenuation: a hop bearing a scope the grant does not cover", [B0, GRANT, hop("dw", "A", "B", "other", "gr")],
     [("B", "other", F)]),
    ("attenuation: a hop widening back to the grant's own scope from a narrower one",
     [B0, GRANT, D1, hop("d2", "B", "C", "infra", "d1")], [("C", "infra", F)]),
    ("depth: %d links below the grant stand" % ST.DEPTH, [B0, GRANT] + chain(ST.DEPTH),
     [("k%d" % ST.DEPTH, "infra:detect", T)]),
    ("depth: the link after the cap does not", [B0, GRANT] + chain(ST.DEPTH + 1),
     [("k%d" % ST.DEPTH, "infra:detect", T), ("k%d" % (ST.DEPTH + 1), "infra:detect", F)]),
    ("an end: the delegator withdraws its hop, and the seat under it falls too",
     [B0, GRANT, D1, D2, ST.withdraw("wd", "A", "d1", ("d1",))],
     [("B", "infra:detect", F), ("C", "infra:detect:x", F), ("A", "infra", T)]),
    ("an end: the grantee withdraws its own acceptance of the grant, and everything below falls",
     [B0, GRANT, D1, D2, ST.withdraw("wg", "A", "gr", ("gr",))],
     [("A", "infra", F), ("B", "infra:detect", F), ("C", "infra:detect:x", F)]),
    ("a cycle: B grants the scope back to A; each is visited once and nobody gains",
     [B0, GRANT, D1, hop("back", "B", "A", "infra:detect", "d1", sub=True)],
     [("A", "infra", T), ("B", "infra:detect", T), ("B", "infra", F)]),
    ("a cycle with no grant under it seats nobody",
     [B0, hop("x1", "A", "B", "infra:detect", "x2", sub=True), hop("x2", "B", "A", "infra:detect", "x1", sub=True)],
     [("A", "infra:detect", F), ("B", "infra:detect", F)]),
    ("a self-edge: A grants itself under its own grant and gains nothing more",
     [B0, GRANT, hop("self", "A", "A", "infra:detect", "gr", sub=True)], [("A", "infra", T), ("A", "other", F)]),
]


# ---- a chain from a ROOT grant (cross-object rest 5): the grantee's seat names the grant (`bundle`) and stands while
# it resolves at the reader of the root view; the onward gate reads the charter in force there (Root.sub_delegation),
# closed with no root read. The room `room`; root grant gA (b0's holders h1 and h2 of three) names nA for it, duty infra
sys.path.insert(0, os.path.join(HERE, "..", "trust_root"))
import root as RT  # noqa: E402

ROOM = ST.found("room", "p1", ("p1", "p2"), cosigners=("p2",))
ROOMD = ST.found("room", "p1", ("p1", "p2", "nA"), {"moderate": ("p1",), "infra": ("p1",)}, cosigners=("p2", "nA"),
                 duties=("infra",))                              # infra declared; nA a member (a duty seat stands on one)
# the grantee is a node, nA, owned by uA (CC 3.1.2.1, CC 2.6.1.9): its owner-binding OB (the node's statement and the owner's),
# and the root seat RS, the OWNER's acceptance of the grant: signed by uA, to the grantee nA, citing the binding it rests on
OB = ST.offer("ob", "nA", "uA", "owner", "nA", "self", (), cosigners=("uA",))
RS = ST.offer("rs", "uA", "nA", "infra", "room", "root", ("room", "ob"), bundle="gA", sub=True, cites=("ob",))
RD1 = ST.offer("rd1", "nA", "B", "infra:detect", "room", "seat", ("rs",), under="rs", cosigners=("B",))
CSUB = {"name": "c0s", "duties": ("infra",), "sub_delegation": ("infra",)}
B0R = RT.bundle("b0", "fam", 0, ("h1", "h2", "h3"), seats=("n1",))
GA = RT.grant("gA", "b0", "nA", "room", ("h1", "h2"), identity=("node",))   # a node key: its grant needs an owner's acceptance
GROW = RT.bundle("b1", "fam", 1, ("h1", "h2", "h3", "h4", "h5"), prev=("b0",), charter=CSUB, seats=("n1",),
                 stmts=[("h1", 0), ("h2", 0), ("h3", 0)])                     # holders grow to five: gA's two lapse
ANCHOR = RT.reader(anchor="b0")
import check_root as CR  # noqa: E402   (CR.resign: every later bundle signed by the holders it adds)
AOW = CR.AO                                                      # root-fold's AO world: b0, b1, b2, and the sibling s0
GS = RT.grant("gs", "s0", "nA", "room", ("h1", "h2", "X"), identity=("node",))
RSS = dict(RS, bundle="gs")
# (name, bundles or None for no root read, reader, rows, [(key, scope, stands)])
ROOT_CASES = [
    ("a root grant in force seats its grantee, and the charter's sub_delegation lets it pass the duty on",
     [dict(B0R, charter=CSUB)], ANCHOR, [ROOM, OB, RS, RD1], [("nA", "infra", T), ("B", "infra:detect", T)]),
    ("the charter in force carries no sub_delegation: the onward hop is refused, the row's own `sub` mark not read",
     [B0R], ANCHOR, [ROOM, OB, RS, RD1], [("nA", "infra", T), ("B", "infra:detect", F)]),
    ("the holders grow to five at the reader (b1 acknowledged): gA's two voices lapse, and the seat ends with it",
     [dict(B0R, charter=CSUB), GROW], RT.reader(anchor="b0", acks=("b1",)), [ROOM, OB, RS, RD1],
     [("nA", "infra", F), ("B", "infra:detect", F)]),
    ("a reader whose anchor is not the genesis: the grant does not resolve for it, and the seat is nothing",
     [dict(B0R, charter=CSUB)], RT.reader(anchor="zz"), [ROOM, OB, RS, RD1], [("nA", "infra", F)]),
    ("no root read: the root seat seats nothing and the gate is closed", None, None, [ROOM, OB, RS, RD1],
     [("nA", "infra", F), ("B", "infra:detect", F)]),
    ("a root seat of another duty than the grant's seats nothing",
     [dict(B0R, charter=CSUB)], ANCHOR, [ROOM, OB, dict(RS, scope="other")], [("nA", "other", F)]),
    ("a root grant's seat of a duty the room's record declares (nA a member): not the lone holder's act, the one gate's other "
     "path (a resolving grant whose scope carries the duty); it stands",
     [dict(B0R, charter=CSUB)], ANCHOR, [ROOMD, OB, RS], [("nA", "infra", T)]),
    # the reader's monotone line (root-fold's AO world): gs is a grant on s0 (h1, h2 and X: h1 and h2's sibling at b0)
    ("the reader's line: a grant on a bundle the reader's line holds void (it acknowledged s0, then b2, which s0 is "
     "behind) seats nothing for that reader", AOW, RT.reader(anchor="b0", acks=("s0", "b2")), [ROOM, OB, RSS],
     [("nA", "infra", F)], (GS,)),
    # root-fold's rule 6 (every count at the head): h1 and h2 signed s0 and b1, so a reader that acknowledged only s0
    # is at b0, where they have no say (check_root's "capture ... closed"): the grant on s0 seats nothing there either
    ("and a reader that acknowledged only s0, with b1 known: rule 6 holds it at b0, and the same rows seat nothing",
     AOW, RT.reader(anchor="b0", acks=("s0",)), [ROOM, OB, RSS], [("nA", "infra", F)], (GS,)),
    ("and for a reader whose line holds s0 with no rival (b0 and s0 only, it acknowledged s0) the same rows seat nA",
     [b for b in AOW if b["id"] in ("b0", "s0")], RT.reader(anchor="b0", acks=("s0",)), [ROOM, OB, RSS],
     [("nA", "infra", T)], (GS,)),
    ("a root seat signed by a key the grant does not name seats nothing",
     [dict(B0R, charter=CSUB)], ANCHOR, [ROOM, OB, dict(RS, signer="X", to=("X",))], [("X", "infra", F)]),
]
# CC 4.5.5 reads a duty-scoped edge that states `under` as a deputy's edge that seats nobody. A hop under a ROOT grant's seat is
# not that edge (CC 3.2, "A chain from a root grant": "A delegation chain starts from a root grant only where the charter of the
# bundle the grant names carries `sub_delegation`. Each link of that chain is covered by a scope that charter carries"): where the
# room declares the duty (`infra`) and the grantee is its lone holder, the hop stands as it did
ROOMN = ST.found("room", "nA", ("nA",), {}, duties=("infra",))
MBN = ST.offer("mbn", "nA", "B", "member", "room", "group", ("room",), head=("room",), policy="community_invite", cosigners=("B",))
RD1N = ST.offer("rd1", "nA", "B", "infra:detect", "room", "seat", ("rs", "mbn"), under="rs", cosigners=("B",))
ROOT_CASES += [
    ("a room declaring the duty, its lone holder the grantee: the hop under the root grant's seat is no deputy's edge, and stands",
     [dict(B0R, charter=CSUB)], ANCHOR, [ROOMN, OB, RS, MBN, RD1N], [("nA", "infra", T), ("B", "infra:detect", T)]),
]
# 0.5.1, the real seed and its successor (Eric, first-hand): the genesis g (three holders, one seat c1 that is no
# holder, six duties, no sub_delegation) and b1 on it by two of three, its charter adding sub_delegation (on the
# wire the one `sub_delegation` token of charter.scope, read for every duty it carries, G29). A root grant to a person
# for infra:serve, its root seat, and an onward hop from that seat
DUT6 = ("assure:age", "infra:serve", "infra:attest", "infra:detect", "assure:capacity", "infra:attest_assurance")
GSEED = RT.bundle("g", "humanity-accord", 1, ("h1", "h2", "h3"), seats=("c1",), charter={"name": "accord", "duties": DUT6})
GSUCC = RT.bundle("b1", "humanity-accord", 2, ("h1", "h2", "h3"), prev=("g",), seats=("c1",),
                  charter={"name": "accord", "duties": DUT6, "sub_delegation": DUT6}, stmts=[("h1", 0), ("h2", 0)])
GSG = RT.grant("gS", "g", "nA", "room", ("h1", "h2"), duty="infra:serve", identity=("node",))      # named on the genesis
GSB = RT.grant("gS", "b1", "nA", "room", ("h1", "h2"), duty="infra:serve", identity=("node",))     # named on the successor
RSS1 = dict(RS, scope="infra:serve", bundle="gS")
HOP = ST.offer("hop", "nA", "B", "infra:serve", "room", "seat", ("rs",), under="rs", cosigners=("B",))
ROOT_CASES += [
    ("(vii) the seed alone: a grant on g seats nA for infra:serve, and the onward hop seats nobody (g's charter carries "
     "no sub_delegation)", [GSEED], RT.reader(anchor="g"), [ROOM, OB, RSS1, HOP],
     [("nA", "infra:serve", T), ("B", "infra:serve", F)], (GSG,)),
    ("(vii) the seed with b1 held: b1 is counted on g and moves a reader with no acknowledgement (CC 3.2 T6), so the "
     "onward hop stands under b1's sub_delegation", [GSEED, GSUCC], RT.reader(anchor="g"), [ROOM, OB, RSS1, HOP],
     [("nA", "infra:serve", T), ("B", "infra:serve", T)], (GSG,)),
    ("(vii) the reader acknowledged b1: the same grant on g (issued before b1) keeps nA's seat, and the onward hop "
     "stands under b1's sub_delegation", [GSEED, GSUCC], RT.reader(anchor="g", acks=("b1",)), [ROOM, OB, RSS1, HOP],
     [("nA", "infra:serve", T), ("B", "infra:serve", T)], (GSG,)),
    ("(vii) a grant named on b1, for a reader that acknowledged b1: nA, and the hop stands",
     [GSEED, GSUCC], RT.reader(anchor="g", acks=("b1",)), [ROOM, OB, RSS1, HOP],
     [("nA", "infra:serve", T), ("B", "infra:serve", T)], (GSB,)),
    ("(vii) the grant named on b1, for a reader with no acknowledgement: b1 is counted and moves it, so the grant "
     "resolves there, nA is seated, and the hop stands (b1's sub_delegation)",
     [GSEED, GSUCC], RT.reader(anchor="g"), [ROOM, OB, RSS1, HOP], [("nA", "infra:serve", T), ("B", "infra:serve", T)], (GSB,)),
]
# the acceptance read through the standing reading (CC 3.1.2.1, CC 2.6.1.9; check_conferral_two.owner_of_acceptance): it is
# the owner's, citing the owner-binding of the grantee's key. Each case names the registered outcome of the root seat `rs`
# (None: it seats), which concludes nothing
RS_GRANTEE = dict(RS, signer="nA")                        # the grantee's own key signs the acceptance
RS_NO_CITE = dict(RS, cites=())                           # it cites no owner-binding
RS_OTHER = dict(RS, signer="uB")                          # signed by a key that is not the binding's owner
OB2 = ST.offer("ob2", "nA", "uB", "owner", "nA", "self", ("ob",), cosigners=("uB",))   # a re-binding of nA to uB, naming ob
RS_STALE = dict(RS, names=("room", "ob", "ob2"))          # uA's acceptance, with the re-binding to uB in its past
PERSON = RT.grant("gP", "b0", "uP", "room", ("h1", "h2"), identity=("user",))          # a grant naming a person's key
OBP = ST.offer("obp", "uP", "uA", "owner", "uP", "self", (), cosigners=("uA",))        # a binding no owner-binding can make
RSP = dict(RS, to=("uP",), bundle="gP", names=("room", "obp"), cites=("obp",))
RSPB = dict(RS, signer="uP", to=("uP",), bundle="gP", names=("room",), cites=())      # a bare person key accepts its own grant
ROOT_CASES += [
    ("the acceptance is signed by the grantee's own key: acceptance_by_grantee, and it seats nothing",
     [dict(B0R, charter=CSUB)], ANCHOR, [ROOM, OB, RS_GRANTEE], [("nA", "infra", F)], (GA,), {"rs": "acceptance_by_grantee"}),
    ("the acceptance cites no owner-binding: acceptance_other_binding",
     [dict(B0R, charter=CSUB)], ANCHOR, [ROOM, OB, RS_NO_CITE], [("nA", "infra", F)], (GA,),
     {"rs": "acceptance_other_binding"}),
    ("the acceptance is signed by a key that is not the binding's owner: acceptance_not_by_owner (named acceptance_other_binding "
     "until 0.9.0)",
     [dict(B0R, charter=CSUB)], ANCHOR, [ROOM, OB, RS_OTHER], [("nA", "infra", F)], (GA,),
     {"rs": "acceptance_not_by_owner"}),
    ("the owner's acceptance, with a re-binding of the key to another owner in its past: the binding it cites is ended",
     [dict(B0R, charter=CSUB)], ANCHOR, [ROOM, OB, OB2, RS_STALE], [("nA", "infra", F)], (GA,),
     {"rs": "acceptance_other_binding"}),
    ("a grant naming a person's key: no owner-binding binds it, the grant has no acceptance and confers nothing "
     "(grantee_has_no_owner), though a binding is cited",
     [dict(B0R, charter=CSUB)], ANCHOR, [ROOM, OBP, RSP], [("uP", "infra", F)], (PERSON,), {"rs": "grantee_has_no_owner"}),
    ("a grant naming a bare person's key, accepted by that key (no owner-binding at all): grantee_has_no_owner, and it "
     "seats nothing",
     [dict(B0R, charter=CSUB)], ANCHOR, [ROOM, RSPB], [("uP", "infra", F)], (PERSON,), {"rs": "grantee_has_no_owner"}),
    ("the control: the owner's acceptance of the node's grant seats it",
     [dict(B0R, charter=CSUB)], ANCHOR, [ROOM, OB, RS], [("nA", "infra", T)], (GA,), {"rs": None}),
]
# CC 3.4, "A key held for an organisation": the owner binding names a group in `on_behalf_of`; the acceptance stands on a binding of an
# affiliation, waits on a group not held, and finds no owner-binding in a group that is no affiliation
AFF = ST.found("aff", "p1", ("p1", "p2"), cosigners=("p2",), declared_cohort="affiliations")
OBA = dict(OB, on_behalf_of="aff", names=("aff",))          # the binding names the group's roster version
OBG = dict(OB, on_behalf_of="room", names=("room",))
OBZ = dict(OB, on_behalf_of="zz")
ROOT_CASES += [
    ("the binding names an affiliation: it binds the steward, and the acceptance seats the key",
     [dict(B0R, charter=CSUB)], ANCHOR, [ROOM, AFF, OBA, RS], [("nA", "infra", T)], (GA,), {"rs": None}),
    ("the binding names a group that is no affiliation: it concludes nothing, the acceptance finds no owner-binding",
     [dict(B0R, charter=CSUB)], ANCHOR, [ROOM, OBG, RS], [("nA", "infra", F)], (GA,), {"rs": "acceptance_other_binding"}),
    ("the binding names a group whose founding record is not held: the acceptance waits on it",
     [dict(B0R, charter=CSUB)], ANCHOR, [ROOM, OBZ, RS], [("nA", "infra", F)], (GA,), {"rs": "cited_binding_not_held"}),
]
REREAD_ROWS = [ROOM, OB, RS, RD1]
ROOT_PLANTS = ("root_gate_unread", "root_seat_unchecked", "root_seat_any_duty", "root_through_lone_gate",
               "grantee_signs_root", "no_owner_read", "deputy_edge_root_too")


def root_answers(case, plant=None, order=None):
    _name, bundles, rd, rows, asks = case[:5]
    grants = case[5] if len(case) > 5 else (GA,)
    rows = order or rows
    saved = set(ST.MUT)
    if plant: ST.MUT.add(plant)
    try:
        ctx = ST.root_view(RT.Root(CR.resign(bundles), (), grants), rd) if bundles is not None else None
        if ctx: ctx.__enter__()
        try:
            S = CK.concluded(CK.kept(list(rows)), lambda r, P, past: ST.seat_rule(r, P, past))
            Q = ST.Seats(S)
            return [Q.stands(k, sc, "room") for k, sc, _ in asks]
        finally:
            if ctx: ctx.__exit__()
    finally:
        ST.MUT.clear(); ST.MUT |= saved


def root_why(case):
    """{row id: the registered outcome of the root seat it is (None: it seats)} for the rows a case names (its seventh
    member), read over every row it holds."""
    _name, bundles, rd, rows, _asks, grants, why = case[:7]
    with ST.root_view(RT.Root(CR.resign(bundles), (), grants), rd):
        S = CK.concluded(CK.kept(list(rows)), lambda r, P, past: ST.seat_rule(r, P, past))
        out = {}
        for i in why:
            r = next(q for q in rows if q["id"] == i)
            out[i] = ST.root_seat_reason(r, list(S.Cs), lambda x: S.anc[x])[1]
        return out


# r75: standing is re-read at the reader. Rows concluded while the grant resolved are read after it lapsed (the holders
# grew at the reader): the seat is not held. (concluded under, read under, [(key, scope, stands)])
LIVE_VIEW = ([dict(B0R, charter=CSUB)], ANCHOR)
LAPSED_VIEW = ([dict(B0R, charter=CSUB), GROW], RT.reader(anchor="b0", acks=("b1",)))
REREAD = [("concluded while the grant resolved, read after it lapsed: no seat, and no onward hop", LIVE_VIEW, LAPSED_VIEW,
           [("nA", "infra", F), ("B", "infra:detect", F)]),
          ("the control: concluded and read while it resolves", LIVE_VIEW, LIVE_VIEW,
           [("nA", "infra", T), ("B", "infra:detect", T)])]


def reread_answers(case, plant=None):
    _n, at, now, asks = case
    saved = set(ST.MUT)
    if plant: ST.MUT.add(plant)
    try:
        with ST.root_view(RT.Root(CR.resign(at[0]), (), (GA,)), at[1]):
            S = CK.concluded(CK.kept(list(REREAD_ROWS)), lambda r, P, past: ST.seat_rule(r, P, past))
        with ST.root_view(RT.Root(CR.resign(now[0]), (), (GA,)), now[1]):
            Q = ST.Seats(S)
            return [Q.stands(k, sc, "room") for k, sc, _ in asks]
    finally:
        ST.MUT.clear(); ST.MUT |= saved


def read(rows, plant=None):
    S = CK.State(list(rows), {r["id"]: True for r in rows})
    Q = ST.Seats(S, depth=10 ** 6 if plant == "no_cap" else ST.DEPTH)
    return Q


def answers(rows, asks, plant=None):
    rows = list(rows)
    if plant == "one_consent":
        rows = [dict(r, cosigners=tuple(r["to"])) if r.get("conf") == "seat" else r for r in rows]   # read as accepted
    if plant == "no_gate":
        rows = [dict(r, sub=True) if r["kind"] == "offer" else r for r in rows]
    saved = ST.covers
    if plant == "no_attenuation":
        ST.covers = lambda have, want: True
    try:
        Q = read(rows, plant)
        return [Q.stands(k, s, OBJ) for k, s, _ in asks]
    finally:
        ST.covers = saved


def main():
    problems, orders = [], 0
    for name, rows, asks in CASES:
        want = [w for _, _, w in asks]
        got = answers(rows, asks)
        if got != want:
            problems.append("%s: got %s, expected %s" % (name, got, want))
        # the seats are a function of the set: every order of the rows above the founding one
        tail = rows[1:]
        perms = itertools.permutations(tail) if len(tail) <= 6 else [tail, tail[::-1]]
        for p in perms:
            orders += 1
            if answers([rows[0]] + list(p), asks) != got:
                problems.append("%s: order %s differs" % (name, [r["id"] for r in p]))
                break
    for case in ROOT_CASES:
        want = [w for _, _, w in case[4]]
        for o in itertools.permutations(case[3][1:]):
            o = list(o)
            if root_answers(case, order=[case[3][0]] + list(o)) != want:
                problems.append("root %s: got %s, expected %s" % (case[0], root_answers(case), want))
                break
    for case in ROOT_CASES:
        if len(case) > 6 and root_why(case) != case[6]:
            problems.append("root %s: the outcome is %s, expected %s" % (case[0], root_why(case), case[6]))
    for case in REREAD:
        if reread_answers(case) != [w for _, _, w in case[3]]:
            problems.append("reread %s: got %s" % (case[0], reread_answers(case)))
    if all(reread_answers(c, "root_seat_stored") == [w for _, _, w in c[3]] for c in REREAD):
        problems.append("plant root_seat_stored not caught by a reread case")
    root_caught = 0
    for plant in ROOT_PLANTS:
        hit = [c[0] for c in ROOT_CASES if root_answers(c, plant) != [w for _, _, w in c[4]]]
        root_caught += bool(hit)
        if not hit:
            problems.append("plant %s not caught by a root case" % plant)
    caught = 0
    for plant in ("no_cap", "no_gate", "no_attenuation", "one_consent"):
        hit = [name for name, rows, asks in CASES if answers(rows, asks, plant) != [w for _, _, w in asks]]
        caught += bool(hit)
        print("  plant %-15s %s" % (plant, "caught by: %s" % hit[0] if hit else "NOT CAUGHT"))
        if not hit:
            problems.append("plant %s not caught" % plant)
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d answers, %d orders, %d of 4 planted breaks caught; %d root-chain cases, %d of %d "
          "planted breaks caught" % ("ok" if not problems else "%d problems" % len(problems), len(CASES),
                                     sum(len(a) for _, _, a in CASES), orders, caught, len(ROOT_CASES), root_caught,
                                     len(ROOT_PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
