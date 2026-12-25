#!/usr/bin/env python3
"""
family_placement.py: derive the placement table the kernel reads from the Constitution's family model
(manifests/family_model.json, CC 3.1), and pin it.

Writes, from the parent's file:
    data/family_placement.json                 the derived table with its source: path, branch, commit, sha256
    crates/ciris-kernel/src/audience_table.rs  the same table as Rust constants (`audience::FAMILIES`, and
                                               `audience::BLIND`, the blind column)
    crates/ciris-kernel/src/signers_table.rs   the signer-rule column as Rust constants (`signers::SIGNER_RULE`),
                                               read by `signers::may_sign`; a cell that is not one of the words the
                                               kernel reads is undecided and fails closed
    crates/ciris-kernel/src/kept_table.rs      the `subject_may_withdraw` column (`withdraws::KEPT`), read by
                                               `withdraws::kept`: a bool, or a per-selector dict; a gap is kept
    crates/ciris-kernel/src/erasure_table.rs   the `erasure_route` column (`erasure::ERASURE_ROUTE`), read by
                                               `erasure::may_erase`: the routes the cell names (purge, dsar, none);
                                               and the `descends_on_withdrawal` column (`erasure::DESCENDS_ON_WITHDRAWAL`:
                                               bytes_and_words, row, nothing; a gap is undecided), read for a withdrawal;
                                               a gap is undecided. Legal hold is no route (CC 2.7.10)

For each family the placement cell gives one of:
    allowed     the placements a row of the family may take: the default (rule `default`: any of
                self_collective, targeted_family, targeted_room, commons, chosen by the emitter for each row,
                CC 3.4.5.1), or the placements the CC table pins (source cc-table, a word or a set of words)
    undecided   the cell is not table data (source code-v61, prose or gap, or no placement word): the kernel
                answers Undecided naming the family, never a default

A re-pin is one command:

    python3 -I tools/family_placement.py path/to/family_model.json --branch B --commit C [--provisional | --final]
        the file is the commit's own (`git show C:manifests/family_model.json > file`), never a checkout's working file;
        without all three nothing is written
The family model's `blind` cell (CC 2.6.1.10) is carried per family as its list of members, or null where the cell
is a gap (its value null) or missing: the kernel reads a gap as the Constitution rules (blind::admits), and the
table says what the source says.

Two patterns that tie on some name (equally many literal segments) are refused: the script writes nothing.

    python3 -I tools/family_placement.py --check [path]   exit 1 if the Rust constant is not the vendored table's,
                                                          or (with a path) the vendored table is not that file's
"""
import hashlib
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "family_placement.json")
RUST = os.path.join(ROOT, "crates", "ciris-kernel", "src", "audience_table.rs")
SIGNERS = os.path.join(ROOT, "crates", "ciris-kernel", "src", "signers_table.rs")
KEPT = os.path.join(ROOT, "crates", "ciris-kernel", "src", "kept_table.rs")
ERASURE = os.path.join(ROOT, "crates", "ciris-kernel", "src", "erasure_table.rs")
PLACEMENTS = ("self_collective", "targeted_family", "targeted_room", "commons", "addressed")
RUST_NAME = {"self_collective": "SelfCollective", "targeted_family": "TargetedFamily",
             "targeted_room": "TargetedRoom", "commons": "Commons", "addressed": "Addressed"}


def opt(argv, name):
    """The value after `--name`, where given."""
    return argv[argv.index(name) + 1] if name in argv else None


def source_path(argv):
    vals = {opt(argv, "--branch"), opt(argv, "--commit")}
    for a in argv[1:]:
        if not a.startswith("--") and a not in vals:
            return os.path.abspath(a)
    for p in (os.path.join(ROOT, "..", "CIRISConstitution", "manifests", "family_model.json"),
              os.path.join(os.path.expanduser("~"), "CIRISConstitution", "manifests", "family_model.json")):
        if os.path.exists(p):
            return os.path.abspath(p)
    sys.exit("family_placement: give the path of the Constitution's manifests/family_model.json")


def git(repo, *args):
    try:
        return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def _placeholder(s):
    return s.startswith("{") and s.endswith("}")


def _match(pattern, name):
    """The number of literal segments by which `pattern` matches `name`, or None (audience.py's rule)."""
    p, n = pattern.split(":"), name.split(":")
    if p[-1] == "*":
        if len(n) < len(p):
            return None
        p, n = p[:-1], n[:len(p) - 1]
    elif len(p) != len(n):
        return None
    lit = 0
    for a, b in zip(p, n):
        if _placeholder(a):
            continue
        if a != b:
            return None
        lit += 1
    return lit


def ties(patterns):
    """Every name two patterns both match on which the most literal matching patterns tie: (name, patterns). For
    each pair, the names that unify the two segment by segment, at every length up to the longer plus two."""
    out = []
    pats = sorted(patterns)
    for i, p in enumerate(pats):
        for q in pats[i + 1:]:
            P, Q = p.split(":"), q.split(":")
            for length in range(1, max(len(P), len(Q)) + 3):
                def seg(X, k):
                    if X[-1] == "*" and k >= len(X) - 1:
                        return "*"
                    return X[k] if k < len(X) else None
                segs = []
                for k in range(length):
                    a, b = seg(P, k), seg(Q, k)
                    if a is None or b is None:
                        segs = None
                        break
                    lit = {x for x in (a, b) if x != "*" and not _placeholder(x)}
                    if len(lit) > 1:
                        segs = None
                        break
                    segs.append(lit.pop() if lit else "zz")
                if segs is None:
                    continue
                name = ":".join(segs)
                if _match(p, name) is None or _match(q, name) is None:
                    continue
                hits = [(_match(f, name), f) for f in pats if _match(f, name) is not None]
                best = max(k for k, _ in hits)
                top = [f for k, f in hits if k == best]
                if len(top) > 1:
                    out.append((name, top))
    return out


def seat_family(row):
    """A ROOM seat family: its rows seat or end a seat a room's body confers (its confers cell is a seat or an
    ending binding the body and the holder, over a room's roster, not the person's own key roster). Only a seat
    offer or unseat of such a family seats keys within a room row's audience (audience.seats_of). The person-level
    families (identity:occurrence and its revocation, roster `self`; self:delegates_to, a selector) never do."""
    c = row.get("confers")
    v = c.get("value") if isinstance(c, dict) else c
    if not isinstance(v, dict):
        return False
    rel = str(v.get("relation", "")).split("|")
    if not (("seat" in rel or "ending" in rel) and "body" in str(v.get("binds", "")) and v.get("roster") != "self"):
        return False
    # a seat of the roster itself admits or removes a key (a joiner, a removed key); a seat of a duty over the room
    # (a `scope`, as the moderator's acceptance) seats a member, never an outsider
    return "roster" if v.get("roster") else "duty"


def follows_of(row):
    """The placement cell's `follows` marker, read: a row of the family is placed at the scope of the row it follows
    (the content a custody row holds, the stream a head heads): "same"; or at that scope or narrower (a duty, the
    permission it attaches to): "narrower". None where the cell carries none."""
    f = row["placement"].get("follows")
    if not f:
        return None
    return "narrower" if "narrower" in f else "same"


def cited_class(row):
    """What a row of the family is when another row cites it, for a follows row's `cites` (the ruling on cites):
    "permission" (its confers cell is a permission: a duty cites the one it attaches to), or None. An owner binding
    (the ownership family, seat.owner_binding) is cited by nothing: it follows nothing and no row follows it."""
    c = row.get("confers")
    v = c.get("value") if isinstance(c, dict) else c
    if not isinstance(v, dict):
        return None
    # a family of kind `Facts` is descriptive and confers nothing (CC 3.3.1, the `consent:scope:{kind}` kind cell at
    # v1.0-rc23-pre12): it is no permission a duty follows, whatever its confers cell names
    k = row.get("kind")
    if (k.get("value") if isinstance(k, dict) else k) == "Facts":
        return None
    return "permission" if "permission" in str(v.get("relation", "")).split("|") else None


def blind_of(row):
    """The members the family blinds (its `blind` cell's value, CC 2.6.1.10), or None where the cell is a gap (value
    null) or missing."""
    b = row.get("blind")
    v = b.get("value") if isinstance(b, dict) else None
    return [str(m) for m in v] if isinstance(v, list) else None


SIGNER_WORDS = ("self", "owner_of_subject", "roster_member(at)", "minter", "steward", "any_registered")
SIGNER_CONDITIONS = ("not_subject",)
WHO_VARIANT = {"self": "SelfKey", "owner_of_subject": "OwnerOfSubject", "roster_member(at)": "RosterMember",
               "minter": "Minter", "steward": "Steward", "any_registered": "AnyRegistered"}


def _signer_word(w):
    """One `who` word as ["word"] or ["seat_role", duty], or None where it is not a word the kernel reads
    (`owner_of_subject(for_key_id)` is `owner_of_subject`: the parenthesis names the payload member that is the subject)."""
    if not isinstance(w, str):
        return None
    if w in SIGNER_WORDS:
        return [w]
    m = re.fullmatch(r"owner_of_subject\(([A-Za-z_]+)\)", w)
    if m:
        return ["owner_of_subject"]
    m = re.fullmatch(r"seat_role\(([^()\s,]+)\)", w)
    return ["seat_role", m.group(1)] if m else None


def signer_of(row):
    """The family's `signer_rule` cell (CC 3.1) as {"who": [words], "via": None | the `delegates_to` arguments,
    "not_subject": bool}, or None where any part is not one the kernel reads (a prose value, a gap, a word, a `via` or a
    condition outside the vocabulary): the kernel answers Undecided for such a family, never a default."""
    c = row.get("signer_rule")
    v = c.get("value") if isinstance(c, dict) else None
    if not isinstance(v, dict):
        return None
    who = v.get("who")
    words = [_signer_word(w) for w in (who if isinstance(who, list) else [who])]
    if not words or any(w is None for w in words):
        return None
    via = v.get("via")
    if via == "none":
        arg = None
    else:
        m = re.fullmatch(r"delegates_to\(([^()]*)\)", via) if isinstance(via, str) else None
        if not m:
            return None
        arg = m.group(1)
    conds = v.get("conditions")
    if not isinstance(conds, list) or any(c not in SIGNER_CONDITIONS for c in conds):
        return None
    return {"who": words, "via": arg, "not_subject": "not_subject" in conds}


def withdraw_of(row):
    """The `subject_may_withdraw` cell (CC 2.4.1.1): True or False (the value), or a per-selector dict as a list of
    [selector, bool] arms in the model's order (`value` a dict), or None where the cell is a gap, missing, or holds
    anything else. A quote-sourced cell's `derived` per-selector dict is not read: its `value` is."""
    c = row.get("subject_may_withdraw")
    v = c.get("value") if isinstance(c, dict) else c
    if isinstance(v, bool):
        return v
    if isinstance(v, dict) and v and all(isinstance(k, str) and isinstance(b, bool) for k, b in v.items()):
        return [[k, b] for k, b in v.items()]
    return None


ROUTE_WORDS = ("purge", "dsar", "none")


def erasure_of(row):
    """The `erasure_route` cell (CC 4.5.3) as the sorted routes it names, from the leading word of its value (or of each
    item of a list value): a subset of ["dsar", "none", "purge"], or None where the value is a gap, missing, or any
    item leads with another word. `none` stands alone. `legal_hold` in a value's text is no route: it is a freeze the
    routes read (CC 2.7.10)."""
    c = row.get("erasure_route")
    v = c.get("value") if isinstance(c, dict) else None
    items = v if isinstance(v, list) else [v] if isinstance(v, str) else []
    words = set()
    for it in items:
        m = re.match(r"(purge|dsar|none)\b", it.strip()) if isinstance(it, str) else None
        if not m:
            return None
        words.add(m.group(1))
    if not words or ("none" in words and len(words) > 1):
        return None
    return sorted(words)


DESCENT_WORDS = ("bytes_and_words", "row", "nothing")
DESCENT_VARIANT = {"bytes_and_words": "BytesAndWords", "row": "Row", "nothing": "Nothing"}


def descent_of(row):
    """The `descends_on_withdrawal` cell (CC 6.1.5 N5): what a holder other than the signer drops when a row of the family
    is withdrawn: "bytes_and_words" (its bytes-plane objects, the statement kept), "row" (the whole row, its disclosures
    with it), "nothing"; None where the cell is a gap, missing or any other value (undecided: the kernel refuses)."""
    c = row.get("descends_on_withdrawal")
    v = c.get("value") if isinstance(c, dict) else None
    return v if v in DESCENT_WORDS else None


def placement_of(row):
    """(allowed placements, None) or (None, why it is undecided)."""
    p = row["placement"]
    v, src = p.get("value"), p.get("source")
    if p.get("rule") == "default":
        return list(PLACEMENTS[:4]), None
    words = v if isinstance(v, list) else [v] if isinstance(v, str) else []
    if src == "cc-table" and words and all(w in PLACEMENTS for w in words):
        return [w for w in PLACEMENTS if w in words], None
    return None, "%s: %s" % (src, v if v is not None else "no placement")


def derive(path):
    raw = open(path, "rb").read()
    model = json.loads(raw)
    repo = os.path.dirname(os.path.dirname(path))
    fams = []
    for row in model["rows"]:
        allowed, why = placement_of(row)
        fams.append({"family": row["family"], "allowed": allowed, "undecided": why, "seat": seat_family(row),
                     "cited_as": cited_class(row),
                     "follows": follows_of(row) if allowed is not None else None,
                     "follows_text": row["placement"].get("follows") if allowed is not None else None,
                     "blind": blind_of(row), "signer": signer_of(row),
                     "withdraw": withdraw_of(row), "erasure": erasure_of(row),
                     "descends": descent_of(row)})
    fams.sort(key=lambda f: f["family"])
    tied = ties([f["family"] for f in fams])
    if tied:
        sys.exit("family_placement: family patterns tie, so a name would decide nothing: %s" % tied[:5])
    meta = model["_meta"]["placement"]
    return {
        "_source": {"repository": "CIRISConstitution", "path": "manifests/family_model.json",
                    "branch": opt(sys.argv, "--branch") or git(repo, "rev-parse", "--abbrev-ref", "HEAD"),
                    "commit": opt(sys.argv, "--commit") or git(repo, "rev-parse", "HEAD"),
                    "sha256": hashlib.sha256(raw).hexdigest(), "families": len(fams),
                    "on_the_default": sum(f["allowed"] == list(PLACEMENTS[:4]) and f["undecided"] is None
                                          and _is_default(model, f["family"]) for f in fams),
                    "pinned_by_the_table": sum(f["allowed"] is not None and not _is_default(model, f["family"])
                                               for f in fams),
                    "undecided": sum(f["undecided"] is not None for f in fams)},
        "placements": list(PLACEMENTS),
        "default": meta["default"],
        "scopes": meta["scopes"],
        "reach": meta["reach"],
        "copy": meta["copy"],
        "families": fams,
    }


def _is_default(model, fam):
    return any(r["family"] == fam and r["placement"].get("rule") == "default" for r in model["rows"])


def rust(table):
    s = table["_source"]
    out = ["// @generated by tools/family_placement.py from the Constitution's manifests/family_model.json",
           "// (branch %s, commit %s, sha256 %s%s). Do not edit: re-pin with that script."
           % (s["branch"], s["commit"], s["sha256"], ", provisional" if s.get("provisional") else ""),
           "",
           "use super::{Blind, FamilyPlacement, Follows, Placement};",
           "",
           "/// The family model's sha256, the pin of [`FAMILIES`].",
           "pub const FAMILY_MODEL_SHA256: &str = \"%s\";" % s["sha256"],
           "",
           "/// The cohort scope a row states, with the placement it is (the table's `scopes`, CC 5.2), and `addressed`.",
           "pub const SCOPES: &[(&str, Placement)] = &["]
    for sc in table["scopes"]:
        for c in sc["cohort_scope"]:
            if not any(l.startswith("    (%s," % json.dumps(c)) for l in out):
                out.append("    (%s, Placement::%s)," % (json.dumps(c), RUST_NAME[sc["placement"]]))
    out += ["    (\"addressed\", Placement::Addressed),", "];", "",
           "/// Every family of the family model with its placement cell: the placements its rows may take, or undecided",
           "/// (the cell is not table data). Sorted by family pattern.",
           "pub const FAMILIES: &[(&str, FamilyPlacement)] = &["]
    for f in table["families"]:
        if f["allowed"] is None:
            out.append("    (%s, FamilyPlacement::Undecided)," % json.dumps(f["family"]))
        else:
            ps = ", ".join("Placement::" + RUST_NAME[p] for p in f["allowed"])
            out.append("    (%s, FamilyPlacement::Allowed(&[%s]))," % (json.dumps(f["family"]), ps))
    out.append("];")
    out += ["", "/// Every family of the family model with its `blind` cell (CC 2.6.1.10): the members a row of the family may not",
            "/// carry in clear, or undecided (the cell is a gap). Sorted by family pattern.",
            "pub const BLIND: &[(&str, Blind)] = &["]
    for f in table["families"]:
        if f.get("blind") is None:
            out.append("    (%s, Blind::Undecided)," % json.dumps(f["family"]))
        else:
            out.append("    (%s, Blind::Members(&[%s]))," % (json.dumps(f["family"]),
                                                              ", ".join(json.dumps(m) for m in f["blind"])))
    out.append("];")
    out += ["", "/// The ROOM seat families: the only ones whose seat offers and unseats over a room put their `to` within the",
            "/// row's audience ([`super::seats_of`]). Person-level families (a person's own key roster) never do.",
            "pub const SEAT_FAMILIES: &[&str] = &["]
    out += ["    %s," % json.dumps(f["family"]) for f in table["families"] if f.get("seat")]
    out.append("];")
    out += ["", "/// The families whose rows are placed at the scope of the row they follow ([`super::follow`]): `Same` (the",
            "/// content's or the stream's scope) or `Narrower` (a permission's scope, or narrower).",
            "pub const FOLLOWS: &[(&str, Follows)] = &["]
    out += ["    (%s, Follows::%s)," % (json.dumps(f["family"]), "Narrower" if f["follows"] == "narrower" else "Same")
            for f in table["families"] if f.get("follows")]
    out.append("];")
    for cls, name, what in (("permission", "PERMISSION_FAMILIES", "a permission (a duty cites the one it attaches to)"),):
        out += ["", "/// The families whose rows are %s." % what, "pub const %s: &[&str] = &[" % name]
        out += ["    %s," % json.dumps(f["family"]) for f in table["families"] if f.get("cited_as") == cls]
        out.append("];")
    out += ["", "/// The room seat families that seat a DUTY over the room, not the roster itself: their offers seat a member at",
            "/// the row's own head, never an outsider, so only such keys are within the row's audience.",
            "pub const DUTY_SEAT_FAMILIES: &[&str] = &["]
    out += ["    %s," % json.dumps(f["family"]) for f in table["families"] if f.get("seat") == "duty"]
    out.append("];")
    return "\n".join(out) + "\n"


def rust_signers(table):
    """signers_table.rs: the signer-rule column, `signers::SIGNER_RULE` (a child module of `signers`, which defines the
    types it names)."""
    s = table["_source"]
    out = ["// @generated by tools/family_placement.py from the Constitution's manifests/family_model.json",
           "// (branch %s, commit %s, sha256 %s%s). Do not edit: re-pin with that script."
           % (s["branch"], s["commit"], s["sha256"], ", provisional" if s.get("provisional") else ""),
           "",
           "use super::{SignerCell, SignerRule, Via, Who};",
           "",
           "/// Every family of the family model with its `signer_rule` cell (CC 3.1): who may sign a row of the family, or",
           "/// undecided (the cell is prose, a gap, or uses a word the kernel does not read). Sorted by family pattern.",
           "pub const SIGNER_RULE: &[(&str, SignerCell)] = &["]
    for f in table["families"]:
        g = f.get("signer")
        if g is None:
            out.append("    (%s, SignerCell::Undecided)," % json.dumps(f["family"]))
            continue
        who = ", ".join("Who::SeatRole(%s)" % json.dumps(w[1]) if w[0] == "seat_role" else
                        "Who::" + WHO_VARIANT[w[0]] for w in g["who"])
        via = "Via::DelegatesTo(%s)" % json.dumps(g["via"]) if g["via"] is not None else "Via::None"
        out.append("    (%s, SignerCell::Rule(SignerRule { who: &[%s], via: %s, not_subject: %s }))," % (
            json.dumps(f["family"]), who, via, "true" if g["not_subject"] else "false"))
    out.append("];")
    return "\n".join(out) + "\n"


def rust_kept(table):
    """kept_table.rs: the `subject_may_withdraw` column, `withdraws::KEPT` (a child module of `withdraws`)."""
    s = table["_source"]
    out = ["// @generated by tools/family_placement.py from the Constitution's manifests/family_model.json",
           "// (branch %s, commit %s, sha256 %s%s). Do not edit: re-pin with that script."
           % (s["branch"], s["commit"], s["sha256"], ", provisional" if s.get("provisional") else ""),
           "",
           "use super::WithdrawCell;",
           "",
           "/// Every family of the family model with its `subject_may_withdraw` cell (CC 2.4.1.1): whether a named party's",
           "/// withdrawal reaches a row of the family (`May`), never does (`Barred`: the kept list), does by selector, or is",
           "/// undecided (a gap): [`super::kept`] reads it, and a gap is kept. Sorted by family pattern.",
           "pub const KEPT: &[(&str, WithdrawCell)] = &["]
    for f in table["families"]:
        w = f.get("withdraw")
        if w is None:
            cell = "WithdrawCell::Undecided"
        elif isinstance(w, bool):
            cell = "WithdrawCell::May" if w else "WithdrawCell::Barred"
        else:
            cell = "WithdrawCell::PerSelector(&[%s])" % ", ".join("(%s, %s)" % (json.dumps(k), "true" if b else "false")
                                                                 for k, b in w)
        out.append("    (%s, %s)," % (json.dumps(f["family"]), cell))
    out.append("];")
    return "\n".join(out) + "\n"


ROUTE_VARIANT = {("purge",): "Purge", ("dsar",): "Dsar", ("dsar", "purge"): "Both", ("none",): "Nothing"}


def rust_erasure(table):
    """erasure_table.rs: the `erasure_route` column, `erasure::ERASURE_ROUTE` (a child module of `erasure`)."""
    s = table["_source"]
    out = ["// @generated by tools/family_placement.py from the Constitution's manifests/family_model.json",
           "// (branch %s, commit %s, sha256 %s%s). Do not edit: re-pin with that script."
           % (s["branch"], s["commit"], s["sha256"], ", provisional" if s.get("provisional") else ""),
           "",
           "use super::{Descent, Route};",
           "",
           "/// Every family of the family model with its `erasure_route` cell (CC 4.5.3): the routes by which a row of the",
           "/// family is erased, or undecided (a gap, or a value outside the vocabulary). Legal hold is no route. Sorted by",
           "/// family pattern.",
           "pub const ERASURE_ROUTE: &[(&str, Route)] = &["]
    for f in table["families"]:
        e = f.get("erasure")
        out.append("    (%s, Route::%s)," % (json.dumps(f["family"]), ROUTE_VARIANT[tuple(e)] if e else "Undecided"))
    out.append("];")
    out += ["", "/// Every family of the family model with its `descends_on_withdrawal` cell (CC 6.1.5 N5): what a holder other than",
            "/// the signer drops when a row of the family is withdrawn, or undecided (a gap, or a value outside the vocabulary:",
            "/// the kernel refuses, fail closed). Independent of the route. Sorted by family pattern.",
            "pub const DESCENDS_ON_WITHDRAWAL: &[(&str, Descent)] = &["]
    for f in table["families"]:
        d = f.get("descends")
        out.append("    (%s, Descent::%s)," % (json.dumps(f["family"]), DESCENT_VARIANT[d] if d else "Undecided"))
    out.append("];")
    return "\n".join(out) + "\n"


def main():
    if "--check" in sys.argv:
        # the Rust constant is the vendored table's; with a source path given, the table is that file's too
        table = json.load(open(DATA, encoding="utf-8"))
        bad = [] if open(RUST).read() == rust(table) else [RUST]
        if not os.path.exists(SIGNERS) or open(SIGNERS).read() != rust_signers(table):
            bad.append(SIGNERS)
        for p, fn in ((KEPT, rust_kept), (ERASURE, rust_erasure)):
            if not os.path.exists(p) or open(p).read() != fn(table):
                bad.append(p)
        if any(not a.startswith("--") and a not in {opt(sys.argv, "--branch"), opt(sys.argv, "--commit")}
               for a in sys.argv[1:]):
            fresh = derive(source_path(sys.argv))
            fresh["_source"]["provisional"] = table["_source"].get("provisional", False)
            if json.dumps(fresh, indent=1, ensure_ascii=False) + "\n" != open(DATA, encoding="utf-8").read():
                bad.append(DATA)
        for p in bad:
            print("family_placement: out of date: %s" % os.path.relpath(p, ROOT))
        print("family_placement: %s" % ("ok" if not bad else "%d out of date" % len(bad)))
        return 1 if bad else 0
    # a re-pin names its source, branch and commit: a checkout's working file may hold edits its commit does not
    named = [a for a in sys.argv[1:] if not a.startswith("--") and a not in {opt(sys.argv, "--branch"), opt(sys.argv, "--commit")}]
    if len(named) != 1 or not opt(sys.argv, "--branch") or not opt(sys.argv, "--commit"):
        print(__doc__.strip())
        print("family_placement: nothing written: give the file, --branch and --commit")
        return 2
    path = source_path(sys.argv)
    table = derive(path)
    table["_source"]["provisional"] = "--provisional" in sys.argv or (
        os.path.exists(DATA) and json.load(open(DATA)).get("_source", {}).get("provisional", False)
        and "--final" not in sys.argv)
    text = json.dumps(table, indent=1, ensure_ascii=False) + "\n"
    rs = rust(table)
    open(DATA, "w", newline="\n").write(text)
    open(RUST, "w", newline="\n").write(rs)
    open(SIGNERS, "w", newline="\n").write(rust_signers(table))
    open(KEPT, "w", newline="\n").write(rust_kept(table))
    open(ERASURE, "w", newline="\n").write(rust_erasure(table))
    s = table["_source"]
    print("family_placement: %d families (%d on the default, %d pinned by the table, %d undecided) from %s at %s, "
          "sha256 %s" % (s["families"], s["on_the_default"], s["pinned_by_the_table"], s["undecided"], s["branch"],
                         s["commit"], s["sha256"][:16]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
