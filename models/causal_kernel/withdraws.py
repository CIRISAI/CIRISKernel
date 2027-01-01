"""
withdraws.py: WHO MAY WITHDRAW A ROW, the one reading (CC 2.4.1.1's table, rules 0 to 4; the kernel 0.6 fold of the
three copies: consent.may_withdraw, the rule-1 and rule-2 reading of content's retractions, and the route lane's
`gone` filter). The Rust twin is `withdraws::admits` and `withdraws::taken_down`.

A withdrawal `w` of a target `t`, over the caller's readings (`W`, a dict; every key optional):
    persons       key -> person: two keys of one person are one party (rule 1 by person, rule 2 by person)
    affiliations  keys that are an affiliation's: an affiliation withdraws no statement about itself
    proxies       {(hash, signer): delegation id}: the live `delegates_to` chain from the canonical hash to the signer,
                  scope `consent_revocation` (rule 3; Q4: the row stands for "established out of band")
    delegates     {(from, signer): delegation id}: the live `delegates_to` from `from` to the signer, scope
                  `consent_revocation` (rule 4; Q1)
    recoveries    {(from, signer): delegation id}: AGAINST A LIVE OWNER-BINDING (`owner_binding` on the target) the
                  rule-4 path TEXT + as shipped (CC 3.2 owner-binding recovery; persist v61 ownership_reclaim.rs): a live
                  `delegates_to` of scope `owner_binding_recovery` PLUS a `wa_adjudication_ref` to a concluded WA
                  finding. The caller reads both; absent, nothing (fail closed). Beside the ordinary rule 4, which stays
                  scope `consent_revocation`
    bindings      {key: hash}: `identity:canonical_binding` rows. A binding admits NOTHING (CC 3.3.14, CC 2.3.2.2: "not an
                  admission rule"; persist shipped it as rule-2 authority, the text wins): read only by `competing`
    competing     hashes with two `identity:canonical_binding` rows by different keys held: a proxy for one is
                  suspended (CC 3.3.14; Q3, pending the Constitution's ruling: the fail-closed default)
    kept          ids of targets on the kept list (it bars rules 2 to 4 and a delegate of a party under 2 or 3, never
                  the author or the author's delegate)
    past          {(delegation id, w id): bool}: whether the delegation row is in w's past; absent: the past cannot
                  tell, and the answer waits on that delegation row
    owner_at_head {(head id, agent key): (owner key, set of binding row ids)}: THE OWNER ARM's reading, CC 2.4.1.1 RULE 5 (Eric's
                  ruling 2026-12-01; rc23), the caller's, read over the HEAD's concluded past (seat.live_binding_at-style, not
                  now): the agent key's one live owner there and EVERY binding row of it (seat.live_binding_at, the owner's several live rows, none picked), only where the owner is the only granter
                  in force; absent for no live binding, two distinct owners, or several granters. A withdrawal `w` (with
                  `head`, its `refs.head`) of a target `t` signed by an `agent` key (`agent` on the target: the caller's
                  registered_agents reading; a node's rows are never reached) is admitted as rule 5 where the head is one of those
                  bindings (`head in the set`), the owner is w's signer, and the head is in t's own past
                  (`past[(head, t id)]`). One owner's act, no count; rule 0 keeps a cosigned row out; the kept list binds
                  it no more than it binds rule 1 (the text; not barred). No delegation of it under rule 4 (unruled)

Rows: `row(id, signer, subjects=(), cosigned=False, quorum=False)`. `cosigned`: the target carries
`additional_scrubs[]` (rule 0); `quorum`: the withdrawal is cosigned under the same protocol and concluded as the quorum.

The answer, as a tuple:
    ("admitted", target id, rule)       the lowest rule that admits it (CC 2.4.1.1 SHOULD record which)
    ("kept",)                           only a rule the kept list bars would admit it
    ("wait", row id)                    the past cannot tell where a delegation row stands to w, and nothing admits;
                                        the row named is the LEAST id among the rows the past cannot place (F11:
                                        deterministic, whatever order the rules are read in)
    ("not_admitted",)                   `federation_withdraws_not_admitted`

Takedown. A moderator never withdraws a member's content row: it issues a `takedown_notice` (CC 4.5.3, CC 4.5.5), a
tombstone that cuts bytes. `taken_down(S, content)` is the held takedown notices of that row that seat.act_in_force
reads in force. What the signer keeps (Q5): the signer MAY keep its withdrawn row and its `withdraws` at `cohort_scope`
self; a host's byte cut on a withdrawal must not reach that copy, while a takedown (a tombstone) cuts bytes.

THE KEPT TABLE (0.6.10; CC 2.4.1.1 "the kept list", the family model's `subject_may_withdraw` cell, pinned by
tools/family_placement.py as `withdraws::KEPT`). `kept(family, selectors)`: whether a named party's withdrawal of a row of
the family is barred. A cell is true (the subject may: not kept), false (kept), a per-selector dict of arms (selector ->
bool, `*` the rest), or a gap (undecided). Fail closed: a gap, an unknown or ambiguous family, a per-selector cell the row
presents no selectors for, a selector no arm names and no `*` arm are all KEPT. An arm's key is a conjunction `a & b` of
terms `name=alt|alt`; `{x}` in an alternative matches any one `:` segment. The row's selectors are the caller's (`act=group`,
`leaf=lifecycle:foo`). Of several selectors the row is kept if ANY resolves to kept. A target's table cell and the caller's
`kept` ids are one list: either bars. `row(..., family=, selectors=)` presents them.

`keeps_copy(t, node, W)` (persist K25, CC C20: "What the signer keeps"): this node's copy of target `t` is the signer's own
or a named party's own `self` copy, by person: `node` is the signer, a key of the signer's person, a key `t` names, or a
key of a named party's person (an affiliation's key is no party). Such a copy keeps its disclosures and serves them to no
one; any other copy is not the signer's own to keep.

Planted breaks (MUT), each must change a case of check_withdraws.py (the first four are check_kept.py's):
    table_kept_unread      the family model's kept cell is not read
    table_gap_may          a gap, an unknown family or an unresolvable per-selector cell is not kept (the fail-open)
    table_star_unread      a per-selector cell with no matching arm is kept (the `*` arm is not read)
    table_any_selector     a per-selector row is kept only if EVERY presented selector is kept
    copy_person_unread     keeps_copy reads keys, not persons
    copy_subject_unread    a key the target names does not keep a copy
    copy_any_node          every node keeps a copy
    copy_affiliation_read  an affiliation's key keeps a copy as a named party
    stranger_admitted      any signer is admitted (rule 1)
    owner_node_reached     rule 5 reaches a row signed by a node key (not an agent)
    owner_past_unread      rule 5 ignores the binding-in-the-target's-past guard
    owner_head_unnamed     rule 5 admits where the withdrawal's head does not name the owner-binding
    owner_signer_unread    rule 5 admits any signer, not the owner
    owner_kept_bars        the kept list bars rule 5 (it binds it no more than it binds rule 1)
    owner_arm_unread       rule 5 is not read
    quorum_open            a cosigned target is withdrawn by its author, as any row is (rule 0 unread)
    rule0_any_cosigner     a cosigned target is withdrawn by a quorum or by the author's key too
    person_unread          two keys of one person are two parties (rule 1 and rule 2 read by key)
    affiliation_read       an affiliation's withdrawal under rule 2 is admitted
    kept_unread            the kept list bars nothing
    leaf_vouch_by_person   a leaf vouch is withdrawn by any key the rules name, not its signer's alone
    kept_binds_author      the kept list bars the author too
    kept_unbinds_delegate  the kept list does not bind a delegate of a named party
    proxy_unread           rule 3 is not read
    proxy_competing_unread a proxy is not suspended while two bindings compete
    delegate_unread        rule 4 is not read
    delegate_past_unread   a delegation not shown to be in w's past counts
    wait_unread            a delegation the past cannot place is read as not live (no wait)
    rule_highest           the highest admitting rule is recorded, not the lowest
    takedown_unforced      every held takedown notice of the row is a takedown, in force or not
    binding_admits         a canonical_binding admits as rule 2 (the shipped reading; the text says it admits nothing)
    recovery_unscoped      the owner-binding recovery path is read for any target, not only an owner-binding
    delegate_of_stranger   a delegate of any key is admitted, not only of the author or a named party
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)

MUT = set()
NOT_ADMITTED = "federation_withdraws_not_admitted"
OWNER = 5


def row(id, signer, subjects=(), cosigned=False, quorum=False, owner_binding=False, head=None, agent=False,
        family=None, selectors=()):
    return {"id": id, "signer": signer, "subjects": tuple(subjects), "cosigned": cosigned, "quorum": quorum,
            "owner_binding": owner_binding, "head": head, "agent": agent, "family": family,
            "selectors": tuple(selectors)}


def _cells():
    import audience as AU
    return {f["family"]: f.get("withdraw") for f in AU.TABLE["families"]}


CELLS = _cells()


def _term(term, selectors):
    """Whether one `name=alt|alt` term of an arm matches a presented selector."""
    name, _, alts = term.strip().partition("=")
    for sel in selectors:
        n, _, v = sel.partition("=")
        if n != name:
            continue
        for alt in alts.split("|"):
            a, b = alt.split(":"), v.split(":")
            if len(a) == len(b) and all(x == y or (x.startswith("{") and x.endswith("}")) for x, y in zip(a, b)):
                return True
    return False


def _arm(key, selectors):
    return all(_term(t, selectors) for t in key.split(" & "))


def kept(family, selectors=(), cells=None):
    """Whether the family model bars a named party's withdrawal of a row of `family` presenting `selectors` (see the
    module). True is kept."""
    import audience as AU
    if "table_kept_unread" in MUT or family is None:
        return False
    pat = AU.family_of(family)
    cell = (CELLS if cells is None else cells).get(pat) if pat not in (None, AU.AMBIGUOUS) else None
    if pat in (None, AU.AMBIGUOUS) or cell is None:
        return "table_gap_may" not in MUT
    if isinstance(cell, bool):
        return not cell
    arms = [(k, b) for k, b in cell if k != "*"]
    star = [b for k, b in cell if k == "*"]
    sels = list(selectors)
    if not sels:
        return "table_gap_may" not in MUT
    hits = [b for k, b in arms if _arm(k, sels)]
    if hits:
        return (all(not b for b in hits)) if "table_any_selector" in MUT else any(not b for b in hits)
    if "table_star_unread" in MUT or not star:
        return True
    return not star[0]


def keeps_copy(t, node, W):
    """Whether `node`'s copy of target `t` is the signer's or a named party's own self copy (see the module)."""
    if "copy_any_node" in MUT:
        return True
    if "copy_person_unread" in MUT:
        same = lambda a, b: a == b
    else:
        same = lambda a, b: same_author(W, a, b)
    if same(t["signer"], node):
        return True
    if "copy_subject_unread" in MUT:
        return False
    return any(same(n, node) and (not_affiliation(W, n) or "copy_affiliation_read" in MUT) for n in t["subjects"])


def _person(W, k):
    return (W.get("persons") or {}).get(k)


def same_person(W, a, b):
    if "person_unread" in MUT:
        return False
    p = _person(W, a)
    return p is not None and p == _person(W, b)


LEAF_VOUCH = "mls:leaf_vouch"


def same_author(W, a, b):
    return a == b or same_person(W, a, b)


def not_affiliation(W, k):
    return k not in (W.get("affiliations") or ())


def kept_row(t):
    return bool(t.get("family")) and kept(t["family"], t.get("selectors", ()))


def admits(w, t, W):
    """The answer for withdrawal w of target t, over the readings W."""
    rules = []                   # admitting rules, not barred by the kept list: (rule)
    barred = False
    pending = []                 # delegation rows the past cannot place: the answer waits on the LEAST (F11)
    s = w["signer"]
    kept = (t["id"] in (W.get("kept") or ()) or kept_row(t)) and "kept_unread" not in MUT
    if t["cosigned"] and "quorum_open" not in MUT:
        if w["quorum"] or ("rule0_any_cosigner" in MUT and s == t["signer"]):
            return ("admitted", t["id"], 0)
        return ("not_admitted",)
    if "stranger_admitted" in MUT:
        return ("admitted", t["id"], 1)
    # CC 5.1: a vouch for a leaf is withdrawn by the key that signed it, and by no other key, its person's included
    # (MUTATION leaf_vouch_by_person: read by the rules of any other row)
    if t.get("family") == LEAF_VOUCH and "leaf_vouch_by_person" not in MUT:
        return ("admitted", t["id"], 1) if s == t["signer"] else ("not_admitted",)
    if same_author(W, t["signer"], s):
        if kept and "kept_binds_author" in MUT:
            return ("kept",)
        rules.append(1)
    if "binding_admits" in MUT and any((W.get("bindings") or {}).get(s) == n for n in t["subjects"]):
        rules.append(2)
    # rule 2
    if not_affiliation(W, s) or "affiliation_read" in MUT:
        if any(n == s or same_person(W, n, s) for n in t["subjects"]):
            if kept:
                barred = True
            else:
                rules.append(2)

    def live(d):
        """whether delegation row d counts: in w's past; a past that cannot tell waits (on the least such row)"""
        if d is None:
            return False
        if "delegate_past_unread" in MUT:
            return True
        known = (W.get("past") or {}).get((d, w["id"]))
        if known is None:
            if "wait_unread" not in MUT:
                pending.append(d)
            return False
        return known

    if "proxy_unread" not in MUT:
        for n in t["subjects"]:
            if n in (W.get("competing") or ()) and "proxy_competing_unread" not in MUT:
                continue
            if live((W.get("proxies") or {}).get((n, s))):
                if kept:
                    barred = True
                else:
                    rules.append(3)
    if "delegate_unread" not in MUT:
        if live((W.get("delegates") or {}).get((t["signer"], s))):
            rules.append(4)
        if t["owner_binding"] or "recovery_unscoped" in MUT:
            for frm in (t["signer"],) + tuple(n for n in t["subjects"] if not_affiliation(W, n)):
                if live((W.get("recoveries") or {}).get((frm, s))):
                    if kept and frm != t["signer"]:
                        barred = True
                    else:
                        rules.append(4)
        for n in t["subjects"]:
            if not_affiliation(W, n) and live((W.get("delegates") or {}).get((n, s))):
                if kept and "kept_unbinds_delegate" not in MUT:
                    barred = True
                else:
                    rules.append(4)
        if "delegate_of_stranger" in MUT:
            for (frm, sg), d in sorted((W.get("delegates") or {}).items()):
                if sg == s and live(d):
                    rules.append(4)
    oh = (W.get("owner_at_head") or {}).get((w.get("head"), t["signer"])) if "owner_arm_unread" not in MUT else None
    if oh is not None and (t["agent"] or "owner_node_reached" in MUT):
        o, bs = oh
        b = w["head"]
        if (o == s or "owner_signer_unread" in MUT) and (b in bs or "owner_head_unnamed" in MUT):
            known = True if "owner_past_unread" in MUT else (W.get("past") or {}).get((b, t["id"]))
            if known is None:
                pending.append(b)
            elif known:
                if kept and "owner_kept_bars" in MUT:
                    barred = True
                else:
                    rules.append(OWNER)
    if rules:
        return ("admitted", t["id"], max(rules) if "rule_highest" in MUT else min(rules))
    if barred:
        return ("kept",)
    if pending:
        return ("wait", min(pending))
    return ("not_admitted",)


def takedowns(S, row, own=None, lifts=None):
    """The takedown notices in force that reach row `row` (CC 4.5.3, "The same bytes in two rooms": "A duty holder's notice counts for every row of the room it is
    placed in that commits to the bytes it names, and for no row of another room"; #190), as [{id, requires, cut}] ascending by id: the notice that names the row
    (`of`), and a notice placed in the row's room whose content row commits to a digest the row commits to (`digests`), later rows included. What rows are held
    decides, never an order. `requires` is what the notice's basis requires of a holder (`seat.basis_requires`); `cut` the digests the notice cuts (the row's
    own digests where the notice names it, else those it shares with the notice's content row). A row that is not held is reached only by a notice naming it.
    MUTATIONS reach_any_room (a notice of another room reaches a row), reach_only_named (no row but the one named), reach_cut_all (all the row's digests are cut),
    takedown_unforced (a notice not in force counts). `lifts`: {notice id: the facts of the members' lift of it by objections} (`moderation.in_force`): a notice they
    lifted reaches nothing."""
    import seat as ST
    import moderation as M
    x = S.by.get(row)
    room = None if x is None else x.get("room", x.get("obj"))
    mine = set() if x is None else set(x.get("digests", ()))
    out = []
    for n in S.Cs:
        if ST.family(n) != "takedown_notice" or not ("takedown_unforced" in MUT or M.in_force(S, n["id"], own, (lifts or {}).get(n["id"]))):
            continue
        named = n.get("of") == row
        c = S.by.get(n.get("of"))
        shared = mine & set(c.get("digests", ())) if c is not None else set()
        near = x is not None and c is not None and (n.get("obj") == room or "reach_any_room" in MUT) and bool(shared) and "reach_only_named" not in MUT
        if not (named or near):
            continue
        cut = mine if named or "reach_cut_all" in MUT else shared
        out.append({"id": n["id"], "requires": ST.basis_requires(ST.family_param(n)), "cut": sorted(cut)})
    return sorted(out, key=lambda t: t["id"])


def taken_down(S, content, own=None, lifts=None):
    """The ids of the takedown notices in force that reach the row `content` (`takedowns`): what a host that asks only whether a row is taken down reads."""
    return [t["id"] for t in takedowns(S, content, own, lifts)]
