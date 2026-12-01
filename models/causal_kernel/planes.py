"""
planes.py: WHICH LINK A THING RIDES (CC 5.4.3, "Two planes"; "Who holds shaped links, and what rides them").
The Rust twin is `planes::plane`, `planes::bulk_family` and `planes::file_family`.

plane(family, size, shaping, frame_limit=None) -> one of
    single                no shaping was agreed: one link, everything rides it
    row                   the shaped link
    bulk                  the unshaped link beside a shaped one (an offering pair's chat and files)
    too_large             a FILE of more than 16 KiB by its whole size on a shaped-only link (the TEXT's refusal)
    frame_limit           another row over the link's own frame limit on a shaped-only link: EDGE's transport limit,
                          an input per link (`frame_limit`), never the text's rule
shaping is "none" | "offering" | "shaped_only". `size` is the row's statement length, or the declared size of a byte
fetch (a file's whole size: a chunk of a large file is as large as the file).

The bulk families (one explicit list, for 0.6): chat:*, file:{version}, stream:head, delivery_ack:{stream_id}. A pattern
matches a family name: `*` or `{name}` as the last segment is any non-empty rest, other segments equal.

Planted breaks (MUT), each must change a case of check_planes.py:
    chat_not_bulk          chat is not a bulk family
    offering_size_unread   an offering pair's row over 64 KiB is not bulk
    shaped_file_unread     a large file crosses a shaped-only link
    frame_limit_ignored    no row is refused for its size on a shaped-only link
    frame_limit_fixed      the frame limit is 64 KiB and 64 bytes whatever the link says
    file_prefix_loose      `file:` with nothing after it is a file family
    too_large_any_family   any row over 16 KiB on a shaped-only link is too large, not only a file
    none_is_row            an unshaped link chooses the row plane
    head_not_bulk          a stream's head is not a bulk family
"""
import sys

sys.dont_write_bytecode = True

MUT = set()
SHAPED_FILE_MAX = 16384  # the shaped-only file refusal only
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


def plane(family, size, shaping, frame_limit=None):
    frame_limit = FRAME_DEFAULT if frame_limit is None or "frame_limit_fixed" in MUT else frame_limit
    if shaping == "none":
        return "row" if "none_is_row" in MUT else "single"
    if shaping == "offering":
        if size > LARGE_ROW and "offering_size_unread" not in MUT:
            return "bulk"
        return "bulk" if bulk_family(family) else "row"
    if size > SHAPED_FILE_MAX and (file_family(family) or "too_large_any_family" in MUT) \
            and "shaped_file_unread" not in MUT:
        return "too_large"
    if size > frame_limit and "frame_limit_ignored" not in MUT:
        return "frame_limit"
    return "row"
