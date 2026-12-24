"""
manifest.py: DOES THIS MANIFEST ROW STAND (kernel 0.9.0; rules page MANIFEST_STANDING.md; text CC 3.1.2.1 as `P3:n`,
CC 4.2.1, CC 4.5.5, CC 2.7.7, CC 2.4.1.1). One pure function: stands(mid, W) -> dict.

    answer          "stands" | "refused" | "waits"
    row, token      for refused: the row that failed (m, or the cited row that failed, P3:198) and the line's token
    waits           for waits: a sorted list of (part, id)
    grant, acceptance   the ids judged (or None)
    refusals        every refusal found, in the page's order, (line, row, token, other); the answer names the first
    other           for refused equivocation: the lowest id of the held rows it differs from; for superseded: the
                    lowest id of the superseding rows (of the row named in `row`)
    supersedes      the id m itself supersedes, or None
    signer_granted  "yes" | "no" | "waits": lines 4 to 9 of 4.2 for the grant section 3 reaches, whatever the answer
                    (a bounded grants part is "waits")
    blob_checked    the blob is held and the host read it (blob fact `read`, default True): the comparison was made

An INSTALLER (CC 3.1.2.1, page section 9) is read as an approval is, with blob facts `files` (the file count) and `file_digest` (the entry's SHA-256; either absent = not read: the row waits) that
must be 1, `evidence_refs` a sequence of two different digests (the blob's first) and at least one cite (none: edition2_payload_invalid).

THE WORLD `W` (a dict; every key optional, absent = empty / all complete):
    rows        list of held manifest rows (m, the slot's rows, the superseding rows, the cited rows), each a dict:
                id, kind ("build" | "tree" | "approval" | "installer"), signer, project, version, target, head, stands_on,
                cites [ids], desc (what two rows of one slot must agree on: the build descriptor; an approval's
                cited blob), supersedes (id or None), blob (None = not held, else the blob facts, below)
    other       ids of held rows that are not manifest rows
    complete    {part: bool}, parts slot, withdrawals, grants, answers, bindings, receipts (absent = True)
    grants      {gid: {sub, scope [tokens], projects (list or None), bundles [ids], count, withdrawn}}
    acceptances {aid: {answers (gid), shape, owner_of, withdrawn, rebound}}
    declines    {gid: [{by_owner, stands}]}
    waits_on    {row id: [ids]}  rows the receipt-aware ends (manifest::ends) cannot be told without: a wait on each
    descent     {(head, bundle): "yes" | "no" | "head_not_held" | "count_not_met"}
    withdraws   {row id: [ "stands" | "no" | "waits" ]}   one entry per held `withdraws` of the row
    Blob: None (not held), {"read": False} (held, the host did not read it), or raw facts {len, digest, codec (None, or
    the codec's token of P3:91-104), project, version, target}. The row states manifest_size, manifest_hash (a build or
    tree row) and evidence_refs (an approval). The comparison is computed here: for a build or tree row size, then
    digest, then the codec token, then project, version and target; for an approval its digest among evidence_refs, then
    the codec token, then the blob's target against the row's; project and version are the blob's.

INPUT FACTS (answers the kernel already gives, taken as given, never recomputed):
    grant count        grants[g].count: met | short | no_voice | voices_not_in_force | scope_not_in_force | bundle_not_held
                       (Root::grant_in_force and its reasons; grant_unknown is "the grant is not held")
    grant withdrawal   grants[g].withdrawn (a counted withdrawal is held), grants[g].withdrawal_waits (one waits: Root.withdrawal_counts)
    grant withdrawal   grants[g].withdrawn: a counted withdrawal of the grant is held
    owner_of           acceptances[a].owner_of: ok | acceptance_by_grantee | acceptance_other_binding |
                       owner_binding_other_key | acceptance_not_by_owner | grantee_has_no_owner | binding_not_held
                       (standing::owner_of; grantee_has_no_owner from standing::answers' two owners, or a person's key)
    acceptance shape   acceptances[a].shape: ok | acceptance_other_grantee | acceptance_other_scope (the sub is not the
                       grantee: `replies`; its placement: a caller fact). acceptance_other_grant is dropped: section 3
                       judges the grant the acceptance answers, so it cannot arise
    acceptance withdrawn acceptances[a].withdrawn: a held withdrawal of it stands
    re-binding         acceptances[a].rebound: a re-binding of the acceptance's binding is held
    decline            declines[g]: per held decline of the grant, by_owner (signed by the grantee's owner) and
                       stands (no standing withdrawal of it)
    descent            per (head, bundle the grant names): yes | no | head_not_held | count_not_met
    withdrawal         withdraws[id]: per held withdrawal of a row, whether it stands under CC 2.4 (withdraws::admits)
    ends               grants[g].withdrawn, acceptances[a].rebound: receipt-aware (manifest::ends over standing::answers: CC
                       2.4.1.1 and the conferral-end rules read "clean"), so no receipt is a fact here
    blob facts         above (caller-supplied; the crate decodes nothing)
    completeness       complete[part]

COMPUTED HERE (the page's own lines): section 2 (a bounded part waits), section 3 (the one grant), 4.1 (withdrawn,
superseded by the same signer, equivocation with the supersedes closure and an approval's slot), 4.2 lines 4 to 8 and the
wait of 9, 4.3 (descent from any one named bundle), 4.4 lines 12, 13, 14, 15 and 16 over the input facts, 4.5 (cited
rows, recursively), section 5 (a refusal from held rows beats a wait), section 6 (blob refusals; an approval waits
without its blob; a build or tree row stands with blob_checked false), the three kinds and their family tokens, scope
reach by the directional rule (`covers`, trust_root/root.py, seat::covers in the crate).

Order of refusals (the first is named): blob (digest, then format, then fields), 1 withdrawn, 2 superseded,
3 equivocation, `build_row_stands_on_nothing`, 4 .. 8, 10, 12, 13, 14, 15, 16, 17.

Planted breaks (MUT), each must change a case or a sweep world of check_manifest.py: see PLANTS in that file.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(HERE, "..", "trust_root"))
import root as RT  # noqa: E402

MUT = set()
PARTS = ("slot", "withdrawals", "grants", "answers", "bindings", "receipts")
FAMILY = {"build": "provenance:build_manifest", "tree": "provenance:file_manifest", "approval": "agent_files:build",
          "installer": "agent_files:installer"}
BLOBBED = ("approval", "installer")           # the kinds whose project and version are the blob's, and that wait without it (the installer's payload, standing and verdicts are the approval's)
PAYLOAD = "edition2_payload_invalid"
ATTEST = "infra:attest"
OWNER_TOKENS = ("acceptance_other_binding", "owner_binding_other_key", "grantee_has_no_owner")


COUNT_OF = {None: "met", "grant_count_short": "short", "grant_voices_not_in_force": "voices_not_in_force",
            "grant_scope_not_in_force": "scope_not_in_force", "genesis_bundle_not_anchored": "bundle_not_held",
            "grant_bundle_void": "bundle_not_held",
            "grant_bundles_not_antichain": "bundle_not_held"}   # no verdict line: not counted at this reader


def count_of(reason):
    """Root.grant_in_force's answer (None: Ok, else its reason) as the count input: `grant_unknown` is "the grant is
    not held" (None returned: wait on the grant); a reason not listed reads as the unresolved wait, never as met."""
    if reason == "grant_unknown": return None
    if "count_of_unknown_met" in MUT and reason not in COUNT_OF: return "met"      # PLANT: a reason not known is a pass
    if "count_of_unknown_is_short" in MUT and reason == "grant_bundle_void": return "short"   # PLANT: a void bundle is a short count
    return COUNT_OF.get(reason, "bundle_not_held")


def grant_end(answers):
    """The grant's end from the answers of Root.withdrawal_counts over every held withdrawal of it: "counted" where one
    counts, else "waits" where one waits, else "none" (a withdrawal that counts nothing here concludes nothing)."""
    if "counts" in answers and "grant_end_counts_unread" not in MUT: return "counted"
    if "waits" in answers: return "waits"
    return "none"


OWNER_OF_VALUE = {"stands": "ok", "undecided": "binding_not_held", "acceptance_by_grantee": "acceptance_by_grantee",
                  "acceptance_other_binding": "acceptance_other_binding", "owner_binding_other_key": "owner_binding_other_key",
                  "acceptance_not_by_owner": "acceptance_not_by_owner", "two_owners": "grantee_has_no_owner"}


def owner_of_value(reason):
    """The owner_of input from the reason chain_answers (standing::answers) gives a row that stands on an acceptance:
    stands is ok; two live owners is grantee_has_no_owner; a cited binding not held (undecided) is binding_not_held. None
    for a reason that is no answer about the owner but about what the row stands on (no_acceptance, names_binding,
    not_an_acceptance, not_the_grantee, the deputy reasons): build_row_stands_on_nothing and the lines before.
    MUTATION owner_of_two_owners_unread."""
    if reason == "two_owners" and "owner_of_two_owners_unread" in MUT: return "ok"
    return OWNER_OF_VALUE.get(reason)


def owner_of_identity(ident):
    """grantee_has_no_owner where the grantee's key is a person's (identity type user and not node: no owner-binding
    binds it, CC 3.1.2.1 "A pipeline with no owner has no acceptance, and its grant confers nothing"), else ok (the
    acceptance is read by owner_of_value). MUTATION owner_of_identity_unread."""
    ident = tuple(ident)
    if "owner_of_identity_unread" in MUT: return "ok"
    return "grantee_has_no_owner" if "user" in ident and "node" not in ident else "ok"


def replies(grantee, acceptance, owner, declines):
    """The reply facts of lines 12 to 14 from rows. `grantee`: the grant's grantee key. `acceptance`: {"sub", "signer",
    "withdrawals"}: its `sub` and every held withdrawal of it as withdraws::admits gives it ("stands" | "no" |
    "waits"). `owner`: the key that owns the grantee's key by the binding the acceptance cites (standing::owner_of's
    binding, held, live, of the grantee's key), or None where there is none. `declines`: [{"signer", "withdrawals"}].
    Returns the View's facts: {"other_grantee": the acceptance's sub is not the grantee (P3:151), "withdrawn": a
    withdrawal of the acceptance stands (P3:152; admits decides who may withdraw), "withdrawal_waits": none stands
    and one waits, "declines": [{"by_owner": the signer is that owner (a decline by any other key is no decline,
    P3:163), "stands": no withdrawal of it stands, "waits": none stands and one waits}]}. Contested and declined
    (CC 2.7.7 rule 6: an acceptance and a decline by the same owner that both stand: neither counts) are read from
    these by `judge`, not here. MUTATIONS replies_sub_unread, replies_decline_any_key, replies_withdrawal_any."""
    def stands(ws): return "stands" in ws or ("replies_withdrawal_any" in MUT and bool(ws))
    out = {"other_grantee": acceptance["sub"] != grantee and "replies_sub_unread" not in MUT,
           "withdrawn": stands(acceptance["withdrawals"]),
           "withdrawal_waits": "waits" in acceptance["withdrawals"] and not stands(acceptance["withdrawals"]),
           "declines": []}
    for d in declines:
        ws = d["withdrawals"]
        out["declines"].append({"by_owner": owner is not None and d["signer"] == owner or "replies_decline_any_key" in MUT,
                                "stands": not stands(ws) and "waits" not in ws,
                                "waits": "waits" in ws and not stands(ws)})
    return out


WITHDRAWAL_OF = {"admitted": "stands", "not_admitted": "no", "kept": "no", "wait": "waits"}


def withdrawal_of(result):
    """withdraws.admits' answer as the input: an admitted withdrawal stands; NotAdmitted and Kept (only a rule the kept
    list bars would admit it; none of the three manifest families is kept) conclude nothing; Wait cannot yet be told.
    MUTATION withdrawal_of_kept_stands."""
    if result == "kept" and "withdrawal_of_kept_stands" in MUT: return "stands"
    return WITHDRAWAL_OF[result]


def want_scope(kind):
    return ATTEST + ":" + FAMILY[kind]


def covers(have, want):
    if "scope_widens" in MUT:                       # PLANT: a child also covers its parent
        return have == want or want.startswith(have + ":") or have.startswith(want + ":")
    if "scope_exact" in MUT:                        # PLANT: Verify's reading, exact family or infra:attest only
        return have == ATTEST or have == want
    return RT.covers(have, want)


def in_role(tok):
    if "out_of_role_exact" in MUT:                  # PLANT: exact membership in the four strings
        return tok in (ATTEST, ATTEST + ":provenance:build_manifest", ATTEST + ":provenance:file_manifest",
                       ATTEST + ":agent_files:build")
    return tok == ATTEST or tok.startswith(ATTEST + ":")


def _supersedes_reach(rows, a, b):
    """a supersedes b, directly or through held rows."""
    seen = set()
    cur = rows.get(a)
    while cur is not None and cur["id"] not in seen:
        seen.add(cur["id"])
        n = cur.get("supersedes")
        if n is None:
            return False
        if n == b:
            return True
        cur = rows.get(n)
    return False


def _component(rows, a):
    """Verify's reading: the undirected component of supersedes links."""
    out, todo = {a}, [a]
    while todo:
        x = todo.pop()
        for r in rows.values():
            s = r.get("supersedes")
            if (r["id"] == x and s in rows and s not in out) or (s == x and r["id"] not in out):
                n = s if r["id"] == x else r["id"]
                out.add(n)
                todo.append(n)
    return out


def _wd(W, rid):
    rs = (W.get("withdraws") or {}).get(rid, ())
    if "withdraw_unadmitted_counts" in MUT:         # PLANT: any held withdrawal counts
        return bool(rs), False
    return any(r == "stands" for r in rs), any(r == "waits" for r in rs)


def _blob(r):
    """The blob a row is judged by: its blob fact, and for an INSTALLER whose file count the host did not state (`files` absent), a blob held and not
    read (it waits, `blob_checked` false, and gives no project or version). The entry's digest is asked only of a blob that lists exactly one file: one that lists none or several
    has no one entry, and a blob that fails its format (`codec`) lists nothing that can be counted; both are refused and never wait. MUTATIONS installer_files_unread,
    installer_digest_first (the digest is asked before the count), installer_codec_waits (a blob that fails its format waits for its count)."""
    b = r.get("blob")
    if r["kind"] == "installer" and b is not None and b.get("read", True) and "installer_files_unread" not in MUT:
        if b.get("codec") and "installer_codec_waits" not in MUT:
            return b
        if b.get("files") is None:
            return {"read": False}
        if b.get("file_digest") is None and "installer_filedigest_unread" not in MUT and (b["files"] == 1 or "installer_digest_first" in MUT):
            return {"read": False}
    return b


def installer_form(m):
    """What the installer's SECOND digest is: "whole" where it is the SHA-256 the tree blob's one entry states (`file_digest`: the whole file), "chunk_manifest"
    where it is another (a version 1 chunk manifest's digest, CC 3.1.3.4: the joined bytes' SHA-256 is then compared with the entry's at arrival,
    blob.installer_bytes), "unread" where the blob is not held, not read, or states no file count or no digest (the row waits). MUTATION installer_form_whole."""
    b = _blob(m)
    er = list(m.get("evidence_refs", ()))
    if b is None or not b.get("read", True) or len(er) != 2:
        return "unread"
    if "installer_form_whole" in MUT:
        return "whole"
    return "whole" if er[1] == b.get("file_digest") else "chunk_manifest"


def judge(W, mid, seen=()):
    rows = {r["id"]: r for r in W.get("rows", ())}
    if mid not in rows:                             # the row asked about is not held: a wait on it
        return {"grant": None, "acceptance": None, "blob_checked": False, "signer_granted": "waits",
                "supersedes": None, "refusals": [], "answer": "waits", "waits": [("row", mid)]}
    m = rows[mid]
    kind = m["kind"]
    other = set(W.get("other", ()))
    grants = W.get("grants", {})
    accs = W.get("acceptances", {})
    comp = W.get("complete", {})
    ref, wait = [], set()
    out = {"grant": None, "acceptance": None}

    def R(line, tok, row=None, other=None):
        ref.append((line, row or mid, tok, other))

    # section 2: a bounded part waits (a bound is never a pass and never a refusal)
    if "bound_as_complete" not in MUT:
        for p in PARTS:
            if comp.get(p, True) is False:
                wait.add(("bound:" + p, mid))

    # section 6: the blob: raw facts the caller states (the crate decodes nothing), compared with the row here
    blob = _blob(m)
    read = blob is not None and (blob.get("read", True) or "blob_checked_ignores_read" in MUT)
    checked = read
    if kind == "installer":
        # row-only facts, refused from the held row whatever the blob: no cites at all is the door's refusal (edition2_payload_invalid);
        # evidence_refs is a sequence of exactly two different digests (the tree blob's, then the installer's own)
        if not m.get("cites") and "installer_cites_unread" not in MUT:
            R(-1, PAYLOAD)
        er = list(m.get("evidence_refs", ()))
        if "installer_refs_unread" not in MUT and (len(er) != 2 or er[0] == er[1]):
            R(0, PAYLOAD)
    if "blob_checked_always" in MUT:                # PLANT: the descriptor check reported as made
        checked = True
    if blob is None:
        if kind in BLOBBED and "approval_stands_without_blob" not in MUT:
            wait.add(("blob", mid))
        elif kind not in BLOBBED and "build_blob_required" in MUT:        # PLANT: a build row waits on its blob
            wait.add(("blob", mid))
        elif kind not in BLOBBED and "build_blob_missing_refused" in MUT:  # PLANT: a blob not held is a mismatch
            R(0, "build_manifest_descriptor_mismatch")
    elif not read:
        if kind in BLOBBED:
            wait.add(("blob", mid))                 # held, but the host did not read it: an approval cannot stand on that
    elif "blob_unread" not in MUT:
        mismatch = "build_manifest_descriptor_mismatch"
        if kind in BLOBBED:
            # P3:196: the blob's digest is among the row's evidence_refs (no length: the row carries none), the codec's
            # own token, then the blob's target against the family's target; project and version are the blob's.
            # An installer: the blob's digest is the FIRST of its two, then the codec's token, then exactly ONE file, then the target
            er = list(m.get("evidence_refs", ()))
            if kind == "installer":
                bad_digest = (not er or blob.get("digest") != er[0]) and "installer_digest_any" not in MUT or \
                    ("installer_digest_any" in MUT and blob.get("digest") not in er)
            else:
                bad_digest = blob.get("digest") not in er
            if bad_digest and "approval_digest_unread" not in MUT:
                R(0, mismatch)
            elif blob.get("codec"):
                R(0, blob["codec"])
            elif kind == "installer" and blob.get("files") != 1 and "installer_files_any" not in MUT:
                R(0, "file_manifest_empty_files" if blob.get("files") == 0 and "installer_empty_as_mismatch" not in MUT else mismatch)
            elif blob.get("target") != m["target"] and "blob_fields_unread" not in MUT:
                R(0, mismatch)
        else:
            # P3:85, P3:114: a fetcher checks size before hashing; then the codec's token; then project, version, target
            if blob["len"] != m["manifest_size"] and "blob_size_unread" not in MUT:
                R(0, mismatch)
            elif blob["digest"] != m["manifest_hash"]:
                R(0, mismatch)
            elif blob.get("codec"):
                R(0, blob["codec"])
            elif (blob["project"], blob["version"], blob["target"]) != (m["project"], m["version"], m["target"]) \
                    and "blob_fields_unread" not in MUT:
                R(0, mismatch)
    # an approval's project and version are the blob's: a blob not held, or held and unread, gives none
    if kind in BLOBBED:
        got = blob if blob is not None and blob.get("read", True) else {}
        proj, ver = got.get("project"), got.get("version")
    else:
        proj, ver = m.get("project"), m.get("version")

    # 4.1 the row's own slot
    wd, wdw = _wd(W, mid)
    if wd and "withdrawn_unread" not in MUT:
        R(1, "build_manifest_withdrawn")
    elif wdw:
        wait.add(("withdrawal", mid))
    for sk in sorted(rows):
        s = rows[sk]
        if s.get("supersedes") == mid and "superseded_unread" not in MUT:
            if s["signer"] == m["signer"] or "superseded_any_signer" in MUT:
                R(2, "build_manifest_superseded", other=sk)
                break
    if "equivocation_unread" not in MUT:
        for p in sorted(rows):
            if p == mid:
                continue
            q = rows[p]
            if q["kind"] != kind or q["signer"] != m["signer"] or q["target"] != m["target"]:
                continue
            if q.get("desc") == m.get("desc"):
                continue
            qw, _ = _wd(W, p)
            if qw and "equivocation_withdrawn_counts" not in MUT:
                continue
            if kind in BLOBBED:
                if "equivocation_approval_unread" in MUT:
                    continue
                if _blob(m) is None or not _blob(m).get("read", True):
                    continue                        # m's own blob wait is already named
                qb = _blob(q)
                if qb is None or not qb.get("read", True):
                    if "approval_eq_blob_unheld_ignored" in MUT:
                        continue
                    wait.add(("blob", p))
                    continue
                if (qb.get("project"), qb.get("version")) != (proj, ver):
                    continue
            elif (q.get("project"), q.get("version")) != (proj, ver):
                continue
            if "equivocation_chain_ignored" in MUT:
                if _supersedes_reach(rows, p, mid) or _supersedes_reach(rows, mid, p):
                    continue
                if p in _component(rows, mid):      # PLANT: Verify's undirected component
                    continue
            elif _supersedes_reach(rows, p, mid) or _supersedes_reach(rows, mid, p):
                continue
            R(3, "build_manifest_equivocation", other=p)
            break

    # section 3: the grant judged, by the row's own names
    sid = m.get("stands_on")

    def grant_lines(gid, aid, ref, wait):
        g = grants[gid]
        a = accs[aid]

        def R(line, tok):
            ref.append((line, mid, tok, None))
        sg = "yes"

        def grade(v):
            nonlocal sg
            if v == "no" or (v == "waits" and sg == "yes"):
                sg = v
        if g["sub"] != m["signer"] and "grant_other_grantee_unread" not in MUT:
            R(4, "grant_other_grantee")
            grade("no")
        toks = list(g["scope"])
        if g.get("projects") is not None and "out_of_role_unread" not in MUT \
                and any(not in_role(t) for t in toks):
            R(5, "pipeline_grant_out_of_role")
            grade("no")
        if "scope_unread" not in MUT and not any(covers(t, want_scope(kind)) for t in toks):
            R(6, "build_manifest_scope_not_granted")
            grade("no")
        if proj is None:
            grade("waits")
        if proj is not None and "project_unread" not in MUT:
            ps = g.get("projects")
            if "project_default_all" in MUT and ps is None:     # PLANT: no `projects` confers every project
                pass
            elif ps is None or proj not in ps:
                R(7, "build_manifest_project_not_granted")
                grade("no")
        if g.get("withdrawn") and "grant_withdrawn_unread" not in MUT:
            if comp.get("receipts", True) is False and "bound_as_complete" not in MUT:
                wait.add(("bound:receipts", mid))
                grade("waits")
            else:
                R(8, "grant_withdrawn")
                grade("no")
        # 8b a withdrawal of the grant that waits (Root.withdrawal_counts: its head not held, or not counted): the grant's
        # answer stands as it was, with a wait (whether a clean receipt of m would settle the row cannot be told before the
        # withdrawal is read)
        if g.get("withdrawal_waits") and "withdrawal_waits_unread" not in MUT:
            wait.add(("grant_withdrawal", gid))
            grade("waits")
        c = g["count"]
        if c != "met" and "count_unread" not in MUT:
            if c in ("short", "no_voice"):
                grade("waits")
                if "count_short_refused" in MUT:
                    R(9, "grant_count_short")
                else:
                    wait.add(("grant_count", gid))
            else:
                grade("waits")
                if "unresolved_refused" in MUT:
                    R(9, c)
                else:
                    wait.add(("grant_resolve", gid))
        # 4.3 the head: descent from any one bundle the grant names
        if "head_unread" not in MUT:
            bs = list(g["bundles"])
            if "head_first_only" in MUT:
                bs = sorted(bs)[:1]
            res = [(W.get("descent") or {}).get((m["head"], b), "head_not_held") for b in bs]
            if "yes" in res:
                pass
            elif any(r in ("head_not_held", "count_not_met") for r in res):
                if "head_wait_refused" in MUT:
                    R(10, "build_row_other_head")
                else:
                    wait.add(("head", m["head"]))
            else:
                R(10, "build_row_other_head")
        # 4.4 the owner's answer
        decs = [d for d in (W.get("declines") or {}).get(gid, ())
                if (d["by_owner"] or "decline_any_key" in MUT) and d["stands"]]
        valid = a["shape"] == "ok" and a["owner_of"] == "ok"
        if decs:
            if valid and not a["withdrawn"] and "contested_unread" not in MUT:
                R(12, "grant_contested")
            elif "declined_unread" not in MUT:
                R(13, "grant_declined")
        # a decline whose withdrawal cannot yet be told is neither standing nor gone: a wait
        if any(d["by_owner"] and d.get("waits") and not d["stands"] for d in (W.get("declines") or {}).get(gid, ())):
            wait.add(("withdrawal", gid))
        # line 14, in the table's order: the acceptance's sub, the grantee's own signature and the owner (both from
        # standing::owner_of), its placement, its withdrawal; line 15: the owner-binding it rests on
        ow = a["owner_of"]
        if a["shape"] == "acceptance_other_grantee" and "acc_shape_unread" not in MUT:
            R(14, "acceptance_other_grantee")
        if ow in ("acceptance_by_grantee", "acceptance_not_by_owner") and "owner_of_unread" not in MUT:
            R(14, ow)
        if a["shape"] == "acceptance_other_scope" and "acc_shape_unread" not in MUT:
            R(14, "acceptance_other_scope")
        if a["withdrawn"] and "acc_withdrawn_unread" not in MUT:
            R(14, "acceptance_withdrawn")
        elif a.get("withdrawal_waits"):
            wait.add(("withdrawal", aid))
        if ow == "binding_not_held":
            if "binding_wait_unread" not in MUT:
                wait.add(("binding", aid))
        elif ow in ("acceptance_other_binding", "owner_binding_other_key", "grantee_has_no_owner") \
                and "owner_of_unread" not in MUT:
            R(15, ow)
        if a.get("rebound") and "rebound_unread" not in MUT:
            if comp.get("receipts", True) is False and "bound_as_complete" not in MUT:
                wait.add(("bound:receipts", mid))
            else:
                R(16, "acceptance_other_binding")
        if comp.get("grants", True) is False and "bound_as_complete" not in MUT:
            grade("waits")
        if "signer_granted_reads_rest" in MUT and sg == "yes" and any(l >= 10 for l, *_ in ref):
            sg = "no"                                 # PLANT: signer_granted follows the later lines
        return sg

    sgv = "waits"
    if sid is None or (sid not in accs and (sid in rows or sid in other)):
        R(3.5, "build_row_stands_on_nothing")
        sgv = "no"
    elif sid not in accs:
        wait.add(("acceptance", sid))
    else:
        gid = accs[sid]["answers"]
        if gid not in grants:
            wait.add(("grant", gid))
        else:
            out["grant"], out["acceptance"] = gid, sid
            r2, w2 = [], set()
            sgv = grant_lines(gid, sid, r2, w2)
            if "try_other_grants" in MUT and r2:          # PLANT: every other grant of the signer is tried too
                for g2 in sorted(grants):
                    if g2 == gid or grants[g2]["sub"] != m["signer"]:
                        continue
                    for a2 in sorted(accs):
                        if accs[a2]["answers"] == g2:
                            r3, w3 = [], set()
                            sg3 = grant_lines(g2, a2, r3, w3)
                            if not r3 and not w3:
                                r2, w2, sgv = [], set(), sg3
                                out["grant"], out["acceptance"] = g2, a2
                            break
            ref.extend(r2)
            wait |= w2

    # the rows the facts above could not be told without (a causal past that cannot tell until a row is held)
    for r in sorted((W.get("waits_on") or {}).get(mid, ())):
        wait.add(("past", r))

    # 4.5 builds that compose
    all_checked = checked
    if "cites_unread" not in MUT:
        for cid in sorted(m.get("cites") or ()):
            if cid == mid or cid in seen:
                wait.add(("cited", cid))
            elif cid in rows:
                sub = judge(W, cid, tuple(seen) + (mid,))
                all_checked = all_checked and sub["blob_checked"]
                if sub["answer"] == "refused":
                    ref.append((17, sub["row"], sub["token"], sub.get("other")))
                elif sub["answer"] == "waits":
                    wait.add(("cited", cid))
            elif cid in other:
                pass
            elif "cite_missing_ignored" not in MUT:
                wait.add(("cited", cid))
    res = {"grant": out["grant"], "acceptance": out["acceptance"], "blob_checked": all_checked,
           "signer_granted": sgv, "supersedes": m.get("supersedes")}
    if "signer_granted_reads_slot" in MUT and sgv == "yes" and any(l in (1, 2, 3) for l, *_ in ref):
        res["signer_granted"] = "no"                  # PLANT: signer_granted follows the row's own slot
    if "signer_granted_reads_blob" in MUT and sgv == "yes" and kind not in BLOBBED and blob is None:
        res["signer_granted"] = "waits"               # PLANT: signer_granted follows the blob
    if "signer_granted_reads_cites" in MUT and sgv == "yes" and any(l == 17 for l, *_ in ref):
        res["signer_granted"] = "no"                  # PLANT: signer_granted follows a cited row
    ref.sort(key=lambda t: t[0]) if "refusal_order_reversed" not in MUT else ref.sort(key=lambda t: -t[0])
    if "blob_last" in MUT:                                        # PLANT: the blob refusal sits after the lines
        ref.sort(key=lambda t: (t[0] == 0, t[0]))
    res["refusals"] = list(ref)
    if ref and not (wait and "refusal_dropped_on_wait" in MUT):
        line, row, tok, oth = ref[0]
        if "cite_refusal_as_wait" in MUT and line == 17:
            res.update(answer="waits", waits=sorted(wait | {("cited", row)}))
        else:
            res.update(answer="refused", row=row, token=tok)
            if oth is not None:
                res["other"] = oth
    elif wait:
        res.update(answer="waits", waits=sorted(wait))
    else:
        res.update(answer="stands")
    return res


def stands(mid, W):
    return judge(W, mid)
