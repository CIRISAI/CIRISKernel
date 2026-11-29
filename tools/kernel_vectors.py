#!/usr/bin/env python3
"""
kernel_vectors.py: write the neutral case files of crates/ciris-kernel/VECTORS.md ("ciris-kernel-cases/1"), the
input CIRISVerify's minter reads to mint signed vectors, from the Python models' own cases.

    python3 -I tools/kernel_vectors.py           write crates/ciris-kernel/tests/vectors/<set>.json
    python3 -I tools/kernel_vectors.py --check   regenerate in memory and exit 1 if a committed file differs

Each case is a model check's own case (models/causal_kernel/check_*.py), taken by its name. For each one:

1. forward: its model rows are written as wire rows in the neutral form, by crates/ciris-kernel/WIRE_MAP.md (the
   family, the dimension, the payload members, refs by role, one statement per voice);
2. present: the neutral form alone (no model field) is read back into the rows a store presents to the crate, by
   the same map;
3. the model's own answer function runs over the presented rows, under every choice of a counted row's presented
   signer (G2: no rule may read it), and must equal both the model's answer over the case's own rows and the
   check's stated expectation. Any difference fails the tool: the case is not emitted.

The expected answers in the files are the model's, computed in step 3, never typed in. A case that cannot be written
on the wire as it stands is not here (the STOPPED list) or is replaced by the same situation in a shape that can (the
REPLACED list, marked in the case's `source`); nothing in a case is adjusted to fit.
"""
import importlib
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MODELS = os.path.join(ROOT, "models", "causal_kernel")
OUT = os.path.join(ROOT, "crates", "ciris-kernel", "tests", "vectors")
sys.dont_write_bytecode = True
sys.path.insert(0, MODELS)
import seat as ST  # noqa: E402

CK = ST.CK
FORM = "ciris-kernel-cases/1"
CONSTITUTION = "CIRISConstitution rc23-next d5d42bf"
DAY_MS = 86400000

# ---- the cases of the "seats" set -------------------------------------------------------------------------------
# (vector number, id, check module, case name)
SEATS = [
    (1, "seat.duty.three_founders", "check_duty_seats",
     "three founders: each listed signer a member; A holds moderate and review, B moderate, C no duty"),
    (2, "seat.duty.one_founder", "check_duty_seats", "one founder"),
    (11, "seat.agent.seated_no_member", "check_agent_seat", "an agent seated: on the roster, no member"),
    (12, "seat.agent.no_voice", "check_agent_seat",
     "three persons and an agent: one person and the agent sign an admission, one voice of three, and nothing is "
     "admitted"),
    (14, "seat.dissolved.concluded", "check_acts", "a concluded dissolution"),
    (15, "seat.readmit.voice", "check_readmit",
     "a re-admitted member is a voice: of six, X admitted by A, B, C and D (4 of 6) is seated"),
    (16, "seat.readmit.leaver_out_of_base", "check_readmit",
     "without the re-admission, the leaver is out of the base: of four, X admitted by A and B (2 of the 3 left) is "
     "seated"),
]
# Replacements: the same situation over a founding record with a `duty_holders` map (F3's shape), where the case's
# own founding row (scope `duty`, no map: the older presentation) has no wire form. (number, id, module, old case)
REPLACED = [
    (3, "seat.duty.r3_conferral_on_non_member", "check_duty_seats",
     "a conferral on a key that is not a member seats nobody"),
    (4, "seat.duty.r4_widening_after_conferral", "check_duty_seats",
     "the widening lands after the conferral and its acceptance: the seat stands with no further row"),
    (5, "seat.duty.r5_resignation_ends_duty_seats", "check_duty_seats",
     "a member's resignation ends its duty seats, with no withdrawal of each offer"),
    (6, "seat.duty.r6_removal_ends_duty_seats", "check_duty_seats", "a counted removal from the roster ends them"),
    (7, "seat.duty.r7_no_revival", "check_duty_seats",
     "no revival: admitted again after its resignation, the key is a member and the old conferral does not seat it"),
]
# Cases 8 to 10 and 13 of VECTORS.md are not emitted (cases 3 to 7 are replaced, above).
STOPPED = {
    8: "a seat row of scope `holder` stands for the accord, whose roster is a genesis bundle (an object), and the "
       "check concludes every row by fiat; the replacement (ROOT_CASES) waits on a wire form for the root seat",
    9: "the same", 10: "the same",
    13: "waits on CC: a private room's founding record is signed by room keys, and a group:roster first version "
        "carries no refs, so it cannot name its proposer's voice head (the 0.5.0 ruling's one refs.also.voice); the "
        "model case gives no voice any key roster and no room key a person",
}
# The crate test that replays the same model case, where one does.
REPLAY = {
    "check_duty_seats": "tests/seat.rs (kernel_fixtures.py writes check_duty_seats.py's cases into the seat fixture)",
    "check_agent_seat": "tests/seat.rs (kernel_fixtures.py writes check_agent_seat.py's cases into the seat fixture)",
    "check_readmit": "tests/seat.rs (kernel_fixtures.py writes check_readmit.py's cases into the seat fixture)",
    "check_acts": "tests/acts.rs::dissolved_replay (the acts fixture's `dissolved` list)",
}


# ---- the model side ------------------------------------------------------------------------------------------------
def model_case(module, name):
    M = importlib.import_module(module)
    if module == "check_acts":
        hit = [c for c in M.DISSOLVED if c[0] == name]
    else:
        hit = [c for c in M.CASES if c[0] == name]
    if len(hit) != 1:
        raise SystemExit("kernel_vectors: %s: case %r found %d times" % (module, name, len(hit)))
    return M, hit[0]


def model_answer(M, module, case, rows):
    """The check's own answer function over `rows`, in the shape of the check's expectation."""
    if module in ("check_duty_seats", "check_readmit"):
        return M.answers(rows, case[2])
    if module == "check_agent_seat":
        return M.answers((case[0], rows) + tuple(case[2:]))
    if module == "check_acts":
        return M.dissolved(rows)
    raise SystemExit("kernel_vectors: no answer function for %s" % module)


def stated(M, module, case):
    if module in ("check_duty_seats", "check_readmit"):
        return [x for _, _, x in case[2]]
    if module == "check_agent_seat":
        return M.want(case)
    if module == "check_acts":
        return case[2]


# ---- forward: model rows to the neutral form ----------------------------------------------------------------------
def ms(n):
    return {"$ms": n}


def ident(k):
    return {"$identity": k}


def iset(ks):
    return {"$set": [ident(k) for k in sorted(ks)]}


def ref(label, kind="row"):
    return {"label": label, "id": kind}


def refset(labels):
    return [ref(x) for x in sorted(labels)]


def is_founding(r):
    return r["kind"] == "offer" and r.get("obj") == r["id"] and r.get("conf") == "self"


def up(by, i, seen=None):
    """The ids in row i's past, through what each names."""
    seen = set() if seen is None else seen
    for n in by.get(i, {}).get("names", ()):
        if n not in seen:
            seen.add(n)
            up(by, n, seen)
    return seen


def forward(module, case, rows):
    """The neutral case for the model rows `rows` (in their causal order)."""
    by = {r["id"]: r for r in rows}
    out_rows, stmts, keys = {}, [], set()
    agents = set()
    found = next(r for r in rows if is_founding(r))
    gname = found["id"]
    gkind = found.get("group_kind", "community")
    t = [0]

    def now():
        t[0] += 1000
        return t[0]

    def emit(label, row, voices):
        out_rows[label] = row
        for k in voices:
            keys.add(k)
            stmts.append({"of": label, "key": k, "as": "self"})

    def record_payload(r, version, at):
        members = [{"key": ident(k), "joined_at": ms(found_at)} for k in sorted(found["to"])]
        p = {"group_kind": gkind, "group": {"$group": gname}, "name": gname, "version": version,
             "members": {"$set": members}, "founded_at": ms(found_at),
             "consensus_protocol": found.get("consensus_protocol", ST.DEFAULT_PROTOCOL), "asserted_at": ms(at)}
        if version == 1:
            p["nonce"] = {"$fill": {"byte": 7, "len": 32}}
            dh = dict(r.get("duty_holders") or ())
            if dh:
                p["duty_holders"] = {d: iset(ks) for d, ks in sorted(dh.items())}
            if r.get("duties"):
                p["policy"] = {"duties": {"$seq": list(r["duties"])}}
            if r.get("membership"):
                p["membership"] = r["membership"]
        if r.get("dissolved_at") is not None:
            p["dissolved_at"] = ms(r["dissolved_at"])
        return p

    found_at = None
    for r in rows:
        heads = tuple(r.get("head") or ())
        others = tuple(n for n in r.get("names", ()) if n not in heads)
        voices = (r["signer"],) + tuple(r.get("cosigners", ()))
        if is_founding(r):
            if r.get("scope") not in ("member",):
                raise SystemExit("kernel_vectors: %s: a founding row of scope %r has no wire form" % (r["id"], r["scope"]))
            found_at = now()
            emit(r["id"], {"row_type": "scores", "family": "group:roster", "sub": {"$group": gname},
                           "authorship": "counted", "payload": record_payload(r, 1, found_at)}, voices)
        elif r["kind"] == "offer" and r.get("conf") == "group" and r.get("scope") in ("member", "agent") \
                and r.get("obj") == gname and r.get("policy") == "community_invite":
            (k,) = r["to"]
            if r["scope"] == "agent":
                agents.add(k)
            refs = {"head": ref(heads[0])}
            if heads[1:]:
                refs["further_heads"] = refset(heads[1:])
            cites = list(others)
            vs = tuple(v for v in voices if v != k)
            if k in voices:                                   # the joiner's yes: its proposal and acceptance (G7)
                p, a = "prop." + r["id"], "acc." + r["id"]
                emit(p, {"row_type": "scores", "family": "membership:.stage", "dimension": "membership:proposal:v1",
                         "sub": ident(k), "authorship": "authored", "author": vs[0],
                         "payload": {"group_kind": gkind, "group": {"$group": gname},
                                     "subject_key_ids": iset([k]), "asserted_at": ms(now()),
                                     "expires_at": ms(t[0] + 30 * DAY_MS)},
                         "refs": dict(refs)}, (vs[0],))
                # a returning member's acceptance cites the end of its own last stay (the ruling): its consent to a
                # new stay follows its own end in what it signs
                past = up(by, r["id"])
                ends = [e for e in past if e in by and (
                    (by[e]["kind"] == "withdraw" and by[e]["signer"] == k)
                    or (by[e]["kind"] == "unseat" and k in by[e].get("to", ())))]
                last = [e for e in ends if not any(e in up(by, o) for o in ends if o != e)]
                arefs = {"answers": ref(p)}
                if last:
                    arefs["also"] = {"cites": refset(last)}
                emit(a, {"row_type": "scores", "family": "membership:.stage", "dimension": "membership:acceptance:v1",
                         "sub": ident(k), "authorship": "authored", "author": k,
                         "payload": {"group_kind": gkind, "group": {"$group": gname}, "asserted_at": ms(now())},
                         "refs": arefs}, (k,))
                cites.append(a)
            if cites:
                refs["also"] = {"cites": refset(cites)}
            at = now()
            emit(r["id"], {"row_type": "scores", "family": "membership:.stage", "dimension": "membership:widening:v1",
                           "sub": ident(k), "authorship": "counted",
                           "payload": {"group_kind": gkind, "group": {"$group": gname}, "member": ident(k),
                                       "joined_at": ms(at), "effective_at": ms(at), "asserted_at": ms(at)},
                           "refs": refs}, vs)
        elif r["kind"] == "offer" and r.get("conf") == "group" and r.get("policy") == "duty_confer" and r.get("obj") == gname:
            (k,) = r["to"]
            refs = {"head": ref(heads[0])}
            if heads[1:]:
                refs["further_heads"] = refset(heads[1:])
            if others:
                refs["also"] = {"cites": refset(others)}
            emit(r["id"], {"row_type": "delegates_to", "family": "self:delegates_to", "sub": ident(k),
                           "authorship": "counted",
                           "payload": {"scope": {"$set": [r["scope"]]}, "cohort_scope": "community",
                                       "community_id": {"$group": gname}, "asserted_at": ms(now())},
                           "refs": refs}, tuple(v for v in voices if v != k))
            if k in voices:                                   # the delegate's yes: its acceptance of the grant
                emit("acc." + r["id"], {"row_type": "scores", "family": "membership:.stage",
                                        "dimension": "membership:acceptance:v1", "sub": ident(k),
                                        "authorship": "authored", "author": k,
                                        "payload": {"asserted_at": ms(now())}, "refs": {"answers": ref(r["id"])}}, (k,))
        elif r["kind"] == "accept" and r.get("of") in by:
            emit(r["id"], {"row_type": "scores", "family": "membership:.stage", "dimension": "membership:acceptance:v1",
                           "sub": ident(r["signer"]), "authorship": "authored", "author": r["signer"],
                           "payload": {"asserted_at": ms(now())}, "refs": {"answers": ref(r["of"])}}, (r["signer"],))
        elif r["kind"] == "unseat" and r.get("conf") == "group" and r.get("scope") == "member" and r.get("obj") == gname:
            (k,) = r["to"]
            refs = {"head": ref(heads[0])}
            if heads[1:]:
                refs["further_heads"] = refset(heads[1:])
            if others:
                refs["also"] = {"cites": refset(others)}
            at = now()
            emit(r["id"], {"row_type": "scores", "family": "membership:.stage", "dimension": "membership:removal:v1",
                           "sub": ident(k), "authorship": "counted",
                           "payload": {"group_kind": gkind, "group": {"$group": gname}, "member": ident(k),
                                       "removed_at": ms(at), "effective_at": ms(at), "asserted_at": ms(at)},
                           "refs": refs}, voices)
        elif r["kind"] == "withdraw" and by.get(r["target"], {}).get("kind") == "offer" \
                and by[r["target"]].get("conf") == "group" and r["signer"] in by[r["target"]]["to"]:
            # a member's resignation: it names the newest counted change it acts from and no target (G9)
            hs = [n for n in r["names"] if n != r["target"] and by.get(n, {}).get("conf") == "group"]
            newest = [n for n in hs if not any(n in up(by, o) for o in hs if o != n)]
            if len(newest) != 1:
                raise SystemExit("kernel_vectors: %s: a resignation needs one newest head" % r["id"])
            rest = [n for n in r["names"] if n not in newest and n != r["target"]]
            refs = {"head": ref(newest[0])}
            if rest:
                refs["also"] = {"cites": refset(rest)}
            emit(r["id"], {"row_type": "scores", "family": "membership:.stage", "dimension": "membership:resignation:v1",
                           "sub": ident(r["signer"]), "authorship": "authored", "author": r["signer"],
                           "payload": {"group_kind": gkind, "group": {"$group": gname}, "member": ident(r["signer"]),
                                       "asserted_at": ms(now())}, "refs": refs}, (r["signer"],))
        elif r["kind"] == "offer" and r.get("conf") == "group" and r.get("scope") == "record" and r.get("obj") == gname:
            if r.get("to"):
                raise SystemExit("kernel_vectors: %s: a record change seating keys is not written here" % r["id"])
            refs = {"head": ref(heads[0])}
            if heads[1:]:
                refs["further_heads"] = refset(heads[1:])
            if others:
                refs["also"] = {"cites": refset(others)}
            emit(r["id"], {"row_type": "scores", "family": "group:roster", "sub": {"$group": gname},
                           "authorship": "counted", "payload": record_payload(r, 2, now()), "refs": refs}, voices)
        elif r["kind"] == "withdraw" and is_founding(by.get(r["target"], {})):
            if r.get("scope"):
                raise SystemExit("kernel_vectors: %s: a lay-down's scope has no payload member yet (N2)" % r["id"])
            emit(r["id"], {"row_type": "withdraws", "family": "group:roster", "sub": {"$group": gname},
                           "authorship": "authored", "author": r["signer"], "payload": {"asserted_at": ms(now())},
                           "refs": {"head": ref(r["target"]), "target": ref(r["target"])}}, (r["signer"],))
        elif r["kind"] == "offer" and r.get("scope") == "registered" and r.get("conf") == "self":
            (k,) = r["to"]
            idt = list(r.get("identity") or ("user",))
            if "agent" in idt:
                agents.add(k)
            emit(r["id"], {"row_type": "scores", "family": "key:record", "sub": ident(k), "authorship": "authored",
                           "author": k, "payload": dict({"key": {"$cose_key": k}, "identity_type": {"$set": idt},
                                                         "asserted_at": ms(now())},
                                                        **({"valid_until": ms(90 * DAY_MS)} if "agent" in idt else {}))},
                 (k,))
        elif r["kind"] == "offer" and r.get("scope") == "owner" and r.get("conf") == "self":
            (owner,) = r["to"]
            node = r["obj"]
            if set(voices) != {owner, node}:
                raise SystemExit("kernel_vectors: %s: an owner binding signed by other keys" % r["id"])
            agentish = node in agents
            emit(r["id"], {"row_type": "delegates_to", "family": "ownership:.relation:.target_kind:.version",
                           "dimension": "ownership:responsible_party:%s:v1" % ("agent" if agentish else "node"),
                           "sub": ident(node), "authorship": "authored", "author": owner,
                           "payload": {"delegation_purpose": "owner_binding", "cohort_scope": "self",
                                       "asserted_at": ms(now())}}, (owner, node))
        else:
            raise SystemExit("kernel_vectors: %s: no wire form written for this row (%s)" % (r["id"], r["kind"]))

    rec = {r["to"][0]: r["id"] for r in rows if r["kind"] == "offer" and r.get("scope") == "registered"}
    names = sorted(keys)
    key_list = []
    for n, k in enumerate(names, 1):
        key_list.append({"name": k, "seed": n, "identity": k,
                         "identity_type": ["agent"] if k in agents else ["user"], "kind": "genesis",
                         "records": [rec[k]] if k in rec else "minter_supplies"})
    placement = {"groups": {gname: {"founding": {"group_kind": gkind, "first_members": sorted(found["to"]),
                                                  "founded_at": ms(1000), "nonce": {"$fill": {"byte": 7, "len": 32}}}}}}
    return {"keys": key_list, "placement": placement, "rows": out_rows, "statements": stmts,
            "reader": {"identity": None}}


# ---- present: the neutral form to the rows a store presents (WIRE_MAP.md); reads no model field ------------------
def flat_refs(refs):
    out = []
    for role in ("head", "prev", "answers", "target"):
        if role in (refs or {}):
            out.append(refs[role]["label"])
    for role in ("further_heads", "further_prev", "trusted_through"):
        out += [x["label"] for x in (refs or {}).get(role, ())]
    for role, xs in sorted((refs or {}).get("also", {}).items()):
        out += [x["label"] for x in xs]
    return tuple(dict.fromkeys(out))


def neutral_past(neutral, label, seen=None):
    seen = set() if seen is None else seen
    for n in flat_refs(neutral["rows"][label].get("refs")):
        if n not in seen:
            seen.add(n)
            neutral_past(neutral, n, seen)
    return seen


def stay_acceptance(neutral, member, head):
    """The G9 bridge's target: the member's own acceptance of the stay standing at `head` (the newest widening of the
    member at or behind the head, with no end of the member between it and the head)."""
    at = neutral_past(neutral, head) | {head}
    rows = neutral["rows"]
    seats = [l for l in at if rows[l].get("dimension") == "membership:widening:v1"
             and rows[l]["payload"]["member"]["$identity"] == member]
    ends = [l for l in at if rows[l].get("dimension") in ("membership:removal:v1", "membership:resignation:v1")
            and rows[l]["payload"]["member"]["$identity"] == member]
    live = [s for s in seats if not any(s in neutral_past(neutral, e) for e in ends)]
    if len(live) != 1:
        raise SystemExit("kernel_vectors: no one stay of %s stands at %s" % (member, head))
    cites = [c["label"] for c in rows[live[0]].get("refs", {}).get("also", {}).get("cites", ())
             if rows[c["label"]].get("dimension") == "membership:acceptance:v1" and rows[c["label"]]["author"] == member]
    if len(cites) != 1:
        raise SystemExit("kernel_vectors: the stay of %s at %s cites no one acceptance of its own" % (member, head))
    return cites[0]


def present(neutral, signer_pick=0):
    """The crate rows for a neutral case. `signer_pick` rotates which voice of a counted row is presented as its
    signer (G2: no rule may read it, so every rotation must give the same answers)."""
    agents = {k["name"] for k in neutral["keys"] if "agent" in k["identity_type"]}
    voices = {}
    for s in neutral["statements"]:
        voices.setdefault(s["of"], []).append(s["key"])
    out = []
    group = {}
    for label, w in neutral["rows"].items():
        if w["family"] == "group:roster" and w["row_type"] == "scores" and "refs" not in w:
            group[w["payload"]["group"]["$group"]] = label
    gof = lambda p: group[p["group"]["$group"]]
    for label, w in neutral["rows"].items():
        p, refs = w["payload"], w.get("refs") or {}
        names = flat_refs(refs)
        vs = voices[label]
        if w["authorship"] == "counted":
            i = signer_pick % len(vs)
            signer, cos = vs[i], tuple(vs[:i] + vs[i + 1:])
        else:
            signer, cos = w["author"], tuple(v for v in vs if v != w["author"])
        heads = tuple(x["label"] for x in [refs["head"]] + list(refs.get("further_heads", ()))) if "head" in refs else ()
        dim = w.get("dimension")
        if w["family"] == "group:roster" and w["row_type"] == "scores" and "refs" not in w:
            kw = {}
            if p.get("consensus_protocol"):
                kw["consensus_protocol"] = p["consensus_protocol"]
            if p.get("group_kind") == "family":
                kw["group_kind"] = "family"
            if p.get("policy", {}).get("duties"):
                kw["duties"] = tuple(p["policy"]["duties"]["$seq"])
            if p.get("membership"):
                kw["membership"] = p["membership"]
            dh = {d: tuple(x["$identity"] for x in v["$set"]) for d, v in p.get("duty_holders", {}).items()}
            to = tuple(m["key"]["$identity"] for m in p["members"]["$set"])
            out.append(ST.found(label, signer, to, dh, cosigners=cos, **kw))
        elif w["family"] == "group:roster" and w["row_type"] == "scores":
            kw = {}
            if "dissolved_at" in p:
                kw["dissolved_at"] = p["dissolved_at"]["$ms"]
            fam = neutral["rows"][gof(p)]["payload"].get("group_kind") == "family"
            out.append(ST.offer(label, signer, (), "record", gof(p), "group", names, head=heads, cosigners=cos,
                                **dict(kw, **({"counted": "founder"} if fam else {}))))       # T: a family's record change
        elif dim == "membership:proposal:v1":
            out.append(CK.row(label, "note", signer, names))                                  # no seat row: Other
        elif dim == "membership:acceptance:v1" and neutral["rows"][refs["answers"]["label"]].get("dimension") \
                == "membership:proposal:v1":
            sk = "agent" if signer in agents else "member"
            out.append(ST.accept(label, signer, None, names, scope=sk, obj=gof(p)))           # standing (G7)
        elif dim == "membership:acceptance:v1":
            out.append(ST.accept(label, signer, refs["answers"]["label"], names))              # of the grant or offer
        elif w["family"] == "self:delegates_to":
            k = w["sub"]["$identity"]
            (sc,) = p["scope"]["$set"]
            out.append(ST.offer(label, signer, k, sc, group[p["community_id"]["$group"]], "group", names, head=heads,
                                policy="duty_confer", counted="duty", cosigners=cos))        # T: a duty's conferral
        elif dim == "membership:removal:v1":
            k = p["member"]["$identity"]
            out.append(ST.unseat(label, signer, k, "agent" if k in agents else "member", gof(p), "group", names,
                                 head=heads, policy="community_remove", cosigners=cos))       # T: a removal's act
        elif dim == "membership:resignation:v1":
            # the G9 bridge: a withdrawal of the member's own acceptance of the stay standing at the head it names
            out.append(ST.withdraw(label, signer, stay_acceptance(neutral, signer, refs["head"]["label"]), names))
        elif dim == "membership:widening:v1":
            k = p["member"]["$identity"]
            sk = "agent" if k in agents else "member"                                       # G17
            out.append(ST.offer(label, signer, k, sk, gof(p), "group", names, head=heads,
                                policy="community_invite", cosigners=cos))                    # T: the widening's act
        elif w["row_type"] == "withdraws" and w["family"] == "group:roster":
            out.append(ST.withdraw(label, signer, refs["target"]["label"], names))
        elif w["family"] == "key:record":
            k = w["sub"]["$identity"]
            out.append(ST.offer(label, k, k, "registered", k, "self", names,
                                identity=tuple(p["identity_type"]["$set"])))
        elif w["family"].startswith("ownership:"):
            node, owner = w["sub"]["$identity"], w["author"]
            # crate Conf::Own over the owned key: the bound key's own statement is presented as signer (a gap: the
            # map gives no rule for which voice of an authored owner binding is the crate's signer)
            out.append(ST.offer(label, node, owner, "owner", node, "self", names, cosigners=(owner,)))
        else:
            raise SystemExit("kernel_vectors: %s: no presentation for this row" % label)
    return out


# ---- questions --------------------------------------------------------------------------------------------------
def questions(module, case, gname, answer):
    obj = {"label": gname, "id": "row"}
    if module in ("check_duty_seats", "check_readmit"):
        return [{"fn": "seat::Seats::stands", "subject": {"key": k, "scope": s, "obj": obj}, "expected": a}
                for (k, s, _), a in zip(case[2], answer)]
    if module == "check_agent_seat":
        concl, mem, roster, stands, wins = answer
        qs = [{"fn": "layers::conclude", "subject": {"label": i, "id": "row"}, "expected": v}
              for i, v in sorted(concl.items())]
        qs.append({"fn": "seat::Seats::holders", "subject": {"scope": "member", "obj": obj}, "expected": sorted(mem)})
        qs.append({"fn": "seat::Seats::roster", "subject": {"obj": obj}, "expected": sorted(roster)})
        qs += [{"fn": "seat::Seats::stands", "subject": {"key": k, "scope": s, "obj": obj}, "expected": a}
               for (k, s, _), a in zip(case[5], stands)]
        if wins:
            raise SystemExit("kernel_vectors: window outcomes are not written here")
        return qs
    if module == "check_acts":
        return [{"fn": "seat::Seats::dissolved", "subject": {"obj": obj}, "expected": answer}]


def norm(a):
    if isinstance(a, tuple):
        return tuple(norm(x) for x in a)
    if isinstance(a, list):
        return [norm(x) for x in a]
    if isinstance(a, (set, frozenset)):
        return sorted(a)
    if isinstance(a, dict):
        return {k: norm(v) for k, v in sorted(a.items())}
    return a


def replacement(M, case):
    """The case's rows over F3's founding record in place of its own founding row (scope `duty`, no map), written at
    the newest heads (ST.honest), and its own asks."""
    rows = [M.F3] + [r for r in case[1] if r["id"] != "g"]
    return (case[0], ST.honest(rows)) + tuple(case[2:])


def build_case(num, cid, module, name, replaces=False):
    M, case = model_case(module, name)
    old = None
    if replaces:
        old = model_answer(M, module, case, list(case[1]))
        case = replacement(M, case)
    rows = list(case[1])
    on_case = model_answer(M, module, case, rows)
    want = old if replaces else stated(M, module, case)
    if not replaces and norm(on_case) != norm(want):
        raise SystemExit("kernel_vectors: case %d: the model's answer differs from the check's own expectation" % num)
    neutral = forward(module, case, rows)
    n_voices = max(sum(1 for s in neutral["statements"] if s["of"] == lbl) for lbl in neutral["rows"])
    for pick in range(n_voices):
        got = model_answer(M, module, case, present(neutral, pick))
        if norm(got) != norm(on_case):
            raise SystemExit("kernel_vectors: case %d (%s): the presented rows answer %r, the case's rows %r (pick %d)"
                             % (num, cid, norm(got), norm(on_case), pick))
    gname = next(iter(neutral["placement"]["groups"]))
    src = "models/causal_kernel/%s.py" % module
    label = ("replaces %d (older presentation, no wire form): %s; over check_duty_seats.py's F3 founding record"
             % (num, name)) if replaces else name
    out = {"id": cid, "source": {"check": src, "case": label}}
    out.update(neutral)
    out["questions"] = questions(module, case, gname, on_case)
    differs = None
    if replaces and norm(on_case) != norm(old):
        differs = {"old": norm(old), "new": norm(on_case)}
    return out, (None if replaces else REPLAY.get(module)), differs


def build_set(cases, replaced=()):
    out, notes = [], []
    for num, cid, module, name in cases:
        c, replay, _ = build_case(num, cid, module, name)
        out.append((num, c))
        notes.append({"vector": num, "id": cid, "crate_replay": replay})
    for num, cid, module, name in replaced:
        c, _, differs = build_case(num, cid, module, name, replaces=True)
        out.append((num, c))
        notes.append({"vector": num, "id": cid, "replaces": num, "differs": differs})
    out = [c for _, c in sorted(out, key=lambda x: x[0])]
    return {"form": FORM, "constitution": CONSTITUTION, "cases": out}, notes


SETS = {"seats": (SEATS, REPLACED)}


def render(obj):
    return json.dumps(obj, indent=1, sort_keys=False) + "\n"


def main(argv):
    check = "--check" in argv
    bad = False
    for name, (cases, replaced) in SETS.items():
        doc, notes = build_set(cases, replaced)
        for n in notes:
            if n.get("differs"):
                print("kernel_vectors: FINDING: replacement of case %d answers %r where the old case answered %r"
                      % (n["vector"], n["differs"]["new"], n["differs"]["old"]))
        text = render(doc)
        path = os.path.join(OUT, name + ".json")
        if check:
            have = open(path).read() if os.path.exists(path) else None
            if have != text:
                print("kernel_vectors: %s differs from what the models give" % os.path.relpath(path, ROOT))
                bad = True
        else:
            os.makedirs(OUT, exist_ok=True)
            with open(path, "w") as f:
                f.write(text)
            print("wrote %s" % os.path.relpath(path, ROOT))
    if bad:
        return 1
    if check:
        print("kernel_vectors: every set matches")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
