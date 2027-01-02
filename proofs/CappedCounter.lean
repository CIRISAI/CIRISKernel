/-
  CappedCounter.lean — the kernel's finality by receipts, read as the capped counter of "Complete CALM"

  The paper. Joseph M. Hellerstein, "Complete CALM: A Unified Criterion for Coordination", arXiv 2602.09435,
  version 6 of 1 December 2026. Section 5.2 and Appendix E.3 give an example: a counter capped at 9 in
  front of a threshold test at 10. Alone, the test needs a commitment to answer "no". Behind the capped
  counter it needs none, because the counter never emits a count the test would answer "yes" to.

  The kernel. `Settled.cutMetAt` asks whether `t` distinct members at a head say cut on an act. Alone its
  answer is not final: more rows can make it true. `Settled.say_settled_final`: once n - t + 1 of the n
  members at the head have acknowledged the act, no cut is met there in any extension.

  The question. Is the second an instance of the first, and where does it stop being one?

  What this file checks.
    Part 1  The paper's definitions for a function, written out: monotone (Definition 2), the table of a
            function (Definition 1), the canonical state (Equation 2), the upper fiber and a legal output
            (Definitions 5 to 7), a sufficient guard (Definition 41), the Guard test (Proposition 8,
            `guard_test`) and Proposition 9(2) (`prop9_2`). One lemma carries both instances below
            (`capped_legal`): where the upstream stage stays inside a set on which the downstream stage is
            constant, the answer of the two together is a legal output. It asks nothing else of the
            upstream stage. Also a free termination state, Definition 3 of Power, Koutris and Hellerstein,
            "The Free Termination Property of Queries Over Time" (ICDT 2025, arXiv 2502.00222). For a
            function it is a legal output with equality as the order on outputs (`freeTerm_iff_legal`).
    Part 2  The paper's example for any cap and any threshold, and with 9 and 10 (`paper_example`). The
            capped counter guards the test exactly when the cap is below the threshold (`capc_guards_iff`).
    Part 3  Two counting lemmas on lists.
    Part 4  The kernel's test at a head is the threshold test at `t` applied to a count, the number of
            members with a say (`cutMet_iff_count`). In every extension of a set that count is at most n
            less the acknowledgements the set holds (`sayCount_le_cap`). So above a settled set the count
            is capped below `t`, and "no cut is met" is a legal output (`count_capped_legal`,
            `count_guards`): the paper's 9 and 10 are n - a and t. `Settled.say_settled_final` and
            `Settled.countsAt_final` are proved again through the cap, their statements unchanged
            (`same_statements`). At a head the threshold is exact: no cut is met in any extension exactly
            when n - t + 1 members have acknowledged (`final_iff_settledAt`, `receipts_needed`). What the
            kernel computes is the monotone answer "held and settled", which is true exactly when "the act
            counts" is true and final (`settled_mono_fn`, `settled_iff_counts_final`). In the words of the
            Free Termination paper, the sets that hold the act and are settled are the free termination
            states of "the act counts" with the answer yes (`freeTerm_counts_iff_settled`); its Appendix B
            says a two-phase set has none. With one voice enough to cut, the threshold is every member,
            which has the shape of the election in the paper's Appendix G.1 (`one_can_cut_needs_all`).
            Proposition 9(2) applies as written when the value passed between the stages is the two sets
            of voices, those that voted to cut and those that acknowledged (`cutMet_mono_above`). Older
            heads: the receipts are enough against a head whose members are all members still
            (`countsFrom_final_subset`).
    Part 5  A model of two heads and five voices. The cap is reached (`Model.cap_attained`). One receipt
            short, two more rows change the answer (`Model.one_short`). A receipt lowers the count
            (`Model.count_falls`). An act settled at its head is voided by a cut naming an older head whose
            members differ (`Model.settled_yet_voided`).

  Where the kernel differs from the paper's example.
    1  The cap is not a property of the upstream stage over all its inputs. It holds above a settled set,
       and receipts, which are inputs, establish it. Over all inputs the kernel's answer is not monotone
       (`Model.counts_not_mono`).
    2  The paper's counter is monotone. The kernel's count is not: a receipt lowers it
       (`Model.count_not_mono`). The conclusion does not need it to be (`capped_legal`).
    3  Two counts are at work. Receipts only accumulate, and settled is a threshold test at n - t + 1 on
       their number (`settledAt_iff_tst`, `settledAt_mono`). That first test guards the second.
    4  The count that is capped is of voices with a say, not of votes. Every member may have voted to cut
       (`Model.cap_attained`). This rests on the kernel's rule 6, one say (`Settled.ack_never_yes`).

  What is assumed, and what is weak.
    - The paper's definitions are copied by hand, for functions only and at canonical states, which are the
      states input alone reaches. Tables with several outputs at an input, runs and commitments as events
      are left out. Part 1 fixes the words; its lemmas are a line or two each and are not the paper's
      theorems proved again. No public copy of the paper's own Lean proofs was found (searched 2 January
      2027), so nothing here is checked against them. The Free Termination definition is copied by hand
      too, with "reaches" read as "is extended by": any larger set, not only one reached by finitely many
      insertions.
    - "Necessary" assumes the members at a head are listed without repeats, and that each member that has
      not acknowledged can still sign a cut (`canStillCut`), as `havail` does in
      `Settled.final_iff_settled`.
    - An acknowledgement is whatever row `isAck` marks, a parameter here as in `Settled.lean` Part 12, whose
      say rule reads a voice's rows at a head whatever their order. The text's receipt is a clean one, with
      no cut of the act by the same key in its own past; only Part 9 of `Settled.lean` reads it so.
    - A set of rows is any predicate and an extension is any superset. Nothing is proved here about
      signatures, digests, delivery or the Rust crate.
    - Receipts at the act's head cap the count at that head, and at an older head whose members are all
      members still. Under rule 4 read from the head the cut names, a cut naming an older head by members
      that have left voids a settled act (`Model.settled_yet_voided`). KERNEL.md states this limit. Its
      answer holds only for a reader that has acknowledged the act's head (`Reader.line_voids_old_fork`,
      not used here). The model shows what the definitions of `Settled.lean` allow. Those definitions do
      not carry the kernel's rule for the rows of a removed key, so the model is not an attack run against
      the crate.
    - The arithmetic is quorum intersection, as the kernel's README says of its own (Gifford 1979; Malkhi
      and Reiter 1998). None of it is new.

  Core Lean 4.14, no Mathlib, no `sorry`, no axioms beyond core. Imports Settled.lean.
-/
import Settled

namespace Kernel

namespace CappedCounter

open Order Relation Causal Settled

/-! ## Part 1. The paper's definitions, for a function -/

section Paper

variable {I M O : Type}

/-- Definition 2, functional monotonicity: a larger input only extends the output. -/
def Mono (leI : I → I → Prop) (leO : O → O → Prop) (f : I → O) : Prop :=
  ∀ i j, leI i j → leO (f i) (f j)

/-- Definition 1: the possibility table of a function holds the rows `(i, f i)`. -/
def table (f : I → O) : I → O → Prop := fun i o => o = f i

/-- Equation (2): the canonical state at `i` keeps every row of `P` whose input extends `i`. -/
def canon (leI : I → I → Prop) (P : I → O → Prop) (i : I) : I → O → Prop :=
  fun k o => leI i k ∧ P k o

/-- Definitions 5 and 6: the upper fiber of a state with table `R` is the outputs of the rows of `R`. -/
def upperFiber (R : I → O → Prop) : O → Prop := fun u => ∃ k, R k u

/-- Definition 7: `o` is a legal output when every output in the upper fiber extends it. -/
def LegalOut (leO : O → O → Prop) (R : I → O → Prop) (o : O) : Prop :=
  ∀ u, upperFiber R u → leO o u

/-- Appendix E.3: "For a function f, the output f(i) is a legal output at σ(i) exactly when
    f(i) ⪯ f(k) for every k ⪰ i." -/
def LegalAt (leI : I → I → Prop) (leO : O → O → Prop) (f : I → O) (i : I) : Prop :=
  ∀ k, leI i k → leO (f i) (f k)

/-- The sentence of Appendix E.3 follows from Definitions 1, 5, 6 and 7 and Equation (2) as written above. -/
theorem legalOut_canon (leI : I → I → Prop) (leO : O → O → Prop) (f : I → O) (i : I) :
    LegalOut leO (canon leI (table f) i) (f i) ↔ LegalAt leI leO f i :=
  ⟨fun h k hk => h (f k) ⟨k, hk, rfl⟩,
   fun h u ⟨k, hk, hu⟩ => by
    have e : u = f k := hu
    subst e
    exact h k hk⟩

/-- Proposition 2 at canonical states: a function is monotone exactly when its output is legal at the
    canonical state of every input. -/
theorem mono_iff_legal (leI : I → I → Prop) (leO : O → O → Prop) (f : I → O) :
    Mono leI leO f ↔ ∀ i, LegalAt leI leO f i :=
  ⟨fun h i k hk => h i k hk, fun h i j hij => h i j hij⟩

/-- Definition 3 of Power, Koutris and Hellerstein, "The Free Termination Property of Queries Over Time"
    (ICDT 2025, arXiv 2502.00222), with "reaches" read as the input order: `i` is a free termination state
    of `f` when `f` gives the same answer at every input at or above `i`. -/
def FreeTerm (leI : I → I → Prop) (f : I → O) (i : I) : Prop :=
  ∀ k, leI i k → f i = f k

/-- Where the two papers meet, for a function. A free termination state is an input at whose canonical
    state the output is legal when every answer must be final, that is, with equality as the order on
    outputs. -/
theorem freeTerm_iff_legal (leI : I → I → Prop) (f : I → O) (i : I) :
    FreeTerm leI f i ↔ LegalAt leI Eq f i :=
  Iff.rfl

/-- Free termination states are closed upward when the input order is transitive. So they are the inputs at
    or above a threshold line, as Proposition 14 of that paper says. -/
theorem freeTerm_up (leI : I → I → Prop) (hI : ∀ a b c, leI a b → leI b c → leI a c)
    (f : I → O) (i j : I) (hij : leI i j) (h : FreeTerm leI f i) : FreeTerm leI f j :=
  fun k hjk => (h j hij).symm.trans (h k (hI i j k hij hjk))

/-- Section 5.1: monotone on a set `D` of inputs, "when its restriction to inputs in D" is monotone. -/
def MonoOn (leM : M → M → Prop) (leO : O → O → Prop) (D : M → Prop) (h : M → O) : Prop :=
  ∀ m m', D m → D m' → leM m m' → leO (h m) (h m')

/-- The outputs of the upstream stage `g`. -/
def outputs (g : I → M) : M → Prop := fun m => ∃ i, g i = m

/-- Definition 41, at canonical states. "The inputs of S2 | S1 are the outputs of S1, ordered by ⪯M, and its
    rows are the rows of P2 at those inputs" (Appendix E.4). `g` is a sufficient guard for `h` when the
    output of that restricted stage is legal at each of its canonical states. -/
def SufficientGuard (leM : M → M → Prop) (leO : O → O → Prop) (g : I → M) (h : M → O) : Prop :=
  ∀ m : {m : M // outputs g m},
    LegalAt (fun a b : {m : M // outputs g m} => leM a.1 b.1) leO (fun a => h a.1) m

/-- Proposition 8, the Guard test, for functions: `g` is a sufficient guard for `h` exactly when `h` is
    monotone on the outputs of `g`. -/
theorem guard_test (leM : M → M → Prop) (leO : O → O → Prop) (g : I → M) (h : M → O) :
    SufficientGuard leM leO g h ↔ MonoOn leM leO (outputs g) h :=
  ⟨fun hg m m' hm hm' hle => hg ⟨m, hm⟩ ⟨m', hm'⟩ hle,
   fun hm a b hle => hm a.1 b.1 a.2 b.2 hle⟩

/-- Proposition 9(2), for functions: "S1 satisfies Lifted Monotonicity; S2 satisfies it on S1's outputs."
    Then the composite is monotone. `D` is any set that holds the outputs of `g`, as in the proof of
    Appendix E.3 ("No closure property of D is used"). -/
theorem prop9_2 (leI : I → I → Prop) (leM : M → M → Prop) (leO : O → O → Prop)
    (g : I → M) (h : M → O) (D : M → Prop)
    (hg : Mono leI leM g) (hD : ∀ i, D (g i)) (hh : MonoOn leM leO D h) :
    Mono leI leO (fun i => h (g i)) :=
  fun i j hij => hh (g i) (g j) (hD i) (hD j) (hg i j hij)

/-- Section 5.2: "it is constant, and so monotone under any output order, including equality". The order on
    the inputs of the stage plays no part either. -/
theorem const_monoOn (leM : M → M → Prop) (leO : O → O → Prop) (hO : ∀ o, leO o o)
    (D : M → Prop) (h : M → O) (hc : ∀ m m', D m → D m' → h m = h m') :
    MonoOn leM leO D h :=
  fun m m' hm hm' _ => by rw [hc m m' hm hm']; exact hO _

/-- The shape both instances below share. From an input `i₀` on, the upstream stage `g` stays inside a set
    `D` on which the downstream stage `h` is constant. Then the composite's output is a legal output at the
    canonical state of every input that extends `i₀`, under any reflexive order on outputs. Nothing is asked
    of `g` but that it stays in `D`: it need not be monotone, and no order on its outputs is used. -/
theorem capped_legal (leI : I → I → Prop) (leO : O → O → Prop)
    (hO : ∀ o, leO o o) (hI : ∀ a b c, leI a b → leI b c → leI a c)
    (g : I → M) (h : M → O) (D : M → Prop) (i₀ : I)
    (hcap : ∀ k, leI i₀ k → D (g k))
    (hc : ∀ m m', D m → D m' → h m = h m') :
    ∀ i, leI i₀ i → LegalAt leI leO (fun j => h (g j)) i := by
  intro i hi k hk
  show leO (h (g i)) (h (g k))
  rw [hc (g i) (g k) (hcap i hi) (hcap k (hI _ _ _ hi hk))]
  exact hO _

end Paper

/-! ## Part 2. The example of Section 5.2, for any cap and any threshold -/

/-- The upstream stage, a counter capped at `cap`. Appendix E.3 has `c(n) = min(n, 9)`. -/
def capc (cap n : Nat) : Nat := min n cap

/-- The downstream stage, the threshold test. Appendix E.3 has `t(n) = [10 ≤ n]`. -/
def tst (thr n : Nat) : Bool := decide (thr ≤ n)

/-- The order on counts. -/
def leN (a b : Nat) : Prop := a ≤ b

theorem tst_true (thr n : Nat) : tst thr n = true ↔ thr ≤ n := by simp [tst]

theorem tst_false (thr n : Nat) : tst thr n = false ↔ n < thr := by simp [tst]

theorem capc_le (cap n : Nat) : capc cap n ≤ cap := Nat.min_le_right n cap

/-- The capped counter is monotone. -/
theorem capc_mono (cap : Nat) : Mono leN leN (capc cap) := by
  intro i j hij
  have hij' : i ≤ j := hij
  show min i cap ≤ min j cap
  omega

/-- "S2 violates Lifted Monotonicity, since [10 ≤ 9] and [10 ≤ 10] differ." For any threshold above zero. -/
theorem tst_not_mono (thr : Nat) (h : 0 < thr) : ¬ Mono leN Eq (tst thr) := by
  intro hm
  have h1 : tst thr 0 = tst thr thr := hm 0 thr (Nat.zero_le thr)
  rw [(tst_false thr 0).2 h, (tst_true thr thr).2 (Nat.le_refl thr)] at h1
  cases h1

/-- "at σ(m) with m ≤ 9, emitting [10 ≤ m] must remove the row (10, true) by commitment": below the
    threshold the test's answer is not a legal output. -/
theorem tst_not_legal (thr m : Nat) (h : m < thr) : ¬ LegalAt leN Eq (tst thr) m := by
  intro hl
  have h1 : tst thr m = tst thr thr := hl thr (Nat.le_of_lt h)
  rw [(tst_false thr m).2 h, (tst_true thr thr).2 (Nat.le_refl thr)] at h1
  cases h1

/-- "Restricted to the counts it does produce, the test always answers false; it is constant". -/
theorem tst_const (cap thr : Nat) (h : cap < thr) :
    ∀ m m', m ≤ cap → m' ≤ cap → tst thr m = tst thr m' := by
  intro m m' hm hm'
  rw [(tst_false thr m).2 (by omega), (tst_false thr m').2 (by omega)]

/-- "But S2 satisfies Lifted Monotonicity on {n ≤ 9}", under any order on the counts. -/
theorem tst_monoOn (leM : Nat → Nat → Prop) (cap thr : Nat) (h : cap < thr) :
    MonoOn leM Eq (fun n => n ≤ cap) (tst thr) :=
  const_monoOn leM Eq (fun _ => rfl) (fun n => n ≤ cap) (tst thr) (tst_const cap thr h)

theorem capc_outputs (cap m : Nat) (h : outputs (capc cap) m) : m ≤ cap :=
  let ⟨n, hn⟩ := h
  hn ▸ capc_le cap n

/-- "By Proposition 8, the capped counter is a sufficient guard". -/
theorem capc_guards (cap thr : Nat) (h : cap < thr) :
    SufficientGuard leN Eq (capc cap) (tst thr) :=
  (guard_test leN Eq (capc cap) (tst thr)).2
    (fun m m' hm hm' hle =>
      tst_monoOn leN cap thr h m m' (capc_outputs cap m hm) (capc_outputs cap m' hm') hle)

/-- The capped counter guards the test exactly when the cap is below the threshold, or the threshold is
    zero and the test is constant everywhere. -/
theorem capc_guards_iff (cap thr : Nat) :
    SufficientGuard leN Eq (capc cap) (tst thr) ↔ (cap < thr ∨ thr = 0) := by
  constructor
  · intro hg
    rcases Nat.lt_or_ge cap thr with hlt | hge
    · exact Or.inl hlt
    · rcases Nat.eq_zero_or_pos thr with hz | hpos
      · exact Or.inr hz
      · exfalso
        have hm := (guard_test leN Eq (capc cap) (tst thr)).1 hg
        have h0 : outputs (capc cap) 0 := ⟨0, by show min 0 cap = 0; omega⟩
        have ht : outputs (capc cap) thr := ⟨thr, by show min thr cap = thr; omega⟩
        have h1 : tst thr 0 = tst thr thr := hm 0 thr h0 ht (Nat.zero_le thr)
        rw [(tst_false thr 0).2 hpos, (tst_true thr thr).2 (Nat.le_refl thr)] at h1
        cases h1
  · intro h
    rcases h with hlt | hz
    · exact capc_guards cap thr hlt
    · subst hz
      exact (guard_test leN Eq (capc cap) (tst 0)).2 (fun m m' _ _ _ => by simp [tst])

/-- "So the composite satisfies Lifted Monotonicity by case (2)". -/
theorem capped_mono (cap thr : Nat) (h : cap < thr) :
    Mono leN Eq (fun n => tst thr (capc cap n)) :=
  prop9_2 leN leN Eq (capc cap) (tst thr) (fun n => n ≤ cap) (capc_mono cap) (capc_le cap)
    (tst_monoOn leN cap thr h)

theorem capped_value (cap thr : Nat) (h : cap < thr) (n : Nat) : tst thr (capc cap n) = false :=
  (tst_false thr _).2 (Nat.lt_of_le_of_lt (capc_le cap n) h)

/-- The same conclusion by `capped_legal`, from the least input on. -/
theorem capped_counter_legal (cap thr : Nat) (h : cap < thr) :
    ∀ n, LegalAt leN Eq (fun n => tst thr (capc cap n)) n :=
  fun n => capped_legal leN Eq (fun _ => rfl) (fun _ _ _ h1 h2 => Nat.le_trans h1 h2)
    (capc cap) (tst thr) (fun m => m ≤ cap) 0 (fun k _ => capc_le cap k) (tst_const cap thr h)
    n (Nat.zero_le n)

/-- The example with the paper's numbers, 9 and 10, claim by claim in the order of Appendix E.3. -/
theorem paper_example :
    ¬ Mono leN Eq (tst 10) ∧
    (∀ m, m ≤ 9 → ¬ LegalAt leN Eq (tst 10) m) ∧
    Mono leN leN (capc 9) ∧
    MonoOn leN Eq (fun n => n ≤ 9) (tst 10) ∧
    Mono leN Eq (fun n => tst 10 (capc 9 n)) ∧
    SufficientGuard leN Eq (capc 9) (tst 10) ∧
    (∀ n, tst 10 (capc 9 n) = false) :=
  ⟨tst_not_mono 10 (by decide), fun m hm => tst_not_legal 10 m (by omega), capc_mono 9,
   tst_monoOn leN 9 10 (by decide), capped_mono 9 10 (by decide), capc_guards 9 10 (by decide),
   capped_value 9 10 (by decide)⟩

/-! ## Part 3. Counting in a list -/

section Lists

variable {K : Type}

/-- Two tests that no member passes together pass, between them, at most the whole list. -/
theorem filter_disjoint_length (p q : K → Bool) (hpq : ∀ k, p k = true → q k = true → False) :
    ∀ l : List K, (l.filter p).length + (l.filter q).length ≤ l.length
  | [] => by simp
  | k :: l => by
    have ih := filter_disjoint_length p q hpq l
    cases hp : p k <;> cases hq : q k
    · simp [List.filter_cons, hp, hq]; omega
    · simp [List.filter_cons, hp, hq]; omega
    · simp [List.filter_cons, hp, hq]; omega
    · exact (hpq k hp hq).elim

/-- A test that passes whenever another does passes at most as many. -/
theorem filter_length_mono (p q : K → Bool) (hpq : ∀ k, p k = true → q k = true) :
    ∀ l : List K, (l.filter p).length ≤ (l.filter q).length
  | [] => by simp
  | k :: l => by
    have ih := filter_length_mono p q hpq l
    cases hp : p k <;> cases hq : q k
    · simp [List.filter_cons, hp, hq]; omega
    · simp [List.filter_cons, hp, hq]; omega
    · exact absurd (hpq k hp) (by simp [hq])
    · simp [List.filter_cons, hp, hq]; omega

end Lists

/-! ## Part 4. The count at a head -/

section Heads

variable {Row K : Type} [DecidableEq K] (parent : Row → Row → Prop) (headOf : Row → Row)
variable (sig : Row → K → Prop) (isCutOf isAck : Row → Prop) (E : Row)
variable (mem : Row → List K) (t : Nat)

open Classical in
/-- The members at `x` that say cut on `E` in `S` (`Settled.yesAt`), in the order of `mem x`. -/
noncomputable def sayers (S : Row → Prop) (x : Row) : List K :=
  (mem x).filter (fun k => decide (yesAt parent headOf sig isCutOf isAck E S x k))

/-- The upstream stage: how many members at `x` say cut on `E` in `S`. -/
noncomputable def sayCount (S : Row → Prop) (x : Row) : Nat :=
  (sayers parent headOf sig isCutOf isAck E mem S x).length

open Classical in
/-- The members at `x` that have acknowledged `E` at `x` in `S` (`Settled.ackedAt`). -/
noncomputable def ackers (S : Row → Prop) (x : Row) : List K :=
  (mem x).filter (fun k => decide (ackedAt headOf sig isAck S x k))

/-- How many members at `x` have acknowledged `E` at `x` in `S`. -/
noncomputable def ackCount (S : Row → Prop) (x : Row) : Nat :=
  (ackers headOf sig isAck mem S x).length

omit [DecidableEq K] in
theorem mem_sayers (S : Row → Prop) (x : Row) (k : K) :
    k ∈ sayers parent headOf sig isCutOf isAck E mem S x ↔
      k ∈ mem x ∧ yesAt parent headOf sig isCutOf isAck E S x k := by
  simp only [sayers, List.mem_filter, decide_eq_true_eq]

omit [DecidableEq K] in
theorem mem_ackers (S : Row → Prop) (x : Row) (k : K) :
    k ∈ ackers headOf sig isAck mem S x ↔ k ∈ mem x ∧ ackedAt headOf sig isAck S x k := by
  simp only [ackers, List.mem_filter, decide_eq_true_eq]

/-- Distinct members that say cut are counted. Nothing is asked of `mem x`. -/
theorem sayCount_ge (S : Row → Prop) (x : Row) (V : List K) (hV : V.Nodup)
    (hVs : ∀ k, k ∈ V → k ∈ mem x ∧ yesAt parent headOf sig isCutOf isAck E S x k) :
    V.length ≤ sayCount parent headOf sig isCutOf isAck E mem S x :=
  nodup_subset_length V (sayers parent headOf sig isCutOf isAck E mem S x) hV
    (fun k hk => (mem_sayers parent headOf sig isCutOf isAck E mem S x k).2 (hVs k hk))

/-- The kernel's test at a head is the threshold test of Part 2 applied to the count. This way needs
    nothing of `mem x`. -/
theorem cutMet_count (S : Row → Prop) (x : Row)
    (h : cutMetAt parent headOf sig isCutOf isAck E mem t S x) :
    tst t (sayCount parent headOf sig isCutOf isAck E mem S x) = true :=
  let ⟨V, hV, hVs, ht⟩ := h
  (tst_true t _).2
    (Nat.le_trans ht (sayCount_ge parent headOf sig isCutOf isAck E mem S x V hV hVs))

omit [DecidableEq K] in
/-- The other way, for members listed without repeats. -/
theorem count_cutMet (S : Row → Prop) (x : Row) (hM : (mem x).Nodup)
    (h : tst t (sayCount parent headOf sig isCutOf isAck E mem S x) = true) :
    cutMetAt parent headOf sig isCutOf isAck E mem t S x :=
  ⟨sayers parent headOf sig isCutOf isAck E mem S x, List.Pairwise.filter _ hM,
    fun k hk => (mem_sayers parent headOf sig isCutOf isAck E mem S x k).1 hk, (tst_true t _).1 h⟩

/-- THE TWO STAGES. `cutMetAt` is the composite: the count, then the threshold test at `t`. -/
theorem cutMet_iff_count (S : Row → Prop) (x : Row) (hM : (mem x).Nodup) :
    cutMetAt parent headOf sig isCutOf isAck E mem t S x ↔
      tst t (sayCount parent headOf sig isCutOf isAck E mem S x) = true :=
  ⟨cutMet_count parent headOf sig isCutOf isAck E mem t S x,
   count_cutMet parent headOf sig isCutOf isAck E mem t S x hM⟩

omit [DecidableEq K] in
/-- In every set that extends `S`, a member that says cut and a member that had acknowledged in `S` are two
    members (`Settled.ack_never_yes`). So the two counts are at most the members. Nothing is asked of
    `mem x`, of who signed what, or of how the later rows relate to the earlier ones. -/
theorem say_plus_ack (S S' : Row → Prop) (hS : Extends S S') (x : Row) :
    sayCount parent headOf sig isCutOf isAck E mem S' x + ackCount headOf sig isAck mem S x ≤
      (mem x).length := by
  unfold sayCount sayers ackCount ackers
  refine filter_disjoint_length _ _ ?_ (mem x)
  intro k h1 h2
  simp only [decide_eq_true_eq] at h1 h2
  exact ack_never_yes parent headOf sig isCutOf isAck E S S' hS x k h2 h1

omit [DecidableEq K] in
/-- THE CAP. In every set that extends `S` the count is at most the members less the acknowledgements held
    in `S`. -/
theorem sayCount_le_cap (S S' : Row → Prop) (hS : Extends S S') (x : Row) :
    sayCount parent headOf sig isCutOf isAck E mem S' x ≤
      (mem x).length - ackCount headOf sig isAck mem S x := by
  have := say_plus_ack parent headOf sig isCutOf isAck E mem S S' hS x
  omega

omit [DecidableEq K] in
/-- No more acknowledgements than members. -/
theorem ackCount_le (S : Row → Prop) (x : Row) :
    ackCount headOf sig isAck mem S x ≤ (mem x).length :=
  List.length_filter_le _ _

/-- The kernel's hypothesis, a list of distinct members that have acknowledged, bounds the count of
    acknowledgements from below. -/
theorem ackCount_ge (S : Row → Prop) (x : Row) (Bl : List K) (hB : Bl.Nodup)
    (hBl : ∀ k, k ∈ Bl → k ∈ mem x ∧ ackedAt headOf sig isAck S x k) :
    Bl.length ≤ ackCount headOf sig isAck mem S x :=
  nodup_subset_length Bl (ackers headOf sig isAck mem S x) hB
    (fun k hk => (mem_ackers headOf sig isAck mem S x k).2 (hBl k hk))

omit [DecidableEq K] in
/-- Acknowledgements only accumulate: the second counter is monotone. -/
theorem ackCount_mono (S S' : Row → Prop) (hS : Extends S S') (x : Row) :
    ackCount headOf sig isAck mem S x ≤ ackCount headOf sig isAck mem S' x := by
  unfold ackCount ackers
  refine filter_length_mono _ _ ?_ (mem x)
  intro k h1
  simp only [decide_eq_true_eq] at h1 ⊢
  rcases h1 with ⟨A, hA, h2, h3, h4⟩
  exact ⟨A, hS A hA, h2, h3, h4⟩

/-- Settled at `x`: `n - t + 1` of the `n` members at `x` have acknowledged `E` there. -/
def settledAt (S : Row → Prop) (x : Row) : Prop :=
  (mem x).length < t + ackCount headOf sig isAck mem S x

omit [DecidableEq K] in
theorem settledAt_mono (S S' : Row → Prop) (hS : Extends S S') (x : Row)
    (h : settledAt headOf sig isAck mem t S x) : settledAt headOf sig isAck mem t S' x := by
  have := ackCount_mono headOf sig isAck mem S S' hS x
  unfold settledAt at h ⊢
  omega

omit [DecidableEq K] in
/-- Settled is itself a threshold test, at `n - t + 1`, on the count of acknowledgements. Under the usual
    order on the two answers, false below true, it is monotone: "false is only a lower bound" (Section 5.2). -/
theorem settledAt_iff_tst (S : Row → Prop) (x : Row) :
    settledAt headOf sig isAck mem t S x ↔
      tst ((mem x).length + 1 - t) (ackCount headOf sig isAck mem S x) = true := by
  rw [tst_true]
  unfold settledAt
  omega

/-- The hypothesis of `Settled.say_settled_final` gives `settledAt`. -/
theorem settledAt_of_list (S : Row → Prop) (x : Row) (Bl : List K) (hB : Bl.Nodup)
    (hBl : ∀ k, k ∈ Bl → k ∈ mem x ∧ ackedAt headOf sig isAck S x k)
    (hq : (mem x).length < t + Bl.length) : settledAt headOf sig isAck mem t S x := by
  have := ackCount_ge headOf sig isAck mem S x Bl hB hBl
  unfold settledAt
  omega

omit [DecidableEq K] in
/-- And back, for members listed without repeats. -/
theorem settledAt_list (S : Row → Prop) (x : Row) (hM : (mem x).Nodup)
    (h : settledAt headOf sig isAck mem t S x) :
    ∃ Bl : List K, Bl.Nodup ∧ (∀ k, k ∈ Bl → k ∈ mem x ∧ ackedAt headOf sig isAck S x k) ∧
      (mem x).length < t + Bl.length :=
  ⟨ackers headOf sig isAck mem S x, List.Pairwise.filter _ hM,
    fun k hk => (mem_ackers headOf sig isAck mem S x k).1 hk, h⟩

omit [DecidableEq K] in
/-- Settled, so the cap `n - a` is below `t`. (With `t = 0` nothing is settled: a cut that needs no voice is
    always met.) -/
theorem cap_lt (S : Row → Prop) (x : Row) (hs : settledAt headOf sig isAck mem t S x) :
    (mem x).length - ackCount headOf sig isAck mem S x < t := by
  have h1 := ackCount_le headOf sig isAck mem S x
  have h2 : (mem x).length < t + ackCount headOf sig isAck mem S x := hs
  omega

omit [DecidableEq K] in
/-- THE INSTANCE. Above a settled set the count stays at or below `n` less the acknowledgements, which is
    below `t`; on those counts the test is constant. By `capped_legal` the answer of the composite is a legal
    output at the canonical state of every set that extends the settled one, with equality as the order on
    answers. This is `capped_counter_legal` with the cap `n - a` for `9` and `t` for `10`. -/
theorem count_capped_legal (S₀ : Row → Prop) (x : Row)
    (hs : settledAt headOf sig isAck mem t S₀ x) :
    ∀ S, Extends S₀ S →
      LegalAt Extends Eq
        (fun S' => tst t (sayCount parent headOf sig isCutOf isAck E mem S' x)) S :=
  capped_legal Extends Eq (fun _ => rfl) extends_trans
    (fun S' => sayCount parent headOf sig isCutOf isAck E mem S' x) (tst t)
    (fun n => n ≤ (mem x).length - ackCount headOf sig isAck mem S₀ x) S₀
    (fun S' hS' => sayCount_le_cap parent headOf sig isCutOf isAck E mem S₀ S' hS' x)
    (tst_const _ t (cap_lt headOf sig isAck mem t S₀ x hs))

omit [DecidableEq K] in
/-- The answer is false: no cut is met. -/
theorem count_capped_false (S₀ : Row → Prop) (x : Row)
    (hs : settledAt headOf sig isAck mem t S₀ x) :
    ∀ S, Extends S₀ S → tst t (sayCount parent headOf sig isCutOf isAck E mem S x) = false := by
  intro S hS
  have h0 : tst t (sayCount parent headOf sig isCutOf isAck E mem S₀ x) = false := by
    have h1 := sayCount_le_cap parent headOf sig isCutOf isAck E mem S₀ S₀ (extends_refl S₀) x
    have h2 := cap_lt headOf sig isAck mem t S₀ x hs
    rw [tst_false]
    omega
  have hl : tst t (sayCount parent headOf sig isCutOf isAck E mem S₀ x) =
      tst t (sayCount parent headOf sig isCutOf isAck E mem S x) :=
    count_capped_legal parent headOf sig isCutOf isAck E mem t S₀ x hs S₀ (extends_refl S₀) S hS
  rw [← hl]
  exact h0

omit [DecidableEq K] in
/-- Definition 41 and Proposition 8 for the kernel's two stages, on the inputs that extend a settled set: the
    count is a sufficient guard for the test, whatever order the counts are given. -/
theorem count_guards (leM : Nat → Nat → Prop) (S₀ : Row → Prop) (x : Row)
    (hs : settledAt headOf sig isAck mem t S₀ x) :
    SufficientGuard leM Eq
      (fun S : {S : Row → Prop // Extends S₀ S} =>
        sayCount parent headOf sig isCutOf isAck E mem S.1 x) (tst t) :=
  (guard_test leM Eq _ (tst t)).2 (fun m m' hm hm' _ => by
    have ⟨S, hS⟩ := hm
    have ⟨S', hS'⟩ := hm'
    have e1 : tst t m = false := by
      rw [← hS]; exact count_capped_false parent headOf sig isCutOf isAck E mem t S₀ x hs S.1 S.2
    have e2 : tst t m' = false := by
      rw [← hS']; exact count_capped_false parent headOf sig isCutOf isAck E mem t S₀ x hs S'.1 S'.2
    rw [e1, e2])

/-- `Settled.say_settled_final`, with its hypotheses and its conclusion unchanged, proved through the capped
    counter: settled, so the count is capped below `t`, so the test answers false in every extension. -/
theorem say_settled_final_by_cap (S : Row → Prop) (x : Row) (Bl : List K) (hB : Bl.Nodup)
    (hBl : ∀ k, k ∈ Bl → k ∈ mem x ∧ ackedAt headOf sig isAck S x k)
    (hq : (mem x).length < t + Bl.length) :
    ∀ S', Extends S S' → ¬ cutMetAt parent headOf sig isCutOf isAck E mem t S' x := by
  intro S' hS' hmet
  have hs := settledAt_of_list headOf sig isAck mem t S x Bl hB hBl hq
  have h1 := cutMet_count parent headOf sig isCutOf isAck E mem t S' x hmet
  rw [count_capped_false parent headOf sig isCutOf isAck E mem t S x hs S' hS'] at h1
  cases h1

/-- `Settled.countsAt_final` likewise. -/
theorem countsAt_final_by_cap (S : Row → Prop) (x : Row) (hE : S E) (Bl : List K) (hB : Bl.Nodup)
    (hBl : ∀ k, k ∈ Bl → k ∈ mem x ∧ ackedAt headOf sig isAck S x k)
    (hq : (mem x).length < t + Bl.length) :
    ∀ S', Extends S S' → countsAt parent headOf sig isCutOf isAck E mem t S' x :=
  fun S' hS => ⟨hS E hE,
    say_settled_final_by_cap parent headOf sig isCutOf isAck E mem t S x Bl hB hBl hq S' hS⟩

/-- The two statements are the kernel's: each proof above is accepted as a proof of the kernel's theorem. -/
theorem same_statements :
    @say_settled_final_by_cap = @Settled.say_settled_final ∧
    @countsAt_final_by_cap = @Settled.countsAt_final :=
  ⟨rfl, rfl⟩

/-- The paper's numbers. Nineteen members, a cut needs ten, ten have acknowledged: in every extension the
    count is at most nine and the test at ten answers false. -/
theorem nineteen_ten (S : Row → Prop) (x : Row) (Bl : List K) (hB : Bl.Nodup)
    (hBl : ∀ k, k ∈ Bl → k ∈ mem x ∧ ackedAt headOf sig isAck S x k)
    (hn : (mem x).length = 19) (hb : Bl.length = 10) :
    ∀ S', Extends S S' →
      sayCount parent headOf sig isCutOf isAck E mem S' x ≤ 9 ∧
      tst 10 (sayCount parent headOf sig isCutOf isAck E mem S' x) = false ∧
      ¬ cutMetAt parent headOf sig isCutOf isAck E mem 10 S' x := by
  intro S' hS'
  have h1 := sayCount_le_cap parent headOf sig isCutOf isAck E mem S S' hS' x
  have h2 := ackCount_ge headOf sig isAck mem S x Bl hB hBl
  have h3 : sayCount parent headOf sig isCutOf isAck E mem S' x ≤ 9 := by omega
  exact ⟨h3, (tst_false 10 _).2 (by omega),
    say_settled_final_by_cap parent headOf sig isCutOf isAck E mem 10 S x Bl hB hBl (by omega) S' hS'⟩

/-! ### Exactness: the cap is reached -/

/-- Each member at `x` that has not acknowledged can still sign a cut of `E` that names `x` and is concurrent
    with `E`, and that row is not also an acknowledgement. An assumption, as `havail` is in
    `Settled.final_iff_settled`. -/
def canStillCut (S : Row → Prop) (x : Row) : Prop :=
  ∀ k, k ∈ mem x → ¬ ackedAt headOf sig isAck S x k →
    ∃ c, isCutOf c ∧ ¬ isAck c ∧ sig c k ∧ headOf c = x ∧ conc parent c E

/-- `S` with every such cut added. -/
def withCuts (S : Row → Prop) (x : Row) : Row → Prop :=
  fun r => S r ∨ (isCutOf r ∧ ¬ isAck r ∧ headOf r = x ∧ conc parent r E)

open Classical in
/-- The members at `x` that have not acknowledged. -/
noncomputable def nonAckers (S : Row → Prop) (x : Row) : List K :=
  (mem x).filter (fun k => !decide (ackedAt headOf sig isAck S x k))

omit [DecidableEq K] in
theorem mem_nonAckers (S : Row → Prop) (x : Row) (k : K) :
    k ∈ nonAckers headOf sig isAck mem S x ↔ k ∈ mem x ∧ ¬ ackedAt headOf sig isAck S x k := by
  simp [nonAckers, List.mem_filter]

omit [DecidableEq K] in
theorem ack_split (S : Row → Prop) (x : Row) :
    ackCount headOf sig isAck mem S x + (nonAckers headOf sig isAck mem S x).length =
      (mem x).length := by
  unfold ackCount ackers nonAckers
  exact filter_split _ (mem x)

omit [DecidableEq K] in
/-- One acknowledgement short, and the cut is met once the members that have not acknowledged vote. -/
theorem unsettled_can_cut (S : Row → Prop) (x : Row) (hM : (mem x).Nodup)
    (hav : canStillCut parent headOf sig isCutOf isAck E mem S x)
    (hns : ¬ settledAt headOf sig isAck mem t S x) :
    cutMetAt parent headOf sig isCutOf isAck E mem t
      (withCuts parent headOf isCutOf isAck E S x) x := by
  have hsplit := ack_split headOf sig isAck mem S x
  refine ⟨nonAckers headOf sig isAck mem S x, List.Pairwise.filter _ hM, fun k hk => ?_, ?_⟩
  · have hk' := (mem_nonAckers headOf sig isAck mem S x k).1 hk
    have ⟨c, hc1, hc2, hc3, hc4, hc5⟩ := hav k hk'.1 hk'.2
    exact ⟨hk'.1, ⟨c, Or.inr ⟨hc1, hc2, hc4, hc5⟩, hc1, hc3, hc4, hc5⟩,
      fun ⟨A, hA, hAck, hAs, hAh⟩ =>
        hA.elim (fun hSA => hk'.2 ⟨A, hSA, hAck, hAs, hAh⟩) (fun hX => hX.2.1 hAck)⟩
  · unfold settledAt at hns
    omega

/-- EXACT, AT A HEAD. No cut is met in any extension exactly when `n - t + 1` members have acknowledged.
    "Enough" is the cap. "Necessary" needs the members listed without repeats and `canStillCut`. -/
theorem final_iff_settledAt (S : Row → Prop) (x : Row) (hM : (mem x).Nodup)
    (hav : canStillCut parent headOf sig isCutOf isAck E mem S x) :
    (∀ S', Extends S S' → ¬ cutMetAt parent headOf sig isCutOf isAck E mem t S' x) ↔
      settledAt headOf sig isAck mem t S x := by
  constructor
  · intro hfin
    apply Classical.byContradiction
    intro hns
    exact hfin _ (fun r hr => Or.inl hr)
      (unsettled_can_cut parent headOf sig isCutOf isAck E mem t S x hM hav hns)
  · intro hs S' hS' hmet
    have h1 := cutMet_count parent headOf sig isCutOf isAck E mem t S' x hmet
    rw [count_capped_false parent headOf sig isCutOf isAck E mem t S x hs S' hS'] at h1
    cases h1

/-- The same for `countsAt`, when `E` is held. -/
theorem counts_final_iff_settledAt (S : Row → Prop) (x : Row) (hE : S E) (hM : (mem x).Nodup)
    (hav : canStillCut parent headOf sig isCutOf isAck E mem S x) :
    (∀ S', Extends S S' → countsAt parent headOf sig isCutOf isAck E mem t S' x) ↔
      settledAt headOf sig isAck mem t S x :=
  ⟨fun h => (final_iff_settledAt parent headOf sig isCutOf isAck E mem t S x hM hav).1
      (fun S' hS' => (h S' hS').2),
   fun hs S' hS' => ⟨hS' E hE,
      (final_iff_settledAt parent headOf sig isCutOf isAck E mem t S x hM hav).2 hs S' hS'⟩⟩

/-- In the paper's words: with equality as the order on answers, the answer "no cut is met" is a legal
    output at the canonical state of `S` exactly when `S` is settled at `x`. -/
theorem legal_no_iff_settledAt (S : Row → Prop) (x : Row) (hM : (mem x).Nodup)
    (hav : canStillCut parent headOf sig isCutOf isAck E mem S x) :
    (tst t (sayCount parent headOf sig isCutOf isAck E mem S x) = false ∧
      LegalAt Extends Eq
        (fun S' => tst t (sayCount parent headOf sig isCutOf isAck E mem S' x)) S) ↔
      settledAt headOf sig isAck mem t S x := by
  constructor
  · intro ⟨h0, hl⟩
    refine (final_iff_settledAt parent headOf sig isCutOf isAck E mem t S x hM hav).1
      (fun S' hS' hmet => ?_)
    have h1 := cutMet_count parent headOf sig isCutOf isAck E mem t S' x hmet
    have h2 : tst t (sayCount parent headOf sig isCutOf isAck E mem S x) =
        tst t (sayCount parent headOf sig isCutOf isAck E mem S' x) := hl S' hS'
    rw [← h2, h0] at h1
    cases h1
  · intro hs
    exact ⟨count_capped_false parent headOf sig isCutOf isAck E mem t S x hs S (extends_refl S),
      count_capped_legal parent headOf sig isCutOf isAck E mem t S x hs S (extends_refl S)⟩

/-- Held and settled, so the act counts at `x` in every extension: `Settled.countsAt_final` with the count
    of acknowledgements in place of a list. -/
theorem settled_counts_final (S : Row → Prop) (x : Row) (hE : S E)
    (hs : settledAt headOf sig isAck mem t S x) :
    ∀ S', Extends S S' → countsAt parent headOf sig isCutOf isAck E mem t S' x := by
  intro S' hS'
  refine ⟨hS' E hE, fun hmet => ?_⟩
  have h1 := cutMet_count parent headOf sig isCutOf isAck E mem t S' x hmet
  rw [count_capped_false parent headOf sig isCutOf isAck E mem t S x hs S' hS'] at h1
  cases h1

omit [DecidableEq K] in
/-- THE MONOTONE ANSWER. "The act is held and settled at `x`" only turns from false to true as rows are
    added. With false below true as the order on answers, as in the paper's remark on LVars (Section 5.2),
    it is a monotone function of the rows held. By Functional CALM the node that computes it needs no
    commitment. -/
theorem settled_mono_fn (x : Row) :
    Mono Extends (fun a b : Prop => a → b) (fun S => S E ∧ settledAt headOf sig isAck mem t S x) :=
  fun S S' hS h => ⟨hS E h.1, settledAt_mono headOf sig isAck mem t S S' hS x h.2⟩

/-- THE TWO ANSWERS TOGETHER. The monotone answer is true exactly when the other answer, "the act counts
    at `x`", is true and stays true in every extension. The kernel computes the first and never has to
    take back the second. -/
theorem settled_iff_counts_final (S : Row → Prop) (x : Row) (hM : (mem x).Nodup)
    (hav : canStillCut parent headOf sig isCutOf isAck E mem S x) :
    (S E ∧ settledAt headOf sig isAck mem t S x) ↔
      (∀ S', Extends S S' → countsAt parent headOf sig isCutOf isAck E mem t S' x) :=
  ⟨fun h => settled_counts_final parent headOf sig isCutOf isAck E mem t S x h.1 h.2,
   fun h => ⟨(h S (extends_refl S)).1,
     (counts_final_iff_settledAt parent headOf sig isCutOf isAck E mem t S x
       (h S (extends_refl S)).1 hM hav).1 h⟩⟩

/-- IN THE WORDS OF THE FREE TERMINATION PAPER. Read "reaches" as "is extended by". A set of rows is a free
    termination state of the query "the act counts at `x`", with the answer yes, exactly when it holds the
    act and is settled at `x`. Appendix B of that paper says of the two-phase set that "we can never
    positively partially free terminate as any element in the {INSERTS} set could always be added to the
    DELETES set by some future update". Here a held act does terminate with yes, at `n - t + 1`
    acknowledgements and not before. -/
theorem freeTerm_counts_iff_settled (S : Row → Prop) (x : Row) (hM : (mem x).Nodup)
    (hav : canStillCut parent headOf sig isCutOf isAck E mem S x) :
    (countsAt parent headOf sig isCutOf isAck E mem t S x ∧
      FreeTerm Extends (fun S' => countsAt parent headOf sig isCutOf isAck E mem t S' x) S) ↔
      (S E ∧ settledAt headOf sig isAck mem t S x) := by
  rw [settled_iff_counts_final parent headOf sig isCutOf isAck E mem t S x hM hav]
  constructor
  · intro ⟨h0, hf⟩ S' hS'
    have e : countsAt parent headOf sig isCutOf isAck E mem t S x =
        countsAt parent headOf sig isCutOf isAck E mem t S' x := hf S' hS'
    exact Eq.mp e h0
  · intro h
    exact ⟨h S (extends_refl S),
      fun S' hS' => propext ⟨fun _ => h S' hS', fun _ => h S (extends_refl S)⟩⟩

/-- In numbers. For a cut that takes at most all the members, no cut is met in any extension exactly when
    `n - t + 1` members have acknowledged: that many receipts are enough and no fewer are. -/
theorem receipts_needed (S : Row → Prop) (x : Row) (hM : (mem x).Nodup)
    (hav : canStillCut parent headOf sig isCutOf isAck E mem S x) (ht : t ≤ (mem x).length) :
    (∀ S', Extends S S' → ¬ cutMetAt parent headOf sig isCutOf isAck E mem t S' x) ↔
      (mem x).length - t + 1 ≤ ackCount headOf sig isAck mem S x :=
  (final_iff_settledAt parent headOf sig isCutOf isAck E mem t S x hM hav).trans
    (by unfold settledAt; constructor <;> intro h <;> omega)

/-- Compare the paper's election, Appendix G.1: "once every voter has voted no ballot remains to arrive".
    When one voice is enough to cut, no cut is met in any extension exactly when every member has
    acknowledged. The kernel's `n - t + 1` is this with `t` in the place of one. The likeness is of shape:
    there a ballot is the input, here an acknowledgement takes away its signer's say. -/
theorem one_can_cut_needs_all (S : Row → Prop) (x : Row) (hM : (mem x).Nodup)
    (hav : canStillCut parent headOf sig isCutOf isAck E mem S x) (hn : 0 < (mem x).length) :
    (∀ S', Extends S S' → ¬ cutMetAt parent headOf sig isCutOf isAck E mem 1 S' x) ↔
      ackCount headOf sig isAck mem S x = (mem x).length := by
  have h := receipts_needed parent headOf sig isCutOf isAck E mem 1 S x hM hav hn
  have hle := ackCount_le headOf sig isAck mem S x
  exact h.trans ⟨fun h' => by omega, fun h' => by omega⟩

omit [DecidableEq K] in
/-- ONE VOICE ALONE. When a cut takes two voices or more, one voice never meets the count, whatever it
    signs and whenever its rows arrive. A voice that is removed by a count cannot undo the removal by a row
    of its own made to look concurrent. -/
theorem lone_voice_no_cut (S : Row → Prop) (x : Row) (k₀ : K) (ht : 2 ≤ t)
    (honly : ∀ k, yesAt parent headOf sig isCutOf isAck E S x k → k = k₀) :
    ¬ cutMetAt parent headOf sig isCutOf isAck E mem t S x := by
  intro ⟨V, hV, hVs, htV⟩
  cases V with
  | nil =>
    have : t ≤ 0 := htV
    omega
  | cons a V' =>
    cases V' with
    | nil =>
      have : t ≤ 1 := htV
      omega
    | cons b l =>
      have ha := honly a (hVs a (List.mem_cons_self _ _)).2
      have hb := honly b (hVs b (List.mem_cons_of_mem _ (List.mem_cons_self _ _))).2
      have hab : a = b := ha.trans hb.symm
      exact (List.nodup_cons.1 hV).1 (by rw [hab]; exact List.mem_cons_self _ _)

omit [DecidableEq K] in
/-- With no cut of `E` held and `t` at least one, no cut is met. -/
theorem no_cut_no_met (S : Row → Prop) (x : Row) (ht : 0 < t) (hno : ∀ c, S c → ¬ isCutOf c) :
    ¬ cutMetAt parent headOf sig isCutOf isAck E mem t S x := by
  intro ⟨V, _, hVs, htV⟩
  cases V with
  | nil =>
    have : t ≤ 0 := htV
    omega
  | cons k _ =>
    have ⟨_, ⟨c, hc, hcut, _⟩, _⟩ := hVs k (List.mem_cons_self _ _)
    exact hno c hc hcut

/-! ### Proposition 9(2) as written, with the votes as the value passed between the stages -/

/-- The value passed on: who has voted to cut at `x`, and who has acknowledged at `x`. -/
def votes (S : Row → Prop) (x : Row) : (K → Prop) × (K → Prop) :=
  (cutVotedAt parent headOf sig isCutOf E S x, ackedAt headOf sig isAck S x)

/-- Its order: each of the two sets grows. -/
def leV (a b : (K → Prop) × (K → Prop)) : Prop :=
  (∀ k, a.1 k → b.1 k) ∧ (∀ k, a.2 k → b.2 k)

/-- The downstream test on it: `t` distinct members that have voted to cut and have not acknowledged. -/
def cutTest (x : Row) (v : (K → Prop) × (K → Prop)) : Prop :=
  ∃ V : List K, V.Nodup ∧ (∀ k, k ∈ V → k ∈ mem x ∧ v.1 k ∧ ¬ v.2 k) ∧ t ≤ V.length

omit [DecidableEq K] in
/-- `cutMetAt` is this composite, by definition. -/
theorem cutMet_is_cutTest (S : Row → Prop) (x : Row) :
    cutMetAt parent headOf sig isCutOf isAck E mem t S x ↔
      cutTest mem t x (votes parent headOf sig isCutOf isAck E S x) :=
  Iff.rfl

omit [DecidableEq K] in
/-- The upstream stage is monotone: rows are only added, so both sets only grow. -/
theorem votes_mono (x : Row) :
    Mono Extends leV (fun S => votes parent headOf sig isCutOf isAck E S x) :=
  fun _ _ hS => ⟨fun _ ⟨c, h1, h2⟩ => ⟨c, hS c h1, h2⟩, fun _ ⟨A, h1, h2⟩ => ⟨A, hS A h1, h2⟩⟩

omit [DecidableEq K] in
/-- The downstream stage alone is not monotone when every answer must be final: with nobody voting the test
    is false, with `t` members voting it is true. -/
theorem cutTest_not_mono (x : Row) (hM : (mem x).Nodup) (ht : 0 < t) (htn : t ≤ (mem x).length) :
    ¬ Mono leV Iff (cutTest mem t x) := by
  intro hm
  have h := hm (fun _ => False, fun _ => False) (fun _ => True, fun _ => False)
    ⟨fun _ hk => hk.elim, fun _ hk => hk⟩
  have h2 : cutTest mem t x (fun _ => True, fun _ => False) :=
    ⟨mem x, hM, fun k hk => ⟨hk, trivial, fun hf => hf⟩, htn⟩
  have ⟨V, _, hVs, htV⟩ := h.2 h2
  cases V with
  | nil =>
    have : t ≤ 0 := htV
    omega
  | cons k _ => exact (hVs k (List.mem_cons_self _ _)).2.1

/-- On the values in which every member of `Bl` has acknowledged, the test is false. -/
theorem cutTest_false (x : Row) (Bl : List K) (hB : Bl.Nodup) (hBm : ∀ k, k ∈ Bl → k ∈ mem x)
    (hq : (mem x).length < t + Bl.length) (v : (K → Prop) × (K → Prop))
    (hv : ∀ k, k ∈ Bl → v.2 k) : ¬ cutTest mem t x v := by
  intro ⟨V, hV, hVs, htV⟩
  have := disjoint_length V Bl (mem x) hV hB (fun k hk => (hVs k hk).1) hBm
    (fun k hkV hkB => (hVs k hkV).2.2 (hv k hkB))
  omega

/-- So it is monotone on those values: constant. -/
theorem cutTest_monoOn (x : Row) (Bl : List K) (hB : Bl.Nodup) (hBm : ∀ k, k ∈ Bl → k ∈ mem x)
    (hq : (mem x).length < t + Bl.length) :
    MonoOn leV Iff (fun v => ∀ k, k ∈ Bl → v.2 k) (cutTest mem t x) :=
  fun v v' hv hv' _ =>
    ⟨fun h => absurd h (cutTest_false mem t x Bl hB hBm hq v hv),
     fun h => absurd h (cutTest_false mem t x Bl hB hBm hq v' hv')⟩

/-- PROPOSITION 9(2), AS WRITTEN. On the inputs that extend `S`: the upstream stage `votes` is monotone, and
    the downstream stage `cutTest` is monotone on a set that holds the upstream's outputs. So the composite,
    which is `cutMetAt`, is monotone with equality as the order on answers: the answer never changes. -/
theorem cutMet_mono_above (S : Row → Prop) (x : Row) (Bl : List K) (hB : Bl.Nodup)
    (hBl : ∀ k, k ∈ Bl → k ∈ mem x ∧ ackedAt headOf sig isAck S x k)
    (hq : (mem x).length < t + Bl.length) :
    Mono (fun a b : {S' : Row → Prop // Extends S S'} => Extends a.1 b.1) Iff
      (fun a => cutMetAt parent headOf sig isCutOf isAck E mem t a.1 x) :=
  prop9_2 (fun a b : {S' : Row → Prop // Extends S S'} => Extends a.1 b.1) leV Iff
    (fun a => votes parent headOf sig isCutOf isAck E a.1 x) (cutTest mem t x)
    (fun v => ∀ k, k ∈ Bl → v.2 k)
    (fun a b hab => votes_mono parent headOf sig isCutOf isAck E x a.1 b.1 hab)
    (fun a k hk => let ⟨A, h1, h2⟩ := (hBl k hk).2; ⟨A, a.2 A h1, h2⟩)
    (cutTest_monoOn mem t x Bl hB (fun k hk => (hBl k hk).1) hq)

/-- `Settled.say_settled_final` once more, this time from Proposition 9(2). -/
theorem say_settled_final_by_9_2 (S : Row → Prop) (x : Row) (Bl : List K) (hB : Bl.Nodup)
    (hBl : ∀ k, k ∈ Bl → k ∈ mem x ∧ ackedAt headOf sig isAck S x k)
    (hq : (mem x).length < t + Bl.length) :
    ∀ S', Extends S S' → ¬ cutMetAt parent headOf sig isCutOf isAck E mem t S' x := by
  intro S' hS' hmet
  have hmono := cutMet_mono_above parent headOf sig isCutOf isAck E mem t S x Bl hB hBl hq
    ⟨S, extends_refl S⟩ ⟨S', hS'⟩ hS'
  exact cutTest_false mem t x Bl hB (fun k hk => (hBl k hk).1) hq
    (votes parent headOf sig isCutOf isAck E S x) (fun k hk => (hBl k hk).2) (hmono.2 hmet)

theorem same_statement_9_2 : @say_settled_final_by_9_2 = @Settled.say_settled_final := rfl

/-! ### Older heads: where the receipts stop

  `Settled.countsFrom` is rule 4 read from the head the cut names (KERNEL.md section 6, rule 4). A cut naming
  a head `y` in the past of `x` is counted over the members at `y`; one say reads the acknowledgements at `x`.
  The count at `y` is capped in the same way when the voices that acknowledged at `x` block at `y` too.
  Receipts from the members at `x` do not give that: `Model.settled_yet_voided` in Part 5. -/

/-- The voices that have acknowledged `E` at `x` block a cut counted over the members at `y`: with `t` they
    outnumber those members. With `y = x` this is the hypothesis of `Settled.say_settled_final`. -/
def blocksAt (S : Row → Prop) (y x : Row) : Prop :=
  ∃ Bl : List K, Bl.Nodup ∧ (∀ k, k ∈ Bl → k ∈ mem y ∧ ackedAt headOf sig isAck S x k) ∧
    (mem y).length < t + Bl.length

omit [DecidableEq K] in
theorem blocksAt_mono (S S' : Row → Prop) (hS : Extends S S') (y x : Row)
    (h : blocksAt headOf sig isAck mem t S y x) : blocksAt headOf sig isAck mem t S' y x :=
  let ⟨Bl, hB, hBl, hq⟩ := h
  ⟨Bl, hB, fun k hk => ⟨(hBl k hk).1, let ⟨A, h1, h2⟩ := (hBl k hk).2; ⟨A, hS A h1, h2⟩⟩, hq⟩

/-- At the act's own head, blocking is `settledAt`, for members listed without repeats. -/
theorem blocksAt_self (S : Row → Prop) (x : Row) (hM : (mem x).Nodup) :
    blocksAt headOf sig isAck mem t S x x ↔ settledAt headOf sig isAck mem t S x :=
  ⟨fun ⟨Bl, hB, hBl, hq⟩ => settledAt_of_list headOf sig isAck mem t S x Bl hB hBl hq,
   settledAt_list headOf sig isAck mem t S x hM⟩

/-- The cap at an older head: blocked at `y`, no cut naming `y` is met in any extension. -/
theorem from_blocked_final (S : Row → Prop) (y x : Row) (h : blocksAt headOf sig isAck mem t S y x) :
    ∀ S', Extends S S' → ¬ cutMetFrom parent headOf sig isCutOf isAck E mem t S' y x := by
  intro S' hS' ⟨V, hV, hVs, htV⟩
  have ⟨Bl, hB, hBl, hq⟩ := h
  have := disjoint_length V Bl (mem y) hV hB (fun k hk => (hVs k hk).1) (fun k hk => (hBl k hk).1)
    (fun k hkV hkB => ack_never_yes_from parent headOf sig isCutOf isAck E S S' hS' y x k
      (hBl k hkB).2 (hVs k hkV).2)
  omega

/-- FINAL AGAINST EVERY HEAD'S CUT, under a condition. If the voices that acknowledged `E` at `x` block at
    `x` and at every head in the past of `x`, then `E` counts at `x` under rule 4 read from the head the cut
    names, in every extension. The kernel's files prove the first half (`Settled.countsAt_final`) and state
    that the second is not given by receipts at `x`. -/
theorem countsFrom_final (S : Row → Prop) (x : Row) (hE : S E)
    (hx : blocksAt headOf sig isAck mem t S x x)
    (hold : ∀ y, TransGen parent y x → blocksAt headOf sig isAck mem t S y x) :
    ∀ S', Extends S S' → countsFrom parent headOf sig isCutOf isAck E mem t S' x := by
  intro S' hS'
  have ⟨Bl, hB, hBl, hq⟩ := hx
  exact ⟨countsAt_final parent headOf sig isCutOf isAck E mem t S x hE Bl hB hBl hq S' hS',
    fun y hy => from_blocked_final parent headOf sig isCutOf isAck E mem t S y x (hold y hy) S' hS'⟩

/-- So receipts at `x` are enough when every older head has the members of `x`. -/
theorem countsFrom_final_same_members (S : Row → Prop) (x : Row) (hE : S E)
    (hx : blocksAt headOf sig isAck mem t S x x)
    (hsame : ∀ y, TransGen parent y x → mem y = mem x) :
    ∀ S', Extends S S' → countsFrom parent headOf sig isCutOf isAck E mem t S' x :=
  countsFrom_final parent headOf sig isCutOf isAck E mem t S x hE hx
    (fun y hy => by
      have ⟨Bl, hB, hBl, hq⟩ := hx
      refine ⟨Bl, hB, fun k hk => ⟨?_, (hBl k hk).2⟩, ?_⟩
      · rw [hsame y hy]; exact (hBl k hk).1
      · rw [hsame y hy]; exact hq)

open Classical in
/-- The members at `y` that have acknowledged `E` at `x`. -/
noncomputable def ackersAt (S : Row → Prop) (y x : Row) : List K :=
  (mem y).filter (fun k => decide (ackedAt headOf sig isAck S x k))

open Classical in
/-- The members at `y` that have not acknowledged `E` at `x`. -/
noncomputable def nonAckersAt (S : Row → Prop) (y x : Row) : List K :=
  (mem y).filter (fun k => !decide (ackedAt headOf sig isAck S x k))

omit [DecidableEq K] in
theorem mem_ackersAt (S : Row → Prop) (y x : Row) (k : K) :
    k ∈ ackersAt headOf sig isAck mem S y x ↔ k ∈ mem y ∧ ackedAt headOf sig isAck S x k := by
  simp only [ackersAt, List.mem_filter, decide_eq_true_eq]

omit [DecidableEq K] in
theorem mem_nonAckersAt (S : Row → Prop) (y x : Row) (k : K) :
    k ∈ nonAckersAt headOf sig isAck mem S y x ↔ k ∈ mem y ∧ ¬ ackedAt headOf sig isAck S x k := by
  simp [nonAckersAt, List.mem_filter]

omit [DecidableEq K] in
theorem ackersAt_split (S : Row → Prop) (y x : Row) :
    (ackersAt headOf sig isAck mem S y x).length + (nonAckersAt headOf sig isAck mem S y x).length =
      (mem y).length := by
  unfold ackersAt nonAckersAt
  exact filter_split _ (mem y)

/-- Settled at `x` blocks at every head whose members are all members at `x` still. Fewer than `t` members
    at `x` have not acknowledged, so fewer than `t` of the members at `y`. -/
theorem blocksAt_of_subset (S : Row → Prop) (y x : Row) (hMy : (mem y).Nodup)
    (hsub : ∀ k, k ∈ mem y → k ∈ mem x) (hs : settledAt headOf sig isAck mem t S x) :
    blocksAt headOf sig isAck mem t S y x := by
  have h1 := ackersAt_split headOf sig isAck mem S y x
  have h2 : (nonAckersAt headOf sig isAck mem S y x).length ≤
      (nonAckers headOf sig isAck mem S x).length :=
    nodup_subset_length _ _ (List.Pairwise.filter _ hMy)
      (fun k hk => by
        have hk' := (mem_nonAckersAt headOf sig isAck mem S y x k).1 hk
        exact (mem_nonAckers headOf sig isAck mem S x k).2 ⟨hsub k hk'.1, hk'.2⟩)
  have h3 := ack_split headOf sig isAck mem S x
  have h4 : (mem x).length < t + ackCount headOf sig isAck mem S x := hs
  refine ⟨ackersAt headOf sig isAck mem S y x, List.Pairwise.filter _ hMy,
    fun k hk => (mem_ackersAt headOf sig isAck mem S y x k).1 hk, ?_⟩
  omega

/-- FINAL AGAINST EVERY HEAD'S CUT WHEN NO MEMBER HAS LEFT. If every member at every older head is a member
    at `x` still, the receipts that settle `E` at `x` are enough under rule 4 read from the head the cut
    names. One `t` serves every head here, as in `Settled.lean`. So the receipts can fall short only at an
    older head with a member that is no longer one. -/
theorem countsFrom_final_subset (S : Row → Prop) (x : Row) (hE : S E) (hMx : (mem x).Nodup)
    (hs : settledAt headOf sig isAck mem t S x)
    (hold : ∀ y, TransGen parent y x → (mem y).Nodup ∧ ∀ k, k ∈ mem y → k ∈ mem x) :
    ∀ S', Extends S S' → countsFrom parent headOf sig isCutOf isAck E mem t S' x :=
  countsFrom_final parent headOf sig isCutOf isAck E mem t S x hE
    ((blocksAt_self headOf sig isAck mem t S x hMx).2 hs)
    (fun y hy => blocksAt_of_subset headOf sig isAck mem t S y x (hold y hy).1 (hold y hy).2 hs)

omit [DecidableEq K] in
/-- With no cut of `E` held and `t` at least one, no cut is met from any head. -/
theorem no_cut_no_metFrom (S : Row → Prop) (y x : Row) (ht : 0 < t) (hno : ∀ c, S c → ¬ isCutOf c) :
    ¬ cutMetFrom parent headOf sig isCutOf isAck E mem t S y x := by
  intro ⟨V, _, hVs, htV⟩
  cases V with
  | nil =>
    have : t ≤ 0 := htV
    omega
  | cons k _ =>
    have ⟨_, ⟨c, hc, hcut, _⟩, _⟩ := hVs k (List.mem_cons_self _ _)
    exact hno c hc hcut

end Heads

/-! ## Part 5. A worked model: two heads, five voices

  Head `y` has members `k1 k2 k3`. Head `x` names `y` and has members `k1 k4 k5`. The act `e` names `x`.
  `a1 a4 a5` are acknowledgements of `e` at `x` by `k1 k4 k5`. `c1 c4 c5` are cuts of `e` naming `x` by the
  same three, and `d2 d3` are cuts of `e` naming `y` by `k2 k3`; each cut is concurrent with `e`. A cut needs
  two voices, so two receipts of three settle at `x`. -/

namespace Model

inductive Key | k1 | k2 | k3 | k4 | k5
  deriving DecidableEq, Repr

inductive R | y | x | e | a1 | a4 | a5 | c1 | c4 | c5 | d2 | d3
  deriving DecidableEq, Repr

open R

def parentB : R → R → Bool
  | y, x => true | x, e => true
  | e, a1 => true | e, a4 => true | e, a5 => true
  | x, c1 => true | x, c4 => true | x, c5 => true
  | y, d2 => true | y, d3 => true
  | _, _ => false
def parent (p q : R) : Prop := parentB p q = true

def ancB : R → R → Bool
  | y, y => false
  | y, _ => true
  | x, e => true | x, a1 => true | x, a4 => true | x, a5 => true
  | x, c1 => true | x, c4 => true | x, c5 => true
  | e, a1 => true | e, a4 => true | e, a5 => true
  | _, _ => false

theorem par_anc : ∀ p q, parentB p q = true → ancB p q = true := by
  intro p q; cases p <;> cases q <;> decide

theorem anc_step : ∀ p b c, ancB p b = true → parentB b c = true → ancB p c = true := by
  intro p b c; cases p <;> cases b <;> cases c <;> decide

theorem anc_sound {p q : R} (hpq : TransGen parent p q) : ancB p q = true := by
  induction hpq with
  | single hp => exact par_anc _ _ hp
  | tail _ hp ih => exact anc_step _ _ _ ih hp

def signerOf : R → Key
  | d2 => Key.k2 | d3 => Key.k3 | a4 => Key.k4 | c4 => Key.k4 | a5 => Key.k5 | c5 => Key.k5
  | _ => Key.k1
abbrev sig (r : R) (k : Key) : Prop := signerOf r = k

/-- The head each row names. -/
def headOf : R → R
  | y => y | x => y | d2 => y | d3 => y | _ => x

def isAckB : R → Bool | a1 => true | a4 => true | a5 => true | _ => false
def isCutB : R → Bool | c1 => true | c4 => true | c5 => true | d2 => true | d3 => true | _ => false
abbrev isAck (r : R) : Prop := isAckB r = true
abbrev isCut (r : R) : Prop := isCutB r = true

def members : R → List Key
  | y => [Key.k1, Key.k2, Key.k3]
  | _ => [Key.k1, Key.k4, Key.k5]

/-- Every cut row is concurrent with the act. -/
theorem cut_conc : ∀ c, isCut c → conc parent c e := by
  intro c hc
  refine ⟨fun h => ?_, fun h => ?_, fun h => ?_⟩
  · have h2 := anc_sound h
    revert hc h2; cases c <;> decide
  · have h2 := anc_sound h
    revert hc h2; cases c <;> decide
  · subst h; revert hc; decide

def S1b : R → Bool | y => true | x => true | e => true | a4 => true | _ => false
def S1cb : R → Bool
  | y => true | x => true | e => true | a4 => true | c1 => true | c5 => true | _ => false
def S2b : R → Bool | y => true | x => true | e => true | a4 => true | a5 => true | _ => false
def S2cb : R → Bool
  | y => true | x => true | e => true | a4 => true | a5 => true
  | c1 => true | c4 => true | c5 => true | _ => false
def S3cb : R → Bool | d2 => false | d3 => false | _ => true
def S2db : R → Bool
  | y => true | x => true | e => true | a4 => true | a5 => true | d2 => true | d3 => true | _ => false
abbrev S1 (r : R) : Prop := S1b r = true    -- the act and one receipt
abbrev S1c (r : R) : Prop := S1cb r = true  -- S1 and cuts at x by k1 and k5
abbrev S2 (r : R) : Prop := S2b r = true    -- the act and two receipts
abbrev S2c (r : R) : Prop := S2cb r = true  -- S2 and cuts at x by all three members
abbrev S3c (r : R) : Prop := S3cb r = true  -- S2c and the third receipt
abbrev S2d (r : R) : Prop := S2db r = true  -- S2 and cuts at y by k2 and k3

abbrev AckedX (S : R → Prop) (k : Key) : Prop := ackedAt headOf sig isAck S x k
abbrev VotedAt (S : R → Prop) (h : R) (k : Key) : Prop := cutVotedAt parent headOf sig isCut e S h k
abbrev MetX (S : R → Prop) : Prop := cutMetAt parent headOf sig isCut isAck e members 2 S x
abbrev CountsX (S : R → Prop) : Prop := countsAt parent headOf sig isCut isAck e members 2 S x
abbrev CountsFromX (S : R → Prop) : Prop := countsFrom parent headOf sig isCut isAck e members 2 S x
abbrev SettledX (S : R → Prop) : Prop := settledAt headOf sig isAck members 2 S x
@[reducible] noncomputable def SayCountX (S : R → Prop) : Nat :=
  sayCount parent headOf sig isCut isAck e members S x

theorem forall_mem_pair {P : Key → Prop} (a b : Key) (ha : P a) (hb : P b) :
    ∀ k, k ∈ [a, b] → P k := by
  intro k hk
  simp at hk
  rcases hk with h | h
  · rw [h]; exact ha
  · rw [h]; exact hb

theorem forall_mem_triple {P : Key → Prop} (a b c : Key) (ha : P a) (hb : P b) (hc : P c) :
    ∀ k, k ∈ [a, b, c] → P k := by
  intro k hk
  simp at hk
  rcases hk with h | h | h
  · rw [h]; exact ha
  · rw [h]; exact hb
  · rw [h]; exact hc

theorem ext_1_1c : Extends S1 S1c := by intro r; cases r <;> decide
theorem ext_2_2c : Extends S2 S2c := by intro r; cases r <;> decide
theorem ext_2c_3c : Extends S2c S3c := by intro r; cases r <;> decide
theorem ext_2_2d : Extends S2 S2d := by intro r; cases r <;> decide

theorem len_x : (members x).length = 3 := rfl

theorem not_acked (S : R → Prop) (k : Key) (h : ∀ A, S A → isAck A → sig A k → False) :
    ¬ AckedX S k :=
  fun ⟨A, h1, h2, h3, _⟩ => h A h1 h2 h3

theorem acked1 (S : R → Prop) (h : S a1) : AckedX S Key.k1 := ⟨a1, h, rfl, rfl, rfl⟩
theorem acked4 (S : R → Prop) (h : S a4) : AckedX S Key.k4 := ⟨a4, h, rfl, rfl, rfl⟩
theorem acked5 (S : R → Prop) (h : S a5) : AckedX S Key.k5 := ⟨a5, h, rfl, rfl, rfl⟩
theorem voted1 (S : R → Prop) (h : S c1) : VotedAt S x Key.k1 := ⟨c1, h, rfl, rfl, rfl, cut_conc c1 rfl⟩
theorem voted4 (S : R → Prop) (h : S c4) : VotedAt S x Key.k4 := ⟨c4, h, rfl, rfl, rfl, cut_conc c4 rfl⟩
theorem voted5 (S : R → Prop) (h : S c5) : VotedAt S x Key.k5 := ⟨c5, h, rfl, rfl, rfl, cut_conc c5 rfl⟩
theorem voted2 (S : R → Prop) (h : S d2) : VotedAt S y Key.k2 := ⟨d2, h, rfl, rfl, rfl, cut_conc d2 rfl⟩
theorem voted3 (S : R → Prop) (h : S d3) : VotedAt S y Key.k3 := ⟨d3, h, rfl, rfl, rfl, cut_conc d3 rfl⟩

theorem blocks_45 (S : R → Prop) (h4 : S a4) (h5 : S a5) :
    ∀ k, k ∈ [Key.k4, Key.k5] → k ∈ members x ∧ AckedX S k :=
  forall_mem_pair (P := fun k => k ∈ members x ∧ AckedX S k) Key.k4 Key.k5
    ⟨by decide, acked4 S h4⟩ ⟨by decide, acked5 S h5⟩

/-- Two receipts of three settle at `x`. -/
theorem settled2 : SettledX S2 :=
  settledAt_of_list headOf sig isAck members 2 S2 x [Key.k4, Key.k5] (by decide)
    (blocks_45 S2 rfl rfl) (by decide)

theorem say_2c : SayCountX S2c = 1 := by
  have hlo : 1 ≤ sayCount parent headOf sig isCut isAck e members S2c x :=
    sayCount_ge parent headOf sig isCut isAck e members S2c x [Key.k1] (by decide)
      (fun k hk => by
        rw [List.mem_singleton] at hk
        subst hk
        exact ⟨by decide, voted1 S2c rfl, not_acked S2c Key.k1 (by intro A; cases A <;> decide)⟩)
  have hhi := sayCount_le_cap parent headOf sig isCut isAck e members S2 S2c ext_2_2c x
  have hack : 2 ≤ ackCount headOf sig isAck members S2 x :=
    ackCount_ge headOf sig isAck members S2 x [Key.k4, Key.k5] (by decide) (blocks_45 S2 rfl rfl)
  have hlen := len_x
  show sayCount parent headOf sig isCut isAck e members S2c x = 1
  omega

theorem not_met_2c : ¬ MetX S2c :=
  say_settled_final_by_cap parent headOf sig isCut isAck e members 2 S2 x [Key.k4, Key.k5] (by decide)
    (blocks_45 S2 rfl rfl) (by decide) S2c ext_2_2c

theorem all_voted_2c : ∀ k, k ∈ members x → VotedAt S2c x k :=
  forall_mem_triple (P := fun k => VotedAt S2c x k) Key.k1 Key.k4 Key.k5
    (voted1 S2c rfl) (voted4 S2c rfl) (voted5 S2c rfl)

/-- THE CAP IS REACHED. Two of the three members have acknowledged. Then all three sign a cut. All three
    have voted to cut, which is more than the two a cut needs; one of them has a say; the count is one, the
    cap; no cut is met. The count that is capped is the count of voices with a say, not the count of votes. -/
theorem cap_attained :
    SettledX S2 ∧ Extends S2 S2c ∧ (∀ k, k ∈ members x → VotedAt S2c x k) ∧
      SayCountX S2c = 1 ∧ ¬ MetX S2c :=
  ⟨settled2, ext_2_2c, all_voted_2c, say_2c, not_met_2c⟩

theorem not_settled1 : ¬ SettledX S1 := by
  intro hs
  have hsplit := ack_split headOf sig isAck members S1 x
  have hnon : 2 ≤ (nonAckers headOf sig isAck members S1 x).length :=
    nodup_subset_length [Key.k1, Key.k5] (nonAckers headOf sig isAck members S1 x) (by decide)
      (forall_mem_pair (P := fun k => k ∈ nonAckers headOf sig isAck members S1 x) Key.k1 Key.k5
        ((mem_nonAckers headOf sig isAck members S1 x Key.k1).2
          ⟨by decide, not_acked S1 Key.k1 (by intro A; cases A <;> decide)⟩)
        ((mem_nonAckers headOf sig isAck members S1 x Key.k5).2
          ⟨by decide, not_acked S1 Key.k5 (by intro A; cases A <;> decide)⟩))
  have hlen := len_x
  have hs' : (members x).length < 2 + ackCount headOf sig isAck members S1 x := hs
  omega

theorem counts1 : CountsX S1 :=
  ⟨rfl, no_cut_no_met parent headOf sig isCut isAck e members 2 S1 x (by decide)
    (by intro c; cases c <;> decide)⟩

theorem not_counts1c : ¬ CountsX S1c :=
  fun h => h.2 (say_unblocked_can_cut parent headOf sig isCut isAck e members 2 S1c x
    [Key.k1, Key.k5] (by decide)
    (forall_mem_pair (P := fun k => k ∈ members x ∧ VotedAt S1c x k ∧ ¬ AckedX S1c k) Key.k1 Key.k5
      ⟨by decide, voted1 S1c rfl, not_acked S1c Key.k1 (by intro A; cases A <;> decide)⟩
      ⟨by decide, voted5 S1c rfl, not_acked S1c Key.k5 (by intro A; cases A <;> decide)⟩)
    (by decide))

/-- ONE RECEIPT SHORT. With one receipt of three the act is not settled. It counts, and two more rows end
    that. -/
theorem one_short : ¬ SettledX S1 ∧ CountsX S1 ∧ Extends S1 S1c ∧ ¬ CountsX S1c :=
  ⟨not_settled1, counts1, ext_1_1c, not_counts1c⟩

/-- So over all inputs the answer is not monotone when every answer must be final: the kernel's table does
    not satisfy the criterion as a whole, and the kernel does not say it does. -/
theorem counts_not_mono : ¬ Mono Extends Iff CountsX :=
  fun h => not_counts1c ((h S1 S1c ext_1_1c).1 counts1)

theorem say_3c : SayCountX S3c = 0 := by
  have hhi := sayCount_le_cap parent headOf sig isCut isAck e members S3c S3c (extends_refl S3c) x
  have hack : 3 ≤ ackCount headOf sig isAck members S3c x :=
    ackCount_ge headOf sig isAck members S3c x [Key.k1, Key.k4, Key.k5] (by decide)
      (forall_mem_triple (P := fun k => k ∈ members x ∧ AckedX S3c k) Key.k1 Key.k4 Key.k5
        ⟨by decide, acked1 S3c rfl⟩ ⟨by decide, acked4 S3c rfl⟩ ⟨by decide, acked5 S3c rfl⟩)
  have hlen := len_x
  show sayCount parent headOf sig isCut isAck e members S3c x = 0
  omega

/-- THE COUNT FALLS. Above the settled set the count is one; one more row, a receipt, and it is zero. -/
theorem count_falls :
    Extends S2 S2c ∧ Extends S2c S3c ∧ SayCountX S2c = 1 ∧ SayCountX S3c = 0 :=
  ⟨ext_2_2c, ext_2c_3c, say_2c, say_3c⟩

/-- So the kernel's upstream stage is not monotone under the order of the counts, even on the inputs that
    extend a settled set. Proposition 9(2) with the count as the value passed on does not apply; the paper's
    capped counter is monotone. `capped_legal` and `cutMet_mono_above` do not need it. -/
theorem count_not_mono :
    ¬ Mono (fun a b : {S : R → Prop // Extends S2 S} => Extends a.1 b.1) leN
      (fun a => SayCountX a.1) := by
  intro hm
  have h : SayCountX S2c ≤ SayCountX S3c :=
    hm ⟨S2c, ext_2_2c⟩ ⟨S3c, extends_trans S2 S2c S3c ext_2_2c ext_2c_3c⟩ ext_2c_3c
  rw [say_2c, say_3c] at h
  omega

theorem final_at_x : ∀ S', Extends S2 S' → CountsX S' :=
  countsAt_final parent headOf sig isCut isAck e members 2 S2 x rfl [Key.k4, Key.k5] (by decide)
    (blocks_45 S2 rfl rfl) (by decide)

theorem countsFrom2 : CountsFromX S2 :=
  ⟨final_at_x S2 (extends_refl S2),
   fun h _ => no_cut_no_metFrom parent headOf sig isCut isAck e members 2 S2 h x (by decide)
     (by intro c; cases c <;> decide)⟩

theorem not_countsFrom2d : ¬ CountsFromX S2d :=
  older_cut_unblocked_voids parent headOf sig isCut isAck e members 2 S2d x y (TransGen.single rfl)
    [Key.k2, Key.k3] (by decide)
    (forall_mem_pair (P := fun k => k ∈ members y ∧ VotedAt S2d y k ∧ ¬ AckedX S2d k) Key.k2 Key.k3
      ⟨by decide, voted2 S2d rfl, not_acked S2d Key.k2 (by intro A; cases A <;> decide)⟩
      ⟨by decide, voted3 S2d rfl, not_acked S2d Key.k3 (by intro A; cases A <;> decide)⟩)
    (by decide)

/-- SETTLED AT ITS HEAD, VOIDED FROM AN OLDER ONE. The act is settled at `x`: it counts against the cuts
    naming `x` in every extension. Two members at the older head `y`, who are not members at `x`, sign cuts
    naming `y`. Against the cuts naming `x` the act still counts. Under rule 4 read from the head the cut
    names it does not. Receipts from the members at the act's head do not cap a count over another head's
    members. KERNEL.md states this limit; `Reader.line_voids_old_fork` is the kernel's answer to it, for a
    reader that has acknowledged `x`, and it is not used here. The two that cut have left: by
    `countsFrom_final_subset` nothing less would do. -/
theorem settled_yet_voided :
    SettledX S2 ∧ (∀ S', Extends S2 S' → CountsX S') ∧ CountsFromX S2 ∧
      Extends S2 S2d ∧ CountsX S2d ∧ ¬ CountsFromX S2d :=
  ⟨settled2, final_at_x, countsFrom2, ext_2_2d, final_at_x S2d ext_2_2d, not_countsFrom2d⟩

/-- The receipts at `x` do not block at `y`, as they must not if `countsFrom_final` is to hold. -/
theorem not_blocked_at_y : ¬ blocksAt headOf sig isAck members 2 S2 y x := by
  intro hb
  refine not_countsFrom2d
    (countsFrom_final parent headOf sig isCut isAck e members 2 S2 x rfl
      ⟨[Key.k4, Key.k5], by decide, blocks_45 S2 rfl rfl, by decide⟩ (fun h hh => ?_) S2d ext_2_2d)
  have h2 := anc_sound hh
  revert hh h2
  cases h <;> first | exact fun _ _ => hb | exact fun _ h3 => absurd h3 (by decide)

end Model

/-! ## Axioms used

  Printed: the theorems the header names and those that state a result. The lemmas that only carry a proof
  (membership in a filtered list, the model's single rows) are not printed; `Audit.lean` checks every
  declaration of this file, printed or not. -/

#print axioms legalOut_canon
#print axioms mono_iff_legal
#print axioms freeTerm_iff_legal
#print axioms freeTerm_up
#print axioms guard_test
#print axioms prop9_2
#print axioms const_monoOn
#print axioms capped_legal
#print axioms capc_mono
#print axioms tst_not_mono
#print axioms tst_not_legal
#print axioms tst_const
#print axioms tst_monoOn
#print axioms capc_guards
#print axioms capc_guards_iff
#print axioms capped_mono
#print axioms capped_value
#print axioms capped_counter_legal
#print axioms paper_example
#print axioms cutMet_iff_count
#print axioms say_plus_ack
#print axioms sayCount_le_cap
#print axioms ackCount_mono
#print axioms settledAt_mono
#print axioms settledAt_iff_tst
#print axioms count_capped_legal
#print axioms count_capped_false
#print axioms count_guards
#print axioms say_settled_final_by_cap
#print axioms countsAt_final_by_cap
#print axioms same_statements
#print axioms nineteen_ten
#print axioms unsettled_can_cut
#print axioms final_iff_settledAt
#print axioms counts_final_iff_settledAt
#print axioms legal_no_iff_settledAt
#print axioms settled_counts_final
#print axioms settled_mono_fn
#print axioms settled_iff_counts_final
#print axioms freeTerm_counts_iff_settled
#print axioms receipts_needed
#print axioms one_can_cut_needs_all
#print axioms lone_voice_no_cut
#print axioms cutMet_is_cutTest
#print axioms votes_mono
#print axioms cutTest_not_mono
#print axioms cutTest_monoOn
#print axioms cutMet_mono_above
#print axioms say_settled_final_by_9_2
#print axioms same_statement_9_2
#print axioms blocksAt_mono
#print axioms blocksAt_self
#print axioms from_blocked_final
#print axioms countsFrom_final
#print axioms countsFrom_final_same_members
#print axioms blocksAt_of_subset
#print axioms countsFrom_final_subset
#print axioms Model.cap_attained
#print axioms Model.one_short
#print axioms Model.counts_not_mono
#print axioms Model.count_falls
#print axioms Model.count_not_mono
#print axioms Model.settled_yet_voided
#print axioms Model.not_blocked_at_y

end CappedCounter

end Kernel
