#!/usr/bin/env python3
"""An agent with several keys (AGENT_KEYS.md, K1 to K13; CC 3.3.6 at rc25). A small model of its own: rows, their pasts, and one reading,
`counts`, of whether a row signed by an added key is the agent's. No clock, no arrival order: every answer is a function of the set of rows held.

A row is a dict: id, kind, by (its signer), names (the rows it names; its past is what they reach), and by kind:
  rec      the first key record: key, says ("agent" | "node" | None)
  bind     an owner-binding: agent, owner, leaf, cosign (the agent's own statement is on it), until (its stated end)
  add      an identity:occurrence: agent, key, cls, own (the added key's own statement is on it), binding, head, until
  evict    an identity:occurrence_revocation: agent, key, tt
  unbind   the end of a binding by its owner: binding
  revoke   an end of a key: key, tt; signed by the key itself or, under a binding it names, by that binding's owner
  x        any row: at (the instant it states)
Persons: a device `o2` of `o` is written with person(k)."""

MUT = set()
PERSON = {"o2": "o"}
person = lambda k: PERSON.get(k, k)


class Held:
    def __init__(self, rows):
        self.by = {r["id"]: r for r in rows}
        self.pasts = {}

    def past(self, i):
        """The ids below row i, with whether some row below it is not held: (ids, a row to fetch or None)."""
        if i not in self.pasts:
            seen, need, todo = set(), None, list(self.by[i].get("names", ()))
            while todo:
                j = todo.pop()
                if j in seen: continue
                if j not in self.by:
                    need = min(need, j) if need else j
                    continue
                seen.add(j)
                todo += self.by[j].get("names", ())
            self.pasts[i] = (frozenset(seen), need)
        return self.pasts[i]

    def under(self, a, b):
        return a in self.past(b)[0]

    def of(self, kind, **kw):
        return [r for r in self.by.values() if r["kind"] == kind and all(r.get(k) == v for k, v in kw.items())]


def reaches(S, e, i):
    """The end e holds the row i good: it has i in its past, or names it, or a row that has it in its past, in `trusted_through`."""
    if S.under(i, e["id"]) or i == e["id"]: return True
    return "tt_unread" not in MUT and any(t == i or (t in S.by and S.under(i, t)) for t in e.get("tt", ()))


def revocations(S, k):
    """The ends of key k: its own revocation, or its owner's under a binding of k that the row names."""
    out = []
    for e in S.of("revoke", key=k):
        if e["by"] == k or any(b["agent"] == k and person(b["owner"]) == person(e["by"]) and S.under(b["id"], e["id"]) for b in S.of("bind")):
            out.append(e)
    return out


def by_live_key(S, r, k):
    """The row r, a statement of key k, stands against every end of k held."""
    return all(reaches(S, e, r["id"]) for e in revocations(S, k))


def unbinds(S, b):
    return [e for e in S.of("unbind", binding=b["id"]) if person(e["by"]) == person(b["owner"])]


def bind_ok(S, b):
    """The binding itself: the owner's statement and the agent's cosign, each by a key no end of which leaves it out (K1, K5)."""
    if not b.get("cosign"): return False
    if "first_key_end_unread" not in MUT and not by_live_key(S, b, b["agent"]): return False
    return by_live_key(S, b, b["by"])


def stands_in(S, b, i):
    """The binding b is in the past of the row i with no end of it there."""
    return S.under(b["id"], i) and not any(S.under(e["id"], i) for e in unbinds(S, b))


def agent_word(S, a):
    """What the identity is by its own word (K1): "agent", "node" or None (nothing held says)."""
    says = {r["says"] for r in S.of("rec", key=a) if r["by"] == a} | {b["leaf"] for b in S.of("bind", agent=a) if b.get("cosign")}
    return "agent" if "agent" in says else "node" if "node" in says else None


def add_word(S, d):
    """What the row d is (K1, K2): "yes" (an add), "no", or the row it waits on."""
    if d.get("cls") != "agent" and "class_unread" not in MUT: return "no"
    if not d.get("own") and "statement_unread" not in MUT: return "no"
    b = S.by.get(d["binding"])
    if b is None: return ("wait", d["binding"])
    if b["kind"] != "bind" or b["agent"] != d["agent"]: return "no"
    if not S.under(b["id"], d["id"]) and "binding_past_unread" not in MUT: return "no"
    if person(d["by"]) != person(b["owner"]) and "any_author" not in MUT: return "no"
    if not b.get("cosign"): return ("wait", b["id"])
    if d.get("head") not in S.by: return ("wait", d.get("head"))
    if S.by[d["head"]].get("key") != d["agent"]: return "no"
    if agent_word(S, d["agent"]) != "agent":
        need = S.past(d["id"])[1]
        return ("wait", need) if need else "no"
    if not stands_in(S, b, d["id"]): return "no"       # (no break is planted here: an end of the binding in the add's past is also read by `counts` and `live`)
    if "two_owners_unread" not in MUT:
        for c in S.of("bind", agent=d["agent"]):
            if c.get("cosign") and person(c["owner"]) != person(b["owner"]) and stands_in(S, c, d["id"]): return "no"
    return "yes" if by_live_key(S, d, d["by"]) or "add_signer_end_unread" in MUT else "no"


def evicts(S, d):
    """The evictions of the key d adds that end d: the owner's, and not one d has in its past (a new add after it: K6)."""
    b = S.by[d["binding"]]
    return [e for e in S.of("evict", agent=d["agent"], key=d["key"]) if person(e["by"]) == person(b["owner"]) and (not S.under(e["id"], d["id"]) or "evict_past_unread" in MUT)]


def ends(S, d):
    return evicts(S, d) + unbinds(S, S.by[d["binding"]])


def add_counts_for(S, d, x):
    """The add d gives the row x to the agent: d is in x's past, and x stands against every end of d, of its binding and of the key."""
    b = S.by[d["binding"]]
    if not bind_ok(S, b): return False
    if "ends_in_past_only" in MUT:
        return not any(S.under(e["id"], x["id"]) for e in ends(S, d) + revocations(S, d["key"]))
    if not all(reaches(S, e, x["id"]) for e in ends(S, d) + revocations(S, d["key"])): return False
    late = lambda r: r.get("until") is not None and x.get("at") is not None and x["at"] >= r["until"]
    return "terms_unread" in MUT or not (late(d) or late(b))


def counts(S, x):
    """Whose the row x, signed by an added key, is: ("agent", A), ("no",) or ("wait", row)."""
    adds, wait = {}, None
    pool = S.by.values() if "add_beside" in MUT else [S.by[i] for i in S.past(x["id"])[0]]
    for d in sorted((r for r in pool if r["kind"] == "add" and r["key"] == x["by"]), key=lambda r: r["id"]):
        w = add_word(S, d)
        if w == "yes": adds.setdefault(d["agent"], []).append(d)
        elif w != "no": wait = wait or w
    # an add that ended in the row's own past is not counted (K8)
    standing = {a: [d for d in ds if "standing_unread" in MUT or not any(S.under(e["id"], x["id"]) for e in ends(S, d))] for a, ds in adds.items()}
    here = [a for a in standing if standing[a]]
    if len(here) > 1 and "two_agents_unread" not in MUT: return ("no",)
    for a in sorted(here):
        if any(add_counts_for(S, d, x) for d in standing[a]): return ("agent", a)
    need = S.past(x["id"])[1]
    if wait: return wait
    return ("wait", need) if need and not here else ("no",)


def live(S, k, now=0):
    """The adds of key k that stand now (K10): none where two agents hold it. Each add no other standing add has in its past."""
    ok = []
    for d in S.of("add", key=k):
        if add_word(S, d) != "yes": continue
        b = S.by[d["binding"]]
        if not bind_ok(S, b) or (ends(S, d) and "live_ends_unread" not in MUT) or revocations(S, k): continue
        if any(r.get("until") is not None and now >= r["until"] for r in (d, b)): continue
        ok.append(d)
    if len({d["agent"] for d in ok}) > 1 and "live_two_agents_unread" not in MUT: return ()
    return tuple(sorted(d["id"] for d in ok if not any(S.under(d["id"], e["id"]) for e in ok if e["agent"] == d["agent"])))


def first_live(S, a):
    return not revocations(S, a)
