#!/usr/bin/env python3
"""
check_owed.py: what a person owes and which key is owed which epoch (owed.py; OWED.md; EDGE_PATH.md lines E52 and B53): the named cases,
each read with the rows and the targets in both orders (the answer is the same), and the planted breaks of owed.py, each of which must
change a case. `fixture()` is the case table for the crate (tools/kernel_fixtures.py writes it to tests/fixtures/owed.json).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import owed as O  # noqa: E402

DAY = 86400 * 1000
R = "r"


def g(i, minter, epoch, to, signer=None, concluded=True, waits=False, at=0, room=R):
    return {"id": i, "community": room, "minter": minter, "epoch": epoch, "recipient": to, "signer": signer, "concluded": concluded,
            "waits": waits, "at": at}


def roster(*vs):
    return [{"voice": v, "keys": list(ks)} for v, ks in vs]


PUB = roster(("A", ["A"]), ("B", ["B"]))


def W(answers, cur=None, rotate=False, waits=()):
    return {"rotate": rotate, "current": cur, "answers": answers, "waits": list(waits)}


def own(v, k, e):
    return [v, k, ["owed", e]]


def no(v, k, why):
    return [v, k, ["nothing", why]]


# (name, rows, minter, roster, targets or None = every live key, archive, now, want)
GRANTS = [
    ("the mint reached everyone: nothing is owed",
     [g("a1", "A", 1, "A"), g("a2", "A", 1, "B")], "A", PUB, None, "rotate", 0,
     W([no("A", "A", "minter"), no("B", "B", "holds")], 1)),
    ("a new member is owed the current epoch",
     [g("a1", "A", 1, "A"), g("a2", "A", 1, "B")], "A", roster(("A", ["A"]), ("B", ["B"]), ("C", ["C"])), None, "rotate", 0,
     W([no("A", "A", "minter"), no("B", "B", "holds"), own("C", "C", [1])], 1)),
    ("a new member is owed the current epoch only; a member's new device every epoch its other key holds",
     [g("a1", "A", 1, "A"), g("a2", "A", 1, "B"), g("a3", "A", 2, "A"), g("a4", "A", 2, "B")], "A",
     roster(("A", ["A"]), ("B", ["B", "D"]), ("C", ["C"])), None, "rotate", 0,
     W([no("A", "A", "minter"), no("B", "B", "holds"), own("B", "D", [1, 2]), own("C", "C", [2])], 2)),
    ("a member's new device is owed the older epochs its other key holds too",
     [g("a1", "A", 1, "A"), g("a2", "A", 1, "B"), g("a3", "A", 1, "C"), g("a4", "A", 2, "A"), g("a5", "A", 2, "B"),
      g("a6", "A", 2, "C")], "A", roster(("A", ["A"]), ("B", ["B"]), ("C", ["C", "E"])), [("C", "E")], "rotate", 0,
     W([own("C", "E", [1, 2])], 2)),
    ("a key that holds the current epoch and lacks an earlier one its voice does not hold is owed nothing",
     [g("a1", "A", 1, "A"), g("a2", "A", 1, "B"), g("a3", "A", 2, "A"), g("a4", "A", 2, "B"), g("a5", "A", 2, "C")], "A",
     roster(("A", ["A"]), ("B", ["B"]), ("C", ["C"])), [("C", "C")], "rotate", 0,
     W([no("C", "C", "no_earlier")], 2)),
    ("the current epoch is owed to a key whose voice holds only earlier epochs",
     [g("a1", "A", 1, "A"), g("a2", "A", 1, "B"), g("a3", "A", 1, "C"), g("a4", "A", 2, "A"), g("a5", "A", 2, "B")], "A",
     roster(("A", ["A"]), ("B", ["B"]), ("C", ["C"])), [("C", "C")], "rotate", 0,
     W([own("C", "C", [2])], 2)),
    ("a removal closes the newest epoch: a new member is owed nothing, the minter mints first",
     [g("a1", "A", 1, "A"), g("a2", "A", 1, "B")], "A", roster(("A", ["A"]), ("C", ["C"])), None, "rotate", 0,
     W([no("A", "A", "minter"), no("C", "C", "rotation_first")], 1, rotate=True)),
    ("a removal elsewhere: a member's new device is still owed what its other key holds",
     [g("a1", "A", 1, "A"), g("a2", "A", 1, "B"), g("a3", "A", 1, "X")], "A",
     roster(("A", ["A"]), ("B", ["B", "D"])), [("B", "D")], "rotate", 0,
     W([own("B", "D", [1])], 1, rotate=True)),
    ("a grant row that waits is not owed again",
     [g("a1", "A", 1, "A"), g("a2", "A", 1, "C", concluded=False, waits=True)], "A",
     roster(("A", ["A"]), ("C", ["C"])), [("C", "C")], "rotate", 0,
     W([no("C", "C", "waits")], 1, waits=["a2"])),
    ("a member's grant of the mint that concluded nothing reaches nothing and hides nothing",
     [g("a1", "A", 1, "A"), g("a2", "A", 1, "B"), g("b1", "A", 1, "C", signer="B", concluded=False)], "A",
     roster(("A", ["A"]), ("B", ["B"]), ("C", ["C"])), [("C", "C")], "rotate", 0,
     W([own("C", "C", [1])], 1)),
    ("a holder's forward that concluded reaches the key it names",
     [g("a1", "A", 1, "A"), g("a2", "A", 1, "B"), g("b1", "A", 1, "D", signer="B")], "A",
     roster(("A", ["A"]), ("B", ["B", "D"])), [("B", "D")], "rotate", 0,
     W([no("B", "D", "holds")], 1)),
    ("the minter's own row that concluded nothing reaches nobody",
     [g("a1", "A", 1, "A"), g("a2", "A", 1, "C", concluded=False)], "A", roster(("A", ["A"]), ("C", ["C"])), [("C", "C")], "rotate", 0,
     W([own("C", "C", [1])], 1)),
    ("a row of another room reaches nobody here",
     [g("a1", "A", 1, "A"), g("o1", "A", 1, "C", room="other")], "A", roster(("A", ["A"]), ("C", ["C"])), [("C", "C")], "rotate", 0,
     W([own("C", "C", [1])], 1)),
    ("a key that is not a live key of the voice is owed nothing: key_grant_key_not_of_voice",
     [g("a1", "A", 1, "A")], "A", PUB, [("B", "Z")], "rotate", 0, W([no("B", "Z", "key_grant_key_not_of_voice")], 1)),
    ("a voice that is not seated is owed nothing: key_grant_recipient_not_seat",
     [g("a1", "A", 1, "A")], "A", PUB, [("Q", "Q")], "rotate", 0, W([no("Q", "Q", "key_grant_recipient_not_seat")], 1)),
    ("the minter's own key is owed nothing",
     [g("a1", "A", 1, "A")], "A", PUB, [("A", "A")], "rotate", 0, W([no("A", "A", "minter")], 1)),
    ("a minter that holds no epoch key grants nothing",
     [], "A", PUB, None, "rotate", 0, W([no("A", "A", "no_mint"), no("B", "B", "no_mint")], None)),
    ("another minter's mint is no mint of this one",
     [g("x1", "X", 1, "A")], "A", PUB, None, "rotate", 0, W([no("A", "A", "no_mint"), no("B", "B", "no_mint")], None)),
    ("the minter's own voice: a new key is owed every epoch, its first key none",
     [g("a1", "A", 1, "A"), g("a2", "A", 2, "A")], "A", roster(("A", ["A", "A2"])), None, "rotate", 0,
     W([no("A", "A", "minter"), own("A", "A2", [1, 2])], 2)),
    ("a minter named under its voice: another voice's new key is owed what its sibling holds",
     [g("a1", "VA", 1, "VA"), g("a2", "VA", 1, "B"), g("a3", "VA", 2, "VA"), g("a4", "VA", 2, "B"), g("a5", "VA", 2, "C")], "VA",
     roster(("VA", ["VA"]), ("VB", ["B", "B2"]), ("VC", ["C"])), [("VB", "B2")], "rotate", 0,
     W([own("VB", "B2", [1, 2])], 2)),
    ("the minter holds its own epochs without a grant row to itself",
     [g("a1", "A", 1, "B"), g("a2", "A", 2, "B")], "A", roster(("A", ["A", "A2"]), ("B", ["B"])), [("A", "A2")], "rotate", 0,
     W([own("A", "A2", [1, 2])], 2)),
    ("a private room: a voice's further key is owed the epoch its first key holds",
     [g("a1", "A", 1, "A"), g("a2", "A", 1, "k1")], "A", roster(("VA", ["A"]), ("V1", ["k1", "k2"])), [("V1", "k2")], "rotate", 0,
     W([own("V1", "k2", [1])], 1)),
    ("a key reached in another voice does not make its own voice hold the epoch",
     [g("a1", "A", 1, "A"), g("a2", "A", 1, "B"), g("a3", "A", 2, "A"), g("a4", "A", 2, "B"), g("a5", "A", 2, "C")], "A",
     roster(("A", ["A"]), ("B", ["B"]), ("C", ["C", "C2"])), [("C", "C2")], "rotate", 0,
     W([own("C", "C2", [2])], 2)),
    ("a mint signed only by a key that is not entitled is not the current one",
     [g("a1", "A", 1, "A"), g("x1", "A", 2, "B", signer="X")], "A", roster(("A", ["A"]), ("B", ["B"]), ("C", ["C"])),
     [("C", "C")], "rotate", 0, W([own("C", "C", [1])], 1)),
    ("the current epoch is kept though a later mint that is not its own follows it",
     [g("a1", "A", 1, "A", at=0), g("x1", "A", 2, "B", signer="X", at=0)], "A", roster(("A", ["A"]), ("B", ["B"]), ("C", ["C"])),
     [("C", "C")], "rotate", 100 * DAY, W([own("C", "C", [1])], 1)),
    ("an epoch past the archive window is not granted, and the newest is",
     [g("a1", "A", 1, "A", at=0), g("a2", "A", 2, "A", at=10 * DAY)], "A", roster(("A", ["A", "A2"])), [("A", "A2")], "rotate", 45 * DAY,
     W([own("A", "A2", [2])], 2)),
    ("an epoch exactly thirty days old is not yet past the window",
     [g("a1", "A", 1, "A", at=0), g("a2", "A", 2, "A", at=10 * DAY)], "A", roster(("A", ["A", "A2"])), [("A", "A2")], "rotate", 40 * DAY,
     W([own("A", "A2", [1, 2])], 2)),
    ("an epoch a millisecond past thirty days is past the window",
     [g("a1", "A", 1, "A", at=0), g("a2", "A", 2, "A", at=10 * DAY)], "A", roster(("A", ["A", "A2"])), [("A", "A2")], "rotate",
     40 * DAY + 1, W([own("A", "A2", [2])], 2)),
    # O1 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338): the window counts from the first row of the mint of the epoch that follows
    ("the window counts from the first row of the mint of the epoch that follows",
     [g("a1", "A", 1, "A", at=5 * DAY), g("a0", "A", 1, "B", at=0), g("a2", "A", 2, "A", at=20 * DAY), g("a3", "A", 2, "B", at=15 * DAY)], "A",
     roster(("A", ["A", "A2"]), ("B", ["B"])), [("A", "A2")], "rotate", 45 * DAY + 1, W([own("A", "A2", [2])], 2)),
    ("a key of an epoch that ran longer than the window is kept for the window after the rotation",
     [g("a1", "A", 1, "A", at=0), g("a2", "A", 2, "A", at=40 * DAY)], "A", roster(("A", ["A", "A2"])), [("A", "A2")], "rotate", 45 * DAY,
     W([own("A", "A2", [1, 2])], 2)),
    ("a key of an epoch that ran longer than the window is kept at the instant of the rotation",
     [g("a1", "A", 1, "A", at=0), g("a2", "A", 2, "A", at=40 * DAY)], "A", roster(("A", ["A", "A2"])), [("A", "A2")], "rotate", 40 * DAY,
     W([own("A", "A2", [1, 2])], 2)),
    ("a key of an epoch that ran longer than the window is deleted once the window after the rotation has passed",
     [g("a1", "A", 1, "A", at=0), g("a2", "A", 2, "A", at=40 * DAY)], "A", roster(("A", ["A", "A2"])), [("A", "A2")], "rotate", 70 * DAY + 1,
     W([own("A", "A2", [2])], 2)),
    ("a key of an epoch that ran longer than the window is kept exactly the window after the rotation",
     [g("a1", "A", 1, "A", at=0), g("a2", "A", 2, "A", at=40 * DAY)], "A", roster(("A", ["A", "A2"])), [("A", "A2")], "rotate", 70 * DAY,
     W([own("A", "A2", [1, 2])], 2)),
    ("an epoch two rotations back counts from the mint that follows it, not from the newest",
     [g("a1", "A", 1, "A", at=0), g("a2", "A", 2, "A", at=20 * DAY), g("a3", "A", 3, "A", at=60 * DAY)], "A",
     roster(("A", ["A", "A2"])), [("A", "A2")], "rotate", 55 * DAY, W([own("A", "A2", [2, 3])], 3)),
    ("retain keeps every epoch",
     [g("a1", "A", 1, "A", at=0), g("a2", "A", 2, "A", at=40 * DAY)], "A", roster(("A", ["A", "A2"])), [("A", "A2")], "retain", 400 * DAY,
     W([own("A", "A2", [1, 2])], 2)),
    ("the newest epoch is kept whatever its age",
     [g("a1", "A", 1, "A", at=0)], "A", roster(("A", ["A"]), ("C", ["C"])), [("C", "C")], "rotate", 100 * DAY,
     W([own("C", "C", [1])], 1)),
    ("targets asked twice, in any order, are answered once in key order",
     [g("a1", "A", 1, "A"), g("a2", "A", 1, "B")], "A", roster(("A", ["A"]), ("B", ["B"]), ("C", ["C"])),
     [("C", "C"), ("B", "B"), ("C", "C")], "rotate", 0, W([no("B", "B", "holds"), own("C", "C", [1])], 1)),
]

PLACES = [{"contact": "C", "binding": "b1"}]
D1 = {"key": "D1", "first": False, "pair": False}
P0 = {"key": "P", "first": True, "pair": False}
P1 = {"key": "P", "first": True, "pair": True}


def oc(device, contact, binding, with_="same"):
    return {"device": device, "contact": contact, "binding": binding, "with": device if with_ == "same" else with_}


# (name, devices, places, held, want)
OCCURRENCES = [
    ("a later device owes its occurrence to each earlier contact", [D1], PLACES, [],
     {"owed": [oc("D1", "C", "b1")], "waits": []}),
    ("once held, nothing is owed", [D1], PLACES, [{"device": "D1", "contact": "C", "half": None}], {"owed": [], "waits": []}),
    ("no contact, nothing is owed", [D1], [], [], {"owed": [], "waits": []}),
    ("the first key with no pair row is owed none", [P0], PLACES, [], {"owed": [], "waits": []}),
    ("the first key with its pair row is owed it, and it is the signer's own voice",
     [P1], PLACES, [], {"owed": [oc("P", "C", "b1", None)], "waits": []}),
    ("a row held for another contact does not count", [D1], PLACES + [{"contact": "C2", "binding": "b2"}],
     [{"device": "D1", "contact": "C2", "half": None}], {"owed": [oc("D1", "C", "b1")], "waits": []}),
    ("a row held for another device does not count", [D1, {"key": "D2", "first": False, "pair": False}], PLACES,
     [{"device": "D2", "contact": "C", "half": None}], {"owed": [oc("D1", "C", "b1")], "waits": []}),
    ("a half-voiced row is waited on, not owed twice", [D1], PLACES, [{"device": "D1", "contact": "C", "half": "h1"}],
     {"owed": [], "waits": ["h1"]}),
    ("two bindings to one contact owe one row citing the least", [D1], [{"contact": "C", "binding": "b2"}, {"contact": "C", "binding": "b1"}],
     [], {"owed": [oc("D1", "C", "b1")], "waits": []}),
    ("two contacts and two devices: a row for each, by contact then device",
     [{"key": "D2", "first": False, "pair": False}, D1], [{"contact": "C2", "binding": "b2"}, {"contact": "C", "binding": "b1"}], [],
     {"owed": [oc("D1", "C", "b1"), oc("D2", "C", "b1"), oc("D1", "C2", "b2"), oc("D2", "C2", "b2")], "waits": []}),
    ("a device that came after the contact is owed to it as an earlier one is (O5)", [D1, {"key": "D3", "first": False, "pair": False}], PLACES,
     [{"device": "D1", "contact": "C", "half": None}], {"owed": [oc("D3", "C", "b1")], "waits": []}),
]

OWED = [
    ("a person with nothing held owes nothing", {"now": 0, "device_list": [], "devices": [], "places": [], "held": [], "grants": []},
     {"bindings": [], "device_list": [], "occurrences": {"owed": [], "waits": []}, "epoch_grants": []}),
    ("one answer, three named parts",
     {"now": 0, "device_list": ["l2", "l1"], "devices": [D1], "places": PLACES, "held": [],
      "grants": [{"community": R, "minter": "A", "archive": "rotate", "rows": [g("a1", "A", 1, "A"), g("a2", "A", 1, "B")],
                  "roster": roster(("A", ["A"]), ("B", ["B"]), ("C", ["C"]))}]},
     {"bindings": [], "device_list": ["l1", "l2"], "occurrences": {"owed": [oc("D1", "C", "b1")], "waits": []},
      "epoch_grants": [{"community": R, "minter": "A", **W([no("A", "A", "minter"), no("B", "B", "holds"), own("C", "C", [1])], 1)}]}),
    ("the parts are independent: grants alone",
     {"now": 0, "device_list": [], "devices": [], "places": [], "held": [],
      "grants": [{"community": R, "minter": "A", "archive": "rotate", "rows": [g("a1", "A", 1, "A")], "roster": PUB}]},
     {"bindings": [], "device_list": [], "occurrences": {"owed": [], "waits": []},
      "epoch_grants": [{"community": R, "minter": "A", **W([no("A", "A", "minter"), own("B", "B", [1])], 1)}]}),
    ("every live key of a voice is asked about",
     {"now": 0, "device_list": [], "devices": [], "places": [], "held": [],
      "grants": [{"community": R, "minter": "A", "archive": "rotate", "rows": [g("a1", "A", 1, "A"), g("a2", "A", 1, "B")],
                  "roster": roster(("A", ["A"]), ("B", ["B", "B2"]))}]},
     {"bindings": [], "device_list": [], "occurrences": {"owed": [], "waits": []},
      "epoch_grants": [{"community": R, "minter": "A", **W([no("A", "A", "minter"), no("B", "B", "holds"), own("B", "B2", [1])], 1)}]}),
    ("each minter is answered, in (room, minter) order",
     {"now": 0, "device_list": [], "devices": [], "places": [], "held": [],
      "grants": [{"community": R, "minter": "B", "archive": "rotate", "rows": [g("b1", "B", 1, "B")], "roster": PUB},
                 {"community": R, "minter": "A", "archive": "rotate", "rows": [g("a1", "A", 1, "A")], "roster": PUB}]},
     {"bindings": [], "device_list": [], "occurrences": {"owed": [], "waits": []},
      "epoch_grants": [{"community": R, "minter": "A", **W([no("A", "A", "minter"), own("B", "B", [1])], 1)},
                       {"community": R, "minter": "B", **W([own("A", "A", [1]), no("B", "B", "minter")], 1)}]}),
    # O5 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328): a later device and a
    # later node are owed to each earlier contact as an earlier one is
    ("a later node's binding and a later device's occurrence are both owed to an earlier contact",
     {"now": 0, "device_list": [], "devices": [D1], "places": PLACES, "held": [], "nodes": ["n1", "n2"], "contacts": ["C"],
      "bindings_held": [{"node": "n1", "contact": "C"}], "grants": []},
     {"bindings": [{"node": "n2", "contact": "C"}], "device_list": [], "occurrences": {"owed": [oc("D1", "C", "b1")], "waits": []}, "epoch_grants": []}),
    ("a node of a person owes a binding to each contact, whichever came first",
     {"now": 0, "device_list": [], "devices": [], "places": [], "held": [], "nodes": ["n2", "n1"], "contacts": ["C2", "C"],
      "bindings_held": [{"node": "n1", "contact": "C2"}], "grants": []},
     {"bindings": [{"node": "n1", "contact": "C"}, {"node": "n2", "contact": "C"}, {"node": "n2", "contact": "C2"}], "device_list": [],
      "occurrences": {"owed": [], "waits": []}, "epoch_grants": []}),
    ("a person with no accepted contact owes no binding", 
     {"now": 0, "device_list": [], "devices": [], "places": [], "held": [], "nodes": ["n1"], "contacts": [], "bindings_held": [], "grants": []},
     {"bindings": [], "device_list": [], "occurrences": {"owed": [], "waits": []}, "epoch_grants": []}),
    ("every binding held: none is owed",
     {"now": 0, "device_list": [], "devices": [], "places": [], "held": [], "nodes": ["n1", "n2"], "contacts": ["C"],
      "bindings_held": [{"node": "n1", "contact": "C"}, {"node": "n2", "contact": "C"}], "grants": []},
     {"bindings": [], "device_list": [], "occurrences": {"owed": [], "waits": []}, "epoch_grants": []}),
]

# plant -> the case that must change
PLANTS = [
    ("seat_unread", "a voice that is not seated is owed nothing: key_grant_recipient_not_seat"),
    ("of_voice_unread", "a key that is not a live key of the voice is owed nothing: key_grant_key_not_of_voice"),
    ("minter_owed", "the minter's own key is owed nothing"),
    ("reached_again", "the mint reached everyone: nothing is owed"),
    ("waits_owed", "a grant row that waits is not owed again"),
    ("stranger_reaches", "a member's grant of the mint that concluded nothing reaches nothing and hides nothing"),
    ("minter_row_reaches", "the minter's own row that concluded nothing reaches nobody"),
    ("holds_minter_unread", "the minter holds its own epochs without a grant row to itself"),
    ("holds_other_voice", "a key reached in another voice does not make its own voice hold the epoch"),
    ("every_epoch_to_new", "a new member is owed the current epoch only; a member's new device every epoch its other key holds"),
    ("current_unread", "a new member is owed the current epoch"),
    ("current_after_rotation", "a removal closes the newest epoch: a new member is owed nothing, the minter mints first"),
    ("rotate_unread", "a removal closes the newest epoch: a new member is owed nothing, the minter mints first"),
    ("current_any_signer", "a mint signed only by a key that is not entitled is not the current one"),
    ("window_unread", "an epoch past the archive window is not granted, and the newest is"),
    ("window_strict", "an epoch exactly thirty days old is not yet past the window"),
    ("window_from_own_mint", "a key of an epoch that ran longer than the window is kept for the window after the rotation"),
    ("window_from_last_row", "the window counts from the first row of the mint of the epoch that follows"),
    ("window_from_newest", "an epoch two rotations back counts from the mint that follows it, not from the newest"),
    ("newest_aged", "the current epoch is kept though a later mint that is not its own follows it"),
    ("retain_aged", "retain keeps every epoch"),
    ("order_by_arrival", "targets asked twice, in any order, are answered once in key order"),
    ("epochs_by_arrival", "a new member is owed the current epoch only; a member's new device every epoch its other key holds"),
    ("first_key_always", "the first key with no pair row is owed none"),
    ("first_key_never", "the first key with its pair row is owed it, and it is the signer's own voice"),
    ("held_any_contact", "a row held for another contact does not count"),
    ("held_any_device", "a row held for another device does not count"),
    ("half_owed", "a half-voiced row is waited on, not owed twice"),
    ("binding_latest", "two bindings to one contact owe one row citing the least"),
    ("with_unread", "a later device owes its occurrence to each earlier contact"),
    ("binding_none", "a later node's binding and a later device's occurrence are both owed to an earlier contact"),
    ("binding_held_any_node", "a later node's binding and a later device's occurrence are both owed to an earlier contact"),
    ("binding_held_any_contact", "a node of a person owes a binding to each contact, whichever came first"),
    ("binding_unordered", "a node of a person owes a binding to each contact, whichever came first"),
]


def targets_of(roster_, targets):
    return [list(t) for t in targets] if targets is not None else [list(t) for t in O.all_targets(roster_)]


def run_grants(rows, minter, ro, targets, archive, now):
    return O.grants_owed(rows, R, minter, ro, targets, archive, now)


def problems():
    out = []
    for n, rows, minter, ro, targets, archive, now, want in GRANTS:
        t = targets_of(ro, targets)
        for rev in (False, True):
            got = run_grants(list(reversed(rows)) if rev else rows, minter, ro, list(reversed(t)) if rev else t, archive, now)
            if got != want:
                out.append("%s: got %s%s" % (n, got, " (rows and targets reversed)" if rev else ""))
    for n, dv, pl, held, want in OCCURRENCES:
        for rev in (False, True):
            f = (lambda x: list(reversed(x))) if rev else (lambda x: x)
            got = O.occurrences_owed(f(dv), f(pl), f(held))
            if got != want:
                out.append("%s: got %s%s" % (n, got, " (reversed)" if rev else ""))
    for n, person, want in OWED:
        got = O.owed(person)
        if got != want:
            out.append("%s: got %s" % (n, got))
    return out


def misses(plant):
    O.MUT.add(plant)
    try:
        return problems()
    finally:
        O.MUT.discard(plant)


def fixture():
    assert not problems()
    return {"source": "models/causal_kernel/check_owed.py", "retention_ms": O.RETENTION_MS,
            "grants": [{"name": n, "rows": rows, "minter": minter, "roster": ro, "targets": targets_of(ro, targets),
                        "archive": archive, "now": now, "want": want}
                       for n, rows, minter, ro, targets, archive, now, want in GRANTS],
            "occurrences": [{"name": n, "devices": dv, "places": pl, "held": held, "want": want}
                            for n, dv, pl, held, want in OCCURRENCES],
            "owed": [{"name": n, "person": person, "want": want} for n, person, want in OWED]}


def main():
    probs = problems()
    caught = 0
    for mut, case in PLANTS:
        h = misses(mut)
        killed = any(p.startswith(case + ":") for p in h)
        caught += killed
        print("  plant %-24s %s" % (mut, "caught by %d, kills %r" % (len(h), case) if killed else "NOT CAUGHT by %r" % case))
        if not killed:
            probs.append("plant %s not caught by %s" % (mut, case))
    for p in probs:
        print(p)
    n = len(GRANTS) + len(OCCURRENCES) + len(OWED)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught"
          % ("ok" if not probs else "%d problems" % len(probs), n, caught, len(PLANTS)))
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
