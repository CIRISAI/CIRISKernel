"""
planes.py: WHICH LINK A THING RIDES (CC 5.4.3, "Two planes"; "Who holds shaped links, and what rides them").
The Rust twin is `planes::plane`, `planes::plane_bytes`, `planes::bulk_family`, `planes::file_family` and `planes::blob_family`.
Constitution v1.0-rc23-pre10 (CC 3.1.3.4, CC 5.4.3): "The plane of a file's bytes is decided by the file's whole size,
its `size` member, never by the row's encoded length. The row of a large file carries no bytes and rides a shaped link
as any row does."

plane(family, size, shaping, frame_limit=None) -> one of, for a ROW (`size` is the row's ENCODED length, a file row
included: with its inline bytes when the file is at most 16 KiB, without bytes when larger)
    single                no shaping was agreed: one link, everything rides it
    row                   the shaped link
    bulk                  the unshaped link beside a shaped one (an offering pair's chat and files)
    frame_limit           a row over the link's own frame limit on a shaped-only link: EDGE's transport limit,
                          an input per link (`frame_limit`), never the text's rule
plane_bytes(size, shaping) -> single | row | bulk | too_large, for a FETCH of a file's (or a stream's) bytes: `size` is
the file's declared whole size (its `size` member), never an encoded length.
    too_large             more than 16 KiB by the declared size on a shaped-only link (the TEXT's refusal)
shaping is "none" | "offering" | "shaped_only".

The bulk families (one explicit list, for 0.6): chat:*, file:{version}, stream:head, delivery_ack:{stream_id}. A pattern
matches a family name: `*` or `{name}` as the last segment is any non-empty rest, other segments equal.

Planted breaks (MUT), each must change a case of check_planes.py:
    chat_not_bulk          chat is not a bulk family
    offering_size_unread   an offering pair's row over 64 KiB is not bulk
    shaped_file_unread     the bytes of a large file cross a shaped-only link
    row_of_large_file_refused  the row of a large file is refused on a shaped-only link (0.6.4-0.6.6, the old reading)
    fetch_bound_inclusive  a fetch of exactly 16 KiB is too large
    fetch_offering_row     an offering pair's fetch rides the row plane, not the bulk one
    frame_limit_ignored    no row is refused for its size on a shaped-only link
    frame_limit_fixed      the frame limit is 64 KiB and 64 bytes whatever the link says
    file_prefix_loose      `file:` with nothing after it is a file family
    too_large_any_family   any row over 16 KiB on a shaped-only link is too large (the file bound read as a row bound)
    none_is_row            an unshaped link chooses the row plane
    head_not_bulk          a stream's head is not a bulk family
    blob_family_file_only  only a file row cites its blob by digest (the bytes of the other three families are not served)
    custody_serves         a `custody:{kind}` row is a route to bytes (checked in check_blob.py)
    sized_family_wide      an approval declares a size of its own (the sized three are the four)
    undeclared_too_large   a fetch of an undeclared size on a shaped-only link is refused up front

0.9.0 (CC 2.6.1.4): a row's `evidence_refs` names the blobs it cites, served under the row's OWN family and audience, `custody:{kind}`
excepted (`custody_family`). A size is declared only on `file:{version}`, the build manifest and the tree manifest (`sized_family`);
an approval uses the held tree row's size; every other family that cites a blob declares none, and its fetch is attempted on the row
plane, the bound enforced on arrival (`plane_bytes_undeclared`, blob.py `arrived`): a failed fetch, never a refusal of the row.
"""
import sys

sys.dont_write_bytecode = True

MUT = set()
SHAPED_FILE_MAX = 16384  # constants.tsv shaped_file_max_bytes: the fetch of a file's bytes, by its declared size
LARGE_ROW = 65536  # an offering pair's row over this rides the unshaped link (CC 5.3, unchanged)
FRAME_DEFAULT = 65600  # Edge's frame limit as a default input (64 KiB and 64 bytes), not the file bound
BULK = ("chat:*", "file:{version}", "stream:head", "delivery_ack:{stream_id}")


def matches(pat, family):
    head, _, last = pat.rpartition(":")
    if last == "*" or last.startswith("{"):
        rest = family[len(head) + 1:] if family.startswith(head + ":") else None
        if "file_prefix_loose" in MUT and pat == "file:{version}":
            return rest is not None
        return bool(rest)
    return family == pat


def bulk_family(family):
    pats = [p for p in BULK if not (p == "chat:*" and "chat_not_bulk" in MUT)
            and not (p == "stream:head" and "head_not_bulk" in MUT)]
    return any(matches(p, family) for p in pats)


def file_family(family):
    return matches("file:{version}", family)


BLOB = ("file:{version}", "provenance:build_manifest:{target}", "provenance:file_manifest:{target}",
        "agent_files:build:{target}", "agent_files:installer:{platform}")


def blob_family(family):
    """A family whose row cites its blob by digest and declares its size: the bytes are fetched under the row's own
    family (CC 2.6.1.4, CC 3.1.2.1). A pattern matches by exact segment count: its last segment is one segment, so a
    longer form such as `provenance:build_manifest:{target}:locale:{lang_code}` is not in the set. `file:{version}`
    reads as `file_family` does."""
    if "blob_family_file_only" in MUT:
        return file_family(family)
    if file_family(family):
        return True
    return any(matches(p, family) and ":" not in family[len(p.rpartition(":")[0]) + 1:] for p in BLOB[1:])


def custody_family(family):
    """`custody:{kind}`, every kind: a holding claim, never a route to bytes (CC 3.1.3.3, CC 2.6.1.4): its digest is another
    row's blob, and serves only as the receipt for that row's fetch."""
    if "custody_serves" in MUT:
        return False
    return matches("custody:{kind}", family)


def approval_family(family):
    """`agent_files:build:{target}`: an approval declares no size of its own (it uses the held tree row's)."""
    return matches("agent_files:build:{target}", family) and ":" not in family[len("agent_files:build:"):]


def installer_family(family):
    """`agent_files:installer:{platform}`: an installer (CC 3.1.2.1). It declares no size of its own either: the size of its own bytes is the
    one the tree blob's one entry states (blob.py `installer_size`), and until that blob is held a fetch of them waits."""
    return matches("agent_files:installer:{platform}", family) and ":" not in family[len("agent_files:installer:"):]


def sized_family(family):
    """A family that declares a size: `file:{version}` (size), the build manifest (build.manifest_size), the tree manifest
    (tree.manifest_size) (CC 2.6.1.4). Every other family that cites a blob declares none; an approval uses the held tree
    row's size (the gates read that), not its own."""
    if "sized_family_wide" in MUT:
        return blob_family(family)
    if file_family(family):
        return True
    return any(matches(p, family) and ":" not in family[len(p.rpartition(":")[0]) + 1:] for p in BLOB[1:3])


def plane_bytes_undeclared(shaping):
    """The FETCH of a blob whose size no row declares (CC 2.6.1.4: every family but the sized three): the fetch is ATTEMPTED on
    the row plane; the bound is enforced on arrival (`arrived` in blob.py), so no refusal is made from a size that is not
    there. none: single; offering: bulk (the unshaped link: its bound is the receiver's ceiling, CC 5.3.2.11, CC 2.6.1.6); shaped-only: row."""
    if shaping == "none":
        return "row" if "none_is_row" in MUT else "single"
    if shaping == "offering":
        return "row" if "fetch_offering_row" in MUT else "bulk"
    if "undeclared_too_large" in MUT:
        return "too_large"
    return "row"


def plane(family, size, shaping, frame_limit=None):
    """A ROW, by its encoded length."""
    frame_limit = FRAME_DEFAULT if frame_limit is None or "frame_limit_fixed" in MUT else frame_limit
    if shaping == "none":
        return "row" if "none_is_row" in MUT else "single"
    if shaping == "offering":
        if size > LARGE_ROW and "offering_size_unread" not in MUT:
            return "bulk"
        return "bulk" if bulk_family(family) else "row"
    if size > SHAPED_FILE_MAX and (
            ("row_of_large_file_refused" in MUT and file_family(family)) or "too_large_any_family" in MUT):
        return "too_large"
    if size > frame_limit and "frame_limit_ignored" not in MUT:
        return "frame_limit"
    return "row"


def plane_bytes(size, shaping):
    """The FETCH of a file's bytes, by the file's declared whole size."""
    if shaping == "none":
        return "row" if "none_is_row" in MUT else "single"
    if shaping == "offering":
        return "row" if "fetch_offering_row" in MUT else "bulk"
    bound = size >= SHAPED_FILE_MAX if "fetch_bound_inclusive" in MUT else size > SHAPED_FILE_MAX
    if bound and "shaped_file_unread" not in MUT:
        return "too_large"
    return "row"
