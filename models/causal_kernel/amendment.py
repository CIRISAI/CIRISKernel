"""
amendment.py: AN AGENT'S IDENTITY AMENDMENTS AND THE PROFILE CHAIN THEY DERIVE (CC 3.1.5, CC 2.7.11, CC 4.3). A
reference: from the rows a node holds that bear on one agent's profile, which `identity_amendment:v1` rows count,
why each other one does not, and the ordered digests of the chain they derive.

The text, at the Constitution's pin 13e13bf (constitution/part_3_the_namespace.md, part_2_the_grammar.md,
part_4_composition_governance.md, claims.tsv):

    the row             part_3 line 503 (`identity_amendment`): attester the agent's occurrence key, subject its
                        identity key; `amendment_digest` and `authorized_by` (the `deferral:response:approved:v1`
                        row, named in `refs`); part_2 lines 80-81 and 1125-1131 (members); CLM-identity-amendment-row
    admission           part_3 line 503: "the row waits until the cited response is held, and concludes nothing
                        unless that response's outcome is `approved` and its subject is this agent. It is not
                        counted unless the response's attester is, at the head the response names, the conferrer
                        of the agent's seat or the person holding its unscoped seat. An agent handed the answering
                        never is, and neither is a domain seat. Either failure is a reason on the held row,
                        `identity_amendment_unauthorized`, never a refusal." "An amendment whose `amendment_digest`
                        is not that digest concludes nothing, `amendment_digest_mismatch`; a response that carries
                        none equals no digest."
    the response        part_3 line 777 (`deferral:response:{outcome}`), part_4 line 372 (CC 4.3 Admission): it
                        names its head in `refs.head` and counts only where, at that head, its attester is the
                        conferrer or sits on a live chain from the conferrer bearing `resolve_deferral` or the
                        `resolve_deferral:{domain}` the request names (`deferral_response_unseated`); a seat
                        requiring a licence the attester does not hold concludes nothing
                        (`deferral_response_unlicensed`). part_4 line 370: "An approval that authorises an identity
                        amendment is not handed on: it is signed by the conferrer or by the person holding the
                        unscoped seat."
    the chain           part_3 line 503, part_2 lines 2020-2022 (CC 2.7.11 Profile, The base link): the base link
                        names no predecessor (`refs.prev`); each later link names the one before; two links that
                        name one predecessor both stay uncounted (`profile_contested`) and the expected digest is
                        that of the chain before them; with no base the template alone runs and no amendment counts
                        (`profile_unanchored`). The expected digest is SHA-256 over the deterministic encoding of
                        ["CEG-profile/2", d0, ..., dn]: this reference (and the crate) gives the ordered digests,
                        and the caller hashes.

The seat reading is not done here. Who the response's attester is over the agent's deferrals at the head the
response names is the seat lane's answer (the crate's `seat::deferral_seat_at`), given to this reference as a table:
`seats[head][key]` is one of (the law's scope `resolve_deferral`, and `resolve_deferral:{domain}`; ruled 2026-12-01)

    conferrer       the agent's steward, the holder of its live owner-binding at that head (CC 4.3: "An agent's
                    seat is conferred by its steward")
    unscoped        a person seated directly by the conferrer in the unscoped seat
    handed          on a live chain from the conferrer bearing the unscoped seat, not that person: an agent handed
                    the answering, or a further link
    domain:{d}      on a live chain bearing the domain seat {d} only
    (absent)        no seat over the agent's deferrals there

A head that is not a key of `seats` is not held: the amendment waits on it.

How this reference reads it, with the Constitution's rulings of 2026-12-01 on the fourteen points kernel lane k057
raised (each marked "ruled"):

1. The rows read are the amendments whose subject is the agent's identity key (`subject`; ruled: the identity key),
   and the responses they cite. Who signs an amendment (the agent's occurrence key), and an amendment missing
   `amendment_digest` or `authorized_by`, are the door's (a schema fault); here a missing one fails closed.
2. The checks, in the text's order; the first that fails gives the reason (ruled):
   1. the cited response is held, else the amendment waits on it (none cited: `identity_amendment_unauthorized`);
   2. it is an approved response about this agent, else `identity_amendment_unauthorized` (a cited row that is no
      such response included; ruled: "either failure");
   3. its attester's seat at the head it names (`refs.head`; ruled: no instant): a head not held waits; only
      `conferrer` and `unscoped` approve. A handed agent, a domain seat, a response naming no head (ruled:
      unseated), an unseated attester, and one whose seat row names a licensing authority it holds no licence from
      (`unlicensed`; never read for the conferrer, who answers under no seat row; ruled) are each
      `identity_amendment_unauthorized` on the amendment. The response keeps its own `deferral_response_unseated` or
      `deferral_response_unlicensed` on its own row: two rows, two reasons (ruled). This reference answers for the
      amendments only;
   4. the digest: the amendment's equals the response's, else `amendment_digest_mismatch` (a response with none
      equals no digest; ruled).
3. The chain over the authorised links: one base (no `prev`), and from it, link by link, the one authorised link
   naming the last. Two or more authorised links naming one predecessor are each `profile_contested` and the chain
   stops before them. Two or more bases are each `profile_contested`, the chain is empty and the agent runs its
   shipped template alone: not an empty chain's digest, and not `profile_unanchored` (ruled). No base: every
   authorised link is `profile_unanchored` and the chain is empty.
4. A link off the chain (ruled: no token): an authorised link whose predecessor is not held waits on it; one whose
   predecessor is held and not counted, or beyond a fork, is `detached`, not counted, with no reason.
5. The profile is `undecided` while a waiting amendment could join the chain or fork it: one whose `prev` is none or
   a counted link, other than the fork point already contested. It names the row to fetch (the least).

No instant is read and no arrival order: the answer is a function of the rows given, the agent and the seats.
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

A, B = "A", "B"                  # the agent asked about; another agent
S, P, G, D, X = "S", "P", "G", "D", "X"   # its steward, its unscoped person, an agent handed, a domain seat, no seat
MUT = set()                      # planted breaks, switched on by check_amendment.py (PLANTS)

APPROVERS = ("conferrer", "unscoped")
ROOT = ("root",)                 # the fork point of two bases


def amend(id, digest="d1", authorized_by=None, prev=None, subject=A):
    return {"id": id, "kind": "amendment", "subject": subject, "digest": digest, "authorized_by": authorized_by,
            "prev": prev}


def resp(id, signer=S, outcome="approved", digest="d1", head="h1", subject=A, domain=None, unlicensed=False):
    return {"id": id, "kind": "response", "signer": signer, "outcome": outcome, "subject": subject, "digest": digest,
            "head": head, "domain": domain, "unlicensed": unlicensed}


def other(id):
    return {"id": id, "kind": "other"}


# the seat lane's answer at two heads: at h1 P holds the unscoped seat; at h2 P's seat is withdrawn and X holds it
SEATS = {
    "h1": {S: "conferrer", P: "unscoped", G: "handed", D: "domain:medical"},
    "h2": {S: "conferrer", X: "unscoped", G: "handed", D: "domain:medical"},
}


def seat_of(seats, r):
    """The response's attester at the head it names: ("wait", head), or its class."""
    head = r["head"]
    if "not_at_head" in MUT and seats:
        head = max(seats)                       # read at the newest head held, not the one the response names
    if head is None:
        return "unseated"
    if head not in seats:
        return ("wait", head)
    c = seats[head].get(r["signer"])
    if c is None:
        return "unseated"
    if c.startswith("domain:"):
        return "domain" if r["domain"] == c[len("domain:"):] else "unseated"
    return c


def admit(a, by, agent, seats):
    """One amendment: ("authorised",), ("waits", id) or ("refused", reason). The checks in the text's order, the first
    that fails giving the reason (ruled 2026-12-01)."""
    rid = a["authorized_by"]
    if rid is None:
        return ("refused", "identity_amendment_unauthorized")
    r = by.get(rid)
    if r is None:                                              # 1. the cited response held
        return ("waits", rid)
    if (r["kind"] != "response" or (r["outcome"] != "approved" and "rejected_counts" not in MUT)
            or r["subject"] != agent):                         # 2. approved, about this agent
        return ("refused", "identity_amendment_unauthorized")
    if "digest_first" in MUT and (r["digest"] is None or r["digest"] != a["digest"]):
        return ("refused", "amendment_digest_mismatch")
    c = seat_of(seats, r)                                      # 3. the attester's seat at refs.head
    if isinstance(c, tuple):
        return ("waits", c[1])
    ok = APPROVERS + (("handed",) if "handed_approves" in MUT else ()) + (("domain",) if "domain_approves" in MUT
                                                                        else ())
    unlicensed = r["unlicensed"] and (c != "conferrer" or "conferrer_unlicensed" in MUT)         # the conferrer answers under no seat row
    if c not in ok or unlicensed:
        return ("refused", "identity_amendment_unauthorized")
    if "digest_unchecked" not in MUT and (r["digest"] is None or a["digest"] is None or r["digest"] != a["digest"]):
        return ("refused", "amendment_digest_mismatch")       # 4. the digest
    return ("authorised",)


def answer(rows, agent=A, seats=None):
    """{"rows": {id: answer}, "chain": [ids], "digests": [...], "state": ...} for `agent` over `rows`."""
    seats = SEATS if seats is None else seats
    by = {r["id"]: r for r in rows}
    mine = sorted((r for r in rows if r["kind"] == "amendment" and r["subject"] == agent), key=lambda r: r["id"])
    out = {a["id"]: admit(a, by, agent, seats) for a in mine}
    for a in mine:      # a link whose predecessor is not held waits on it (ruled 2026-12-01)
        if (out[a["id"]] == ("authorised",) and a["prev"] is not None and a["prev"] not in by
                and "prev_unheld_detached" not in MUT):
            out[a["id"]] = ("waits", a["prev"])
    auth = [a for a in mine if out[a["id"]] == ("authorised",)]
    kids = {}
    for a in auth:
        kids.setdefault(a["prev"], []).append(a)
    chain, fork = [], None
    bases = kids.get(None, [])
    if not bases:
        state = "unanchored"
    elif len(bases) > 1 and "fork_counts" not in MUT:
        state, fork = "contested", ROOT
    else:
        state = "anchored"
        chain.append(min(bases, key=lambda a: a["id"]))
        while True:
            nxt = kids.get(chain[-1]["id"], [])
            if not nxt:
                break
            if len(nxt) > 1 and "fork_counts" not in MUT:
                state, fork = "contested", chain[-1]["id"]
                break
            chain.append(min(nxt, key=lambda a: a["id"]))
    if "no_base_counts" in MUT and not bases and auth:
        state = "anchored"
        chain = [min(auth, key=lambda a: a["id"])]
    on = {a["id"] for a in chain}
    for a in auth:
        at_fork = fork is not None and (a["prev"] is None if fork == ROOT else a["prev"] == fork)
        if a["id"] in on:
            out[a["id"]] = ("counted",)
        elif state == "unanchored":
            out[a["id"]] = ("refused", "profile_unanchored")
        elif at_fork:
            out[a["id"]] = ("refused", "profile_contested")
        else:
            out[a["id"]] = ("detached",)
    # a waiting amendment that could join the chain or fork it leaves the profile undecided
    need = []
    for a in mine:
        st = out[a["id"]]
        if st[0] != "waits":
            continue
        p = a["prev"]
        if p is None:
            matters = fork != ROOT
        else:
            matters = p in on and p != fork
        if matters:
            need.append(st[1])
    if need:
        state = ("undecided", min(need))
    return {"rows": out, "chain": [a["id"] for a in chain], "digests": [a["digest"] for a in chain],
            "state": state}


# name, about, rows, params, expected (state, chain, {id: answer} for the rows named)
def _c(name, about, rows, state, chain, want, **params):
    return (name, about, rows, params, (state, chain, want))


Ok, Re = ("counted",), (lambda w: ("refused", w))
UN, MM = "identity_amendment_unauthorized", "amendment_digest_mismatch"
PC, PU = "profile_contested", "profile_unanchored"

CASES = [
    _c("none", "no amendment: no base, the template alone", [], "unanchored", [], {}),
    _c("base_by_steward", "a base approved by the conferrer counts",
       [resp("r1"), amend("a1", authorized_by="r1")], "anchored", ["a1"], {"a1": Ok}),
    _c("base_by_unscoped_person", "a base approved by the person in the unscoped seat counts",
       [resp("r1", signer=P), amend("a1", authorized_by="r1")], "anchored", ["a1"], {"a1": Ok}),
    _c("chain_of_three", "each link names the one before",
       [resp("r1"), resp("r2", digest="d2"), resp("r3", signer=P, digest="d3"), amend("a1", authorized_by="r1"),
        amend("a2", digest="d2", authorized_by="r2", prev="a1"), amend("a3", digest="d3", authorized_by="r3",
                                                                       prev="a2")],
       "anchored", ["a1", "a2", "a3"], {"a1": Ok, "a2": Ok, "a3": Ok}),
    _c("handed_agent", "an agent handed the answering never authorises an amendment",
       [resp("r1", signer=G), amend("a1", authorized_by="r1")], "unanchored", [], {"a1": Re(UN)}),
    _c("domain_seat", "a domain seat never authorises an amendment, even on a request in its domain",
       [resp("r1", signer=D, domain="medical"), amend("a1", authorized_by="r1")], "unanchored", [], {"a1": Re(UN)}),
    _c("domain_seat_other_domain", "a domain seat answering outside its domain is unseated",
       [resp("r1", signer=D, domain="legal"), amend("a1", authorized_by="r1")], "unanchored", [], {"a1": Re(UN)}),
    _c("domain_seat_no_domain", "a domain seat answering a request naming no domain is unseated",
       [resp("r1", signer=D), amend("a1", authorized_by="r1")], "unanchored", [], {"a1": Re(UN)}),
    _c("unseated_signer", "a key with no seat over the agent's deferrals concludes nothing",
       [resp("r1", signer=X), amend("a1", authorized_by="r1")], "unanchored", [], {"a1": Re(UN)}),
    _c("unseated_at_its_head", "the person was seated at h1, not at h2: a response naming h2 is unseated",
       [resp("r1", signer=P, head="h2"), amend("a1", authorized_by="r1")], "unanchored", [], {"a1": Re(UN)}),
    _c("seated_at_its_head_only", "X holds the unscoped seat at h2 only: its response naming h2 counts",
       [resp("r1", signer=X, head="h2"), amend("a1", authorized_by="r1")], "anchored", ["a1"], {"a1": Ok}),
    _c("earlier_head_holds", "P's response naming h1 counts though P is unseated at h2",
       [resp("r1", signer=P, head="h1"), amend("a1", authorized_by="r1")], "anchored", ["a1"], {"a1": Ok}),
    _c("no_head", "a response naming no head is judged at none: unseated, and the amendment unauthorised",
       [resp("r1", head=None), amend("a1", authorized_by="r1")], "unanchored", [], {"a1": Re(UN)}),
    _c("unlicensed", "a response whose seat row names a licence its attester lacks: the amendment is unauthorised",
       [resp("r1", signer=P, unlicensed=True), amend("a1", authorized_by="r1")], "unanchored", [], {"a1": Re(UN)}),
    _c("conferrer_never_unlicensed", "the conferrer answers under no seat row: a licence is never read for it",
       [resp("r1", unlicensed=True), amend("a1", authorized_by="r1")], "anchored", ["a1"], {"a1": Ok}),
    _c("unauthorised_before_mismatch", "the seat is checked before the digest: an agent handed the answering, "
       "approving another digest, is unauthorised",
       [resp("r1", signer=G, digest="d2"), amend("a1", authorized_by="r1")], "unanchored", [], {"a1": Re(UN)}),
    _c("mismatch_waits_head", "the seat is checked before the digest: a head not held is waited on first",
       [resp("r1", head="h9", digest="d2"), amend("a1", authorized_by="r1")], ("undecided", "h9"), [],
       {"a1": ("waits", "h9")}),
    _c("rejected", "a rejection authorises nothing",
       [resp("r1", outcome="rejected"), amend("a1", authorized_by="r1")], "unanchored", [], {"a1": Re(UN)}),
    _c("other_subject", "a response about another agent authorises nothing for this one",
       [resp("r1", subject=B), amend("a1", authorized_by="r1")], "unanchored", [], {"a1": Re(UN)}),
    _c("digest_mismatch", "the amendment's digest is not the approved one",
       [resp("r1", digest="d2"), amend("a1", authorized_by="r1")], "unanchored", [], {"a1": Re(MM)}),
    _c("response_no_digest", "a response carrying no digest equals no digest",
       [resp("r1", digest=None), amend("a1", authorized_by="r1")], "unanchored", [], {"a1": Re(MM)}),
    _c("no_authorized_by", "an amendment naming no response is unauthorised",
       [amend("a1")], "unanchored", [], {"a1": Re(UN)}),
    _c("cites_a_non_response", "an amendment citing a row that is not a response is unauthorised",
       [other("o1"), amend("a1", authorized_by="o1")], "unanchored", [], {"a1": Re(UN)}),
    _c("waits_response", "the cited response is not held: the amendment waits, the profile with it",
       [amend("a1", authorized_by="r1")], ("undecided", "r1"), [], {"a1": ("waits", "r1")}),
    _c("waits_head", "the head the response names is not held: the amendment waits on it",
       [resp("r1", head="h9"), amend("a1", authorized_by="r1")], ("undecided", "h9"), [], {"a1": ("waits", "h9")}),
    _c("rejected_waits_nothing", "a rejection concludes nothing whatever its head: no wait",
       [resp("r1", outcome="rejected", head="h9"), amend("a1", authorized_by="r1")], "unanchored", [],
       {"a1": Re(UN)}),
    _c("no_base", "an authorised link naming a held row that is no link, with no base: unanchored, none counted",
       [other("o1"), resp("r1"), amend("a2", authorized_by="r1", prev="o1")], "unanchored", [], {"a2": Re(PU)}),
    _c("prev_not_held", "an authorised link whose predecessor is not held waits on it",
       [resp("r1"), resp("r2", digest="d2"), amend("a1", authorized_by="r1"),
        amend("a3", digest="d2", authorized_by="r2", prev="a2")], "anchored", ["a1"],
       {"a1": Ok, "a3": ("waits", "a2")}),
    _c("base_unauthorised", "the base is unauthorised: the next link is unanchored",
       [resp("r1", signer=G), resp("r2", digest="d2"), amend("a1", authorized_by="r1"),
        amend("a2", digest="d2", authorized_by="r2", prev="a1")], "unanchored", [], {"a1": Re(UN), "a2": Re(PU)}),
    _c("fork", "two links name one predecessor: both uncounted, the chain stops before them",
       [resp("r1"), resp("r2", digest="d2"), resp("r3", digest="d3"), amend("a1", authorized_by="r1"),
        amend("a2", digest="d2", authorized_by="r2", prev="a1"), amend("a3", digest="d3", authorized_by="r3",
                                                                       prev="a1")],
       "contested", ["a1"], {"a1": Ok, "a2": Re(PC), "a3": Re(PC)}),
    _c("beyond_fork", "a link beyond a fork is not counted",
       [resp("r1"), resp("r2", digest="d2"), resp("r3", digest="d3"), resp("r4", digest="d4"),
        amend("a1", authorized_by="r1"), amend("a2", digest="d2", authorized_by="r2", prev="a1"),
        amend("a3", digest="d3", authorized_by="r3", prev="a1"), amend("a4", digest="d4", authorized_by="r4",
                                                                       prev="a2")],
       "contested", ["a1"], {"a1": Ok, "a2": Re(PC), "a3": Re(PC), "a4": ("detached",)}),
    _c("fork_one_unauthorised", "a fork whose other side is unauthorised is no fork",
       [resp("r1"), resp("r2", digest="d2"), resp("r3", signer=G, digest="d3"), amend("a1", authorized_by="r1"),
        amend("a2", digest="d2", authorized_by="r2", prev="a1"), amend("a3", digest="d3", authorized_by="r3",
                                                                       prev="a1")],
       "anchored", ["a1", "a2"], {"a1": Ok, "a2": Ok, "a3": Re(UN)}),
    _c("two_bases", "two bases: both contested, nothing counted",
       [resp("r1"), resp("r2", digest="d2"), amend("a1", authorized_by="r1"),
        amend("a2", digest="d2", authorized_by="r2")], "contested", [], {"a1": Re(PC), "a2": Re(PC)}),
    _c("detached", "a link naming an unauthorised predecessor is off the chain",
       [resp("r1"), resp("r2", signer=X, digest="d2"), resp("r3", digest="d3"), amend("a1", authorized_by="r1"),
        amend("a2", digest="d2", authorized_by="r2", prev="a1"), amend("a3", digest="d3", authorized_by="r3",
                                                                       prev="a2")],
       "anchored", ["a1"], {"a1": Ok, "a2": Re(UN), "a3": ("detached",)}),
    _c("wait_could_fork", "a waiting link naming a counted link leaves the profile undecided",
       [resp("r1"), resp("r2", digest="d2"), amend("a1", authorized_by="r1"),
        amend("a2", digest="d2", authorized_by="r2", prev="a1"), amend("a3", digest="d3", authorized_by="r9",
                                                                       prev="a1")],
       ("undecided", "r9"), ["a1", "a2"], {"a1": Ok, "a2": Ok, "a3": ("waits", "r9")}),
    _c("wait_off_chain", "a waiting link naming no counted link changes nothing",
       [resp("r1"), amend("a1", authorized_by="r1"), amend("a3", digest="d3", authorized_by="r9", prev="zz")],
       "anchored", ["a1"], {"a1": Ok, "a3": ("waits", "r9")}),
    _c("wait_at_contested_fork", "a waiting third link at a fork already contested changes nothing",
       [resp("r1"), resp("r2", digest="d2"), resp("r3", digest="d3"), amend("a1", authorized_by="r1"),
        amend("a2", digest="d2", authorized_by="r2", prev="a1"), amend("a3", digest="d3", authorized_by="r3",
                                                                       prev="a1"),
        amend("a4", digest="d4", authorized_by="r9", prev="a1")],
       "contested", ["a1"], {"a2": Re(PC), "a3": Re(PC), "a4": ("waits", "r9")}),
    _c("other_agent_ignored", "another agent's amendment is not read",
       [resp("r1"), amend("a1", authorized_by="r1"), amend("b1", authorized_by="r1", subject=B)],
       "anchored", ["a1"], {"a1": Ok}),
]


def check_cases():
    """Every case: the reference gives the hand-written answer, in reversed and rotated orders."""
    problems = []
    for name, about, rows, params, (state, chain, want) in CASES:
        got = answer(rows, **params)
        if got["state"] != state or got["chain"] != chain:
            problems.append("%s: expected %s %s, reference %s %s" % (name, state, chain, got["state"], got["chain"]))
        for i, w in want.items():
            if got["rows"].get(i) != w:
                problems.append("%s: %s expected %s, reference %s" % (name, i, w, got["rows"].get(i)))
        for o in (list(reversed(rows)), rows[1:] + rows[:1]):
            if answer(o, **params) != got:
                problems.append("%s: order differs" % name)
    return len(CASES), problems


def enc(a):
    """An answer as the fixture writes it."""
    st = a["state"]
    return {"state": st if isinstance(st, str) else st[0], "fetch": None if isinstance(st, str) else st[1],
            "chain": a["chain"], "digests": a["digests"],
            "rows": {i: {"answer": v[0], "why": v[1] if len(v) > 1 else None} for i, v in sorted(a["rows"].items())}}


ROW = ("kind amendment | response | other. amendment: subject (its identity key), digest (amendment_digest, or "
       "null), authorized_by (the response it cites, or null), prev (refs.prev, or null). response: signer, "
       "outcome approved | rejected, subject (the deferring party), digest (amendment_digest, or null), head "
       "(refs.head, or null), domain (the request's domain, lowercase, or null), unlicensed (the caller's licence "
       "reading: the seat requires a licence the signer does not hold at the head)")
SEAT_NOTE = ("seats: per held head, per key, who the key is over the agent's deferrals there (the seat lane's "
             "seat::deferral_seat_at): conferrer | unscoped | handed | domain:{d}; a key absent holds no seat; a "
             "head absent is not held")
ANSWER = ("state anchored | unanchored | contested | undecided (fetch: the row to fetch); chain: the counted "
          "links in order; digests: theirs, d0 first, the caller hashes [\"CEG-profile/2\", d0, ..., dn]; rows: per "
          "amendment of the agent, answer counted | refused (why) | waits (why: the row it waits on) | detached")


def fixture():
    """The case table as the crate's tests/amendment.rs replays it."""
    _, problems = check_cases()
    assert not problems, problems
    cases = []
    for name, about, rows, params, _ in CASES:
        cases.append({"name": name, "about": about, "rows": rows, "agent": params.get("agent", A),
                      "seats": params.get("seats", SEATS), "answer": enc(answer(rows, **params))})
    return {"about": "an agent's identity amendments and the profile chain they derive (CC 3.1.5, CC 2.7.11, "
                     "CC 4.3), at the Constitution's pin 13e13bf, with the fail-closed readings amendment.py "
                     "states. Generated from models/causal_kernel/amendment.py; checked by check_amendment.py",
            "roles": {A: "the agent asked about", B: "another agent", S: "its steward (the conferrer)",
                      P: "the person in its unscoped seat at h1", G: "an agent handed the answering",
                      D: "a domain seat (medical)", X: "no seat at h1; the unscoped seat at h2"},
            "row": ROW, "seats": SEAT_NOTE, "answer": ANSWER, "cases": cases}


def main():
    n, problems = check_cases()
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases" % ("ok" if not problems else "%d problems" % len(problems), n))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
