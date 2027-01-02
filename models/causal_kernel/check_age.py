#!/usr/bin/env python3
"""check_age.py: the age band and what reads it (AGE_BANDS.md), the cases of age.py.

Each case is a set of rows and a list of answers asked of the state those rows make. A case is read in many arrival orders (every order where the
rows are five or fewer, else an even sample of the orders): the answer must be the same in each. Then every planted break of age.MUT is switched
on, one at a time; each must make some case fail. One that nothing catches is a finding and is printed as such.

The seventeen questions of the first page are answered (the Constitution session's answer of 2027-01-01 on CIRISConstitution#338, and the
steward's decision for 1 and 3 (b), (c)); a case that carries `asked` is one of the three points that stay open (AGE_BANDS.md section 6).

Two source checks stand beside the cases: no function reads an age entry of a person other than the one whose node asks it (read from age.py by
its syntax tree), and no count, lock or window of the model reads an age entry at all.

    python3 -I check_age.py      prints RESULT: ok: N cases, K of K planted breaks caught ; exit 1 otherwise
"""
import ast
import itertools
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import age as A  # noqa: E402
import public_rooms as PR  # noqa: E402
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)

T, F = True, False
N = A.NONE
AS = frozenset({"W1", "W2", "W3", "GOV"})          # the keys that hold `assure:age` (a fact the host passes)


# ---- rows --------------------------------------------------------------------------------------------
def reg(k, ident=("user",)): return ST.offer("reg" + k, k, k, "registered", k, "self", identity=ident)
def found(i, k): return ST.offer(i, k, (k,), "self", "@", "self")
def add(i, roster, k, signer, heads):
    return ST.offer(i, signer, k, "self", roster, "group", tuple(heads), head=tuple(heads), policy="self_roster_add", counted="self", cosigners=(k,))
def bind(i, owner, node, names=(), **st):
    """A guardian's binding: the kernel's owner-binding over the ward's key, carrying the statements of `A.statements` (ward, adult, yes, supersedes)."""
    return ST.offer(i, node, owner, "owner", node, "self", ("reg" + node,) + tuple(names), cosigners=(owner,), **A.statements(**st))
def stepdown(i, owner, node, b): return ST.unseat(i, owner, owner, "owner", node, "seat", (b,), under=b)
def ag(i, w, subj, lvl, band, at, **kw): return A.age(i, w, subj, lvl, band, at, **kw)
def me(i, subj, band, at, signer=None, **kw): return A.age(i, signer or subj, subj, "self", band, at, **kw)
def prov(i, subj, band, at, w="W1", **kw): return A.age(i, w, subj, "provider", band, at, **kw)
def gov(i, subj, band, at, w="GOV", **kw): return A.age(i, w, subj, "government", band, at, **kw)


class Ask:
    """One question asked of the state a case's rows make: the model's function by name, its arguments, and the call. `fn`, `args` and `kw` are what the crate's test replays."""
    def __init__(self, fn, args, kw): self.fn, self.args, self.kw = fn, list(args), dict(kw)
    def __call__(self, S): return CALLS[self.fn](S, *self.args, **self.kw)


PUBLIC = {"id": "r1", "kind": "community", "membership": "public", "cohort_subkind": "public"}   # a room that states `cohort_subkind: public`
CALLS = {
    "band_of": lambda S, own, t=A.FOREVER, extra=(): A.band_of(S, own, AS | frozenset(extra), t=t),
    "reading_of": lambda S, own: A.reading(A.band_of(S, own, AS)),
    "placed_minor": lambda S, own: A.placed_minor(S, own, AS),
    "assured_level": lambda S, own: A.assured_level(S, own, AS),
    "owner_qualifies": lambda S, o: A.owner_qualifies(S, o),
    "owner_qualifies_own": lambda S, o, scope="self": A.owner_qualifies_own(S, o, AS, scope),
    "announce_ok": lambda S, carried: A.announce_ok(S, carried, AS),
    "must_withdraw": lambda S, carried, standing: A.must_withdraw(S, carried, standing, AS),
    "guardian_admitted": lambda S, ward, g: A.guardian_admitted(S, ward, g),
    "guardian_states_adult": lambda S, own, hi=False: A.guardian_states_adult(S, own, AS, hi),
    "guardians_of": lambda S, ward, band=A.OWN: A.guardians_of(S, ward, AS, band=band),
    "guardianship_counts": lambda S, ward: A.guardianship_counts(S, ward, AS),
    "guardian_required": lambda S, own: A.guardian_required(S, own, AS),
    "may_operate": lambda S, own: A.may_operate(S, own, AS),
    "contested": lambda S, ward: A.contested(S, ward, AS),
    "power_admitted": lambda S, ward, g: A.power_admitted(S, ward, g, AS),
    "cosigned": lambda S, act, ward, widening=False: A.cosigned(S, act, ward, AS, widening),
    "protective_ok": lambda S, ward, signer: A.protective_ok(S, ward, signer, AS),
    "public_seat_ok": lambda S, own: A.public_seat_ok(S, own, AS),
    "public_seat": lambda S, own: (lambda a: a[1] if len(a) > 1 else a[0])(PR.public_seat(PUBLIC, (), S, own, AS)),
    "public_speech_ok": lambda S, minor, signer: A.public_speech_ok(S, minor, signer, AS),
    "served_row_ok": lambda S, row, minor: A.served_row_ok(row, minor),
    "gate_open": lambda S, reader, cc, required="provider": A.gate_open(S, reader, cc, required, AS),
    "bars_duty_seat": lambda S, own: A.bars_duty_seat(S, own, AS),
    "acceptance_takes_seat": lambda S, row, how: A.acceptance_takes_seat(row, how),
    "duty_seat_counts": lambda S, key, duty, room: A.duty_seat_counts(S, key, duty, room, AS),
}


def ask(fn, *args, **kw): return Ask(fn, args, kw)
def band(p, **kw): return ask("band_of", p, **kw)
def placed(p): return ask("placed_minor", p)
def oq(o, scope="self"): return ask("owner_qualifies_own", o, scope=scope)
def ann(carried): return ask("announce_ok", list(carried))
def guards(w, **kw): return ask("guardians_of", w, **kw)
def cos(act, w, widening=False): return ask("cosigned", act, w, widening=widening)
def gate(p, cc, req="provider"): return ask("gate_open", p, cc, required=req)
def bars(p): return ask("bars_duty_seat", p)
def gsa(p, hi=False): return ask("guardian_states_adult", p, hi=hi)


CASES = []


def case(name, rows, *asks, asked=False):
    CASES.append((name, list(rows), list(asks), asked))


# ---- 1. the band of a person, read on the person's own node (CC 3.4.11, CC 3.4.13 Q1) -------------------------------------
case("no row: no band, and not placed in a minor band; read for a gate as the youngest", [reg("T")],
     (band("T"), N), (placed("T"), F), (ask("reading_of", "T"), "under_13"))
case("the person's own declaration of adult, alone, reads adult at the self level (the ruling of 2026-12-11)", [me("s1", "T", "adult", 1)],
     (band("T"), "adult"), (placed("T"), F), (ask("assured_level", "T"), "self"))
case("the person's own declaration of 13_15, alone, is the band", [me("s1", "T", "13_15", 1)], (band("T"), "13_15"), (placed("T"), T))
case("answer 3 (b): one signer's newer row stands over its older: 13_15 at 1, then the person's own adult at 3: adult",
     [me("s1", "T", "13_15", 1), me("s2", "T", "adult", 3)], (band("T"), "adult"), (placed("T"), F))
case("the older row stands only until a newer one: the newer one is 13_15 and the older adult",
     [me("s1", "T", "adult", 1), me("s2", "T", "13_15", 3)], (band("T"), "13_15"))
case("answer 4: one signer, one instant, two rows: the younger band stands, also between two entries of one signer (16_17 at r12, adult at r13)",
     [prov("r12", "T", "16_17", 4), prov("r13", "T", "adult", 4)], (band("T"), "16_17"))
case("the same two rows with the ids the other way: 16_17 stands (the id does not decide)",
     [prov("r12", "T", "adult", 4), prov("r13", "T", "16_17", 4)], (band("T"), "16_17"))
case("two providers, one instant: the younger band stands",
     [prov("p1", "T", "under_13", 1, "W1"), prov("p2", "T", "adult", 1, "W2")], (band("T"), "under_13"))
case("two providers, one instant, three rows in a tie: the younger still stands",
     [prov("p1", "T", "16_17", 1, "W1"), prov("p2", "T", "adult", 1, "W2"), prov("p3", "T", "13_15", 1, "W3")], (band("T"), "13_15"))
case("answer 9: two providers, a 13_15 at 15 then an adult at 19: at one level the later entry decides",
     [prov("p1", "T", "13_15", 15, "W1"), prov("p2", "T", "adult", 19, "W2")], (band("T"), "adult"))
case("the same, the adult first: the later 13_15 stands (the later row stands either way)",
     [prov("p1", "T", "adult", 15, "W1"), prov("p2", "T", "13_15", 19, "W2")], (band("T"), "13_15"))
case("answer 9: a government row outranks a provider row whatever the dates: adult at 4, a provider's 13_15 at 15",
     [gov("g1", "T", "adult", 4), prov("p1", "T", "13_15", 15)], (band("T"), "adult"))
case("a government 16_17 outranks a later provider adult",
     [gov("g1", "T", "16_17", 5), prov("p1", "T", "adult", 9)], (band("T"), "16_17"))
case("the self rung does not outrank the witness rung: a self adult at 9 over a provider 13_15 at 1",
     [me("s1", "T", "adult", 9), prov("p1", "T", "13_15", 1)], (band("T"), "13_15"))
case("a younger self declaration lowers a provider's adult, whatever the dates: 13_15 at 1, adult at 15",
     [me("s1", "T", "13_15", 1), prov("p1", "T", "adult", 15)], (band("T"), "13_15"), (placed("T"), T))
case("an older self band does not lower a younger witness band: self 16_17, provider 13_15",
     [me("s1", "T", "16_17", 1), prov("p1", "T", "13_15", 2)], (band("T"), "13_15"))
case("a self band younger than the witness lowers it: self 13_15, provider 16_17",
     [me("s1", "T", "13_15", 1), prov("p1", "T", "16_17", 2)], (band("T"), "13_15"))
case("answer 3 (a): an own lower declaration made after an assured adult entry stands: provider adult at 1, own 16_17 at 9",
     [prov("p1", "T", "adult", 1), me("s1", "T", "16_17", 9)], (band("T"), "16_17"))
case("a witness row alone that is adult: adult, at a verified level", [prov("p1", "T", "adult", 1)], (band("T"), "adult"), (placed("T"), F),
     (ask("assured_level", "T"), "provider"))
case("a retraction takes the row out: the provider's adult retracted by its author: no band",
     [prov("p1", "T", "adult", 1), A.retract("x1", "W1", "p1", 2)], (band("T"), N))
case("answer 5: a withdrawal by the subject takes an assessor's adult entry out",
     [prov("p1", "T", "adult", 1), A.retract("x1", "T", "p1", 2)], (band("T"), N))
case("answer 5: a withdrawal by the subject of an assessor's minor entry leaves it lowering: nothing the subject signs raises the reading",
     [prov("p1", "T", "13_15", 1), A.retract("x1", "T", "p1", 2)], (band("T"), "13_15"), (placed("T"), T))
case("answer 5: the author's own withdrawal of its minor entry restores: no band",
     [prov("p1", "T", "13_15", 1), A.retract("x1", "W1", "p1", 2)], (band("T"), N), (placed("T"), F))
case("answer 5: the subject's withdrawal of a provider's minor entry leaves an older adult entry of another provider under it",
     [prov("p1", "T", "adult", 1, "W2"), prov("p2", "T", "13_15", 5, "W1"), A.retract("x1", "T", "p2", 6)], (band("T"), "13_15"))
case("a retraction by a stranger counts for nothing",
     [prov("p1", "T", "adult", 1), A.retract("x1", "Z", "p1", 2)], (band("T"), "adult"))
case("answer 3 (c): the person retracts their own declaration of minor: a provider's adult then reads",
     [me("s1", "T", "13_15", 1), prov("p1", "T", "adult", 15), A.retract("x1", "T", "s1", 16)], (band("T"), "adult"), (placed("T"), F))
case("answer 3 (c): the person retracts their own declaration of minor and there is no assured row: no band, not placed in a minor band",
     [me("s1", "T", "13_15", 1), A.retract("x1", "T", "s1", 2)], (band("T"), N), (placed("T"), F))
case("an older row is not lifted by a later retraction of a newer one of another signer: W1 adult at 1, W2 under_13 at 2 retracted",
     [prov("p1", "T", "adult", 1, "W1"), prov("p2", "T", "under_13", 2, "W2"), A.retract("x1", "W2", "p2", 3)], (band("T"), "adult"))
case("answer 17: a recant by the author is read as its withdrawal: the provider's minor entry no longer stands",
     [prov("p1", "T", "13_15", 1), A.recant("x1", "W1", "p1", 2)], (band("T"), N), (placed("T"), F))
case("answer 17: a recant of an own declaration of minor by the person: it no longer stands",
     [me("s1", "T", "16_17", 1), A.recant("x1", "T", "s1", 2)], (band("T"), N))
case("answer 17: only the author recants: the subject's recant of an assessor's minor entry counts for nothing",
     [prov("p1", "T", "13_15", 1), A.recant("x1", "T", "p1", 2)], (band("T"), "13_15"))
case("answer 17: a stranger's recant counts for nothing", [prov("p1", "T", "adult", 1), A.recant("x1", "Z", "p1", 2)], (band("T"), "adult"))
case("answer 7: no expiry: a row that states an end in the past still stands", [prov("p1", "T", "adult", 1, expires=2)], (band("T"), "adult"))
case("answer 7: a minor that states an end: it stands",
     [prov("p1", "T", "16_17", 1, expires=2)], (band("T"), "16_17"))
case("an assured row signed by the subject itself concludes nothing (a subject cannot self-mint adult)",
     [ag("p1", "T", "T", "provider", "adult", 1)], (band("T"), N))
case("an assessor who is also the subject cannot assure their own band (a key that holds `assure:age` for others)",
     [ag("p1", "T", "T", "provider", "adult", 1)], (ask("band_of", "T", extra=sorted({"T"})), N))
case("the subject's own second device, though it holds `assure:age` for others, cannot assure the person's band",
     [found("S1", "T"), add("a1b", "S1", "T2", "T", ("S1",)), ag("p1", "T2", "T", "provider", "adult", 1)], (ask("band_of", "T", extra=sorted({"T2"})), N))
case("an assured row signed by a key that holds no `assure:age` concludes nothing", [prov("p1", "T", "adult", 1, "Z")], (band("T"), N))
case("a self row signed by another person's key is no declaration of T", [me("s1", "T", "13_15", 1, signer="Z")], (band("T"), N))
case("an assured row signed by the subject's own second device is the subject's own: nothing",
     [found("S1", "T"), add("a1b", "S1", "T2", "T", ("S1",)), ag("p1", "T2", "T", "provider", "adult", 1)], (band("T"), N))
case("a declaration signed by the person's second device is the person's (the band is the identity's, not a device's)",
     [found("S1", "T"), add("a1b", "S1", "T2", "T", ("S1",)), me("s1", "T", "13_15", 1, signer="T2")], (band("T"), "13_15"))
case("answer 8 (b): two devices declare: one signer, the person: 13_15 at 1 by T, adult at 3 by T2: the later stands",
     [found("S1", "T"), add("a1b", "S1", "T2", "T", ("S1",)), me("s1", "T", "13_15", 1), me("s2", "T", "adult", 3, signer="T2")],
     (band("T"), "adult"))
case("answer 8 (b): the same at one instant, the younger band of the person's two devices stands",
     [found("S1", "T"), add("a1b", "S1", "T2", "T", ("S1",)), me("s1", "T", "13_15", 3), me("s2", "T", "adult", 3, signer="T2")],
     (band("T"), "13_15"))
case("answer 8 (a): the coarse token `minor` is read as under_13", [me("s1", "T", "minor", 1)], (band("T"), "under_13"), (placed("T"), T))
case("answer 8 (a): a provider's `minor` token over a provider's earlier adult of another signer: the later stands, as under_13",
     [prov("p1", "T", "adult", 1, "W1"), prov("p2", "T", "minor", 2, "W2")], (band("T"), "under_13"))
case("answer 8 (a): a provider's `minor` beside another's 16_17 at one instant: the youngest, under_13",
     [prov("p1", "T", "minor", 3, "W1"), prov("p2", "T", "16_17", 3, "W2")], (band("T"), "under_13"))
case("the level `self` on an assured row is malformed and read as nothing", [ag("p1", "W1", "T", "self_assured", "adult", 1)], (band("T"), N))
case("the reading at an instant counts only rows dated at or before it: the declaration of 13_15 at 1, adult at 3",
     [me("s1", "T", "13_15", 1), me("s2", "T", "adult", 3)], (ask("band_of", "T", t=2), "13_15"), (ask("band_of", "T", t=3), "adult"))
case("a retraction dated after the instant counts only from its date",
     [prov("p1", "T", "adult", 1), A.retract("x1", "W1", "p1", 4)],
     (ask("band_of", "T", t=3), "adult"), (ask("band_of", "T", t=4), N))

# leaving the minor band (CC 3.4.13 Q3)
case("leaving the band needs an assured entry for a person whose band a witness set: a self adult over an assured 13_15 changes nothing",
     [prov("p1", "T", "13_15", 1), me("s1", "T", "adult", 5)], (band("T"), "13_15"))
case("answer 3 (b): a self adult from another device replaces the person's own 13_15: not placed in a minor band",
     [found("S1", "T"), add("a1b", "S1", "T2", "T", ("S1",)), me("s1", "T", "13_15", 1), me("s2", "T", "adult", 3, signer="T2")], (placed("T"), F))
case("an assured adult leaves it: provider 13_15 at 1, the same provider's adult at 5", [prov("p1", "T", "13_15", 1), prov("p2", "T", "adult", 5)],
     (band("T"), "adult"), (placed("T"), F))
case("an assured adult of another provider, later, leaves it", [prov("p1", "T", "13_15", 1, "W1"), prov("p2", "T", "adult", 5, "W2")], (band("T"), "adult"))
case("an assured adult does not leave it while the person's own 13_15 stands", [prov("p1", "T", "adult", 1), me("s1", "T", "16_17", 5)],
     (band("T"), "16_17"), (placed("T"), T))
case("a self declaration that never says adult leaves nobody a band with a government row: government adult, self 16_17 at 1",
     [gov("g1", "T", "adult", 5), me("s1", "T", "16_17", 1)], (band("T"), "16_17"))

# ---- 2. an owner must be an adult (CC 3.2; issue #105), asked on the owner's own node ---------------------------------------
case("an owner with no band on record counts (the fail-secure rule lets them announce)", [reg("O")], (oq("O"), T))
case("an owner placed in 13_15 by their own declaration counts for nothing", [reg("O"), me("s1", "O", "13_15", 1)], (oq("O"), F), (oq("O", "federation"), F))
case("an owner placed in a minor band counts for nothing at every scope: the self-scope binding too",
     [reg("O"), prov("p1", "O", "16_17", 1)], (oq("O", "self"), F), (oq("O", "family"), F), (oq("O", "federation"), F))
case("an assured adult owner counts", [reg("O"), prov("p1", "O", "adult", 1)], (oq("O"), T), (oq("O", "federation"), T))
case("an owner whose own 13_15 declaration stands over a provider's adult counts for nothing", [reg("O"), me("s1", "O", "13_15", 1), prov("p1", "O", "adult", 2)], (oq("O"), F))
case("an owner who retracted their own minor declaration, with an assured adult, counts",
     [reg("O"), me("s1", "O", "13_15", 1), prov("p1", "O", "adult", 2), A.retract("x1", "O", "s1", 3)], (oq("O"), T))
case("an owner's own adult over nothing counts as an adult owner", [reg("O"), me("s1", "O", "adult", 1)], (oq("O"), T))
case("an owner who is no person (an agent's record) does not qualify, whatever the band (the kernel's reading is asked first)",
     [reg("O", ("agent",)), prov("p1", "O", "adult", 1)], (oq("O"), F))
case("a minor under guardianship is steward-bound and owns nothing (the kernel's reading)",
     [reg("O"), reg("G"), prov("p0", "G", "adult", 1), prov("p1", "O", "adult", 1), bind("b1", "G", "O")], (oq("O"), F))
case("the owner's band is read over the rows held: the minor row arrives after the binding and the binding stops counting",
     [reg("O"), prov("p1", "O", "adult", 1), prov("p2", "O", "16_17", 2)], (oq("O"), F))
case("the owner's band is read over the rows held: the minor row is retracted and the binding counts again",
     [reg("O"), prov("p2", "O", "16_17", 2), A.retract("x1", "W1", "p2", 3)], (oq("O"), T))
case("a minor owner of a device whose person is named by a list: the list's person is read", [found("S1", "O"), add("a1b", "S1", "O2", "O", ("S1",)),
     reg("O2"), me("s1", "O", "13_15", 1)], (oq("O2"), F))
case("on any other node the owner's band is not read: the same rows, the kernel's reading only (no node reads another person's entry)",
     [reg("O"), me("s1", "O", "13_15", 1)], (ask("owner_qualifies", "O"), T))

# ---- 3. a node that carries a minor is not announced (CC 3.2, CC 5.4.6), asked on the node that carries them -------------
case("a node that carries a person with no band on record may be announced (the one exception of the fail-secure rule)", [reg("P")], (ann(["P"]), T))
case("a node that carries the occurrence of a person placed in 13_15 is not announced", [me("s1", "P", "13_15", 1)], (ann(["P"]), F))
case("whoever owns it: an adult owner's row makes it no more announceable (the owner's band is not read)",
     [reg("O"), prov("p0", "O", "adult", 1), me("s1", "P", "13_15", 1)], (ann(["P"]), F))
case("a node that carries an assured adult and a person placed in 16_17 is not announced", [prov("p1", "P", "adult", 1), prov("p2", "Q", "16_17", 1)], (ann(["P", "Q"]), F))
case("a node that carries adults only is announced", [prov("p1", "P", "adult", 1), prov("p2", "Q", "adult", 1)], (ann(["P", "Q"]), T))
case("a node that carries a person whose own word says adult is announced", [me("s1", "P", "adult", 1)], (ann(["P"]), T))
case("the minor row arrives: the node's binding is to be withdrawn, with no reason stated",
     [prov("p1", "P", "adult", 1), prov("p2", "P", "13_15", 2)], (ask("must_withdraw", ["P"], True), T))
case("the retraction arrives: the node may be announced again (a withdrawal restores)",
     [prov("p2", "P", "13_15", 2), A.retract("x1", "W1", "p2", 3)], (ann(["P"]), T), (ask("must_withdraw", ["P"], True), F))
case("no binding stands at federation: nothing to withdraw", [prov("p2", "P", "13_15", 2)], (ask("must_withdraw", ["P"], False), F))
case("a person's own younger declaration pulls the node back, and the assured adult of another provider does not lift it",
     [me("s1", "P", "under_13", 1), prov("p1", "P", "adult", 9)], (ann(["P"]), F))
case("the node is announced once an assured adult of a later date replaces the assured minor of the same provider",
     [prov("p1", "P", "13_15", 1), prov("p2", "P", "adult", 5)], (ann(["P"]), T))

# ---- 4. guardians (CC 3.2, CC 3.4.13 Q3, Q7): by the statements the bindings carry -----------------------------------------------
G12 = [reg("G1"), reg("G2"), reg("G3"), reg("M"), prov("aG1", "G1", "adult", 1), prov("aG2", "G2", "adult", 1), prov("aG3", "G3", "adult", 1), me("mM", "M", "13_15", 1)]
B1 = bind("b1", "G1", "M")
B2 = bind("b2", "G2", "M", ("b1",), yes=("G1",))
case("admission: a binding that carries the ward's statement and the guardian's: the guardian", G12 + [B1], (guards("M"), ["G1"]),
     (ask("guardian_admitted", "M", "G1"), T))
case("answer 13: the guardian's own node states adult where its band reads adult at the provider level", G12, (gsa("G1"), T), (gsa("G3"), T))
case("answer 13: a key with no entry states nothing", [reg("G1")], (gsa("G1"), F))
case("answer 13: a key whose only row is its own declaration of adult states nothing (the provider level is asked)", [reg("G1"), me("sG", "G1", "adult", 1)], (gsa("G1"), F))
case("answer 13: a key that is itself a minor states nothing", [reg("G1"), prov("aG1", "G1", "16_17", 1)], (gsa("G1"), F))
case("answer 13: a high-impact power asks the government level: a provider's adult does not state it", [reg("G1"), prov("aG1", "G1", "adult", 1)],
     (gsa("G1", True), F), (gsa("G1"), T))
case("answer 13: a high-impact power: a government adult states it", [reg("G1"), gov("aG1", "G1", "adult", 1)], (gsa("G1", True), T))
case("a binding that does not carry the guardian's statement of adulthood is no guardianship", [reg("G1"), reg("M"), me("mM", "M", "13_15", 1), bind("b1", "G1", "M", adult=False)],
     (guards("M"), []), (ask("guardian_admitted", "M", "G1"), F))
case("answer 10: the ward's own node states minor only where a row places it in a minor band: a self-declared band is enough",
     [reg("M"), me("mM", "M", "13_15", 1)], (placed("M"), T))
case("answer 10: a person with no entry is not placed in a minor band: their node does not state it, and a binding without the statement is no guardianship",
     [reg("G1"), reg("M"), bind("b1", "G1", "M", ward=False)], (placed("M"), F), (guards("M"), []), (ask("guardian_admitted", "M", "G1"), F))
case("answer 10: on every other node the binding counts by its statements: the ward's statement is on it, and no entry is held",
     [reg("G1"), reg("M"), B1], (guards("M"), ["G1"]), (ask("guardian_admitted", "M", "G1"), T))
case("answer 10: an adult is not stewarded by an ordinary guardian binding: their node states no minor band", [reg("G1"), reg("M"), prov("aM", "M", "adult", 1), bind("b1", "G1", "M", ward=False)],
     (placed("M"), F), (ask("guardian_admitted", "M", "G1"), F), (guards("M"), []))
case("a minor with a live guardian may operate; a person with no row needs none",
     G12 + [B1], (ask("may_operate", "M"), T), (ask("guardian_required", "M"), T), (ask("guardian_required", "Z"), F))
case("a minor with no binding is steward-less and must not operate", G12, (ask("may_operate", "M"), F))
case("a person with no row and no guardian operates (they use their own and their family's scopes; the co-sign is asked at community scope)",
     [reg("Z")], (ask("may_operate", "Z"), T))
SD = stepdown("sd", "G1", "M", "b1")
case("step-down: the guardian's own withdrawal ends it, and the minor is steward-less", G12 + [B1, SD], (guards("M"), []), (ask("may_operate", "M"), F))
case("answer 14: a binding beside a guardian, with no statement of that guardian, displaces no one and adds no one: the old guardian stands alone",
     G12 + [B1, bind("b2", "G2", "M", ("b1",))], (guards("M"), ["G1"]))
case("answer 14: the same with the current guardian's statement: two guardians", G12 + [B1, B2], (guards("M"), ["G1", "G2"]))
case("answer 14: the statement of a key that is no guardian adds nobody", G12 + [B1, bind("b2", "G2", "M", ("b1",), yes=("G3",))], (guards("M"), ["G1"]))
case("answer 14: a third needs both standing guardians' statements: one is not enough",
     G12 + [B1, B2, bind("b3", "G3", "M", ("b1", "b2"), yes=("G1",))], (guards("M"), ["G1", "G2"]))
case("answer 14: a third with both", G12 + [B1, B2, bind("b3", "G3", "M", ("b1", "b2"), yes=("G1", "G2"))], (guards("M"), ["G1", "G2", "G3"]))
case("answer 15: a binding that carries a `supersedes` and the step-down in its past: the new guardian stands alone",
     G12 + [B1, SD, bind("b2", "G2", "M", ("b1", "sd"), supersedes="b1", ward=False)], (guards("M"), ["G2"]))
case("answer 15: the step-down held beside it, not in its past: it replaces once the step-down is held",
     G12 + [B1, SD, bind("b2", "G2", "M", ("b1",), supersedes="b1", ward=False)], (guards("M"), ["G2"]))
case("answer 15: a replacement by its own signature, no step-down and no order: the old guardian stands, the new one is no guardian",
     G12 + [B1, bind("b2", "G2", "M", ("b1",), supersedes="b1", ward=False)], (guards("M"), ["G1"]))
case("answer 15: a replacement with the old guardian's statement is still no replacement (the statement adds, it does not displace)",
     G12 + [B1, bind("b2", "G2", "M", ("b1",), supersedes="b1", yes=("G1",))], (guards("M"), ["G1"]))
case("answer 14: two first bindings, neither in the other's past, each with the ward's statement: both stand",
     G12 + [B1, bind("b2", "G2", "M")], (guards("M"), ["G1", "G2"]))
case("answer 14: two first bindings, one without the ward's statement: that one is no guardian",
     G12 + [B1, bind("b2", "G2", "M", ward=False)], (guards("M"), ["G1"]))
case("answer 14: two bindings, neither with the ward's statement: neither", G12 + [bind("b1", "G1", "M", ward=False), bind("b2", "G2", "M", ward=False)], (guards("M"), []))
case("answer 6: a guardianship counts while the ward's band reads minor", G12 + [B1], (ask("guardianship_counts", "M"), T))
G12N = [x for x in G12 if x["id"] != "mM"]
case("answer 6: it stops counting where the ward's band reads adult at a verified level: a provider's adult",
     G12N + [B1, prov("aM", "M", "adult", 5)], (ask("guardianship_counts", "M"), F))
case("answer 6: it counts again if that entry is withdrawn", G12N + [B1, prov("aM", "M", "adult", 5), A.retract("x1", "W1", "aM", 6)],
     (ask("guardianship_counts", "M"), T))
case("answer 6: where no binding stands, a self-declared adult ends nothing: a guardianship counts",
     [reg("M"), me("sM", "M", "adult", 1)], (ask("guardianship_counts", "M"), T))
case("answer 6: a government adult ends it too", G12N + [B1, gov("aM", "M", "adult", 5)], (ask("guardianship_counts", "M"), F))
case("answer 6: the ward's own adult ends no guardianship", [x for x in G12 if x["id"] != "mM"] + [B1, me("mM", "M", "under_13", 1), me("sM", "M", "adult", 2)],
     (ask("guardianship_counts", "M"), T), (band("M"), N))
case("answer 6: the ward's own adult ends no guardianship, and the ward's band reads nothing, with a witness's 13_15 standing it reads 13_15",
     G12 + [B1, prov("pM", "M", "13_15", 1), me("sM", "M", "adult", 2)], (band("M"), "13_15"))
case("answer 3: while a guardian's binding stands, the person's own adult raises nothing: the band reads none, and is read as under_13",
     [x for x in G12 if x["id"] != "mM"] + [B1, me("mM", "M", "13_15", 1), me("sM", "M", "adult", 2)],
     (band("M"), N), (ask("reading_of", "M"), "under_13"))
case("answer 3 (b): the same person with no binding: their own adult replaces their own 13_15", [reg("M"), me("mM", "M", "13_15", 1), me("sM", "M", "adult", 2)],
     (band("M"), "adult"))
case("answer 3 (c): a withdrawal of the person's own minor declaration where a binding stands: no band (not adult)",
     G12 + [B1, A.retract("x1", "M", "mM", 2)], (band("M"), N))

# a court's order (CC 3.2): attestations by the people it binds, by the ward's band
ORD = lambda i, who, refuses=False: A.court(i, who, "M", "G2", "G1", refuses=refuses)
W2B = G12 + [B1, B2]
isc = ask("contested", "M")
case("13_15: the named guardian and the ward admit the order: the displaced guardian is no guardian, the named one is",
     W2B + [ORD("c1", "G2"), ORD("c2", "M")], (guards("M"), ["G2"]), (isc, F))
case("13_15: the named guardian and the displaced guardian admit it", W2B + [ORD("c1", "G2"), ORD("c2", "G1")], (guards("M"), ["G2"]))
case("13_15: the named guardian alone does not admit it: it is contested, and both guardians stand",
     W2B + [ORD("c1", "G2")], (guards("M"), ["G1", "G2"]), (isc, T))
case("13_15: a stranger's attestation and the named guardian's: not admitted", W2B + [ORD("c1", "G2"), ORD("c2", "G3")], (guards("M"), ["G1", "G2"]))
U13 = [x if x["id"] != "mM" else me("mM", "M", "under_13", 1) for x in W2B]
case("under_13: the named guardian and the ward do not admit it, and the ward's word opens the contest",
     U13 + [ORD("c1", "G2"), ORD("c2", "M")], (guards("M"), ["G1", "G2"]), (isc, T))
case("under_13: the named guardian and the displaced guardian admit it", U13 + [ORD("c1", "G2"), ORD("c2", "G1")], (guards("M"), ["G2"]), (isc, F))
NOB = [x for x in W2B if x["id"] != "mM"]
case("no band on record: read as the youngest; the ward's word opens a contest and admits nothing", NOB + [ORD("c2", "M")], (guards("M"), ["G1", "G2"]), (isc, T))
case("no band on record: the named and the displaced guardian admit it", NOB + [ORD("c1", "G2"), ORD("c2", "G1")], (guards("M"), ["G2"]))
S16 = [x if x["id"] != "mM" else me("mM", "M", "16_17", 1) for x in W2B]
case("16_17: the named guardian and the ward admit it", S16 + [ORD("c1", "G2"), ORD("c2", "M")], (guards("M"), ["G2"]))
case("16_17: the named and the displaced guardian admit it, the ward silent", S16 + [ORD("c1", "G2"), ORD("c2", "G1")], (guards("M"), ["G2"]))
case("16_17: the named and the displaced guardian, and the ward's attested refusal: not admitted",
     S16 + [ORD("c1", "G2"), ORD("c2", "G1"), ORD("c3", "M", True)], (guards("M"), ["G1", "G2"]))
case("16_17: the named guardian and the ward's own attestation of the order: the ward's word then admits it",
     S16 + [ORD("c1", "G2"), ORD("c2", "M")], (guards("M"), ["G2"]))
case("a contest ends when the current guardian steps down", W2B + [ORD("c1", "G2"), SD], (isc, F))
case("a contest ends when every attestation that opened it is withdrawn", W2B + [ORD("c1", "G2"), A.court_withdraw("w1", "G2", "c1")], (isc, F))
case("a contest of the ward's own attestation, where they are 16_17, ends when it is withdrawn",
     S16 + [ORD("c2", "M"), A.court_withdraw("w2", "M", "c2")], (isc, F), (guards("M"), ["G1", "G2"]))
case("a stranger's attestation opens no contest", W2B + [ORD("c1", "G3")], (isc, F))
case("powers freeze while the contest stands: no new act of either guardian is admitted",
     W2B + [ORD("c1", "G2")], (ask("power_admitted", "M", "G1"), F), (ask("power_admitted", "M", "G2"), F))
case("no contest: the guardian's act is admitted; a stranger's is not", G12 + [B1], (ask("power_admitted", "M", "G1"), T),
     (ask("power_admitted", "M", "G2"), F))
case("a contest ended by the order: the new guardian's acts are admitted", W2B + [ORD("c1", "G2"), ORD("c2", "M")], (ask("power_admitted", "M", "G2"), T))
case("a court's order that names a guardian admits that guardian's binding though it carries no statement of the guardian beside",
     G12 + [B1, bind("b2", "G2", "M", ("b1",), ward=False), ORD("c1", "G2"), ORD("c2", "G1")], (guards("M"), ["G2"]))
case("an admitted order moves nothing until the named guardian's binding is held",
     G12 + [B1, ORD("c1", "G2"), ORD("c2", "G1")], (guards("M"), ["G1"]))
B3 = bind("b3", "G3", "M", ("b1", "b2"), yes=("G1", "G2"))
THREE = G12 + [B1, B2, B3]
case("answer 16: with three guardians the order displaces the one it names as displaced, and the others stay",
     THREE + [A.court("c1", "G3", "M", "G3", "G1"), A.court("c2", "G1", "M", "G3", "G1")], (guards("M"), ["G2", "G3"]))
case("answer 16: the attestation of a guardian the order does not name as displaced admits nothing: all three stand",
     THREE + [A.court("c1", "G3", "M", "G3", "G1"), A.court("c2", "G2", "M", "G3", "G1")], (guards("M"), ["G1", "G2", "G3"]))
case("answer 16: two orders, each by itself: G3 for G1 and G2 for G3: each displaces its own",
     THREE + [A.court("c1", "G3", "M", "G3", "G1"), A.court("c2", "G1", "M", "G3", "G1"), A.court("c3", "G2", "M", "G2", "G3"), A.court("c4", "G3", "M", "G2", "G3")],
     (guards("M"), ["G2"]))
case("answer 16: an order that only removes one of two names the one who stays: G2 stays, G1 goes",
     W2B + [ORD("c1", "G2"), ORD("c2", "G1")], (guards("M"), ["G2"]))
case("open point 1 (AGE_BANDS.md section 6): a node that is not the minor's own is given a band for the table: given 13_15, the named guardian and the ward admit it",
     [x for x in W2B if x["id"] != "mM"] + [ORD("c1", "G2"), ORD("c2", "M")],
     (ask("guardians_of", "M", band="13_15"), ["G2"]), (ask("guardians_of", "M", band="under_13"), ["G1", "G2"]), asked=True)

# ---- 5. a guardian's co-signature (CC 3.4.13 Q1, Q7), asked on the minor's own node -------------------------------------------------
import causal_kernel as CK  # noqa: E402
X = CK.row("x", "note", "M")
cs = A.gcosign
case("13_15 acts with no co-signature: not admitted", G12 + [B1, X], (cos("x", "M"), F))
case("answer 2: 13_15 acts with a live guardian's co-signature that names the guardian's binding: admitted", G12 + [B1, X, cs("c1", "G1", "x", "b1")], (cos("x", "M"), T))
case("answer 2: a co-signature that names no binding counts for nothing", G12 + [B1, X, cs("c1", "G1", "x")], (cos("x", "M"), F))
case("answer 2: a co-signature that names another guardian's binding counts for nothing", G12 + [B1, B2, X, cs("c1", "G1", "x", "b2")], (cos("x", "M"), F))
case("13_15: the co-signature of a key that is no guardian", G12 + [B1, X, cs("c1", "G3", "x", "b1")], (cos("x", "M"), F))
case("13_15: the co-signature of a guardian who had stepped down before it was signed",
     G12 + [B1, SD, X, cs("c1", "G1", "x", "b1", ("sd",))], (cos("x", "M"), F))
case("13_15: the co-signature of a guardian who steps down after it was signed stands",
     G12 + [B1, X, cs("c1", "G1", "x", "b1"), stepdown("sd", "G1", "M", "b1")], (cos("x", "M"), T))
U = [x if x["id"] != "mM" else me("mM", "M", "under_13", 1) for x in G12]
case("under_13 acts with no co-signature: not admitted", U + [B1, X], (cos("x", "M"), F))
case("under_13 acts with the co-signature: admitted", U + [B1, X, cs("c1", "G1", "x", "b1")], (cos("x", "M"), T))
case("16_17 acts alone", [x if x["id"] != "mM" else me("mM", "M", "16_17", 1) for x in G12] + [B1, X], (cos("x", "M"), T))
case("a person with no band on record is read as under_13: no co-signature, not admitted", [reg("M"), X], (cos("x", "M"), F))
case("a person with no band on record and a live guardian's co-signature: admitted (the text: \"only with a guardian's co-sign\")",
     [reg("M"), reg("G1"), prov("aG1", "G1", "adult", 1), B1, X, cs("c1", "G1", "x", "b1")], (cos("x", "M"), T))
case("an assured adult needs no co-signature", [reg("M"), prov("aM", "M", "adult", 1), X], (cos("x", "M"), T))
case("the person's own adult needs none: the self rung reads adult (the ruling of 2026-12-11)", [reg("M"), me("sM", "M", "adult", 1), X], (cos("x", "M"), T))
case("while a guardian's binding stands the ward's own adult raises nothing: the act needs the co-signature",
     [x for x in G12 if x["id"] != "mM"] + [B1, me("mM", "M", "13_15", 1), me("sM", "M", "adult", 2), X], (cos("x", "M"), F))
case("13_15 with no guardian and a co-signature of the only adult who signs: admitted by no one", G12 + [X, cs("c1", "G1", "x", "b1")], (cos("x", "M"), F))
TWO = G12 + [B1, B2, X]
case("answer 2: two guardians: an ordinary act with one guardian's co-signature is admitted", TWO + [cs("c1", "G1", "x", "b1")], (cos("x", "M"), T))
case("answer 2: two guardians: an ordinary act with no co-signature is not", TWO, (cos("x", "M"), F))
case("two guardians: a widening with one co-signature is not admitted", TWO + [cs("c1", "G1", "x", "b1")], (cos("x", "M", True), F))
case("two guardians: a widening with both", TWO + [cs("c1", "G1", "x", "b1"), cs("c3", "G2", "x", "b2")], (cos("x", "M", True), T))
case("two guardians: one tightens alone", TWO, (ask("protective_ok", "M", "G2"), T), (ask("protective_ok", "M", "G1"), T),
     (ask("protective_ok", "M", "G3"), F))
case("two guardians: one steps down, the other is the only one, and a widening needs that one", TWO + [stepdown("sd", "G1", "M", "b1"), cs("c1", "G2", "x", "b2")],
     (cos("x", "M", True), T), (guards("M"), ["G2"]))
case("two guardians: one steps down, and the one who left cannot widen alone", TWO + [stepdown("sd", "G1", "M", "b1"), cs("c1", "G1", "x", "b1")],
     (cos("x", "M", True), F))
CONT = TWO + [ORD("k1", "G2")]
case("answer 2: while a contest stands, the co-signature of an act within the floor still counts, or the child would be cut off",
     CONT + [cs("c1", "G1", "x", "b1")], (isc, T), (cos("x", "M"), T))
case("answer 2: while a contest stands, no widening counts, with every guardian's co-signature",
     CONT + [cs("c1", "G1", "x", "b1"), cs("c3", "G2", "x", "b2")], (isc, T), (cos("x", "M", True), F))

# ---- 6. a minor in a public room (CC 3.4.13 Q5), asked on the asking node's own person ----------------------------------------------
PG = G12 + [B1]
case("a person placed in a minor band holds no seat of their own in a public room", PG, (ask("public_seat_ok", "M"), F))
case("an assured adult holds a public seat", PG, (ask("public_seat_ok", "G1"), T))
case("answer 12: a person with no row takes no seat until an `adult` entry is on record", [reg("Z")], (ask("public_seat_ok", "Z"), F))
case("answer 12: their own declaration is enough for that", [reg("Z"), me("sZ", "Z", "adult", 1)], (ask("public_seat_ok", "Z"), T))
case("answer 12: a ward whose own adult raises nothing takes no seat", [x for x in G12 if x["id"] != "mM"] + [B1, me("mM", "M", "13_15", 1), me("sM", "M", "adult", 2)],
     (ask("public_seat_ok", "M"), F))
# the public seat follows the band as the person's own node reads it (CC 3.4.13; CC 3.4.11), and no single entry: the answer is `public_rooms.public_seat`,
# which asks `public_seat_ok`, which asks `band_of`. "seat" or the report `public_seat_band_not_adult` (to the person's own surface alone; no row is refused)
SEAT, NOSEAT = "seat", "public_seat_band_not_adult"
seat = lambda p: ask("public_seat", p)
case("seat 1: no entry on the person's own node: no seat", [reg("T")], (seat("T"), NOSEAT), (band("T"), N))
case("seat 2: their own `adult`: the seat is open, at the self level", [me("s1", "T", "adult", 1)], (seat("T"), SEAT), (ask("assured_level", "T"), "self"))
case("seat 3: their own minor band, then their own `adult`: the newest of one signer stands", [me("s1", "T", "13_15", 1), me("s2", "T", "adult", 3)], (seat("T"), SEAT))
case("seat 4: their own `adult`, then their own minor band: no seat", [me("s1", "T", "adult", 1), me("s2", "T", "13_15", 3)], (seat("T"), NOSEAT))
case("seat 5: their own `16_17`: no seat", [me("s1", "T", "16_17", 1)], (seat("T"), NOSEAT))
case("seat 6: a provider's minor band, their own `adult`: no seat (no declaration raises a witness's band)",
     [prov("p1", "T", "13_15", 1), me("s1", "T", "adult", 5)], (seat("T"), NOSEAT), (band("T"), "13_15"))
case("seat 7: a provider's `adult`, their own minor band: no seat (their own lower band lowers the reading)",
     [prov("p1", "T", "adult", 1), me("s1", "T", "16_17", 5)], (seat("T"), NOSEAT), (band("T"), "16_17"))
case("seat 8: a provider's `adult`: the seat is open (the reading is `adult`, at the provider level)", [prov("p1", "T", "adult", 1)],
     (seat("T"), SEAT), (ask("assured_level", "T"), "provider"))
case("seat 9: a provider's minor band that the subject withdrew, their own `adult`: no seat (it still lowers)",
     [prov("p1", "T", "13_15", 1), A.retract("x1", "T", "p1", 2), me("s1", "T", "adult", 5)], (seat("T"), NOSEAT), (band("T"), "13_15"))
case("seat 10: a guardian's binding stands, their own `adult`: no seat (a ward's own `adult` raises nothing)",
     G12N + [B1, me("sM", "M", "adult", 2)], (seat("M"), NOSEAT), (band("M"), N))
case("seat 11: a government `adult` with their own `adult` beside it: the seat is open", [gov("g1", "T", "adult", 1), me("s1", "T", "adult", 2)],
     (seat("T"), SEAT), (ask("assured_level", "T"), "government"))
case("seat 12: an assured `adult` over a replaced assured minor entry opens the public seat and lifts the duty bar too",
     [prov("p1", "T", "13_15", 1), prov("p2", "T", "adult", 5), me("s1", "T", "adult", 6)], (seat("T"), SEAT), (bars("T"), F))
case("seat 13: the two rules differ: a replaced own minor entry still bars a duty seat, where the person whose reading is `adult` takes the public seat",
     [me("s1", "T", "13_15", 1), me("s2", "T", "adult", 3)], (seat("T"), SEAT), (bars("T"), T))
case("what the minor says there is a row the guardian signs", PG, (ask("public_speech_ok", "M", "G1"), T))
case("the minor's own key does not sign it", PG, (ask("public_speech_ok", "M", "M"), F))
case("another adult who is no guardian of the minor does not sign for them", PG, (ask("public_speech_ok", "M", "G3"), F))
case("a guardian who stepped down no longer speaks for the minor", PG + [SD], (ask("public_speech_ok", "M", "G1"), F))
case("16_17 speaks in a public room only by the guardian's signature", [x if x["id"] != "mM" else me("mM", "M", "16_17", 1) for x in PG],
     (ask("public_seat_ok", "M"), F), (ask("public_speech_ok", "M", "G1"), T))
case("open point 3 (AGE_BANDS.md section 6): with two guardians the model takes either one's signature for the ward's speech; whose word is needed is open",
     G12 + [B1, B2], (ask("public_speech_ok", "M", "G1"), T), (ask("public_speech_ok", "M", "G2"), T), asked=True)
case("a row the room serves does not name the minor's key or carry the band",
     [], (ask("served_row_ok", {"signer": "G1", "names_keys": ["G1"]}, "M"), T), (ask("served_row_ok", {"signer": "G1", "names_keys": ["M"]}, "M"), F),
     (ask("served_row_ok", {"signer": "G1", "band": "13_15"}, "M"), F), (ask("served_row_ok", {"signer": "M"}, "M"), F))

# ---- 7. the gate on adult content (CC 3.4.11), asked on the reader's own node ---------------------------------------------------------
case("general content is visible to everyone", [reg("R")], (gate("R", "general"), T))
case("adult content: an assured adult at the provider rung sees it", [prov("p1", "R", "adult", 1)], (gate("R", "adult"), T))
case("adult content: a government adult sees it", [gov("g1", "R", "adult", 1)], (gate("R", "adult"), T))
case("adult content: a reader with no entry is blocked", [reg("R")], (gate("R", "adult"), F))
case("adult content: a reader whose own declaration says adult is blocked (it opens no gate that asks a verified level)", [me("s1", "R", "adult", 1)],
     (gate("R", "adult"), F), (band("R"), "adult"))
case("adult content: a minor band is blocked, whatever the sub-band", [prov("p1", "R", "16_17", 1)], (gate("R", "adult"), F))
case("adult content: the coarse minor is blocked", [prov("p1", "R", "minor", 1)], (gate("R", "adult"), F))
case("adult content: an assured adult whose own declaration says 16_17 is blocked", [prov("p1", "R", "adult", 1), me("s1", "R", "16_17", 2)], (gate("R", "adult"), F))
case("adult content that asks a government level: a provider's adult does not open it", [prov("p1", "R", "adult", 1)], (gate("R", "adult", "government"), F))
case("adult content that asks a government level: a government's adult opens it", [gov("g1", "R", "adult", 1)], (gate("R", "adult", "government"), T))
case("adult content: the reader's assured adult is retracted: blocked", [prov("p1", "R", "adult", 1), A.retract("x1", "W1", "p1", 2)], (gate("R", "adult"), F))
case("a class the gate does not know is not opened", [prov("p1", "R", "adult", 1)], (gate("R", "weird"), F))

# ---- 8. what the text rules and must stay (CC 3.2, CC 4.5.13) -------------------------------------------------------------------------
DUTY = ST.found("g", "p1", ("p1", "p2", "p3"), duty_holders={"moderate": ("p1",)}, cosigners=("p2", "p3"))
dc = ask("duty_seat_counts", "p1", "moderate", "g")
case("a moderator seat counts", [DUTY], (dc, T))
case("a moderator seat a person placed in a minor band took counts until the members recall it: no count reads an age entry",
     [DUTY, prov("p0", "p1", "13_15", 1)], (dc, T), (placed("p1"), T))
case("the same where the person's own declaration places them in 13_15", [DUTY, me("s1", "p1", "under_13", 1)], (dc, T))
case("the person's own node bars a duty seat where it holds a minor row and no assured adult row", [me("s1", "p1", "13_15", 1)], (bars("p1"), T))
case("answer 11: a self declaration of adult lifts nothing: the band reads adult and the node still bars", [me("s1", "p1", "13_15", 1), me("s2", "p1", "adult", 2)],
     (bars("p1"), T), (band("p1"), "adult"))
case("answer 4: a retracted minor row still bars (\"live or retracted\")", [me("s1", "p1", "13_15", 1), A.retract("x1", "p1", "s1", 2)], (bars("p1"), T))
case("answer 4: a replaced minor row still bars: the person's own adult replaced it, and lifts nothing",
     [me("s1", "p1", "16_17", 1), me("s2", "p1", "adult", 2)], (bars("p1"), T))
case("answer 4: a replaced minor row of an assessor still bars where no assured adult stands: the assessor's later entry is a retraction of nothing held",
     [prov("p1a", "p1", "13_15", 1), prov("p1b", "p1", "adult", 2, "W2", ), A.retract("x1", "W2", "p1b", 3)], (bars("p1"), T))
case("an assured adult row lifts the bar: the minor row is retracted and an assured adult stands",
     [me("s1", "p1", "13_15", 1), A.retract("x1", "p1", "s1", 2), prov("p1a", "p1", "adult", 2)], (bars("p1"), F))
case("answer 11: an assured adult row does not lift the bar while the person's own 13_15 still lowers the band",
     [me("s1", "p1", "13_15", 1), prov("p1a", "p1", "adult", 2)], (bars("p1"), T))
case("answer 11: a retracted assured adult row lifts nothing",
     [me("s1", "p1", "13_15", 1), prov("p1a", "p1", "adult", 2), A.retract("x1", "W1", "p1a", 3)], (bars("p1"), T))
case("answer 11: an assured adult row that was replaced by the same assessor's minor row lifts nothing: the band reads minor and the bar holds",
     [prov("p1a", "p1", "adult", 1), prov("p1b", "p1", "13_15", 2)], (bars("p1"), T), (band("p1"), "13_15"))
case("answer 11: the bar also holds while the person's band reads minor, though an assured adult row is held: the person's own younger declaration lowers it",
     [prov("p1a", "p1", "adult", 1), me("s1", "p1", "13_15", 5)], (bars("p1"), T), (band("p1"), "13_15"))
case("answer 11: where the minor row is a witness's that was replaced and a later assured adult of another assessor stands: the bar lifts",
     [prov("p1a", "p1", "13_15", 1, "W1"), prov("p1b", "p1", "adult", 2, "W2")], (bars("p1"), F))
case("answer 11: a retracted assured adult row lifts nothing where the person's own minor row is retracted too: no band, and the bar holds",
     [me("s1", "p1", "13_15", 1), A.retract("x0", "p1", "s1", 2), prov("p1a", "p1", "adult", 2), A.retract("x1", "W1", "p1a", 3)], (bars("p1"), T), (band("p1"), N))
case("a person with no age row is not barred (\"A user with no age row takes ordinary `delegates_to` admission\")", [reg("p1")], (bars("p1"), F))
case("an assured adult row alone bars nothing", [prov("p1a", "p1", "adult", 2)], (bars("p1"), F))

# ---- 9. the acceptance of a duty seat states adult (the steward's decision, minors 1) ---------------------------------------------------
ACC = lambda **kw: CK.row("a1", "accept", "p1", of="o1", scope="moderate", **kw)
case("answer 1: the acceptance of a conferred duty seat that states adult takes the seat", [], (ask("acceptance_takes_seat", ACC(adult_stated=True), "conferral"), T))
case("answer 1: the acceptance of an elected duty seat that states adult takes the seat", [], (ask("acceptance_takes_seat", ACC(adult_stated=True), "election"), T))
case("answer 1: an acceptance of a conferred duty seat without it takes no seat", [], (ask("acceptance_takes_seat", ACC(), "conferral"), F))
case("answer 1: an acceptance of an elected duty seat without it takes no seat", [], (ask("acceptance_takes_seat", ACC(), "election"), F))
case("answer 1: a statement that is not `true` (a band, not a yes) is no statement: one member, and no band",
     [], (ask("acceptance_takes_seat", ACC(adult_stated="13_15"), "conferral"), F))
case("answer 1: a founding record is no acceptance and states nothing: it seats by its own rule",
     [], (ask("acceptance_takes_seat", CK.row("f1", "offer", "p1"), "founding"), T))
case("answer 1: any other row is not read for the statement", [], (ask("acceptance_takes_seat", CK.row("m1", "accept", "p1"), "other"), T))
case("answer 1: the count still reads no age row: the statement is a member of the acceptance, the seat model's own answer does not change",
     [DUTY, prov("p0", "p1", "13_15", 1)], (dc, T))



SOURCES = ("seat.py", "window.py", "consent.py", "key_end.py")
READS_AGE = re.compile(r"band_of|placed_minor|\"age\"|'age'|age_band|bars_duty_seat|import age\b")


def source_reads_age():
    """No count, no lock and no window of the model reads an age entry (CC 3.2, CC 4.5.13: R41)."""
    bad = []
    for f in SOURCES:
        p = os.path.join(HERE, f)
        if os.path.exists(p):
            for n, line in enumerate(open(p, encoding="utf-8"), 1):
                if READS_AGE.search(line.split("#")[0]):
                    bad.append("%s:%d" % (f, n))
    return bad


def _is_plant(test):
    """An `if` whose test asks `"name" in MUT` is a planted break, not the rule."""
    return any(isinstance(n, ast.Compare) and isinstance(n.ops[0], ast.In) and isinstance(n.comparators[0], ast.Name) and n.comparators[0].id == "MUT"
               for n in ast.walk(test))


def reads_of_other_persons():
    """Whose node each function is asked on (age.NODE), read from age.py's syntax tree: every call that reads an age entry (band_of, placed_minor,
    assured_level, bars_duty_seat and the helpers under them) must name, as the person whose entry it reads, the one parameter NODE gives the
    function (or a person read from it); a function whose NODE is None reads no age entry. Planted breaks are left out. Every function must
    have an entry, and a doc whose first words say "Asked on"."""
    tree = ast.parse(open(os.path.join(HERE, "age.py"), encoding="utf-8").read())
    bad = []
    for fn in [n for n in tree.body if isinstance(n, ast.FunctionDef)]:
        if fn.name not in A.NODE:
            if not fn.name.startswith("_") and fn.name not in ("age", "retract", "recant", "statements", "gcosign", "court", "court_withdraw", "rule", "state",
                                                                 "arrived", "guardian_of_binding"):
                bad.append("%s has no entry in age.NODE (whose node is it asked on?)" % fn.name)
            continue
        doc = ast.get_docstring(fn) or ""
        if not fn.name.startswith("_") and fn.name not in ("reading",) and not doc.startswith("Asked on"):
            bad.append("%s: its doc does not begin \"Asked on\"" % fn.name)
        own = A.NODE[fn.name]

        def visit(node, loopvars):
            if isinstance(node, ast.If) and _is_plant(node.test):
                for s in node.orelse: visit(s, loopvars)
                return
            if isinstance(node, (ast.For, ast.comprehension)):
                it, tgt = node.iter, node.target
                if isinstance(it, ast.Name) and it.id == own and isinstance(tgt, ast.Name): loopvars = loopvars | {tgt.id}
            if isinstance(node, ast.ListComp) or isinstance(node, ast.GeneratorExp) or isinstance(node, ast.SetComp):
                for g in node.generators:
                    if isinstance(g.iter, ast.Name) and g.iter.id == own and isinstance(g.target, ast.Name): loopvars = loopvars | {g.target.id}
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in A.READERS and len(node.args) >= 2:
                a = node.args[1]
                ok = own is not None and ((isinstance(a, ast.Name) and (a.id == own or a.id in loopvars)) or
                                          (isinstance(a, ast.Call) and isinstance(a.func, ast.Name) and a.func.id == "_person" and
                                           isinstance(a.args[1], ast.Name) and a.args[1].id == own))
                if not ok: bad.append("%s reads an age entry (%s) of a person other than the one whose node asks (%s)" % (fn.name, node.func.id, own))
            for c in ast.iter_child_nodes(node): visit(c, loopvars)
        if fn.name not in A.READERS or True:
            for s in fn.body: visit(s, set())
    return bad


# ---- the run ---------------------------------------------------------------------------------------------------
def orders(rows, many=True):
    ids = list(range(len(rows)))
    if len(rows) <= 5 and many: perms = list(itertools.permutations(ids))
    elif len(rows) <= 5: perms = list(itertools.permutations(ids))[::max(1, len(list(itertools.permutations(ids))) // 12)]
    else:
        rnd = random.Random(7)
        perms = [tuple(ids), tuple(reversed(ids))] + [tuple(rnd.sample(ids, len(ids))) for _ in range(30 if many else 5)]
    return perms


def read(rows, perm, asks):
    S = A.arrived([rows[i] for i in perm])
    return [fn(S) for fn, _ in asks]


def run_case(c, many=True):
    name, rows, asks, asked = c
    want = [e for _, e in asks]
    bad = []
    for perm in orders(rows, many):
        try: got = read(rows, perm, asks)
        except Exception as e:  # a break can make a reading fail
            got = ["raised %s" % type(e).__name__]
        if got != want:
            bad.append((perm, got, want)); break
    return bad


def fixture():
    """What the crate's test replays (`tests/age.rs`): each case as a scene: the entries and their withdrawals, the persons each key is, the keys that hold `assure:age`, the
    bindings with what each carries and the guardians standing in its own past, who is live now, the court attestations, the co-signatures with the guardians standing as each
    signed, and the questions asked with the model's answers. The questions a count or lock answers (`duty_seat_counts`) are left to the seat's own tests."""
    ST.PRESENT.append(False)
    try:
        return {"assessors": sorted(AS), "cases": [scene(c) for c in CASES if any(a.fn != "duty_seat_counts" for a, _ in c[2])]}
    finally:
        ST.PRESENT.pop()


def strings(v):
    if isinstance(v, str): yield v
    elif isinstance(v, (list, tuple)):
        for x in v: yield from strings(x)
    elif isinstance(v, dict):
        for x in v.values(): yield from strings(x)


def scene(case):
    name, rows, asks, asked = case
    S = A.arrived(rows)
    keys = set()
    for r in S.Cs:
        for f in ("signer", "subject", "to", "obj", "named", "displaced", "ward"):
            keys.update(strings(r.get(f)))
    for a, _ in asks: keys.update(strings(a.args))
    persons = {k: A._person(S, k) for k in sorted(keys)}
    ent = [[r["id"], r["signer"], r["subject"], r["level"], r["band"], r["at"]] for r in S.Cs if r["kind"] == "age"]
    wd = [[r["target"], r["signer"], r["at"], r["kind"] == "age_recant"] for r in S.Cs if r["kind"] in ("age_retract", "age_recant")]
    bs = [q for q in S.Cs if q["kind"] == "offer" and q.get("scope") == "owner" and isinstance(q.get("obj"), str)]
    wards = sorted({q["obj"] for q in bs})
    binds = [{"id": q["id"], "guardian": q["to"][0], "ward": q["obj"], "ward_says": bool(q.get("w_says")), "adult_says": bool(q.get("g_adult")),
              "yes": list(q.get("yes", ())), "supersedes": q.get("supersedes"),
              "knew": [p for p in A._guardian_rows(S, q["obj"], q["id"]) if p != q["to"][0]]} for q in bs]
    live = {w: A._guardian_rows(S, w, None) for w in wards}
    att = [{"signer": A._person(S, q["signer"]), "ward": q["ward"], "named": q["named"], "displaced": q["displaced"], "refuses": bool(q["refuses"]),
            "withdrawn": any(w["kind"] == "court_withdraw" and w["target"] == q["id"] and w["signer"] == q["signer"] for w in S.Cs)} for q in S.Cs if q["kind"] == "court"]
    cos_ = []
    for c in S.Cs:
        if c["kind"] != "gcosign": continue
        u = next((q for q in bs if q["id"] == c.get("under")), None)
        view = None
        if u is not None:
            with A.as_signed(S, c["id"]):
                view = {"ward": u["obj"], "live": A._guardian_rows(S, u["obj"], None),
                        "knew": {q["id"]: [p for p in A._guardian_rows(S, u["obj"], q["id"]) if p != q["to"][0]] for q in bs if q["obj"] == u["obj"]}}
        cos_.append({"id": c["id"], "signer": c["signer"], "act": c["of"], "under": c.get("under"), "as_signed": view})
    kernel = {k: A.owner_qualifies(S, k) for a, _ in asks if a.fn in ("owner_qualifies", "owner_qualifies_own") for k in a.args[:1]}
    return {"name": name, "asked": asked, "persons": persons, "entries": ent, "withdrawals": wd, "bindings": binds, "live": live, "attests": att,
            "cosigns": cos_, "kernel_owner": kernel,
            "asks": [{"fn": a.fn, "args": a.args, "kw": a.kw, "want": want} for a, want in asks if a.fn != "duty_seat_counts"]}


def main():
    ST.PRESENT.append(False)
    try:
        return main_()
    finally:
        ST.PRESENT.pop()


def main_():
    problems = []
    n_orders = 0
    for c in CASES:
        n_orders += len(orders(c[1]))
        bad = run_case(c)
        if bad:
            problems.append("%s: order %s gave %s, expected %s" % (c[0], bad[0][0], bad[0][1], bad[0][2]))
    src = source_reads_age()
    if src: problems.append("a count, a lock or a window reads an age entry: %s" % ", ".join(src))
    for b in reads_of_other_persons(): problems.append(b)
    plants = [] if "--cases" in sys.argv else sorted(set(PLANTS_ALL))
    caught = 0
    for p in plants:
        A.MUT.clear(); A.MUT.add(p)
        ST.MUT.clear()
        hit = [c[0] for c in CASES if run_case(c, many=False)]
        A.MUT.clear()
        caught += bool(hit)
        print("  plant %-26s %s" % (p, ("caught by %d cases, first: %s" % (len(hit), hit[0][:80])) if hit else "NOT CAUGHT"))
        if not hit: problems.append("plant %s not caught" % p)
    for p in problems: print(p)
    asked = sum(1 for c in CASES if c[3])
    print("  (%d cases show a point that stays open: AGE_BANDS.md section 6, \"Asked\")" % asked)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), caught, len(plants)) if not problems else
          "RESULT: %d problems: %d cases, %d of %d planted breaks caught" % (len(problems), len(CASES), caught, len(plants)))
    return 1 if problems else 0



PLANTS_ALL = (
    # the band
    "self_raises", "self_outranks", "self_adult_lifts", "self_adult_never", "none_reads_adult", "levels_merged", "protective_top", "equal_level_minor_wins",
    "tie_older_band", "tie_lowest_id", "tie_highest_id", "tie_first_held", "tie_band_first_held", "oldest_row_stands", "retract_unread", "retract_any_signer",
    "subject_withdraw_raises", "subject_withdraw_unread", "recant_unread", "recant_any_signer", "expiry_read", "coarse_token_unread", "coarse_kept",
    "assessor_is_subject_ok", "assessor_unchecked", "self_any_signer", "self_per_key", "none_unguarded", "none_blocks", "ward_adult_raises", "t_unread",
    # an owner, a node
    "owner_band_unread", "owner_federation_only", "owner_kernel_unread", "announce_unread",
    # guardians
    "guardian_adult_unstated", "ward_statement_unread", "prior_unread", "addition_unchecked", "replace_alone", "replace_needs_past", "order_displaces_unread",
    "order_displaces_both", "order_unnamed", "order_band_unread", "minor_word_counts_young", "order_named_alone", "refusal_unread", "contest_minor_unheard",
    "contest_ignores_order", "contest_ignores_stepdown", "freeze_unread", "steward_less_operates", "guardianship_never_ends", "guardianship_ends_self_adult",
    "high_impact_provider_ok", "guardian_admitted_reads_entry",
    # co-signature
    "cosign_any_signer", "cosign_now", "cosign_without_under", "cosign_all", "cosign_frozen_in_contest", "widening_in_contest", "sixteen_needs_cosign",
    "thirteen_solo", "under13_solo", "widening_one", "protective_needs_all",
    # public room, gate
    "public_minor_seat", "public_none_ok", "public_self_adult_unread", "public_any_signer", "serves_minor",
    "gate_none_opens", "gate_minor_opens", "gate_self_adult_opens", "gate_level_unread", "general_blocked",
    # what the text rules
    "count_reads_age", "bar_live_only", "bar_self_adult_lifts", "bar_retracted_adult_lifts", "bar_now_unread", "bar_unread",
    # the acceptance
    "acceptance_unstated_takes", "founding_needs_statement",
)

if __name__ == "__main__":
    sys.exit(main())
