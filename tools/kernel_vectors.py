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
sys.path.insert(0, os.path.join(ROOT, "models", "trust_root"))
import seat as ST  # noqa: E402

CK = ST.CK
FORM = "ciris-kernel-cases/1"
CONSTITUTION = "CIRISConstitution rc24 e74fe24"
DAY_MS = 86400000
SUPPLIED_UNTIL_MS = 90 * DAY_MS          # a TEST CONSTANT (VECTORS.md): a node or agent key's record ends here
PROPOSAL_MS = 30 * DAY_MS                 # a proposal's expires_at, after its own asserted_at
NONCE = {"$fill": {"byte": 7, "len": 32}}


# every group:roster version carries the room's MLS group generation and suite (CC M4; 77 = classical)
MLS_V0 = {"gen": 0, "suite": 77}

def place_replies(rows):
    """A reply is placed as the row it answers (CC 2.1: `cohort_scope` on every row; the `membership-reply` table at
    pre11; CC's rule for Verify's door): a reply with no `cohort_scope` of its own takes its answered row's
    `cohort_scope` and group id; a reply to a root grant, which states none, is at `federation`."""
    for r in rows.values():
        ans = (r.get("refs") or {}).get("answers")
        pay = r.setdefault("payload", {})
        if not ans or "cohort_scope" in pay:
            continue
        a = rows.get(ans["label"], {}).get("payload", {})
        if "cohort_scope" in a:
            pay["cohort_scope"] = a["cohort_scope"]
            for k in ("community_id", "family_id", "room_id"):
                if k in a:
                    pay[k] = a[k]
        else:
            pay["cohort_scope"] = "federation"
    return rows


# ---- placement: every row states `cohort_scope` (CC 2.1) --------------------------------------------------------------
# A row states its placement and, paired with it, its group's id: `family_id` at `family`, `community_id` at `community`
# (a room and an affiliation are communities). Accord rows state none (closed payloads, CC 2.6.1.11), and the rows a
# genesis bundle names in a root story are left unplaced as the real root's are (CC 2.6.1.11: "A row the first bundle of a
# lineage names MAY state no `cohort_scope`"); no vector holds either, and the assertion below exempts them by name.
KEY_FAMILIES = ("key:record", "key:revocation")
OCC_FAMILIES = ("identity:occurrence", "identity:occurrence_revocation")


def at_scope(scope, gref=None):
    """The members a row states to be placed at `scope`, with its paired group id."""
    if scope in ("self", "federation"):
        return {"cohort_scope": scope}
    return {"cohort_scope": scope, ("family_id" if scope == "family" else "community_id"): gref}


def stated_of(w):
    """The placement a row states, as the members `at_scope` writes (None where it states none)."""
    p = w.get("payload") or {}
    if "cohort_scope" not in p:
        return None
    return {k: p[k] for k in ("cohort_scope", "family_id", "community_id") if k in p}


def is_accord(w):
    return w["family"].startswith("accord:")


def place_all(rows, stmts, objects=None):
    """Write each row's `cohort_scope` where it states none, by the family's rule (the Constitution's, as ruled for honest
    vectors), then assert that every row states one except an accord row and a row a genesis bundle names. A row that
    already states its own is left as it is.

    group:roster: its own group (a family's at `family`, every other group's at `community`). key:record: `federation`;
    a room key's record (it carries `room`) at `community` in its room. key:revocation: as its key's record. act:ack: at
    the scope of the acts it names. identity:occurrence: where the rows its key signs must verify: `community` in the
    room those rows are in, `federation` for a row at federation, else `self` (among the person's own devices); its
    revocation as the occurrence it ends. An owner binding: `self`. key_grant:epoch: `community` in its room. A withdraws:
    as its target. The rows a key signs that decide an occurrence are the story's: a key record, a revocation, another
    occurrence and the asker's receipt (`act:ack`, the harness's own question) are not."""
    def put(w, at):
        w["payload"].update({k: v for k, v in at.items() if k not in w["payload"]})

    def key_of(w):
        sub = w.get("sub")
        return (sub.get("$identity") or sub.get("$key_ref")) if isinstance(sub, dict) else None

    # 1. rows whose own payload says where they are
    for w in rows.values():
        p = w.setdefault("payload", {})
        if "cohort_scope" in p:
            continue
        fam = w["family"]
        if fam == "group:roster":
            put(w, at_scope("family" if p["group_kind"] == "family" else "community", p["group"]))
        elif fam == "key:record":
            put(w, at_scope("community", p["room"]) if "room" in p else at_scope("federation"))
        elif fam == "key_grant:.axis":
            put(w, at_scope("community", p["community"]))
        elif fam.startswith("ownership:") and w["row_type"] != "withdraws":
            put(w, at_scope("self"))
    # 2. a withdraws takes its target's; a revocation its key's record's
    for w in rows.values():
        p = w["payload"]
        if "cohort_scope" in p:
            continue
        if w["row_type"] == "withdraws":
            t = rows.get(((w.get("refs") or {}).get("target") or {}).get("label"))
            if t is not None and stated_of(t):
                put(w, stated_of(t))
        elif w["family"] == "key:revocation":
            rec = next((x for x in rows.values() if x["family"] == "key:record" and key_of(x) == key_of(w)), None)
            put(w, stated_of(rec) if rec is not None and stated_of(rec) else at_scope("federation"))
    # 3. an occurrence, where the rows its key signs must verify
    signed = {}
    for st in stmts:
        signed.setdefault(st["key"], []).append(st["of"])
    for lab, w in rows.items():
        if w["family"] != "identity:occurrence" or "cohort_scope" in w["payload"]:
            continue
        k = refkey(w["payload"]["occurrence_key_id"])
        seen = []
        for of in signed.get(k, ()):
            x = rows.get(of)
            if x is None or of == lab or x["family"] in KEY_FAMILIES + OCC_FAMILIES + ("act:ack",) or not stated_of(x):
                continue
            seen.append(stated_of(x))
        rooms = {json.dumps(a, sort_keys=True) for a in seen if a["cohort_scope"] in ("community", "family")}
        if len(rooms) > 1:
            raise SystemExit("kernel_vectors: %s: the key signs rows in two groups, no one placement serves" % lab)
        if rooms:
            put(w, json.loads(rooms.pop()))
        else:
            put(w, at_scope("federation") if any(a["cohort_scope"] == "federation" for a in seen) else at_scope("self"))
    for lab, w in rows.items():
        if w["family"] != "identity:occurrence_revocation" or "cohort_scope" in w["payload"]:
            continue
        k = refkey(w["payload"]["occurrence_key_id"])
        occ = next((x for x in rows.values() if x["family"] == "identity:occurrence"
                    and refkey(x["payload"]["occurrence_key_id"]) == k and stated_of(x)), None)
        put(w, stated_of(occ) if occ is not None else at_scope("self"))
    # 4. a receipt, at the scope of the acts it names
    for lab, w in rows.items():
        if w["family"] != "act:ack" or "cohort_scope" in w["payload"]:
            continue
        named = [rows[x["label"]] for x in w["refs"]["also"]["ack"] if x["label"] in rows]
        ats = {json.dumps(stated_of(x), sort_keys=True) for x in named if stated_of(x)}
        if len(ats) != 1:
            raise SystemExit("kernel_vectors: %s: a receipt names acts at %d placements, and one receipt acknowledges "
                             "acts of one scope" % (lab, len(ats)))
        put(w, json.loads(ats.pop()))
    # every row states one, but an accord row and a row a genesis bundle names; each paired with its group id
    named = {x["label"] for o in (objects or {}).values() for x in (o.get("cites") or ())}
    bad = sorted(l for l, w in rows.items() if "cohort_scope" not in w["payload"] and not is_accord(w) and l not in named)
    if bad:
        raise SystemExit("kernel_vectors: rows that state no cohort_scope: %s" % ", ".join(
            "%s (%s)" % (l, rows[l]["family"]) for l in bad))
    for l, w in rows.items():
        p = w["payload"]
        sc = p.get("cohort_scope")
        want = {"family": "family_id", "community": "community_id"}.get(sc)
        have = [k for k in ("family_id", "community_id") if k in p]
        if sc is not None and have != ([want] if want else []):
            raise SystemExit("kernel_vectors: %s: cohort_scope %r is not paired with its group id (%s)" % (l, sc, have))
    return rows


def placement_of(rows):
    """The placement's founding inputs, read from each first group:roster version's own payload (one source)."""
    groups = {}
    for w in rows.values():
        if w["family"] == "group:roster" and w["row_type"] == "scores" and "head" not in (w.get("refs") or {}):
            p = w["payload"]
            groups[p["group"]["$group"]] = {"founding": {
                "group_kind": p["group_kind"], "first_members": sorted(m["key"]["$identity"] for m in p["members"]["$set"]),
                "founded_at": p["founded_at"], "nonce": p["nonce"]}}
    return {"groups": groups}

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
    (13, "seat.private.removed_room_key_not_reseated", "check_room_keys",
     "private: the room's count removes q, and an admission of the same room key with the removal in its past concludes "
     "nothing"),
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
}
# The crate test that replays the same model case, where one does.
REPLAY = {
    "check_duty_seats": "tests/seat.rs (kernel_fixtures.py writes check_duty_seats.py's cases into the seat fixture)",
    "check_agent_seat": "tests/seat.rs (kernel_fixtures.py writes check_agent_seat.py's cases into the seat fixture)",
    "check_readmit": "tests/seat.rs (kernel_fixtures.py writes check_readmit.py's cases into the seat fixture)",
    "check_acts": "tests/acts.rs::dissolved_replay (the acts fixture's `dissolved` list)",
    "check_room_keys": "tests/seat.rs (kernel_fixtures.py writes check_room_keys.py's cases into the seat fixture)",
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
    if module == "check_room_keys":
        return M.answers(case[:2] + (rows,) + tuple(case[3:]))
    if module == "check_acts":
        return M.dissolved(rows)
    raise SystemExit("kernel_vectors: no answer function for %s" % module)


def stated(M, module, case):
    if module in ("check_duty_seats", "check_readmit"):
        return [x for _, _, x in case[2]]
    if module in ("check_agent_seat", "check_room_keys"):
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
        if gkind == "family":
            # a family carries no duty_holders on the wire (CC 2.6.1.4, 3.3.4): its founders are its members whose
            # `role` is founder, every other member's role is member (a roster member's role is founder or member)
            fdrs = set(dict(found.get("duty_holders") or ()).get("founder", ()))
            for m, k in zip(members, sorted(found["to"])):
                m["role"] = "founder" if k in fdrs else "member"
        p = {"group_kind": gkind, "group": {"$group": gname}, "name": gname, "version": version,
             "members": {"$set": members}, "founded_at": ms(found_at),
             "consensus_protocol": found.get("consensus_protocol", ST.DEFAULT_PROTOCOL), "asserted_at": ms(at),
             "mls": dict(MLS_V0)}      # every roster version carries the room's MLS group and suite (CC M4)
        if version == 1:
            p["nonce"] = NONCE
            dh = dict(r.get("duty_holders") or ())
            if gkind == "family":
                dh.pop("founder", None)      # carried by members[].role above; no other duty has a family wire form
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
    # a membership row is placed at its group (the family model: targeted_family | targeted_room, "at the group")
    at_group = ({"cohort_scope": "family", "family_id": {"$group": gname}} if gkind == "family"
                else {"cohort_scope": "community", "community_id": {"$group": gname}})
    # a key's own record is minted before any row it signs: every statement's instant falls inside a record of its key
    rows = [r for r in rows if r["kind"] == "offer" and r.get("scope") == "registered" and r.get("conf") == "self"] + \
           [r for r in rows if not (r["kind"] == "offer" and r.get("scope") == "registered" and r.get("conf") == "self")]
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
                         "payload": {"group_kind": gkind, "group": {"$group": gname}, **at_group,
                                     "subject_key_ids": iset([k]), "asserted_at": ms(now()),
                                     "expires_at": ms(t[0] + PROPOSAL_MS)},
                         "refs": dict(refs)}, (vs[0],))
                # a returning member's acceptance cites the end of its own last stay (the ruling): its consent to a
                # new stay follows its own end in what it signs
                past = up(by, r["id"])
                ends = [e for e in past if e in by and (
                    (by[e]["kind"] == "withdraw" and by[e]["signer"] == k)
                    or (by[e]["kind"] == "unseat" and k in by[e].get("to", ())))]
                last = [e for e in ends if not any(e in up(by, o) for o in ends if o != e)]
                arefs = {"answers": ref(p)}
                if last and found.get("membership") != "private":   # a private room has no returning member (ruled)
                    arefs["also"] = {"cites": refset(last)}
                emit(a, {"row_type": "scores", "family": "membership:.stage", "dimension": "membership:acceptance:v1",
                         "sub": ident(k), "authorship": "authored", "author": k,
                         "payload": {"group_kind": gkind, "group": {"$group": gname}, **at_group, "asserted_at": ms(now())},
                         "refs": arefs}, (k,))
                cites.append(a)
            if cites:
                refs["also"] = {"cites": refset(cites)}
            at = now()
            emit(r["id"], {"row_type": "scores", "family": "membership:.stage", "dimension": "membership:widening:v1",
                           "sub": ident(k), "authorship": "counted",
                           "payload": {"group_kind": gkind, "group": {"$group": gname}, **at_group, "member": ident(k),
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
                           "payload": {"group_kind": gkind, "group": {"$group": gname}, **at_group, "member": ident(k),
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
                           "payload": {"group_kind": gkind, "group": {"$group": gname}, **at_group, "member": ident(r["signer"]),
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
            # a founder leaves by membership:resignation, signed by the leaving member alone, naming no target (ruled):
            # group:roster has no own arm, so no authored withdraws of the counted record
            hs = [n for n in r["names"] if n == r["target"] or by.get(n, {}).get("conf") == "group"]
            newest = [n for n in hs if not any(n in up(by, o) for o in hs if o != n)]
            if len(newest) != 1:
                raise SystemExit("kernel_vectors: %s: a resignation needs one newest head" % r["id"])
            rest = [n for n in r["names"] if n not in newest]
            refs = {"head": ref(newest[0])}
            if rest:
                refs["also"] = {"cites": refset(rest)}
            emit(r["id"], {"row_type": "scores", "family": "membership:.stage", "dimension": "membership:resignation:v1",
                           "sub": ident(r["signer"]), "authorship": "authored", "author": r["signer"],
                           "payload": {"group_kind": gkind, "group": {"$group": gname}, **at_group, "member": ident(r["signer"]),
                                       "asserted_at": ms(now())}, "refs": refs}, (r["signer"],))
        elif r["kind"] == "offer" and r.get("scope") == "registered" and r.get("conf") == "self":
            (k,) = r["to"]
            idt = list(r.get("identity") or ("user",))
            if "agent" in idt:
                agents.add(k)
            emit(r["id"], {"row_type": "scores", "family": "key:record", "sub": ident(k), "authorship": "authored",
                           "author": k, "payload": dict({"key": {"$cose_key": k}, "identity_type": {"$set": idt},
                                                         "asserted_at": ms(now())},
                                                        **({"valid_until": ms(SUPPLIED_UNTIL_MS)} if "agent" in idt else {}))},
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
    private = found.get("membership") == "private"
    persons = {}
    if private:
        # a private room: each room key is a one-key voice, named by its own (first) room key's identity reference;
        # each voice's seat commitment names a distinct test person's identity reference, given in the case
        room_keys = sorted(keys)
        seed = {k: n for n, k in enumerate(room_keys, 1)}
        recs = {}
        for i, k in enumerate(room_keys):
            persons[k] = "person." + k
            recs[k] = "rec." + k
            rec[k] = recs[k]
            recs_row = {"row_type": "scores", "family": "key:record", "sub": ident(k), "authorship": "authored",
                        "author": k,
                        "payload": {"key": {"$cose_key": k}, "identity_type": {"$set": ["agent" if k in agents else "user"]},
                                    "room": {"$group": gname}, "kem_xwing_pubkey": {"$xwing_pubkey": {"seed": seed[k]}},
                                    "seat_commitment": {"$seat_commitment": {"room": gname, "room_key": k,
                                                                             "person": persons[k],
                                                                             "nonce": {"$fill": {"byte": 9, "len": 32}}}},
                                    "asserted_at": ms(100 * (i + 1))}}
            out_rows = dict([(recs[k], recs_row)] + list(out_rows.items()))
            stmts.insert(i, {"of": recs[k], "key": k, "as": "room"})
        for s_ in stmts:
            s_["as"] = "room"
        # every row a room key signs names, in refs.also.voice, the head of its proposing voice's key roster: at
        # one-key voices, the voice's own key record. The founding record cites each founding key's record.
        first = {}
        for s_ in stmts:
            first.setdefault(s_["of"], s_["key"])
        for label, w in out_rows.items():
            if w["family"] == "key:record":
                continue
            refs = w.setdefault("refs", {})
            also = refs.setdefault("also", {})
            also["voice"] = [ref(recs[first[label]])]
            if label == gname:
                also["cites"] = refset(recs[k] for k in found["to"])
    names = sorted(keys)
    key_list = []
    for n, k in enumerate(names, 1):
        kd = {"name": k, "seed": n, "identity": k,
              "identity_type": ["agent"] if k in agents else ["user"], "kind": "room" if private else "genesis",
              "records": [rec[k]] if k in rec else "minter_supplies"}
        if private:
            kd["room"] = gname
        key_list.append(kd)
    for n, k in enumerate(sorted(persons.values()), len(names) + 1):
        key_list.append({"name": k, "seed": n, "identity": k, "identity_type": ["user"], "kind": "genesis",
                         "records": "minter_supplies"})
    place_replies(out_rows)
    place_all(out_rows, stmts)
    placement = placement_of(out_rows)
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
    founds = [l for l in at if rows[l]["family"] == "group:roster" and rows[l]["row_type"] == "scores"
              and "head" not in (rows[l].get("refs") or {})
              and member in {m["key"]["$identity"] for m in rows[l]["payload"]["members"]["$set"]}]
    if not live and len(founds) == 1 and not ends:
        return founds[0]                                    # a founder's stay: its seat on the founding record
    if len(live) != 1:
        raise SystemExit("kernel_vectors: no one stay of %s stands at %s" % (member, head))
    cites = [c["label"] for c in rows[live[0]].get("refs", {}).get("also", {}).get("cites", ())
             if rows[c["label"]].get("dimension") == "membership:acceptance:v1" and rows[c["label"]]["author"] == member]
    if len(cites) != 1:
        raise SystemExit("kernel_vectors: the stay of %s at %s cites no one acceptance of its own" % (member, head))
    return cites[0]


def author_key(neutral, label):
    """The key whose statement is an authored row's author's own: under the author's identity (iss = author), the
    author's genesis key where it signs, else the first such key (G1: the crate's signer is that kid)."""
    ident = {k["name"]: k["identity"] for k in neutral["keys"]}
    w = neutral["rows"][label]
    ks = [st["key"] for st in neutral["statements"] if st["of"] == label and ident[st["key"]] == w["author"]]
    if not ks:
        raise SystemExit("kernel_vectors: %s: no statement under its author's identity" % label)
    return w["author"] if w["author"] in ks else ks[0]


def own_authors(n):
    """An authored row's `author` is its author's IDENTITY reference: a key of a self roster or a rotated key authors
    as its person (iss), never as itself."""
    ident = {k["name"]: k["identity"] for k in n["keys"]}
    for w in n["rows"].values():
        if w["authorship"] == "authored" and w["author"] in ident:
            w["author"] = ident[w["author"]]
    return n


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
        if w["family"] == "group:roster" and w["row_type"] == "scores" and "head" not in (w.get("refs") or {}):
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
            a = author_key(neutral, label)
            signer, cos = a, tuple(v for v in vs if v != a)
        heads = tuple(x["label"] for x in [refs["head"]] + list(refs.get("further_heads", ()))) if "head" in refs else ()
        dim = w.get("dimension")
        if w["family"] == "group:roster" and w["row_type"] == "scores" and "head" not in (w.get("refs") or {}):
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
            if p.get("group_kind") == "family":
                # a family's founders are the members whose role is founder (no duty_holders on its wire)
                fs = tuple(m["key"]["$identity"] for m in p["members"]["$set"] if m.get("role") == "founder")
                if fs:
                    dh["founder"] = fs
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
        elif w["family"] == "key:record" and "room" in p and {"user", "agent"} & set(p["identity_type"]["$set"]) \
                and "target" not in refs:
            # a one-key voice's room key record, signed as itself: its voice roster's founding, scope `key` (WIRE_MAP
            # 6.4); a store presents it as one crate row with the key lane's record() too (founding_record.rs's shape).
            # An agent's room key founds a voice of one key too (G40, ruled); a node's founds nothing
            k = w["sub"]["$identity"]
            out.append(ST.offer(label, k, (k,), "key", "@", "self", names))
        elif w["family"] == "key:record":
            k = w["sub"]["$identity"]
            out.append(ST.offer(label, k, k, "registered", k, "self", names,
                                identity=tuple(p["identity_type"]["$set"])))
        elif w["family"].startswith("ownership:"):
            node, owner = w["sub"]["$identity"], author_key(neutral, label)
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
    if module == "check_room_keys":
        concl, roster, stands = answer
        qs = [{"fn": "layers::conclude", "subject": {"label": i, "id": "row"}, "expected": v}
              for i, v in sorted(concl.items())]
        qs.append({"fn": "seat::Seats::roster", "subject": {"obj": obj}, "expected": sorted(roster)})
        qs += [{"fn": "seat::Seats::stands", "subject": {"key": k, "scope": s, "obj": obj}, "expected": a}
               for (k, s, _), a in zip(case[5], stands)]
        return qs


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


def prose(c):
    """The rules VECTORS.md states in prose and the schema cannot (Verify's minter refuses a case that breaks one)."""
    seeds = [k["seed"] for k in c["keys"]]
    ident_of = {k["name"]: k["identity"] for k in c["keys"]}
    assert len(seeds) == len(set(seeds)), "two keys share a seed"
    kinds = {k["name"]: k["kind"] for k in c["keys"]}
    seen = set()
    for st in c["statements"]:
        want = "self" if kinds[st["key"]] == "genesis" else kinds[st["key"]]
        assert st["as"] == want, "%s: as %s for a %s key" % (st["of"], st["as"], kinds[st["key"]])
        row = c["rows"].get(st["of"]) or c.get("objects", {}).get(st["of"])
        if st["of"] not in seen:
            for n in flat_refs(row.get("refs")):
                assert n in seen, "%s names %s before its first statement" % (st["of"], n)
            seen.add(st["of"])
    for label, w in c["rows"].items():
        if w["family"] == "key:revocation":
            # a key revocation's sub is the revoked key's OWN reference (CC 2.4.1.1): `$identity` of an occurrence key
            # or a further room key resolves to its person or voice, and the row would revoke that key instead
            signers = [st["key"] for st in c["statements"] if st["of"] == label]
            assert set(w["sub"]) == {"$key_ref"} and signers == [w["sub"]["$key_ref"]], \
                "%s: a key:revocation's sub must be the $key_ref of the key revoked, which signs it alone" % label
        assert (w["authorship"] == "authored") == ("author" in w), "%s: authored iff author" % label
        if w["authorship"] == "authored":
            assert any(st["of"] == label and ident_of[st["key"]] == w["author"] for st in c["statements"]), \
                "%s: no statement by its author" % label
        if "dimension" in w:
            pat = w["family"].split(":")
            leaf = w["dimension"].split(":")
            if len(leaf) != len(pat):
                leaf = leaf[:-1]                      # the trailing version, where the family names none
            assert len(pat) == len(leaf) and all(a == b or a.startswith(".") for a, b in zip(pat, leaf)), \
                "%s: the dimension does not resolve to the family" % label
        for role in ("further_heads", "further_prev", "trusted_through"):
            xs = [x["label"] for x in (w.get("refs") or {}).get(role, ())]
            assert len(xs) == len(set(xs)), "%s: duplicate in %s" % (label, role)
        for role, xs in (w.get("refs") or {}).get("also", {}).items():
            ls = [x["label"] for x in xs]
            assert len(ls) == len(set(ls)), "%s: duplicate in also.%s" % (label, role)


def covered(c):
    """A statement marked `outside_record` must fall OUTSIDE every record of its key (the marker is refused where it
    lies inside); every other statement's instant falls inside a record of its signing key, its own (a key:record row of the case) or the
    minter's (asserted_at 0; valid_until 90 days for a node or agent key that is no room key, none otherwise)."""
    kinds = {k["name"]: k for k in c["keys"]}
    recs = {}
    for label, w in c["rows"].items():
        if w["family"] == "key:record":
            p = w["payload"]
            recs.setdefault(subk(w), []).append(
                (p["asserted_at"]["$ms"], p["valid_until"]["$ms"] if "valid_until" in p else None))
    for k in kinds.values():
        if k["records"] == "minter_supplies":
            idt = set(k["identity_type"])
            end = SUPPLIED_UNTIL_MS if (idt & {"node", "agent"} and k["kind"] != "room") else None
            if "supplied_until" in k:
                end = k["supplied_until"]["$ms"]
            recs.setdefault(k["name"], []).append((0, end))
    for st in c["statements"]:
        w = c["rows"].get(st["of"]) or c.get("objects", {}).get(st["of"])
        at = w["payload"]["asserted_at"]["$ms"]
        inside = any(a <= at and (u is None or at < u) for a, u in recs.get(st["key"], ()))
        assert inside != bool(st.get("outside_record")), \
            "%s: %s signs at %d, %s every record of its key %r" % (st["of"], st["key"], at,
                                                                  "inside" if inside else "outside", recs.get(st["key"]))


_FAMILIES = None


def family_check(c):
    """The family model's door check (data/family_model.json), before write: each row's authorship is one its family
    allows (a withdraws takes its target's family); on an authored row every statement is under the author's identity
    (iss = author) or is the key of a second-signer role the family names; and a node or agent key:record states an
    end unless it carries `room`."""
    global _FAMILIES
    if _FAMILIES is None:
        with open(os.path.join(ROOT, "data", "family_model.json")) as f:
            _FAMILIES = {r["family"].replace("{", ".").replace("}", ""): r for r in json.load(f)["rows"]}
    ident_of = {k["name"]: k["identity"] for k in c["keys"]}
    kinds = {k["name"]: k for k in c["keys"]}
    W = c["rows"]
    for label, w in W.items():
        fam = w["family"]
        if fam not in _FAMILIES:
            raise SystemExit("kernel_vectors: %s: family %s is not in the family model" % (label, fam))
        F = _FAMILIES[fam]
        allowed = set()
        leaf = (w.get("dimension") or "").split(":")
        for arm in F["authorship"].get("arms") or [{"when": "*", "value": F["authorship"]["value"]}]:
            cond = arm["when"]
            if cond == "*":
                allowed.add(arm["value"])
                break
            # a condition is terms joined by " & ": a term is true, false, or one the row does not settle (`act`, the
            # act decides: either arm may be the row's). All true: this arm decides. Any false: the arm is not the row's.
            # Otherwise, the arm may be the row's.
            state = True
            for term in cond.split(" & "):
                what, _, vals = term.partition("=")
                if what == "act":
                    t = None
                elif what == "verb":                           # the row's own verb: a withdraws, or anything else
                    t = (w["row_type"] == "withdraws") == (vals == "withdraw")
                elif what == "leaf":
                    t = len(leaf) > 1 and leaf[1] in vals.split("|")
                elif what == "identity":
                    idk = w["payload"].get("identity_key_id", {}).get("$identity")
                    t = bool(idk and vals in kinds[idk]["identity_type"])
                else:
                    raise SystemExit("kernel_vectors: %s: an authorship arm %r this check does not read" % (label, cond))
                if t is False:
                    state = False
                    break
                if t is None:
                    state = None
            if state is None:
                allowed.add(arm["value"])
            elif state:
                allowed = {arm["value"]}
                break
        assert w["authorship"] in allowed, "%s: authorship %s, the family %s allows %s (author_column)" % (
            label, w["authorship"], fam, sorted(allowed))
        if w["authorship"] != "authored":
            continue
        roles = set()
        for r in F["second_signers"]["value"]:
            m = r["member"]
            if m == "sub":
                roles.add(subk(w))
            elif m == "target" and "target" in (w.get("refs") or {}):
                roles.add(subk(W[w["refs"]["target"]["label"]]))
            elif isinstance(w["payload"].get(m), dict) and ({"$identity", "$key_ref"} & set(w["payload"][m])):
                roles.add(refkey(w["payload"][m]))
        own = set()
        if fam == "identity:occurrence" and "$key_ref" in w["payload"]["occurrence_key_id"]:
            own = {w["payload"]["occurrence_key_id"]["$key_ref"]}  # possession: that key speaks as itself (CC 3.3.6.4)
        for st in c["statements"]:
            if st["of"] != label:
                continue
            iss = st["key"] if st["key"] in own else ident_of[st["key"]]
            assert iss == w["author"] or (st["key"] in roles and (not own or st["key"] in own)), \
                "%s: %s signs under %s, neither the author %s nor a role of %s (iss_not_in_role)" % (
                    label, st["key"], iss, w["author"], fam)
        if fam == "key:record":
            k = kinds[subk(w)]
            if set(w["payload"]["identity_type"]["$set"]) & {"node", "agent"} and "room" not in w["payload"]:
                assert "valid_until" in w["payload"], "%s: a node or agent record states no end" % label


def revocation_shape(c, by_past=(), revoke_all=()):
    """A key:revocation's `revoked_after` is its meaning on the wire (CC 2.4.1.1: a claim signed by K is valid iff its
    `asserted_at` precedes K.revoked_after; ABSENT is revoke-all, voiding every signature of the key, those in its past
    included). So no revocation may leave it to chance:
      - one with no `revoked_after` must be named in `revoke_all` (the case means to void everything);
      - one in `by_past` (the model's own end is an end by PAST, a seat-lane unseat) states `revoked_after` and its own
        `asserted_at` equal and above every instant of a row in its past that the key signed, and above zero: a
        revocation at 0 beside rows at 0 (or none stated) is the wipe, never a by-past end."""
    for label, w in c["rows"].items():
        if w["family"] != "key:revocation":
            continue
        p = w["payload"]
        if "revoked_after" not in p:
            assert label in revoke_all, \
                "%s: a key:revocation with no revoked_after is revoke-all on the wire, and the case does not say so" % label
            continue
        assert label not in revoke_all, "%s: named revoke-all, and states revoked_after" % label
        if label not in by_past:
            continue
        k = subk(w)
        ra = p["revoked_after"]["$ms"]
        assert ra == p["asserted_at"]["$ms"] and ra > 0, \
            "%s: a by-past revocation's revoked_after must be its own asserted_at, and not zero (is %d)" % (label, ra)
        for x in neutral_past(c, label):
            if any(st["of"] == x and st["key"] == k for st in c["statements"]):
                at = c["rows"][x]["payload"]["asserted_at"]["$ms"]
                assert at < ra, "%s: its past row %s, signed by the key at %d, is not before revoked_after %d" % (
                    label, x, at, ra)


def record_after_admission(c):
    """A device's own key:record (signed by the device, `iss` its person) is timed after the identity:occurrence that
    admits the device: at the record's instant the door must already find the key the person's (kid_not_of_iss
    otherwise). Refuses any emitted device key:record whose `asserted_at` precedes its admitting occurrence's."""
    rows = c["rows"]
    for lab, o in rows.items():
        if o["family"] != "identity:occurrence" or "$key_ref" not in o["sub"]:
            continue
        k = o["sub"]["$key_ref"]
        if o.get("author") == k:
            continue                                           # a self-occurrence admits no one
        at = o["payload"]["asserted_at"]["$ms"]
        for rl, w in rows.items():
            if w["family"] == "key:record" and w["sub"].get("$key_ref") == k and w.get("author") == k:
                if "agent" in w["payload"]["identity_type"]["$set"]:
                    continue                  # an agent is its own identity, not a device of the person listing it
                ra = w["payload"]["asserted_at"]["$ms"]
                assert ra >= at, "%s: the device record of %s (at %d) precedes its admitting occurrence %s (at %d)" % (
                    rl, k, ra, lab, at)


def founding_agrees(c, by_past=(), revoke_all=()):
    """For every group: the placement's founding inputs equal its first group:roster version's members of the same
    names, founded_at included; every object's iat is floor(asserted_at / 1000); and every key:revocation has a
    shape that says what the case means (revocation_shape)."""
    revocation_shape(c, by_past, revoke_all)
    record_after_admission(c)
    firsts = placement_of(c["rows"])["groups"]
    assert set(firsts) == set(c["placement"]["groups"]), "the placement's groups are not the first versions'"
    for g, f in c["placement"]["groups"].items():
        assert f == firsts[g], "group %s: the placement's founding inputs differ from its first version's" % g
    for label, o in c.get("objects", {}).items():
        assert o["iat"] == o["payload"]["asserted_at"]["$ms"] // 1000, "%s: iat is not floor(asserted_at / 1000)" % label
    for label, w in c["rows"].items():
        if w.get("dimension") == "membership:proposal:v1":
            assert w["payload"]["expires_at"]["$ms"] == w["payload"]["asserted_at"]["$ms"] + PROPOSAL_MS


def build_case(num, cid, module, name, replaces=False):
    M, case = model_case(module, name)
    old = None
    if replaces:
        old = model_answer(M, module, case, list(case[1]))
        case = replacement(M, case)
    rows = list(case[2] if module == "check_room_keys" else case[1])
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
    prose(neutral)
    covered(neutral)
    founding_agrees(neutral)
    family_check(neutral)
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


# ---- the root lane: cases 8 to 10, replaced by chains from a root grant (check_delegation.py's ROOT_CASES) -----------
# A root grant to a NODE (a key whose identity type is `node`), owned by a person: the grant `gA` names the node key nA;
# the owner-binding (`ownership:responsible_party:node:v1`, author uA, sub nA) is at `federation`; the OWNER's
# `membership:acceptance:v1` (author uA, sub nA, `refs.answers` the grant, `refs.also.cites` the binding, `federation`)
# seats the node (CC 3.1.2.1, CC 2.6.1.9). Onward hops are signed by the seat holder nA. Two cases beside r8 are negative:
# the acceptance authored by nA itself, and a grant naming a bare person key: nA / the person are not seated.
def root_replacements():
    M = importlib.import_module("check_delegation")
    base = M.ROOT_CASES[0]
    name0 = base[0]

    def named(prefix):
        (c,) = [c for c in M.ROOT_CASES if c[0].startswith(prefix)]
        return c
    by_grantee = named("the acceptance is signed by the grantee's own key")
    bare = named("a grant naming a bare person's key")
    unacc = [r if r["id"] != "rd1" else dict(r, cosigners=()) for r in base[3]]
    chain, under, by = [], "rs", "nA"
    for i in range(1, ST.DEPTH + 2):
        k = "k%d" % i
        chain.append(ST.offer("c%d" % i, by, k, "infra:detect", "room", "seat", (under,), under=under, sub=True,
                              cosigners=(k,)))
        by, under = k, "c%d" % i
    depth_rows = list(base[3][:3]) + chain
    kd, kn = "k%d" % ST.DEPTH, "k%d" % (ST.DEPTH + 1)
    return M, [
        (8, "seat.root.r8_grant_seats_grantee", "replaces 8 (a holder seat concluded by fiat, no wire form): the "
         "counted grant to a node seats it on its owner's acceptance; as check_delegation.py's ROOT_CASES %r" % name0,
         base),
        (8, "seat.root.r8_acceptance_by_grantee_not_seated", "beside 8: the same grant, the acceptance authored by the "
         "grantee nA itself (acceptance_by_grantee): nA is not seated; check_delegation.py's ROOT_CASES %r"
         % by_grantee[0], by_grantee),
        (8, "seat.root.r8_person_grantee_not_seated", "beside 8: a grant naming a bare person key, accepted by that key "
         "(grantee_has_no_owner): it is not seated; check_delegation.py's ROOT_CASES %r" % bare[0], bare),
        (9, "seat.root.r9_hop_not_accepted", "replaces 9 (a holder seat concluded by fiat, no wire form): two consents, "
         "a hop the delegate has not accepted; check_delegation.py's ROOT_CASES %r with rd1 unaccepted" % name0,
         (base[0], base[1], base[2], unacc, [("nA", "infra", True), ("B", "infra:detect", False)])),
        (10, "seat.root.r10_depth_cap", "replaces 10 (a holder seat concluded by fiat, no wire form): depth, the link "
         "after the cap does not stand; a chain of %d hops under check_delegation.py's ROOT_CASES %r root seat"
         % (ST.DEPTH + 1, name0),
         (base[0], base[1], base[2], depth_rows, [(kd, "infra:detect", True), (kn, "infra:detect", False)])),
    ]


def root_forward(case, grants):
    _n, bundles, rd, rows, asks = case[:5]
    out_rows, objects, stmts, keys = {}, {}, [], {}
    t = [0]

    def now():
        t[0] += 1000
        return t[0]

    def key(k, idt):
        keys.setdefault(k, idt)

    for b in bundles:
        assert not b["prev"], "kernel_vectors: a later bundle is not written here"
        ch = b["charter"]
        scope = sorted(set(ch["duties"]) | {"infra:attest", "infra:serve"}
                       | ({"sub_delegation"} if ch.get("sub_delegation") else set()))
        if ch.get("sub_delegation") and set(ch["sub_delegation"]) != set(ch["duties"]):
            raise SystemExit("kernel_vectors: a charter's sub_delegation for some duties only has no wire form (G29)")
        for h in b["holders"]:
            key(h, ["accord_holder"])
            key(b["recovery"][h], ["accord_holder"])
        for n in b["seats"]:
            key(n, ["node"])
        at = b["iat"] * 1000
        objects[b["id"]] = {"typ": "ceg-genesis-bundle/2", "author": None, "iat": at // 1000,
                            "payload": {"version": b["version"] + 1, "asserted_at": ms(at),
                                        "family_key_id": b["family"],
                                        "holders": iset(b["holders"]), "serve_nodes": iset(b["seats"]),
                                        "charter": {"recovery_commitments": {"{identity:%s}" % h: {"$commitment": [b["recovery"][h]]}
                                                                             for h in sorted(b["holders"])},
                                                    "scope": {"$set": scope}}}}
        for h, _iat in b["stmts"]:
            stmts.append({"of": b["id"], "key": h, "as": "self"})
    gname = None
    for r in rows:
        voices = (r["signer"],) + tuple(r.get("cosigners", ()))
        if is_founding(r):
            gname = r["id"]
            for k in voices:
                key(k, ["user"])
            fat = now()
            members = [{"key": ident(k), "joined_at": ms(fat)} for k in sorted(r["to"])]
            out_rows[r["id"]] = {"row_type": "scores", "family": "group:roster", "sub": {"$group": r["id"]},
                                 "authorship": "counted",
                                 "payload": {"group_kind": "community", "group": {"$group": r["id"]}, "name": r["id"],
                                             "version": 1, "members": {"$set": members}, "founded_at": ms(fat),
                                             "nonce": NONCE,
                                             "consensus_protocol": r.get("consensus_protocol", ST.DEFAULT_PROTOCOL),
                                             "asserted_at": ms(fat), "mls": dict(MLS_V0)}}
            stmts += [{"of": r["id"], "key": k, "as": "self"} for k in voices]
            for g in grants:                          # the grants, counted over the bundles, after the room exists
                key(g["to"], list(g["identity"]))
                out_rows[g["id"]] = {"row_type": "delegates_to", "family": "trust:.job:.version",
                                     "dimension": "trust:confers:v1", "sub": ident(g["to"]), "authorship": "counted",
                                     "payload": {"scope": {"$set": [g["duty"], "{group:%s}" % g["scope"]]},
                                                 "cohort_scope": "federation",      # CC 2.6.1.4, CC 3.1.2.1
                                                 "asserted_at": ms(now())},
                                     "refs": {"head": ref(g["bundle"], "object")}}
                stmts += [{"of": g["id"], "key": h, "as": "self"} for h in g["signers"]]
        elif r.get("conf") == "root":
            g = next(x for x in grants if x["id"] == r["bundle"])
            if tuple(r["to"]) != (g["to"],):
                raise SystemExit("kernel_vectors: a root seat to another key than the grant's has no wire form")
            # the acceptance of the grant: authored by its signer (the grantee's owner; or, in a negative case, the
            # grantee itself), its `sub` the grantee, `refs.answers` the grant, `refs.also.cites` the owner-binding
            key(r["signer"], ["user"])
            refs = {"answers": ref(g["id"])}
            if r.get("cites"):
                refs["also"] = {"cites": [ref(c) for c in r["cites"]]}
            out_rows[r["id"]] = {"row_type": "scores", "family": "membership:.stage",
                                 "dimension": "membership:acceptance:v1", "sub": ident(g["to"]),
                                 "authorship": "authored", "author": r["signer"],
                                 "payload": {"cohort_scope": "federation", "asserted_at": ms(now())}, "refs": refs}
            stmts.append({"of": r["id"], "key": r["signer"], "as": "self"})
        elif r["kind"] == "offer" and r.get("scope") == "owner" and r.get("conf") == "self":
            # the owner-binding of the grantee node: the owner's and the node's statements, placed at federation
            (owner,) = r["to"]
            node = r["obj"]
            key(owner, ["user"])
            key(node, ["node"])
            out_rows[r["id"]] = {"row_type": "delegates_to", "family": "ownership:.relation:.target_kind:.version",
                                 "dimension": "ownership:responsible_party:node:v1", "sub": ident(node),
                                 "authorship": "authored", "author": owner,
                                 "payload": {"delegation_purpose": "owner_binding", "cohort_scope": "federation",
                                             "asserted_at": ms(now())}}
            stmts += [{"of": r["id"], "key": owner, "as": "self"}, {"of": r["id"], "key": node, "as": "self"}]
        elif r.get("conf") == "seat":
            (k,) = r["to"]
            key(r["signer"], ["user"]); key(k, ["user"])
            sc = [r["scope"]] + (["sub_delegation"] if r.get("sub") else [])
            out_rows[r["id"]] = {"row_type": "delegates_to", "family": "self:delegates_to", "sub": ident(k),
                                 "authorship": "authored", "author": r["signer"],
                                 "payload": {"scope": {"$set": sorted(sc)}, "cohort_scope": "community",
                                             "community_id": {"$group": r["obj"]}, "asserted_at": ms(now())},
                                 "refs": {"also": {"under": [ref(r["under"])]}}}
            stmts.append({"of": r["id"], "key": r["signer"], "as": "self"})
            if k in r.get("cosigners", ()):            # the delegate's second statement over the same payload
                stmts.append({"of": r["id"], "key": k, "as": "self"})
        else:
            raise SystemExit("kernel_vectors: %s: no root-lane wire form written" % r["id"])
    key_list = [{"name": k, "seed": n, "identity": k, "identity_type": keys[k], "kind": "genesis",
                 "records": "minter_supplies"} for n, k in enumerate(sorted(keys), 1)]
    reader = {"identity": None}
    if rd is not None and rd.get("anchor"):
        reader["anchor"] = {"bundle": ref(rd["anchor"], "object")}
        if rd.get("acks"):
            raise SystemExit("kernel_vectors: a reader's acknowledgements are not written here")
    place_replies(out_rows)
    place_all(out_rows, stmts, objects)
    placement = placement_of(out_rows)
    return {"keys": key_list, "placement": placement, "objects": objects, "rows": out_rows, "statements": stmts,
            "reader": reader}


def root_present(neutral, signer_pick=0):
    import root as RT
    voices = {}
    for st in neutral["statements"]:
        voices.setdefault(st["of"], []).append(st["key"])
    idt = {k["name"]: tuple(k["identity_type"]) for k in neutral["keys"]}
    bundles = []
    for label, o in neutral["objects"].items():
        p = o["payload"]
        scope = set(p["charter"]["scope"]["$set"])
        duties = tuple(sorted(scope - {"sub_delegation"}))
        ch = {"duties": duties}
        if "sub_delegation" in scope:
            ch["sub_delegation"] = duties
        rec = {k[len("{identity:"):-1]: v["$commitment"][0] for k, v in p["charter"]["recovery_commitments"].items()}
        bundles.append(RT.bundle(label, p["family_key_id"], p["version"] - 1, tuple(x["$identity"] for x in p["holders"]["$set"]),
                                 charter=ch, seats=tuple(x["$identity"] for x in p["serve_nodes"]["$set"]),
                                 stmts=tuple((h, o["iat"]) for h in voices[label]), iat=o["iat"], recovery=rec))
    grants, rows = [], []
    for label, w in neutral["rows"].items():
        p, refs = w["payload"], w.get("refs") or {}
        vs = voices[label]
        if w.get("dimension") == "trust:confers:v1":
            toks = p["scope"]["$set"]
            room = [x for x in toks if x.startswith("{group:")]
            duty = [x for x in toks if not x.startswith("{group:")]
            assert len(room) == 1 and len(duty) == 1
            k = w["sub"]["$identity"]
            grants.append(RT.grant(label, refs["head"]["label"], k, room[0][len("{group:"):-1], tuple(vs),
                                   identity=idt[k], duty=duty[0]))
        elif w["family"] == "group:roster":
            i = signer_pick % len(vs)
            to = tuple(m["key"]["$identity"] for m in p["members"]["$set"])
            rows.append(ST.found(label, vs[i], to, {}, cosigners=tuple(vs[:i] + vs[i + 1:]),
                                 consensus_protocol=p["consensus_protocol"]))
        elif w.get("dimension") == "membership:acceptance:v1":
            g = next(x for x in grants if x["id"] == refs["answers"]["label"])
            # presented as the seat the grant gives: an Offer of the grant's duty over the grant's room, the grant as
            # its bundle, for the grantee; its signer the statement's key (the acceptance's author), and the owner-binding
            # it cites among the rows it names
            cites = tuple(c["label"] for c in (refs.get("also") or {}).get("cites", ()))
            rows.append(ST.offer(label, vs[0], g["to"], g["duty"], g["scope"], "root", cites, bundle=g["id"], cites=cites))
        elif w["family"] == "ownership:.relation:.target_kind:.version":
            node = w["sub"]["$identity"]
            rows.append(ST.offer(label, node, w["author"], "owner", node, "self", (), cosigners=(w["author"],)))
        elif w["family"] == "self:delegates_to":
            k = w["sub"]["$identity"]
            sc = p["scope"]["$set"]
            duty = [x for x in sc if x != "sub_delegation"]
            under = refs["also"]["under"][0]["label"]
            rows.append(ST.offer(label, author_key(neutral, label), k, duty[0], p["community_id"]["$group"], "seat", (under,),
                                 under=under, sub="sub_delegation" in sc,
                                 cosigners=tuple(v for v in vs if v != author_key(neutral, label))))
        else:
            raise SystemExit("kernel_vectors: %s: no root-lane presentation" % label)
    rd = neutral["reader"]
    reader = RT.reader(anchor=rd["anchor"]["bundle"]["label"]) if "anchor" in rd else None
    return bundles, reader, rows, grants


def build_root_case(M, num, cid, label, case):
    grants = list(case[5]) if len(case) > 5 else [M.GA]
    on_case = M.root_answers(tuple(case[:5]) + (tuple(grants),))
    neutral = root_forward(case, grants)
    n_voices = max(len(v) for v in [[s_ for s_ in neutral["statements"] if s_["of"] == l] for l in neutral["rows"]])
    for pick in range(n_voices):
        bs, rd, rows, gs = root_present(neutral, pick)
        got = M.root_answers((case[0], bs, rd, rows, case[4], tuple(gs)))
        if got != on_case:
            raise SystemExit("kernel_vectors: case %d (%s): the presented rows answer %r, the case's rows %r (pick %d)"
                             % (num, cid, got, on_case, pick))
    prose(neutral)
    covered(neutral)
    founding_agrees(neutral)
    family_check(neutral)
    out = {"id": cid, "source": {"check": "models/causal_kernel/check_delegation.py", "case": label}}
    out.update(neutral)
    reader = neutral["reader"]
    out["questions"] = [{"fn": "seat::Seats::stands", "subject": {"key": k, "scope": s, "obj": {"label": "room", "id": "row"}},
                         "reader": reader, "expected": a} for (k, s, _), a in zip(case[4], on_case)]
    want = [x for _, _, x in case[4]]
    differs = None if on_case == want else {"expected": want, "model": on_case}
    return out, differs



# ---- the key view: the key-view set (VECTORS.md 35, 36, 71 to 74) -----------------------------------------------
# Model instants are written x1000 as milliseconds. A model row that states no instant is judged by its past alone; on
# the wire every row states one, so such a row is written at instant 0 (before every bound), and the back-translation
# must still give the model's answer (a case that needs "no instant" has no wire form and is not emitted).
KV_CASES = [
    (35, "key.view.expired_in_time_vote", "CASES", "an expired key's in-time vote"),
    (36, "key.view.cosigner_revoked_after", "CASES", "a cosigned row: C, one cosigner, revoked itself after 2"),
    (71, "key.view.wipe_no_bound", "CUT", "the thief's wipe naming nothing"),
    (72, "key.view.reader_took_up", "CUT", "and for F, whose receipt took x up"),
    (72, "key.view.reader_never_took_up", "CUT", "and for G, which never took x up"),
    (73, "key.view.final_by_ack", "CUT", "and with x final by acknowledgement"),
    # the same, one receipt placed elsewhere than the scope of the act it names (CC 2.7.5: "A receipt placed elsewhere than
    # the scope of an act it names is kept, and is no receipt of that act"): four of seven receipts become three, and x is
    # final for no one. The model's answer is over the rows with that receipt left out, as a store presents them
    (73, "key.view.final_by_ack_elsewhere", "CUT", "and with x final by acknowledgement", ("rA",)),
    (74, "key.view.rotation_unvoided", "CUT", "N2a:"),
    (74, "key.view.eviction_voids_rotation", "CUT", "N2b:"),
]


KE_CASES = [
    (31, "key.end.rotation_at_old_end", "a rotation whose old-key instant is the old record's end", False),
    (31, "key.end.rotation_before_old_end", "a rotation one instant before the old record's end", False),
    (32, "key.end.rotation_without_old_signature", "a rotation one instant before the old record's end", True),
]


def ke_case(name, drop_old_sig):
    """check_key_end's BOUNDARY world; for case 32 (P5b, an instance: the property holds over every generated world),
    the same rotation with the old key's signature left out."""
    M = importlib.import_module("check_key_end")
    rows = [dict(r) for r in dict(M.BOUNDARY)[name]]
    if drop_old_sig:
        rows = [dict(r, sigs=frozenset({r["key"]})) if r.get("succ_of") else r for r in rows]
    return rows


def ke_answer(rows):
    import key_end as KE
    S = KE.state(rows)
    return {"concluded": bool(S.C.get("qB")), "successor": KE.successor(S, "A")}


def kv_case(lst, prefix):
    M = importlib.import_module("check_key_view")
    hit = [c for c in getattr(M, lst) if c[0].startswith(prefix)]
    if len(hit) != 1:
        raise SystemExit("kernel_vectors: check_key_view %s %r found %d times" % (lst, prefix, len(hit)))
    return M, hit[0]


def kv_answer(M, lst, case, seat_rows, key_rows):
    if lst == "CASES":
        _n, rule, _s, _k, view, _v, _c = case
        v, c = M.answer(rule, seat_rows, key_rows, view)
        joiner = set(next(r for r in seat_rows if r["id"] == "x")["to"])
        return {"voices": sorted(set(v) - joiner), "concluded": c}      # the joiner's own yes is no voice
    _n, rule, _s, _k, reader, probe, seat, _w = case
    got, final = M.cut_answer(rule, seat_rows, key_rows, reader, probe, seat)
    return {"concluded": got, "final": list(final)}


def refkey(v):
    """A key name from an identity reference or a key's own reference."""
    return v.get("$identity") or v.get("$key_ref")


def subk(w):
    """A row's sub as a key name: an identity reference or a key's own reference."""
    return w["sub"].get("$identity") or w["sub"].get("$key_ref")


def kv_forward(seat_rows, key_rows, reader, elsewhere=()):
    rows, stmts, keys = {}, [], {}
    by = {r["id"]: r for r in list(seat_rows) + list(key_rows)}

    def inst(r):
        return int(r.get("at", 0)) * 1000

    def emit(label, row, voices):
        rows[label] = row
        for k in voices:
            keys.setdefault(k, None)
            stmts.append({"of": label, "key": k, "as": "self"})

    allrows = list(key_rows) + list(seat_rows)
    records = {r["key"]: r["id"] for r in allrows if r["kind"] == "rec" and not r.get("succ_of")}
    order = allrows
    # key records first (a key's own record before any row it signs), then the seat rows and the rest in their order
    found = next((r for r in seat_rows if r["kind"] == "offer" and r.get("obj") == r["id"] and r.get("scope") == "member"),
                 None)
    gname = found["id"] if found else None
    roster_found = {r["id"] for r in seat_rows if r["kind"] == "offer" and r.get("obj") == r["id"] and r.get("scope") == "self"}
    done = set()
    for r in [r for r in order if r["kind"] == "rec"] + [r for r in order if r["kind"] != "rec"]:
        if r["id"] in done:
            continue
        done.add(r["id"])
        names = tuple(r.get("names", ()))
        if r["kind"] == "rec":
            k = r["key"]
            p = {"key": {"$cose_key": k}, "identity_type": {"$set": [r.get("typ", "pseudonym")]},
                 "asserted_at": ms(int(r.get("vf") or 0) * 1000)}
            if r.get("vu") is not None:
                p["valid_until"] = ms(int(r["vu"]) * 1000)
            refs = {}
            if r.get("succ_of"):
                old = [n for n in names if by.get(n, {}).get("kind") == "rec" and by[n]["key"] == r["succ_of"]]
                assert len(old) == 1 and int(r.get("at_old") or 0) == int(r.get("vf") or 0), r["id"]
                refs["target"] = ref(old[0])
                rest = [n for n in names if n != old[0]]
            else:
                rest = list(names)
            if rest:
                refs["also"] = {"cites": refset(rest)}
            w = {"row_type": "scores", "family": "key:record", "sub": {"$key_ref": k}, "authorship": "authored",
                 "author": k, "payload": p}
            if refs:
                w["refs"] = refs
            emit(r["id"], w, (k,) + ((r["succ_of"],) if r.get("succ_of") and r["succ_of"] in r["sigs"] else ()))
        elif r["kind"] == "revoke":
            k = r["key"]
            p = {"revoked_after": ms(int(r.get("ra") or 0) * 1000), "asserted_at": ms(int(r.get("ra") or 0) * 1000)}
            w = {"row_type": "scores", "family": "key:revocation", "sub": {"$key_ref": k}, "authorship": "authored", "author": k,
                 "payload": p}
            if names:
                w["refs"] = {"trusted_through": refset(names)}
            emit(r["id"], w, (k,))
        elif r["kind"] == "ack":
            w = {"row_type": "scores", "family": "act:ack", "dimension": "act:ack:v1", "sub": ident(r["signer"]),
                 "authorship": "authored", "author": r["signer"],
                 "payload": dict({"asserted_at": ms(inst(r))}, **({"cohort_scope": "federation"} if r["id"] in elsewhere else {})),
                 "refs": {"also": {"ack": refset(names)}}}
            assert set(names) == {r["of"]}, "kernel_vectors: a receipt naming other rows than its act"
            emit(r["id"], w, (r["signer"],))
        elif r["kind"] == "offer" and r["id"] in roster_found:
            # a self roster's founding: on the wire the genesis key's own record, which the first bind names
            (k,) = r["to"]
            emit(r["id"], {"row_type": "scores", "family": "key:record", "sub": {"$key_ref": k}, "authorship": "authored",
                           "author": k, "payload": {"key": {"$cose_key": k}, "identity_type": {"$set": ["user"]},
                                                    "asserted_at": ms(0)}}, (k,))
            records[k] = r["id"]
        elif r["kind"] == "offer" and r.get("policy") == "self_roster_add":
            (k,) = r["to"]
            roster = r["obj"]
            person = by[roster]["signer"]
            heads = tuple(r.get("head") or ())
            voices = (r["signer"],) + tuple(r.get("cosigners", ()))
            for v in voices:
                if v not in records and v != k:
                    rl = "rec." + v
                    emit(rl, {"row_type": "scores", "family": "key:record", "sub": {"$key_ref": v}, "authorship": "authored",
                              "author": v, "payload": {"key": {"$cose_key": v}, "identity_type": {"$set": ["user"]},
                                                       "asserted_at": ms(0)}}, (v,))
                    records[v] = rl
            refs = {"head": ref(heads[0])}
            if heads[1:]:
                refs["further_heads"] = refset(heads[1:])
            emit(r["id"], {"row_type": "scores", "family": "identity:occurrence", "sub": {"$key_ref": k},
                           "authorship": "authored", "author": person,
                           "payload": {"identity_key_id": ident(person), "occurrence_key_id": {"$key_ref": k},
                                       "device_class": "phone", "asserted_at": ms(inst(r))}, "refs": refs},
                 voices)
        elif r["kind"] == "unseat" and r.get("policy") == "self_roster_evict":
            (k,) = r["to"]
            roster = r["obj"]
            person = by[roster]["signer"]
            heads = tuple(r.get("head") or ())
            voices = (r["signer"],) + tuple(r.get("cosigners", ()))
            cites = [n for n in names if n not in heads] + [records[v] for v in voices]
            emit(r["id"], {"row_type": "scores", "family": "identity:occurrence_revocation", "sub": {"$key_ref": k},
                           "authorship": "counted",
                           "payload": {"identity_key_id": ident(person), "occurrence_key_id": {"$key_ref": k},
                                       "revoked_at": ms(inst(r)), "effective_at": ms(inst(r)), "asserted_at": ms(inst(r))},
                           "refs": {"head": ref(heads[0]), "also": {"cites": refset(cites)}}}, voices)
        elif r["kind"] == "offer" and r["id"] == gname:
            voices = (r["signer"],) + tuple(r.get("cosigners", ()))
            dh = dict(r.get("duty_holders") or ())
            p = {"group_kind": "community", "group": {"$group": gname}, "name": gname, "version": 1,
                 "members": {"$set": [{"key": ident(k), "joined_at": ms(inst(r))} for k in sorted(r["to"])]},
                 "founded_at": ms(inst(r)), "nonce": NONCE, "consensus_protocol": r.get("consensus_protocol", ST.DEFAULT_PROTOCOL),
                 "asserted_at": ms(inst(r)), "mls": dict(MLS_V0)}
            if dh:
                p["duty_holders"] = {d: iset(ks) for d, ks in sorted(dh.items())}
            emit(r["id"], {"row_type": "scores", "family": "group:roster", "sub": {"$group": gname},
                           "authorship": "counted", "payload": p}, voices)
        elif r["kind"] == "offer" and r.get("conf") == "group" and r.get("policy") == "community_invite" and r.get("obj") == gname:
            (k,) = r["to"]
            heads = tuple(r.get("head") or ())
            voices = (r["signer"],) + tuple(r.get("cosigners", ()))
            vs = tuple(v for v in voices if v != k)
            at_group = {"cohort_scope": "community", "community_id": {"$group": gname}}
            refs = {"head": ref(heads[0])}
            cites = [n for n in names if n not in heads]
            if k in voices:
                pl, al = "prop." + r["id"], "acc." + r["id"]
                emit(pl, {"row_type": "scores", "family": "membership:.stage", "dimension": "membership:proposal:v1",
                          "sub": ident(k), "authorship": "authored", "author": vs[0],
                          "payload": {"group_kind": "community", "group": {"$group": gname}, **at_group,
                                      "subject_key_ids": iset([k]), "asserted_at": ms(inst(r)),
                                      "expires_at": ms(inst(r) + PROPOSAL_MS)}, "refs": dict(refs)}, (vs[0],))
                emit(al, {"row_type": "scores", "family": "membership:.stage", "dimension": "membership:acceptance:v1",
                          "sub": ident(k), "authorship": "authored", "author": k,
                          "payload": {"group_kind": "community", "group": {"$group": gname}, **at_group,
                                      "asserted_at": ms(inst(r))}, "refs": {"answers": ref(pl)}}, (k,))
                cites.append(al)
            if cites:
                refs["also"] = {"cites": refset(cites)}
            emit(r["id"], {"row_type": "scores", "family": "membership:.stage", "dimension": "membership:widening:v1",
                           "sub": ident(k), "authorship": "counted",
                           "payload": {"group_kind": "community", "group": {"$group": gname}, **at_group, "member": ident(k),
                                       "joined_at": ms(inst(r)), "effective_at": ms(inst(r)), "asserted_at": ms(inst(r))},
                           "refs": refs}, vs)
        else:
            raise SystemExit("kernel_vectors: %s: no key-view wire form written for this row (%s)" % (r["id"], r["kind"]))
    # a rotated key is a later key of the old key's identity: both statements of its rotation are under one iss
    ident_of, kind_of = {}, {}
    # a key of a person's self roster signs under the PERSON's identity: iss the person, kid the key
    for r in allrows:
        if r.get("policy") == "self_roster_add":
            (k,) = r["to"]
            ident_of[k] = by[r["obj"]]["signer"]
            kind_of[k] = "occurrence"
    for r in allrows:
        if r["kind"] == "rec" and r.get("succ_of"):
            ident_of[r["key"]] = ident_of.get(r["succ_of"], r["succ_of"])
            kind_of[r["key"]] = "rotated"
            records.setdefault(r["key"], r["id"])
    typ_of = {r["key"]: r.get("typ", "pseudonym") for r in allrows if r["kind"] == "rec"}
    key_list = [{"name": k, "seed": n, "identity": ident_of.get(k, k), "identity_type": [typ_of.get(k, "pseudonym")],
                 "kind": kind_of.get(k, "genesis"),
                 "records": [records[k]] if k in records else "minter_supplies"} for n, k in enumerate(sorted(keys), 1)]
    for st in stmts:
        st["as"] = {"rotated": "rotated", "occurrence": "occurrence"}.get(kind_of.get(st["key"]), "self")
    for k in key_list:
        if k["records"] == "minter_supplies":
            raise SystemExit("kernel_vectors: key %s has no record in the case" % k["name"])
        if k["name"] in {subk(w) for w in rows.values() if w["family"] == "key:record"
                         and w["payload"]["identity_type"]["$set"] == ["user"]}:
            k["identity_type"] = ["user"]
    place_all(rows, stmts)
    return own_authors({"keys": key_list, "placement": placement_of(rows), "rows": rows, "statements": stmts,
                        "reader": {"identity": reader}})


def kv_present(neutral, pick=0):
    """The seat rows and the key rows a store presents from the neutral form."""
    import key_end as KE
    voices = {}
    for st in neutral["statements"]:
        voices.setdefault(st["of"], []).append(st["key"])
    seat, keyrows = [], []
    W = neutral["rows"]
    for label, w in W.items():
        p, refs = w["payload"], w.get("refs") or {}
        names = flat_refs(refs)
        vs = voices[label]
        at = p["asserted_at"]["$ms"] // 1000
        firsts = {x["refs"]["head"]["label"] for x in W.values() if x["family"] == "identity:occurrence"
                  and W[x["refs"]["head"]["label"]]["family"] == "key:record"}
        if w["family"] == "key:record" and label in firsts:
            # the genesis key's own record that a first bind names: the self roster's founding (seat lane) and the
            # key's record (key lane, under its own id)
            k = subk(w)
            seat.append(ST.offer(label, k, (k,), "self", "@", "self"))
            keyrows.append(KE.rec(label + "#rec", k, at, None, names=(), typ=p["identity_type"]["$set"][0], sigs=frozenset(vs)))
            continue
        if w["family"] == "identity:occurrence":
            k = refkey(p["occurrence_key_id"])
            heads = tuple(x["label"] for x in [refs["head"]] + list(refs.get("further_heads", ())))
            roster = next(l for l in firsts if l in neutral_past(neutral, label) | {refs["head"]["label"]})
            a = author_key(neutral, label)
            cos = tuple(v for v in vs if v != a)
            seat.append(ST.offer(label, a, k, "self", roster, "group", names, head=heads,
                                 policy="self_roster_add", counted="self", cosigners=cos))
            continue
        if w["family"] == "identity:occurrence_revocation":
            k = refkey(p["occurrence_key_id"])
            roster = next(l for l in firsts if l in neutral_past(neutral, label))
            heads = (refs["head"]["label"],)
            # the proof of the signers (each voice's key record) is no row the eviction acts on
            proof = {x["label"] for x in refs.get("also", {}).get("cites", ()) if W[x["label"]]["family"] == "key:record"
                     and subk(W[x["label"]]) in vs}
            nm = tuple(n for n in names if n not in proof)
            seat.append(ST.unseat(label, vs[0], k, "self", roster, "group", nm, head=heads,
                                  policy="self_roster_evict", counted="self", cosigners=tuple(vs[1:])))
            continue
        if w["family"] == "key:record":
            k = subk(w)
            succ = at_old = None
            if "target" in refs:
                old = W[refs["target"]["label"]]
                succ = subk(old)
                at_old = at
            keyrows.append(KE.rec(label, k, at, p["valid_until"]["$ms"] // 1000 if "valid_until" in p else None,
                                  names=names, typ=p["identity_type"]["$set"][0], succ_of=succ, at_old=at_old,
                                  sigs=frozenset(vs)))
        elif w["family"] == "key:revocation":
            keyrows.append(KE.revoke(label, subk(w), p["revoked_after"]["$ms"] // 1000, names=names))
        elif w.get("dimension") == "act:ack:v1":
            (of,) = [x["label"] for x in refs["also"]["ack"]]
            if stated_of(w) != stated_of(W[of]):
                continue         # a receipt placed elsewhere than the act it names is kept, and is no receipt of it (CC 2.7.5)
            seat.append(CK.row(label, "ack", author_key(neutral, label), names, of=of, at=at))
        else:
            seat += [r for r in present({"keys": neutral["keys"], "statements": neutral["statements"],
                                         "rows": {label: w, **{l: x for l, x in W.items() if x["family"] == "group:roster"
                                                               or x.get("dimension") == "membership:proposal:v1"}}}, pick)
                     if r["id"] == label]
            seat[-1] = dict(seat[-1], at=at)  # every wire row states an instant; 0 is presented as 0
    return seat, keyrows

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
    if replaced:
        M, roots = root_replacements()
        for num, cid, label, case in roots:
            c, differs = build_root_case(M, num, cid, label, case)
            out.append((num, c))
            notes.append({"vector": num, "id": cid, "replaces": num, "differs": differs})
    out = [c for _, c in sorted(out, key=lambda x: x[0])]
    return {"form": FORM, "constitution": CONSTITUTION, "cases": out}, notes


def build_kv_set():
    """The key-view set: each case written as wire rows, read back as a store presents them, answered by the model
    over the presented rows under every choice of a counted row's presented signer; it must equal the model's answer
    over the case's own rows."""
    out = []
    for num, cid, name, drop in KE_CASES:
        rows = ke_case(name, drop)
        want = ke_answer(rows)
        n = kv_forward([], rows, None)
        sr, kr = kv_present(n)
        if ke_answer(sr + kr) != want:
            raise SystemExit("kernel_vectors: case %d (%s): the presented rows answer otherwise" % (num, cid))
        prose(n)
        # 31: the old key's statement on the rotation sits at its record's end, outside it: the case's point
        if cid == "key.end.rotation_at_old_end":
            for st in n["statements"]:
                if (st["of"], st["key"]) == ("qB", "A"):
                    st["outside_record"] = True
        covered(n)
        family_check(n)
        src = ("P5b, an instance: the boundary world 'a rotation one instant before the old record's end' with the old "
               "key's statement left out" if drop else name)
        c = {"id": cid, "source": {"check": "models/causal_kernel/check_key_end.py", "case": src}}
        c.update(n)
        c["questions"] = [{"fn": "key_end::conclude_rule", "subject": {"label": "qB", "id": "row"}, "expected": want["concluded"]},
                          {"fn": "key_end::successor", "subject": {"key": "A"}, "expected": want["successor"]}]
        out.append((num, c))
    for num, cid, lst, pre, *opt in KV_CASES:
        elsewhere = set(opt[0]) if opt else set()
        M, case = kv_case(lst, pre)
        want = kv_answer(M, lst, case, [r for r in case[2] if r["id"] not in elsewhere], list(case[3]))
        if elsewhere and want == kv_answer(M, lst, case, list(case[2]), list(case[3])):
            raise SystemExit("kernel_vectors: %s: the receipt placed elsewhere changes no answer" % cid)
        reader = case[4] if lst == "CUT" else None
        n = kv_forward(case[2], case[3], reader, elsewhere)
        npick = max(sum(1 for st in n["statements"] if st["of"] == l) for l in n["rows"])
        for pick in range(npick):
            sr, kr = kv_present(n, pick)
            got = kv_answer(M, lst, case, sr + kr, []) if not case[3] else kv_answer(M, lst, case, sr, kr)
            if got != want:
                raise SystemExit("kernel_vectors: case %d (%s): the presented rows answer %r, the case's rows %r (pick %d)"
                                 % (num, cid, got, want, pick))
        prose(n); covered(n); founding_agrees(n); family_check(n)
        c = {"id": cid, "source": {"check": "models/causal_kernel/check_key_view.py", "case": case[0]}}
        if elsewhere:
            c["source"]["note"] = ("receipts %s are placed at federation, elsewhere than the community scope of x: kept, and no "
                                   "receipt of x (CC 2.7.5); the model's answer is over the rows with them left out"
                                   % ", ".join(sorted(elsewhere)))
        c.update(n)
        qs = [{"fn": "seat::conclude", "subject": {"label": "x", "id": "row"}, "reader": n["reader"],
               "expected": want["concluded"]}]
        if "voices" in want:
            qs.append({"fn": "seat::voices_with", "subject": {"label": "x", "id": "row"}, "expected": want["voices"]})
        if "final" in want:
            qs.append({"fn": "seat::final_by_ack", "subject": {"label": "x", "id": "row"}, "expected": want["final"]})
        c["questions"] = qs
        out.append((num, c))
    return {"form": FORM, "constitution": CONSTITUTION, "cases": [c for _, c in sorted(out, key=lambda x: x[0])]}, []

# ---- the persons set ----------------------------------------------------------------------------------------------
# (vector number, id, model list, case name or a constructed world's name, the question)
PS_CASES = [
    (26, "persons.first_key", "CASES", "the first key of a self roster, at a row naming the roster"),
    (26, "persons.device_added", "CASES", "a key added by the roster's count, at a row naming the addition"),
    (26, "persons.device_not_yet", "CASES", "the same key at a row that does not have the addition in its past: no person yet"),
    (27, "persons.device_evicted", "CASES", "the third key evicted by the roster's count, at a row naming the eviction: no person"),
    (27, "persons.others_keep_person", "CASES", "the other keys keep their person after the eviction"),
    (27, "persons.revoked_key", "CASES", "the key's own revocation in the row's past ends its person (the liveness half)"),
    (27, "persons.revocation_not_in_past", "CASES", "the key's revocation not in the row's past"),
    (75, "persons.keys_two_devices_one_evicted", "PERSON_KEYS_CASES", "a person with two live devices and one evicted: its genesis key and the two"),
    (75, "persons.keys_device_revoked", "PERSON_KEYS_CASES", "a device that revoked itself is no live key"),
    # persons.keys_device_revoked_all retired in 0.7.4: a key's own revocation voids no row of its device list (D12), so the
    # revoke-all world reads as its by-past twin
    (75, "persons.keys_genesis_revoked", "PERSON_KEYS_CASES", "a person whose genesis key revoked itself in the seat lane keeps its devices (CC 3.3.6.4: nothing is reserved to the "
     "genesis key)"),
    (76, "persons.keys_agent_key_named", "BUILT", "agent_key_named"),
    (76, "persons.keys_agent_key_unnamed", "BUILT", "agent_key_unnamed"),
    (77, "persons.occurrence_of_itself", "BUILT", "occurrence_of_itself"),
    (30, "persons.device_speaks_for_person", "COUNT_CASES", "a person's device key speaks for its person: met"),
    (78, "persons.nodes_two_bound", "NODES_CASES", "an owner with two bound nodes"),
    (78, "persons.nodes_rebound_new_owner", "BUILT", "rebound_o2"),
    (78, "persons.nodes_rebound_old_owner", "BUILT", "rebound_o1"),
    (78, "persons.nodes_two_owners", "NODES_CASES", "a node bound to two live owners is neither's"),
    # 0.19.0 (KEY_IN_ROOM.md 2e): what a removal from a list of keys ends, and what it leaves alone
    (83, "persons.removed_by_a_list_that_never_had_it", "BUILT", "strangers_removal"),
    (84, "persons.every_device_replaced", "BUILT", "every_device_replaced"),
    # (whose a seat is that names a device removed since has no wire form here: a seat names an identity, so the device must have had one of its own when the room
    # took it in. Its scenes are in check_key_in_room.py and the crate's seat.json)
    # persons.room_record_bind / room_record_alone ("a record with a room beside a plain record") are STOPPED: a record with a
    # `room` is a room key's record, and its wire form needs the room's own material (the room community, the key's
    # kem_xwing_pubkey and seat_commitment: the voices set writes them), which this persons forward does not write; the
    # model's cases are in check_key_person.py ("a record with a room beside a plain record").
    # Six model cases are written in another shape here: a receipt (`act:ack`) acknowledges acts of one placement, and a bind
    # (an occurrence, placed at `self`) with a second plain record (a key:record, placed at `federation`) in one receipt cannot
    # be one receipt. The same situations are the cases with binds on each record (the receipt names the binds only), and the
    # two persons' rosters case with a bind on each record. STOPPED here: "binds on the first record, both records held",
    # "binds on the second record, both records held", "the records state different instants: no effect, the first / second
    # record's bind stands", "one key on two persons' rosters is nobody's, though the first person has two records", "the
    # first person's two records do not make k2 a key of two persons when k2 is on one only".
    # persons.only_second_other_bind ("the first record's bind is not held") is not here either: k2 is in no row of its world.
    # persons.two_records_stranger ("a key not on it has none") is not here: the key appears in no row, so the wire has no
    # statement of it to ask about; the model's case is in check_key_person.py.
    # 0.7.17 (the ruling of 2026-12-18; CC 2.6.1.1, CC 2.4.1.1 "Which record begins a self"): two records of one key that name
    # each other not, both typed `user`, each its own `sub`'s author, found ONE self roster.
    (79, "persons.two_records_alone", "CASES", 'two alike records of k1, no binds: the key alone is the roster'),
    (79, "persons.second_record_only", "CASES", 'a reader holding only the second record: the key alone is the roster'),
    (79, "persons.binds_each_first", "CASES", "binds on each record: the first record's bind stands"),
    (79, "persons.binds_each_second", "CASES", "binds on each record: the second record's bind stands (one head, two binds)"),
    (79, "persons.only_first_record", "CASES", 'a reader holding only the first record reads its bind alone'),
    (79, "persons.only_second_record", "CASES", 'a reader holding only the second record reads its bind alone'),
    (79, "persons.instants_each_binds", "CASES", "the records state different instants: no effect, binds on each record stand"),
    (79, "persons.two_persons_two_records", "CASES", "one key on two persons' rosters is nobody's, the first person's records both carrying binds: its other keys keep it"),
    (79, "persons.two_persons_key_kept", "CASES", "one key on two persons' rosters is nobody's: the first person's key on its second record keeps its person"),
    (79, "persons.eviction_other_record", "CASES", 'a key evicted on the first record is out of the roster of the second record too'),
    (79, "persons.eviction_other_record_concurrent", "CASES", "the eviction concurrent with a bind on the second record, a row naming the head the eviction names: one head, out (CC 3.3.6.4 rule 4)"),
]


def ps_world(M, lst, name):
    """The model rows of a persons case and what is asked of them: (rows, question kind, subject key)."""
    if lst == "BUILT" and name in ("room_resignation", "room_key_grant"):
        # a private room founded by two one-key voices' first keys, v1 and w1 (each voice founded at scope `key`), and v1's
        # voice adding a second room key v2. Then v1's voice resigns from the room under its first key (G9: a
        # withdrawal of its founding seat), or v2 seals the room's epoch key to w1's room key (a key grant: Other)
        base = [M.found("V", "v1", "key"), M.found("W", "w1", "key"),
                ST.offer(ROOM, "v1", ("v1", "w1"), "member", "@", "self", ("V", "W"), cosigners=("w1",),
                         membership="private"),
                M.add("av2", "V", "v2", ("v1",), ("V",), "key")]
        if name == "room_resignation":
            return base + [ST.withdraw("rs", "v1", ROOM, (ROOM, "av2"))], "holders", "v1", ["w1"]
        return base + [dict(CK.row("kg", "note", "v2", (ROOM, "av2")), grant=True, to=("w1",), head=(ROOM,))], \
            "person_keys", "v1", \
            ["v1", "v2"]
    if lst == "BUILT" and name == "device_revoked_all":
        # the case of "a device that revoked itself is no live key" with brv written with NO revoked_after: revoke-all
        # (CC 2.4.1.1), voiding p1b's statement on a1c too. The model's unseat is an end by past, so this world is
        # answered by the key-view model (ps_keyview_keys), which reads the same row as the key's revoke-all
        return M.PKW + [M.BREC, dict(M.BRV, revoke_all=True)], "person_keys", "p1", None
    if lst == "BUILT" and name in ("agent_key_named", "agent_key_unnamed"):
        # an agent's key added to p1's roster by its count, its own record registering an agent. A key's kind on a list is read at the row that adds it
        # (KEY_KIND.md 5c): the add names the agent's record, and the key is none of p1's; the add names none of it, and the record is only held: a fourth key
        aag = M.add("aag", "S1", "ag", ("p1", "p1b"), ("a1c",))
        agrec = ST.offer("agrec", "ag", "ag", "registered", "ag", "self", identity=("agent",))
        if name == "agent_key_named": aag = dict(aag, names=tuple(aag["names"]) + ("agrec",))
        return M.PKW + [agrec, aag], "person_keys", "p1", None
    if lst == "BUILT" and name == "occurrence_of_itself":
        # the canonical-1 shape: an occurrence naming the genesis key itself (one statement, the key its own identity),
        # presented as Other: it seats nothing new
        occ = CK.row("occ", "note", "k1", ("S",))
        return [M.S, occ, M.at(("occ",))], "person_at", "k1", None
    if lst == "BUILT" and name == "strangers_removal":
        # p3's list (p3 and p3b) removes o1's key, which it never had, beside o1's binding of the node n1: "The roster that seats it revokes it by its count"
        # (CC 2.4.1.1), so nothing of o1's ends and n1 is o1's as before
        return [M.NB1, M.SP[3], M.add("a3b", "S3", "p3b", ("p3",), ("S3",)), M.evict("e3", "S3", "o1", ("p3", "p3b"), ("a3b",))], "nodes_of", "o1", None
    if lst == "BUILT" and name == "every_device_replaced":
        # p1 bound the node n1; p1's list removes the first key, adds p1e on top of that, and then removes p1b: p1e is the one key left, and the node is p1's
        gone = M.evict("f1", "S1", "p1", ("p1b", "p1"), ("a1b",))
        return [M.SP[1], M.P1B, M.bind("nb", "n1", "p1"), dict(gone, names=tuple(gone["names"]) + ("nb",)),
                M.add("f2", "S1", "p1e", ("p1b",), ("f1",)), M.evict("f3", "S1", "p1b", ("p1b", "p1e"), ("f2",))], "nodes_of", "p1", None
    if lst == "BUILT" and name in ("rebound_o2", "rebound_o1"):
        # a node changes owner in 0.5.x by two rows (ruled): its owner's withdraws of the old binding, then a new first
        # binding cosigned by the node's key; the same answers as the model's one-row re-binding
        return [M.NB1, M.NB2, M.NWB, M.bind("nb", "n1", "o2")], "nodes_of", name[-2:], None
    for case in getattr(M, lst):
        if case[0] == name:
            break
    else:
        raise SystemExit("kernel_vectors: no case %r in %s" % (name, lst))
    if lst == "CASES":
        return list(case[1]), "person_at", case[2], case[3]
    if lst == "PERSON_KEYS_CASES":
        return list(case[1]), "person_keys", case[2], case[3]
    if lst == "NODES_CASES":
        return list(case[1]), "nodes_of", case[2], case[3]
    if lst == "COUNT_CASES":
        return list(case[1]), "met", case[2], case[3]
    raise SystemExit(lst)


def ps_persons(rows):
    """The keys of a persons world (the asker x apart) and its persons (each self roster's genesis key)."""
    ks = sorted({v for r in rows for v in (r["signer"],) + tuple(r.get("cosigners", ())) + tuple(r.get("to", ()))
                 if isinstance(v, str)} - {"x"})
    gs = sorted({r["signer"] for r in rows if r["kind"] == "offer" and r.get("obj") == r["id"]
                 and r.get("scope") in ("self", "key")} - {"x"})     # a self roster's genesis key, a voice's first room key
    return ks, gs


def ps_keyview_keys(rows, k, gs):
    """person_keys read by the key-view model (check_key_view.py: key_end counts_by, the voices step of every count),
    for a world holding a revoke-all key revocation. Each such row (`revoke_all`, a seat-lane unseat that ends the key
    by past) is also the key lane's `revoke` with `ra` 0: no instant is before it, so every signature of the key is
    void, those in its past included (the wire's absent `revoked_after`). Every seat row is given an instant after
    zero (its place in the order), as the wire's `asserted_at` does. Both the world's rows and the presented rows are
    read here, so the back-check compares the model with itself over two presentations of one world."""
    V = importlib.import_module("check_key_view")
    KE, EW, CKM = V.KE, V.EW, V.CK
    seat = [dict(r, at=i + 1) if "at" not in r else r for i, r in enumerate(rows)]
    keyrows = [KE.revoke(r["id"] + "#key", r["signer"], 0, names=tuple(r.get("names", ())))
               for r in rows if r.get("revoke_all")]
    KS, roster, final = V.plain(seat, keyrows, V.RULE)
    ST.KEY_VIEW.append(lambda rid, kk: KE.counts_by(KS, rid, kk, None, final, roster))
    try:
        for m in ("_READER_MEMO", "_VOID_MEMO", "_EMEMO", "_SEATS_OF"):
            getattr(ST, m).clear()
        S = CKM.concluded(CKM.kept(list(EW.opened(seat))), V.RULE)
        return {"person_keys": sorted(ST.person_keys(S, k)), "all": {g: sorted(ST.person_keys(S, g)) for g in gs}}
    finally:
        ST.KEY_VIEW.pop()
        for m in ("_READER_MEMO", "_VOID_MEMO", "_EMEMO", "_SEATS_OF"):
            getattr(ST, m).clear()


def ps_answer(M, rows, q, k, who):
    """The model's answer: the question's own first, then the person map for every key at the row asked and each
    person's live keys (person_at worlds), and for owner worlds the one owner reading of each bound node."""
    ks, gs = who                          # read from the world's own rows, so both sides ask the same keys
    if any(r.get("revoke_all") for r in rows):
        if q != "person_keys":
            raise SystemExit("kernel_vectors: a revoke-all world is asked person_keys only")
        return ps_keyview_keys(rows, k, gs)
    if q == "person_at":
        S = M.concluded_set(rows)
        return {"person_at": M.answer(rows, k), "every": {x: M.answer(rows, x) for x in ks},
                "person_keys": {g: sorted(ST.person_keys(S, g)) for g in gs}}
    if q == "person_keys":
        S = M.concluded_set(rows)
        return {"person_keys": sorted(ST.person_keys(S, k)), "all": {g: sorted(ST.person_keys(S, g)) for g in gs}}
    if q == "nodes_of":
        S = M.concluded_set(rows)
        nodes = sorted({r["obj"] for r in rows if r["kind"] == "offer" and r.get("scope") == "owner"})
        return {"nodes_of": sorted(ST.nodes_of(S, k)), "owner": {n: ST.Seats(S).owner(n) for n in nodes}}
    if q == "holders":
        S = M.concluded_set(rows)
        return {"holders": sorted(ST.Seats(S).holders("member", ROOM)),
                "person_keys": {g: sorted(ST.person_keys(S, g)) for g in gs}}
    if q == "met":
        S = M.concluded_set(rows)
        return {"concluded": M.concludes(rows, k), "person_keys": {g: sorted(ST.person_keys(S, g)) for g in gs}}
    raise SystemExit(q)


def ps_forward(rows):
    """Wire rows for a persons world. Every key has its own key:record, a row of the case (no minter-supplied
    record): a genesis key's FIRST key:record founds its self roster (the founding row's wire source), so a store
    sees each one. A running clock gives every row a strictly later `asserted_at` than the one before it, in emission
    (causal) order, as `forward()`'s `now()` does. A self-ended `registered` unseat is a key:revocation at its own
    instant, `revoked_after` the same: an end by PAST (the model's unseat), after every row in its past; a row of the
    model marked `revoke_all` is written with no `revoked_after` (the wire's revoke-all)."""
    by = {r["id"]: r for r in rows}
    out, stmts, keys = {}, [], {}
    clock = [0]

    def now():
        clock[0] += 1000
        return clock[0]

    def emit(label, row, voices, kind=None):
        out[label] = row
        for v in voices:
            stmts.append({"of": label, "key": v})

    founding = {}
    for r in rows:
        if r["kind"] == "offer" and r.get("obj") == r["id"] and r.get("scope") == "self":
            founding.setdefault(r["to"][0], r["id"])         # a key's first founding record names its renewals
    # every record of one key that begins a self is a founding row (CC 2.4.1.1: "Renewals that do not name each other all count")
    founding_ids = {r["id"] for r in rows if r["kind"] == "offer" and r.get("obj") == r["id"] and r.get("scope") == "self"}
    added = {r["to"][0]: by[r["obj"]]["signer"] for r in rows if r.get("policy") == "self_roster_add"}
    regs = {r["to"][0]: r for r in rows if r["kind"] == "offer" and r.get("scope") == "registered" and r["obj"] == r["to"][0]}
    record = {}

    def rec_payload(k, idt, valid=False, at=None):
        p = {"key": {"$cose_key": k}, "identity_type": {"$set": list(idt)},
             "asserted_at": ms(now() if at is None else at)}
        if valid or set(idt) & {"node", "agent"}:
            p["valid_until"] = ms(SUPPLIED_UNTIL_MS)
        return p

    def ensure(k):
        """A key's own first record, before any row it signs (unless the case writes it: a founding or a registration)."""
        if k in record or k in founding:
            return
        if k in regs and regs[k]["id"] not in founding_ids:
            return                                           # the case's own registration row is its record
        idt = ("node",) if any(r.get("scope") == "owner" and r["obj"] == k for r in rows) else ("user",)
        record[k] = "rec." + k
        emit("rec." + k, {"row_type": "scores", "family": "key:record", "sub": {"$key_ref": k}, "authorship": "authored",
                          "author": k, "payload": rec_payload(k, idt)}, (k,))

    answers = {}                     # an occurrence's label -> the answer rows (objection:assent) that landed it

    def landed_by(ids):
        """The answers of every change among `ids` and in their past (a row that names a head holds the answers that
        landed it: a change stands by them, CC 3.3.6.4)."""
        seen, todo, out = set(), list(ids), []
        while todo:
            i = todo.pop()
            if i in seen or i not in by:
                continue
            seen.add(i)
            out += answers.get(i, [])
            todo += list(by[i].get("names", ()))
        return out

    def refs_of(names, heads=()):
        refs = {}
        if heads:
            refs["head"] = ref(heads[0])
            if heads[1:]:
                refs["further_heads"] = refset(heads[1:])
        names = tuple(names) + tuple(a for a in landed_by(tuple(names) + tuple(heads)) if a not in names)
        rest = [n for n in names if n not in heads]
        if rest:
            refs["also"] = {"cites": refset(rest)}
        return refs

    gname = next((r["id"] for r in rows if r["kind"] == "offer" and r.get("obj") == r["id"] and r.get("scope") == "member"), None)
    for r in rows:
        names = tuple(r.get("names", ()))
        heads = tuple(r.get("head") or ())
        voices = (r["signer"],) + tuple(r.get("cosigners", ()))
        admitted = tuple(r["to"]) if r.get("policy") == "self_roster_add" else ()
        # 0.6.12 (CC 3.3.6.4): an occurrence carries the proposer's statement and the new key's alone; every other
        # approving roster key answers by an `objection:assent:v1` row naming the occurrence
        approvers = tuple(v for v in voices if v not in admitted and v != r["signer"]) if admitted else ()
        if admitted:
            voices = (r["signer"],) + admitted
        later = []                       # a device's own record is timed AFTER the occurrence that admits it
        for v in voices + approvers + admitted:
            if v not in added or v in founding:
                ensure(v)
            elif v not in record and not (v in regs and regs[v] is not r and rows.index(regs[v]) < rows.index(r)) \
                    and regs.get(v) is not r:
                # a device key's own record (an occurrence key): after the occurrence that admits it (below)
                record[v] = "rec." + v
                later.append(v)
        if r["kind"] == "offer" and r["id"] in founding_ids:
            (k,) = r["to"]
            w = {"row_type": "scores", "family": "key:record", "sub": {"$key_ref": k}, "authorship": "authored",
                 "author": k, "payload": rec_payload(k, ("user",))}
            if names:
                w["refs"] = refs_of(names)
            emit(r["id"], w, (k,))
            record.setdefault(k, r["id"])
        elif r["kind"] == "offer" and r.get("scope") == "registered" and r["obj"] == r["to"][0]:
            (k,) = r["to"]
            idt = tuple(r.get("identity") or ("user",))
            nm = names
            if k in founding:
                # a renewal record of the genesis key: it names the key's first record (the founding)
                nm = (founding[k],) + tuple(n for n in names if n != founding[k])
            w = {"row_type": "scores", "family": "key:record", "sub": {"$key_ref": k}, "authorship": "authored",
                 "author": k, "payload": rec_payload(k, idt)}
            if nm:
                w["refs"] = refs_of(nm)
            emit(r["id"], w, (k,))
            record.setdefault(k, r["id"])
        elif r["kind"] == "unseat" and r.get("scope") == "registered" and r["obj"] == r["signer"] == r["to"][0]:
            k = r["signer"]
            at = now()
            p = {"asserted_at": ms(at)} if r.get("revoke_all") else {"revoked_after": ms(at), "asserted_at": ms(at)}
            w = {"row_type": "scores", "family": "key:revocation", "sub": {"$key_ref": k}, "authorship": "authored",
                 "author": k, "payload": p}
            if names:
                w["refs"] = {"trusted_through": refset(names)}
            emit(r["id"], w, (k,))
        elif r.get("policy") == "self_roster_add":
            (k,) = r["to"]
            person = by[r["obj"]]["signer"]
            emit(r["id"], {"row_type": "scores", "family": "identity:occurrence", "sub": {"$key_ref": k}, "authorship": "authored",
                           "author": person,
                           "payload": {"identity_key_id": ident(person), "occurrence_key_id": {"$key_ref": k},
                                       "device_class": "phone", "asserted_at": ms(now())}, "refs": refs_of(names, heads)},
                 voices)
            for v in approvers:
                al = "as.%s.%s" % (r["id"], v)
                emit(al, {"row_type": "scores", "family": "objection:.state", "dimension": "objection:assent:v1",
                          "sub": ident(person), "authorship": "authored", "author": v,
                          "payload": {"cohort": "self", "cohort_key_id": ident(person), "cohort_scope": "self",
                                      "asserted_at": ms(now())}, "refs": {"answers": ref(r["id"])}}, (v,))
                answers.setdefault(r["id"], []).append(al)
        elif r.get("policy") == "self_roster_evict":
            (k,) = r["to"]
            person = by[r["obj"]]["signer"]
            rf = refs_of(names, heads)
            cites = [x["label"] for x in rf.get("also", {}).get("cites", ())] + [record.get(v, founding.get(v)) for v in voices]
            rf["also"] = {"cites": refset(cites)}
            at = now()
            emit(r["id"], {"row_type": "scores", "family": "identity:occurrence_revocation", "sub": {"$key_ref": k},
                           "authorship": "counted",
                           "payload": {"identity_key_id": ident(person), "occurrence_key_id": {"$key_ref": k},
                                       "revoked_at": ms(at), "effective_at": ms(at), "asserted_at": ms(at)}, "refs": rf},
                 voices)
        elif r["kind"] == "note" and r["id"] == "occ":
            (k,) = voices
            emit(r["id"], {"row_type": "scores", "family": "identity:occurrence", "sub": ident(k), "authorship": "authored",
                           "author": k, "payload": {"identity_key_id": ident(k), "occurrence_key_id": ident(k),
                                                    "device_class": "server", "asserted_at": ms(now())},
                           "refs": refs_of((), names)}, (k,))
        elif r["kind"] == "note" and r["id"] == "at":
            # the row asked at: the asker's receipt of the rows it names (seat lane: Other)
            emit(r["id"], {"row_type": "scores", "family": "act:ack", "dimension": "act:ack:v1", "sub": ident(r["signer"]),
                           "authorship": "authored", "author": r["signer"], "payload": {"asserted_at": ms(now())},
                           "refs": {"also": {"ack": refset(tuple(names) + tuple(a for a in landed_by(names) if a not in names))}}},
                 (r["signer"],))
        elif r["kind"] == "offer" and r.get("scope") == "owner" and r.get("conf") == "self":
            (owner,) = r["to"]
            node = r["obj"]
            if set(voices) - {owner, node}:
                raise SystemExit("kernel_vectors: %s: an owner binding signed by other keys" % r["id"])
            w = {"row_type": "delegates_to", "family": "ownership:.relation:.target_kind:.version",
                 "dimension": "ownership:responsible_party:node:v1", "sub": ident(node), "authorship": "authored",
                 "author": owner, "payload": {"delegation_purpose": "owner_binding", "cohort_scope": "self",
                                              "asserted_at": ms(now())}}
            if names:
                raise SystemExit("kernel_vectors: %s: an owner binding names no row in 0.5.x (a re-binding is a withdraws "
                                 "then a new first binding)" % r["id"])
            emit(r["id"], w, tuple(dict.fromkeys(voices)))
        elif r["kind"] == "withdraw" and by.get(r["target"], {}).get("scope") == "owner":
            t = by[r["target"]]
            (owner,) = t["to"]
            if r["signer"] != owner:
                raise SystemExit("kernel_vectors: %s: a binding's withdrawal by another than its owner" % r["id"])
            emit(r["id"], {"row_type": "withdraws", "family": "ownership:.relation:.target_kind:.version",
                           "sub": ident(t["obj"]), "authorship": "authored", "author": owner,
                           "payload": {"asserted_at": ms(now())}, "refs": {"target": ref(r["target"])}}, (owner,))
        elif r["kind"] == "offer" and r["id"] == gname:
            at = now()
            p = {"group_kind": "community", "group": {"$group": gname}, "name": gname, "version": 1,
                 "members": {"$set": [{"key": ident(k), "joined_at": ms(at)} for k in sorted(r["to"])]},
                 "founded_at": ms(at), "nonce": NONCE,
                 "consensus_protocol": r.get("consensus_protocol", ST.DEFAULT_PROTOCOL), "asserted_at": ms(at),
                 "cohort_scope": "community", "community_id": {"$group": gname}, "mls": dict(MLS_V0)}
            # a world's founding record that states no `duty_holders` is the older presentation, which has no wire form:
            # a record several persons sign names who holds `moderate` (CC 4.5.4, founding_duty_holders_unnamed). It is
            # written naming every signer, so that it stands as the world's own row does (#224)
            dh = dict(r.get("duty_holders") or ()) or ({"moderate": tuple(sorted(voices))} if len(voices) > 1 else {})
            if dh:
                p["duty_holders"] = {d: iset(ks) for d, ks in sorted(dh.items())}
            w = {"row_type": "scores", "family": "group:roster", "sub": {"$group": gname}, "authorship": "counted",
                 "payload": p}
            if names:
                w["refs"] = refs_of(names)
            emit(r["id"], w, voices)
        elif r["kind"] == "offer" and r.get("policy") == "community_invite" and r.get("obj") == gname:
            (k,) = r["to"]
            vs = tuple(v for v in voices if v != k)
            at_group = {"cohort_scope": "community", "community_id": {"$group": gname}}
            rf = refs_of(names, heads)
            cites = [x["label"] for x in rf.get("also", {}).get("cites", ())]
            if k in voices:
                pl, al = "prop." + r["id"], "acc." + r["id"]
                pat = now()
                emit(pl, {"row_type": "scores", "family": "membership:.stage", "dimension": "membership:proposal:v1",
                          "sub": ident(k), "authorship": "authored", "author": vs[0],
                          "payload": {"group_kind": "community", "group": {"$group": gname}, **at_group,
                                      "subject_key_ids": iset([k]), "asserted_at": ms(pat), "expires_at": ms(pat + PROPOSAL_MS)},
                          "refs": {"head": ref(heads[0])}}, (vs[0],))
                emit(al, {"row_type": "scores", "family": "membership:.stage", "dimension": "membership:acceptance:v1",
                          "sub": ident(k), "authorship": "authored", "author": k,
                          "payload": {"group_kind": "community", "group": {"$group": gname}, **at_group,
                                      "asserted_at": ms(now())}, "refs": {"answers": ref(pl)}}, (k,))
                cites.append(al)
            if cites:
                rf["also"] = {"cites": refset(cites)}
            at = now()
            emit(r["id"], {"row_type": "scores", "family": "membership:.stage", "dimension": "membership:widening:v1",
                           "sub": ident(k), "authorship": "counted",
                           "payload": {"group_kind": "community", "group": {"$group": gname}, **at_group, "member": ident(k),
                                       "joined_at": ms(at), "effective_at": ms(at), "asserted_at": ms(at)}, "refs": rf}, vs)
        else:
            raise SystemExit("kernel_vectors: %s: no persons wire form for this row (%s)" % (r["id"], r["kind"]))
        # The device signs the occurrence that admits it (its possession statement), and a statement must fall inside
        # a record of its key: so the record takes the occurrence's own instant (emitted after it, never before).
        adm_at = out[r["id"]]["payload"]["asserted_at"]["$ms"] if later else None
        for v in later:
            if v not in admitted:
                raise SystemExit("kernel_vectors: %s: %s signs before the occurrence that admits it" % (r["id"], v))
            emit("rec." + v, {"row_type": "scores", "family": "key:record", "sub": {"$key_ref": v},
                              "authorship": "authored", "author": v,
                              "payload": rec_payload(v, ("user",), at=adm_at)}, (v,))
    # keys: a device key is an occurrence key of its person (its iss the person's); every other key is genesis
    names_ = sorted({st["key"] for st in stmts})
    key_list = []
    for n, k in enumerate(names_, 1):
        recw = [l for l, w in out.items() if w["family"] == "key:record" and subk(w) == k]
        idt = sorted(set(x for l in recw for x in out[l]["payload"]["identity_type"]["$set"]))
        # an agent is its own identity (owned through an owner binding), never a device of the person whose roster
        # lists it: its key signs under its own iss, and only its possession statement sits on the add
        kind = "occurrence" if k in added and k not in founding and "agent" not in idt else "genesis"
        key_list.append({"name": k, "seed": n, "identity": added[k] if kind == "occurrence" else k, "identity_type": idt,
                         "kind": kind, "records": recw})
    kinds = {k["name"]: k["kind"] for k in key_list}
    for st in stmts:
        st["as"] = "self" if kinds[st["key"]] == "genesis" else kinds[st["key"]]
    place_all(out, stmts)
    return own_authors({"keys": key_list, "placement": placement_of(out), "rows": out, "statements": stmts,
                        "reader": {"identity": None}})


def ps_present(neutral, pick=0, held=False):
    """The seat-lane rows a store presents for the persons readings (pass 3's set): a genesis key's FIRST key:record
    is its self roster's founding (no `registered` Offer for it); any other key:record a `registered` Offer over the
    key; a key:revocation the key's own unseat of that seat; an identity:occurrence naming another key an addition,
    one naming the genesis key itself Other; an occurrence_revocation an eviction; an act:ack Other.
    A further room key's own record is HELD until the add that cites it concludes (G36, ruled 2026-11-30): the add is
    presented without it among its names, and `held` presents the set before the record is admitted (no record row)."""
    W = neutral["rows"]
    kinds = {k["name"]: k["kind"] for k in neutral["keys"]}
    ident_of = {k["name"]: k["identity"] for k in neutral["keys"]}
    voices = {}
    for st in neutral["statements"]:
        voices.setdefault(st["of"], []).append(st["key"])
    first = {}
    for label, w in W.items():
        # a self roster's founding: a genesis key's first record; a voice roster's founding (WIRE_MAP 6.4): a room key's
        # first record (it carries `room`) signed as itself (iss its own key: the voice's FIRST room key)
        if w["family"] != "key:record":
            continue
        own = kinds[subk(w)] == "genesis" or (kinds[subk(w)] == "room" and ident_of[subk(w)] == subk(w)
                                               and "room" in w["payload"])
        # a user's genesis key; a user's or an agent's first room key (G40: an agent's room key founds a voice of one
        # key; a node's founds nothing)
        typ = set(w["payload"]["identity_type"]["$set"])
        if own and "target" not in (w.get("refs") or {}) \
                and ("user" in typ or ("agent" in typ and kinds[subk(w)] == "room")) \
                and not any(W[x]["family"] == "key:record" and subk(W[x]) == subk(w) for x in neutral_past(neutral, label)):
            first[label] = subk(w)
    roster_of = {k: l for l, k in first.items()}
    by_key = {}
    for l, k in first.items():
        by_key.setdefault(k, []).append(l)

    def roster_for(ident, heads):
        """The founding record a change stands on. A key's roster is its identity key's (CC 2.6.1.1), and every record of the key
        that begins a self is a founding row of it (CC 2.4.1.1): the record the change's own head is, or has in its past."""
        ls = by_key[ident]
        if len(ls) > 1:
            under = set(heads)
            for h in heads:
                under |= neutral_past(neutral, h)
            hit = [l for l in ls if l in under]
            if hit:
                return hit[0]
        return roster_of[ident]
    # the scope of each roster, read from its founding record: `key` for a voice's roster of room keys, else `self`
    scope_of = {l: ("key" if "room" in W[l]["payload"] else "self") for l in first}
    out = []
    for label, w in W.items():
        p, refs = w["payload"], w.get("refs") or {}
        names = flat_refs(refs)
        vs = voices[label]
        heads = tuple(x["label"] for x in [refs["head"]] + list(refs.get("further_heads", ()))) if "head" in refs else ()
        if label in first:
            k = first[label]
            out.append(ST.offer(label, k, (k,), scope_of[label], "@", "self", names))
        elif w["family"] == "key:record":
            k = subk(w)
            if held and kinds[k] == "room":
                continue                                   # a further room key's record, held until its add concludes
            out.append(ST.offer(label, k, k, "registered", k, "self", names, identity=tuple(p["identity_type"]["$set"])))
        elif w["family"] == "key:revocation":
            k = subk(w)
            r = ST.unseat(label, k, k, "registered", k, "self", names)
            # no revoked_after: revoke-all on the wire (CC 2.4.1.1), which the seat lane alone cannot say
            out.append(dict(r, revoke_all=True) if "revoked_after" not in p else r)
        elif w["family"] == "identity:occurrence" and refkey(p["occurrence_key_id"]) == refkey(p["identity_key_id"]):
            out.append(CK.row(label, "note", author_key(neutral, label), names))
        elif w["family"] == "identity:occurrence":
            k = refkey(p["occurrence_key_id"])
            roster = roster_for(p["identity_key_id"]["$identity"], heads)
            sc = scope_of[roster]
            # the held record the add cites is no row it acts on: never among its names (G36). A record that calls the key a machine's stays: whether the
            # key is a person's device is read from it, at the add (KEY_KIND.md 5c)
            seat_rec = {x["label"] for x in refs.get("also", {}).get("cites", ()) if W[x["label"]]["family"] == "key:record"
                        and subk(W[x["label"]]) == k and not {"agent", "node"} & set(W[x["label"]]["payload"]["identity_type"]["$set"])}
            names = tuple(n for n in names if n not in seat_rec)
            a = author_key(neutral, label)                      # the proposer (the occurrence's author); the new key cosigns
            out.append(ST.offer(label, a, k, sc, roster, "group", names, head=heads, policy="self_roster_add",
                                counted=sc, cosigners=tuple(v for v in vs if v != a)))
        elif w["family"] == "objection:.state":
            # an answer (CC 3.3.6.4): the voter's `objection:{state}` over the roster, naming its proposal in refs.answers
            tgt = refs["answers"]["label"]
            roster = roster_for(W[tgt]["payload"]["identity_key_id"]["$identity"], (tgt,))
            out.append(ST.R(label, "answer", author_key(neutral, label), names, of=tgt,
                         says=w["dimension"].split(":")[1], obj=roster))
        elif w["family"] == "identity:occurrence_revocation":
            k = refkey(p["occurrence_key_id"])
            roster = roster_for(p["identity_key_id"]["$identity"], heads)
            proof = {x["label"] for x in refs.get("also", {}).get("cites", ()) if W[x["label"]]["family"] == "key:record"
                     and subk(W[x["label"]]) in vs and x["label"] not in heads}
            sc = scope_of[roster]
            i = pick % len(vs)
            out.append(ST.unseat(label, vs[i], k, sc, roster, "group", tuple(n for n in names if n not in proof),
                                 head=heads, policy="self_roster_evict", counted=sc,
                                 cosigners=tuple(vs[:i] + vs[i + 1:])))
        elif w.get("dimension") == "membership:resignation:v1":
            # the G9 bridge: a withdrawal of the member's own acceptance of the stay standing at the head it names (a
            # founder's: the founding record); the member is the payload's (in a private room the voice), the signer
            # the kid of its one statement (a room key of that voice)
            out.append(ST.withdraw(label, author_key(neutral, label),
                                   stay_acceptance(neutral, p["member"]["$identity"], refs["head"]["label"]), names))
        elif w.get("dimension") == "act:ack:v1" or w["family"] == "key_grant:.axis":
            out.append(CK.row(label, "note", author_key(neutral, label), names))       # Other to the seat lane
        elif w["row_type"] == "withdraws" and w["family"].startswith("ownership:"):
            out.append(ST.withdraw(label, author_key(neutral, label), refs["target"]["label"], names))
        else:
            got = [r for r in present({"keys": neutral["keys"], "statements": neutral["statements"],
                                       "rows": {label: w, **{l: x for l, x in W.items() if x["family"] == "group:roster"
                                                             or x.get("dimension") == "membership:proposal:v1"}}}, pick)
                   if r["id"] == label]
            (r,) = got
            if w["family"] == "group:roster" and "head" not in refs:
                r = dict(r, names=names)                         # the founding's own citations
            out.append(r)
    return out


def build_ps_set():
    """The persons set: each world written as wire rows, read back as a store presents pass 3's set, and answered by
    the model under every choice of a counted row's presented signer; the answer must equal the model's over the
    world's own rows, and the case's stated expectation."""
    M = importlib.import_module("check_key_person")
    M.apply_one_head()   # the expectations the one-head reading sets (2026-12-18), as the check's main does
    out = []
    for num, cid, lst, name in PS_CASES:
        rows, q, k, stated_ = ps_world(M, lst, name)
        who = ps_persons(rows)
        want = ps_answer(M, rows, q, k, who)
        if stated_ is not None and list(want.values())[0] != stated_:
            raise SystemExit("kernel_vectors: %s: the model answers %r, the check states %r" % (cid, want, stated_))
        n = ps_forward(rows)
        npick = max(sum(1 for st in n["statements"] if st["of"] == l) for l in n["rows"])
        for pick in range(npick):
            got = ps_answer(M, ps_present(n, pick), q, k, who)
            if got != want:
                raise SystemExit("kernel_vectors: %s: the presented rows answer %r, the world's rows %r (pick %d)"
                                 % (cid, got, want, pick))
        by_past = {r["id"] for r in rows if r["kind"] == "unseat" and r.get("scope") == "registered"
                   and not r.get("revoke_all")}
        wipes = {r["id"] for r in rows if r.get("revoke_all")}
        prose(n); covered(n); founding_agrees(n, by_past, wipes); family_check(n)
        if wipes and want == ps_answer(M, [dict(r, revoke_all=False) for r in rows], q, k, who):
            raise SystemExit("kernel_vectors: %s: a revoke-all world answers as its by-past twin does" % cid)
        c = {"id": cid, "source": {"check": "models/causal_kernel/check_key_person.py",
                                   "case": name if lst != "BUILT" else "built from its row builders: " + name}}
        c.update(n)
        qs = []
        if q == "person_at":
            for x in [k] + [x for x in want["every"] if x != k]:
                qs.append({"fn": "seat::person_at", "subject": {"key": x}, "args": {"at": {"label": "at", "id": "row"}},
                           "expected": want["every"][x]})
            for g, v in sorted(want["person_keys"].items()):
                qs.append({"fn": "seat::person_keys", "subject": {"key": g}, "expected": v})
        elif q == "person_keys":
            qs.append({"fn": "seat::person_keys", "subject": {"key": k}, "expected": want["person_keys"]})
            for g, v in sorted(want["all"].items()):
                if g != k:
                    qs.append({"fn": "seat::person_keys", "subject": {"key": g}, "expected": v})
        elif q == "nodes_of":
            qs.append({"fn": "seat::nodes_of", "subject": {"key": k}, "expected": want["nodes_of"]})
            for node, o in sorted(want["owner"].items()):
                qs.append({"fn": "seat::Seats::owner", "subject": {"key": node}, "expected": o})
        elif q == "met":
            qs.append({"fn": "seat::conclude", "subject": {"label": k, "id": "row"}, "expected": want["concluded"]})
            for g, v in sorted(want["person_keys"].items()):
                qs.append({"fn": "seat::person_keys", "subject": {"key": g}, "expected": v})
        c["questions"] = qs
        out.append((num, c))
    return {"form": FORM, "constitution": CONSTITUTION, "cases": [c for _, c in sorted(out, key=lambda x: x[0])]}, []


# ---- the voices set: a voice's roster of room keys in a private room (WIRE_MAP.md 6.4) -----------------------------
# (vector number, id, model list, case name). Each world's voice rosters are founded at scope `key` (CC 3.1.3.2); the
# tool adds the private room the room keys are made for (`ROOM`), founded by every voice's first key before any
# further key is added, and the asker's own one-key voice.
VR_CASES = [
    (29, "voices.room_key_is_voice", "CASES", "a room key of a voice: the voice is its person"),
    (79, "voices.keys_first_and_two_added", "PERSON_KEYS_CASES",
     "0.5.1 a voice's roster: its first room key and the two it added"),
    (79, "voices.keys_first_evicted", "PERSON_KEYS_CASES",
     "0.5.1 a voice's first room key evicted by its other two: no live key of the voice"),
    (79, "voices.keys_later_evicted", "PERSON_KEYS_CASES",
     "0.5.1 a voice's later room key evicted: unchanged, the first key and the other"),
    (80, "voices.first_key_evicted_at", "CASES",
     "0.5.1 a voice's evicted first room key, at a row naming the eviction: no voice"),
    (81, "voices.room_resignation", "BUILT", "room_resignation"),
    (82, "voices.room_key_grant", "BUILT", "room_key_grant"),
]
ROOM = "room"
ROOM_NONCE = {"$fill": {"byte": 8, "len": 32}}


def vr_forward(rows):
    """Wire rows for a voice world (WIRE_MAP.md 6.4). A voice's FIRST room key's own key:record (carrying `room`,
    `kem_xwing_pubkey`, `seat_commitment`, signed as itself) founds its roster; a further room key's own record is
    signed under the voice (iss the voice), names no voice head, and is cited by the identity:occurrence that seats it
    (CC 3.1.3.2), held by a store until that add concludes (G36, ruled 2026-11-30); an
    eviction is the counted identity:occurrence_revocation, its proof each voice's key record and occurrence. Every
    room key is a one-room key of `ROOM`, a private community the voices found before any further key is added. A
    voice-roster row names its roster head in refs.head and carries no refs.also.voice (G35); every other room row
    names its signer's voice-roster head under refs.also.voice."""
    by = {r["id"]: r for r in rows}
    out, stmts = {}, []
    voice_found = {r["id"]: r["to"][0] for r in rows if r["kind"] == "offer" and r.get("obj") == r["id"]
                   and r.get("scope") == "key"}
    first = {v: i for i, v in voice_found.items()}                  # a voice (its first key) -> its founding row
    voice_of = dict((v, v) for v in first)                          # a room key -> its voice
    for r in rows:
        if r.get("policy") == "self_roster_add":
            voice_of[r["to"][0]] = by[r["obj"]]["signer"]
    asker = sorted({r["signer"] for r in rows if r["kind"] == "note" and r["id"] == "at"})
    for x in asker:                                                 # the asker: a one-key voice of its own
        voice_of.setdefault(x, x)
    seed = {k: n for n, k in enumerate(sorted(voice_of), 1)}
    person = {v: "person." + v for v in sorted(set(voice_of.values()))}
    record = {}                                                     # a room key -> the label of its own record
    head = {v: first.get(v) for v in set(voice_of.values())}        # a voice -> its roster's head (as rows go)

    def emit(label, row, voices):
        out[label] = row
        for v in voices:
            stmts.append({"of": label, "key": v})

    def room_record(k, label):
        v = voice_of[k]
        record[k] = label
        emit(label, {"row_type": "scores", "family": "key:record", "sub": {"$key_ref": k}, "authorship": "authored",
                     "author": k,
                     "payload": {"key": {"$cose_key": k}, "identity_type": {"$set": ["user"]},
                                 "room": {"$group": ROOM}, "kem_xwing_pubkey": {"$xwing_pubkey": {"seed": seed[k]}},
                                 "seat_commitment": {"$seat_commitment": {
                                     "room": ROOM, "room_key": k, "person": person[v],
                                     "nonce": {"$fill": {"byte": 9 + seed[k], "len": 32}}}},
                                 "asserted_at": ms(0)}}, (k,))

    at_room = {"cohort_scope": "community", "community_id": {"$group": ROOM}}
    # 1. each voice's first room key's own record (the founding of its voice roster), and the asker's
    for r in rows:
        if r["id"] in voice_found:
            room_record(r["to"][0], r["id"])
    for x in asker:
        if x not in record:
            room_record(x, "rec." + x)
            head[x] = "rec." + x
    # 2. the private room, founded by every voice's first key: each voice is one key here. A world that founds the room
    # itself (an Offer of scope `member` over its own id, labelled ROOM) gives its members and signers
    own_room = [r for r in rows if r["kind"] == "offer" and r.get("obj") == r["id"] and r.get("scope") == "member"]
    if own_room:
        (rr,) = own_room
        assert rr["id"] == ROOM, "kernel_vectors: a voices world's room is labelled %r" % ROOM
        members = sorted(rr["to"])
        founders = [rr["signer"]] + list(rr.get("cosigners", ()))
    else:
        members = sorted(set(voice_of.values()))
        founders = [v for v in members]
    emit(ROOM, {"row_type": "scores", "family": "group:roster", "sub": {"$group": ROOM}, "authorship": "counted",
                "payload": {"group_kind": "community", "group": {"$group": ROOM}, "name": ROOM, "version": 1,
                            "members": {"$set": [{"key": ident(v), "joined_at": ms(0)} for v in members]},
                            "founded_at": ms(0), "nonce": ROOM_NONCE, "consensus_protocol": ST.DEFAULT_PROTOCOL,
                            "membership": "private", "asserted_at": ms(0), "mls": dict(MLS_V0),
                            # (a record several founders sign names who holds `moderate`: the older presentation has no wire form, #224)
                            **({"duty_holders": {"moderate": iset([k for v in founders for k in [v]])}} if len(founders) > 1 else {})},
                "refs": {"also": {"voice": [ref(head[founders[0]])], "cites": refset(record[v] for v in founders)}}},
         founders)
    # 3. the voice rosters' changes and the row asked at, in the world's order
    for r in rows:
        names = tuple(r.get("names", ()))
        heads = tuple(r.get("head") or ())
        voices = (r["signer"],) + tuple(r.get("cosigners", ()))
        if r["id"] in voice_found or r["id"] == ROOM:
            continue
        if r["kind"] == "withdraw" and r.get("target") == ROOM:
            # a voice's resignation from the room (G9, CC 2.4.1.1): authored by the voice (author = member = sub), signed
            # by one of its room keys; refs.head the roster head the leaver read, refs.also.voice its voice head; no
            # target. No payload rule states the resignation (membership-change covers widening and removal): the
            # members are the ones this tool writes for a resignation elsewhere, placed in the room
            v = voice_of[r["signer"]]
            rest = [n for n in names if n != ROOM and n != head[v]]
            rf = {"head": ref(ROOM), "also": {"voice": [ref(head[v])]}}
            if rest:
                rf["also"]["cites"] = refset(rest)
            emit(r["id"], {"row_type": "scores", "family": "membership:.stage", "dimension": "membership:resignation:v1",
                           "sub": ident(v), "authorship": "authored", "author": v,
                           "payload": {"group_kind": "community", "group": {"$group": ROOM}, **at_room,
                                       "member": ident(v), "asserted_at": ms(0)}, "refs": rf}, (r["signer"],))
        elif r["kind"] == "note" and r.get("grant"):
            # a room-key key grant (CC 2.6.1.11 "A wrap to a room key"): authored by the sealer (the voice), signed by
            # the minting room key, sub the recipient room key; refs.head the room's roster head the minter held ("each
            # write and each mint names the head of the membership rows the writer held", CC 2.7.8) and
            # refs.also.voice the minter's voice head; wrapped_dek the X-Wing HPKE wrap to the recipient's record's
            # kem_xwing_pubkey (Verify's minter)
            (rcp,) = r["to"]
            dev = r["signer"]
            v = voice_of[dev]
            emit(r["id"], {"row_type": "scores", "family": "key_grant:.axis", "dimension": "key_grant:epoch:v1",
                           "sub": {"$key_ref": rcp}, "authorship": "authored", "author": v,
                           "payload": {"axis": "epoch", "community": {"$group": ROOM}, "minter": {"$key_ref": dev},
                                       "epoch": 1, "wrap_algorithm": "xwing_hpke_aes256_gcm_hkdf_sha256",
                                       "wrapped_dek": {"$room_wrap": {"seed": seed[rcp],
                                                                      "dek": {"$fill": {"byte": 40, "len": 32}},
                                                                      "eseed": {"$fill": {"byte": 41, "len": 64}}}},
                                       "asserted_at": ms(0)},
                           "refs": {"head": ref(heads[0]), "also": {"voice": [ref(head[v])]}}}, (dev,))
        elif r.get("policy") == "self_roster_add" and r.get("scope") == "key":
            (k,) = r["to"]
            v = by[r["obj"]]["signer"]
            room_record(k, "rec." + k)                              # the further key's own record, before its seat
            rf = {"head": ref(heads[0])}
            if heads[1:]:
                rf["further_heads"] = refset(heads[1:])
            rest = [n for n in names if n not in heads]
            rf["also"] = {"cites": refset(rest + [record[k]])}       # the row that seats the key cites its record
            emit(r["id"], {"row_type": "scores", "family": "identity:occurrence", "sub": {"$key_ref": k},
                           "authorship": "authored", "author": v,
                           "payload": {"identity_key_id": ident(v), "occurrence_key_id": {"$key_ref": k},
                                       "device_class": "phone", **at_room, "asserted_at": ms(0)}, "refs": rf},
                 voices)
            head[v] = r["id"]
        elif r.get("policy") == "self_roster_evict" and r.get("scope") == "key":
            (k,) = r["to"]
            v = by[r["obj"]]["signer"]
            rf = {"head": ref(heads[0])}
            if heads[1:]:
                rf["further_heads"] = refset(heads[1:])
            seated = {q["to"][0]: q["id"] for q in rows if q.get("policy") == "self_roster_add" and q["obj"] == r["obj"]}
            proof = [record[s] for s in voices] + [seated[s] for s in voices if s in seated]
            rf["also"] = {"cites": refset(set([n for n in names if n not in heads] + proof))}
            emit(r["id"], {"row_type": "scores", "family": "identity:occurrence_revocation", "sub": {"$key_ref": k},
                           "authorship": "counted",
                           "payload": {"identity_key_id": ident(v), "occurrence_key_id": {"$key_ref": k},
                                       "revoked_at": ms(0), "effective_at": ms(0), **at_room, "asserted_at": ms(0)},
                           "refs": rf}, voices)
            head[v] = r["id"]
        elif r["kind"] == "note" and r["id"] == "at":
            (x,) = voices
            emit(r["id"], {"row_type": "scores", "family": "act:ack", "dimension": "act:ack:v1", "sub": ident(x),
                           "authorship": "authored", "author": x, "payload": {"asserted_at": ms(0)},
                           "refs": {"also": {"ack": refset(names), "voice": [ref(head[x])]}}}, (x,))
        else:
            raise SystemExit("kernel_vectors: %s: no voices wire form for this row (%s)" % (r["id"], r["kind"]))
    key_list = []
    for k in sorted(voice_of):
        key_list.append({"name": k, "seed": seed[k], "identity": voice_of[k], "identity_type": ["user"],
                         "kind": "room", "room": ROOM, "records": [record[k]]})
    for n, p in enumerate(sorted(person.values()), len(voice_of) + 1):
        key_list.append({"name": p, "seed": n, "identity": p, "identity_type": ["user"], "kind": "genesis",
                         "records": "minter_supplies"})
    for st in stmts:
        st["as"] = "room"
    place_all(out, stmts)
    return own_authors({"keys": key_list, "placement": placement_of(out), "rows": out, "statements": stmts,
                        "reader": {"identity": None}})


def voice_door(c):
    """The private room's door on the rows alone (CC 3.1.3.2, "The room's door on a row"), before write: every row's
    statements are under room keys of the room; every room row that is no key record and no voice-roster row names
    exactly one head under refs.also.voice, and that head is a row of the signer's voice roster; a voice-roster row
    names its head in refs.head; a room key's record carries room, kem_xwing_pubkey and seat_commitment together, and
    states no valid_until; an occurrence seating a further key cites that key's record."""
    kinds = {k["name"]: k for k in c["keys"]}
    W = c["rows"]
    roster = {"identity:occurrence", "identity:occurrence_revocation"}
    for st in c["statements"]:
        assert kinds[st["key"]]["kind"] == "room" and kinds[st["key"]]["room"] == ROOM, \
            "%s: signed by %s, no room key of the room (room_row_signer_not_room_key)" % (st["of"], st["key"])
    for label, w in W.items():
        refs, p = w.get("refs") or {}, w["payload"]
        if w["family"] == "key:record":
            assert {"room", "kem_xwing_pubkey", "seat_commitment"} <= set(p) and "valid_until" not in p, label
            continue
        if w["family"] in roster:
            assert "head" in refs and "voice" not in refs.get("also", {}), "%s: a voice-roster row's head" % label
            if w["family"] == "identity:occurrence":
                k = refkey(p["occurrence_key_id"])
                assert any(W[x["label"]]["family"] == "key:record" and subk(W[x["label"]]) == k
                           for x in refs["also"]["cites"]), "%s: the seat's key record is not cited" % label
            continue
        vh = refs.get("also", {}).get("voice", ())
        assert len(vh) == 1, "%s: room_row_voice_head_malformed" % label
        signers = [st["key"] for st in c["statements"] if st["of"] == label]
        if w.get("dimension") == "membership:resignation:v1":
            # every resignation names the roster head it read (CC 2.4.1.1) and no target (G9); author = member = sub,
            # the voice (the identity of the room key that signs it, alone)
            assert "head" in refs and "target" not in refs, "%s: a resignation's head, no target" % label
            v = w["sub"]["$identity"]
            assert w["author"] == v == p["member"]["$identity"] and len(signers) == 1 \
                and kinds[signers[0]]["identity"] == v, "%s: a resignation is its voice's, under one room key" % label
        if w["family"] == "key_grant:.axis":
            # a room-key wrap: refs.head the room's roster head the minter held (CC 2.7.8) and refs.also.voice its voice
            # head, nothing else; the minter is the signing room key's own reference; the recipient (sub) a room key of
            # the room; the X-Wing string and a $room_wrap to the recipient's seed
            assert set(refs) == {"head", "also"} and set(refs["also"]) == {"voice"}, \
                "%s: a room grant names the roster head and its voice head only" % label
            hw = W[refs["head"]["label"]]
            assert hw["family"] == "group:roster" and hw["payload"]["group"] == {"$group": ROOM}, \
                "%s: a grant's refs.head is no roster version of the room" % label
            (dev,) = signers
            rcp = refkey(w["sub"])
            assert p["minter"] == {"$key_ref": dev} and kinds[rcp]["kind"] == "room", label
            assert p["wrap_algorithm"] == "xwing_hpke_aes256_gcm_hkdf_sha256", label
            rw = p["wrapped_dek"]["$room_wrap"]
            assert set(rw) == {"seed", "dek", "eseed"} and rw["dek"]["$fill"]["len"] == 32 \
                and rw["eseed"]["$fill"]["len"] == 64, "%s: $room_wrap takes seed, dek, eseed" % label
            rec = [x for x in W.values() if x["family"] == "key:record" and subk(x) == rcp]
            assert rec and all(x["payload"]["kem_xwing_pubkey"]["$xwing_pubkey"]["seed"] == rw["seed"] for x in rec), \
                "%s: the wrap's seed is not the recipient room key's X-Wing seed" % label


def build_vr_set():
    """The voices set: each world written as wire rows in a private room, read back as a store presents pass 3's set
    (a voice's first room key's record as its roster's founding, scope `key`), answered by the model under every
    choice of a counted row's presented signer; it must equal the model's answer over the world's own rows, and the
    case's stated expectation."""
    M = importlib.import_module("check_key_person")
    M.apply_one_head()   # the expectations the one-head reading sets (2026-12-18), as the check's main does
    out = []
    for num, cid, lst, name in VR_CASES:
        rows, q, k, stated_ = ps_world(M, lst, name)
        who = ps_persons(rows)
        want = ps_answer(M, rows, q, k, who)
        # the check's stated answer, None included (a person_at case may state no person)
        if list(want.values())[0] != stated_:
            raise SystemExit("kernel_vectors: %s: the model answers %r, the check states %r" % (cid, want, stated_))
        n = vr_forward(rows)
        npick = max(sum(1 for st in n["statements"] if st["of"] == l) for l in n["rows"])
        # both readings of G36 (ruled 2026-11-30): with the further keys' records held and unpresented (the adds
        # conclude without them), and with them admitted once the adds concluded
        for held in (True, False):
            for pick in range(npick):
                got = ps_answer(M, ps_present(n, pick, held), q, k, who)
                if got != want:
                    raise SystemExit("kernel_vectors: %s: the presented rows answer %r, the world's rows %r (pick %d%s)"
                                     % (cid, got, want, pick, ", records held" if held else ""))
        prose(n); covered(n); founding_agrees(n); family_check(n); voice_door(n)
        c = {"id": cid, "source": {"check": "models/causal_kernel/check_key_person.py",
                                   "case": name if lst != "BUILT" else "built from its row builders: " + name}}
        c.update(n)
        qs = []
        if q == "holders":
            qs.append({"fn": "seat::Seats::holders", "subject": {"scope": "member", "obj": {"label": ROOM, "id": "row"}},
                       "expected": want["holders"]})
            for g, v in sorted(want["person_keys"].items()):
                qs.append({"fn": "seat::person_keys", "subject": {"key": g}, "expected": v})
        elif q == "person_at":
            for x in [k] + [x for x in want["every"] if x != k]:
                qs.append({"fn": "seat::person_at", "subject": {"key": x}, "args": {"at": {"label": "at", "id": "row"}},
                           "expected": want["every"][x]})
            for g, v in sorted(want["person_keys"].items()):
                qs.append({"fn": "seat::person_keys", "subject": {"key": g}, "expected": v})
        else:
            qs.append({"fn": "seat::person_keys", "subject": {"key": k}, "expected": want["person_keys"]})
            for g, v in sorted(want["all"].items()):
                if g != k:
                    qs.append({"fn": "seat::person_keys", "subject": {"key": g}, "expected": v})
        c["questions"] = qs
        out.append((num, c))
    return {"form": FORM, "constitution": CONSTITUTION, "cases": [c for _, c in sorted(out, key=lambda x: x[0])]}, []


SETS = {"seats": (SEATS, REPLACED)}


def place_keys(case):
    """Each key entry's own placement, for the `key:record` Verify's minter mints (`records: minter_supplies`) and for any
    other: `scope` `federation` (a person, node, agent or accord-holder key), or `community` with `community_id` for a room
    key (one with `room`). Omitted for a key the case's first genesis bundle names (a holder or a seat: the minted root's
    records stay unplaced, CC 2.6.1.11). A serve node's binding occurrence the minter supplies is `federation`."""
    named = set()
    for o in (case.get("objects") or {}).values():
        pay = o.get("payload") or {}
        for m in ("holders", "serve_nodes"):
            named |= {x.get("$identity") for x in (pay.get(m) or {}).get("$set", ())}
    for k in case["keys"]:
        if k["name"] in named or k.get("identity") in named:
            continue
        k.pop("scope", None)
        if "room" in k:
            k["scope"], k["community_id"] = "community", {"$group": k["room"]}
        else:
            k["scope"] = "federation"
    return case


def render(obj):
    return json.dumps(obj, indent=1, sort_keys=False) + "\n"


def main(argv):
    check = "--check" in argv
    bad = False
    for name, (cases, replaced) in list(SETS.items()) + [("keyview", (None, None)), ("persons", (None, None)),
                                                         ("voices", (None, None))]:
        doc, notes = (build_set(cases, replaced) if cases is not None else
                      build_kv_set() if name == "keyview" else build_ps_set() if name == "persons" else build_vr_set())
        for n in notes:
            if n.get("differs"):
                print("kernel_vectors: FINDING: replacement of case %d answers %r where the old case answered %r"
                      % (n["vector"], n["differs"]["new"], n["differs"]["old"]))
        for c in doc["cases"]:
            place_keys(c)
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
