"""
owed.py: what a person owes, and which key is owed which epoch (EDGE_PATH.md lines E52 and B53, group G9; rules page OWED.md).
The Rust twins are `epoch::grants_owed` (B53) and `owed::owed` (E52). Text read at `origin/rc26`: CC 4.4.3.16, CC 3.3.2, CC 4.4.3.10,
CC 4.4.3.22, CC 3.2 (`archive_mode`), CC 5.4.6 ("An occurrence follows its bindings"), CC 3.3.6.4, CC 3.1.3.2.

One reading: which rows are a mint's, which epoch is a minter's current one and whether a rotation of it is due are `epoch.py`'s answers
(`epoch.mints`, `epoch.of_mint`, `epoch.rotation_due`); this file asks them and works none of them out again.

grants_owed(rows, community, minter, roster, targets, archive, now) -> {"rotate", "current", "answers", "waits"}
    rows     the grant rows of the room the host holds (dicts: id, community, minter, epoch, recipient, signer, concluded, waits, at).
             `concluded`: the row concluded (key_grant::concludes). `waits`: it waits on a row not held (it is no conclusion yet).
    roster   the voices seated in the room, each with its live keys: [{"voice", "keys": [...]}], read through the one reading of a
             person's keys and voices (seat::person_keys). A key a minter would wrap a new epoch to is a live key of a seated voice.
    targets  the (voice, key) pairs asked about.
    archive  "rotate" (rotate-forward, the default) or "retain" (CC 3.2, archive_mode); now the host's instant (ms).
    answers  one per distinct target, in (voice, key) order: ["owed", [epochs ascending]] or ["nothing", why].
    why      key_grant_recipient_not_seat, key_grant_key_not_of_voice (the text's tokens), minter (the key minted it), no_mint (the minter
             holds no epoch key), holds (every epoch it holds is reached), waits (every epoch it lacks has a row waiting), rotation_first
             (it lacks only the current epoch, and a rotation is due: the minter mints first), no_earlier (it lacks only earlier epochs
             and its voice holds none of them).
    rotate   a rotation of the minter's current mint is due (it mints the next epoch first, to every live key).
    waits    the ids of waiting rows among the rows of the minter's kept epochs, ascending.

occurrences_owed(devices, places, held) -> {"owed": [...], "waits": [...]}: the rows a person's nodes sign (CC 5.4.6).
bindings_owed(nodes, contacts, held) -> [{"node", "contact"}]: the bindings a person's nodes owe each accepted contact (O5).
owed(person) -> {"device_list", "bindings", "occurrences", "epoch_grants"}: one answer, four named parts.

Planted breaks (MUT), each must change a case of check_owed.py:
    seat_unread              a voice that is not seated is asked as though it were
    of_voice_unread          a key that is not a live key of its voice is asked as though it were
    minter_owed              the minter's own key is owed its own epochs
    reached_again            an epoch a key already holds is granted again
    waits_owed               a key whose grant row waits is owed it again
    stranger_reaches         a row by anybody but the minter that concluded nothing reaches the key it names
    minter_row_reaches       a row of the minter that concluded nothing reaches the key it names
    holds_minter_unread      a voice holds nothing through the minter's own key
    holds_other_voice        a key reached in ANOTHER voice counts as the voice holding it
    every_epoch_to_new       a new member is granted every earlier epoch too
    current_unread           the minter's current epoch is owed to nobody but a voice that holds it
    current_after_rotation   the current epoch is owed to a key that holds none of it though a rotation is due
    rotate_unread            a rotation is never due
    current_any_signer       the current epoch is read from a row a key that is not entitled signed
    window_unread            an epoch past the archive window is granted
    window_strict            an epoch exactly at the window's end is past it
    window_from_own_mint     the window is counted from the key's own mint (the reading before O1)
    window_from_last_row     the window is counted from the last row of the mint that follows
    window_from_newest       the window is counted from the newest mint, not the one that follows
    newest_aged              the minter's newest epoch ages out with the rest
    retain_aged              `retain` ages epochs out
    order_by_arrival         the answers follow the order the targets arrived in
    epochs_by_arrival        the epochs of an answer follow the order the rows arrived in
    first_key_always         a first key with no pair row is owed an occurrence
    first_key_never          a first key with its pair row is owed none
    held_any_contact         an occurrence held for one contact counts for every contact
    held_any_device          an occurrence held for one device counts for every device
    half_owed                a half-voiced occurrence is owed again
    binding_latest           the binding cited is the greatest id, not the least
    with_unread              an occurrence omits the device's own voice it waits for
    binding_none             no binding is owed (the reading before O5)
    binding_held_any_node    a binding held by another node counts for every node
    binding_held_any_contact a binding held for another contact counts for every contact
    binding_unordered        the bindings owed follow the order the nodes and contacts arrived in
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import epoch as E  # noqa: E402

MUT = set()
RETENTION_MS = 30 * 86400 * 1000  # constants.tsv: epoch_key_retention_secs, 30 days


def _own(g, minter):
    return g.get("signer") in (None, minter)


def _mine(rows, community, minter):
    """{epoch: [rows]} of the minter's mints of the room (epoch.mints: the one reading of which rows are a mint's)."""
    plant = "stranger_rows_read" if "stranger_reaches" in MUT else None
    return {e: rs for (m, e), rs in E.mints(rows, community, plant).items() if m == minter}


def _current(mine, minter, entitled):
    """The minter's current epoch: its greatest of which the minter, or an entitled key, signed a row (CC 4.4.3.16)."""
    ok = [e for e, rs in mine.items() if "current_any_signer" in MUT or any(_own(g, minter) or g["signer"] in entitled for g in rs)]
    return max(ok) if ok else None


def _kept(mine, cur, archive, now):
    """The epochs whose key the minter still holds: honest holders delete past-epoch keys after the window (CC 3.2, archive_mode).
    O1 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328): the window is
    counted from the first row of the mint of the epoch that follows, which is when the key became a past epoch's; counted from its own
    mint, a key of an epoch that ran longer than the window would be deleted at the instant of the rotation. The epoch that follows is
    the next greater epoch of the minter's mints of the room; an epoch with none is the newest and is kept.
    MUTATIONS window_from_own_mint (the reading before O1), window_from_last_row (the last row of the following mint), window_from_newest (the newest mint)."""
    out = []
    eps = sorted(mine)
    for i, e in enumerate(eps):
        if "window_unread" in MUT or (archive == "retain" and "retain_aged" not in MUT):
            out.append(e)
            continue
        if "window_from_own_mint" in MUT:
            start = min(g["at"] for g in mine[e])
        elif i + 1 < len(eps):
            rows = mine[eps[i + 1]]
            if "window_from_newest" in MUT:
                rows = mine[eps[-1]] if eps[-1] != e else rows
            start = max(g["at"] for g in rows) if "window_from_last_row" in MUT else min(g["at"] for g in rows)
        else:
            out.append(e)
            continue
        age = now - start
        past = age >= RETENTION_MS if "window_strict" in MUT else age > RETENTION_MS
        if (e == cur and "newest_aged" not in MUT) or not past:
            out.append(e)
    return out


def grants_owed(rows, community, minter, roster, targets, archive, now):
    mine = _mine(rows, community, minter)
    entitled = {k for v in roster for k in v["keys"]}
    cur = _current(mine, minter, entitled)
    rotate = cur is not None and "rotate_unread" not in MUT and E.rotation_due(mine[cur], entitled)
    kept = _kept(mine, cur, archive, now)
    by_voice = {v["voice"]: list(v["keys"]) for v in roster}
    fold = "minter_row_reaches" in MUT
    strangers = "stranger_reaches" in MUT

    def named(e, k):
        return [g for g in mine[e] if g.get("recipient") == k]

    def reached(e, k):
        return any((g.get("concluded", True) or (fold and _own(g, minter)) or (strangers and not _own(g, minter))) and not g.get("waits")
                   for g in named(e, k))

    def waiting(e, k):
        return any(g.get("waits") for g in named(e, k)) and "waits_owed" not in MUT

    def holds(e, voice, k):
        if "holds_minter_unread" not in MUT and (voice == minter or minter in by_voice[voice]):
            return True
        keys = [x for v in roster for x in v["keys"]] if "holds_other_voice" in MUT else by_voice[voice]
        return any(x != k and reached(e, x) for x in keys)

    answers = []
    order = list(targets) if "order_by_arrival" in MUT else sorted(set(map(tuple, targets)))
    seen = set()
    for voice, key in order:
        if (voice, key) in seen:
            continue
        seen.add((voice, key))
        if voice not in by_voice and "seat_unread" not in MUT:
            answers.append([voice, key, ["nothing", "key_grant_recipient_not_seat"]])
            continue
        if key not in by_voice.get(voice, []) and "of_voice_unread" not in MUT:
            answers.append([voice, key, ["nothing", "key_grant_key_not_of_voice"]])
            continue
        if not kept:
            answers.append([voice, key, ["nothing", "no_mint"]])
            continue
        if key == minter and "minter_owed" not in MUT:
            answers.append([voice, key, ["nothing", "minter"]])
            continue
        lacking = [e for e in kept if "reached_again" in MUT or not reached(e, key)]
        wait = [e for e in lacking if waiting(e, key)]
        lacking = [e for e in lacking if e not in wait]
        owed = []
        for e in lacking:
            if holds(e, voice, key):
                owed.append(e)
            elif e == cur and "current_unread" not in MUT and (not rotate or "current_after_rotation" in MUT):
                owed.append(e)
            elif "every_epoch_to_new" in MUT:
                owed.append(e)
        if "epochs_by_arrival" in MUT:
            owed = sorted(owed, key=lambda e: min(rows.index(g) for g in mine[e]), reverse=True)
        if owed:
            answers.append([voice, key, ["owed", owed]])
        elif not lacking:
            answers.append([voice, key, ["nothing", "waits" if wait else "holds"]])
        elif cur in lacking and rotate:
            answers.append([voice, key, ["nothing", "rotation_first"]])
        else:
            answers.append([voice, key, ["nothing", "no_earlier"]])
    waits = sorted({g["id"] for e in kept for g in mine[e] if g.get("waits")})
    return {"rotate": rotate, "current": cur, "answers": answers, "waits": waits}


def all_targets(roster):
    return [(v["voice"], k) for v in roster for k in v["keys"]]


def occurrences_owed(devices, places, held):
    """CC 5.4.6: one occurrence row of each device at each place a binding of a node the person owns is addressed, unless held. A first
    key (the roster's genesis key) carries a row only where it has its own pair row."""
    out, waits = [], set()
    bindings = {}
    for p in places:
        b = bindings.get(p["contact"])
        if b is None or (p["binding"] > b if "binding_latest" in MUT else p["binding"] < b):
            bindings[p["contact"]] = p["binding"]
    for contact in sorted(bindings):
        for d in sorted(devices, key=lambda d: d["key"]):
            carries = d["pair"] if d["first"] else True
            if "first_key_always" in MUT and d["first"]:
                carries = True
            if "first_key_never" in MUT and d["first"]:
                carries = False
            if not carries:
                continue
            mine = [h for h in held if (h["device"] == d["key"] or "held_any_device" in MUT)
                    and (h["contact"] == contact or "held_any_contact" in MUT)]
            if any(h.get("half") is None for h in mine):
                continue
            if mine and "half_owed" not in MUT:
                waits.update(h["half"] for h in mine)
                continue
            out.append({"device": d["key"], "contact": contact, "binding": bindings[contact],
                        "with": None if (d["first"] or "with_unread" in MUT) else d["key"]})
    return {"owed": out, "waits": sorted(waits)}


def bindings_owed(nodes, contacts, held):
    """O5 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328): each node of the
    person is owed, to each contact the person has accepted, as a binding of it addressed to that contact, unless one is held. A node that
    came after the contact owes it as an earlier one does: "each device" has no date in it, and a contact's node shows its address only to
    a node of a person its own person has said yes to, so it must learn that the new node is that person's. `nodes` the person's live nodes,
    `contacts` the accepted contacts, `held` the bindings held, as {"node", "contact"}. One answer per (contact, node), by contact then node.
    MUTATIONS binding_none (nothing owed: the reading before O5), binding_held_any_node, binding_held_any_contact, binding_unordered."""
    if "binding_none" in MUT:
        return []
    have = {(h["node"], h["contact"]) for h in held}
    have_node = {h["node"] for h in held}
    have_contact = {h["contact"] for h in held}
    out = []
    for c in (list(contacts) if "binding_unordered" in MUT else sorted(set(contacts))):
        for n in (list(nodes) if "binding_unordered" in MUT else sorted(set(nodes))):
            if "binding_held_any_node" in MUT and c in have_contact:
                continue
            if "binding_held_any_contact" in MUT and n in have_node:
                continue
            if (n, c) in have:
                continue
            out.append({"node": n, "contact": c})
    return out


def owed(person):
    """One answer with named parts. `device_list`: the ids seat::device_list_owed gave (carried: the function reads the whole concluded
    set, so it is asked once, by the host). `occurrences`: occurrences_owed. `epoch_grants`: grants_owed for each ask, every live key."""
    grants = []
    for a in person.get("grants", []):
        r = grants_owed(a["rows"], a["community"], a["minter"], a["roster"], all_targets(a["roster"]), a["archive"], person["now"])
        grants.append({"community": a["community"], "minter": a["minter"], **r})
    grants.sort(key=lambda g: (g["community"], g["minter"]))
    return {"device_list": sorted(person.get("device_list", [])),
            "bindings": bindings_owed(person.get("nodes", []), person.get("contacts", []), person.get("bindings_held", [])),
            "occurrences": occurrences_owed(person.get("devices", []), person.get("places", []), person.get("held", [])),
            "epoch_grants": grants}
