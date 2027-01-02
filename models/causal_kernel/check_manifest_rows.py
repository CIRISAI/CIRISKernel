#!/usr/bin/env python3
"""
check_manifest_rows.py: does a manifest row stand, END TO END, from rows (kernel 0.9.0; MANIFEST_STANDING.md section 8).

A world is what a host holds: the bundles of a root and its grants, a reader, and rows (manifest rows, the grant's
acceptances, owner-bindings, declines, receipts, withdrawals), plus the facts that need bytes (a blob) and the parts the
host presents whole. Every fact the answer reads is produced by the real model function that is its source, then the answer
is judged by manifest.judge:

    the grant's count        root.py grant_in_force            -> manifest.count_of
    descent                  root.py descends
    a counted withdrawal     root.py withdrawal_counts         -> manifest.grant_end
    the owner, lines 8, 16   check_conferral_two.chain_answers -> manifest.owner_of_value, the E-rule mapping
    a person's key           manifest.owner_of_identity
    a withdrawal of a row    withdraws.admits                  -> manifest.withdrawal_of
    the replies              manifest.replies

The crate's `manifest::Held` makes the same composition from the same rows (tests/manifest_rows.rs replays the fixture
`manifest_rows.json` through `stands_held`). A world is judged in every order its rows (and bundles) are presented in and
must give one answer. The planted breaks of the composition (a wiring swapped or skipped) must each change an answer.
    python3 -I models/causal_kernel/check_manifest_rows.py
"""
import copy
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import check_conferral_two as CT  # noqa: E402
import check_manifest_ends as ME  # noqa: E402
import check_root as CR  # noqa: E402
import manifest as MF  # noqa: E402
import root as RT  # noqa: E402
import withdraws as WD  # noqa: E402

CE = CT.CE
MUT = set()
ENDED = ME.ENDED
F = CR.F
CATT = {"name": "catt", "duties": ("infra:attest",)}
H3 = CR.H3


# ---------------------------------------------------------------- the composition
def _chain_rows(wd, counted, bundles, grantee, cited):
    """The rows of one row's chain, as standing::answers takes them: "the caller presents the rows of one node under one
    grant": a binding of another node that the acceptance does not cite is not among them."""
    out = [{"id": b["id"], "kind": "bundle", "signer": "count", "names": list(b["prev"])} for b in bundles]
    for r in wd["rows"]:
        k = r["kind"]
        if k == "binding" and grantee is not None and r.get("node") not in (None, grantee) and r["id"] not in cited:
            continue
        if k == "manifest":
            out.append({"id": r["id"], "kind": "act", "signer": r["signer"], "names": list(r.get("names", ())),
                        "head": r["head"], "on": r.get("stands_on")})
        elif k == "end":
            if r["id"] in counted:
                out.append({"id": r["id"], "kind": "end", "signer": r["signer"], "names": list(r.get("names", ())),
                            "head": r["head"]})
        elif k == "receipt":
            out.append({"id": r["id"], "kind": "receipt", "signer": r["signer"], "names": list(r.get("names", ())),
                        "on": r["on"]})
        elif k == "binding":
            out.append({"id": r["id"], "kind": "binding", "half": False, "signer": r["signer"], "names": list(r.get("names", ())),
                        "owner": r["owner"], "node": r.get("node"), "on": r.get("on")})
        elif k == "acceptance":
            out.append({"id": r["id"], "kind": "acceptance", "signer": r["signer"], "names": list(r.get("names", ())),
                        "on": r.get("on"), "cites": list(r.get("cites", ()))})
        else:
            out.append({"id": r["id"], "kind": "other", "signer": r["signer"], "names": list(r.get("names", ()))})
    return out


def _admits(wd, w, t):
    got = WD.admits(WD.row(w["id"], w["signer"], head=w.get("head")), WD.row(t["id"], t["signer"]), {})
    if "withdrawal_of_all_stands" in MUT: return "stands"
    return MF.withdrawal_of({"admitted": "admitted", "not_admitted": "not_admitted", "kept": "kept"}.get(got[0], "wait"))


def compose(wd, mid):
    """The model answer for `mid`: every fact from its source function, then manifest.judge."""
    bundles = wd["bundles"]
    gs = wd["grants"]
    rd = wd["reader"]
    R = RT.Root(bundles, wd.get("revokes", []), gs)
    rows = wd["rows"]
    by = {r["id"]: r for r in rows}
    manifests = [r for r in rows if r["kind"] == "manifest"]
    ident = wd.get("identity", {})
    W = {"rows": [], "other": sorted([r["id"] for r in rows if r["kind"] != "manifest"] + [b["id"] for b in bundles]),
         "complete": dict(wd.get("complete", {})), "withdraws": {}, "grants": {}, "acceptances": {}, "declines": {},
         "descent": {}, "waits_on": {}}

    def withdrawals_of(tid):
        t = by.get(tid)
        if t is None: return []
        return [_admits(wd, w, t) for w in rows if w["kind"] == "withdraw" and w.get("withdraws") == tid]

    for r in manifests:
        W["rows"].append({"id": r["id"], "kind": r["mkind"], "signer": r["signer"], "project": r.get("project"),
                          "version": r.get("version"), "target": r["target"], "head": r["head"],
                          "stands_on": r.get("stands_on"), "cites": list(r.get("mcites", ())), "desc": r["desc"],
                          "supersedes": r.get("supersedes"), "blob": copy.deepcopy(wd.get("blobs", {}).get(r["id"])),
                          "manifest_size": r.get("manifest_size", 0), "manifest_hash": r.get("manifest_hash", ""),
                          "evidence_refs": list(r.get("evidence_refs", ()))})
        W["withdraws"].setdefault(r["id"], [])
    for tid in {w.get("withdraws") for w in rows if w["kind"] == "withdraw"}:
        if tid in by: W["withdraws"][tid] = withdrawals_of(tid)

    def put(d, k, v):
        if k in d and d[k] != v:
            raise AssertionError("rows of one world disagree on %r: %s vs %s" % (k, d[k], v))
        d[k] = v

    for m in manifests:
        acc = by.get(m.get("stands_on"))
        if acc is None or acc["kind"] != "acceptance": continue
        gid = acc["answers"]
        g = R.grants.get(gid)
        if g is None: continue
        ok, why = R.grant_in_force(gid, rd)
        count = MF.count_of(None if ok or "count_unread" in MUT else why)
        if count is None: continue
        heads = sorted({e["head"] for e in rows if e["kind"] == "end" and e.get("withdraws") == gid})
        counted, answers = set(), []
        for h in heads:
            group = [e for e in rows if e["kind"] == "end" and e.get("withdraws") == gid and e["head"] == h]
            voices = sorted({v for e in group for v in (e.get("voices") or [e["signer"]])})
            a = R.withdrawal_counts(gid, h, voices, rd)[0]
            if a == "counts" or "end_counts_unread" in MUT: counted |= {e["id"] for e in group}
            answers.append(a)
        grantee = g["to"]
        conf = set(wd.get("conferrers", ["count"]))
        role = {k: CE.CONFERRER for k in conf}
        role[grantee] = CE.GRANTEE
        crows = _chain_rows(wd, counted, bundles, grantee if "chain_unfiltered" not in MUT else None,
                            set(acc.get("cites") or ()) | {acc.get("on")})
        ans = CT.chain_answers(crows, reader_acks=rd["acks"], role=role)[m["id"]]
        ow_value = MF.owner_of_value(ans["reason"])
        owner_of = (ow_value if ow_value is not None else "ok") if "owner_unread" not in MUT else "ok"
        if ans["reason"] == "undecided":
            W["waits_on"][m["id"]] = [ans["binding"]]
        gw = ans["reason"] == "stands" and ans["grant"] in ENDED
        rb = ans["reason"] == "stands" and ans["under"] in ENDED
        if "ends_flat" in MUT:
            gw, rb = ME.flat(crows) if True else (gw, rb)
        if "two_owners_before_wait" in MUT and ans["reason"] == "undecided" and len(
                {r["owner"] for r in wd["rows"] if r["kind"] == "binding" and r.get("node") == grantee}) > 1:
            owner_of = "grantee_has_no_owner"          # PLANT: two owners named before the binding not held
        if MF.owner_of_identity(ident.get(grantee, ("node",))) == "grantee_has_no_owner" and "identity_unread" not in MUT:
            owner_of = "grantee_has_no_owner"
        owner = ans["owner"] if ans["reason"] == "stands" else None
        wk = MF.grant_end(answers)
        put(W["grants"], gid, {"sub": grantee, "scope": list(g.get("scopes", [g["duty"]])), "projects": g.get("projects"),
                               "bundles": list(g["bundles"]), "count": count, "withdrawn": gw,
                               "withdrawal_waits": wk == "waits" and "grant_end_unread" not in MUT})
        sub = acc.get("sub")
        rp = MF.replies(grantee, {"sub": sub if sub is not None else grantee, "signer": acc["signer"],
                                  "withdrawals": withdrawals_of(acc["id"])}, None, [])
        shape = "acceptance_other_grantee" if rp["other_grantee"] or sub is None else (
            "acceptance_other_scope" if acc["id"] in wd.get("misplaced", ()) else "ok")
        put(W["acceptances"], acc["id"], {"answers": gid, "shape": shape, "owner_of": owner_of,
                                         "withdrawn": rp["withdrawn"] and "acceptance_withdrawal_unread" not in MUT,
                                         "rebound": rb and "rebound_unread" not in MUT,
                                         "withdrawal_waits": rp["withdrawal_waits"]})
        decs = [{"signer": d["signer"], "withdrawals": withdrawals_of(d["id"])} for d in rows
                if d["kind"] == "decline" and d.get("answers") == gid]
        put(W["declines"], gid, MF.replies(grantee, {"sub": grantee, "signer": "-", "withdrawals": []}, owner, decs)["declines"]
            if "declines_unread" not in MUT else [])
        for b in g["bundles"]:
            W["descent"][(m["head"], b)] = R.descends(m["head"], b) if "descent_unread" not in MUT else "yes"
    return MF.judge(W, mid)


def shape(a):
    if a["answer"] == "stands": return ("stands", a["blob_checked"])
    if a["answer"] == "refused": return ("refused", a["row"], a["token"])
    return ("waits", a["waits"])


def want(a):
    return {"answer": a["answer"], "row": a.get("row"), "token": a.get("token"), "other": a.get("other"),
            "waits": [list(w) for w in a.get("waits", [])], "blob_checked": a["blob_checked"],
            "signer_granted": a["signer_granted"], "grant": a["grant"], "acceptance": a["acceptance"],
            "supersedes": a["supersedes"]}


# ---------------------------------------------------------------- the worlds
def blobfacts(kind="build", **kw):
    b = {"read": True, "len": 100, "digest": "bl1" if kind == "approval" else "h", "codec": None, "project": "proj",
         "version": "1", "target": "linux"}
    b.update(kw)
    return b


def mrow(rid="m1", kind="build", **kw):
    r = {"id": rid, "kind": "manifest", "mkind": kind, "signer": "N", "project": "proj", "version": "1", "target": "linux",
         "head": "b0", "stands_on": "A0", "mcites": [], "desc": "d1", "supersedes": None, "manifest_size": 100,
         "manifest_hash": "h", "evidence_refs": [], "names": ["b0", "A0"]}
    if kind == "approval":
        r.update(project=None, version=None, desc="bl1", evidence_refs=["bl1"])
    r.update(kw)
    return r


def base(kind="build"):
    """One bundle b0 (holders h1 h2 h3), a grant g1 to N counted by h1 and h2, N's binding B0 to O1, O1's acceptance A0 of
    the grant, and the manifest row m1 standing on it, its blob agreeing."""
    b0 = RT.bundle("b0", F, 0, H3, seats=("n1",), charter=CATT)
    g1 = RT.grant("g1", "b0", "N", "room", ("h1", "h2"), duty="infra:attest")
    g1["scopes"] = ["infra:attest"]
    g1["projects"] = ["proj"]
    rows = [{"id": "B0", "kind": "binding", "signer": "N", "node": "N", "owner": "O1", "on": None, "names": []},
            {"id": "A0", "kind": "acceptance", "signer": "O1", "answers": "g1", "sub": "N", "on": "B0", "cites": ["B0"],
             "names": ["B0"]},
            mrow("m1", kind)]
    return {"bundles": [b0], "revokes": [], "grants": [g1], "reader": RT.reader(anchor="b0"), "rows": rows,
            "blobs": {"m1": blobfacts(kind)}, "complete": {}, "conferrers": ["count"], "identity": {}, "misplaced": []}


def M1(wd, rid="m1"):
    return next(r for r in wd["rows"] if r["id"] == rid)


def add(wd, **row):
    wd["rows"].append(row)
    return row


def wdrow(wd, rid, target, signer="N", **kw):
    return add(wd, id=rid, kind="withdraw", signer=signer, withdraws=target, names=[target], **kw)


S = lambda b=True: ("stands", b)  # noqa: E731
RF = lambda t, r="m1": ("refused", r, t)  # noqa: E731
WT = lambda *i: ("waits", sorted(i))  # noqa: E731
KINDS = ("build", "tree", "approval")


def ends_world(**p):
    """The rows of check_manifest_ends.world(**p) as a world: bundles G0 (and G1), the grant to N under it, the end EG
    (counted by h1 and h2 where it counts), B0/B1, A0, the act x1 as the manifest row m1, the receipts."""
    rows, acks = ME.world(**p)
    G0 = RT.bundle("G0", F, 0, H3, seats=("n1",), charter=CATT)
    bs = [G0]
    if p.get("g1"):
        bs.append(RT.bundle("G1", F, 1, H3, prev=("G0",), charter=CATT, seats=("n1",), stmts=[(k, 0) for k in H3]))
    g = RT.grant("g1", "G0", "N", "room", ("h1", "h2"), duty="infra:attest")
    g["scopes"], g["projects"] = ["infra:attest"], ["proj"]
    out = []
    for r in rows:
        if r["kind"] == "bundle": continue
        if r["kind"] == "act":
            out.append(mrow("m1", "build", head=r["head"], names=list(r["names"]), stands_on="A0"))
        elif r["kind"] == "end":
            out.append(dict(r, withdraws="g1", voices=["h1", "h2"]))
        elif r["kind"] == "receipt":
            out.append(dict(r, on="m1", names=["m1" if n == "x1" else n for n in r["names"]]))
        elif r["kind"] == "acceptance":
            out.append(dict(r, answers="g1", sub="N"))
        else:
            out.append(r)
    wd = {"bundles": bs, "revokes": [], "grants": [g], "reader": RT.reader(anchor="G0", acks=acks), "rows": out,
          "blobs": {"m1": blobfacts()}, "complete": {}, "conferrers": ["count"], "identity": {}, "misplaced": []}
    return wd


def cases():
    out = []

    def case(name, kinds, tweak, wanted, **kw):
        for k in kinds:
            wd = base(k)
            tweak(wd)
            out.append((name + (" [%s]" % k if len(kinds) > 1 else ""), wd, kw.get("mid", "m1"), wanted))

    case("stands, blob checked", KINDS, lambda w: None, S(True))
    case("a build or tree row stands without its blob, check not made", ("build", "tree"),
         lambda w: w["blobs"].pop("m1"), S(False))
    case("an approval whose blob is not held waits", ("approval",), lambda w: w["blobs"].pop("m1"), WT(("blob", "m1")))
    case("blob: the length does not match", ("build", "tree"), lambda w: w["blobs"]["m1"].update(len=99),
         RF("build_manifest_descriptor_mismatch"))
    case("blob: the codec's token passes through", KINDS, lambda w: w["blobs"]["m1"].update(codec="file_manifest_unsorted"),
         RF("file_manifest_unsorted"))
    case("blob: held, the host did not read it (an approval waits)", ("approval",),
         lambda w: w["blobs"].update(m1={"read": False}), WT(("blob", "m1")))
    case("blob: held, the host did not read it (a build row stands, check not made)", ("build",),
         lambda w: w["blobs"].update(m1={"read": False}), S(False))
    # 4.1
    case("a withdrawal of the row by its signer", KINDS, lambda w: wdrow(w, "w1", "m1", "N"), RF("build_manifest_withdrawn"))
    case("a withdrawal of the row by another key concludes nothing", KINDS, lambda w: wdrow(w, "w1", "m1", "X"), S(True))
    case("a superseding row by the same signer", KINDS,
         lambda w: add(w, **mrow("s1", w["rows"][-1]["mkind"], supersedes="m1", target="other", desc="ds",
                                 stands_on="A0")), RF("build_manifest_superseded"))
    case("a superseding row by another signer concludes nothing", KINDS,
         lambda w: add(w, **mrow("s1", w["rows"][-1]["mkind"], supersedes="m1", target="other", desc="ds", signer="X",
                                 stands_on="A0")), S(True))
    case("equivocation: another row of the slot differs", ("build", "tree"),
         lambda w: add(w, **mrow("m2", w["rows"][-1]["mkind"], desc="d2")), RF("build_manifest_equivocation"))
    case("equivocation: two rows that each supersede a third and differ", ("build",),
         lambda w: (add(w, **mrow("t1", "build", target="other", desc="dt")), M1(w).update(supersedes="t1"),
                    add(w, **mrow("m2", "build", desc="d2", supersedes="t1"))), RF("build_manifest_equivocation"))
    # section 3 and 4.2
    case("the row names no acceptance", KINDS, lambda w: M1(w).update(stands_on=None), RF("build_row_stands_on_nothing"))
    case("the acceptance named is not held", KINDS, lambda w: M1(w).update(stands_on="A9"), WT(("acceptance", "A9")))
    case("the grant is for another grantee", KINDS, lambda w: w["grants"][0].update(to="M"), RF("grant_other_grantee"))
    case("a scope outside infra:attest, with projects", KINDS, lambda w: w["grants"][0].update(scopes=["bogus:x"]),
         RF("pipeline_grant_out_of_role"))
    case("the scope does not reach the family", ("build",),
         lambda w: w["grants"][0].update(scopes=["infra:attest:provenance:file_manifest"]),
         RF("build_manifest_scope_not_granted"))
    case("a token below the family's stem does not reach it", ("build",),
         lambda w: w["grants"][0].update(scopes=["infra:attest:provenance:build_manifest:x86"]),
         RF("build_manifest_scope_not_granted"))
    case("the parent token reaches both provenance families", ("build", "tree"),
         lambda w: w["grants"][0].update(scopes=["infra:attest:provenance"]), S(True))
    case("the project is not listed", KINDS, lambda w: w["grants"][0].update(projects=["other"]),
         RF("build_manifest_project_not_granted"))
    case("the grant's count is short (one voice of three): a wait", KINDS, lambda w: w["grants"][0].update(signers=("h1",)),
         WT(("grant_count", "g1")))
    case("a voice's key revoked leaves the grant short: a wait", KINDS,
         lambda w: w["revokes"].append(RT.revoke("h2")), WT(("grant_count", "g1")))
    case("the grant names a bundle the reader does not hold: the head is no descendant of it (a refusal from held rows)",
         KINDS, lambda w: w["grants"][0].update(bundles=("bx",), bundle="bx"), RF("build_row_other_head"))
    case("a grant naming bundles that are not an antichain is not counted at this reader: a wait", KINDS,
         lambda w: (w["bundles"].append(RT.bundle("b1", F, 1, H3, prev=("b0",), charter=CATT, seats=("n1",),
                                                  stmts=[(k, 0) for k in H3])),
                    w["grants"][0].update(bundles=("b0", "b1"), bundle="b0")), WT(("grant_resolve", "g1")))

    # 4.3
    def older_head(w):
        w["bundles"].append(RT.bundle("b1", F, 1, H3, prev=("b0",), charter=CATT, seats=("n1",), stmts=[(k, 0) for k in H3]))
        w["grants"][0].update(bundles=("b1",), bundle="b1", signers=("h1", "h2"))
        w["reader"] = RT.reader(anchor="b0", acks=("b1",))
    case("the row's head is older than the bundle the grant names", KINDS, older_head, RF("build_row_other_head"))
    case("the row's head is not held: a wait", KINDS, lambda w: M1(w).update(head="b9"), WT(("head", "b9")))
    # 4.4
    case("the owner declined, the acceptance stands: contested", KINDS,
         lambda w: add(w, id="d1", kind="decline", signer="O1", answers="g1", sub="N", names=["B0"]), RF("grant_contested"))
    case("a decline by another key is no decline", KINDS,
         lambda w: add(w, id="d1", kind="decline", signer="O2", answers="g1", sub="N", names=["B0"]), S(True))
    case("the owner declined and withdrew the acceptance: declined", KINDS,
         lambda w: (add(w, id="d1", kind="decline", signer="O1", answers="g1", sub="N", names=["B0"]),
                    wdrow(w, "w1", "A0", "O1")), RF("grant_declined"))
    case("the owner declined, then withdrew the decline: the acceptance decides", KINDS,
         lambda w: (add(w, id="d1", kind="decline", signer="O1", answers="g1", sub="N", names=["B0"]),
                    wdrow(w, "w1", "d1", "O1")), S(True))
    case("the acceptance's sub is another key", KINDS, lambda w: w["rows"][1].update(sub="M"),
         RF("acceptance_other_grantee"))
    case("the acceptance is signed by the grantee", KINDS, lambda w: w["rows"][1].update(signer="N"),
         RF("acceptance_by_grantee"))
    case("the acceptance is not signed by the owner", KINDS, lambda w: w["rows"][1].update(signer="O2"),
         RF("acceptance_not_by_owner"))
    case("the acceptance is not placed at federation (a caller fact)", KINDS, lambda w: w["misplaced"].append("A0"),
         RF("acceptance_other_scope"))
    case("a withdrawal of the acceptance by the owner", KINDS, lambda w: wdrow(w, "w1", "A0", "O1"),
         RF("acceptance_withdrawn"))
    case("a withdrawal of the acceptance by another key concludes nothing", KINDS, lambda w: wdrow(w, "w1", "A0", "X"),
         S(True))
    case("the cited binding names another key", KINDS, lambda w: w["rows"][0].update(node="M"),
         RF("owner_binding_other_key"))
    case("the acceptance cites no binding", KINDS, lambda w: w["rows"][1].update(cites=[], on=None),
         RF("acceptance_other_binding"))
    case("the cited binding is not held: a wait on it", KINDS, lambda w: w["rows"].pop(0),
         WT(("binding", "A0"), ("past", "B0")))
    case("the cited binding is re-bound in the acceptance's past", KINDS,
         lambda w: (add(w, id="B1", kind="binding", signer="N", node="N", owner="O2", on="B0", names=["B0"]),
                    w["rows"][1].update(names=["B0", "B1"])), RF("acceptance_other_binding"))
    case("two live owners: the key has none", KINDS,
         lambda w: add(w, id="C0", kind="binding", signer="N", node="N", owner="O2", on=None, names=[]),
         RF("grantee_has_no_owner"))
    case("two live owners held and the acceptance cites a binding not held: a wait on it, not grantee_has_no_owner", KINDS,
         lambda w: (add(w, id="C0", kind="binding", signer="N", node="N", owner="O2", on=None, names=[]),
                    w["rows"][1].update(cites=["B9"], on="B9", names=["B9"])), WT(("binding", "A0"), ("past", "B9")))
    case("the acceptance states no sub: it is not the grantee's (acceptance_other_grantee)", KINDS,
         lambda w: w["rows"][1].pop("sub"), RF("acceptance_other_grantee"))
    case("the row stands on a held row that is no acceptance (a binding)", KINDS, lambda w: M1(w).update(stands_on="B0"),
         RF("build_row_stands_on_nothing"))
    case("a cited row that is held and is no manifest row is not judged", ("build",), lambda w: M1(w).update(mcites=["B0"]),
         S(True))
    for part in MF.PARTS:
        case("a bounded %s part waits and never turns into stands" % part, KINDS,
             lambda w, p=part: w["complete"].update({p: False}), WT(("bound:" + part, "m1")))
    def acked_end(w):
        mk = lambda i, p, v: RT.bundle(i, F, v, H3, prev=(p,), charter=CATT, seats=("n1",), stmts=[(k, 0) for k in H3])
        w["bundles"] += [mk("b1", "b0", 1), mk("b2", "b1", 2)]
        w["reader"] = RT.reader(anchor="b0", acks=("b2",))
        add(w, id="EG", kind="end", signer="count", withdraws="g1", head="b0", voices=["h1", "h2"], names=["b0"])
    case("a counted end of the grant from a head the reader's acknowledged line has left behind is void (E1 line): the row stands",
         KINDS, acked_end, S(True))
    case("a person's key has no owner", KINDS, lambda w: w["identity"].update(N=("user",)), RF("grantee_has_no_owner"))
    case("a re-binding held but not in the acceptance's past, no receipt: line 16", KINDS,
         lambda w: add(w, id="B1", kind="binding", signer="N", node="N", owner="O2", on="B0", names=["B0"]),
         RF("acceptance_other_binding"))
    case("... and the owner's clean receipt keeps the row", KINDS,
         lambda w: (add(w, id="B1", kind="binding", signer="N", node="N", owner="O2", on="B0", names=["B0"]),
                    add(w, id="q1", kind="receipt", signer="O1", on="m1", names=["m1"])), S(True))

    # a counted withdrawal of the grant (counted by h1 and h2 at b0)
    def end(w, head="b0", rid="EG"):
        return add(w, id=rid, kind="end", signer="count", withdraws="g1", head=head, voices=["h1", "h2"], names=[head])
    case("a counted withdrawal of the grant, no receipt: grant_withdrawn", KINDS, lambda w: end(w),
         RF("grant_withdrawn"))
    case("... and the count's clean receipt keeps the row", KINDS,
         lambda w: (end(w), add(w, id="q1", kind="receipt", signer="count", on="m1", names=["m1"])), S(True))
    case("a withdrawal short of a majority counts nothing", KINDS, lambda w: add(
        w, id="EG", kind="end", signer="count", withdraws="g1", head="b0", voices=["h1"], names=["b0"]), S(True))
    case("a withdrawal whose head is not held waits", KINDS, lambda w: end(w, head="b9"), WT(("grant_withdrawal", "g1")))

    def replaced_sibling(w):
        def b(i, p, v):
            return RT.bundle(i, F, v, H3, prev=(p,), charter=CATT, seats=("n1",), stmts=[(k, 0) for k in H3])
        w["bundles"] += [b("b1", "b0", 1), b("b2", "b1", 2), b("sx", "b0", 1)]
        w["reader"] = RT.reader(anchor="b0", acks=("b2",))
        M1(w).update(head="b2")
        end(w, head="sx")
    case("a withdrawal counted at a sibling the reader replaced counts nothing here: the row stands", KINDS,
         replaced_sibling, S(True))

    # cites
    def cite(w, withdrawn=False):
        w["bundles"].append(RT.bundle("c0", F, 0, H3, seats=("n1",), charter=CATT))
        g2 = RT.grant("g2", "c0", "P", "room", ("h1", "h2"), duty="infra:attest")
        g2["scopes"], g2["projects"] = ["infra:attest"], ["proj"]
        w["grants"].append(g2)
        add(w, id="B2", kind="binding", signer="P", node="P", owner="O3", on=None, names=[])
        add(w, id="A2", kind="acceptance", signer="O3", answers="g2", sub="P", on="B2", cites=["B2"], names=["B2"])
        add(w, **mrow("c1", "build", signer="P", head="c0", stands_on="A2", target="t2", names=["c0", "A2"]))
        w["blobs"]["c1"] = blobfacts("build", target="t2")
        M1(w).update(mcites=["c1"])
        if withdrawn:
            wdrow(w, "w9", "c1", "P")
    case("a cited row that stands", ("build",), cite, S(True))
    case("a cited row withdrawn: that row, that line", ("build",), lambda w: cite(w, True),
         RF("build_manifest_withdrawn", "c1"))
    case("a cited row not held waits", ("build",), lambda w: M1(w).update(mcites=["c9"]), WT(("cited", "c9")))
    case("a cycle of cites waits", ("build",), lambda w: (cite(w), next(r for r in w["rows"] if r["id"] == "c1").update(
        mcites=["m1"])), WT(("cited", "c1")))
    # CC's answers at row level
    case("CC1: a refusal from held rows is given while the count waits", KINDS,
         lambda w: (wdrow(w, "w1", "m1", "N"), w["grants"][0].update(signers=("h1",))), RF("build_manifest_withdrawn"))
    case("CC5: a withdrawal by a key that is not the signer's (no rule admits it)", KINDS,
         lambda w: wdrow(w, "w1", "m1", "O1"), S(True))
    case("CC10: an approval's equivocation waits until both blobs are held", ("approval",),
         lambda w: add(w, **mrow("m2", "approval", desc="bl2", evidence_refs=["bl2"])), WT(("blob", "m2")))
    case("CC10: an approval's equivocation, both blobs held", ("approval",),
         lambda w: (add(w, **mrow("m2", "approval", desc="bl2", evidence_refs=["bl2"])),
                    w["blobs"].update(m2=blobfacts("approval", digest="bl2"))), RF("build_manifest_equivocation"))
    # the E-rule worlds (check_manifest_ends.world): the conferral-end rules over rows
    E = [("E8: a count's receipt keeps the row under the grant", dict(eg="G0", qg="plain"), S(True)),
         ("E2: a counted end, no receipt", dict(eg="G0"), RF("grant_withdrawn")),
         ("E8 not clean: the receipt names the end", dict(eg="G0", qg="sees_eg"), RF("grant_withdrawn")),
         ("E4: the row names the end", dict(eg="G0", act_names_eg=True, qg="plain"), RF("grant_withdrawn")),
         ("E3 one say: a later head, the receipt concurrent with the end", dict(g1=True, head="G1", eg="G0", qg="plain"),
          RF("grant_withdrawn")),
         ("E1: an end from an older head than one in its own past concludes nothing: the row stands",
          dict(g1=True, eg="G0", eg_sees_g1=True), S(True)),
         ("the binding side: a re-binding, no receipt", dict(b1=True), RF("acceptance_other_binding")),
         ("the binding side: the owner's clean receipt", dict(b1=True, qb="plain"), S(True)),
         ("the binding side: a receipt that names the re-binding is not clean", dict(b1=True, qb="sees_b1"),
          RF("acceptance_other_binding"))]
    for name, p, w_ in E:
        out.append(("ends: " + name, ends_world(**p), "m1", w_))
    # several ends of one standing: any one of them ends the row, and a further one lifts nothing
    def twice(name, p, more, w_):
        wd = ends_world(**p)
        for r in more:
            wd["rows"].append(r)
        out.append(("several ends: " + name, wd, "m1", w_))

    def eg(i, head, voices, names=()):
        return dict(id=i, kind="end", signer=voices[0], head=head, names=[head] + list(names), withdraws="g1", voices=list(voices))

    def rb(i, owner, node="N", on="B0", names=("B0",)):
        return dict(id=i, kind="binding", signer=owner, owner=owner, node=node, on=on, names=list(names))

    GW, AB = RF("grant_withdrawn"), RF("acceptance_other_binding")
    twice("a counted withdrawal, and one holder's own at the same head", dict(eg="G0"), [eg("EA", "G0", ("h1",))], GW)
    twice("a counted withdrawal, and one holder's own that names it", dict(eg="G0"), [eg("EA", "G0", ("h1",), ("EG",))], GW)
    twice("two counted withdrawals at one head", dict(eg="G0"), [eg("EA", "G0", ("h2", "h3"))], GW)
    twice("two counted withdrawals at two heads", dict(g1=True, eg="G0"), [eg("EA", "G1", ("h1", "h2"))], GW)
    twice("one that concludes nothing (E1) beside one that counts", dict(g1=True, eg="G0", eg_sees_g1=True),
          [eg("EA", "G1", ("h1", "h2"))], GW)
    twice("two that conclude nothing (E1): the row stands", dict(g1=True, eg="G0", eg_sees_g1=True),
          [eg("EA", "G0", ("h2", "h3"), ("G1",))], S(True))
    twice("two counted withdrawals, a receipt clean of both keeps the row", dict(eg="G0", qg="plain"),
          [eg("EA", "G0", ("h2", "h3"))], S(True))
    twice("a receipt clean of one withdrawal and not of the other", dict(eg="G0", qg="sees_eg"),
          [eg("EA", "G0", ("h2", "h3"))], GW)
    b1 = next(r for r in ends_world(b1=True)["rows"] if r["id"] == "B1")
    twice("two re-bindings to one owner", dict(b1=True), [rb("B2", b1["owner"], b1.get("node"))], AB)
    twice("two re-bindings to two owners", dict(b1=True), [rb("B2", "O3", b1.get("node"))], AB)
    return out


PLANTS = ("ends_flat", "identity_unread", "grant_end_unread", "withdrawal_of_all_stands", "count_unread",
          "end_counts_unread", "owner_unread", "descent_unread", "declines_unread", "acceptance_withdrawal_unread",
          "rebound_unread", "chain_unfiltered", "two_owners_before_wait", "several_ends_unread")


def run_all(plant=None):
    """The problems of every case; with a plant, the problems the plant causes."""
    MUT.clear()
    if plant:
        MUT.add(plant)
    if plant == "several_ends_unread":
        CT.PLANT.add(plant)
    try:
        bad = []
        for name, wd, mid, wanted in cases():
            try:
                got = shape(compose(wd, mid))
            except Exception as e:                     # noqa: BLE001
                got = ("error", repr(e))
            if got != wanted:
                bad.append("%s: want %s got %s" % (name, wanted, got))
        return bad
    finally:
        MUT.clear()
        CT.PLANT.discard("several_ends_unread")


def permuted(wd, k):
    p = copy.deepcopy(wd)
    for key in ("rows", "bundles"):
        xs = p[key]
        if k == 0:
            xs.reverse()
        else:
            r = k % max(len(xs), 1)
            p[key] = xs[r:] + xs[:r]
    return p


def order_problems():
    bad = []
    for name, wd, mid, wanted in cases():
        base_ans = want(compose(wd, mid))
        for k in range(4):
            if want(compose(permuted(wd, k), mid)) != base_ans:
                bad.append("%s: another order of the rows gives another answer" % name)
                break
    return bad


# ---------------------------------------------------------------- the fixture
def _genc(g):
    return {"id": g["id"], "bundles": list(g["bundles"]), "to": g["to"], "scope": g["scope"], "signers": list(g["signers"]),
            "duty": g["duty"], "names": list(g.get("names", ())), "scopes": list(g.get("scopes", [g["duty"]])),
            "projects": g.get("projects")}


def encode(wd):
    return {"bundles": [CR.benc(b) for b in wd["bundles"]],
            "revokes": [{"key": r["key"], "by": r["by"], "bound": r["bound"]} for r in wd["revokes"]],
            "grants": [_genc(g) for g in wd["grants"]], "reader": CR.renc(wd["reader"]), "rows": wd["rows"],
            "blobs": wd["blobs"], "complete": wd["complete"], "conferrers": wd["conferrers"],
            "identity": {k: list(v) for k, v in wd["identity"].items()}, "misplaced": wd["misplaced"]}


def fixture():
    out = []
    for name, wd, mid, wanted in cases():
        out.append({"name": name, "mid": mid, "world": encode(wd), "want": want(compose(wd, mid))})
    return {"about": "does a manifest row stand, from rows (models/causal_kernel/check_manifest_rows.py); replayed through "
                     "manifest::stands_held by tests/manifest_rows.rs", "cases": out}


def main():
    bad = run_all() + order_problems()
    caught = 0
    for p in PLANTS:
        h = run_all(p)
        caught += bool(h)
        print("  plant %-26s %s" % (p, "caught by %d, first: %s" % (len(h), h[0][:110]) if h else "NOT CAUGHT"))
        if not h:
            bad.append("plant %s not caught" % p)
    for b in bad[:40]:
        print(b)
    n = len(cases())
    print("RESULT: %s: %d row-level cases, each in four other orders of its rows, %d of %d planted breaks caught"
          % ("ok" if not bad else "%d problems" % len(bad), n, caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
