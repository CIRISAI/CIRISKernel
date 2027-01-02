Tree: `origin/release-0.22.0-tree` at `b97e6c91` (unbroken tree: `cargo test --release` exit 0, no FAILED, no stack overflow).
Counts: 367 plants run on GitHub, 44 on the coordinator's box, 20 here (`PLANTS_TREE_TESTED=1 PLANTS_ONLY_FILE=<the 20 names>`: 20 of 20 caught).

| Plant | Result | What failed or what was done |
|---|---|---|
| commit door: a group id that is not the row's is read | caught | a test of the crate failed with the line broken (the near tests of `src/mls.rs`, or the whole suite); the text of the plant was found in the file, so nothing was mended |
| commit door: an external Commit is read | caught | a test of the crate failed with the line broken (the near tests of `src/mls.rs`, or the whole suite); the text of the plant was found in the file, so nothing was mended |
| committer duty: a device that asked is not added again | caught | a test of the crate failed with the line broken (the near tests of `src/mls.rs`, or the whole suite); the text of the plant was found in the file, so nothing was mended |
| committer duty: a device that holds no seat is added | caught | a test of the crate failed with the line broken (the near tests of `src/mls.rs`, or the whole suite); the text of the plant was found in the file, so nothing was mended |
| committer duty: a KeyPackage that is not served is named | caught | a test of the crate failed with the line broken (the near tests of `src/mls.rs`, or the whole suite); the text of the plant was found in the file, so nothing was mended |
| committer duty: a withdrawal answered is named again | caught | a test of the crate failed with the line broken (the near tests of `src/mls.rs`, or the whole suite); the text of the plant was found in the file, so nothing was mended |
| committer duty: a withdrawal by a key that did not sign the vouch is named | caught | a test of the crate failed with the line broken (the near tests of `src/mls.rs`, or the whole suite); the text of the plant was found in the file, so nothing was mended |
| committer duty: no leaf is removed | caught | a test of the crate failed with the line broken (the near tests of `src/mls.rs`, or the whole suite); the text of the plant was found in the file, so nothing was mended |
| committer duty: the withdrawals are not in the past the leaves are read in | caught | a test of the crate failed with the line broken (the near tests of `src/mls.rs`, or the whole suite); the text of the plant was found in the file, so nothing was mended |
| device duty: a Commit that took its leaf out asks for nothing | caught | a test of the crate failed with the line broken (the near tests of `src/mls.rs`, or the whole suite); the text of the plant was found in the file, so nothing was mended |
| device duty: a device that holds no seat asks | caught | a test of the crate failed with the line broken (the near tests of `src/mls.rs`, or the whole suite); the text of the plant was found in the file, so nothing was mended |
| device duty: a device with a withdrawal not answered asks again | caught | a test of the crate failed with the line broken (the near tests of `src/mls.rs`, or the whole suite); the text of the plant was found in the file, so nothing was mended |
| device duty: a line it cannot follow asks for nothing | caught | a test of the crate failed with the line broken (the near tests of `src/mls.rs`, or the whole suite); the text of the plant was found in the file, so nothing was mended |
| device duty: a start whose rows are held is not applied | caught | a test of the crate failed with the line broken (the near tests of `src/mls.rs`, or the whole suite); the text of the plant was found in the file, so nothing was mended |
| device duty: the host's ask is not read | caught | a test of the crate failed with the line broken (the near tests of `src/mls.rs`, or the whole suite); the text of the plant was found in the file, so nothing was mended |
| door: a member not seated is absent, not ended | caught | a test of the crate failed with the line broken (the near tests of `src/mls.rs`, or the whole suite); the text of the plant was found in the file, so nothing was mended |
| door: a vouch not yet begun or with no term is not absent | caught | a test of the crate failed with the line broken (the near tests of `src/mls.rs`, or the whole suite); the text of the plant was found in the file, so nothing was mended |
| door: a vouch presented before its valid_from is lapsed, not absent | caught | a test of the crate failed with the line broken (the near tests of `src/mls.rs`, or the whole suite); the text of the plant was found in the file, so nothing was mended |
| door: a vouch that states no suite of the text is read | caught | a test of the crate failed with the line broken (the near tests of `src/mls.rs`, or the whole suite); the text of the plant was found in the file, so nothing was mended |
| door: the last refusal is named, not the first | caught | a test of the crate failed with the line broken (the near tests of `src/mls.rs`, or the whole suite); the text of the plant was found in the file, so nothing was mended |

The runner now takes `PLANTS_ONLY_FILE=<path>` (a file of exact plant names, one a line): it fills the list `PLANTS_SINCE` fills, both set is an error, and a name no plant has is reported at the end (`named but not in the script: ...`) and fails the run. The summary line stays last.
