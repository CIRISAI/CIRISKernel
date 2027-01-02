# "Every act in every shape", second version, written at the level of the wire. The checks' scenes are in a short form: an admission that the joiner
# signs, which seat.present() expands into ONE shape (a proposal, the joiner's acceptance, and the admission naming it, the signature left on it).
# Here each admission of a room is written out in each of its shapes and present() leaves it alone. Shapes:
#   A        policy cosigned_act: the joiner's signature on the admission is the consent, no proposal, no acceptance
#   B        policy community_invite: a proposal to each joiner, each one's acceptance answering it, the admission names them; no joiner signs it
#   A/via, B/via      and a key's own word that the admission names is in its past through another row
#   B/leave_a, A/leave_r, B/leave_r    and a key's withdrawal of the offer that seats it is a withdrawal of its acceptance, or a resignation
#
#     python3 -I check_shapes.py [--list]      exit 1 on any difference, on a row of the tables that no shape names and data/shapes_owed.tsv does not hold,
#                                              and on a row of that list that a shape names now (the list may only shrink; 1.0 wants it empty)
#     python3 -I check_shapes.py --write-owed  write that list from what no shape names today
#
# A first version: three checks, one act at a time, the answers each check already asks. A difference is a finding, or the two shapes are not one act;
# which of the two is settled by reading, never by leaving the case out without a word.
import os, sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_key_person as KP, check_key_kind as KK, check_agent_seat as AS, check_room_keys as CR, check_acts as AC, check_recall as RC, check_delegation as DG, check_duty_seats as DS, check_agent_removal as AR, check_trust_rows as TRR, check_lone_acts as LA, check_roster_merge as RM, check_charter as CH_, check_regime as RG
ST, CK, ELW = KP.ST, KP.CK, KP.ELW
ROSTER = ("member", "agent")
_present = ST.present


def present(rows):
    """seat.present, a row marked `asis` left as it is written (and so read by its own shape)."""
    hid = {r["id"] for r in rows if r.get("asis")}
    out = _present([dict(r, kind="asis_offer") if r["id"] in hid else r for r in rows])
    return [dict(r, kind="offer") if r["id"] in hid else r for r in out]


ST.present = present


def room_rows(rows):
    by = {r["id"]: r for r in rows}
    return by, {r["id"] for r in rows if r["kind"] == "offer" and r.get("obj") == r["id"] and ST.kind_of(by, r["id"]) in ("community", "family")}


def admissions(rows):
    """The admissions of a room in the short form: counted offers of a roster seat whose joiners all sign them, naming no acceptance."""
    by, rooms = room_rows(rows)
    for r in rows:
        if r["kind"] == "offer" and r.get("conf") == "group" and r.get("obj") in rooms and r.get("scope") in ROSTER and r["id"] != r["obj"] \
                and r.get("policy") == "community_invite" and ST.kind_of(by, r["obj"]) == "community" \
                and all(k in r.get("cosigners", ()) and k != r["signer"] for k in r.get("to", ())) and r.get("to") \
                and not any(by.get(i, {}).get("kind") == "accept" for i in r.get("names", ())):
            yield r


def shape_A(rows):
    ids = {r["id"] for r in admissions(rows)}
    return [dict(r, policy="cosigned_act", asis=True) if r["id"] in ids else r for r in rows], len(ids)


def shape_B(rows):
    ad = {r["id"]: r for r in admissions(rows)}; out = []
    for r in rows:
        if r["id"] in ad:
            head = tuple(r.get("head") or ()) or (r["obj"],); rest = tuple(i for i in r["names"] if i not in head); ys = []
            for k in r["to"]:
                p = ST.proposal("p_%s_%s" % (r["id"], k), r["signer"], k, r["obj"], head, ST.PROPOSAL_MAX_SECONDS, asserted_at=0, names=rest)
                y = dict(ST.accept("y_%s_%s" % (r["id"], k), k, None, (p["id"],), scope=r["scope"], obj=r["obj"]), answers=p["id"])
                out += [p, y]; ys.append(y["id"])
            r = dict(r, cosigners=tuple(k for k in r["cosigners"] if k not in r["to"]), names=tuple(r["names"]) + tuple(ys), asis=True)
            if r.get("asserted_at") is None: r["asserted_at"] = 1
        out.append(r)
    return out, len(ad)


def via(rows):
    by, rooms = room_rows(rows); out, n = [], 0
    for r in rows:
        if r["kind"] in ("offer", "proposal") and r.get("obj") in rooms and r["id"] != r.get("obj"):
            words = [i for i in r.get("names", ()) if i in by and ST.word_of(by[i]) is not None]
            if words:
                t = CK.row("note_" + r["id"], "note", r["signer"], tuple(words)); out.append(t); n += 1
                r = dict(r, names=tuple(i for i in r["names"] if i not in words) + (t["id"],))
        out.append(r)
    return out, n


def past_of(by, i):
    seen, todo = set(), list(by[i].get("names", ()))
    while todo:
        x = todo.pop()
        if x in by and x not in seen: seen.add(x); todo += list(by[x].get("names", ()))
    return seen


def own_leaves(rows):
    by, rooms = room_rows(rows)
    for w in rows:
        t = by.get(w.get("target")) if w["kind"] == "withdraw" else None
        if t is not None and t["kind"] == "offer" and t.get("obj") in rooms and t["id"] != t["obj"] and w["signer"] in t.get("to", ()) \
                and w.get("scope") is None and t.get("scope") in ROSTER:
            yield w, t


def one_seat(rows, w, t):
    """The key that leaves holds one roster seat of the room. A resignation ends every seat it holds, a withdrawal of an offer that one seat, so
    with two seats they are two acts and no two shapes of one."""
    return sum(1 for r in rows if r["kind"] == "offer" and r.get("obj") == t["obj"] and r.get("scope") in ROSTER and w["signer"] in r.get("to", ())) == 1


def leave_r(rows):
    by, _ = room_rows(rows); ls = {w["id"]: t for w, t in own_leaves(rows) if one_seat(rows, w, t)}; out = []
    for r in rows:
        if r["id"] in ls:
            obj = ls[r["id"]]["obj"]; P = past_of(by, r["id"])
            ch = [i for i in P if i == obj or ST.change(by[i], obj, by)]          # the newest counted changes of the room in its own past
            head = tuple(sorted(i for i in ch if not any(i in past_of(by, j) for j in ch if j != i)))
            r = ST.resignation(r["id"], r["signer"], obj, head, tuple(r.get("names", ())))
        out.append(r)
    return out, len(ls)


def leave_a(rows):
    ls = {w["id"]: t for w, t in own_leaves(rows)}; ids = {r["id"] for r in rows}; n = 0; out = []
    for r in rows:
        y = "y_%s_%s" % (ls[r["id"]]["id"], r["signer"]) if r["id"] in ls else None
        if y in ids: r = ST.withdraw(r["id"], r["signer"], y, tuple(r.get("names", ()))); n += 1
        out.append(r)
    return out, n


DYN = {}     # the rows of the tables that a shape exercised in the scenes it rewrote (a shape of a fixed act is named by what the scenes ask of it)


def fixed_acts(rows):
    """(row id, act, policy) of each counted row of a FIXED act (the table lists one policy and the row states it): the act and its one policy, as the tables write them."""
    by = {r["id"]: r for r in rows}; out = []
    for r in rows:
        a = ST.act_of(r, by, r.get("obj") is not None and r.get("obj") not in by) if r["kind"] in ("offer", "unseat") else None
        rule = ST.policy_for(*a) if a else None
        if rule and rule[1] == "fixed" and r.get("policy") == rule[0][0]: out.append((r["id"], a, rule[0][0]))
    return out


# Acts whose row the model reads by the policy word it STATES, not by its shape: dropping the word changes the answer. Reported as findings (FINDINGS.md of this check's page,
# ROW_SHAPE.md): shape N leaves them out and shape N! drops the word from them only, and the check requires that it still DIFFERS (a difference mended is a line to take off here).
WORD_READ = {("admit", "key", "self"), ("admit", "key", "voice"), ("election_seating", "moderate", "community")}


def shape_Nbang(rows):
    fx = {i for i, a, p in fixed_acts(rows) if a in WORD_READ}
    return [{k: v for k, v in r.items() if k != "policy"} if r["id"] in fx else r for r in rows], len(fx)


def shape_N(rows):
    """Shape N: a counted row of a fixed act states no policy (CC 4.5.13 and the acts table: a fixed act states none or its own). Each such row of the scene is written
    without the word; the rows it exercised are kept in DYN."""
    fx = {i: (a, p) for i, a, p in fixed_acts(rows) if a not in WORD_READ}
    for a, p in fx.values(): DYN.setdefault("N", set()).update({("act",) + a, ("policy",) + a + (p,)})
    return [{k: v for k, v in r.items() if k != "policy"} if r["id"] in fx else r for r in rows], len(fx)


def shape_W(rows):
    """Shape W: a counted row of a fixed act is written as the table writes it: it states its act's one policy, and the row stays as it is (present() expands only the admissions of the roster seats, and leaves these alone)."""
    fx = {i: (a, p) for i, a, p in fixed_acts(rows)}
    for a, p in fx.values(): DYN.setdefault("W", set()).update({("act",) + a, ("policy",) + a + (p,)})
    return list(rows), len(fx)


def then(f, g):
    def h(rows):
        a, n = f(rows); b, m = g(a)
        return b, (n if m else 0)
    return h


# ---- the shapes, drawn from the pinned tables ------------------------------------------------------------------------------------------------
# The list of shapes is not written here. It is drawn from data/governance_policy_acts.tsv: an admission that the act's row lets take more than one policy
# (choice `row`) has one shape for each policy the row lists, and the rewrite of a policy is the one entry of POLICY_SHAPE below. A policy of such a row that
# POLICY_SHAPE does not hold is a shape nobody wrote: an error. The shapes built on those (a word through another row, a leaving) are drawn on each of them.
# What a shape names is then every row of the tables it exercises (`tokens`), and a row of the tables that no shape names is an error (`uncovered`).
POLICY_SHAPE = {"cosigned_act": ("A", shape_A), "community_invite": ("B", shape_B)}
SHAPE_ACT = ("admit", ROSTER, "community")          # the act, the scopes and the room kind the rewrites above read (admissions())
LEAVE_FAMILY = ("membership:{stage}", ("membership-change", "membership-reply"))   # the rows a leaving withdraws, resigns or answers


def root():
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def acts_rows():
    return ST.acts_rows(os.path.join(root(), "data", "governance_policy_acts.tsv"))


def family_rows():
    import json
    return {r["family"]: r for r in json.load(open(os.path.join(root(), "data", "family_model.json"), encoding="utf-8"))["rows"]}


def policies_of(cell):
    return [p for p in cell.replace("&", "|").split("|") if p]


def universe(acts=None, fams=None):
    """Every row of the tables a shape may name, as tokens: ("act", act, scope, kind), ("policy", act, scope, kind, policy), ("family", family) for each family
    an act signs (the `families` cell), and ("member", family, name) for each rule and each member of that family's body."""
    acts = acts_rows() if acts is None else acts
    fams = family_rows() if fams is None else fams
    out = set()
    for r in acts:
        a = (r["act"], r["scope"], r["community_kind"])
        out.add(("act",) + a)
        for p in policies_of(r["policy"]): out.add(("policy",) + a + (p,))
        for f in r["families"].split("|"):
            if f in ("", "\u2014"): continue
            out.add(("family", f))
            body = ((fams.get(f) or {}).get("body") or {}).get("value") or {}
            for m in body.get("rules") or (): out.add(("member", f, m))
            for m in body.get("members") or (): out.add(("member", f, m["member"]))
    return out


def drawn_shapes(acts=None):
    """(the shapes, the errors): the base shapes drawn from the acts table, and on each of them the shapes built on it. `tokens` maps a shape to the rows of the
    tables it names."""
    acts = acts_rows() if acts is None else acts
    errors, base, tokens = [], [], {}
    for r in acts:
        if r["act"] != SHAPE_ACT[0] or r["scope"] not in SHAPE_ACT[1] or r["community_kind"] != SHAPE_ACT[2] or r["choice"] != "row": continue
        for p in policies_of(r["policy"]):
            if p not in POLICY_SHAPE:
                errors.append("the act row %s/%s/%s lists the policy %s and no shape is written for it" % (r["act"], r["scope"], r["community_kind"], p)); continue
            name, f = POLICY_SHAPE[p]
            if name not in [b[0] for b in base]: base.append((name, f))
            t = tokens.setdefault(name, set())
            t.add(("act", r["act"], r["scope"], r["community_kind"])); t.add(("policy", r["act"], r["scope"], r["community_kind"], p))
            t.add(("family", LEAVE_FAMILY[0]))
            for m in LEAVE_FAMILY[1]: t.add(("member", LEAVE_FAMILY[0], m))
    shapes = list(base) + [("W", shape_W), ("N", shape_N)]   # (N! is run apart: it is expected to differ)
    built = dict(tokens)
    built["W"] = set(); built["N"] = set()
    for name, f in base:
        shapes.append((name + "/via", then(f, via))); built[name + "/via"] = tokens[name]
    for name, f in base:
        if name == "B": shapes.append(("B/leave_a", then(f, leave_a))); built["B/leave_a"] = tokens[name]
        shapes.append((name + "/leave_r", then(f, leave_r))); built[name + "/leave_r"] = tokens[name]
    return shapes, built, errors


def uncovered(built, acts=None, fams=None):
    named = set().union(*built.values()) if built else set()
    return sorted(universe(acts, fams) - named)


SHAPES, TOKENS, SHAPE_ERRORS = drawn_shapes()


def sets():
    KP.apply_one_head()
    yield "key_person, counts in a room", [(c[0], c[1], lambda rows, c=c: ST.stands(CK.concluded(CK.kept(list(ELW.opened(rows))), c[4]), c[2]), c[3]) for c in KP.R74_CASES]
    yield "key_kind, places", [(n, rows, lambda r, w=w: dict(KK.place_view(r, False, w)), dict(w)) for n, rows, w in KK.PLACE_CASES if not any(a == "owner" for a, _ in w)]
    # whether a counted row concludes under the acts table (check_acts.py: every act of the table, in the policies the table lets it take), the answer bound to the table alone
    yield "acts, a row concludes", [(c[0], c[1], lambda rows, rid=c[2]: AC.concludes(rows, rid, True), c[3]) for c in AC.CONCLUDE] + \
                                   [(c[0], c[1], lambda rows, rid=c[2]: AC.concludes(rows, rid, True), c[3]) for c in AC.CONCLUDE_Q4]
    # the answers of the checks that ask a list of questions of one scene (check_recall, check_delegation, check_duty_seats), and check_agent_removal's (conclusions, roster, windows)
    yield "recall", [(n, rows, lambda r, asks=asks: RC.answers(r, asks), [w for _, _, w in asks]) for n, rows, asks in RC.CASES]
    yield "delegation", [(n, rows, lambda r, asks=asks: DG.answers(r, asks), [w for _, _, w in asks]) for n, rows, asks in DG.CASES]
    yield "duty_seats", [(n, rows, lambda r, asks=asks, tab=tab: DS.answers(r, asks, tab), [w for _, _, w in asks]) for n, rows, asks, tab in DS.CASES]
    yield "agent_removal", [(n, rows, lambda r, concl=concl, wins=wins: AR.answers(r, concl, wins), (concl, roster, wins)) for n, rows, concl, roster, wins in AR.CASES]
    # the licence seats (check_trust_rows: the licence read for a reader), the lone acts of a duty holder (check_lone_acts), the rosters and their merges (check_roster_merge): the answer of
    # the short form is the answer asked of the rewrite
    yield "trust_rows", [(c[0], c[1], lambda r, c=c: TRR.answers((c[0], r) + tuple(c[2:])), TRR.answers(c)) for c in TRR.CASES]
    yield "lone_acts", [(c[0], c[1], lambda r, c=c: LA.answer(r, c[2], c[3] if len(c) > 3 else {}), LA.answer(c[1], c[2], c[3] if len(c) > 3 else {})) for c in LA.CASES]
    yield "roster_merge", [(c[0], c[1], lambda r, c=c: RM.answer(r, *c[2:]), RM.want(*c[3:])) for c in RM.CASES]
    # the charters of an affiliation (check_charter: what is declared, which licence is honoured, which countersignature stands), and the roster a change of protocol leaves (check_regime)
    yield "charter, declared", [(c[0], c[1], lambda r, c=c: CH_.declared_answers((c[0], r) + tuple(c[2:])), CH_.declared_answers(c)) for c in CH_.DECLARED]
    yield "charter, licences", [(c[0], c[1], lambda r, c=c: CH_.licence_answers((c[0], r) + tuple(c[2:])), CH_.licence_answers(c)) for c in CH_.LICENCES]
    yield "charter, countersign", [(c[0], c[1], lambda r, c=c: CH_.countersign_answers((c[0], r) + tuple(c[2:])), CH_.countersign_answers(c)) for c in CH_.COUNTERSIGN]
    yield "regime", [(c[0], c[1], lambda r, c=c: RG.roster(r, c[2]), RG.roster(c[1], c[2])) for c in RG.CASES]
    yield "agent_seat", [(c[0], c[1], lambda rows, c=c: AS.answers((c[0], rows) + tuple(c[2:])), AS.want(c)) for c in AS.CASES]


def coverage_report(full):
    """Print what the shapes name of the tables. Returns the number of problems: each policy with no shape, each shape that rewrote nothing in the scenes
    (RAN, filled by the run), and each row of the tables that no shape names (grouped, and listed with --list)."""
    bad = len(SHAPE_ERRORS)
    for e in SHAPE_ERRORS: print("     ERROR", e)
    for shape, _ in SHAPES:
        if not RAN.get(shape): print("     ERROR the shape %s rewrote no case in any scene: what it names is not exercised" % shape); bad += 1
    left = uncovered(dict(TOKENS, W=DYN.get("W", set()), N=DYN.get("N", set())))
    # rows no shape can name, with the reason beside each (data/shapes_exceptions.tsv): a row there that the tables do not hold, or that a shape names now, is a problem
    exc_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "shapes_exceptions.tsv")
    exc = {}
    if os.path.exists(exc_path):
        for x in open(exc_path):
            if x.strip() and not x.startswith("#"):
                cells = x.rstrip("\n").split("\t"); exc[tuple(cells[:-1])] = cells[-1]
    uni0 = universe()
    for t in sorted(exc):
        if t not in uni0: print("     ERROR an exception for a row the tables do not hold:", " / ".join(t)); bad += 1
        elif t not in left: print("     ERROR an exception for a row a shape names now:", " / ".join(t)); bad += 1
        elif not exc[t].strip(): print("     ERROR an exception with no reason:", " / ".join(t)); bad += 1
    left = [t for t in left if t not in exc]
    by = {}
    for t in left: by.setdefault(t[0], []).append(t)
    uni = universe()
    print("the tables name %d rows (%d acts, %d act-and-policy pairs, %d families, %d members of families); the shapes name %d of them; %d are named by no shape:" % (
        len(uni), sum(1 for t in uni if t[0] == "act"), sum(1 for t in uni if t[0] == "policy"), sum(1 for t in uni if t[0] == "family"),
        sum(1 for t in uni if t[0] == "member"), len(uni) - len(left), len(left)))
    for k in ("act", "policy", "family", "member"): print("     no shape names %3d of kind %s" % (len(by.get(k, ())), k))
    if full:
        for t in left: print("     ERROR not named:", " / ".join(t))
    elif left: print("     (--list prints each of them)")
    # The rows owed: data/shapes_owed.tsv lists each row of the tables that no shape names yet. The list may only shrink: a row named by no shape
    # that the list does not hold is a problem (a new row of the tables came without a shape), and so is a row of the list that a shape now names
    # (take it off the list). The freeze of 1.0 wants the list empty (ROADMAP.md, "the scenes are exhaustive"); until then the count is printed.
    owed_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "shapes_owed.tsv")
    if "--write-owed" in sys.argv:
        with open(owed_path, "w") as f:
            f.write("# rows of the tables that no shape of check_shapes.py names yet; written by check_shapes.py --write-owed; the list may only shrink\n")
            for t in sorted(left): f.write("\t".join(t) + "\n")
    owed = set()
    if os.path.exists(owed_path):
        owed = {tuple(x.rstrip("\n").split("\t")) for x in open(owed_path) if x.strip() and not x.startswith("#")}
    new = sorted(set(left) - owed); stale = sorted(owed - set(left))
    for t in new: print("     ERROR named by no shape and not on the list of rows owed:", " / ".join(t))
    for t in stale: print("     ERROR on the list of rows owed, and a shape names it now (take it off data/shapes_owed.tsv):", " / ".join(t))
    print("     rows owed (data/shapes_owed.tsv): %d; the freeze of 1.0 wants 0" % len(owed))
    bad += len(new) + len(stale)
    planted = uncovered(TOKENS, [dict(act="planted", scope="x", community_kind="community", policy="p_new", choice="fixed", families="planted:{row}")])
    if ("policy", "planted", "x", "community", "p_new") not in planted or ("family", "planted:{row}") not in planted:
        print("     ERROR a row planted in the tables is not reported"); bad += 1
    else: print("     a row planted in the tables is reported as named by no shape (the check sees a new row)")
    return bad


RAN = {}

if __name__ == "__main__":
    t0 = time.time(); total = nd = 0
    for title, cases in sets():
        for shape, f in SHAPES:
            ran = same = 0; diff = []
            for name, rows, ask, want in cases:
                try: r2, n = f(list(rows))
                except Exception as e: diff.append((name, "REWRITE FAILED %r" % (e,))); continue
                if not n: continue
                ran += 1
                try: got = ask(r2)
                except Exception as e: got = "ERROR %r" % (e,)
                if got == want: same += 1
                else:
                    if isinstance(want, dict) and isinstance(got, dict): got = {k: (got.get(k), v) for k, v in want.items() if got.get(k) != v}
                    elif isinstance(want, tuple) and isinstance(got, tuple): got = [(g, w) for g, w in zip(got, want) if g != w]
                    diff.append((name, got))
            total += ran; nd += len(diff); RAN[shape] = RAN.get(shape, 0) + ran
            if ran or diff: print("%-30s %-10s %3d rewritten, %3d the same, %d differ" % (title, shape, ran, same, len(diff)), flush=True)
            for n, g in diff[:8]: print("     DIFF", n[:170], "| (got, wanted)", str(g)[:260], flush=True)
    dropped = {}
    for title, cases in sets():
        for name, rows, ask, want in cases:
            r2, n = shape_Nbang(list(rows))
            if n and ask(r2) != want: dropped.setdefault(title, []).append(name)
    print("N!: the policy word dropped from the acts the model reads by it: %d cases differ (findings, ROW_SHAPE.md)" % sum(len(v) for v in dropped.values()))
    for t, v in dropped.items():
        for n in v: print("     DIFF(finding)", t, "|", n[:150])
    if not dropped: print("     ERROR N! no longer differs: the model reads these acts by their shape now; take them off WORD_READ"); nd += 1
    report = coverage_report("--list" in sys.argv)
    nd += report
    print("RESULT: %s: %d rewritten cases, %d differ, %d problems of coverage, %.0f s" % ("ok" if not nd else "%d problems" % nd, total, nd - report, report, time.time() - t0))
    sys.exit(1 if nd else 0)
