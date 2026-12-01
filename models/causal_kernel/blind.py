"""
blind.py: a row that carries in clear a member its family blinds is malformed, refused at the door (CC 2.6.1.10),
from the family model's `blind` column (data/family_placement.json, derived from the Constitution's
manifests/family_model.json by tools/family_placement.py). The Rust twin is `blind::admits`, `blind::blinds`.

A row is {"family": name, "carries": {member: "absent" | "blind" | "clear"}}; a member missing from `carries` is
absent. The caller states how each member is carried (the model reads no payload): "blind" is minted as a
disclosure, its digest standing in `redacted_claim_keys`.

admits(row) -> one of
    admitted              no member its family blinds is carried in clear (absent and blind admit)
    blind_member_sealed   a member its family blinds is carried in clear
    family_unknown        no family pattern matches the row's family (audience.family_of, the one matcher)

A family whose cell is a gap (value null) fails closed: it is read as blinding body.note, until the Constitution
fills the cell (ruled 2026-12-01; as shipped). The table records the gap as it is (None). The pin v1.0-rc23-pre10 has no
gap cell left; the gap path is for a future gap and is checked over a synthetic table (`cells=`), as check_audience.py
checks the Undecided path. `read(cell)` is the members a cell is read as blinding (Rust `blind::read`).

Planted breaks (MUT), each must change a case of check_blind.py:
    clear_admitted   a member carried in clear never refuses
    blind_refused    a member minted as a disclosure refuses as if clear
    gap_admits       a gap cell admits a clear body.note
    any_family       every known family blinds body.note, whatever its cell
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import audience as AU  # noqa: E402

MUT = set()
GAP_READ = ["body.note"]
BLIND = {f["family"]: f.get("blind") for f in AU.TABLE["families"]}


def blinds(family, cells=None):
    """(pattern, members) of the family pattern that decides `family`; members None where the cell is a gap; None
    where no pattern matches or two tie. `cells` is a table of cells by pattern (default: the pinned one)."""
    pat = AU.family_of(family)
    if pat is None or pat == AU.AMBIGUOUS:
        return None
    return pat, (BLIND if cells is None else cells)[pat]


def read(cell):
    """The members a cell is read as blinding: a gap (None) is read as body.note."""
    if "any_family" in MUT:
        return list(GAP_READ)
    if cell is None:
        return [] if "gap_admits" in MUT else list(GAP_READ)
    return list(cell)


def members_of(family, cells=None):
    """The members read as blinded for `family`, or None where it is unknown."""
    b = blinds(family, cells)
    return None if b is None else read(b[1])


def admits(row, cells=None):
    members = members_of(row["family"], cells)
    if members is None:
        return "family_unknown"
    if "clear_admitted" in MUT:
        return "admitted"
    refusing = ("clear", "blind") if "blind_refused" in MUT else ("clear",)
    carries = row.get("carries") or {}
    if any(carries.get(m, "absent") in refusing for m in members):
        return "blind_member_sealed"
    return "admitted"
