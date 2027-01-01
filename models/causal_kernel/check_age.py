#!/usr/bin/env python3
"""check_age.py: the age band and what reads it (AGE_BANDS.md), the cases of age.py.

Each case is a set of rows and a list of answers asked of the state those rows make. A case is read in many arrival orders (every order where the
rows are five or fewer, else an even sample of the orders): the answer must be the same in each. Then every planted break of age.py.MUT is switched
on, one at a time; each must make some case fail. One that nothing catches is a finding and is printed as such.

A case that carries `asked` is one where the text does not decide: its expected answer is the one the model gives, the one the TLA+ models give
where they speak, and the case is there to show it. They are listed in section 6 of AGE_BANDS.md ("Asked").

    python3 -I check_age.py      prints RESULT: ok: N cases, K of K planted breaks caught ; exit 1 otherwise
"""
import itertools
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import age as A  # noqa: E402
import seat as ST  # noqa: E402

T, F = True, False
N, ASKED = A.NONE, A.ASKED
ST.PRESENT.append(False)                            # the rows of each case state every registration themselves (as check_admission.py)
AS = frozenset({"W1", "W2", "W3", "GOV"})          # the keys that hold `assure:age` (a fact the host passes)


# ---- rows --------------------------------------------------------------------------------------------
def reg(k, ident=("user",)): return ST.offer("reg" + k, k, k, "registered", k, "self", identity=ident)
def found(i, k): return ST.offer(i, k, (k,), "self", "@", "self")
def add(i, roster, k, signer, heads):
    return ST.offer(i, signer, k, "self", roster, "group", tuple(heads), head=tuple(heads), policy="self_roster_add", counted="self", cosigners=(k,))
def bind(i, owner, node, names=()): return ST.offer(i, node, owner, "owner", node, "self", ("reg" + node,) + tuple(names), cosigners=(owner,))
def stepdown(i, owner, node, b): return ST.unseat(i, owner, owner, "owner", node, "seat", (b,), under=b)
def ag(i, w, subj, lvl, band, at, **kw): return A.age(i, w, subj, lvl, band, at, **kw)
def me(i, subj, band, at, signer=None, **kw): return A.age(i, signer or subj, subj, "self", band, at, **kw)
def prov(i, subj, band, at, w="W1", **kw): return A.age(i, w, subj, "provider", band, at, **kw)
def gov(i, subj, band, at, w="GOV", **kw): return A.age(i, w, subj, "government", band, at, **kw)


def band(p): return lambda S: A.band_of(S, p, AS)
def placed(p): return lambda S: A.placed_minor(S, p, AS)
def oq(o, scope="self"): return lambda S: A.owner_qualifies(S, o, AS, scope)
def ann(carried, owner=None): return lambda S: A.announce_ok(S, carried, owner, AS)
def guards(w): return lambda S: A.guardians_of(S, w, AS)
def cos(act, w, widening=False): return lambda S: A.cosigned(S, act, w, AS, widening)
def gate(p, cc, req="provider"): return lambda S: A.gate_open(S, p, cc, req, AS)


CASES = []


def case(name, rows, *asks, asked=False):
    CASES.append((name, list(rows), list(asks), asked))


# ---- 1. the band of a person (CC 3.4.11, CC 3.4.13 Q1): one function, the rows of the two TLA+ models --------------------
case("no row: no band, and not placed in a minor band; read for a gate as the youngest", [reg("T")],
     (band("T"), N), (placed("T"), F), (lambda S: A.reading(A.band_of(S, "T", AS)), "under_13"))
case("the person's own declaration of adult, alone, raises nothing", [me("s1", "T", "adult", 1)], (band("T"), N), (placed("T"), F))
case("the person's own declaration of 13_15, alone, is the band", [me("s1", "T", "13_15", 1)], (band("T"), "13_15"), (placed("T"), T))
case("one signer's newer row stands over its older: the declaration of 13_15 at 1 and of adult at 3 (MinorSuspend S5); a self-declared exit is ASKED 1.1",
     [me("s1", "T", "13_15", 1), me("s2", "T", "adult", 3)], (band("T"), N), asked=True)
case("the older row stands only until a newer one: the newer one is 13_15 and the older adult",
     [me("s1", "T", "adult", 1), me("s2", "T", "13_15", 3)], (band("T"), "13_15"))
case("one signer, one instant, two rows: the lowest id stands (CC 3.5.1 rule 3): adult (r12) beats 16_17 (r13)",
     [prov("r12", "T", "adult", 4), prov("r13", "T", "16_17", 4)], (band("T"), "adult"))
case("the same two rows with the ids the other way: 16_17 stands",
     [prov("r12", "T", "16_17", 4), prov("r13", "T", "adult", 4)], (band("T"), "16_17"))
case("two providers, one instant: the younger band stands",
     [prov("p1", "T", "under_13", 1, "W1"), prov("p2", "T", "adult", 1, "W2")], (band("T"), "under_13"))
case("two providers, one instant, three rows in a tie: the younger still stands",
     [prov("p1", "T", "16_17", 1, "W1"), prov("p2", "T", "adult", 1, "W2"), prov("p3", "T", "13_15", 1, "W3")], (band("T"), "13_15"))
case("two providers, a 13_15 at 15 then an adult at 19: a later row at an equal level lifts (the 15-then-19 case)",
     [prov("p1", "T", "13_15", 15, "W1"), prov("p2", "T", "adult", 19, "W2")], (band("T"), "adult"))
case("the same, the adult first: the later 13_15 stands (the later row stands either way)",
     [prov("p1", "T", "adult", 15, "W1"), prov("p2", "T", "13_15", 19, "W2")], (band("T"), "13_15"))
case("a government row outranks a provider row whatever the dates: adult at 4, a provider's 13_15 at 15",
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
case("a witness row alone that is adult: adult, at a verified level", [prov("p1", "T", "adult", 1)], (band("T"), "adult"), (placed("T"), F),
     (lambda S: A.assured_level(S, "T", AS), "provider"))
case("a retraction takes the row out: the provider's adult retracted by its author: no band",
     [prov("p1", "T", "adult", 1), A.retract("x1", "W1", "p1", 2)], (band("T"), N))
case("a retraction by the subject counts (the table: withdraw: author, subject)",
     [prov("p1", "T", "adult", 1), A.retract("x1", "T", "p1", 2)], (band("T"), N))
case("a retraction by a stranger counts for nothing",
     [prov("p1", "T", "adult", 1), A.retract("x1", "Z", "p1", 2)], (band("T"), "adult"))
case("the person retracts their own declaration of minor: a provider's adult then reads (the 15-then-19 of StandingProtection P15)",
     [me("s1", "T", "13_15", 1), prov("p1", "T", "adult", 15), A.retract("x1", "T", "s1", 16)], (band("T"), "adult"), (placed("T"), F))
case("the person retracts their own declaration of minor and there is no assured row: no band, not placed in a minor band (ASKED 1.4)",
     [me("s1", "T", "13_15", 1), A.retract("x1", "T", "s1", 2)], (band("T"), N), (placed("T"), F), asked=True)
case("an older row is not lifted by a later retraction of a newer one of another signer: W1 adult at 1, W2 under_13 at 2 retracted",
     [prov("p1", "T", "adult", 1, "W1"), prov("p2", "T", "under_13", 2, "W2"), A.retract("x1", "W2", "p2", 3)], (band("T"), "adult"))
case("no expiry: a row that states an end in the past still stands", [prov("p1", "T", "adult", 1, expires=2)], (band("T"), "adult"))
case("a row that states no end and a minor that states an end: both stand",
     [prov("p1", "T", "16_17", 1, expires=2)], (band("T"), "16_17"))
case("an assured row signed by the subject itself concludes nothing (a subject cannot self-mint adult)",
     [ag("p1", "T", "T", "provider", "adult", 1)], (band("T"), N))
case("an assessor who is also the subject cannot assure their own band (a key that holds `assure:age` for others)",
     [ag("p1", "T", "T", "provider", "adult", 1)], (lambda S: A.band_of(S, "T", AS | {"T"}), N))
case("the subject's own second device, though it holds `assure:age` for others, cannot assure the person's band",
     [found("S1", "T"), add("a1b", "S1", "T2", "T", ("S1",)), ag("p1", "T2", "T", "provider", "adult", 1)], (lambda S: A.band_of(S, "T", AS | {"T2"}), N))
case("an assured row signed by a key that holds no `assure:age` concludes nothing", [prov("p1", "T", "adult", 1, "Z")], (band("T"), N))
case("a self row signed by another person's key is no declaration of T", [me("s1", "T", "13_15", 1, signer="Z")], (band("T"), N))
case("an assured row signed by the subject's own second device is the subject's own: nothing",
     [found("S1", "T"), add("a1b", "S1", "T2", "T", ("S1",)), ag("p1", "T2", "T", "provider", "adult", 1)], (band("T"), N))
case("a declaration signed by the person's second device is the person's (the band is the identity's, not a device's)",
     [found("S1", "T"), add("a1b", "S1", "T2", "T", ("S1",)), me("s1", "T", "13_15", 1, signer="T2")], (band("T"), "13_15"))
case("two devices declare: the device that declared later speaks for the person: 13_15 at 1 by T, adult at 3 by T2 (ASKED 1.5)",
     [found("S1", "T"), add("a1b", "S1", "T2", "T", ("S1",)), me("s1", "T", "13_15", 1), me("s2", "T", "adult", 3, signer="T2")],
     (band("T"), N), asked=True)
case("the coarse token `minor` stands as the youngest (ASKED 1.3)", [me("s1", "T", "minor", 1)], (band("T"), "minor"), (placed("T"), T), asked=True)
case("a provider's `minor` token over a provider's earlier adult of another signer: the later stands",
     [prov("p1", "T", "adult", 1, "W1"), prov("p2", "T", "minor", 2, "W2")], (band("T"), "minor"))
case("the level `self` on an assured row is malformed and read as nothing", [ag("p1", "W1", "T", "self_assured", "adult", 1)], (band("T"), N))
case("the reading at an instant counts only rows dated at or before it: the declaration of 13_15 at 1, adult at 3 (MinorSuspend)",
     [me("s1", "T", "13_15", 1), me("s2", "T", "adult", 3)], (lambda S: A.band_of(S, "T", AS, t=2), "13_15"), (lambda S: A.band_of(S, "T", AS, t=3), N))
case("a retraction dated after the instant counts only from its date",
     [prov("p1", "T", "adult", 1), A.retract("x1", "W1", "p1", 4)],
     (lambda S: A.band_of(S, "T", AS, t=3), "adult"), (lambda S: A.band_of(S, "T", AS, t=4), N))

# leaving the minor band (CC 3.4.13 Q3)
case("leaving the band needs an assured entry: a self adult over an assured 13_15 changes nothing",
     [prov("p1", "T", "13_15", 1), me("s1", "T", "adult", 5)], (band("T"), "13_15"))
case("leaving the band needs an assured entry: a self adult over a self 13_15 of another device is the person's own newer word (ASKED 1.1)",
     [found("S1", "T"), add("a1b", "S1", "T2", "T", ("S1",)), me("s1", "T", "13_15", 1), me("s2", "T", "adult", 3, signer="T2")], (placed("T"), F), asked=True)
case("an assured adult leaves it: provider 13_15 at 1, the same provider's adult at 5", [prov("p1", "T", "13_15", 1), prov("p2", "T", "adult", 5)],
     (band("T"), "adult"), (placed("T"), F))
case("an assured adult of another provider, later, leaves it", [prov("p1", "T", "13_15", 1, "W1"), prov("p2", "T", "adult", 5, "W2")], (band("T"), "adult"))
case("an assured adult does not leave it while the person's own 13_15 stands", [prov("p1", "T", "adult", 1), me("s1", "T", "13_15", 5)],
     (band("T"), "13_15"), (placed("T"), T))
case("a self declaration that never says adult leaves nobody a band with a government row: government adult, self 16_17 at 1",
     [gov("g1", "T", "adult", 5), me("s1", "T", "16_17", 1)], (band("T"), "16_17"))

# ---- 2. an owner must be an adult (CC 3.2; issue #105) -----------------------------------------------------------------
case("an owner with no band on record counts (the fail-secure rule lets them announce)", [reg("O")], (oq("O"), T))
case("an owner placed in 13_15 by their own declaration counts for nothing", [reg("O"), me("s1", "O", "13_15", 1)], (oq("O"), F), (oq("O", "federation"), F))
case("an owner placed in a minor band counts for nothing at every scope: the self-scope binding too",
     [reg("O"), prov("p1", "O", "16_17", 1)], (oq("O", "self"), F), (oq("O", "family"), F), (oq("O", "federation"), F))
case("an assured adult owner counts", [reg("O"), prov("p1", "O", "adult", 1)], (oq("O"), T), (oq("O", "federation"), T))
case("an owner whose own 13_15 declaration stands over a provider's adult counts for nothing", [reg("O"), me("s1", "O", "13_15", 1), prov("p1", "O", "adult", 2)], (oq("O"), F))
case("an owner who retracted their own minor declaration, with an assured adult, counts",
     [reg("O"), me("s1", "O", "13_15", 1), prov("p1", "O", "adult", 2), A.retract("x1", "O", "s1", 3)], (oq("O"), T))
case("an owner's self adult over nothing counts as any owner with no band", [reg("O"), me("s1", "O", "adult", 1)], (oq("O"), T))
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

# ---- 3. a node that carries a minor is not announced (CC 3.2, CC 5.4.6) ------------------------------------------------
case("a node that carries a person with no band on record may be announced (the one exception of the fail-secure rule)", [reg("P")], (ann(["P"]), T))
case("a node that carries the occurrence of a person placed in 13_15 is not announced", [me("s1", "P", "13_15", 1)], (ann(["P"]), F))
case("whoever owns it: an adult owner does not make it announceable", [reg("O"), prov("p0", "O", "adult", 1), me("s1", "P", "13_15", 1)],
     (ann(["P"], "O"), F), (lambda S: A.announce_ok(S, ["P"], "O", AS), F))
case("a node that carries an assured adult and a person placed in 16_17 is not announced", [prov("p1", "P", "adult", 1), prov("p2", "Q", "16_17", 1)], (ann(["P", "Q"]), F))
case("a node that carries adults only is announced", [prov("p1", "P", "adult", 1), prov("p2", "Q", "adult", 1)], (ann(["P", "Q"]), T))
case("the minor row arrives: the node's binding is to be withdrawn, with no reason stated",
     [prov("p1", "P", "adult", 1), prov("p2", "P", "13_15", 2)], (lambda S: A.must_withdraw(S, ["P"], True, AS), T))
case("the retraction arrives: the node may be announced again (a withdrawal restores)",
     [prov("p2", "P", "13_15", 2), A.retract("x1", "W1", "p2", 3)], (ann(["P"]), T), (lambda S: A.must_withdraw(S, ["P"], True, AS), F))
case("no binding stands at federation: nothing to withdraw", [prov("p2", "P", "13_15", 2)], (lambda S: A.must_withdraw(S, ["P"], False, AS), F))
case("a person's own younger declaration pulls the node back, and the assured adult of another provider does not lift it",
     [me("s1", "P", "under_13", 1), prov("p1", "P", "adult", 9)], (ann(["P"]), F))
case("the node is announced once an assured adult of a later date replaces the assured minor of the same provider",
     [prov("p1", "P", "13_15", 1), prov("p2", "P", "adult", 5)], (ann(["P"]), T))

# ---- 4. guardians (CC 3.2, CC 3.4.13 Q3, Q7) ----------------------------------------------------------------------------
G12 = [reg("G1"), reg("G2"), reg("G3"), reg("M"), prov("aG1", "G1", "adult", 1), prov("aG2", "G2", "adult", 1), prov("aG3", "G3", "adult", 1), me("mM", "M", "13_15", 1)]
B1 = bind("b1", "G1", "M")
case("admission: an assured adult's owner-binding over a person placed in a minor band: the guardian", G12 + [B1], (guards("M"), ["G1"]),
     (lambda S: A.guardian_admitted(S, "M", "G1", AS), T))
case("a binding by a key with no assured adult row is no guardianship", [reg("G1"), reg("M"), me("mM", "M", "13_15", 1), B1], (guards("M"), []))
case("a binding by a key whose only row is its own declaration of adult is no guardianship",
     [reg("G1"), reg("M"), me("mM", "M", "13_15", 1), me("sG", "G1", "adult", 1), B1], (guards("M"), []))
case("a binding by a key that is itself a minor is no guardianship",
     [reg("G1"), reg("M"), me("mM", "M", "13_15", 1), prov("aG1", "G1", "16_17", 1), B1], (guards("M"), []))
case("a person with no band on record and a binding: asked whether the binding is admitted (ASKED 3.2)",
     [reg("G1"), reg("M"), prov("aG1", "G1", "adult", 1), B1], (lambda S: A.guardian_admitted(S, "M", "G1", AS), ASKED), asked=True)
case("an adult is not stewarded by an ordinary guardian binding", [reg("G1"), reg("M"), prov("aG1", "G1", "adult", 1), prov("aM", "M", "adult", 1), B1],
     (lambda S: A.guardian_admitted(S, "M", "G1", AS), F))
case("a minor with a live guardian may operate; a person with no row needs none",
     G12 + [B1], (lambda S: A.may_operate(S, "M", AS), T), (lambda S: A.guardian_required(S, "M", AS), T), (lambda S: A.guardian_required(S, "Z", AS), F))
case("a minor with no binding is steward-less and must not operate", G12, (lambda S: A.may_operate(S, "M", AS), F))
case("a person with no row and no guardian operates (they use their own and their family's scopes; the co-sign is asked at community scope)",
     [reg("Z")], (lambda S: A.may_operate(S, "Z", AS), T))
SD = stepdown("sd", "G1", "M", "b1")
case("step-down: the guardian's own withdrawal ends it, and the minor is steward-less", G12 + [B1, SD], (guards("M"), []), (lambda S: A.may_operate(S, "M", AS), F))
case("a new guardian's binding that names the old one and has no step-down and no co-signature displaces no one: the old guardian stands alone",
     G12 + [B1, bind("b2", "G2", "M", ("b1",))], (guards("M"), ["G1"]))
case("the same with the current guardian's co-signature: two guardians", G12 + [B1, bind("b2", "G2", "M", ("b1",)), A.gcosign("c2", "G1", "b2")], (guards("M"), ["G1", "G2"]))
case("the co-signature of a key that is no guardian adds nobody", G12 + [B1, bind("b2", "G2", "M", ("b1",)), A.gcosign("c2", "G3", "b2")], (guards("M"), ["G1"]))
case("a change of guardian by step-down: the new binding names the step-down, and the new guardian stands alone",
     G12 + [B1, SD, bind("b2", "G2", "M", ("b1", "sd"))], (guards("M"), ["G2"]))
case("a change of guardian by step-down in one order and the binding made beside it: the binding made before the step-down is known needs the co-signature",
     G12 + [B1, SD, bind("b2", "G2", "M", ("b1",))], (guards("M"), ["G2"]), asked=True)
case("two bindings, neither in the other's past: both stand (ASKED 3.4)", G12 + [B1, bind("b2", "G2", "M")], (guards("M"), ["G1", "G2"]), asked=True)

# a court's order (CC 3.2): attestations by the people it binds, by the ward's band
ORD = lambda i, who, refuses=False: A.court(i, who, "M", "G2", "G1", refuses=refuses)
W2B = G12 + [B1, bind("b2", "G2", "M", ("b1",))]
isc = lambda S: A.contested(S, "M", AS)
case("13_15: the named guardian and the ward admit the order: the displaced guardian is no guardian, the named one is",
     W2B + [ORD("c1", "G2"), ORD("c2", "M")], (guards("M"), ["G2"]), (isc, F))
case("13_15: the named guardian and the displaced guardian admit it", W2B + [ORD("c1", "G2"), ORD("c2", "G1")], (guards("M"), ["G2"]))
case("13_15: the named guardian alone does not admit it: it is contested, and the old guardian stands",
     W2B + [ORD("c1", "G2")], (guards("M"), ["G1"]), (isc, T))
case("13_15: a stranger's attestation and the named guardian's: not admitted", W2B + [ORD("c1", "G2"), ORD("c2", "G3")], (guards("M"), ["G1"]))
U13 = [x if x["id"] != "mM" else me("mM", "M", "under_13", 1) for x in W2B]
case("under_13: the named guardian and the ward do not admit it, and the ward's word opens the contest",
     U13 + [ORD("c1", "G2"), ORD("c2", "M")], (guards("M"), ["G1"]), (isc, T))
case("under_13: the named guardian and the displaced guardian admit it", U13 + [ORD("c1", "G2"), ORD("c2", "G1")], (guards("M"), ["G2"]), (isc, F))
NOB = [x for x in W2B if x["id"] != "mM"]
case("no band on record: read as the youngest; the ward's word opens a contest and admits nothing", NOB + [ORD("c2", "M")], (guards("M"), ["G1"]), (isc, T))
case("no band on record: the named and the displaced guardian admit it", NOB + [ORD("c1", "G2"), ORD("c2", "G1")], (guards("M"), ["G2"]))
S16 = [x if x["id"] != "mM" else me("mM", "M", "16_17", 1) for x in W2B]
case("16_17: the named guardian and the ward admit it", S16 + [ORD("c1", "G2"), ORD("c2", "M")], (guards("M"), ["G2"]))
case("16_17: the named and the displaced guardian admit it, the ward silent", S16 + [ORD("c1", "G2"), ORD("c2", "G1")], (guards("M"), ["G2"]))
case("16_17: the named and the displaced guardian, and the ward's attested refusal: not admitted",
     S16 + [ORD("c1", "G2"), ORD("c2", "G1"), ORD("c3", "M", True)], (guards("M"), ["G1"]))
case("16_17: the refusal and the named guardian and the ward's own attestation of the order: the ward's word then admits it",
     S16 + [ORD("c1", "G2"), ORD("c2", "M")], (guards("M"), ["G2"]))
case("a contest ends when the current guardian steps down", W2B + [ORD("c1", "G2"), SD], (isc, F))
case("a contest ends when every attestation that opened it is withdrawn", W2B + [ORD("c1", "G2"), A.court_withdraw("w1", "G2", "c1")], (isc, F))
case("a contest of the ward's own attestation, where they are 16_17, ends when it is withdrawn",
     S16 + [ORD("c2", "M"), A.court_withdraw("w2", "M", "c2")], (isc, F), (guards("M"), ["G1"]))
case("a stranger's attestation opens no contest", W2B + [ORD("c1", "G3")], (isc, F))
case("powers freeze while the contest stands: no new act of either guardian is admitted",
     W2B + [A.gcosign("c0", "G1", "b2"), ORD("c1", "G2")], (lambda S: A.power_admitted(S, "M", "G1", AS), F), (lambda S: A.power_admitted(S, "M", "G2", AS), F))
case("no contest: the guardian's act is admitted; a stranger's is not", G12 + [B1], (lambda S: A.power_admitted(S, "M", "G1", AS), T),
     (lambda S: A.power_admitted(S, "M", "G2", AS), F))
case("a contest ended by the order: the new guardian's acts are admitted", W2B + [ORD("c1", "G2"), ORD("c2", "M")], (lambda S: A.power_admitted(S, "M", "G2", AS), T))

# ---- 5. a guardian's co-signature (CC 3.4.13 Q1, Q7) -----------------------------------------------------------------------
import causal_kernel as CK  # noqa: E402
X = CK.row("x", "note", "M")
case("13_15 acts with no co-signature: not admitted", G12 + [B1, X], (cos("x", "M"), F))
case("13_15 acts with a live guardian's co-signature: admitted", G12 + [B1, X, A.gcosign("c1", "G1", "x")], (cos("x", "M"), T))
case("13_15: the co-signature of a key that is no guardian", G12 + [B1, X, A.gcosign("c1", "G3", "x")], (cos("x", "M"), F))
case("13_15: the co-signature of a guardian who had stepped down before it was signed",
     G12 + [B1, SD, X, A.gcosign("c1", "G1", "x", ("sd",))], (cos("x", "M"), F))
case("13_15: the co-signature of a guardian who steps down after it was signed stands",
     G12 + [B1, X, A.gcosign("c1", "G1", "x"), stepdown("sd", "G1", "M", "b1")], (cos("x", "M"), T))
U = [x if x["id"] != "mM" else me("mM", "M", "under_13", 1) for x in G12]
case("under_13 acts with no co-signature: not admitted", U + [B1, X], (cos("x", "M"), F))
case("under_13 acts with the co-signature: admitted", U + [B1, X, A.gcosign("c1", "G1", "x")], (cos("x", "M"), T))
case("16_17 acts alone", [x if x["id"] != "mM" else me("mM", "M", "16_17", 1) for x in G12] + [B1, X], (cos("x", "M"), T))
case("a person with no band on record is read as under_13: no co-signature, not admitted", [reg("M"), X], (cos("x", "M"), F))
case("a person with no band on record and a live guardian's co-signature: admitted (the text: \"only with a guardian's co-sign\")",
     [reg("M"), reg("G1"), prov("aG1", "G1", "adult", 1), B1, X, A.gcosign("c1", "G1", "x")], (cos("x", "M"), T))
case("an assured adult needs no co-signature", [reg("M"), prov("aM", "M", "adult", 1), X], (cos("x", "M"), T))
case("13_15 with no guardian and a co-signature of the only adult who signs: admitted by no one", G12 + [X, A.gcosign("c1", "G1", "x")], (cos("x", "M"), F))
TWO = G12 + [B1, bind("b2", "G2", "M", ("b1",)), A.gcosign("c2", "G1", "b2"), X]
case("two guardians: an ordinary act with one guardian's co-signature is admitted (ASKED 2.2)", TWO + [A.gcosign("c1", "G1", "x")], (cos("x", "M"), T), asked=True)
case("two guardians: a widening with one co-signature is not admitted", TWO + [A.gcosign("c1", "G1", "x")], (cos("x", "M", True), F))
case("two guardians: a widening with both", TWO + [A.gcosign("c1", "G1", "x"), A.gcosign("c3", "G2", "x")], (cos("x", "M", True), T))
case("two guardians: one tightens alone", TWO, (lambda S: A.protective_ok(S, "M", "G2", AS), T), (lambda S: A.protective_ok(S, "M", "G1", AS), T),
     (lambda S: A.protective_ok(S, "M", "G3", AS), F))
case("two guardians: one steps down, the other is the only one, and a widening needs that one", TWO + [stepdown("sd", "G1", "M", "b1"), A.gcosign("c1", "G2", "x")],
     (cos("x", "M", True), T), (guards("M"), ["G2"]))
case("two guardians: one steps down, and the one who left cannot widen alone", TWO + [stepdown("sd", "G1", "M", "b1"), A.gcosign("c1", "G1", "x")],
     (cos("x", "M", True), F))

# ---- 6. a minor in a public room (CC 3.4.13 Q5) -------------------------------------------------------------------------
PG = G12 + [B1]
case("a person placed in a minor band holds no seat of their own in a public room", PG, (lambda S: A.public_seat_ok(S, "M", AS), F))
case("an assured adult holds a public seat", PG, (lambda S: A.public_seat_ok(S, "G1", AS), T))
case("a person with no row: the text lists it open (ASKED 4.1)", [reg("Z")], (lambda S: A.public_seat_ok(S, "Z", AS), ASKED), asked=True)
case("what the minor says there is a row the guardian signs", PG, (lambda S: A.public_speech_ok(S, "M", "G1", AS), T))
case("the minor's own key does not sign it", PG, (lambda S: A.public_speech_ok(S, "M", "M", AS), F))
case("another adult who is no guardian of the minor does not sign for them", PG, (lambda S: A.public_speech_ok(S, "M", "G3", AS), F))
case("a guardian who stepped down no longer speaks for the minor", PG + [SD], (lambda S: A.public_speech_ok(S, "M", "G1", AS), F))
case("16_17 speaks in a public room only by the guardian's signature", [x if x["id"] != "mM" else me("mM", "M", "16_17", 1) for x in PG],
     (lambda S: A.public_seat_ok(S, "M", AS), F), (lambda S: A.public_speech_ok(S, "M", "G1", AS), T))
case("a row the room serves does not name the minor's key or carry the band",
     [], (lambda S: A.served_row_ok({"signer": "G1", "names_keys": ["G1"]}, "M"), T), (lambda S: A.served_row_ok({"signer": "G1", "names_keys": ["M"]}, "M"), F),
     (lambda S: A.served_row_ok({"signer": "G1", "band": "13_15"}, "M"), F), (lambda S: A.served_row_ok({"signer": "M"}, "M"), F))

# ---- 7. the gate on adult content (CC 3.4.11) -------------------------------------------------------------------------
case("general content is visible to everyone", [reg("R")], (gate("R", "general"), T))
case("adult content: an assured adult at the provider rung sees it", [prov("p1", "R", "adult", 1)], (gate("R", "adult"), T))
case("adult content: a government adult sees it", [gov("g1", "R", "adult", 1)], (gate("R", "adult"), T))
case("adult content: a reader with no entry is blocked", [reg("R")], (gate("R", "adult"), F))
case("adult content: a reader whose own declaration says adult is blocked", [me("s1", "R", "adult", 1)], (gate("R", "adult"), F))
case("adult content: a minor band is blocked, whatever the sub-band", [prov("p1", "R", "16_17", 1)], (gate("R", "adult"), F))
case("adult content: the coarse minor is blocked", [prov("p1", "R", "minor", 1)], (gate("R", "adult"), F))
case("adult content: an assured adult whose own declaration says 16_17 is blocked", [prov("p1", "R", "adult", 1), me("s1", "R", "16_17", 2)], (gate("R", "adult"), F))
case("adult content that asks a government level: a provider's adult does not open it", [prov("p1", "R", "adult", 1)], (gate("R", "adult", "government"), F))
case("adult content that asks a government level: a government's adult opens it", [gov("g1", "R", "adult", 1)], (gate("R", "adult", "government"), T))
case("adult content: the reader's assured adult is retracted: blocked", [prov("p1", "R", "adult", 1), A.retract("x1", "W1", "p1", 2)], (gate("R", "adult"), F))
case("a class the gate does not know is not opened", [prov("p1", "R", "adult", 1)], (gate("R", "weird"), F))

# ---- 8. what the text rules and must stay (CC 3.2, CC 4.5.13) ------------------------------------------------------------
DUTY = ST.found("g", "p1", ("p1", "p2", "p3"), duty_holders={"moderate": ("p1",)}, cosigners=("p2", "p3"))
dc = lambda S: A.duty_seat_counts(S, "p1", "moderate", "g", AS)
case("a moderator seat counts", [DUTY], (dc, T))
case("a moderator seat a person placed in a minor band took counts until the members recall it: no count reads an age entry",
     [DUTY, prov("p0", "p1", "13_15", 1)], (dc, T), (placed("p1"), T))
case("the same where the person's own declaration places them in 13_15", [DUTY, me("s1", "p1", "under_13", 1)], (dc, T))
case("the person's own node bars a duty seat where it holds a minor row and no assured adult row", [me("s1", "p1", "13_15", 1)],
     (lambda S: A.bars_duty_seat(S, "p1", AS), T))
case("a self declaration of adult lifts nothing", [me("s1", "p1", "13_15", 1), me("s2", "p1", "adult", 2)], (lambda S: A.bars_duty_seat(S, "p1", AS), T))
case("a retracted minor row still bars (\"live or retracted\")", [me("s1", "p1", "13_15", 1), A.retract("x1", "p1", "s1", 2)], (lambda S: A.bars_duty_seat(S, "p1", AS), T))
case("an assured adult row lifts the bar", [me("s1", "p1", "13_15", 1), prov("p1a", "p1", "adult", 2)], (lambda S: A.bars_duty_seat(S, "p1", AS), F))
case("a retracted assured adult row lifts nothing: the model reads a live one (ASKED 1.6)",
     [me("s1", "p1", "13_15", 1), prov("p1a", "p1", "adult", 2), A.retract("x1", "W1", "p1a", 3)], (lambda S: A.bars_duty_seat(S, "p1", AS), T), asked=True)
case("a person with no age row is not barred (\"A user with no age row takes ordinary `delegates_to` admission\")", [reg("p1")], (lambda S: A.bars_duty_seat(S, "p1", AS), F))
case("an assured adult row alone bars nothing", [prov("p1a", "p1", "adult", 2)], (lambda S: A.bars_duty_seat(S, "p1", AS), F))

SOURCES = ("seat.py", "window.py", "consent.py", "key_end.py")
READS_AGE = re.compile(r"band_of|placed_minor|\"age\"|'age'|age_band|bars_duty_seat|import age\b")


def source_reads_age():
    bad = []
    for f in SOURCES:
        p = os.path.join(HERE, f)
        if os.path.exists(p):
            for n, line in enumerate(open(p, encoding="utf-8"), 1):
                if READS_AGE.search(line.split("#")[0]) and "age_" not in line.split("band_of")[0][:0]:
                    bad.append("%s:%d" % (f, n))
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


def main():
    problems = []
    n_orders = 0
    for c in CASES:
        n_orders += len(orders(c[1]))
        bad = run_case(c)
        if bad:
            problems.append("%s: order %s gave %s, expected %s" % (c[0], bad[0][0], bad[0][1], bad[0][2]))
    src = source_reads_age()
    if src: problems.append("a count, a lock or a window reads an age entry: %s" % ", ".join(src))
    plants = sorted(set(PLANTS_ALL))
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
    print("  (%d cases show a question the text leaves open: AGE_BANDS.md section 6)" % asked)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), caught, len(plants)) if not problems else
          "RESULT: %d problems: %d cases, %d of %d planted breaks caught" % (len(problems), len(CASES), caught, len(plants)))
    return 1 if problems else 0


PLANTS_ALL = (
    # the band
    "self_raises", "self_outranks", "self_adult_lifts", "none_reads_adult", "levels_merged", "equal_level_minor_wins", "tie_older_band", "tie_highest_id",
    "tie_first_held", "tie_band_first_held", "oldest_row_stands", "retract_unread", "retract_any_signer", "expiry_read", "coarse_token_unread",
    "assessor_is_subject_ok", "assessor_unchecked", "self_any_signer", "self_per_key", "none_unguarded", "none_blocks",
    # an owner, a node
    "owner_band_unread", "owner_federation_only", "owner_kernel_unread",
    "announce_unread", "announce_owner_only",
    # guardians
    "guardian_adult_unread", "prior_unread", "addition_unchecked", "order_displaces_unread", "order_band_unread", "minor_word_counts_young",
    "order_named_alone", "refusal_unread", "contest_minor_unheard", "contest_ignores_order", "contest_ignores_stepdown", "freeze_unread",
    "guardian_none_admits", "guardian_of_adult", "steward_less_operates",
    # co-signature
    "cosign_any_signer", "cosign_now", "sixteen_needs_cosign", "thirteen_solo", "under13_solo", "widening_one", "protective_needs_all",
    # public room, gate
    "public_minor_seat", "public_none_ok", "public_any_signer", "serves_minor",
    "gate_none_opens", "gate_minor_opens", "gate_self_adult_opens", "gate_level_unread", "general_blocked",
    # what the text rules
    "count_reads_age", "bar_live_only", "bar_self_adult_lifts", "bar_unread", "t_unread",
)

if __name__ == "__main__":
    sys.exit(main())
