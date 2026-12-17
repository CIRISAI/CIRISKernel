/-
  Persons.lean: who acts for whom (models/causal_kernel/PERSONS_AND_DEVICES.md R1 to R5, D9, F1 to F4;
  CC 2.6.1.7, 3.1.3.2, 4.4.3.30, 4.5.4, 4.5.13).

  A person has a list of devices: rows that add a key to it and rows that end a key on it. Which of them are in force for
  a reader is a parameter here (`adds`, `ends` hold of rows in force only; DeviceList.tla and the Constitution's
  persons_devices.py say which are). An act by key `k` that names person `p`:
    waits          where nothing held adds `k` to `p`'s list;
    has authority  where, for every end of `k` on that list, the end reaches the act (the act is in the end's past, or the
                   end names it as trusted with what is in its past), or the act has in its past a place on the list given
                   after that end;
    has none       otherwise.
  Proved: the table's rows (the numbers are the page's), that the answer for `p` reads `p`'s list alone, that a further
  end only takes authority and a fallen one only gives it back, that a person is one voice however many devices answer,
  and that a withdrawal ends the signer's own seat and nobody else's. Core Lean 4.14, no Mathlib.
-/
import SeatCount

namespace Persons

section Link
variable {R K P : Type}

/-- The rows as a reader holds them: `past a b`, the row `a` is in `b`'s past; what is in force on the lists. -/
structure View (R K P : Type) where
  past : R → R → Prop
  trans : ∀ a b c, past a b → past b c → past a c
  irrefl : ∀ a, ¬ past a a
  adds : R → K → P → Prop
  ends : R → K → P → Prop
  trusts : R → R → Prop

variable (V : View R K P)

def reaches (e a : R) : Prop := V.past a e ∨ ∃ t, V.trusts e t ∧ (a = t ∨ V.past a t)

def linked (k : K) (p : P) : Prop := ∃ s, V.adds s k p

/-- For each end apart: the end reaches the act, or the act names a place on the list given after that end. -/
def clear (a : R) (k : K) (p : P) : Prop :=
  ∀ e, V.ends e k p → reaches V e a ∨ ∃ s, V.adds s k p ∧ V.past e s ∧ V.past s a

def authority (a : R) (k : K) (p : P) : Prop := linked V k p ∧ clear V a k p
def waits (k : K) (p : P) : Prop := ¬ linked V k p
def none (a : R) (k : K) (p : P) : Prop := linked V k p ∧ ¬ clear V a k p

/-- Every act has exactly one of the three answers. -/
theorem one_answer (a : R) (k : K) (p : P) :
    (authority V a k p ∨ none V a k p ∨ waits V k p) ∧ ¬ (authority V a k p ∧ none V a k p) ∧
    ¬ (authority V a k p ∧ waits V k p) ∧ ¬ (none V a k p ∧ waits V k p) := by
  refine ⟨?_, fun h => h.2.2 h.1.2, fun h => h.2 h.1.1, fun h => h.2 h.1.1⟩
  by_cases hl : linked V k p
  · by_cases hc : clear V a k p
    · exact Or.inl ⟨hl, hc⟩
    · exact Or.inr (Or.inl ⟨hl, hc⟩)
  · exact Or.inr (Or.inr hl)

/-- Rows 1, 2, 3, 6, 7: any key on the list that nothing ends acts for the person, the first key or another. What
    happened to the person's other keys isn't read. -/
theorem any_live_device (a : R) (k : K) (p : P) (hl : linked V k p) (h : ∀ e, ¬ V.ends e k p) : authority V a k p :=
  ⟨hl, fun e he => absurd he (h e)⟩

/-- Rows 4, 5, 8b, 9a, 10, 15: an end that doesn't reach the act, with no later place named by it, leaves it none. -/
theorem unreached_none (a e : R) (k : K) (p : P) (hl : linked V k p) (he : V.ends e k p) (hr : ¬ reaches V e a)
    (hs : ∀ s, V.adds s k p → V.past e s → ¬ V.past s a) : none V a k p := by
  refine ⟨hl, fun hc => ?_⟩
  cases hc e he with
  | inl h => exact hr h
  | inr h => exact h.elim fun s hs' => hs s hs'.1 hs'.2.1 hs'.2.2

/-- Row 4: an act made after the end is not reached by it, where what an end trusts is in its own past or beside it and
    never after it. -/
theorem after_not_reached (a e : R) (h : V.past e a) (ht : ∀ t, V.trusts e t → ¬ V.past e t) : ¬ reaches V e a := by
  intro hr
  cases hr with
  | inl h' => exact V.irrefl a (V.trans a e a h' h)
  | inr h' =>
    obtain ⟨t, h1, h2⟩ := h'
    cases h2 with
    | inl h3 => exact ht t h1 (h3 ▸ h)
    | inr h3 => exact ht t h1 (V.trans e a t h h3)

/-- Rows 8 and 8a: an act every end reaches keeps its authority. -/
theorem reached_stands (a : R) (k : K) (p : P) (hl : linked V k p) (h : ∀ e, V.ends e k p → reaches V e a) :
    authority V a k p := ⟨hl, fun e he => Or.inl (h e he)⟩

/-- Row 9: a place given after every end, in the act's past, gives the authority back. -/
theorem added_back (a s : R) (k : K) (p : P) (hs : V.adds s k p) (ha : V.past s a)
    (h : ∀ e, V.ends e k p → V.past e s) : authority V a k p :=
  ⟨⟨s, hs⟩, fun e he => Or.inr ⟨s, hs, h e he, ha⟩⟩

/-- Row 9b: removed, added back, the act names the new place, and a second removal reaches the act: it stands. -/
theorem removed_twice (a s e₁ e₂ : R) (k : K) (p : P) (hs : V.adds s k p) (ha : V.past s a) (h1 : V.past e₁ s)
    (h2 : reaches V e₂ a) (h : ∀ e, V.ends e k p → e = e₁ ∨ e = e₂) : authority V a k p := by
  refine ⟨⟨s, hs⟩, fun e he => ?_⟩
  cases h e he with
  | inl h' => exact Or.inr ⟨s, hs, h' ▸ h1, ha⟩
  | inr h' => exact Or.inl (h' ▸ h2)

/-- Row 11: the answer for `p` reads `p`'s list alone. Whatever another person's list says of the same key changes
    nothing. -/
theorem own_list_only (W : View R K P) (hp : W.past = V.past) (ht : W.trusts = V.trusts) (a : R) (k : K) (p : P)
    (ha : ∀ s, W.adds s k p ↔ V.adds s k p) (he : ∀ e, W.ends e k p ↔ V.ends e k p) :
    authority W a k p ↔ authority V a k p := by
  simp only [authority, linked, clear, reaches, hp, ht, ha, he]

/-- A further end only takes authority, and an end that falls (row 16) only gives it back. -/
theorem fewer_ends (W : View R K P) (hp : W.past = V.past) (ht : W.trusts = V.trusts) (a : R) (k : K) (p : P)
    (ha : ∀ s, W.adds s k p ↔ V.adds s k p) (he : ∀ e, W.ends e k p → V.ends e k p) (h : authority V a k p) :
    authority W a k p := by
  refine ⟨h.1.elim fun s hs => ⟨s, (ha s).2 hs⟩, fun e hw => ?_⟩
  have := h.2 e (he e hw)
  simpa only [reaches, hp, ht, ha] using this

end Link

/-! ## One person, one voice (R4, R5) -/
section Voice
variable {R K P : Type}

/-- The answers with authority: `said a p v`, the row `a` says `v` for person `p`. A person's voice is `v` where some row
    says `v` and none says anything else. -/
def voice (said : R → P → Bool → Prop) (p : P) (v : Bool) : Prop :=
  (∃ a, said a p v) ∧ ¬ ∃ a, said a p (!v)

/-- Row 14: a person never has both voices. -/
theorem one_voice (said : R → P → Bool → Prop) (p : P) : ¬ (voice said p true ∧ voice said p false) :=
  fun h => h.1.2 h.2.1

/-- Rows 14 and 14a: a yes and a no, whichever devices signed them and whichever came first, is no voice. -/
theorem both_is_none (said : R → P → Bool → Prop) (p : P) (v : Bool) (h1 : ∃ a, said a p true)
    (h2 : ∃ a, said a p false) : ¬ voice said p v := by
  intro h; cases v
  · exact h.2 h1
  · exact h.2 h2

open Classical

/-- The count over persons `U`. -/
noncomputable def count (U : List P) (said : R → P → Bool → Prop) (v : Bool) : Nat := SeatCount.cnt (fun p => voice said p v) U

/-- Row 13: another row that says for a person what a row already says for that person never moves the count. -/
theorem again_counts_once (U : List P) (said : R → P → Bool → Prop) (a b : R) (q : P) (w v : Bool) (h : said a q w) :
    count U (fun r p x => said r p x ∨ (r = b ∧ p = q ∧ x = w)) v = count U said v := by
  unfold count
  apply SeatCount.cnt_congr
  intro p
  have key : ∀ x, (∃ r, said r p x ∨ (r = b ∧ p = q ∧ x = w)) ↔ ∃ r, said r p x := by
    intro x; constructor
    · intro ⟨r, hr⟩
      cases hr with
      | inl h' => exact ⟨r, h'⟩
      | inr h' => exact ⟨a, by rw [h'.2.1, h'.2.2]; exact h⟩
    · intro ⟨r, hr⟩; exact ⟨r, Or.inl hr⟩
  unfold voice
  rw [key v, key (!v)]

/-- R4: who a rule sets apart is set apart as a person. With the act's own person apart, no row of any device of that
    person moves the count. -/
theorem apart_as_person (U : List P) (said said' : R → P → Bool → Prop) (own : P) (v : Bool)
    (h : ∀ r p x, p ≠ own → (said r p x ↔ said' r p x)) :
    SeatCount.cnt (fun p => p ≠ own ∧ voice said p v) U = SeatCount.cnt (fun p => p ≠ own ∧ voice said' p v) U := by
  apply SeatCount.cnt_congr
  intro p
  constructor <;> intro ⟨hp, hv⟩ <;> refine ⟨hp, ?_⟩ <;> simpa only [voice, h _ p _ hp] using hv

end Voice

/-! ## What a withdrawal ends (F1 to F4) -/
section Ends
variable {R P : Type}

/-- Who gives the seats of a row: the founding record, those it lists and who signed; a count; one signer alone. -/
inductive Giver | founding | count | lone
  deriving DecidableEq

structure Seating (P : Type) where
  giver : Giver
  lists : P → Prop
  signed : P → Prop

/-- The seats a row gives. A founding record seats the listed who signed it (F1). -/
def seats (t : Seating P) (p : P) : Prop := t.lists p ∧ (t.giver = .founding → t.signed p)

/-- The seats `w`'s withdrawal of the row ends: its own where the row lists it; else every seat of a row one signer alone
    gave and `w` signed; else none. -/
def takes (t : Seating P) (w p : P) : Prop :=
  (t.lists w ∧ p = w) ∨ (¬ t.lists w ∧ t.giver = .lone ∧ t.signed w ∧ t.lists p)

theorem unlisted_not_seated (t : Seating P) (p : P) (h : ¬ t.lists p) : ¬ seats t p := fun hs => h hs.1

/-- F2: one the row lists ends their own seat, and nobody else's. -/
theorem listed_ends_own (t : Seating P) (w p : P) (h : t.lists w) : takes t w p ↔ p = w := by
  constructor
  · intro ht
    cases ht with
    | inl h' => exact h'.2
    | inr h' => exact absurd h h'.1
  · intro hp; exact Or.inl ⟨h, hp⟩

/-- F3 and F4: in a founding record or a counted row, a signer it doesn't list ends nothing. -/
theorem unlisted_ends_nothing (t : Seating P) (w p : P) (h : ¬ t.lists w) (hg : t.giver ≠ .lone) : ¬ takes t w p := by
  intro ht
  cases ht with
  | inl h' => exact h h'.1
  | inr h' => exact hg h'.2.1

/-- An end of a seat counts where no row in its past already ended that seat (rule 2). `endsSeat r`: `r` ends the seat. -/
def isEnd (past : R → R → Prop) (endsSeat : R → Prop) (r : R) : Prop := endsSeat r ∧ ¬ ∃ q, past q r ∧ endsSeat q

/-- F4: the seated person's leaving, or the count's removal, made after a signer's withdrawal still ends the seat: that
    withdrawal ended nothing, so it is no earlier end. -/
theorem still_leaves (past : R → R → Prop) (t : Seating P) (by' : R → P) (leaves : R → Prop) (r : R) (p : P)
    (hr : leaves r) (hg : t.giver ≠ .lone) (h : ∀ q, past q r → ¬ leaves q ∧ ¬ t.lists (by' q)) :
    isEnd past (fun q => leaves q ∨ takes t (by' q) p) r := by
  refine ⟨Or.inl hr, fun ⟨q, hq, he⟩ => ?_⟩
  cases he with
  | inl h' => exact (h q hq).1 h'
  | inr h' => exact unlisted_ends_nothing t (by' q) p (h q hq).2 hg h'

/-- When everyone listed has left, nobody is seated. -/
theorem all_leave (t : Seating P) (gone : P → Prop) (h : ∀ p, t.lists p → ∃ w, gone w ∧ takes t w p) :
    ¬ ∃ p, seats t p ∧ ¬ ∃ w, gone w ∧ takes t w p := fun ⟨p, hs, hn⟩ => hn (h p hs.1)

end Ends
end Persons

#print axioms Persons.one_answer
#print axioms Persons.any_live_device
#print axioms Persons.unreached_none
#print axioms Persons.after_not_reached
#print axioms Persons.reached_stands
#print axioms Persons.added_back
#print axioms Persons.removed_twice
#print axioms Persons.own_list_only
#print axioms Persons.fewer_ends
#print axioms Persons.one_voice
#print axioms Persons.both_is_none
#print axioms Persons.again_counts_once
#print axioms Persons.apart_as_person
#print axioms Persons.unlisted_not_seated
#print axioms Persons.listed_ends_own
#print axioms Persons.unlisted_ends_nothing
#print axioms Persons.still_leaves
#print axioms Persons.all_leave
