# Every row of the tables in a shape (`check_shapes.py`, `data/shapes_owed.tsv`)

What is asked: every act, family and policy of the tables is named by a shape, so that the scenes are exhaustive up to a stated size (the freeze of 1.0, criterion 11). A shape is a
way to write the acts of a scene at the level of the wire; the rewritten scenes must be read as the short form is. Read the head of `check_shapes.py` first.

## The shapes

| Shape | What it writes | Names |
|---|---|---|
| A, B (and /via, /leave_a, /leave_r) | an admission of a member or agent of a community: cosigned, or proposed and accepted | `admit` member and agent of a community, with its two policies, and the membership family's leaving rows |
| W (new) | each counted row of a fixed act as the table writes it: it states its act's one policy | each act and policy of a fixed act that a scene writes (18 rows on the first run) |
| N (new) | the same row with no policy word (the acts table: a `fixed` act "takes that one row and states none") | checked on the acts not listed below |
| N! (new) | the policy word dropped from the acts the model reads by that word | nothing: it is expected to differ, see the findings |

A row is named by a shape only where the scenes of a check really write it and the rewritten cases are read. A row that no scene writes stays owed: the scenes are then what is missing.

## The plan: what is owed and what would name it

Counts are rows of `data/shapes_owed.tsv` (226 after this step; 244 before).

| Group | Rows (acts + policies) | The shape that would name it | Scenes that would be rewritten |
|---|---|---|---|
| A: roster acts in a family, an affiliation, an infrastructure room (admit, remove, keeps; the policies `cosigned_act`, `family_lone_admit`, `affiliation_member_action`, `community_remove` for `keeps`) | 31 | W and N, once a scene writes the act; the row-choice acts (admit member family, the affiliation acts) one shape for each listed policy | `check_admission`, `check_agent_removal`, `check_family_*`: none of their scenes is among the three sets of `check_shapes.py` yet |
| B: duty and seat acts (duty_confer, duty_withdraw, seat_confer, seat_withdraw for detect and license, recall, accept trust_edge) | 23 | W and N on `agent_seat`'s scenes for the duty rows; seat_confer and seat_withdraw need scenes of `check_duty_seats` | `agent_seat` (duty_confer 28 rows, recall 1 row are written already and were named by W) |
| C: moderation (lift act, moderation_fallback, quarantine, slash, takedown) | 12 | W and N on the scenes of `check_moderation`, `check_objection`; affiliation rows one shape for each of their two policies | not in the three sets |
| D: record changes (record_change, dissolve, change content, change irreversible, in a community, a family, an infrastructure room, an affiliation) | 22 | W and N; the `&` policy of the community (`cosigned_act&default_standing`) is two counts in one act: a shape for each half | `check_charter`, `check_regime` |
| E: accord (halt_confirm, resume, standing_act, purge) | 8 | W and N | `check_accord_*` |
| F: others (finding, poll, replace) | 6 | W and N | `check_poll`, `check_custody` |
| G: the bodies of the families (15 families, 109 members: each rule and each member of a family's body) | 124 | a row of the family in each of its members, each written, ended and withdrawn as the family's body lets; the largest group and the last | the family checks |

The order: groups are worked largest first, but a group is worked only where its scenes are in the three sets (`key_person`, `key_kind`, `agent_seat`) or are added to them; the first step is to add
each check that asks about the group's acts to `sets()`.

## What this step did

W and N over the three sets. W rewrote 165 cases (each counted row of a fixed act stated as the table writes it) and every answer is the short form's. N rewrote 57 cases with the word dropped and every
answer is the short form's. That names the acts and policies the scenes write (18 rows): admit key self and voice, remove key self and voice, duty_confer, election_seating, lift agent in a community,
remove member and agent in a community, with their policies.

## Findings: a fixed act whose row the model reads by its stated word

N! drops the policy word from the five acts below and five cases (three of `key_person`, two of `key_kind`) then read differently:

- an `election_seating` row with no word (`the electorate by person (KP4)`): with the word, D's ballot counts for the member (True); with no word it does not (False). `act_of` says the election "is not answered safely" by the shape: it is read from the stated word, on purpose (`seat.py`, `act_of`).
- a removal of a key of a self roster with no word (`the one-key residual: a roster whose only live key is the genesis key cannot evict it`): with the word it evicts nothing (False); with no word the model says it evicts (True).
- an add of a key to a self roster with no word (`a change on a landed head names the answers it landed by in cites`: True with the word, False without; and in `key_kind` `the same, the key added over the record that says node`: the key is added with the word and not without): the row is read as a self-roster change only where it states `self_roster_add` or `self_roster_evict` (`seat.py`, `SELF_ROSTER_POLICIES`), though `act_of` reads the act by its shape and the acts table says of a `fixed` act that it "takes that one row and states none".

The text, CC 3.3.6.4 (rc26): "A revocation of the pair that carries no roster-door vote does not evict." That decides the removal: a row that carries no roster-door vote evicts nothing, so the model's answer for the wordless removal (it evicts) is the difference to mend. It decides nothing for the add, and no sentence says whether a row of scope `self` that states no word counts as the roster's add.

The question for the Constitution: does a row of scope `self` over a self roster that states no policy word count as the roster's add, and does an election's seating that states no word count as a seating? The acts table says a `fixed` act "takes that one row and states none"; the model accepts none or its own (`seat.py`, `in_force`).

Not mended here (`seat.py` is not this piece's). When the model reads these acts by their shape, N! no longer differs; the check then fails, and the five acts come off `WORD_READ`.

## Rows no shape can name (the exceptions)

`data/shapes_exceptions.tsv` lists, with a reason beside each, a row of the tables that no producer can write (a reading aid, a row of another layer). The check reads it: a row there that the tables no
longer hold, or that a shape names now, fails. It is empty so far: no row owed has yet been found to be such a row.
