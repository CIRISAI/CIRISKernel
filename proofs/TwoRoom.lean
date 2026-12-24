/-!
The one chat of two persons: which of their rooms of two it is, as a function of the facts held.

Facts: room `r` was founded, its founding row dated `t`; person `p` (0 or 1) was given seating `n` in `r`; seating `n` of `p` in
`r` is over (left, removed). Persons 0 and 1 are the pair; any other number is a third person. Persons and not keys: any device of a person seats the person. A person can be seated again: that is
another seating. Nothing else is a fact: no invitation, no clock, no arrival time, no mark a device keeps.

`chat`: among the rooms both persons are seated in now, and nobody else, the one founded last (the date, then the id).
-/
namespace TwoRoom

inductive Fact where
  | founded (r t : Nat)
  | seat (r p n : Nat)
  | over (r p n : Nat)
deriving DecidableEq

open Fact

/-- Person `p` is seated in `r` now: some seating of theirs is not over. -/
def Seated (h : List Fact) (r p : Nat) : Prop := ∃ n, seat r p n ∈ h ∧ over r p n ∉ h

/-- A room as the choice reads it: its founding date, and its id. Both are in it now, and no third person is: what is written to the
one is never read by another. -/
def Full (h : List Fact) (x : Nat × Nat) : Prop :=
  founded x.2 x.1 ∈ h ∧ Seated h x.2 0 ∧ Seated h x.2 1 ∧ ∀ p, 2 ≤ p → ¬ Seated h x.2 p

/-- Founded no later: by date, then by id. -/
def Le (a b : Nat × Nat) : Prop := a.1 < b.1 ∨ (a.1 = b.1 ∧ a.2 ≤ b.2)

instance (a b : Nat × Nat) : Decidable (Le a b) := by unfold Le; infer_instance

theorem Le.refl (a) : Le a a := Or.inr ⟨rfl, Nat.le_refl _⟩
theorem Le.trans {a b c} (x : Le a b) (y : Le b c) : Le a c := by unfold Le at *; omega
theorem Le.total (a b) : Le a b ∨ Le b a := by unfold Le; omega
theorem Le.antisymm {a b : Nat × Nat} (x : Le a b) (y : Le b a) : a = b := by
  unfold Le at *; exact Prod.ext (by omega) (by omega)

def last : List (Nat × Nat) → Option (Nat × Nat)
  | [] => none
  | a :: l => match last l with
    | none => some a
    | some b => some (if Le b a then a else b)

theorem last_none {l} : last l = none ↔ l = [] := by
  cases l with
  | nil => simp [last]
  | cons a l => simp only [last]; cases last l <;> simp

theorem last_some {l i} : last l = some i ↔ i ∈ l ∧ ∀ j ∈ l, Le j i := by
  induction l generalizing i with
  | nil => simp [last]
  | cons a l ih =>
    simp only [last]
    cases hl : last l with
    | none =>
      have e : l = [] := last_none.mp hl
      subst e
      simp only [Option.some.injEq, List.mem_singleton, forall_eq]
      exact ⟨fun e => ⟨e.symm, e ▸ Le.refl _⟩, fun e => e.1.symm⟩
    | some b =>
      have hb := (ih (i := b)).mp hl
      by_cases hab : Le b a
      · simp only [hab, if_true, Option.some.injEq, List.mem_cons, forall_eq_or_imp]
        constructor
        · intro e; subst e
          exact ⟨Or.inl rfl, Le.refl _, fun j hj => (hb.2 j hj).trans hab⟩
        · rintro ⟨h1, h2, _⟩
          rcases h1 with h1 | h1
          · exact h1.symm
          · exact Le.antisymm h2 ((hb.2 i h1).trans hab)
      · have ba : Le a b := (Le.total a b).resolve_right hab
        simp only [hab, if_false, Option.some.injEq, List.mem_cons, forall_eq_or_imp]
        constructor
        · intro e; subst e
          exact ⟨Or.inr hb.1, ba, hb.2⟩
        · rintro ⟨h1, _, h3⟩
          rcases h1 with h1 | h1
          · exact absurd (h1 ▸ h3 b hb.1) hab
          · exact Le.antisymm (h3 b hb.1) (hb.2 i h1)

def seatedB (h : List Fact) (r p : Nat) : Bool :=
  h.any fun f => match f with
    | seat r' p' n => decide (r' = r ∧ p' = p ∧ over r p n ∉ h)
    | _ => false

theorem seatedB_iff {h r p} : seatedB h r p = true ↔ Seated h r p := by
  simp only [seatedB, List.any_eq_true, Seated]
  constructor
  · rintro ⟨f, hf, e⟩
    cases f with
    | seat r' p' n => simp only [decide_eq_true_eq] at e; obtain ⟨rfl, rfl, x⟩ := e; exact ⟨n, hf, x⟩
    | founded => cases e
    | over => cases e
  · rintro ⟨n, hn, x⟩
    exact ⟨_, hn, by simp only [decide_eq_true_eq]; exact ⟨trivial, trivial, x⟩⟩

def thirdB (h : List Fact) (r : Nat) : Bool :=
  h.any fun f => match f with
    | seat _ p _ => decide (2 ≤ p) && seatedB h r p
    | _ => false

theorem thirdB_iff {h r} : thirdB h r = false ↔ ∀ p, 2 ≤ p → ¬ Seated h r p := by
  constructor
  · intro e p hp s
    obtain ⟨n, hn, _⟩ := id s
    have : thirdB h r = true := by
      simp only [thirdB, List.any_eq_true]
      exact ⟨_, hn, by simp [hp, seatedB_iff.mpr s]⟩
    rw [e] at this; cases this
  · intro a
    cases e : thirdB h r with
    | false => rfl
    | true =>
      simp only [thirdB, List.any_eq_true] at e
      obtain ⟨f, _, g⟩ := e
      cases f with
      | seat r' p n =>
        simp only [Bool.and_eq_true, decide_eq_true_eq] at g
        exact absurd (seatedB_iff.mp g.2) (a p g.1)
      | founded => cases g
      | over => cases g

def cand (h : List Fact) : List (Nat × Nat) :=
  h.filterMap fun f => match f with
    | founded r t => if seatedB h r 0 && seatedB h r 1 && !thirdB h r then some (t, r) else none
    | _ => none

def chat (h : List Fact) : Option (Nat × Nat) := last (cand h)

theorem mem_cand {h x} : x ∈ cand h ↔ Full h x := by
  rw [Full, ← thirdB_iff, ← seatedB_iff, ← seatedB_iff]
  simp only [cand, List.mem_filterMap]
  constructor
  · rintro ⟨f, hf, e⟩
    cases f with
    | founded r t =>
      simp only at e
      split at e
      · next c => cases e; simp only [Bool.and_eq_true, Bool.not_eq_true'] at c; exact ⟨hf, c.1.1, c.1.2, c.2⟩
      · cases e
    | seat => cases e
    | over => cases e
  · rintro ⟨a, b, c, d⟩
    exact ⟨_, a, by simp [b, c, d]⟩

/-- What the chat is: a room both are in now, and none both are in now was founded later. -/
theorem chat_some {h i} : chat h = some i ↔ Full h i ∧ ∀ j, Full h j → Le j i := by
  simp only [chat, last_some, mem_cand]

/-- There is no chat only where there is no room both are in: such a room is never passed over. -/
theorem chat_none {h} : chat h = none ↔ ∀ x, ¬ Full h x := by
  unfold chat
  rw [last_none, List.eq_nil_iff_forall_not_mem]
  exact ⟨fun a x f => a x (mem_cand.mpr f), fun a x m => a x (mem_cand.mp m)⟩

/-- The same facts give the same chat, in any order and with any repeats. -/
theorem chat_same {a b : List Fact} (e : ∀ f, f ∈ a ↔ f ∈ b) : chat a = chat b := by
  have hf : ∀ x, Full a x ↔ Full b x := fun x => by simp only [Full, Seated, e]
  cases hb : chat b with
  | none => rw [chat_none] at hb ⊢; exact fun x f => hb x ((hf x).mp f)
  | some i =>
    rw [chat_some] at hb ⊢
    exact ⟨(hf i).mpr hb.1, fun j f => hb.2 j ((hf j).mp f)⟩

/-- The choice moves only for one of two reasons: its room is no longer the two's alone (one left, or a third came in), or a room founded
later is. -/
theorem chat_moves {a b : List Fact} {i} (_h : chat a = some i) (m : chat b ≠ some i) :
    ¬ Full b i ∨ ∃ j, Full b j ∧ Le i j ∧ j ≠ i := by
  by_cases f : Full b i
  · refine Or.inr (Classical.byContradiction fun n => m (chat_some.mpr ⟨f, fun j g => ?_⟩))
    rcases Le.total j i with x | x
    · exact x
    · by_cases e : j = i
      · exact e ▸ Le.refl _
      · exact absurd ⟨j, g, x, e⟩ n
  · exact Or.inl f

/-- While nobody leaves and no third person comes in, more facts only move the choice to a room founded later, never back. -/
theorem chat_rises {a b : List Fact} {i} (sub : ∀ f, f ∈ a → f ∈ b) (stay : ∀ r p n, over r p n ∈ b → over r p n ∈ a)
    (two : ∀ r p, 2 ≤ p → ¬ Seated b r p) (h : chat a = some i) : ∃ j, chat b = some j ∧ Le i j := by
  have s : ∀ r p, Seated a r p → Seated b r p := fun r p ⟨n, x, y⟩ => ⟨n, sub _ x, fun z => y (stay _ _ _ z)⟩
  have ha := (chat_some.mp h).1
  have fb : Full b i := ⟨sub _ ha.1, s _ _ ha.2.1, s _ _ ha.2.2.1, fun p hp => two _ p hp⟩
  cases hb : chat b with
  | none => exact absurd fb (chat_none.mp hb i)
  | some j => exact ⟨j, rfl, (chat_some.mp hb).2 i fb⟩

/-- THE SENTENCE, both on this rule. Take any devices of the two persons. Each starts from its own facts and receives others in its own
order; each accepted what it accepted by whatever rule, with whatever clock. Once every device holds the same facts, all write into one
room, and there is one as soon as any room has both. -/
theorem one_room (device : Nat → List Fact) (all : List Fact) (arrived : ∀ d f, f ∈ device d ↔ f ∈ all) :
    (∀ d e, chat (device d) = chat (device e)) ∧ ((∃ x, Full all x) → ∃ r, ∀ d, chat (device d) = some r) := by
  have k : ∀ d, chat (device d) = chat all := fun d => chat_same (arrived d)
  refine ⟨fun d e => (k d).trans (k e).symm, fun ⟨x, fx⟩ => ?_⟩
  cases hc : chat all with
  | none => exact absurd fx (chat_none.mp hc x)
  | some r => exact ⟨r, fun d => (k d).trans hc⟩

/-- A device that keeps its own note of the chat and stays with it while both are in that room (server 0.7.7). -/
def noted (note : Nat × Nat) (h : List Fact) : Option (Nat × Nat) :=
  if note ∈ cand h then some note else chat h

/-- Two rooms with both in them: room 1 founded at 10, room 2 founded at 20. -/
def two : List Fact := [founded 1 10, seat 1 0 0, seat 1 1 0, founded 2 20, seat 2 0 0, seat 2 1 0]

/-- THE SENTENCE IS FALSE for one person on this rule and the other on a kept note: every fact has arrived, and they write apart. -/
example : chat two = some (20, 2) ∧ noted (10, 1) two = some (10, 1) := by decide

/-- ... and for two persons who both keep notes. -/
example : noted (10, 1) two ≠ noted (20, 2) two := by decide

/-- It holds for a kept note exactly where the note agrees; with one room that has both, a note on it always does. -/
theorem noted_one {h : List Fact} {x} (f : Full h x) (only : ∀ y, Full h y → y = x) (note) (n : Full h note) :
    noted note h = some x ∧ chat h = some x := by
  have c : chat h = some x := chat_some.mpr ⟨f, fun j g => only j g ▸ Le.refl _⟩
  have e := only note n
  subst e
  exact ⟨by simp [noted, mem_cand.mpr f], c⟩

/-- Started over: the old room shows both for ever, the new one is founded later. The new one is the chat. -/
example : chat [founded 1 10, seat 1 0 0, seat 1 1 0, founded 0 50, seat 0 0 0, seat 0 1 0] = some (50, 0) := by decide

/-- Someone leaves the chat and an older duplicate still has both: the duplicate is the chat again. -/
example : chat (over 2 0 0 :: two) = some (10, 1) := by decide

/-- A third person in the later room: it is not the chat, and the older one is. -/
example : chat (seat 2 7 0 :: two) = some (10, 1) := by decide

/-- Seated again in a room they left: it is a candidate again. -/
example : chat (over 2 0 0 :: seat 2 0 1 :: two) = some (20, 2) := by decide

/-- A date capped at each store's own admission time is another fact on each device: the same rows, two answers. -/
example : last [(min 90 30, 1), (40, 2)] ≠ last [(min 90 60, 1), (40, 2)] := by decide

end TwoRoom

#print axioms TwoRoom.chat_some
#print axioms TwoRoom.chat_none
#print axioms TwoRoom.chat_same
#print axioms TwoRoom.chat_moves
#print axioms TwoRoom.chat_rises
#print axioms TwoRoom.one_room
#print axioms TwoRoom.noted_one
