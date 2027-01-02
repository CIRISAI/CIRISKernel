"""
key_plane.py: what a node hands and takes on the key plane (KEY_PLANE.md is the rules page and has the quotations).

One function for each question. Where a question is answered elsewhere, the caller asks that answer and states it as a fact
(the owner of a node is `seat.live_owner`, a person's nodes are `seat.nodes_of`, a person's keys `audience.PersonsOf`, a row's
placement `audience.place`, a bundle that counts `root.counted`, a list owed `seat.device_list_owed`); nothing here works
those out again.

    required_identities(node, S)              the identities whose rows a node requires (ONE answer; copy's `required` asks it)
    required_row(row, req)                    is this row required for a node with this required set
    moves_unasked(row, placed, peer, req, asked)   does a key-plane row move without being asked (offered, or applied)
    signer_joins(row, req)                    the identities that join the required set when this row moved
    moved_closure(rows, ...)                  the rows that move, with every arrival order giving the same answer
    first_frame(held)                         the rows handed first on a new link, in rank order
    lists_missing(persons)                    the persons whose device list this store lacks rows of (the receiver's side)
    wants_disclosure_set(f)                   does a held row want a disclosure set

Facts a host states, as plain data here (the crate's types are in key_plane.rs):
  S        {"owner": {node: owner}, "person": {key: person}, "keys": {person: [live keys]}, "nodes": {person|owner: [nodes]}}
  row      {"id", "family", "signer", "named": [keys the row names]}
  placed   ("everyone",) | ("keys", [..]) | ("wait", row_id) | ("wait_bundle",) | ("undecided", pattern) | ("refused", token)
           (`audience.place`'s answer; an undecided family has the word `undecided`, a refusal its token)
  req      {"people": [..], "keys": [..]}

Planted breaks (MUT), each must change a case of check_key_plane.py; the list is PLANTS there.
"""
import itertools

MUT = set()

# K2 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328): the key plane
# is the three families of CC 2.4, the key record, the occurrence and the revocation, and no prefix. An owner-binding and
# `identity:canonical_binding` are off the plane and are left to their own audience.
KEY_PLANE_FAMILIES = ("key:record", "identity:occurrence", "key:revocation", "identity:occurrence_revocation")
REVOCATIONS = ("key:revocation", "identity:occurrence_revocation")
# the accord's rows a stranger carries (CC 5.4.6), the family patterns the crate's STRANGER_CARRIES lists under `accord:`
HALT_FAMILY = "accord:invoke:constitutional:{halt_id}"
ACCORD_ROWS = (HALT_FAMILY, "accord:invoke:drill:{drill_id}", "accord:invoke:notify:{notify_id}", "accord:lifecycle",
               "accord:lifecycle:{kind}")


def family_is(pattern, family):
    """A concrete family name matches a family pattern (`{x}` is any one segment), as `audience.family_of` reads it."""
    p, f = pattern.split(":"), family.split(":")
    return len(p) == len(f) and all(a.startswith("{") or a == b for a, b in zip(p, f))


def key_plane(family):
    """A row of the key plane: one of the three families of CC 2.4 (the key record, the occurrence, the revocation); a family
    name is read by its first two segments (`key:record:v1` is `key:record`). MUTATIONS plane_key_only, plane_prefixes (the
    wider reading by the prefixes `key:`, `identity:`, `ownership:`)."""
    if "plane_key_only" in MUT:
        return family.startswith("key:")
    if "plane_prefixes" in MUT:
        return family.startswith(("key:", "identity:", "ownership:"))
    return ":".join(family.split(":")[:2]) in KEY_PLANE_FAMILIES


def revocation(family):
    return family in REVOCATIONS


# ---- 1. the identities a node requires

def required_identities(node, S):
    """The node, its live owner, the person its key acts for (and the person its owner acts for), and that person's live
    devices (their live keys and their nodes). `req` = {"people", "keys"}; the people are the persons, the keys the rest.
    MUTATIONS req_no_self, req_no_owner, req_no_person, req_no_person_keys, req_no_person_nodes, req_owner_person_unread."""
    owner = (S.get("owner") or {}).get(node)
    if "req_no_owner" in MUT:
        owner = None
    persons = []
    p = (S.get("person") or {}).get(node)
    if p is not None:
        persons.append(p)
    if owner is not None and "req_owner_person_unread" not in MUT:
        q = (S.get("person") or {}).get(owner)
        if q is not None and q not in persons:
            persons.append(q)
    if "req_no_person" in MUT:
        persons = []
    # CC 5.2 (rc27, ed3a58d3; built 2027-01-02): "For a node's own person two sets of keys are required, and neither holds the other. One is the live keys of the
    # person's list, each with its record and its occurrence. The other is the nodes with a live owner-binding to that person, each with its record and its
    # binding." `keys` is the first (with the node's live owner, a device key), `nodes` the second (with the node itself). MUTATION req_sets_merged (one set)
    keys, nodes = set(), set()
    if "req_no_self" not in MUT:
        nodes.add(node)
    if owner is not None:
        keys.add(owner)
    for pr in persons:
        if "req_no_person_keys" not in MUT:
            keys.update((S.get("keys") or {}).get(pr, ()))
        if "req_no_person_nodes" not in MUT:
            nodes.update((S.get("nodes") or {}).get(pr, ()))
    if "req_sets_merged" in MUT:
        keys, nodes = keys | nodes, set()
    # `holds`: what the peer holds of keys (K3), a value the host MUST state: None is "not known" and requires every revocation (as before K3);
    # a list narrows to the keys of which the peer holds the record, a row the key signed or a row naming it
    return {"people": sorted(persons), "keys": sorted(keys - set(persons)), "nodes": sorted(nodes - set(persons)),
            "holds": S.get("holds")}


def _knows(req, k):
    return k in req["people"] or k in req["keys"] or k in (req.get("nodes") or ())


def required_row(row, req):
    """A row required for the node: of the key plane, and a revocation or naming an identity of `req`. Any other row is left to
    its audience. MUTATIONS rr_off_plane (every row of any family), rr_binding_of_keys, rr_occurrence_of_nodes, rr_revocation_all, rr_revocation_holds_unread, rr_signer_counts (a row signed by a
    required identity), rr_people_only."""
    fam = row["family"]
    if not key_plane(fam) and "rr_off_plane" not in MUT:
        # K8 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328): the node's required
        # set holds, for its own person's nodes, each one's record AND binding; an owner-binding is off the key plane (K2) and still required
        # where it names one of them. MUTATION rr_binding_unread
        if fam.startswith("ownership:") and "rr_binding_unread" not in MUT:
            if "rr_binding_of_keys" in MUT:
                return any(_knows(req, n) for n in (row.get("named") or ()))
            return any(n in (req.get("nodes") or ()) for n in (row.get("named") or ()))
        return False
    if fam.startswith("key:record") and "rr_record_unread" in MUT:
        return False
    names = list(row.get("named") or ())
    if revocation(fam):
        # K3: a revocation is required only of a peer for which it is required: one that holds the key's record, a row the key
        # signed, or a row that names it (`holds`, a fact about the peer); the revoked key is the one the row names
        if "rr_revocation_all" in MUT or (req.get("holds") is None and "rr_unknown_narrows" not in MUT):
            return True
        if "rr_revocation_holds_unread" in MUT:
            return any(_knows(req, n) for n in names)
        return any(n in (req.get("holds") or ()) for n in names)
    if "rr_signer_counts" in MUT:
        names.append(row["signer"])
    if "rr_people_only" in MUT:
        return any(n in req["people"] for n in names)
    # the record of a list key or a node; the occurrence of a list key (a node's is no row of its required set); "neither holds the other"
    base = ":".join(fam.split(":")[:2])
    nodes = req.get("nodes") or ()
    if base == "identity:occurrence" and "rr_occurrence_of_nodes" not in MUT:
        return any(n in req["people"] or n in req["keys"] for n in names)
    return any(_knows(req, n) for n in names)


# ---- 2. does a key-plane row move unasked

def moves_unasked(row, placed, peer, req, asked=False):
    """("moves", basis) | ("not_required",) | ("by_audience", why) | ("wait", id) | ("wait_bundle",) | ("unplaced", word).
    A row off the key plane, or placed for keys, is the audience's (copy.route). A row placed for everyone on the key plane moves
    to a serve seat; elsewhere it moves when it is a revocation, asked for, or required; else it waits on a pull
    (`not_required`: never a refusal). A placement that waits, or a row that states no scope, is a wait, never a no.
    MUTATIONS mv_off_plane_narrowed, mv_keys_as_everyone, mv_wait_as_no, mv_bundle_as_everyone, mv_undecided_as_everyone,
    mv_seat_narrowed, mv_revocation_everyone, mv_asked_ignored, mv_everyone_moves (the federation tier moves it)."""
    fam = row["family"]
    if "mv_off_plane_narrowed" not in MUT and not key_plane(fam):
        return ("by_audience", "off_plane")
    kind = placed[0]
    if kind == "keys" and "mv_keys_as_everyone" not in MUT:
        return ("by_audience", "audience")
    if kind == "wait":
        return ("not_required",) if "mv_wait_as_no" in MUT else ("wait", placed[1])
    if kind == "wait_bundle" and "mv_bundle_as_everyone" not in MUT:
        return ("wait_bundle",)
    if kind in ("undecided", "refused") and "mv_undecided_as_everyone" not in MUT:
        return ("unplaced", "undecided" if kind == "undecided" else placed[1])
    if "mv_everyone_moves" in MUT:
        return ("moves", "required")
    if peer == "serve_seat" and "mv_seat_narrowed" not in MUT:
        return ("moves", "serve_seat")
    if revocation(fam) and "mv_revocation_everyone" in MUT:
        return ("moves", "revocation")
    if asked and "mv_asked_ignored" not in MUT:
        return ("moves", "asked")
    if required_row(row, req):
        return ("moves", "revocation" if revocation(fam) else "required")
    return ("not_required",)


# ---- 3. the signer joins

def signer_joins(row, req):
    """K5: the identities that join the required set because this row moved: its signer (the signer's key record, and the rows
    that seat that key, are then handed where the row's admission reads them). A party the row names does not join: only the
    rows the row's own admission reads move with it (a row waits for what it names), never that party's rows at large. Not one
    already known. MUTATIONS join_no_signer, join_named_people (the parties a row names join where it names one of the
    people: the reading before K5), join_known_again."""
    out = []

    def add(k):
        if k in out:
            return
        if _knows(req, k) and "join_known_again" not in MUT:
            return
        out.append(k)
    named = sorted(set(row.get("named") or ()))
    if "join_no_signer" not in MUT:
        add(row["signer"])
    if "join_named_people" in MUT and any(n in req["people"] for n in named):
        for n in named:
            add(n)
    return out


def moved_closure(rows, placed, peer, req, asked_ids=()):
    """The ids of `rows` that move, and the final required set, where each row that moves joins its signer (and named parties)
    and every row is asked again until none changes: the answer does not depend on the order the rows come.
    MUTATIONS closure_once (one pass, in the order given), closure_holds_unread."""
    h = req.get("holds")
    req = {"people": list(req["people"]), "keys": list(req["keys"]), "nodes": list(req.get("nodes") or ()), "holds": None if h is None and "closure_unknown_known" not in MUT else list(h or ())}
    moved = []
    while True:
        changed = False
        for r in rows:
            if r["id"] in moved:
                continue
            a = moves_unasked(r, placed[r["id"]], peer, req, r["id"] in asked_ids)
            if a[0] != "moves":
                continue
            moved.append(r["id"])
            for k in signer_joins(r, req):
                req["keys"].append(k)
            # the peer now holds a row this row's signer signed and a row that names what it names (K3)
            if "closure_holds_unread" not in MUT and req["holds"] is not None:
                req["holds"].extend([r["signer"]] + list(r.get("named") or ()))
            changed = True
        if not changed or "closure_once" in MUT:
            break
    return sorted(moved), {"people": sorted(req["people"]), "keys": sorted(set(req["keys"])), "nodes": sorted(set(req["nodes"])),
                           "holds": None if req["holds"] is None else sorted(set(req["holds"]))}


# ---- 4. the first frame

def _topo(ids, after, keep_order=False):
    """Ids in ancestry order: one after every id of `after[id]` that is also in `ids`; ties by id (`keep_order`: by the order
    given, which is the plant fr_no_tie_by_id)."""
    left = list(ids) if keep_order else sorted(ids)
    out = []
    while left:
        ready = [i for i in left if not any(a in left and a != i for a in after.get(i, ()))]
        nxt = (ready or left)[0]
        out.append(nxt)
        left.remove(nxt)
    return out


def first_frame(held):
    """The rows handed first on a new link, in rank order ({"items": [[id, kind, rank]], "left_out": [[id, why]]}): rank 0 is the
    counted bundles in ancestry order, then the halt rows in ancestry order; rank 1 is, for each counted bundle in that order,
    the key records it cites, then the bindings it cites (a row cited twice once, at its first), then the other accord rows in
    ancestry order. Ties by id; never by arrival. A bundle that does not count is left out, and the rows only it cites; a cited
    row that is neither a record nor a binding is left out; a row of no accord family is left out. The cut is the host's. The
    order is as built (Persist's, the text gives the set and not the order).
    MUTATIONS fr_arrival_order, fr_uncounted_in, fr_cites_of_uncounted, fr_halt_rank1, fr_records_rank0, fr_bindings_first,
    fr_cited_twice, fr_other_cited_in, fr_any_family, fr_no_tie_by_id, fr_halt_by_id."""
    bundles = [h for h in held if h["kind"] == "bundle"]
    rows = [h for h in held if h["kind"] == "row"]
    left_out = []
    counted = [b for b in bundles if b["counts"] or "fr_uncounted_in" in MUT]
    for b in bundles:
        if b not in counted:
            left_out.append([b["id"], "uncounted"])
    if "fr_cites_of_uncounted" in MUT:
        cite_src = bundles
    else:
        cite_src = counted
    prev = {b["id"]: b.get("prev", []) for b in bundles}
    if "fr_arrival_order" in MUT:
        order = [b["id"] for b in counted]
    elif "fr_no_tie_by_id" in MUT:
        order = _topo([b["id"] for b in counted], prev, keep_order=True)
    else:
        order = _topo([b["id"] for b in counted], prev)
    accord = [r for r in rows if any(family_is(p, r["family"]) for p in ACCORD_ROWS) or "fr_any_family" in MUT]
    for r in rows:
        if r not in accord:
            left_out.append([r["id"], "not_accord"])
    names = {r["id"]: r.get("names", []) for r in accord}
    halts = [r["id"] for r in accord if family_is(HALT_FAMILY, r["family"])]
    others = [r["id"] for r in accord if not family_is(HALT_FAMILY, r["family"])]
    if "fr_halt_rank1" in MUT:
        others, halts = others + halts, []
    halts = sorted(halts) if "fr_halt_by_id" in MUT else _topo(halts, names)
    items = [[i, "bundle", 0] for i in order] + [[i, "halt", 0] for i in halts]
    seen = set()
    by_id = {b["id"]: b for b in cite_src}
    cite_order = order if "fr_cites_of_uncounted" not in MUT else [b["id"] for b in sorted(cite_src, key=lambda b: b["id"])]
    for i in cite_order:
        records, bindings = [], []
        for c in sorted(by_id[i].get("cites", []), key=lambda c: c["id"]):
            if c["id"] in seen and "fr_cited_twice" not in MUT:
                continue
            seen.add(c["id"])
            if c["shape"] == "record" or (c["shape"] == "other" and "fr_other_cited_in" in MUT):
                records.append(c["id"])
            elif c["shape"] == "binding":
                bindings.append(c["id"])
            elif [c["id"], "cited_other"] not in left_out:
                left_out.append([c["id"], "cited_other"])
        rk = 0 if "fr_records_rank0" in MUT else 1
        rec = [[r, "record", rk] for r in records]
        bnd = [[r, "binding", 1] for r in bindings]
        items += (bnd + rec) if "fr_bindings_first" in MUT else (rec + bnd)
    items += [[i, "accord", 1] for i in _topo(others, names)]
    return {"items": items, "left_out": sorted(left_out)}


# ---- 5. the lists this store lacks

def lists_missing(persons):
    """The receiver's side of `seat.device_list_owed`: for each person whose list this node has a claim on (a held row signed as
    the person that it may receive by name; a public row alone gives none), the ids the owed rows name that are not held (ask
    for them) and the owed rows held that wait on a key (nothing to ask). A person with neither is not listed. In person order.
    MUTATIONS lm_no_claim_gate, lm_waiting_asked, lm_held_asked, lm_complete_listed, lm_unordered, lm_owed_unread, lm_wait_any."""
    out = []
    for p in (persons if "lm_unordered" in MUT else sorted(persons, key=lambda p: p["person"])):
        if not p["claim"] and "lm_no_claim_gate" not in MUT:
            continue
        held = set(p["held"])
        named = set(p["named"])
        if "lm_owed_unread" in MUT:
            named = set()
        lacks = sorted(named if "lm_held_asked" in MUT else named - held)
        waiting = sorted(set(p["key_wait"]) & set(p["owed"]))
        if "lm_wait_any" in MUT:
            waiting = sorted(set(p["key_wait"]))
        if "lm_waiting_asked" in MUT:
            lacks = sorted(set(lacks) | set(waiting))
        if lacks or waiting or "lm_complete_listed" in MUT:
            out.append({"person": p["person"], "lacks": lacks, "waiting": waiting})
    return out


# ---- 6. which held rows want a disclosure set

SD_CLAIMS_MAX_BYTES = 16384      # CC 2.6.1.10: "A set of at most 16 KiB (16,384 bytes) is presented beside its statement in the unprotected `sd_claims` header"


def wants_disclosure_set(f):
    """f: {"blind": the row commits to a blind digest, "holds_set", "withdrawal": "none"|"admitted"|["wait", id], "tombstone",
    "placed": ("everyone",)|("keys", kind)|("wait", id)|("wait_bundle",)|("unplaced", word), "receives": the audience names this node}.
    ("wants",) or ("not_blind",) | ("has_set",) | ("withdrawn",) | ("tombstoned",) | ("self_or_family",) | ("not_audience",) |
    ("wait", id) | ("wait_bundle",) | ("unplaced", word). A wait is not a no.
    Also: "notice" (a notice stands against the row), "granted" (this node is granted the set's key: a reader at self and family), "set_bytes" (the set's size, or None).
    MUTATIONS ds_notice_unread, ds_granted_unread, ds_size_unread, ds_blind_unread, ds_has_unread, ds_withdrawn_unread, ds_withdrawal_wait_as_none, ds_tombstone_unread,
    ds_self_family_wanted, ds_audience_unread, ds_placement_wait_as_no."""
    if not f["blind"] and "ds_blind_unread" not in MUT:
        return ("not_blind",)
    if f["holds_set"] and "ds_has_unread" not in MUT:
        return ("has_set",)
    w = f["withdrawal"]
    if isinstance(w, list):
        if "ds_withdrawal_wait_as_none" not in MUT:
            return ("wait", w[1])
    elif w == "admitted" and "ds_withdrawn_unread" not in MUT:
        return ("withdrawn",)
    if f["tombstone"] and "ds_tombstone_unread" not in MUT:
        return ("tombstoned",)
    # K7 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328; CC 2.6.1.10, rc27): "A node holding a
    # withdrawal, a notice or a tombstone against the row presents no set and does not keep one presented to it": the one case where a reader keeps none
    if f.get("notice") and "ds_notice_unread" not in MUT:
        return ("noticed",)
    pl = f["placed"]
    if pl[0] == "wait":
        return ("wants",) if "ds_placement_wait_as_no" in MUT else ("wait", pl[1])
    if pl[0] == "wait_bundle":
        return ("wait_bundle",)
    if pl[0] == "unplaced":
        return ("unplaced", pl[1])
    # at `self` and `family` the reader is the peer granted the set's key, so that node wants it (the host states `granted`; none stated is not granted)
    if pl[0] == "keys" and pl[1] in ("self", "family") and "ds_self_family_wanted" not in MUT and (not f.get("granted") or "ds_granted_unread" in MUT):
        return ("self_or_family",)
    if not f["receives"] and "ds_audience_unread" not in MUT and not (pl[0] == "keys" and pl[1] in ("self", "family") and f.get("granted")):
        return ("not_audience",)
    # a set of at most 16 KiB comes with its row, beside the statement; a larger one is custody's (CC 3.1.3.3): a node wants it only as those rows say
    if f.get("set_bytes") is not None and f["set_bytes"] > SD_CLAIMS_MAX_BYTES and "ds_size_unread" not in MUT:
        return ("custody",)
    return ("wants",)


def all_orders(xs):
    return itertools.permutations(xs)
