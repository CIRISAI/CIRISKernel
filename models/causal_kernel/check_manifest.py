#!/usr/bin/env python3
"""
check_manifest.py: manifest.py, does this manifest row stand (rules page MANIFEST_STANDING.md).

Four checks:
  1. the named case table (CASES), for the three kinds where the line applies, and CC's ten answers (CC_CASES);
  2. a sweep of small worlds against an ORACLE written separately (a table of lines by rank and a table of waits, not
     the model's walk): (a) the answer does not depend on the order rows are presented; (b) a wait is never reported as
     stands or refused where a needed part is absent or incomplete; (c) a refusal decided from held rows is given even
     where other parts wait; (d) the refusal named is the first in the page's order; (e) a build or tree row with its blob
     not held can stand with blob_checked false, an approval cannot; and a sweep of builds that compose;
  3. a FINDING (not an assertion): for each world, add one more row or fact and list the (token, added fact) pairs where a
     refusal lifts to Stands or Waits;
  4. the planted breaks of manifest.py, each of which must change a named case or a sweep world.
`fixture()` is the case table for the crate.
"""
import copy
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import manifest as MF  # noqa: E402
import check_conferral_two as CT  # noqa: E402

KINDS = ("build", "tree", "approval")
MISMATCH = "build_manifest_descriptor_mismatch"
FORMAT = {"build": "build_manifest_wrong_format", "tree": "file_manifest_wrong_format",
          "approval": "file_manifest_wrong_format"}
OWN_SCOPE = {"build": "infra:attest:provenance:build_manifest", "tree": "infra:attest:provenance:file_manifest",
             "approval": "infra:attest:agent_files:build"}
OTHER_SCOPE = {"build": "infra:attest:provenance:file_manifest", "tree": "infra:attest:provenance:build_manifest",
               "approval": "infra:attest:provenance"}


# ---------------------------------------------------------------- the worlds
def blob(kind, **kw):
    """The raw facts of a blob that agrees with its row: the length and digest the row states, no codec token, the
    row's project, version and target (an approval's project and version are the blob's); `digest` names the cited blob."""
    b = {"read": True, "len": 100, "digest": "bl1" if kind == "approval" else "h", "codec": None, "project": "proj",
         "version": "1", "target": "linux"}
    b.update(kw)
    return b


def mrow(kind, rid="m1", **kw):
    r = {"id": rid, "kind": kind, "signer": "pipe", "project": "proj", "version": "1", "target": "linux",
         "head": "h1", "stands_on": "a1", "cites": [], "desc": "d1", "supersedes": None, "blob": blob(kind),
         "manifest_size": 100, "manifest_hash": "h"}
    if kind == "approval":
        r.update(project=None, version=None, desc="bl1", evidence_refs=["bl1"])
    r.update(kw)
    return r


def base(kind="build"):
    return {"rows": [mrow(kind)], "other": [], "complete": {}, "withdraws": {},
            "grants": {"g1": {"sub": "pipe", "scope": ["infra:attest"], "projects": ["proj"], "bundles": ["b1"],
                              "count": "met", "withdrawn": False}},
            "acceptances": {"a1": {"answers": "g1", "shape": "ok", "owner_of": "ok", "withdrawn": False,
                                   "rebound": False}},
            "declines": {}, "descent": {("h1", "b1"): "yes"}}


def M(W, rid="m1"):
    return next(r for r in W["rows"] if r["id"] == rid)


def G(W):
    return W["grants"]["g1"]


def A(W):
    return W["acceptances"]["a1"]


def peer(W, rid="m2", **kw):
    m = M(W)
    r = copy.deepcopy(m)
    r.update(id=rid, desc="d2" if m["kind"] != "approval" else "bl2")
    if m["kind"] == "approval":
        r["evidence_refs"] = ["bl2"]
    r.update(kw)
    W["rows"].append(r)
    return r


def agree(r):
    """The blob of a row states what the row states (a row built with another target, project or version has a blob of
    that target, project and version), unless the world makes it differ."""
    b = r.get("blob")
    if b:
        b["target"] = r["target"]
        if r["kind"] != "approval":
            b["project"], b["version"] = r["project"], r["version"]
    return r


def ref(W, rid, kind, **kw):
    r = mrow(kind, rid)
    r.update(kw)
    agree(r)
    W["rows"].append(r)
    return r


def cc(*items):
    return sorted(items)


# ---------------------------------------------------------------- the case table
# (name, kinds, tweak(W), want)   want: ("stands", blob_checked) | ("refused", row, token) | ("waits", [(part, id)])
S = lambda b=True: ("stands", b)  # noqa: E731
RF = lambda tok, row="m1": ("refused", row, tok)  # noqa: E731
WT = lambda *items: ("waits", sorted(items))  # noqa: E731


def _set(f):
    return f


def t_blob_gone(W):
    M(W)["blob"] = None


def t_scope_parent_prov(W):
    G(W)["scope"] = ["infra:attest:provenance"]


def t_withdrawn(W):
    W["withdraws"] = {"m1": ["stands"]}


def t_decline(W):
    W["declines"] = {"g1": [{"by_owner": True, "stands": True}]}


def t_eq_peer(W):
    peer(W)


def t_super_by(signer):
    def f(W):
        ref(W, "s1", M(W)["kind"], signer=signer, supersedes="m1", target="other", desc="ds")
    return f


def t_count(c):
    def f(W):
        G(W)["count"] = c
    return f


def t_head(res):
    def f(W):
        W["descent"] = {("h1", "b1"): res}
    return f


def t_part(p):
    def f(W):
        W["complete"] = {p: False}
    return f


CASES = [
    # stands, and what stands means for the descriptor check
    ("stands: every line holds, blob checked", KINDS, lambda W: None, S(True)),
    ("a build or tree row stands without its blob, check not made", ("build", "tree"), t_blob_gone, S(False)),
    ("an approval whose blob is not held waits on it", ("approval",), t_blob_gone, WT(("blob", "m1"))),
    ("the parent token infra:attest:provenance reaches both provenance families", ("build", "tree"),
     t_scope_parent_prov, S(True)),
    ("the parent token infra:attest:provenance does not reach agent_files:build", ("approval",),
     t_scope_parent_prov, RF("build_manifest_scope_not_granted")),
    ("a grant of several tokens: one covers the family", KINDS,
     lambda W: G(W).update(scope=[OTHER_SCOPE[M(W)["kind"]], OWN_SCOPE[M(W)["kind"]]]), S(True)),
    ("the exact family token covers its family", KINDS, lambda W: G(W).update(scope=[OWN_SCOPE[M(W)["kind"]]]), S(True)),
    ("a child token does not cover its parent's family", KINDS,
     lambda W: G(W).update(scope=[OWN_SCOPE[M(W)["kind"]] + ":sub"]), RF("build_manifest_scope_not_granted")),
    ("descent from any one named bundle is enough", KINDS,
     lambda W: (G(W).update(bundles=["b0", "b1"]), W["descent"].update({("h1", "b0"): "no"})), S(True)),
    ("descent: one bundle no, another not held, waits", KINDS,
     lambda W: (G(W).update(bundles=["b0", "b1"]), W["descent"].update({("h1", "b0"): "no", ("h1", "b1"): "head_not_held"})),
     WT(("head", "h1"))),
    ("a held row stands where its grant's end does not end it (a clean receipt, E8: the fact is not set)", KINDS,
     lambda W: G(W).update(withdrawn=False), S(True)),
    ("a held row stands where its binding's re-binding does not end it (a clean receipt: the fact is not set)", KINDS,
     lambda W: A(W).update(rebound=False), S(True)),
    ("wait: a row the receipt-aware ends cannot be told without", KINDS, lambda W: W.update(waits_on={"m1": ["q9"]}),
     WT(("past", "q9"))),
    ("a superseding row by another signer concludes nothing", KINDS, t_super_by("other"), S(True)),
    ("a withdrawal that does not stand under CC 2.4 concludes nothing", KINDS,
     lambda W: W.update(withdraws={"m1": ["no"]}), S(True)),
    ("a decline by any other key is no decline", KINDS,
     lambda W: W.update(declines={"g1": [{"by_owner": False, "stands": True}]}), S(True)),
    ("a decline that no longer stands is no decline", KINDS,
     lambda W: W.update(declines={"g1": [{"by_owner": True, "stands": False}]}), S(True)),
    ("a peer of the slot with the same descriptor is no equivocation", KINDS,
     lambda W: peer(W, desc=M(W)["desc"]), S(True)),
    ("a peer of another version is not in the slot", ("build", "tree"), lambda W: peer(W, version="2"), S(True)),
    ("a peer of another target is not in the slot", KINDS, lambda W: peer(W, target="mac"), S(True)),
    ("a peer of another signer is not in the slot", KINDS, lambda W: peer(W, signer="other"), S(True)),
    ("a withdrawn peer is no equivocation", KINDS,
     lambda W: (peer(W), W.update(withdraws={"m2": ["stands"]})), S(True)),
    ("m supersedes its peer: no equivocation, m stands", KINDS, lambda W: (peer(W), M(W).update(supersedes="m2")),
     S(True)),
    ("a peer that supersedes m: m is superseded, not an equivocation", KINDS, lambda W: peer(W, supersedes="m1"),
     RF("build_manifest_superseded")),
    ("a chain: m supersedes x supersedes y, m stands", KINDS,
     lambda W: (ref(W, "y1", M(W)["kind"], desc="dy", signer="pipe", target="other"),
                ref(W, "x1", M(W)["kind"], desc="dx", signer="pipe", target="other", supersedes="y1"),
                M(W).update(supersedes="x1")), S(True)),
    # section 4.1
    ("build_manifest_withdrawn: a standing withdrawal of the row", KINDS, t_withdrawn, RF("build_manifest_withdrawn")),
    ("build_manifest_withdrawn: a withdrawal that waits gives a wait", KINDS,
     lambda W: W.update(withdraws={"m1": ["waits"]}), WT(("withdrawal", "m1"))),
    ("build_manifest_withdrawn: a standing one beats one that waits", KINDS,
     lambda W: W.update(withdraws={"m1": ["waits", "stands"]}), RF("build_manifest_withdrawn")),
    ("build_manifest_superseded: the same signer, another slot", KINDS, t_super_by("pipe"),
     RF("build_manifest_superseded")),
    ("build_manifest_superseded: the same signer, the same slot", KINDS,
     lambda W: ref(W, "s1", M(W)["kind"], supersedes="m1", desc="ds"), RF("build_manifest_superseded")),
    ("build_manifest_equivocation: two rows of a slot that differ", KINDS, t_eq_peer,
     RF("build_manifest_equivocation")),
    ("build_manifest_equivocation: two rows that each supersede a third and differ", KINDS,
     lambda W: (ref(W, "t1", M(W)["kind"], target="other", desc="dt"), M(W).update(supersedes="t1"),
                peer(W, supersedes="t1")), RF("build_manifest_equivocation")),
    ("build_manifest_equivocation: a peer that waits on its blob waits (approval)", ("approval",),
     lambda W: peer(W, blob=None), WT(("blob", "m2"))),
    ("build_manifest_equivocation: an approval peer of another blob project is no peer", ("approval",),
     lambda W: peer(W, blob=blob("approval", project="elsewhere")), S(True)),
    # section 3
    ("build_row_stands_on_nothing: no stands_on", KINDS, lambda W: M(W).update(stands_on=None),
     RF("build_row_stands_on_nothing")),
    ("build_row_stands_on_nothing: stands_on names a held row that is no acceptance", KINDS,
     lambda W: M(W).update(stands_on="x1") or W["other"].append("x1"), RF("build_row_stands_on_nothing")),
    ("build_row_stands_on_nothing: stands_on names a manifest row", KINDS,
     lambda W: M(W).update(stands_on="m1"), RF("build_row_stands_on_nothing")),
    ("wait: stands_on not held", KINDS, lambda W: M(W).update(stands_on="a9"), WT(("acceptance", "a9"))),
    ("wait: the grant the acceptance names is not held", KINDS, lambda W: W["grants"].clear(), WT(("grant", "g1"))),
    ("another grant of the signer is not tried", KINDS,
     lambda W: (G(W).update(sub="other"), W["grants"].update(
         {"g2": {"sub": "pipe", "scope": ["infra:attest"], "projects": ["proj"], "bundles": ["b1"], "count": "met",
                 "withdrawn": False}}),
         W["acceptances"].update({"a2": {"answers": "g2", "shape": "ok", "owner_of": "ok", "withdrawn": False,
                                         "rebound": False}})), RF("grant_other_grantee")),
    # 4.2
    ("grant_other_grantee", KINDS, lambda W: G(W).update(sub="other"), RF("grant_other_grantee")),
    ("pipeline_grant_out_of_role: a token outside infra:attest, with projects", KINDS,
     lambda W: G(W).update(scope=["infra:attest", "chat:moderate"]), RF("pipeline_grant_out_of_role")),
    ("pipeline_grant_out_of_role: not read where the grant has no projects", KINDS,
     lambda W: G(W).update(scope=["chat:moderate"], projects=None), RF("build_manifest_scope_not_granted")),
    ("infra:attest:provenance is in role", KINDS, lambda W: G(W).update(scope=["infra:attest:provenance", "infra:attest"]),
     S(True)),
    ("build_manifest_scope_not_granted", KINDS, lambda W: G(W).update(scope=[OTHER_SCOPE[M(W)["kind"]]]),
     RF("build_manifest_scope_not_granted")),
    ("build_manifest_project_not_granted: the project is not listed", KINDS, lambda W: G(W).update(projects=["other"]),
     RF("build_manifest_project_not_granted")),
    ("build_manifest_project_not_granted: no projects confers none", KINDS, lambda W: G(W).update(projects=None),
     RF("build_manifest_project_not_granted")),
    ("grant_withdrawn: no clean receipt", KINDS, lambda W: G(W).update(withdrawn=True), RF("grant_withdrawn")),
    ("grant_withdrawn: receipts bounded, waits", KINDS,
     lambda W: (G(W).update(withdrawn=True), W.update(complete={"receipts": False})), WT(("bound:receipts", "m1"))),
    ("wait: a withdrawal of the grant waits (its head not held or not counted)", KINDS,
     lambda W: G(W).update(withdrawal_waits=True), WT(("grant_withdrawal", "g1"))),
    ("a withdrawal that waits gives way to a refusal from held rows", KINDS,
     lambda W: (G(W).update(withdrawal_waits=True), t_decline(W)), RF("grant_contested")),
    ("a counted withdrawal is named though another waits", KINDS,
     lambda W: G(W).update(withdrawn=True, withdrawal_waits=True), RF("grant_withdrawn")),
    ("wait: count short", KINDS, t_count("short"), WT(("grant_count", "g1"))),
    ("wait: no voice yet", KINDS, t_count("no_voice"), WT(("grant_count", "g1"))),
    ("wait: voices not in force at this reader", KINDS, t_count("voices_not_in_force"), WT(("grant_resolve", "g1"))),
    ("wait: the grant names a bundle the reader does not hold", KINDS, t_count("bundle_not_held"),
     WT(("grant_resolve", "g1"))),
    ("wait: scope not in force at this reader", KINDS, t_count("scope_not_in_force"), WT(("grant_resolve", "g1"))),
    # 4.3
    ("build_row_other_head: the head descends from no bundle the grant names", KINDS, t_head("no"),
     RF("build_row_other_head")),
    ("wait: the head is not held", KINDS, t_head("head_not_held"), WT(("head", "h1"))),
    ("wait: the head's count is not met", KINDS, t_head("count_not_met"), WT(("head", "h1"))),
    # 4.4
    ("grant_contested: acceptance and owner decline both stand", KINDS, t_decline, RF("grant_contested")),
    ("grant_declined: the owner's decline stands, the acceptance is withdrawn", KINDS,
     lambda W: (t_decline(W), A(W).update(withdrawn=True)), RF("grant_declined")),
    ("grant_declined: the acceptance is not the owner's", KINDS,
     lambda W: (t_decline(W), A(W).update(owner_of="acceptance_not_by_owner")), RF("grant_declined")),
    ("acceptance_other_grantee", KINDS, lambda W: A(W).update(shape="acceptance_other_grantee"),
     RF("acceptance_other_grantee")),
    ("acceptance_by_grantee", KINDS, lambda W: A(W).update(owner_of="acceptance_by_grantee"),
     RF("acceptance_by_grantee")),
    ("acceptance_not_by_owner", KINDS, lambda W: A(W).update(owner_of="acceptance_not_by_owner"),
     RF("acceptance_not_by_owner")),
    ("line 14 is named in the table's order: other_grantee, by_grantee, other_scope, withdrawn", KINDS,
     lambda W: A(W).update(shape="acceptance_other_scope", owner_of="acceptance_by_grantee", withdrawn=True),
     RF("acceptance_by_grantee")),
    ("line 14 is named in the table's order: other_grantee before by_grantee", KINDS,
     lambda W: A(W).update(shape="acceptance_other_grantee", owner_of="acceptance_by_grantee"),
     RF("acceptance_other_grantee")),
    ("line 14 is named in the table's order: other_scope before withdrawn", KINDS,
     lambda W: A(W).update(shape="acceptance_other_scope", withdrawn=True), RF("acceptance_other_scope")),
    ("wait: a withdrawal of the acceptance that cannot yet be told", KINDS,
     lambda W: A(W).update(withdrawal_waits=True), WT(("withdrawal", "a1"))),
    ("wait: a withdrawal of the owner's decline that cannot yet be told (neither stands nor is gone)", KINDS,
     lambda W: W.update(declines={"g1": [{"by_owner": True, "stands": False, "waits": True}]}),
     WT(("withdrawal", "g1"))),
    ("acceptance_other_scope", KINDS, lambda W: A(W).update(shape="acceptance_other_scope"),
     RF("acceptance_other_scope")),
    ("acceptance_withdrawn", KINDS, lambda W: A(W).update(withdrawn=True), RF("acceptance_withdrawn")),
    ("acceptance_other_binding", KINDS, lambda W: A(W).update(owner_of="acceptance_other_binding"),
     RF("acceptance_other_binding")),
    ("owner_binding_other_key", KINDS, lambda W: A(W).update(owner_of="owner_binding_other_key"),
     RF("owner_binding_other_key")),
    ("grantee_has_no_owner", KINDS, lambda W: A(W).update(owner_of="grantee_has_no_owner"),
     RF("grantee_has_no_owner")),
    ("wait: the cited binding is not held", KINDS, lambda W: A(W).update(owner_of="binding_not_held"),
     WT(("binding", "a1"))),
    ("a re-binding of the acceptance's binding, with no receipt", KINDS, lambda W: A(W).update(rebound=True),
     RF("acceptance_other_binding")),
    ("a re-binding, receipts bounded, waits", KINDS,
     lambda W: (A(W).update(rebound=True), W.update(complete={"receipts": False})), WT(("bound:receipts", "m1"))),
    # 4.5
    ("compose: a cited row that stands", KINDS, lambda W: (ref(W, "c1", "build", target="t2"),
                                                          M(W).update(cites=["c1"])), S(True)),
    ("compose: a cited row withdrawn names that row and that line", KINDS,
     lambda W: (ref(W, "c1", "build", target="t2"), W.update(withdraws={"c1": ["stands"]}), M(W).update(cites=["c1"])),
     RF("build_manifest_withdrawn", "c1")),
    ("compose: a cited row not held waits", KINDS, lambda W: M(W).update(cites=["c9"]), WT(("cited", "c9"))),
    ("compose: a cited row that is not a manifest row is not judged", KINDS,
     lambda W: (W["other"].append("x1"), M(W).update(cites=["x1"])), S(True)),
    ("compose: a cited row that waits makes m wait", KINDS,
     lambda W: (ref(W, "c1", "build", target="t2", head="h9"), M(W).update(cites=["c1"])), WT(("cited", "c1"))),
    ("compose: m's own refusal comes before a cited row's", KINDS,
     lambda W: (ref(W, "c1", "build", target="t2"), W.update(withdraws={"c1": ["stands"], "m1": ["stands"]}),
                M(W).update(cites=["c1"])), RF("build_manifest_withdrawn")),
    ("compose: a cited row refused beats a wait of m", KINDS,
     lambda W: (ref(W, "c1", "build", target="t2"), W.update(withdraws={"c1": ["stands"]}), M(W).update(cites=["c1"]),
                G(W).update(count="short")), RF("build_manifest_withdrawn", "c1")),
    ("compose: two cited refused, the first by id", KINDS,
     lambda W: (ref(W, "c2", "build", target="t3"), ref(W, "c1", "build", target="t2"),
                W.update(withdraws={"c1": ["stands"], "c2": ["stands"]}), M(W).update(cites=["c2", "c1"])),
     RF("build_manifest_withdrawn", "c1")),
    ("compose: a cycle of cites waits", KINDS,
     lambda W: (ref(W, "c1", "build", target="t2", cites=["m1"]), M(W).update(cites=["c1"])), WT(("cited", "c1"))),
    ("compose: a cited build without its blob stands, the check reads as not made", ("build",),
     lambda W: (ref(W, "c1", "build", target="t2", blob=None), M(W).update(cites=["c1"])), S(False)),
    ("compose: a cited approval without its blob makes m wait", ("build",),
     lambda W: (ref(W, "c1", "approval", target="t2", blob=None, project=None, desc="blc"),
                M(W).update(cites=["c1"])), WT(("cited", "c1"))),
    # section 2
] + [("bounded: the %s part waits, never stands" % p, KINDS, t_part(p), WT(("bound:" + p, "m1")))
     for p in MF.PARTS] + [
    ("bounded: a refusal from held rows is given though a part is bounded", KINDS,
     lambda W: (t_withdrawn(W), W.update(complete={"slot": False})), RF("build_manifest_withdrawn")),
    ("bounded: a bound beside a count short lists both waits", KINDS,
     lambda W: (t_count("short")(W), W.update(complete={"answers": False})),
     WT(("grant_count", "g1"), ("bound:answers", "m1"))),
    # section 5
    ("refuse and wait: a refusal from held rows is given while the count waits", KINDS,
     lambda W: (t_withdrawn(W), t_count("short")(W)), RF("build_manifest_withdrawn")),
    ("refuse and wait: a grant line refuses while the count waits", KINDS,
     lambda W: (G(W).update(sub="other", count="short")), RF("grant_other_grantee")),
    ("refuse and wait: the owner's decline refuses while the head waits", KINDS,
     lambda W: (t_decline(W), t_head("head_not_held")(W)), RF("grant_contested")),
    ("refuse and wait: the order is the page's (superseded before the grant)", KINDS,
     lambda W: (t_super_by("pipe")(W), G(W).update(sub="other")), RF("build_manifest_superseded")),
    ("refuse and wait: withdrawn before superseded before equivocation", KINDS,
     lambda W: (t_withdrawn(W), t_super_by("pipe")(W), peer(W)), RF("build_manifest_withdrawn")),
    ("refuse and wait: scope before project", KINDS,
     lambda W: G(W).update(scope=[OTHER_SCOPE[M(W)["kind"]]], projects=["other"]), RF("build_manifest_scope_not_granted")),
    ("refuse and wait: head before the owner's answer", KINDS, lambda W: (t_head("no")(W), t_decline(W)),
     RF("build_row_other_head")),
    ("refuse and wait: the blob's mismatch before the row's own lines", KINDS,
     lambda W: (M(W)["blob"].update(digest="x"), t_withdrawn(W)), RF(MISMATCH)),
    # section 6
    ("blob: the length or digest does not match", KINDS, lambda W: M(W)["blob"].update(digest="x"), RF(MISMATCH)),
    ("blob: the length does not match (a build or tree row; an approval's row carries no length)", ("build", "tree"),
     lambda W: M(W)["blob"].update(len=99), RF(MISMATCH)),
    ("blob: an approval is no judge of a length: the row states none", ("approval",),
     lambda W: M(W)["blob"].update(len=99), S(True)),
    ("blob: the size is compared before the hash (both wrong, one token, the codec not read)", ("build", "tree"),
     lambda W: M(W)["blob"].update(len=99, digest="x", codec="build_manifest_malformed"), RF(MISMATCH)),
    ("blob: the project does not match the row's", ("build", "tree"), lambda W: M(W)["blob"].update(project="elsewhere"),
     RF(MISMATCH)),
    ("blob: the version does not match the row's", ("build", "tree"), lambda W: M(W)["blob"].update(version="9"),
     RF(MISMATCH)),
    ("blob: an approval's digest is not among the row's evidence_refs", ("approval",),
     lambda W: M(W)["blob"].update(digest="zz"), RF(MISMATCH)),
    ("blob: an approval's target is not the blob's", ("approval",), lambda W: M(W)["blob"].update(target="mac"),
     RF(MISMATCH)),
    ("blob: the codec's token is named after the digest and before the fields", KINDS,
     lambda W: M(W)["blob"].update(codec="file_manifest_unsorted", target="elsewhere"), RF("file_manifest_unsorted")),
    ("blob: project, version or target does not match", KINDS, lambda W: M(W)["blob"].update(target="elsewhere"),
     RF(MISMATCH)),
    ("blob: it fails its own format, the codec's token passes through", ("build",),
     lambda W: M(W)["blob"].update(codec="build_manifest_missing_member"), RF("build_manifest_missing_member")),
    ("blob: a tree's format token passes through", ("tree", "approval"),
     lambda W: M(W)["blob"].update(codec="file_manifest_unsorted"), RF("file_manifest_unsorted")),
    ("blob: the digest mismatch is named before the format", KINDS,
     lambda W: M(W)["blob"].update(digest="x", codec="build_manifest_malformed"), RF(MISMATCH)),
    ("blob: an approval's grant project is the blob's", ("approval",),
     lambda W: M(W)["blob"].update(project="elsewhere"), RF("build_manifest_project_not_granted")),
    ("blob: an approval not held still has its grant lines read", ("approval",),
     lambda W: (t_blob_gone(W), G(W).update(sub="other")), RF("grant_other_grantee")),
    ("blob: a build row's blob not held, a refusal from rows is given", ("build", "tree"),
     lambda W: (t_blob_gone(W), t_withdrawn(W)), RF("build_manifest_withdrawn")),
]

# CC's ten answers (2026-12-21), as named cases: (name, kinds, tweak, want)
CC_CASES = [
    ("CC1: a refusal from held rows is given while another part waits", KINDS,
     lambda W: (t_withdrawn(W), t_count("short")(W), t_head("head_not_held")(W)), RF("build_manifest_withdrawn")),
    ("CC1: with no refusal, every wait is listed", KINDS,
     lambda W: (t_count("short")(W), t_head("head_not_held")(W), A(W).update(owner_of="binding_not_held")),
     WT(("grant_count", "g1"), ("head", "h1"), ("binding", "a1"))),
    ("CC2: a build row stands without its blob, check not made", ("build",), t_blob_gone, S(False)),
    ("CC2: a tree row stands without its blob, check not made", ("tree",), t_blob_gone, S(False)),
    ("CC2: only an approval waits on its blob", ("approval",), t_blob_gone, WT(("blob", "m1"))),
    ("CC3: two rows that each supersede a third and differ are equivocation", KINDS,
     lambda W: (ref(W, "t1", M(W)["kind"], target="other", desc="dt"), M(W).update(supersedes="t1"),
                peer(W, supersedes="t1")), RF("build_manifest_equivocation")),
    ("CC4: superseded needs the same signer", KINDS, t_super_by("other"), S(True)),
    ("CC4: superseded does not need the same slot", KINDS, t_super_by("pipe"), RF("build_manifest_superseded")),
    ("CC5: a withdrawal that stands under rule 5 counts", KINDS, t_withdrawn, RF("build_manifest_withdrawn")),
    ("CC5: a withdrawal that stands under no rule does not", KINDS, lambda W: W.update(withdraws={"m1": ["no"]}), S(True)),
    ("CC6: the directional rule: the parent covers the child family", ("build", "tree"), t_scope_parent_prov, S(True)),
    ("CC6: the directional rule: the child never covers the parent", KINDS,
     lambda W: G(W).update(scope=[OWN_SCOPE[M(W)["kind"]] + ":x"]), RF("build_manifest_scope_not_granted")),
    ("CC6: infra:attest:provenance is in role for both provenance families", ("build", "tree"),
     lambda W: G(W).update(scope=["infra:attest:provenance"]), S(True)),
    ("CC7: a grant that does not resolve at the reader's heads waits (voices)", KINDS, t_count("voices_not_in_force"),
     WT(("grant_resolve", "g1"))),
    ("CC7: a grant that does not resolve at the reader's heads waits (scope)", KINDS, t_count("scope_not_in_force"),
     WT(("grant_resolve", "g1"))),
    ("CC8: a cycle of cites is never a standing; it waits", KINDS,
     lambda W: (ref(W, "c1", "build", target="t2", cites=["m1"]), M(W).update(cites=["c1"])), WT(("cited", "c1"))),
    ("CC9: lapse is outside: a row stands with nothing read of time", KINDS, lambda W: None, S(True)),
    ("CC11: a later withdrawal of the superseding row does not restore m", KINDS,
     lambda W: (t_super_by("pipe")(W), W.update(withdraws={"s1": ["stands"]})), RF("build_manifest_superseded")),
    ("CC12: a token below a family's stem is in role and does not reach the family", KINDS,
     lambda W: G(W).update(scope=[OWN_SCOPE[M(W)["kind"]] + ":x86"]), RF("build_manifest_scope_not_granted")),
    ("CC13: a grant naming a bundle the reader does not hold is not counted: wait", KINDS, t_count("bundle_not_held"),
     WT(("grant_resolve", "g1"))),
    ("CC14: the acceptance answers another grant of the signer: that grant is judged", KINDS,
     lambda W: (G(W).update(sub="other"), W["grants"].update(
         {"g2": {"sub": "pipe", "scope": ["infra:attest"], "projects": ["proj"], "bundles": ["b1"], "count": "met",
                 "withdrawn": False}}), A(W).update(answers="g2")), S(True)),
    ("CC10: equivocation applies to a tree manifest", ("tree",), t_eq_peer, RF("build_manifest_equivocation")),
    ("CC10: equivocation applies to an approval, both blobs held", ("approval",), t_eq_peer,
     RF("build_manifest_equivocation")),
    ("CC10: an approval's equivocation waits until both blobs are held", ("approval",),
     lambda W: peer(W, blob=None), WT(("blob", "m2"))),
    ("CC10: an approval's slot is the blob's project: another project is no peer", ("approval",),
     lambda W: peer(W, blob=blob("approval", project="elsewhere")), S(True)),
]


def _eq3(W):
    peer(W, "m3")
    peer(W, "m2")


def _sup2(W):
    ref(W, "s2", M(W)["kind"], supersedes="m1", target="o2", desc="x2")
    ref(W, "s1", M(W)["kind"], supersedes="m1", target="o1", desc="x1")


# (name, kinds, tweak, expected fields of the answer)
OUT_CASES = [
    ("signer_granted yes on a stand", KINDS, lambda W: None, {"signer_granted": "yes", "grant": "g1", "acceptance": "a1"}),
    ("signer_granted yes though the row is withdrawn", KINDS, t_withdrawn,
     {"answer": "refused", "signer_granted": "yes", "grant": "g1", "acceptance": "a1"}),
    ("signer_granted yes though the row is superseded", KINDS, t_super_by("pipe"), {"signer_granted": "yes"}),
    ("signer_granted yes though the row is an equivocation", KINDS, t_eq_peer, {"signer_granted": "yes"}),
    ("signer_granted yes though the blob mismatches", KINDS, lambda W: M(W)["blob"].update(digest="x"),
     {"signer_granted": "yes"}),
    ("signer_granted yes though a build row's blob is not held", ("build", "tree"), t_blob_gone,
     {"signer_granted": "yes"}),
    ("signer_granted waits where an approval's blob (its project) is not held", ("approval",), t_blob_gone,
     {"signer_granted": "waits"}),
    ("signer_granted no where an approval's grant refuses before the project", ("approval",),
     lambda W: (t_blob_gone(W), G(W).update(sub="other")), {"signer_granted": "no"}),
    ("signer_granted yes though a cited row is missing", KINDS, lambda W: M(W).update(cites=["c9"]),
     {"signer_granted": "yes"}),
    ("signer_granted yes though a cited row is refused", KINDS,
     lambda W: (ref(W, "c1", "build", target="t2"), W.update(withdraws={"c1": ["stands"]}), M(W).update(cites=["c1"])),
     {"signer_granted": "yes", "row": "c1"}),
    ("signer_granted no: the wrong grantee", KINDS, lambda W: G(W).update(sub="other"), {"signer_granted": "no"}),
    ("signer_granted no: out of role", KINDS, lambda W: G(W).update(scope=["bogus:x"]), {"signer_granted": "no"}),
    ("signer_granted no: scope does not cover", KINDS, lambda W: G(W).update(scope=[OTHER_SCOPE[M(W)["kind"]]]),
     {"signer_granted": "no"}),
    ("signer_granted no: project not listed", KINDS, lambda W: G(W).update(projects=["x"]), {"signer_granted": "no"}),
    ("signer_granted no: grant withdrawn, no receipt", KINDS, lambda W: G(W).update(withdrawn=True),
     {"signer_granted": "no"}),
    ("signer_granted yes: the grant's end does not end the row (a clean receipt: the fact is not set)", KINDS,
     lambda W: G(W).update(withdrawn=False), {"signer_granted": "yes"}),
    ("signer_granted waits: receipts bounded under a withdrawn grant", KINDS,
     lambda W: (G(W).update(withdrawn=True), W.update(complete={"receipts": False})), {"signer_granted": "waits"}),
    ("signer_granted waits: a withdrawal of the grant waits", KINDS, lambda W: G(W).update(withdrawal_waits=True),
     {"signer_granted": "waits"}),
    ("signer_granted waits: count short", KINDS, t_count("short"), {"signer_granted": "waits"}),
    ("signer_granted waits: grants part bounded", KINDS, t_part("grants"), {"signer_granted": "waits"}),
    ("signer_granted no: count short beside a scope refusal", KINDS,
     lambda W: (t_count("short")(W), G(W).update(scope=[OTHER_SCOPE[M(W)["kind"]]])), {"signer_granted": "no"}),
    ("signer_granted no: stands_on names nothing; no grant reached", KINDS, lambda W: M(W).update(stands_on=None),
     {"signer_granted": "no", "grant": None, "acceptance": None}),
    ("signer_granted waits: acceptance not held", KINDS, lambda W: M(W).update(stands_on="a9"),
     {"signer_granted": "waits", "grant": None, "acceptance": None}),
    ("signer_granted waits: grant not held, the acceptance id is given", KINDS, lambda W: W["grants"].clear(),
     {"signer_granted": "waits", "grant": None}),
    ("signer_granted yes though the owner declined", KINDS, t_decline, {"signer_granted": "yes", "token": "grant_contested"}),
    ("other: equivocation names the lowest id of the rows it differs from", KINDS, _eq3,
     {"token": "build_manifest_equivocation", "other": "m2"}),
    ("other: superseded names the lowest id of the superseding rows", KINDS, _sup2,
     {"token": "build_manifest_superseded", "other": "s1"}),
    ("other: a cited row's equivocation carries its other row", ("build",),
     lambda W: (ref(W, "c1", "build", target="t2"), ref(W, "c2", "build", target="t2", desc="dz"),
                M(W).update(cites=["c1"])), {"row": "c1", "token": "build_manifest_equivocation", "other": "c2"}),
    ("other: absent for a refusal that names no other row", KINDS, t_withdrawn, {"token": "build_manifest_withdrawn",
                                                                                 "other": None}),
    ("supersedes: a row that supersedes names its target", KINDS,
     lambda W: (ref(W, "t1", M(W)["kind"], target="other", desc="dt"), M(W).update(supersedes="t1")),
     {"answer": "stands", "supersedes": "t1"}),
    ("supersedes: none for an ordinary row", KINDS, lambda W: None, {"supersedes": None}),
    ("blob_checked: held and compared", KINDS, lambda W: None, {"blob_checked": True}),
    ("blob_checked: held but not compared, a build row stands unchecked", ("build", "tree"),
     lambda W: M(W)["blob"].update(read=False), {"answer": "stands", "blob_checked": False}),
    ("blob_checked: held but not compared, an approval waits", ("approval",),
     lambda W: M(W)["blob"].update(read=False), {"answer": "waits", "waits": [("blob", "m1")],
                                                      "blob_checked": False}),
    ("blob_checked: not held", ("build", "tree"), t_blob_gone, {"blob_checked": False}),
]


# Root.grant_in_force's answer (None: Ok) -> the count input (None: the grant is not held)
# the answers of Root.withdrawal_counts over every held withdrawal of a grant -> the grant's end
GRANT_END_CASES = [([], "none"), (["counts"], "counted"), (["nothing"], "none"), (["waits"], "waits"),
                   (["waits", "nothing"], "waits"), (["counts", "waits"], "counted"), (["nothing", "counts"], "counted")]
COUNT_OF_CASES = [(None, "met"), ("grant_unknown", None), ("grant_count_short", "short"),
                  ("grant_voices_not_in_force", "voices_not_in_force"),
                  ("grant_scope_not_in_force", "scope_not_in_force"), ("grant_bundle_void", "bundle_not_held"),
                  ("genesis_bundle_not_anchored", "bundle_not_held"),
                  ("grant_bundles_not_antichain", "bundle_not_held"), ("a_reason_not_known", "bundle_not_held")]


# grantee_has_no_owner and its neighbours: which worlds give which owner_of input. The rows are check_conferral_two's
# (standing::answers over them, via chain_answers). grantee_has_no_owner comes from exactly two places: two live owners
# (a second binding of the node to another owner, neither re-binding the other and not re-bound in the act's past), and
# a grant naming a person's key (identity user and not node: no owner-binding binds it). An acceptance that cites none
# is acceptance_other_binding, whatever is held (Verify names no owner where none is held: see the report); a cited
# binding not held waits on it (binding_not_held).
OWNER_WORLDS = [
    ("two_owners", "grantee_has_no_owner"), ("two_owners_act_names_both", "grantee_has_no_owner"),
    ("two_bindings_one_owner", "ok"), ("two_owners_one_rebound_in_the_acts_past", "ok"),
    ("two_owners_one_in_the_others_past", "grantee_has_no_owner"),
    ("two_owners_rebinding_held_not_in_the_acts_past", "grantee_has_no_owner"),
    ("n7_current_owners_acceptance", "ok"), ("n7_former_owners_acceptance", "acceptance_other_binding"),
    ("n7_new_owners_acceptance", "ok"), ("n7_never_an_owner", "acceptance_not_by_owner"),
    ("n7_cited_binding_not_held", "binding_not_held"), ("n7_two_cites", "acceptance_other_binding"),
    ("n7_binding_names_no_node", "owner_binding_other_key"), ("n7_acceptance_by_grantee", "acceptance_by_grantee"),
    ("n7_binding_of_another_key", "owner_binding_other_key"),
]
OWNER_IDENTITY = [(("user",), "grantee_has_no_owner"), (("node",), "ok"), (("user", "node"), "ok"), (("agent",), "ok"),
                  ((), "ok")]
# no live binding and no cite: the kernel's answer (acceptance_other_binding), checked on a world with none held
NO_CITE_NO_BINDING = [{"id": "G0", "kind": "bundle", "signer": "count", "names": []},
                      {"id": "A", "kind": "acceptance", "signer": "O1", "names": [], "on": None, "cites": []},
                      {"id": "x1", "kind": "act", "signer": "N", "names": ["G0", "A"], "head": "G0", "on": "A"}]

# withdraws.admits' answer -> the withdrawal input
WITHDRAWAL_OF_CASES = [("admitted", "stands"), ("not_admitted", "no"), ("kept", "no"), ("wait", "waits")]

# manifest.replies: (name, grantee, acceptance {sub, signer, withdrawals}, owner, declines [{signer, withdrawals}], want)
ACC = {"sub": "N", "signer": "O1", "withdrawals": []}
REPLY_CASES = [
    ("no decline, the acceptance's sub is the grantee", "N", ACC, "O1", [],
     {"other_grantee": False, "withdrawn": False, "withdrawal_waits": False, "declines": []}),
    ("the acceptance's sub is another key: acceptance_other_grantee", "M", ACC, "O1", [],
     {"other_grantee": True, "withdrawn": False, "withdrawal_waits": False, "declines": []}),
    ("a withdrawal of the acceptance that stands", "N", dict(ACC, withdrawals=["stands"]), "O1", [],
     {"other_grantee": False, "withdrawn": True, "withdrawal_waits": False, "declines": []}),
    ("a withdrawal of the acceptance that stands under no rule concludes nothing", "N", dict(ACC, withdrawals=["no"]),
     "O1", [], {"other_grantee": False, "withdrawn": False, "withdrawal_waits": False, "declines": []}),
    ("a withdrawal of the acceptance that cannot yet be told waits", "N", dict(ACC, withdrawals=["waits"]), "O1", [],
     {"other_grantee": False, "withdrawn": False, "withdrawal_waits": True, "declines": []}),
    ("a standing withdrawal beats one that waits", "N", dict(ACC, withdrawals=["waits", "stands"]), "O1", [],
     {"other_grantee": False, "withdrawn": True, "withdrawal_waits": False, "declines": []}),
    ("the owner's decline stands, by the owner", "N", ACC, "O1", [{"signer": "O1", "withdrawals": []}],
     {"other_grantee": False, "withdrawn": False, "withdrawal_waits": False,
      "declines": [{"by_owner": True, "stands": True, "waits": False}]}),
    ("a decline by any other key is not by the owner", "N", ACC, "O1", [{"signer": "O2", "withdrawals": []}],
     {"other_grantee": False, "withdrawn": False, "withdrawal_waits": False,
      "declines": [{"by_owner": False, "stands": True, "waits": False}]}),
    ("no owner known: no decline is by the owner", "N", ACC, None, [{"signer": "O1", "withdrawals": []}],
     {"other_grantee": False, "withdrawn": False, "withdrawal_waits": False,
      "declines": [{"by_owner": False, "stands": True, "waits": False}]}),
    ("a decline the owner withdrew no longer stands (the acceptance decides)", "N", ACC, "O1",
     [{"signer": "O1", "withdrawals": ["stands"]}],
     {"other_grantee": False, "withdrawn": False, "withdrawal_waits": False,
      "declines": [{"by_owner": True, "stands": False, "waits": False}]}),
    ("a withdrawal of the decline that stands under no rule leaves it standing", "N", ACC, "O1",
     [{"signer": "O1", "withdrawals": ["no"]}],
     {"other_grantee": False, "withdrawn": False, "withdrawal_waits": False,
      "declines": [{"by_owner": True, "stands": True, "waits": False}]}),
    ("a withdrawal of the decline that cannot yet be told: neither standing nor gone", "N", ACC, "O1",
     [{"signer": "O1", "withdrawals": ["waits"]}],
     {"other_grantee": False, "withdrawn": False, "withdrawal_waits": False,
      "declines": [{"by_owner": True, "stands": False, "waits": True}]}),
    ("two declines, one withdrawn", "N", ACC, "O1",
     [{"signer": "O1", "withdrawals": ["stands"]}, {"signer": "O1", "withdrawals": []}],
     {"other_grantee": False, "withdrawn": False, "withdrawal_waits": False,
      "declines": [{"by_owner": True, "stands": False, "waits": False}, {"by_owner": True, "stands": True, "waits": False}]}),
]


def problems_of_out():
    bad = []
    for name, kinds, tweak, want in OUT_CASES:
        for k in kinds:
            got = run_case(k, tweak)
            for f, v in want.items():
                if got.get(f) != v:
                    bad.append("out case %r [%s]: %s want %r got %r" % (name, k, f, v, got.get(f)))
    named = {n: rows for n, _, rows, _, _ in CT.TWO_CASES}
    for name, want in OWNER_WORLDS:
        reason = CT.chain_answers(named[name])["x1"]["reason"]
        got = MF.owner_of_value(reason)
        if got != want:
            bad.append("owner_of world %r: reason %s gives %r, want %r" % (name, reason, got, want))
    for ident, want in OWNER_IDENTITY:
        if MF.owner_of_identity(ident) != want:
            bad.append("owner_of_identity %r: want %r got %r" % (ident, want, MF.owner_of_identity(ident)))
    got = MF.owner_of_value(CT.chain_answers(NO_CITE_NO_BINDING)["x1"]["reason"])
    if got != "acceptance_other_binding":
        bad.append("an acceptance that cites none, with no binding held: want acceptance_other_binding, got %r" % got)
    for name, grantee, acc, owner, decs, want in REPLY_CASES:
        got = MF.replies(grantee, acc, owner, decs)
        if got != want:
            bad.append("replies %r: want %s got %s" % (name, want, got))
    for r, want in WITHDRAWAL_OF_CASES:
        if MF.withdrawal_of(r) != want:
            bad.append("withdrawal_of %r: want %r got %r" % (r, want, MF.withdrawal_of(r)))
    for answers, want in GRANT_END_CASES:
        if MF.grant_end(answers) != want:
            bad.append("grant_end %r: want %r got %r" % (answers, want, MF.grant_end(answers)))
    for reason, want in COUNT_OF_CASES:
        got = MF.count_of(reason)
        if got != want:
            bad.append("count_of %r: want %r got %r" % (reason, want, got))
    return bad


def run_case(kind, tweak):
    W = base(kind)
    tweak(W)
    return MF.stands("m1", W)


def shape(a):
    if a["answer"] == "stands":
        return ("stands", a["blob_checked"])
    if a["answer"] == "refused":
        return ("refused", a["row"], a["token"])
    return ("waits", a["waits"])


def problems_of_cases():
    bad = []
    for name, kinds, tweak, want in CASES + CC_CASES:
        for k in kinds:
            got = shape(run_case(k, tweak))
            if got != want:
                bad.append("case %r [%s]: want %s, got %s" % (name, k, want, got))
    return bad


# ---------------------------------------------------------------- the installer (CC 3.1.2.1 "An installer"; kernel 0.11.0)
# An installer row (`agent_files:installer:{platform}`) is read as an approval is, with the blob's ONE file, two digests in order in
# `evidence_refs`, and at least one cited manifest row. `ibase()` is a world in which it stands, citing one build.
PAYLOAD = "edition2_payload_invalid"


def ibase():
    W = base("approval")
    m = M(W)
    m.update(kind="installer", target="linux", evidence_refs=["bl1", "ins1"], desc="bl1,ins1", cites=["c1"])
    m["blob"]["files"] = 1
    m["blob"]["file_digest"] = "ins1"
    ref(W, "c1", "build", target="t2")
    return W


def ipeer(W, rid="m2", **kw):
    r = copy.deepcopy(M(W))
    r.update(id=rid, desc="bl2,ins2", evidence_refs=["bl2", "ins2"])
    r["blob"]["digest"] = "bl2"
    r.update(kw)
    W["rows"].append(r)
    return r


def i_refs(*refs):
    return lambda W: M(W).update(evidence_refs=list(refs), desc=",".join(refs))


def i_files(n):
    return lambda W: M(W)["blob"].update(files=n)


def i_peer_version(W):
    r = ipeer(W)
    r["blob"]["version"] = "2"


def i_peer_same(W):
    ipeer(W)


def i_peer_other_signer_kind(W):
    r = ipeer(W, kind="approval", evidence_refs=["bl2"])
    r["blob"]["files"] = None


def i_super(W):
    r = ipeer(W, supersedes="m1", cites=["c1"])
    r["blob"]["version"] = "2"


def i_cite_withdrawn(W):
    W["withdraws"] = {"c1": ["stands"]}


def i_scope(*toks):
    return lambda W: G(W).update(scope=list(toks))


def i_blob_target(W):
    M(W)["blob"]["target"] = "windows"


def i_blob_project(W):
    M(W)["blob"]["project"] = "other"


def i_no_cites(W):
    M(W).update(cites=[])


def i_cites_missing(W):
    M(W).update(cites=["c1", "c9"])


def i_unread(W):
    M(W)["blob"] = {"read": False}


def i_no_files_fact(W):
    del M(W)["blob"]["files"]


def i_no_file_digest(W):
    del M(W)["blob"]["file_digest"]


def i_codec(W):
    M(W)["blob"]["codec"] = "file_manifest_wrong_format"


INSTALLER_CASES = [
    ("installer: the blob's one file, two digests in order, a cited build: stands, checked", lambda W: None, S(True)),
    ("installer: no cites at all is refused (the door's token)", i_no_cites, RF(PAYLOAD)),
    ("installer: a cites that names a row not held waits", i_cites_missing, WT(("cited", "c9"))),
    ("installer: a cited build that is refused fails the installer, naming the cited row", i_cite_withdrawn, RF("build_manifest_withdrawn", "c1")),
    ("installer: the blob not held waits on it", t_blob_gone, WT(("blob", "m1"))),
    ("installer: the blob held and not read waits on it", i_unread, WT(("blob", "m1"))),
    ("installer: the blob's file count not read waits on it, as a blob not read", i_no_files_fact, WT(("blob", "m1"))),
    ("installer: the entry's SHA-256 not read waits on it, as a blob not read", i_no_file_digest, WT(("blob", "m1"))),
    ("installer: a chunk manifest's digest as the second (another than the entry's): the row stands", lambda W: M(W)["blob"].update(file_digest="other"), S(True)),
    ("installer: a blob that lists no file is refused (file_manifest_empty_files, normally the codec's token)", i_files(0), RF("file_manifest_empty_files")),
    ("installer: a blob that lists several files is refused", i_files(2), RF(MISMATCH)),
    ("installer: a blob that lists several files has no one entry digest: refused, never a wait", lambda W: M(W)["blob"].update(files=2, file_digest=None), RF(MISMATCH)),
    ("installer: a blob that lists no file has no entry digest: refused, never a wait", lambda W: M(W)["blob"].update(files=0, file_digest=None), RF("file_manifest_empty_files")),
    ("installer: a blob that fails its format, its files not counted: refused with the codec's token, never a wait",
     lambda W: M(W)["blob"].update(codec="file_manifest_wrong_format", files=None, file_digest=None), RF("file_manifest_wrong_format")),
    ("installer: the blob's digest is not the first of two: refused", i_refs("ins1", "bl1"), RF(MISMATCH)),
    ("installer: one digest only: refused", i_refs("bl1"), RF(PAYLOAD)),
    ("installer: three digests: refused", i_refs("bl1", "ins1", "x"), RF(PAYLOAD)),
    ("installer: two equal digests: refused", i_refs("bl1", "bl1"), RF(PAYLOAD)),
    ("installer: no digest at all: refused", i_refs(), RF(PAYLOAD)),
    ("installer: the codec's own token is passed through", i_codec, RF("file_manifest_wrong_format")),
    ("installer: the blob's target is not the row's platform: refused", i_blob_target, RF(MISMATCH)),
    ("installer: its project is the blob's, and the grant must list it", i_blob_project, RF("build_manifest_project_not_granted")),
    ("installer: a grant that covers agent_files:build only does not grant the installer", i_scope("infra:attest:agent_files:build"),
     RF("build_manifest_scope_not_granted")),
    ("installer: a grant that covers the installer's own token", i_scope("infra:attest:agent_files:installer", "infra:attest:provenance:build_manifest"), S(True)),
    ("installer: a grant that covers agent_files as a whole", i_scope("infra:attest:agent_files", "infra:attest:provenance"), S(True)),
    ("installer: a grant that covers the build manifests only", i_scope("infra:attest:provenance:build_manifest"),
     RF("build_manifest_scope_not_granted")),
    ("installer: withdrawn", t_withdrawn, RF("build_manifest_withdrawn")),
    ("installer: two installers of one project and platform that differ, neither superseding: equivocation", i_peer_same,
     RF("build_manifest_equivocation")),
    ("installer: two versions, neither superseding: both stand", i_peer_version, S(True)),
    ("installer: superseded by a later version of the same signer, from any slot", i_super, RF("build_manifest_superseded")),
    ("installer: an approval of the same signer and target is no equivocation of it", i_peer_other_signer_kind, S(True)),
]


INSTALLER_FORMS = [      # (name, tweak, want): the second digest is the entry's SHA-256 (the whole file) or a chunk manifest's
    ("installer form: the second digest is the SHA-256 the entry states: the whole file", lambda W: None, "whole"),
    ("installer form: another digest is a chunk manifest's", lambda W: M(W)["blob"].update(file_digest="other"), "chunk_manifest"),
    ("installer form: the entry's SHA-256 not read: unread", i_no_file_digest, "unread"),
    ("installer form: the blob not held: unread", t_blob_gone, "unread"),
]


def run_installer(tweak):
    W = ibase()
    tweak(W)
    return W, MF.stands("m1", W)


def installer_problems():
    bad = []
    for name, tweak, want in INSTALLER_CASES:
        got = shape(run_installer(tweak)[1])
        if got != want:
            bad.append("case %r: want %s, got %s" % (name, want, got))
    for name, tweak, want in INSTALLER_FORMS:
        W = ibase()
        tweak(W)
        if MF.installer_form(M(W)) != want:
            bad.append("case %r: want %s, got %s" % (name, want, MF.installer_form(M(W))))
    # as shipped, an approval that cites nothing stands: reported to the lead, not changed (the text says it MUST name the build it runs on)
    W = base("approval")
    got = shape(MF.stands("m1", W))
    if got != S(True):
        bad.append("case 'approval: no cites stands as shipped': want %s, got %s" % (S(True), got))
    return bad


# ---------------------------------------------------------------- Verify's installer cases, vendored
VERIFY_INSTALLER = os.path.join(HERE, "..", "..", "crates", "ciris-kernel", "tests", "vectors", "verify_installer_standing_v1.json")


def _verify_add(W, r, auth):
    """One of the file's rows as the world's row. TWO facts are supplied here and not by the file: the blobs of the cited builds (a cited row's blob is the file's own,
    or not held where it states none), and the descent (every head is the bundle in force, `B`). Every grant is counted, accepted by the owner and not
    withdrawn (the file's own `slot` note); a row's project is the first of its grant's `projects`, its version `1`."""
    b, ev = r.get("blob"), list(r.get("evidence_refs") or [])
    blob = None
    if b and b.get("held"):
        blob = {k: b.get(k) for k in ("digest", "codec", "project", "version", "target", "files", "file_digest")}
        blob["len"] = 1
    if r["row"] in {x["id"] for x in W["rows"]}:
        return
    W["rows"].append({"id": r["row"], "kind": r["kind"], "signer": r["signer"], "project": (auth["projects"] or [None])[0], "version": "1",
                      "target": r.get("target") or "t", "head": r.get("head") or "H", "stands_on": r.get("stands_on") or auth["acceptance"],
                      "cites": list(r.get("cites") or []), "desc": ev[0] if ev else r["row"], "supersedes": r.get("supersedes"), "blob": blob,
                      "manifest_size": 1, "manifest_hash": "h", "evidence_refs": ev})
    W["grants"][auth["grant"]] = {"sub": auth["grantee"], "scope": list(auth["scope"]), "projects": auth["projects"], "bundles": ["B"],
                                  "count": "met" if auth["counted"] else "short", "withdrawn": False}
    W["acceptances"][auth["acceptance"]] = {"answers": auth["grant"], "shape": "ok", "owner_of": "ok", "withdrawn": False, "rebound": False}
    W["descent"][(r.get("head") or "H", "B")] = "yes"


def verify_world(c):
    W = {"rows": [], "other": [], "complete": {}, "withdraws": {}, "grants": {}, "acceptances": {}, "declines": {}, "descent": {}}
    _verify_add(W, c["row"], c["authority"])
    for r in c["slot"]:
        _verify_add(W, r, r.get("authority") or c["authority"])
    for r in c["cited"]:
        _verify_add(W, r, r["authority"])
    return W


def verify_word(a):
    if a["answer"] == "stands":
        return "stands", None
    if a["answer"] == "refused":
        return "refused:" + a["token"], a.get("row")
    return "waits:" + "+".join(sorted({p for p, _ in a["waits"]})), a["waits"][0][1]


def verify_problems():
    """CIRISVerify dfdfafe556a8a2d40d074d339823386f9a98e2fc, src/ciris-verify-core/tests/vectors/edition2/installer/installer_standing_v1.json, vendored
    unchanged: 18 cases written independently of this model, each with its verdict and the row the line fails on."""
    if not os.path.exists(VERIFY_INSTALLER):
        return ["the vendored file %s is missing" % VERIFY_INSTALLER]
    bad = []
    for c in json.load(open(VERIFY_INSTALLER))["cases"]:
        got, row = verify_word(MF.stands(c["row"]["row"], verify_world(c)))
        want = c["expect"]
        if got != want["verdict"] or row != want["row"]:
            bad.append("verify case %s: want %s on %s, got %s on %s" % (c["id"], want["verdict"], want["row"], got, row))
    return bad


# ---------------------------------------------------------------- the sweep and its oracle
BOOL = ("blob_digest", "blob_format", "blob_fields", "withdrawn", "superseded", "equivocation", "other_grantee", "role",
        "scope", "project", "grant_withdrawn", "gw_waits", "decline", "acc_shape", "acc_withdrawn", "owner_binding", "rebound")
DIMS = {"count": ("met", "short", "voices_not_in_force", "bundle_not_held"), "head": ("yes", "no", "head_not_held"),
        "binding": ("ok", "notheld"), "path": ("ok", "no_stands_on", "acc_unheld", "grant_unheld"),
        "blobstate": ("held", "absent", "unread")}
DEFAULT = {"count": "met", "head": "yes", "binding": "ok", "path": "ok", "blobstate": "held"}


def world(kind, K, D, incomplete=None):
    W = base(kind)
    m = M(W)
    if "blob_digest" in K:
        m["blob"]["digest"] = "x"
    if "blob_format" in K:
        m["blob"]["codec"] = FORMAT[kind]
    if "blob_fields" in K:
        m["blob"]["target"] = "elsewhere"
    if D["blobstate"] == "absent":
        m["blob"] = None
    elif D["blobstate"] == "unread":
        m["blob"] = dict(m["blob"], read=False)           # held, the host did not read it: its facts are not read
    if "withdrawn" in K:
        W["withdraws"]["m1"] = ["stands"]
    if "superseded" in K:
        ref(W, "s1", kind, supersedes="m1", target="other", desc="ds", signer="pipe")
    if "equivocation" in K:
        peer(W)
    if "other_grantee" in K:
        G(W)["sub"] = "other"
    if "scope" in K:
        G(W)["scope"] = [OTHER_SCOPE[kind]]
    if "role" in K:
        G(W)["scope"] = ["bogus:x"]
    if "project" in K:
        G(W)["projects"] = ["other"]
    if "grant_withdrawn" in K:
        G(W)["withdrawn"] = True
    if "gw_waits" in K:
        G(W)["withdrawal_waits"] = True
    if "decline" in K:
        W["declines"] = {"g1": [{"by_owner": True, "stands": True}]}
    if "acc_shape" in K:
        A(W)["owner_of"] = "acceptance_by_grantee"
    if "acc_withdrawn" in K:
        A(W)["withdrawn"] = True
    if "owner_binding" in K and "acc_shape" not in K:
        A(W)["owner_of"] = "owner_binding_other_key"
    if "rebound" in K:
        A(W)["rebound"] = True
    G(W)["count"] = D["count"]
    W["descent"] = {("h1", "b1"): D["head"]}
    if D["binding"] == "notheld" and "acc_shape" not in K:      # the grantee's own signature is named before the fetch
        A(W)["owner_of"] = "binding_not_held"
    if D["path"] == "no_stands_on":
        m["stands_on"] = None
    elif D["path"] == "acc_unheld":
        m["stands_on"] = "a9"
    elif D["path"] == "grant_unheld":
        W["grants"].clear()
    if incomplete:
        W["complete"] = {incomplete: False}
    return W


def oracle(kind, K, D, incomplete=None):
    """(refusals [(rank, row, token)], waits): written as tables, by the page's order."""
    refs, waits = [], set()
    held = D["blobstate"] == "held"
    if held:
        if "blob_digest" in K:
            refs.append((0, "m1", MISMATCH))
        elif "blob_format" in K:
            refs.append((1, "m1", FORMAT[kind]))
        elif "blob_fields" in K:
            refs.append((2, "m1", MISMATCH))
    elif kind == "approval":
        waits.add(("blob", "m1"))
    if "withdrawn" in K:
        refs.append((10, "m1", "build_manifest_withdrawn"))
    if "superseded" in K:
        refs.append((11, "m1", "build_manifest_superseded"))
    if "equivocation" in K and (kind != "approval" or held):
        refs.append((12, "m1", "build_manifest_equivocation"))
    if D["path"] == "no_stands_on":
        refs.append((13, "m1", "build_row_stands_on_nothing"))
    elif D["path"] == "acc_unheld":
        waits.add(("acceptance", "a9"))
    elif D["path"] == "grant_unheld":
        waits.add(("grant", "g1"))
    else:
        rc = incomplete == "receipts"
        if "other_grantee" in K:
            refs.append((14, "m1", "grant_other_grantee"))
        if "role" in K:
            refs.append((15, "m1", "pipeline_grant_out_of_role"))
        if "role" in K or "scope" in K:
            refs.append((16, "m1", "build_manifest_scope_not_granted"))
        if "project" in K and (kind != "approval" or held):
            refs.append((17, "m1", "build_manifest_project_not_granted"))
        if "grant_withdrawn" in K and not rc:
            refs.append((18, "m1", "grant_withdrawn"))
        if "gw_waits" in K:
            waits.add(("grant_withdrawal", "g1"))
        if D["count"] == "short":
            waits.add(("grant_count", "g1"))
        elif D["count"] in ("voices_not_in_force", "bundle_not_held"):
            waits.add(("grant_resolve", "g1"))
        if D["head"] == "no":
            refs.append((20, "m1", "build_row_other_head"))
        elif D["head"] == "head_not_held":
            waits.add(("head", "h1"))
        if "decline" in K:
            invalid = "acc_shape" in K or "acc_withdrawn" in K or "owner_binding" in K or D["binding"] == "notheld"
            refs.append((22, "m1", "grant_declined" if invalid else "grant_contested"))
        if "acc_shape" in K:
            refs.append((24, "m1", "acceptance_by_grantee"))
        if "acc_withdrawn" in K:
            refs.append((25, "m1", "acceptance_withdrawn"))
        if D["binding"] == "notheld" and "acc_shape" not in K:
            waits.add(("binding", "a1"))
        elif "owner_binding" in K and "acc_shape" not in K:
            refs.append((26, "m1", "owner_binding_other_key"))
        if "rebound" in K and not rc:
            refs.append((27, "m1", "acceptance_other_binding"))
    if incomplete:
        waits.add(("bound:" + incomplete, "m1"))
    return sorted(refs), waits


def sg_oracle(kind, K, D, inc):
    if D["path"] == "no_stands_on":
        return "no"
    if D["path"] in ("acc_unheld", "grant_unheld"):
        return "waits"
    if K & {"other_grantee", "role", "scope"}:
        return "no"
    held = D["blobstate"] == "held"
    if "project" in K and (kind != "approval" or held):
        return "no"
    if "grant_withdrawn" in K and inc != "receipts":
        return "no"
    if "gw_waits" in K or D["count"] != "met" or (kind == "approval" and not held) or inc in ("receipts", "grants") and \
            ("grant_withdrawn" in K or inc == "grants"):
        return "waits"
    return "yes"


SLOTISH = {"blob_digest", "blob_format", "blob_fields", "withdrawn", "superseded", "equivocation"}


def permuted(W):
    P = copy.deepcopy(W)
    P["rows"] = list(reversed(P["rows"]))
    for r in P["rows"]:
        r["cites"] = list(reversed(r["cites"]))
    P["withdraws"] = {k: list(reversed(v)) for k, v in reversed(list(P["withdraws"].items()))}
    P["declines"] = {k: list(reversed(v)) for k, v in P["declines"].items()}
    for g in P["grants"].values():
        g["scope"] = list(reversed(g["scope"]))
        g["bundles"] = list(reversed(g["bundles"]))
    P["grants"] = dict(reversed(list(P["grants"].items())))
    return P


def sweep_worlds():
    for kind in KINDS:
        dims = [dict(zip(DIMS, v)) for v in itertools.product(*DIMS.values())]
        for n in (0, 1, 2):
            for K in itertools.combinations(BOOL, n):
                for D in dims:
                    yield kind, set(K), D, None
        for K in itertools.combinations(BOOL, 3):
            yield kind, set(K), DEFAULT, None
        for n in (0, 1):
            for K in itertools.combinations(BOOL, n):
                for D in dims[::7]:
                    for p in MF.PARTS:
                        yield kind, set(K), D, p


def check_world(kind, K, D, inc):
    """Problems of one world: the answer against the oracle, and the named properties."""
    W = world(kind, K, D, inc)
    got = MF.stands("m1", W)
    refs, waits = oracle(kind, K, D, inc)
    bad = []
    tag = "[%s %s %s %s]" % (kind, sorted(K), D, inc)
    if refs:
        want = ("refused", refs[0][1], refs[0][2])
        if got["answer"] != "refused":
            bad.append("(c)/(d) a refusal from held rows %s: got %s" % (tag, shape(got)))
        elif shape(got) != want:
            bad.append("(d) the refusal named is not the page's first %s: want %s got %s" % (tag, want, shape(got)))
    elif waits:
        if shape(got) != ("waits", sorted(waits)):
            bad.append("(b) waits %s: want %s got %s" % (tag, sorted(waits), shape(got)))
    else:
        want_checked = D["blobstate"] == "held"
        if shape(got) != ("stands", want_checked):
            bad.append("(e) %s: want stands, blob_checked %s, got %s" % (tag, want_checked, shape(got)))
    if kind == "approval" and D["blobstate"] != "held" and got["answer"] == "stands":
        bad.append("(e) an approval stands without its blob %s" % tag)
    if got["signer_granted"] != sg_oracle(kind, K, D, inc):
        bad.append("(f) signer_granted %s: want %s got %s" % (tag, sg_oracle(kind, K, D, inc), got["signer_granted"]))
    D2 = dict(D, blobstate="held") if kind != "approval" else D
    g2 = MF.stands("m1", world(kind, K - SLOTISH, D2, inc))
    if g2["signer_granted"] != got["signer_granted"] or (g2["grant"], g2["acceptance"]) != (got["grant"], got["acceptance"]):
        bad.append("(f) signer_granted depends on blob facts or the slot %s" % tag)
    if shape(MF.stands("m1", permuted(W))) != shape(got) or MF.stands("m1", permuted(W))["refusals"] != got["refusals"]:
        bad.append("(a) the answer depends on the order rows are presented %s" % tag)
    return bad


def sweep_problems(limit=None, first=False):
    bad, n = [], 0
    for kind, K, D, inc in sweep_worlds():
        n += 1
        bad += check_world(kind, K, D, inc)
        if first and bad:
            break
        if limit and n >= limit:
            break
    return bad


# builds that compose: m cites c1 (another signer, its own grant), and c2 (not held)
CITE_KNOBS = ("c1_withdrawn", "c1_count_short", "c1_cycle", "c2_missing", "m_withdrawn", "m_count_short", "c1_no_blob")


def cworld(K):
    W = base("build")
    M(W).update(cites=["c1"])
    c1 = ref(W, "c1", "build", signer="pipe2", head="h2", stands_on="a2", target="t2")
    W["grants"]["g2"] = {"sub": "pipe2", "scope": ["infra:attest"], "projects": ["proj"], "bundles": ["b2"],
                         "count": "met", "withdrawn": False}
    W["acceptances"]["a2"] = {"answers": "g2", "shape": "ok", "owner_of": "ok", "withdrawn": False, "rebound": False}
    W["descent"][("h2", "b2")] = "yes"
    if "c1_withdrawn" in K:
        W["withdraws"]["c1"] = ["stands"]
    if "c1_count_short" in K:
        W["grants"]["g2"]["count"] = "short"
    if "c1_cycle" in K:
        c1["cites"] = ["m1"]
    if "c2_missing" in K:
        M(W)["cites"] = ["c1", "c2"]
    if "m_withdrawn" in K:
        W["withdraws"]["m1"] = ["stands"]
    if "m_count_short" in K:
        G(W)["count"] = "short"
    if "c1_no_blob" in K:
        c1["blob"] = None
    return W


def coracle(K):
    if "m_withdrawn" in K:
        return ("refused", "m1", "build_manifest_withdrawn")
    if "c1_withdrawn" in K:
        return ("refused", "c1", "build_manifest_withdrawn")
    waits = set()
    if "m_count_short" in K:
        waits.add(("grant_count", "g1"))
    if "c1_count_short" in K or "c1_cycle" in K:
        waits.add(("cited", "c1"))
    if "c2_missing" in K:
        waits.add(("cited", "c2"))
    if waits:
        return ("waits", sorted(waits))
    return ("stands", "c1_no_blob" not in K)


def cite_problems():
    bad = []
    for n in range(len(CITE_KNOBS) + 1):
        for K in itertools.combinations(CITE_KNOBS, n):
            W = cworld(set(K))
            got = shape(MF.stands("m1", W))
            if got != coracle(set(K)):
                bad.append("cites %s: want %s got %s" % (sorted(K), coracle(set(K)), got))
            sgw = MF.stands("m1", W)["signer_granted"]
            if sgw != ("waits" if "m_count_short" in K else "yes"):
                bad.append("cites (f) signer_granted %s: %s" % (sorted(K), sgw))
            if shape(MF.stands("m1", permuted(W))) != got:
                bad.append("cites (a) %s depends on presentation order" % (sorted(K),))
    return bad


# ---------------------------------------------------------------- monotonicity: a finding, not an assertion
def add_withdrawal_m(W):
    W["withdraws"].setdefault("m1", []).append("stands")


def add_withdrawal_peer(W):
    ids = [r["id"] for r in W["rows"] if r["id"] not in ("m1",)]
    for i in ids:
        W["withdraws"].setdefault(i, []).append("stands")
    return bool(ids)


def add_superseder(W):
    ref(W, "s9", M(W)["kind"], supersedes="m1", target="other", desc="ds9", signer="pipe")


def add_peer(W):
    peer(W, "m9", desc="dz" if M(W)["kind"] != "approval" else "blz")


def add_receipt(W):
    """A clean receipt of m: the receipt-aware facts of lines 8 and 16 are no longer set."""
    for g in W["grants"].values():
        g["withdrawn"] = False
    for a in W["acceptances"].values():
        a["rebound"] = False


def add_grant_withdrawal(W):
    for g in W["grants"].values():
        g["withdrawn"] = True


def add_decline(W):
    W["declines"] = {"g1": [{"by_owner": True, "stands": True}]}


def add_decline_withdrawn(W):
    if not W["declines"]:
        return False
    for d in W["declines"]["g1"]:
        d["stands"] = False


def add_acc_withdrawal(W):
    for a in W["acceptances"].values():
        a["withdrawn"] = True


def add_rebinding(W):
    for a in W["acceptances"].values():
        a["rebound"] = True


def add_blob(W):
    m = M(W)
    if m["blob"] is not None:
        return False
    m["blob"] = blob(m["kind"])


def add_count_met(W):
    for g in W["grants"].values():
        g["count"] = "met"


def add_head_yes(W):
    W["descent"] = {("h1", "b1"): "yes"}


def add_binding(W):
    for a in W["acceptances"].values():
        if a["owner_of"] == "binding_not_held":
            a["owner_of"] = "ok"


def add_complete(W):
    W["complete"] = {}


def add_withdrawal_superseder(W):
    if not any(r["id"] == "s1" for r in W["rows"]):
        return False
    W["withdraws"].setdefault("s1", []).append("stands")


def add_decline_other_key(W):
    W["declines"].setdefault("g1", []).append({"by_owner": False, "stands": True})


ADDITIONS = [("a standing withdrawal of m", add_withdrawal_m), ("a standing withdrawal of the slot's other rows",
                                                                add_withdrawal_peer),
             ("a same-signer superseding row of m", add_superseder), ("another differing row of the slot", add_peer),
             ("a clean receipt of m", add_receipt), ("a counted withdrawal of the grant", add_grant_withdrawal),
             ("an owner decline", add_decline), ("a withdrawal of the decline", add_decline_withdrawn),
             ("a withdrawal of the acceptance", add_acc_withdrawal), ("a re-binding of the binding", add_rebinding),
             ("the blob, held", add_blob), ("the grant's count met", add_count_met),
             ("the head's descent shown", add_head_yes), ("the cited binding, held", add_binding),
             ("the bounded parts, complete", add_complete), ("a withdrawal of the superseding row", add_withdrawal_superseder),
             ("a decline by another key", add_decline_other_key)]


def monotonicity():
    lifts = {}
    n = 0
    for kind in KINDS:
        for k in (0, 1, 2):
            for K in itertools.combinations(BOOL, k):
                for D in (DEFAULT, dict(DEFAULT, head="no"), dict(DEFAULT, count="short")):
                    for inc in (None, "receipts"):
                        W0 = world(kind, set(K), D, inc)
                        a0 = MF.stands("m1", W0)
                        if a0["answer"] != "refused":
                            continue
                        for name, f in ADDITIONS:
                            W1 = copy.deepcopy(W0)
                            if f(W1) is False:
                                continue
                            n += 1
                            a1 = MF.stands("m1", W1)
                            if a1["answer"] != "refused":
                                lifts.setdefault((a0["token"], name), set()).add(a1["answer"])
    return lifts, n


# ---------------------------------------------------------------- planted breaks
PLANTS = [
    "withdrawn_unread", "withdraw_unadmitted_counts", "superseded_unread", "superseded_any_signer", "equivocation_unread",
    "equivocation_withdrawn_counts", "equivocation_chain_ignored", "equivocation_approval_unread",
    "approval_eq_blob_unheld_ignored", "grant_other_grantee_unread", "out_of_role_unread", "out_of_role_exact",
    "scope_unread", "scope_widens", "scope_exact", "project_unread", "project_default_all", "grant_withdrawn_unread",
    "count_unread", "count_short_refused", "unresolved_refused", "head_unread",
    "head_first_only", "head_wait_refused", "decline_any_key", "contested_unread", "declined_unread",
    "acc_shape_unread", "acc_withdrawn_unread", "owner_of_unread", "binding_wait_unread", "rebound_unread",
    "cites_unread", "cite_refusal_as_wait", "cite_missing_ignored", "try_other_grants",
    "refusal_dropped_on_wait", "refusal_order_reversed", "bound_as_complete", "approval_stands_without_blob",
    "build_blob_missing_refused", "build_blob_required", "signer_granted_reads_rest", "signer_granted_reads_slot",
    "signer_granted_reads_blob", "signer_granted_reads_cites", "blob_checked_ignores_read", "blob_size_unread", "blob_fields_unread", "approval_digest_unread", "count_of_unknown_met", "count_of_unknown_is_short", "withdrawal_waits_unread",
    "grant_end_counts_unread", "replies_sub_unread", "replies_decline_any_key", "replies_withdrawal_any",
    "installer_cites_unread", "installer_refs_unread", "installer_digest_any", "installer_files_any", "installer_empty_as_mismatch", "installer_files_unread", "installer_filedigest_unread", "installer_digest_first", "installer_codec_waits", "installer_form_whole",
    "owner_of_two_owners_unread", "owner_of_identity_unread", "withdrawal_of_kept_stands", "blob_unread", "blob_checked_always", "blob_last",
]


def misses(plant=None):
    MF.MUT.clear()
    if plant:
        MF.MUT.add(plant)
    try:
        hit = problems_of_cases() + problems_of_out() + installer_problems() + verify_problems()
        if not hit:
            hit = sweep_problems(first=True) if plant else []
        if not hit:
            hit = cite_problems() if plant else []
        return hit
    finally:
        MF.MUT.clear()


def _enc(W):
    out = {k: v for k, v in W.items() if k != "descent"}
    out["descent"] = [[h, b, r] for (h, b), r in sorted((W.get("descent") or {}).items())]
    return out


def _want(a):
    return {"answer": a["answer"], "row": a.get("row"), "token": a.get("token"), "other": a.get("other"),
            "waits": [list(w) for w in a.get("waits", [])], "blob_checked": a["blob_checked"],
            "signer_granted": a["signer_granted"], "grant": a["grant"], "acceptance": a["acceptance"],
            "supersedes": a["supersedes"]}


SAMPLE_STRIDE = 40


def fixture():
    """Every named case (the model's full answer), the row asked about not held, a deterministic sample of the sweep
    worlds, and every cite world. tests/manifest.rs replays each through manifest::stands."""
    out = []
    for name, kinds, tweak, _ in CASES + CC_CASES + OUT_CASES:
        for k in kinds:
            W = base(k)
            tweak(W)
            out.append({"name": "%s [%s]" % (name, k), "mid": "m1", "world": _enc(W),
                        "want": _want(MF.stands("m1", W))})
    for name, tweak, _ in INSTALLER_CASES:
        W, a = run_installer(tweak)
        out.append({"name": name, "mid": "m1", "world": _enc(W), "want": _want(a)})
    forms = []
    for name, tweak, want in INSTALLER_FORMS:
        W = ibase()
        tweak(W)
        forms.append({"name": name, "mid": "m1", "world": _enc(W), "want": want})
    W = base("build")
    out.append({"name": "the row asked about is not held", "mid": "zz", "world": _enc(W),
                "want": _want(MF.stands("zz", W))})
    sweep = []
    for i, (kind, K, D, inc) in enumerate(sweep_worlds()):
        if i % SAMPLE_STRIDE == 0:
            W = world(kind, K, D, inc)
            sweep.append({"name": "sweep %d [%s %s %s %s]" % (i, kind, sorted(K), sorted(D.items()), inc), "mid": "m1",
                          "world": _enc(W), "want": _want(MF.stands("m1", W))})
    cites = []
    for n in range(len(CITE_KNOBS) + 1):
        for K in itertools.combinations(CITE_KNOBS, n):
            W = cworld(set(K))
            cites.append({"name": "cites %s" % (sorted(K),), "mid": "m1", "world": _enc(W),
                          "want": _want(MF.stands("m1", W))})
    return {"source": "models/causal_kernel/check_manifest.py", "cases": out, "sweep": sweep, "cites": cites,
            "installer_forms": forms,
            "count_of": [{"reason": r, "want": w} for r, w in COUNT_OF_CASES],
            "grant_end": [{"answers": a, "want": w} for a, w in GRANT_END_CASES],
            "replies": [{"name": n, "grantee": g, "acceptance": a, "owner": o, "declines": d, "want": w}
                        for n, g, a, o, d, w in REPLY_CASES]}


def main():
    problems = problems_of_cases() + problems_of_out() + installer_problems() + verify_problems()
    n_cases = sum(len(k) for _, k, _, _ in CASES + CC_CASES + OUT_CASES) + len(INSTALLER_CASES) + 1 + 17
    sw = sweep_problems()
    ci = cite_problems()
    problems += sw + ci
    n_sweep = sum(1 for _ in sweep_worlds())
    lifts, n_adds = monotonicity()
    print("FINDING: monotonicity over %d added facts: a refusal lifts to stands or waits on these (token, added fact):" % n_adds)
    for (tok, add), res in sorted(lifts.items()):
        print("  %-34s <- %-46s becomes %s" % (tok, add, "/".join(sorted(res))))
    if not lifts:
        print("  (none)")
    caught = 0
    for p in PLANTS:
        h = misses(p)
        caught += bool(h)
        print("  plant %-32s %s" % (p, "caught by %d, first: %s" % (len(h), h[0][:100]) if h else "NOT CAUGHT"))
        if not h:
            problems.append("plant %s not caught" % p)
    for p in problems[:40]:
        print(p)
    print("RESULT: %s: %d cases, %d sweep worlds, %d cite worlds, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), n_cases, n_sweep, 2 ** len(CITE_KNOBS), caught,
             len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
