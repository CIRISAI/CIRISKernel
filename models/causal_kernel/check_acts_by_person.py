#!/usr/bin/env python3
"""
check_acts_by_person.py: an act in a room is its PERSON's, from any live device (CIRISConstitution#224; seat.py: acts_for,
person_set, person_at_row, signs_as).

A person has one or more devices, each its own key. Rosters, duty holders and `to` lists name PERSONS by their first key; a
row's `signer` is the key of the device that signed. The person is the kernel's own reading of the signing key in the act's
own causal past (rep_of), never a claimed `iss`. A device evicted or revoked before the act, a key of two persons and an
agent's key speak for nobody; an agent acts under its own seat.

    the rules   a lone act (takedown, quarantine, slashing) and its release by the holder that made it; a reconsideration
                (the reviewer is a review holder, and is not the person the act is against); a moderator's lone removal of
                an agent's key; its receipt by another duty holder; a countersign by the designated official; an
                invitation's acceptance or decline; a person's own leaving of a room (a resignation, a withdrawal of its own
                seat); a moderator's act kept in force by its signer's standing
    unchanged   a person's first device answers as it always did; one person's two devices never judge, receipt or
                countersign their own act from another device; counts in a person's own device list stay by key (check_key_person)

Each case is a hand-written answer in arrival orders. Planted breaks (seat.MUT), each of which must change a case:
    lone_act_by_key         a lone act's signer must itself be the duty holder
    lone_removal_by_key     an agent's lone removal's signer must itself be the moderator
    node_speaks             a node's key on a person's list acts for that person (seat.machine_key reads an agent's key alone)
    reconsider_target_by_key  the reviewer is compared with the content's author by key
    review_by_key           the reviewer must itself be the review holder
    release_by_key          a release must be signed by the key that withheld
    reply_by_key            an invitation's reply, and a seat's acceptance, must be signed by the invited key itself
    stay_by_key             a person's own end of its stay is read by the signing key alone
    resign_by_key           a resignation's signer must itself be the member
    remover_by_key          a lone act is kept by its signer's own standing alone
    receipt_by_key          a receipt must be signed by the duty holder's own key
    countersign_by_key      the countersign must be signed by the official's own key
    second_bite_by_key      the moderator whose act was lifted is barred by its key alone, not its person

    python3 -I check_acts_by_person.py      exit 1 on any difference
"""
import itertools
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402
ST.LAW_LOCK[0] = "not_read"      # law.lock: these worlds test the count on a roster; the lock has its own checks (check_election.py)
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import window as WN  # noqa: E402
import key_end as KE  # noqa: E402

CK = ST.CK
T, F = True, False
RULE = lambda r, P, past: WN.rule(r, P, past)


def found(i, k):
    return ST.offer(i, k, (k,), "self", "@", "self")


def add(i, roster, k, signers, heads):
    return ST.offer(i, signers[0], k, "self", roster, "group", tuple(heads), head=tuple(heads), policy="self_roster_add",
                    counted="self", cosigners=tuple(signers[1:]) + (k,))


def evict(i, roster, k, signers, heads):
    return ST.unseat(i, signers[0], k, "self", roster, "group", tuple(heads), head=tuple(heads), policy="self_roster_evict",
                     counted="self", cosigners=tuple(signers[1:]))


SP = {i: found("S%d" % i, "p%d" % i) for i in (1, 2, 3, 4)}
P1B = add("a1b", "S1", "p1b", ("p1",), ("S1",))
P1C = add("a1c", "S1", "p1c", ("p1", "p1b"), ("a1b",))
EV = evict("e1b", "S1", "p1b", ("p1", "p1c"), ("a1c",))               # p1b evicted by p1's two other keys
X1B = add("x1b", "S2", "p1b", ("p2",), ("S2",))                        # p1b also a key of p2's roster: two persons
# a key's kind on a list is asked of the row that adds it (KEY_KIND.md 5c): AG and ND are added to p1's list by rows that NAME their own records,
# so each is a machine's key there, and its own. Added by a row that does not name the record (AGA0, NDA0), the same key is p1's device
AGR = ST.offer("rg", "AG", "AG", "registered", "AG", "self", identity=("agent",))      # AG says it is an agent's key
NDR = ST.offer("rn", "ND", "ND", "registered", "ND", "self", identity=("node",))        # ND says it is a node's key
AGA0 = add("aAG", "S1", "AG", ("p1",), ("S1",))
NDA0 = add("aND", "S1", "ND", ("p1",), ("S1",))
AGA = dict(AGA0, names=tuple(AGA0["names"]) + ("rg",))
NDA = dict(NDA0, names=tuple(NDA0["names"]) + ("rn",))
# the devices of p1 the world names: (rows, names that put them in every row's past)
WORLDS = {
    "first": ([], (), "p1"),
    "live": ([P1B], ("a1b",), "p1b"),
    "evicted": ([P1B, P1C, EV], ("e1b",), "p1b"),
    "two": ([P1B, X1B], ("a1b", "x1b"), "p1b"),
    "agent": ([AGA, AGR], ("aAG", "rg"), "AG"),
    "node": ([NDA, NDR], ("aND", "rn"), "ND"),
    "agent_unnamed": ([AGA0, AGR], ("aAG", "rg"), "AG"),
    "node_unnamed": ([NDA0, NDR], ("aND", "rn"), "ND"),
}
EVA = evict("e1a", "S1", "p1", ("p1b", "p1c"), ("a1c",))              # p1 evicted by p1's two other keys
RVA = KE.revoke("rv1", "p1", None, ("a1c",))      # p1 revoked itself, no moment stated (revoke-all)
EDGE = {                                      # the page's rows 2 to 8b: accept, leave, moderate
    "r2": ([P1B, P1C], ("a1c",), "p1"),
    "r3": ([P1B, P1C], ("a1c",), "p1b"),
    "r4": ([P1B, P1C, EV], ("e1b",), "p1b"),
    "r5": ([P1B, P1C, EVA], ("e1a",), "p1"),
    "r6": ([P1B, P1C, EVA], ("e1a",), "p1b"),
    "r7": ([P1B, P1C, RVA], ("rv1",), "p1b"),
}
WORLDS.update(EDGE)
# B revoked its own key (the person's other device, p1b): the revocation before the act (the act names it), beside it (unnamed), after it
# (it names the act: the act stands)
RVM = KE.revoke("rvm", "p1b", 100, ("a1c",))      # B revoked its own key after its instant 100: the act (instant 50) is before it
RVB = KE.revoke("rvb", "p1b", None, ("a1c",))
WORLDS.update({"rb_before": ([P1B, P1C, RVB], ("rvb",), "p1b"), "rb_beside": ([P1B, P1C, RVB], ("rvb",), "p1b"),
               "rb_after": ([P1B, P1C], ("a1c",), "p1b"), "rb_moment": ([P1B, P1C, RVM], ("a1c",), "p1b"),
               "rb_late": ([P1B, P1C, RVM], ("a1c",), "p1b"), "rb_mom_past": ([P1B, P1C], ("a1c",), "p1b"),
               "rb_mom_beside": ([P1B, P1C, RVM], ("a1c",), "p1b"),
               # the cut (CC 2.4.1.1): in the revocation's past and before its moment; in its past and after it; beside it and held first,
               # before the moment and after it; held first under a revocation that states no moment
               "rb_cut": ([P1B, P1C], ("a1c",), "p1b"), "rb_cut_late": ([P1B, P1C], ("a1c",), "p1b"),
               "rb_first": ([P1B, P1C, RVM], ("a1c",), "p1b"), "rb_first_late": ([P1B, P1C, RVM], ("a1c",), "p1b"),
               "rb_first_all": ([P1B, P1C, RVB], ("a1c",), "p1b")})


# row 9: B removed, then added back by the others; the act names the new place (r9) or only the old one (r9old)
RA1B = add("ra1b", "S1", "p1b", ("p1", "p1c"), ("e1b",))
WORLDS.update({"r9": ([P1B, P1C, EV, RA1B], ("ra1b",), "p1b"), "r9old": ([P1B, P1C, EV, RA1B], ("a1b",), "p1b")})
# row 9a with the removal in the act's past (it names the removal, not the new place): read as row 4 by the page; the model's answers are in TEXT_DIFFERS
WORLDS.update({"r9past": ([P1B, P1C, EV, RA1B], ("e1b",), "p1b")})
# the add back landed by a later yes the act does not name (its own past holds the add back, not the yes)
RA1BY = dict(add("ra1b", "S1", "p1b", ("p1",), ("e1b",)), window="self_roster_add")
YRA = ST.R("yra", "answer", "p1c", ("ra1b",), obj="S1", of="ra1b", says="assent")
WORLDS.update({"r9yes": ([P1B, P1C, EV, RA1BY, YRA], ("ra1b",), "p1b"), "r9yesc": ([P1B, P1C, EV, RA1BY, YRA], ("ra1b", "yra"), "p1b")})


def stamp(kind, rows):
    """For the revocation that states a moment, the act states one before it, and the revocation does not have the act in its past."""
    at = {"rb_moment": 50, "rb_late": 150, "rb_cut": 50, "rb_cut_late": 150, "rb_first": 50, "rb_first_late": 150, "rb_first_all": 50}.get(kind)
    more = dict(at=at) if at is not None else {}
    if kind.startswith("rb_first"): more["held_first"] = ("rvb" if kind == "rb_first_all" else "rvm",)
    return [dict(x, **more) if more and x["id"] in ("ac", "w", "td") else x for x in rows]


def after_rows(kind, actid):
    """The revocation that has the act in its own past (so it reaches it), for the world where it comes after."""
    if kind in ("rb_mom_past", "rb_cut", "rb_cut_late"): return [KE.revoke("rvm", "p1b", 100, ("a1c", actid))]
    return [KE.revoke("rvb", "p1b", None, ("a1c", actid))] if kind == "rb_after" else []
ROSTERS = [SP[1], SP[2], SP[3], SP[4]]
TDK = "takedown_notice:dmca512"      # a basis that withholds first (an unknown or immediate basis is not liftable)


NAMED = [True]       # the acts name the rows that seat the devices (the founding record's names); False: they do not


def world(kind):
    devs, names, d = WORLDS[kind]
    if kind == "rb_beside": return ROSTERS + devs, (("a1c",) if NAMED[0] else ()), d
    return ROSTERS + devs, (tuple(names) if NAMED[0] or kind == "rb_before" else ()), d


def act(i, kind, signer, heads, names=(), obj="g", **kw):
    return ST.R(i, kind, signer, tuple(heads) + tuple(names), obj=obj, head=tuple(heads), window="moderation_overturn", **kw)


def room(names, duties=None):
    """A room of p1..p4: p1 holds takedown, slash, review; p2 holds takedown and slash (a second holder to receipt); the
    founding row names the devices' rows so that they are in the past of every act."""
    duties = duties or {"takedown": ("p1", "p2"), "slash": ("p1", "p2"), "review": ("p1",), "moderate": ("p1", "p2")}
    return ST.found("g", "p1", ("p1", "p2", "p3", "p4"), duties, cosigners=("p2", "p3", "p4"), names=tuple(names))


def post(i, k):
    return CK.row(i, "post", k, ("g",), room="g")


# an agent's key admitted to the room, a moderator's lone removal of it
AGX = ST.offer("agx", "p1", "AGX", "agent", "g", "group", ("g",), head=("g",), policy="community_invite",
               cosigners=("p2", "p3", "AGX"))


def stands_in(rows, i):
    S = ST.concluded_linked(CK.kept(list(rows)), RULE)
    return bool(ST.stands(S, i)), S


def concl(rows, i): return stands_in(rows, i)[0]
def force(rows, i):
    S = ST.concluded_linked(CK.kept(list(rows)), RULE)
    return ST.act_in_force(S, i)
KEYVIEW = [True]      # read the rows through the key lane's end rule (key_end.counts_by), as the crate's own spec does; both ways run


def members(rows, room_="g"):
    S = ST.concluded_linked(CK.kept(list(rows)), RULE)
    return tuple(sorted(ST.Seats(S).holders("member", room_)))


class through_keys:
    """Every row read through the key check (`ST.KEY_VIEW`: key_end.counts_by over the rows held), when KEYVIEW is on."""
    def __init__(self, rows): self.rows = rows; self.on = KEYVIEW[0]

    def clear(self):
        for m in ("_READER_MEMO", "_VOID_MEMO", "_EMEMO", "_SEATS_OF"): getattr(ST, m).clear()

    def __enter__(self):
        if not self.on: return self
        S1 = ST.concluded_linked(CK.kept(list(self.rows)), RULE)
        roster = ST.self_roster_ends(S1)
        KS = KE.state(list(self.rows))
        final = frozenset(i for i in S1.by if ST.final_by_ack(S1, i, KS, roster))
        ST.KEY_VIEW.append(lambda rid, k: KE.counts_by(KS, rid, k, None, final, roster))
        self.clear()
        return self

    def __exit__(self, *a):
        if self.on: ST.KEY_VIEW.pop(); self.clear()


CASES = []        # (name, rows builder: kind -> rows, query, {kind: expected})


def case(name, build, query, unnamed=None, **want):
    # a node's key on the person's list is read as an agent's key there is: its own, whatever list names it (0.16.3). Every case that says what
    # an agent's key does says the same of a node's
    unnamed = dict(unnamed or {})
    if "agent" in want: want.setdefault("node", want["agent"])
    if "agent" in unnamed: unnamed.setdefault("node", unnamed["agent"])
    # ... and the same key added by a row that does not name its record acts as any device of the person does
    for w in ("agent_unnamed", "node_unnamed"):
        if "agent" in want and "live" in want:
            want.setdefault(w, want["live"])
            if "live" in unnamed: unnamed.setdefault(w, unnamed["live"])
    CASES.append((name, build, query, want, unnamed))


# ---- lone acts and their release ------------------------------------------------------------------------------------
def td_by(k):
    def b(kind):
        r, nm, d = world(kind)
        more = ("c3",)
        if kind == "r7":       # the first device founds the room, revokes its own key after it, and the second device acts after that
            r = [x for x in r if x["id"] != "rv1"]
            nm, more = tuple(n for n in nm if n != "rv1"), ("c3", "rv1")
            return r + [room(nm), KE.revoke("rv1", "p1", None, ("a1c", "g")), post("c3", "p3"), act("td", TDK, d, ("g",), more, of="c3")], "td"
        return r + [room(nm), post("c3", "p3"), act("td", TDK, d if k == "dev" else "p1", ("g",), more, of="c3")], "td"
    return b
case("a takedown by its holder's device concludes; by a device that speaks for nobody it does not", td_by("dev"), "concl",
     first=T, live=T, evicted=F, two=F, agent=F)
case("the same takedown is in force: the signer's standing is its person's", td_by("dev"), "force",
     first=T, live=T, evicted=F, two=F, agent=F)


def release_by(withhold_by, release_by_):
    def b(kind):
        r, nm, d = world(kind)
        w = act("qw", "quarantine:withhold", d if withhold_by == "dev" else "p1", ("g",), target="p3")
        rel = act("qr", "quarantine:release", d if release_by_ == "dev" else "p1", ("g",), ("qw",), target="qw")
        return r + [room(nm), w, rel], "qr"
    return b
case("a release by the holder's device of the withhold its first device made concludes", release_by("first", "dev"), "concl",
     first=T, live=T, evicted=F, two=F, agent=F)
case("a release by the first device of the withhold a device made concludes", release_by("dev", "first"), "concl",
     first=T, live=T, evicted=F, two=F, agent=F)


def release_other(kind):
    r, nm, d = world(kind)
    w = act("qw", "quarantine:withhold", "p1", ("g",), target="p3")
    rel = act("qr", "quarantine:release", "p2", ("g",), ("qw",), target="qw")
    return r + [room(nm), w, rel], "qr"
case("another holder's release concludes nothing, whoever's device the withhold was", release_other, "concl",
     first=F, live=F, evicted=F, two=F, agent=F)


# ---- no second bite (CC 4.5.13): the moderator whose act was lifted is its PERSON, from any device -----------------------------
def second_bite(by_dev, other=None):
    def b(kind):
        r, nm, d = world(kind)
        td = act("td", TDK, "p1", ("g",), ("c3",), of="c3")
        obs = [WN.answer("o%d" % i, "p%d" % i, "td", "object") for i in (2, 3, 4)]
        lift = ST.offer("lf", "p2", (), "act", "g", "group", ("td", "o2", "o3", "o4", "g"), head=("g",), cites=("td",),
                        policy="moderation_overturn", cosigners=())
        td2 = act("td2", TDK, other or (d if by_dev else "p1"), ("lf",), ("c3", "lf"), of="c3")
        return r + [room(nm), post("c3", "p3"), td, *obs, lift, td2], "td2"
    return b
case("p1's takedown is lifted: p1's second takedown of the item, from the first device or from another live device of p1, "
     "concludes nothing (the moderator is the person)", second_bite(True), "concl", first=F, live=F, evicted=F, two=F, agent=F)
case("and from the first device, whatever device list is named", second_bite(False), "concl", first=F, live=F, evicted=F, two=F, agent=F)
case("another holder (p2) may take the same act on the same item", second_bite(False, "p2"), "concl", first=T, live=T, evicted=T, two=T, agent=T)


# ---- an act and the act it is about, both by devices (the second names the first in its names, its target or its cites) ----
def chain_release(kind):
    r, nm, d = world(kind)
    w = act("qw", "quarantine:withhold", d, ("g",), target="p3")
    rel = act("qr", "quarantine:release", d, ("g",), ("qw",), target="qw")
    return r + [room(nm), w, rel], "qr"
case("a release by the holder's device of the withhold that device made concludes", chain_release, "concl",
     first=T, live=T, evicted=F, two=F, agent=F)


def chain_reconsider(kind):
    r, nm, d = world(kind)
    td = act("td", TDK, "p2", ("g",), ("c3",), of="c3")             # (p2's: a reviewer is recused from an act they took, #189)
    rc = act("rc", "reconsideration:new_evidence", d, ("g",), ("td",), cites=("td",), outcome="reversed")
    return r + [room(nm), post("c3", "p3"), td, rc], "rc"
case("a reconsideration by the review holder's device of another holder's takedown concludes", chain_reconsider, "concl",
     first=T, live=T, evicted=F, two=F, agent=F)


def chain_recused(kind):
    r, nm, d = world(kind)
    td = act("td", TDK, d, ("g",), ("c3",), of="c3")
    rc = act("rc", "reconsideration:new_evidence", "p1", ("g",), ("td",), cites=("td",), outcome="reversed")
    return r + [room(nm), post("c3", "p3"), td, rc], "rc"
case("#189: a reconsideration by the person who took the act (the act by their device, the reversal by the first device) concludes nothing: the "
     "reviewer is recused by person", chain_recused, "concl", first=F, live=F, evicted=F, two=F, agent=F)


# ---- a reconsideration: not the person the act is against; a review holder ------------------------------------------------
def reconsider(content_by, review_by_):
    def b(kind):
        r, nm, d = world(kind)
        who = lambda s: d if s == "dev" else s
        rows = r + [room(nm), post("c1", who(content_by)),
                    act("td", TDK, "p2", ("g",), ("c1",), of="c1"),
                    act("rc", "reconsideration:new_evidence", who(review_by_), ("g",), ("td",), cites=("td",), outcome="reversed")]
        return rows, "rc"
    return b
case("the review holder's device reverses a takedown of another's post", reconsider("p3", "dev"), "concl",
     first=T, live=T, evicted=F, two=F, agent=F)
case("the review holder reverses the takedown of its own device's post: the person it is against", reconsider("dev", "p1"), "concl",
     unnamed={"live": T}, first=F, live=F, evicted=T, two=T, agent=T)


def reconsider_in_force(kind):
    rows, _ = reconsider("dev", "p1")(kind)
    return rows, "td"
case("a reversal by the writer's person stays concluded where the link came late, and takedown stays in force", reconsider_in_force, "force",
     first=T, live=T, evicted=F, two=F, agent=F)
case("the review holder's device reverses the takedown of the holder's own post", reconsider("p1", "dev"), "concl",
     first=F, live=F, evicted=F, two=F, agent=F)
case("a device reverses the takedown of its own post", reconsider("dev", "dev"), "concl",
     first=F, live=F, evicted=F, two=F, agent=F)


# ---- a moderator's lone removal of an agent's key, and a receipt of a lone act ------------------------------------------
def remove_agent(kind):
    r, nm, d = world(kind)
    g = room(nm)
    x = ST.unseat("x", d, "AGX", "agent", "g", "group", ("agx",), head=("agx",), policy="community_remove")
    return r + [g, AGX, x], "x"
case("a moderator's device removes an agent's key alone", remove_agent, "concl", first=T, live=T, evicted=F, two=F, agent=F)


def receipted(receipt_by):
    def b(kind):
        r, nm, d = world(kind)
        # p1 lays its takedown duty down after the act; p2 or p2's device receipts it
        td = act("td", TDK, "p1", ("g",), ("c3",), of="c3")
        lay = ST.withdraw("ld", "p1", "g", ("td",), scope="takedown")
        rc = CK.row("rq", "ack", d if receipt_by == "dev" else "p2", ("td",), of="td")
        return r + [room(nm), post("c3", "p3"), td, rc, lay], "td"
    return b
case("a lone act whose holder laid its duty down is kept by another holder's receipt; a device of the signer is no other",
     receipted("p2"), "force", first=T, live=T, evicted=T, two=T, agent=T)
case("a receipt by the signer's own device is no receipt (one person never receipts its own act)", receipted("dev"), "force",
     first=F, live=F, evicted=F, two=F, agent=F)


# the second holder's own device
S2B = add("a2b", "S2", "p2b", ("p2",), ("S2",))


def receipted_by_device(kind):
    td = act("td", TDK, "p1", ("g",), ("c3",), of="c3")
    lay = ST.withdraw("ld", "p1", "g", ("td",), scope="takedown")
    rc = CK.row("rq", "ack", "p2b" if kind != "first" else "p2", ("td",), of="td")
    return ROSTERS + [S2B, room(("a2b",) if NAMED[0] else ()), post("c3", "p3"), td, rc, lay], "td"
case("a receipt from another holder's device keeps the act in force", receipted_by_device, "force",
     first=T, live=T, evicted=T, two=T, agent=T)


# ---- a countersign by the designated official's device --------------------------------------------------------------------
SO = found("SO", "O")
O2 = add("aO2", "SO", "O2", ("O",), ("SO",))
def a1_row():
    return ST.found("a1", "A", ("A",), {ST.OFFICER: ("A",)}, declared_cohort="affiliations", official="O", names=("aO2",) if NAMED[0] else ())
A1B = ST.offer("a1b", "A", ("B",), "member", "a1", "group", ("a1",), head=("a1",), cosigners=("B",), counted=ST.OFFICER)
B1 = CK.row("b1", "post", "B", ("a1b",), room="a1")


def countersigned(kind):
    atd = act("atd", TDK, "A", ("a1b",), ("b1",), obj="a1", of="b1", cosigners=("O" if kind == "first" else "O2",))
    return [SO, O2, a1_row(), A1B, B1, atd], "atd"
case("a one-officer affiliation's act is decided by the official's device", countersigned, "force", first=T, live=T)


# the officer's own other device countersigns: not outside the seat, whether or not its link is in the act's past
SA = found("SA", "A")
AA2 = add("aA2", "SA", "A2", ("A",), ("SA",))


A1X = ST.found("a1x", "A", ("A",), {ST.OFFICER: ("A",)}, declared_cohort="affiliations", official="A2")    # the official is the officer's device
A1XB = ST.offer("a1xb", "A", ("B",), "member", "a1x", "group", ("a1x",), head=("a1x",), cosigners=("B",), counted=ST.OFFICER)
B1X = CK.row("b1x", "post", "B", ("a1xb",), room="a1x")


def countersigned_by_officer(kind):
    nm = ("aA2",) if NAMED[0] else ()
    if kind == "first":
        return countersigned("first")
    atd = act("atd", TDK, "A", ("a1xb",), ("b1x",) + nm, obj="a1x", of="b1x", cosigners=("A2",))
    return [SO, O2, SA, AA2, A1X, A1XB, B1X, atd], "atd"
case("a countersign by the officer's own other device decides nothing: concluded, not in force", countersigned_by_officer, "force",
     first=T, live=F)


def countersigned_then_seated(kind):
    """The same, and the affiliation then admits that device by a row with its own `agent` record in its past: an agent's place, from there on."""
    rows, q = countersigned_by_officer(kind)
    if kind == "first": return rows, q
    ra = ST.offer("rA2", "A2", "A2", "registered", "A2", "self", identity=("agent",))
    return rows + [ra, ST.offer("a1o", "A", ("A2",), "member", "a1x", "group", ("atd", "a1xb", "rA2"), head=("a1xb",), cosigners=("A2",), counted=ST.OFFICER)], q
case("and the affiliation's later seating of that device as an agent changes nothing in it: an act is read at its own past", countersigned_then_seated, "force",
     first=T, live=F)


# ---- a device the room has seated as an agent: no act of its person there (KEY_KIND.md 5b) ------------------------------------
# The cases above, the person's device seated by the room's count as an agent before the acts. The seating is the head every act names. The add
# to the person's list names no record of the key, so the key is the person's device everywhere but in this room
def seated(build, key, admitter="p2", others=("p3", "p4"), room_="g", last="g"):
    ags = ST.offer("ags", admitter, key, "agent", room_, "group", (last,), head=(last,), policy="community_invite", cosigners=tuple(others) + (key,))

    def b(kind):
        rows, q = build(kind)
        out = []
        for r in rows:
            if r.get("head") == (last,): r = dict(r, head=("ags",), names=tuple("ags" if n == last else n for n in r["names"]))
            if r["kind"] == "withdraw" and r.get("target") == last: r = dict(r, names=tuple(r["names"]) + ("ags",))    # a lay-down names the newest head
            out.append(r)
            if r["id"] == last: out.append(ags)
        return out, q
    return b


case("a takedown by its holder's device, which the room has seated as an agent: the key's own act, and it holds no duty",
     seated(td_by("dev"), "p1b"), "concl", live=F)
case("a takedown by the holder's first key, their device seated as an agent: the holder's", seated(td_by("first"), "p1b"), "concl", live=T)
case("a release by the holder's device, seated as an agent, of the withhold the first key made: no act of the holder",
     seated(release_by("first", "dev"), "p1b"), "concl", live=F)
case("the review holder's device, seated as an agent, reverses a takedown: no act of the review holder",
     seated(reconsider("p3", "dev"), "p1b"), "concl", live=F)
case("a receipt from another holder's device, seated as an agent: no receipt of that holder, the act is not kept",
     seated(receipted_by_device, "p2b", admitter="p1", others=("p3", "p4")), "force", live=F)


# the official's device in an affiliation: a member's seat there by a row that has the key's own `agent` word in its past is a machine's place
RO2 = ST.offer("ro2", "O2", "O2", "registered", "O2", "self", identity=("agent",))


def countersigned_from_a_seat(signer, word):
    def b(kind):
        a1o = ST.offer("a1o", "A", ("O2",), "member", "a1", "group", ("a1b",) + (("ro2",) if word else ()), head=("a1b",), cosigners=("O2",),
                       counted=ST.OFFICER)
        atd = act("atd", TDK, "A", ("a1o",), ("b1",), obj="a1", of="b1", cosigners=(signer,))
        return [SO, O2, a1_row(), A1B, RO2, a1o, B1, atd], "atd"
    return b


case("an affiliation's act countersigned by the official's device, which has a machine's seat there: no countersign of the official",
     countersigned_from_a_seat("O2", True), "force", live=F)
case("the same device, its seat given by a row that names no record of it: the official's countersign", countersigned_from_a_seat("O2", False),
     "force", live=T)
case("and the official countersigns under their first key beside the machine's seat", countersigned_from_a_seat("O", True), "force", live=T)


# ---- an invitation: accepting it, declining it -------------------------------------------------------------------------------
SZ = found("SZ", "z")
Z2 = add("az2", "SZ", "z2", ("z",), ("SZ",))
ZB = ST.found("gc", "p1", ("p1", "p2", "p3"), None, cosigners=("p2", "p3"), names=())


def invite(replies):
    """replies: [(kind, signer, id)]; the replies name the device's seating so that it is in their past."""
    def b(kind):
        sg = lambda s: ("z2" if s == "dev" else "z")
        rows = [SZ, Z2, ZB, ST.proposal("pr", "p1", "z", "gc", ("gc",), 100)]
        names = []
        for k_, s, i in replies:
            if k_ == "accept": rows.append(ST.answer(i, sg(s), "pr", "gc", names=("az2",) if s == "dev" and NAMED[0] else ()))
            else: rows.append(ST.decline(i, sg(s), "pr", names=("az2",) if s == "dev" and NAMED[0] else ()))
            names.append(i)
        w = ST.offer("az", "p1", "z", "member", "gc", "group", ("gc", "pr") + tuple(names) + (("az2",) if NAMED[0] else ()), head=("gc",),
                     policy="community_invite", cosigners=("p2", "p3"), asserted_at=50)
        return rows + [w], "az"
    return b
case("the invitee accepts on its first device: seated", invite([("accept", "first", "ac")]), "seated", first=T)
case("the invitee accepts on another device: seated", invite([("accept", "dev", "ac")]), "seated", first=T)
case("an accept on one device and a decline on another: both replies are held, seated nobody", invite([("accept", "dev", "ac"), ("decline", "first", "dc")]), "seated", first=F)
case("an accept and a decline from one key: the same", invite([("accept", "first", "ac"), ("decline", "first", "dc")]), "seated", first=F)


# ---- withdrawing one's own post: any live device of its author, not a removed one --------------------------------------------
def withdraw_post(kind):
    r, nm, d = world(kind)
    return r + [room(nm), post("c1", "p1"), ST.withdraw("wp", d, "c1", ("c1",))], "wp"
case("a post is withdrawn by any live device of its author", withdraw_post, "concl",
     first=T, live=T, evicted=F, two=F, agent=F, unnamed={"evicted": T})


def withdraw_post_other(kind):
    r, nm, d = world(kind)
    return r + [room(nm), post("c3", "p3"), ST.withdraw("wp", d, "c3", ("c3",))], "wp"
case("a post is not withdrawn by another person's device", withdraw_post_other, "concl",
     first=F, live=F, evicted=F, two=F, agent=F)


# ---- accept, leave and moderate in a public room, for the page's rows 2 to 7 (8b is rows 4 and 5 unnamed) ----
GZ = ST.found("gcz", "p2", ("p2", "p3", "p4"), None, cosigners=("p3", "p4"), names=())
EDGE_WANT = dict(r2=T, r3=T, r4=F, r5=F, r6=T, r7=T)
# the key's own revocation (D12, row 17a): no moment, every act of the key is void whichever way the two stand, but a seat it accepted
# before stays (R3a); a moment, the cut: an act in its past and stated before it stands, one beside it stands only where it was held first and is dated before the moment
REV_VOID = dict(rb_before=F, rb_beside=F, rb_after=F, rb_late=F, rb_mom_beside=F, rb_moment=F, rb_mom_past=T,
                rb_cut=T, rb_cut_late=F, rb_first=T, rb_first_late=F, rb_first_all=F)  # (accept: see EDGE_WANT_ACCEPT)
# an accepted seat the revocation has in its past stands (R3a), whatever moment it states; any other is read by the cut
EDGE_WANT_ACCEPT = dict(EDGE_WANT, **dict(REV_VOID, rb_after=T, rb_mom_past=T, rb_cut_late=T))
EDGE_WANT_ACT = dict(EDGE_WANT, **REV_VOID)


def accept_edge(kind):
    r, nm, d = world(kind)
    pr = ST.proposal("pr", "p2", "p1", "gcz", ("gcz",), 100)
    ac = ST.answer("ac", d, "pr", "gcz", names=nm)
    w = ST.offer("az", "p2", "p1", "member", "gcz", "group", ("gcz", "pr", "ac"), head=("gcz",),
                 policy="community_invite", cosigners=("p3", "p4"), asserted_at=50)
    return stamp(kind, r + [GZ, pr, ac, w] + after_rows(kind, "ac")), "az"
case("row 9: a device removed and added back accepts an invitation, naming its new place or only its old one", accept_edge,
     "seated_p1", r9=T, r9old=T, r9yes=T, r9yesc=T)
# (r9yes: the add back landed by a yes the act does not have in its past: the list is read from the rows held; r9yesc: the act cites
# the yes)
# a device that two persons' lists hold accepts for one of them, naming both lists or only that person's: nobody's (CC 4.4.3.30)
WORLDS.update({"two_one": ([P1B, X1B], ("a1b",), "p1b")})
case("two lists: a device on two persons' lists accepts an invitation for one of them", accept_edge, "seated_p1", two=F, two_one=F)
case("rows 2 to 8b: a person's device accepts an invitation to a public room", accept_edge, "seated_p1",
     unnamed={"r4": T, "r5": T}, **EDGE_WANT_ACCEPT)      # unnamed, nothing tells it from one made before the removal: the seat stands (R3a)


def vote_dev(kind):
    """A counted admission of z, p2 signing, p3 and the person's device cosigning: the device's voice is the third of four (R3b)."""
    r, nm, d = world(kind)
    g = ST.found("gc", "p1", ("p1", "p2", "p3", "p4"), None, cosigners=("p2", "p3", "p4"), names=tuple(nm))
    az = ST.offer("az2", "p2", "z", "member", "gc", "group", ("gc",), head=("gc",), policy="community_invite", cosigners=("p3", d, "z"))
    return r + [g, az], "az2"
# rows 4, 9 and 9a of PERSONS_AND_DEVICES.md for a vote: "A vote is read in the past of the row it is on. It counts unless that row has the eviction in its past"
# (CC 2.6.1.7). Read unnamed, the removal is beside the vote (8b) and it counts. The row that has the removal in its past and not the new place is r9past (TEXT_DIFFERS)
case("rows 4, 9, 9a: a person's device votes on a counted admission", vote_dev, "seated", r4=F, r9=T, r9old=T, unnamed={"r4": T})


def leave_edge(kind):
    r, nm, d = world(kind)
    g = ST.offer("gc", "p1", ("p1", "p2", "p3", "p4"), "member", "@", "self", cosigners=("p2", "p3", "p4"), names=tuple(nm))
    return stamp(kind, r + [g, ST.resignation("w", d, "gc", ("gc",), names=())] + after_rows(kind, "w")), "w"
case("rows 2 to 8b: a person's device resigns from a public room", leave_edge, "left_p1", **EDGE_WANT_ACT)


def leave_admitted(how, by, kept=True):
    """A member the room admitted leaves: p1's device `by` accepted the invitation, and the removal of a device has that
    acceptance in its past (`kept`) or doesn't name it: the seat stands either way (R3a). `how`: a resignation, or a withdrawal of the acceptance or of the admission."""
    def b(kind):
        r, nm, d = world(kind)
        nm = nm if NAMED[0] else ()
        pr = ST.proposal("pr", "p2", "p1", "gcz", ("gcz",), 100)
        ac = ST.answer("ac", by, "pr", "gcz", names=("a1c",))
        az = ST.offer("az", "p2", "p1", "member", "gcz", "group", ("gcz", "pr", "ac"), head=("gcz",),
                      policy="community_invite", cosigners=("p3", "p4"), asserted_at=50)
        r = [dict(x, names=tuple(x["names"]) + ("ac",)) if kept and x["id"] in ("e1a", "e1b") else x for x in r]
        if how is None: return r + [GZ, pr, ac, az], "az"
        w = {"resigns": lambda: ST.resignation("w", d, "gcz", ("az",), names=tuple(nm)),
             "withdraws its acceptance": lambda: ST.withdraw("w", d, "ac", ("ac", "az") + tuple(nm)),
             "withdraws the admission": lambda: ST.withdraw("w", d, "az", ("az",) + tuple(nm))}[how]()
        return r + [GZ, pr, ac, az, w], "w"
    return b
for _kept in (True, False):
    _k = "the removal has the acceptance in its past" if _kept else "the removal doesn't name the acceptance"
    for _by, _who in (("p1", "the first device"), ("p1b", "another device")):
        case("R3a: a removal takes no seat %s accepted, %s" % (_who, _k), leave_admitted(None, _by, _kept), "seated_p1", r2=T, r3=T, r4=T, r5=T, r6=T)
    for _how in ("resigns", "withdraws its acceptance", "withdraws the admission"):
        case("rows 2 to 6: an admitted member %s from a device, the first device accepted, %s" % (_how, _k), leave_admitted(_how, "p1", _kept),
             "seated_p1", r2=F, r3=F, r4=T, r5=T, r6=F)
    case("rows 2 to 6: an admitted member resigns from a device, another device accepted, %s" % _k, leave_admitted("resigns", "p1b", _kept),
         "seated_p1", r2=F, r3=F, r4=T, r5=T, r6=F)


def left_then_removed(how, reach):
    """The person leaves from the device that accepted, and that device is removed later: the removal has the leaving in its past
    (`past`) or names it as trusted (`trusted`). It reaches the leaving, so the person is out."""
    def b(kind):
        rows = leave_admitted(how, WORLDS[kind][2], False)("r2" if kind == "r5" else "r3")[0]
        ev = {"r4": EV, "r5": EVA}[kind]
        ev = dict(ev, names=tuple(ev["names"]) + ("w",)) if reach == "past" else dict(ev, tt=("w",))
        return rows + [ev], "w"
    return b
for _how in ("resigns", "withdraws its acceptance", "withdraws the admission"):
    for _reach in ("past", "trusted"):
        case("a person %s from a device that is removed later, the removal reaches it (%s)" % (_how, _reach), left_then_removed(_how, _reach),
             "seated_p1", r4=F, r5=F)


def duty_accepted(how):
    """p1's first device accepts a duty over a room (only it can, so far: an offer is accepted under the key it names), and a removal that doesn't name the acceptance takes none of it (R3a); nor does the removed
    device's later withdrawal of the acceptance. A live device lays it down."""
    def b(kind):
        r, nm, d = world(kind)
        g = ST.found("gd", "p2", ("p1", "p2", "p3"), {"moderate": ("p2",)}, cosigners=("p1", "p3"), names=())
        o = ST.offer("od", "p2", "p1", "moderate", "gd", "group", ("gd",), head=("gd",), policy="duty_confer", counted="duty")
        ac = ST.accept("acd", "p1", "od", ("a1c",))
        w = [ST.withdraw("w", d, "acd", ("acd", "od") + tuple(nm if NAMED[0] else ()))] if how else []
        return r + [g, o, ac] + w, "od"
    return b
case("R3a: a removal takes no duty a device accepted", duty_accepted(False), "mod_p1", r2=T, r3=T, r4=T, r5=T, r6=T)


def duty_accepted_by(dev_kind):
    """p1's live second device, or a removed one, accepts the duty offered to p1 (R1: any live device of the person)."""
    def b(kind):
        r, nm, d = world(kind)
        g = ST.found("gd", "p2", ("p1", "p2", "p3"), {"moderate": ("p2",)}, cosigners=("p1", "p3"), names=())
        o = ST.offer("od", "p2", "p1", "moderate", "gd", "group", ("gd",), head=("gd",), policy="duty_confer", counted="duty")
        ac = ST.accept("acd", d, "od", tuple(nm if NAMED[0] else ()) + (("a1c",) if kind in ("r4", "r6") else ()))
        return r + [g, o, ac], "od"
    return b
case("R1: the duty offered to the person is accepted from any live device", duty_accepted_by("dev"), "mod_p1",
     unnamed={"r4": T, "r5": T}, r2=T, r3=T, r4=F, r5=F, r6=T)   # unnamed, beside the removal: it stands (R3a, row 8b)
case("R3a: a duty is laid down by a live device, not by a removed one", duty_accepted(True), "mod_p1", r2=F, r3=F, r4=T, r5=T, r6=F)


def accept_after_answered_removal(by_answer):
    """The removed device accepts with the removal in its past; the removal met its count by a yes the acceptance has not seen
    (`by_answer`), or by signatures. Either way the acceptance takes nothing (rows 4 and 5)."""
    def b(kind):
        r, nm, d = world(kind)
        tgt = {"r4": "p1b", "r5": "p1"}[kind]
        by = {"r4": "p1", "r5": "p1b"}[kind]
        if by_answer:
            e = ST.unseat("ex", by, tgt, "self", "S1", "group", ("a1c",), head=("a1c",), policy="self_roster_evict", counted="self")
            y = [ST.R("ey", "answer", "p1c", ("ex",), obj="S1", of="ex", says="assent")]
        else:
            e = evict("ex", "S1", tgt, (by, "p1c"), ("a1c",)); y = []
        devs = [x for x in r if x["id"] not in ("e1a", "e1b")]
        pr = ST.proposal("pr", "p2", "p1", "gcz", ("gcz",), 100)
        ac = ST.answer("ac", tgt, "pr", "gcz", names=("ex",))
        w = ST.offer("az", "p2", "p1", "member", "gcz", "group", ("gcz", "pr", "ac"), head=("gcz",),
                     policy="community_invite", cosigners=("p3", "p4"), asserted_at=50)
        return devs + [e] + y + [GZ, pr, ac, w], "az"
    return b
for _ba in (False, True):
    case("rows 4 and 5: the removed device accepts with the removal in its past (%s)" % ("met by an answer it has not seen" if _ba else "met by signatures"),
         accept_after_answered_removal(_ba), "seated_p1_seat", r4=F, r5=F)


def counted_after(voices):
    """The room counts after p1's first device, which accepted, was removed: p1 is in the base, and its other device is its voice."""
    def b(kind):
        r, nm, d = world(kind)
        rows = leave_admitted(None, "p1", False)(kind)[0]
        g2 = ST.proposal("prz", "p2", "z", "gcz", ("az",), 100)
        az2 = ST.answer("acz", "z", "prz", "gcz", names=())
        w = ST.offer("azz", voices[0], "z", "member", "gcz", "group", ("az", "prz", "acz") + tuple(nm if NAMED[0] else ()), head=("az",),
                     policy="community_invite", cosigners=voices[1:], asserted_at=50)
        return rows + [g2, az2, w], "azz"
    return b
case("R3a: p1's live device votes for the seat its removed device accepted", counted_after(("p2", "p3", "p1b")), "seated_gcz_z", r3=T, r6=T)
case("R3a: the person stays in the base: two of four admit nobody", counted_after(("p2", "p3")), "seated_gcz_z", r3=F, r5=F, r6=F)


def moderate_edge(kind):
    rows, qid = td_by("dev")(kind)
    return stamp(kind, rows + after_rows(kind, "td")), qid
case("rows 2 to 8b: a person's device takes a file down in a room the person founded", moderate_edge, "force", **EDGE_WANT_ACT)


# ---- the conferrer's withdrawal of its offer, from any live device, before the conferred key accepts ---------------------------
def conferral_withdrawn(kind):
    r, nm, d = world(kind)
    g = ST.found("g", "p1", ("p1", "p2", "p3"), {"moderate": ("p1",)}, cosigners=("p2", "p3"), names=tuple(nm))
    o = ST.offer("oB", "p1", "p3", "moderate", "g", "group", ("g",), head=("g",), policy="duty_confer", counted="duty")
    w = ST.withdraw("wB", d, "oB", ("oB",))
    ac = ST.accept("acB", "p3", "oB", ("wB",))
    return r + [g, o, w, ac], "oB"
case("a conferral its conferrer's device withdrew before the acceptance gives the seat to nobody", conferral_withdrawn, "holds_moderate",
     first=F, live=F, evicted=T, two=T, agent=T)


def elector_leaves(kind):
    r, nm, d = world(kind)
    return r + [room(nm), ST.resignation("w", d, "g", ("g",), names=())], "w"
case("an elector's own end of its stay from its device is a row of the election's set", elector_leaves, "elector_left",
     first=T, live=T, evicted=F, two=F, agent=F)


# ---- R3a: a seat the first device accepted stays when it revokes itself with no moment, and the base of the room's count with it ----
def seat_kept(kind):
    rows, _ = accept_edge("first")
    return rows + [KE.revoke("rvf", "p1", None, ("a1c" if False else "ac",))], "az"
case("a seat the first device accepted stays when that device revokes itself without a moment", seat_kept, "seated_p1",
     first=T)


def vote_rows(kind, ra):
    """A counted admission of z with p1's vote, p2 signing, p3 and z cosigning; p1 revokes its own key: `past` (the revocation has the
    admission in its past), `beside` (it names only the founding record), `before` (the admission has the revocation in its past)."""
    r, nm, d = world("first")
    g = ST.found("gc", "p1", ("p1", "p2", "p3", "p4"), None, cosigners=("p2", "p3", "p4"), names=tuple(nm))
    az = ST.offer("az2", "p2", "z", "member", "gc", "group", ("gc",), head=("gc",), policy="community_invite", cosigners=("p3", "p1", "z"))
    if kind == "before":
        rv = KE.revoke("rvp", "p1", ra, ("gc",))
        return r + [g, rv, dict(az, names=az["names"] + ("rvp",))]
    rows = r + [g, az]
    if kind == "past": rows.append(KE.revoke("rvp", "p1", ra, ("az2",)))
    if kind == "beside": rows.append(KE.revoke("rvp", "p1", ra, ("gc",)))
    return rows


# the vote of a key that revoked itself, read through the key check (the key lane's own rule): it counts where the revocation has it in its
# past, whether or not the revocation states a moment (CC, 2026-12-24: a revocation with no moment voids what the key signed alone, never a
# voice before it). Votes are not acts (R3b): nothing of D12 reaches them.
VOTE_WANT = {(None, "none"): T, (None, "past"): T, (None, "beside"): F, (None, "before"): F,
             (100, "none"): T, (100, "past"): T, (100, "beside"): F, (100, "before"): F}


def vote_misses():
    hit = []
    saved, kv = KEYVIEW[0], None
    KEYVIEW[0] = True
    try:
        for (ra, kind), exp in VOTE_WANT.items():
            rows = vote_rows(kind, ra)
            with through_keys(rows):
                got = "z" in members(rows, "gc")
            if got != exp: hit.append("a vote of a key that revoked itself [moment %s, %s]: got %s, expected %s" % (ra, kind, got, exp))
    finally:
        KEYVIEW[0] = saved
    return hit


# ---- R3a: the room's founding record signed by the first device, which then revokes its own key with no moment ----
def founding_rows(kind):
    """The revocation has the founding record in its past (`after`), or only an older row (`beside`); a counted admission of z, by the other three,
    follows the founding record: the base of its count is the four founders either way."""
    r, nm, d = world("first")
    g = ST.found("gc", "p1", ("p1", "p2", "p3", "p4"), None, cosigners=("p2", "p3", "p4"), names=tuple(nm))
    az = ST.offer("az2", "p2", "z", "member", "gc", "group", ("gc",), head=("gc",), policy="community_invite", cosigners=("p3", "p4", "z"))
    return r + [g, az, KE.revoke("rvg", "p1", None, ("gc",) if kind == "after" else ("S1",))]


# through the key check: after, the room, the person's seat and the admission stand; beside, the founding record's signature is void, so
# the person has no seat from it, and the room and its admission stand on the other three. Without the key check nothing is read.
FOUNDING_WANT = {(True, "after"): ("p1", "p2", "p3", "p4", "z"), (True, "beside"): ("p2", "p3", "p4", "z"),
                 (False, "after"): ("p1", "p2", "p3", "p4", "z"), (False, "beside"): ("p1", "p2", "p3", "p4", "z")}


def list_row_misses():
    """Which answers and landings a key's own revocation spares: those of a change of a device list, never those of a room's window."""
    hit = []
    e = KE.revoke("rvq", "p1", None, ())
    for window, want in (("self_roster_add", True), ("self_roster_evict", True), ("moderation_overturn", None), ("community_invite", None)):
        op = WN.opener("opq", "p2", window, "S", ("S",))
        an = WN.answer("anq", "p1", "opq", "object")
        got = ST.revoked_row_stands(e, an, lambda a, b: False, {"opq": op, "anq": an})
        if got != want: hit.append("an answer to a %s window, its key revoked: spared %s, expected %s" % (window, got, want))
    return hit


def founding_misses():
    hit = []
    saved = KEYVIEW[0]
    try:
        for (kv, kind), exp in FOUNDING_WANT.items():
            KEYVIEW[0] = kv
            rows = founding_rows(kind)
            with through_keys(rows):
                got = members(rows, "gc")
            if got != exp: hit.append("a founding record whose first device revoked itself [%s, key check %s]: got %s, expected %s" % (kind, kv, got, exp))
    finally:
        KEYVIEW[0] = saved
    return hit


# ---- what a removal reaches: measured from its REQUEST, with the rows it names as trusted (R3, row 8a) ---------------------------
RG = found("S", "g1")
RD1 = add("d1", "S", "k1", ("g1",), ("S",))
RD2 = add("d2", "S", "k2", ("g1", "k1"), ("d1",))
REACH_RULE = lambda r, P, past: WN.rule(r, P, past)


def reach_rows(seen_by):
    """g1 withdraws its own post `po` while the one-day removal of g1 is asked (k1 asks, k2 approves, a majority of the three
    lands it): `seen_by` says who has the withdrawal in its past: nobody; the landing only; the request; or the request names it
    as trusted."""
    po = ST.R("po", "post", "g1", ("d2",), room="g")
    wp = ST.withdraw("wp", "g1", "po", ("po", "d2"))
    op = WN.opener("op", "k1", "self_roster_evict", "S", ("d2",), target="g1")
    if seen_by == "request": op = dict(op, names=tuple(op["names"]) + ("wp",))
    if seen_by == "trust": op = dict(op, tt=("wp",))
    a1 = WN.answer("a1", "k2", "op", "approve", ("op",))
    r = WN.receipt("r", "k1", "op", 0)
    L = WN.landing("L", "k1", "op", "r", "landed", WN.secs("self_roster_evict"), ("a1",) + (("wp",) if seen_by == "landing" else ()))
    return [RG, RD1, RD2, op, a1, r, L, po, wp]


def reach_withdraws(seen_by):
    def b(kind): return reach_rows(seen_by), "wp"
    return b


def reach_person(seen_by):
    def b(kind): return reach_rows(seen_by), "wp"
    return b
for _seen, _want, _txt in (("beside", F, "the withdrawal beside the request, the landing has not seen it"),
                           ("landing", F, "the withdrawal beside the request, and the LANDING has seen it"),
                           ("request", T, "the request has seen the withdrawal"),
                           ("trust", T, "the request names the withdrawal as trusted")):
    case("a removed key's withdrawal of its own post, " + _txt, reach_withdraws(_seen), "reader_concl", first=_want)


# ---- leaving a room ----------------------------------------------------------------------------------------------------------
def leave(how):
    def b(kind):
        r, nm, d = world(kind)
        g = ST.offer("gc", "p1", ("p1", "p2", "p3", "p4"), "member", "@", "self", cosigners=("p2", "p3", "p4"), names=tuple(nm))
        if how == "resign":
            w = ST.resignation("w", d, "gc", ("gc",), names=())
        else:
            w = ST.withdraw("w", d, "gc", ("gc",))
        return r + [g, w], "w"
    return b
case("a person resigns from a device", leave("resign"), "concl", first=T, live=T, evicted=F, two=F, agent=F)
case("a person withdraws its own seat from a device", leave("withdraw"), "concl", first=T, live=T, evicted=F, two=F, agent=F)


def leave_members(how):
    b = leave(how)
    def c(kind):
        rows, _ = b(kind)
        return rows, "members"
    return c
case("after the resignation of a device, the person is not a member", leave_members("resign"), "members",
     first=("p2", "p3", "p4"), live=("p2", "p3", "p4"), evicted=("p1", "p2", "p3", "p4"), two=("p1", "p2", "p3", "p4"),
     agent=("p1", "p2", "p3", "p4"))


# ---- whose withdrawal it is (R6; CC 2.4.1.1 rule 1; CC 2.6.1.7): [the seat rule concludes it, it is its author's over the rows held] ----
BA = ROSTERS + [P1B, P1C, room(("a1c",))]                       # p1 with the devices p1b and p1c
BA_OLD = post("c7", "p1b")                                      # a post the device signed while it was p1's
BA_NEW = CK.row("c8", "post", "p1b", ("g", "e1b"), room="g")    # a post it signed after its removal
BA_SEEN = dict(EV, names=tuple(EV["names"]) + ("wp",))          # the removal's request has the withdrawal in its past
BA_TWO = ROSTERS + [P1B, X1B, room(("a1b", "x1b"))]             # p1b on p1's list and on p2's


def by_author(rows, kept=None):
    """`kept`: what a holder kept of the target's past, (signer, instant, the ids of the key-end rows it held), where the rows
    present the target without that past; None: read from the rows (seat.key_ends_before over the target's past as held)."""
    def b(kind): return rows, "wp"
    b.kept = kept
    return b
for _name, _rows, _want in (
    ("a row signed on a person's second device is taken back from the first", ROSTERS + [P1B, room(("a1b",)), post("c6", "p1b"),
                                                                              ST.withdraw("wp", "p1", "c6", ("c6",))], [T, T]),
    ("and from a third device", BA + [BA_OLD, ST.withdraw("wp", "p1c", "c7", ("c7",))], [T, T]),
    ("another person takes back nothing of it", BA + [BA_OLD, ST.withdraw("wp", "p3", "c7", ("c7",))], [F, F]),
    ("a removed key takes back nothing it signed before, the removal in the withdrawal's past",
     BA + [BA_OLD, EV, ST.withdraw("wp", "p1b", "c7", ("c7", "e1b"))], [F, F]),
    ("nor with the withdrawal beside the removal: the rule concludes it, the reader that holds the removal reads no author",
     BA + [BA_OLD, EV, ST.withdraw("wp", "p1b", "c7", ("c7",))], [T, F]),
    ("a withdrawal the removal's request has in its past stands", BA + [BA_OLD, ST.withdraw("wp", "p1b", "c7", ("c7",)), BA_SEEN],
     [T, T]),
    ("a removed key takes back nothing it signed after its removal", BA + [EV, BA_NEW, ST.withdraw("wp", "p1b", "c8", ("c8",))],
     [T, F]),
    ("a live device takes back the row its person's removed device signed", BA + [BA_OLD, EV,
                                                                            ST.withdraw("wp", "p1c", "c7", ("c7", "e1b"))], [T, T]),
    ("a key two lists hold takes back a row it signed itself", BA_TWO + [post("c5", "p1b"), ST.withdraw("wp", "p1b", "c5", ("c5",))],
     [T, T]),
    ("a key two lists hold takes back nothing another device of either person signed",
     BA_TWO + [post("c1", "p1"), ST.withdraw("wp", "p1b", "c1", ("c1",))], [F, F]),
    ("and neither person's device takes back what that key signed", BA_TWO + [post("c5", "p1b"),
                                                                           ST.withdraw("wp", "p1", "c5", ("c5",))], [F, F])):
    case("whose withdrawal: " + _name, by_author(_rows), "by_author", first=_want + _want[1:])
# a target whose own past the holder dropped (0.7.15): the form that reads what it kept (seat.withdrawal_by_author `kept`). The
# third answer is that form's; above it is always the second, the kept ids being the target's own past's
BA_BARE = CK.row("c8", "post", "p1b", ("g",), room="g")         # c8 as a holder that dropped its past presents it: the removal not named
for _name, _rows, _kept, _want in (
    ("the person's live device takes back nothing its removed device signed after the removal",
     BA + [EV, BA_NEW, ST.withdraw("wp", "p1c", "c8", ("c8",))], None, [F, F, F]),
    ("the same post presented without its past reads as a row beside the removal; with the removal's id kept, as it was",
     BA + [EV, BA_BARE, ST.withdraw("wp", "p1c", "c8", ("c8", "e1b"))], ("p1b", None, ("e1b",)), [T, T, F]),
    ("and with nothing kept it reads as beside the removal still: a holder that kept nothing waits and does not ask",
     BA + [EV, BA_BARE, ST.withdraw("wp", "p1c", "c8", ("c8", "e1b"))], ("p1b", None, ()), [T, T, T])):
    case("whose withdrawal: " + _name, by_author(_rows, _kept), "by_author", first=_want)


# The cases where the text and the model answer differently. Each is pinned at the model's answer (so a change of the model shows) and the text's
# answer stands beside it. Reported, not adjusted. (kind, builder, query, model answer, text answer, the sentence)
S_REACH = ("CC 2.6.1.7: \"A statement signed as the identity keeps its authority where every other held, concluded eviction of its key reaches it, or is followed by "
           "a place on the roster that the statement has in its past.\"")
S_ACCEPT = ("CC 2.6.1.7: \"An acceptance that has the eviction in its own past takes no seat and no duty, unless it has a later place of that key on the roster "
            "in its past too.\"")
S_VOTE = ("CC 2.6.1.7: \"A vote is read in the past of the row it is on. It counts unless that row has the eviction in its past\"; a place it does not have in its "
          "past gives a lost voice back only \"where it undoes a removal one key landed alone, or where a row the removal trusts arrives\"")
TEXT_DIFFERS = [
    ("row 9a: a device removed and added back resigns, the act naming neither the removal's place nor the new one", leave_edge, "left_p1", "r9old", T, F, S_REACH),
    ("row 9a: the same, the act having the removal in its past", leave_edge, "left_p1", "r9past", T, F, S_REACH),
    ("row 9a: the same, taking a file down in a room the person founded", moderate_edge, "force", "r9old", T, F, S_REACH),
    ("row 9a: the same, the act having the removal in its past", moderate_edge, "force", "r9past", T, F, S_REACH),
    ("row 9a: the acceptance of an invitation has the removal in its past and not the new place", accept_edge, "seated_p1", "r9past", T, F, S_ACCEPT),
    ("row 9a: a vote has the removal in its past and not the new place", vote_dev, "seated", "r9past", T, F, S_VOTE),
]


def differs_problems():
    bad = []
    for name, build, query, kind, model_want, text_want, why in TEXT_DIFFERS:
        for kv in (True, False):
            saved, KEYVIEW[0] = KEYVIEW[0], kv
            try:
                got = run(build, kind, query)
            finally:
                KEYVIEW[0] = saved
            if got != model_want:
                bad.append("(text differs) %s [%s%s]: model now %s, pinned %s; the text says %s" % (name, kind, "" if kv else ", no key check", got, model_want, text_want))
    return bad


PLANTS = ("target_by_key", "own_key_refused", "removed_key_takes_back", "same_key_always", "two_lists_own_refused", "target_by_authority",
          "kept_ends_unread", "bound_alone", "held_first_any_date", "held_first_unread", "held_first_revoke_all",
          "offer_accept_by_key", "removal_takes_seat", "acceptance_ended_by_any", "founding_key_view_unread", "lone_conferral_kept", "key_row_any_window", "key_row_class_unread", "revoked_list_by_reach", "election_held_unread", "revoked_after_unread", "revoked_seat_unspared", "end_reach_at_landing", "trusted_through_ignored", "offer_withdrawn_by_key", "countersign_seat_held", "countersign_held_unread", "links_take", "reconsider_reader_unread", "links_unread", "act_link_in_past_only", "act_end_unreached_unread", "lone_act_by_key", "lone_removal_by_key", "reconsider_target_by_key", "recuse_signer_unread", "review_by_key", "release_by_key",
          "reply_by_key", "stay_by_key", "resign_by_key", "remover_by_key", "receipt_by_key", "countersign_by_key", "second_bite_by_key",
          "node_speaks", "person_evict_unread", "persons_unread")


def run(build, kind, query, order=None):
    rows, qid = build(kind)
    if order is not None:
        rows = [rows[0]] + order(rows[1:])
    with through_keys(rows):
        return run_rows(rows, qid, query, getattr(build, "kept", None))


def kept_of(S, qid, kept=None):
    """What the kept form is given for withdrawal `qid`: `kept` as stated, else the target's signer, its instant and the key-end
    rows of its own past as held (seat.key_ends_before). None where the target is not held and nothing is stated."""
    if kept is not None: return kept[0], kept[1], tuple(sorted(kept[2]))
    t = S.by.get((S.by.get(qid) or {}).get("target"))
    return None if t is None else (t["signer"], t.get("at"), tuple(sorted(ST.key_ends_before(S, t["id"]))))


def run_rows(rows, qid, query, kept=None):
    if query == "members": return members(rows, "gc")
    if query == "seated": return "z" in members(rows, "gc")
    if query == "by_author":          # [the seat rule concludes the withdrawal, it is its author's over the rows held, and by what was kept]
        S = ST.concluded_linked(CK.kept(list(rows)), RULE)
        k = kept_of(S, qid, kept)
        return [bool(S.C.get(qid)), bool(ST.withdrawal_by_author(S, qid)),
                bool(k is not None and ST.withdrawal_by_author(S, qid, kept=k))]
    if query == "reader_concl":       # the withdrawal of a post stands only where its signer speaks for someone at it, read at the reader
        S = ST.concluded_linked(CK.kept(list(rows)), REACH_RULE)
        w = S.by["wp"]
        return bool(S.C.get("wp")) and bool(ST.person_set(ST.rows_for_act(S, "wp"), w["signer"], lambda a, b: a in S.anc.get(b, ()), "wp"))
    if query == "elector_left":       # an elector's own end of its stay is a row of the election's set, from any live device
        S = ST.concluded_linked(CK.kept(list(rows)), RULE)
        by = {x["id"]: x for x in S.Cs}
        q = by.get("w")
        return bool(q) and bool(ST.election_row(q, ("x",), frozenset({"p1", "p2", "p3", "p4"}), by, S.Cs,
                                                lambda a, b: a in S.anc.get(b, ()), "g"))
    if query == "holds_moderate":
        S = ST.concluded_linked(CK.kept(list(rows)), RULE)
        return "p3" in ST.Seats(S).holders("moderate", "g")
    if query == "seated_p1": return "p1" in members(rows, "gcz")
    if query == "seated_p1_seat":       # concluded by the seat rule alone, as the crate's harness does: an answer to a counted removal concludes
        S = ST.concluded_linked(CK.kept(list(rows)), lambda r, P, past: ST.seat_rule(r, P, past))
        return "p1" in ST.Seats(S).holders("member", "gcz")
    if query == "mod_p1": return "p1" in ST.Seats(ST.concluded_linked(CK.kept(list(rows)), RULE)).holders("moderate", "gd")
    if query == "seated_gcz_z": return "z" in members(rows, "gcz")
    if query == "left_p1": return "p1" not in members(rows, "gc")
    return concl(rows, qid) if query == "concl" else force(rows, qid)


def orders(tail):
    if len(tail) <= 4:
        return [list(p) for p in itertools.permutations(tail)]
    rnd = random.Random(len(tail))
    out = [tail[::-1]]
    for _ in range(6):
        p = list(tail); rnd.shuffle(p); out.append(p)
    return out


def misses(plant=None, every_order=False):
    """Every case, with the acts naming the rows that seat the devices, and again with them naming nothing (the link is
    read from everything held, R3). Unnamed, a device removed beside the act is read by the reader (in force, members): a
    conclusion rule is handed no end (concluded_linked): the act is concluded and has no authority (R2, R3), the two answers
    pinned apart. Every case is read twice: with the rows through the key check (KEYVIEW, as the crate's own spec does) and without."""
    hit = []
    saved, savedkv = set(ST.MUT), KEYVIEW[0]
    if plant: ST.MUT.add(plant)
    try:
        for kv in (True, False):
            KEYVIEW[0] = kv
            for named in (True, False):
                NAMED[0] = named
                for name, build, query, want, unn in CASES:
                    for kind, exp in want.items():
                        if not named and kind in unn: exp = unn[kind]
                        elif not named and kind == "evicted" and query == "concl" and want.get("live") is T:
                            exp = T      # concluded stays concluded; the reader gives it no authority (in force, members: the cases below)
                        rows, _ = build(kind)
                        for o in ([None] + (orders(rows[1:]) if every_order and not kv else [])):
                            got = run(build, kind, query, (lambda t, o=o: o) if o is not None else None)
                            if got != exp:
                                hit.append("%s [%s%s%s]: got %s, expected %s" % (name, kind, "" if named else ", unnamed", "" if kv else ", no key check", got, exp))
                                break
                        if hit and plant: return hit
        hit += vote_misses() + founding_misses() + list_row_misses()
    finally:
        NAMED[0] = True; KEYVIEW[0] = savedkv
        ST.MUT.clear(); ST.MUT |= saved
    return hit


def fixture(with_refs):
    """The cases the crate answers with public calls, over the rows with no key view (a revocation against an
    act, the rb_ worlds, is read without one; the rest by the key view's cases): whether a row concluded (`concl`), is in force (`force`), and who is a member (`seated`, `seated_p1`, `left_p1`)."""
    out = []
    try:
        for named in (True, False):
            NAMED[0] = named
            for name, build, query, want, _ in CASES:
                if query not in ("concl", "force", "by_author", "seated", "seated_p1", "seated_p1_seat", "seated_gcz_z", "mod_p1", "left_p1"): continue
                for kind in want:
                    rows, qid = build(kind)
                    # (a key's own revocation against the ACT is read with no key view, seat.revoked_after_act: those worlds go too)
                    if any(r["kind"] in ("revoke", "rec") for r in rows) and not kind.startswith("rb_"): continue
                    KEYVIEW[0] = False
                    refs = {}
                    rs = with_refs(rows, refs)
                    e = {"name": "%s [%s%s]" % (name, kind, "" if named else ", unnamed"), "rows": rs, "refs": refs,
                         "query": query, "row": qid, "want": run(build, kind, query)}
                    if query == "by_author":      # what the kept form is given: the target's signer, its instant, the ids kept
                        with through_keys(rows):
                            k = kept_of(ST.concluded_linked(CK.kept(list(rows)), RULE), qid, getattr(build, "kept", None))
                        e["kept"] = None if k is None else {"signer": k[0], "at": k[1], "ends": list(k[2]),
                                                            "stated": getattr(build, "kept", None) is not None}
                    out.append(e)
    finally:
        NAMED[0] = True; KEYVIEW[0] = True
    return {"cases": out}


def main():
    problems = misses(every_order=True) + differs_problems()
    caught = 0
    for p in PLANTS:
        h = misses(p)
        caught += bool(h)
        print("  plant %-26s %s" % (p, "caught: %s" % h[0][:130] if h else "NOT CAUGHT"))
        if not h: problems.append("plant %s not caught" % p)
    for p in problems: print(p)
    print("RESULT: %s: %d cases, %d where the text and the model differ (pinned), %d of %d planted breaks caught" % (
        "ok" if not problems else "%d problems" % len(problems), len(CASES), len(TEXT_DIFFERS), caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
