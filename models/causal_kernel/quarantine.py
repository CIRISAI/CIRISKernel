"""
quarantine.py: what a standing quarantine withholds (QUARANTINE_WITHHELD.md; CC 3.1.9.2 at CIRISConstitution rc24 `f9859c61`, the `quarantine:{state}` row; the crate's
`quarantine` module). Whether a marker stands is read already (seat.act_in_force over the marker); this is what a standing withhold does.

    withheld(S, rid)            -> ("free",) | ("withheld", marker id) | ("waits", row id)
    blob(S, rows, digest)       -> the same, for a blob named by `rows` (rule 5)
    may_offer(files, ..., withheld)  the blob half beside blob.may_offer: the rows that are withheld serve nothing

A row `r` placed in group G is withheld where a `quarantine:withhold` of r's signing key, placed in G, stands (act_in_force: the marker
concluded, in force by the end rule, not lifted, not released by a release in force that names it). Toward every peer. Free whoever signed
them: the key's own record, its roster rows (its own key roster's, and its `membership:*` rows of the room: a resignation, an acceptance, a
widening, a removal) and every `quarantine:{state}` row (rule 2). A row the key signed in another group is free
(rule 3). Several withholds of one subject: withheld while any stands; a release lifts only the withhold it names (rule 4). The marker's
subject is r's ISSUER (the Constitution's answer of 2026-12-23), the `iss` the row states and the door proved, never derived from a roster: a
person's device signs as the person, so a marker on a person covers every device of theirs, whether or not the row names a roster; a node the
person owns signs as itself and is not covered; a row the subject only cosigned has another issuer and is free. A marker that does not stand withholds nothing,
and a marker never makes a row wait (rules 7 and 8): it is read by act_in_force, which holds none up. Only r's own placement can wait.
A group, and a key, with no withhold marker held answer with one lookup and no walk.

MUTATIONS (each must change a case of check_quarantine.py):
    withhold_unread, marker_stands_unread (any concluded marker counts: the end rule, the lift and the release unread), group_unread (a
    marker reaches every group), key_only (the signing key is read as the issuer: a person's other devices are free), free_record_unread,
    free_roster_unread, free_membership_unread (the subject's `membership:*` rows of the room are withheld), free_markers_unread, cosigner_withheld (a row the marked key only cosigned), release_lifts_all (a release
    lifts every withhold of the key by its signer), placement_wait_free (a wait is read as free), blob_any (a blob is withheld where
    any row naming it is), blob_wait_unread, blob_free_wait (a wait beside a free row)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import audience as AU  # noqa: E402
import blob as BL  # noqa: E402
import seat as ST  # noqa: E402

MUT = set()
FREE = ("free",)


class _HeadWait(Exception):
    pass


def view(r):
    """The row as audience.place reads it (a cohort scope is its own field `cohort_scope`: a seat row's `scope` is its seat's)."""
    return {"id": r["id"], "family": r["family"], "scope": r.get("cohort_scope"), "room": r.get("room"), "signer": r["signer"],
            "named": (), "names": tuple(r["names"]), "genesis": r.get("genesis", "absent")}


def group_of(S, r):
    """-> ("in", G) | ("nowhere",) | ("waits", head): the group r is placed in (a targeted placement's room, audience.placed_room), none where
    it is placed outside any group or refused, and the head it waits on where the members at the head it names cannot be read."""
    def at_head(room, rid):
        m = ST.members_at_row(S, rid, room)
        if isinstance(m, tuple):
            raise _HeadWait(m[1])
        return m
    try:
        p = AU.place(view(r), lambda room: ST.live_roster(S, room), AU.persons_over(S),
                     {"history": lambda room: None, "past": lambda a, b: False, "at_head": at_head})
    except _HeadWait as e:
        return ("waits", e.args[0])
    if p[0] == "wait":
        return ("waits", r["id"])
    if p[0] == "undecided":
        return ("waits", r["id"])
    if p[0] != "placed" or p[1] not in AU.TARGETED:
        return ("nowhere",)
    room = AU.placed_room(view(r), AU.family_of(r["family"]))
    return ("in", room) if room is not None else ("nowhere",)


def free_row(S, r):
    """Rule 2: the key's own record, its roster rows and every `quarantine:{state}` row are never withheld. Its roster rows are its own key
    roster's (a row whose object is a self or voice roster) and the roster rows of the room the marker is placed in (CC 3.1.9.2, ruled by the
    Constitution 2026-12-24): its `membership:*` rows there, a resignation, an acceptance, a widening or a removal it signed. A row is of the
    marker's room where the marker withholds it at all: r is withheld only by a marker placed in r's own group (rule 3), so no room is read here.
    Content rows stay withheld."""
    if str(r.get("family", "")).startswith("membership:") and "free_membership_unread" not in MUT:
        return True
    if r["kind"].startswith("quarantine:") and "free_markers_unread" not in MUT:
        return True
    if r["kind"] == "rec" and "free_record_unread" not in MUT:
        return True
    if r["kind"] in ("offer", "unseat", "accept") and ST.kind_of(S.by, r.get("obj")) in ST.SELF_KINDS \
            and "free_roster_unread" not in MUT:
        return True
    return False


def issuer(S, r):
    """The issuer of row r: a fact of the row, stated by it and proven at the door (`iss`); a person's device signs as the person, a node signs as
    itself. It is read from the row and never derived from a roster (a row could name none): a row that states none has no issuer (KeyError: the
    crate's accessor is required). MUTATION key_only (the signing key is read as the issuer)."""
    return r["signer"] if "key_only" in MUT else r["iss"]


def markers_of(S, key):
    """The withhold markers held that name `key` (concluded or not), sorted: the one lookup a group with none answers by."""
    return sorted((q for q in S.rows if q["kind"] == "quarantine:withhold" and q.get("target") == key), key=lambda q: q["id"])


def standing(S, m, own=None):
    if "marker_stands_unread" in MUT:
        return bool(S.C.get(m["id"]))
    if "release_lifts_all" in MUT:
        rel = [q for q in S.Cs if q["kind"] == "quarantine:release" and q["signer"] == m["signer"]
               and S.by.get(q.get("target"), {}).get("target") == m.get("target") and ST.act_in_force(S, q["id"], own)]
        if rel:
            return False
    return ST.act_in_force(S, m["id"], own)


def withholders(S, rid, own=None):
    """The standing withhold markers that withhold row rid, sorted (for the sweep); [] where it is free; ("waits", x) where it waits."""
    r = S.by.get(rid)
    if r is None or not S.C.get(rid):
        return ("waits", rid)
    if "withhold_unread" in MUT:
        return []
    ms = markers_of(S, issuer(S, r))
    if not ms or free_row(S, r):
        return []
    g = group_of(S, r)
    if g[0] == "waits":
        return [] if "placement_wait_free" in MUT else g
    if g[0] == "nowhere":                 # MUTATION nowhere_withheld: a marker in a room reaches the key's rows outside any group
        return [m["id"] for m in ms if standing(S, m, own)] if "nowhere_withheld" in MUT else []
    out = []
    for m in ms:
        mg = group_of(S, m)
        if (mg == g or "group_unread" in MUT and mg[0] == "in") and standing(S, m, own):
            out.append(m["id"])
    return out


def withheld(S, rid, own=None):
    w = withholders(S, rid, own)
    if isinstance(w, tuple):
        return w
    return ("withheld", w[0]) if w else FREE


def blob(S, rows, digest, own=None):
    """Rule 5: a blob is withheld where every row that names it is withheld; another standing row that names it serves it. A row whose
    answer waits and no free row: it waits."""
    named = sorted(r for r in rows)
    if not named:
        return ("waits", digest)
    got = [withheld(S, i, own) for i in named]
    if "blob_any" in MUT:
        w = [g for g in got if g[0] == "withheld"]
        return w[0] if w else FREE
    free = [g for g in got if g[0] == "free"]
    waits = sorted(g[1] for g in got if g[0] == "waits")
    if free and "blob_free_wait" not in MUT:
        return FREE
    if waits and "blob_wait_unread" not in MUT:
        return ("waits", waits[0])
    w = [g[1] for g in got if g[0] == "withheld"]
    return ("withheld", min(w)) if w else FREE


def may_offer(S, files, custody, peer, holding, digest, lk, bytes_held, W, own=None, held_under=None):
    """The blob half beside blob.may_offer (its signature gains one optional `serves`, nothing else changes): the rows of `files` (blob.py's
    dialect, the same ids as rows of S) that name the digest and are withheld, or whose placement waits, are still HELD and read by every other
    gate (rule 6: custody reads every held row that names the digest, under the pre-record form), and serve nothing. -> ("withheld", marker)
    where every row that names it is withheld, ("wait_row", x) where one waits and none is free, else blob.may_offer's answer with only the free
    rows serving. MUTATIONS withheld_leave_files (the withheld rows are dropped from `files` altogether), wait_serves (a row whose placement
    waits serves)."""
    named = [f for f in files if BL.names_digest(f, digest) and not BL.PL.custody_family(f["family"])]
    got = {f["id"]: withheld(S, f["id"], own) for f in named}
    if named:
        b = blob(S, [f["id"] for f in named], digest, own)
        if b[0] == "withheld":
            return ("withheld", b[1])
        if b[0] == "waits":
            return ("wait_row", b[1])
    hu = BL.PRE_RECORD if held_under is None else held_under
    if "withheld_leave_files" in MUT:
        rest = [f for f in files if got.get(f["id"], FREE)[0] != "withheld"]
        return BL.may_offer(rest, custody, peer, holding, digest, lk, bytes_held, W, hu)
    serves = lambda i: got.get(i, FREE) == FREE or ("wait_serves" in MUT and got[i][0] == "waits")
    return BL.may_offer(files, custody, peer, holding, digest, lk, bytes_held, W, hu, serves)
