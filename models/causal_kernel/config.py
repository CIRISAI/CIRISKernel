"""
config.py: a config key is a slot (CC 2.7.7 as ruled 2026-12-01: "A config key is a slot: one node, one leaf."); the Rust
twin is `config::config_value`.

Rows: claims.py's {id, signer, kind, key, names, subjects} plus `value` and `picks` (the claim a deciding row speaks for,
or None). `key` is the slot (the node and the config key). Over the rows held (all concluded in the model):
    claims     each signer's claim for the slot is claims.py's `claims` with `withdrawn`: a later row replaces an earlier only
               by naming it; a signer's own withdrawal ends it, and so does the withdrawal of the node a row is about
               (`withdraws.admits`, CC 2.4.1.1); a signer that says two things has no claim.
    rules 2/3  the claims that stand are the candidates; only the frontier (no other candidate in its past) speaks, a row
               with a pick speaking the picked claim's value. A row naming both decides, because it has both in its past.
               One value spoken is the value; two are a contest.
    rule 5     "A voice that the other cannot remove settles them." In a contest, a voice settles where no voice that speaks
               another value can remove it (`W["remove"]`, a set of (a, b): key a can end key b's standing on the node, the
               caller's reading of the seat lane's owner) and some voice that speaks is removable; the voices that settle
               must speak one value. No ranking: two nodes, or two voices removing each other, stay contested.
    owner head CC 2.4.1.1: an owner's row about its node names the owner-binding in `refs.head` ("where one row between two
               keys is the whole record, as an owner-binding is, that row is the head"), else it is refused
               `act_names_no_head` and concludes nothing (it is no claim and contests nothing). An owner's row is a claim
               row whose signer is not among its subjects and owns a subject node (`W["bindings"]`: {(owner, node): the live
               owner-binding rows}); a node's own row and a withdrawal are not read for a head. Any one of the owner's
               binding rows is the head.
The answer is "none", "contested" or "value v".

Planted breaks (MUT), each must change a case of check_config.py:
    owner_ranks       a voice in `W["owners"]` wins a contest even where it cannot remove the other (a rank)
    rule5_unread      rule 5 is not read: a contest between voices that are not alike stays contested
    naming_both_unread  every standing claim speaks, whatever a later row has in its past
    subject_unread    the node's withdrawal of its owner's row is not read (claims.py's `subject_unread`)
    split_speaks      a signer that says two things speaks the first of them
    owner_config_headless  an owner's row naming no owner-binding as its head counts (act_names_no_head unread)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import claims as CL  # noqa: E402

MUT = set()


def row(id, signer, kind, key=None, names=(), subjects=(), value=None, picks=None, head=()):
    r = CL.row(id, signer, kind, key, names, subjects)
    r["value"] = value
    r["picks"] = picks
    r["head"] = tuple(head)
    return r


def names_no_head(r, W):
    """The owner's claim row `r` is refused `act_names_no_head`: its signer is no subject, owns a subject node, and its
    head names none of its owner-binding rows."""
    if "owner_config_headless" in MUT or r["signer"] in r["subjects"]:
        return False
    bound = set()
    for n in r["subjects"]:
        bound |= set((W.get("bindings") or {}).get((r["signer"], n), ()))
    return bool(bound) and not (set(r.get("head", ())) & bound)


def config_value(rows, want, W=None):
    W = W or {}
    # a refused claim row concludes nothing: it is no claim (key None: not read), though it stays in the graph
    rows = [dict(r, key=None) if r["kind"] not in ("withdraws", "recants") and r["key"] is not None
            and names_no_head(r, W) else r for r in rows]
    CL.MUT.clear()
    if "subject_unread" in MUT:
        CL.MUT.add("subject_unread")
    try:
        cl = CL.claims(rows, W, True)
    finally:
        CL.MUT.clear()
    anc = CL.past(rows)
    by = {r["id"]: r for r in rows}
    standing = []
    for (s, k), v in cl.items():
        if k != want:
            continue
        if v.startswith("stands "):
            standing.append(v.split(" ")[1])
        elif v.startswith("split ") and "split_speaks" in MUT:
            standing.append(v.split(" ")[1].split("+")[0])
    standing.sort()
    # a deciding row must have its pick in its own past
    ok = [i for i in standing if by[i]["picks"] is None or by[i]["picks"] in anc[i]]
    front = ok if "naming_both_unread" in MUT else [i for i in ok if not any(i in anc[j] for j in ok if j != i)]
    spoken = [(i, by[by[i]["picks"]]["value"] if by[i]["picks"] is not None else by[i]["value"]) for i in front]
    vals = {v for _, v in spoken}
    if not vals:
        return "none"
    if len(vals) == 1:
        return "value %s" % next(iter(vals))
    if "rule5_unread" in MUT:
        return "contested"
    remove = W.get("remove", set())
    if "owner_ranks" in MUT:
        win = {v for i, v in spoken if by[i]["signer"] in W.get("owners", ())}
        if len(win) == 1:
            return "value %s" % next(iter(win))
    free = [(i, v) for i, v in spoken
            if not any(w != v and (by[j]["signer"], by[i]["signer"]) in remove for j, w in spoken)]
    settled = {v for _, v in free}
    if len(settled) == 1 and len(free) < len(spoken):
        return "value %s" % next(iter(settled))
    return "contested"
