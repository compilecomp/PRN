/- CEP:FILE: formal/PrnCore/SI/Acceptance.lean
CEP:WHAT: The acceptance-controller theorems of design.md Part XX (section 80): the Bool/Prop bridges for every decidable gate function of PrnCore.SI.Basic (Cm, Cl, Ci, Cn, Ce, and the improvement gate I, together with the aggregate siAcceptGateB), the acceptance decomposition (acceptance implies each of the six checks individually, including the improvement disjunction), the converse assembly (the six checks jointly imply acceptance), the per-check failure rejection theorems (a single failing check rejects the candidate), the no-compensation theorem (no rational weight vector rescues a failed correctness check, because acceptance never consults siScore), and the concrete rejection witness (a Pareto-improving candidate that passes five checks but fails Cm is still rejected).
CEP:WHY: design.md section 83 requires the Lean formalization to prove the acceptance decomposition and the no-compensation theorem over the finite rational model, and section 80.3 requires that the failure of any single check rejects the candidate regardless of performance measurements or scores; this module is the machine-checked statement of those guarantees, and it is the Lean counterpart of the Python acceptance controller prn_core/si/acceptance.py.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every theorem is a full proof; a failing check here is a build failure. The rejection theorems are stated on the exact negations of the checks, so a silently weakened gate function in PrnCore.SI.Basic would break this module's compile rather than pass unnoticed. No target was dropped or weakened.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); PrnCore.SI.Basic supplies SiGateInputs, the gate functions, and their propositional mirrors. The finite rational model of Parts I through XIX is inherited unchanged: obligations, traces, and test results are finite lists and performance components are rationals. Kernel evaluation of decide on concrete rational literals is used for the witness and is permitted by design; the compiled compiler bridge is never used.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake env lean PrnCore/SI/Acceptance.lean in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/SI/Acceptance.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none; the only inherited logical foundation is Lean's own (propext, Classical.choice, Quot.sound) through Lean core lemmas, and no proof-bridge constant is used.
-/

import PrnCore.SI.Basic

/- Section 1: the Bool/Prop bridge toolkit. Every proof in this module moves
between a decidable gate function of PrnCore.SI.Basic and its propositional
mirror; the tools below are the shared Bool algebra, list-membership, rational
order, and reassociation facts those bridges need. -/

-- CEP:WHAT: Negation flip: a negated boolean is true exactly when the boolean is false.
-- CEP:WHY: The proper-inclusion gate negates list membership tests; its bridge must turn a boolean negation into a propositional negation, and Lean core states this only as a propositional equality, so the iff is derived once here by case analysis.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Bool case analysis of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccBoolNotTrueIffFalse (b : Bool) : (!b) = true ↔ b = false := by
  cases b with
  | false => exact ⟨fun _ => rfl, fun _ => rfl⟩
  | true => exact ⟨fun h => h.symm, fun h => h.symm⟩

-- CEP:WHAT: A boolean that is not true is false.
-- CEP:WHY: Membership bridges deliver "not contained" facts as negated boolean equalities; this turns them into the false value the negation flip consumes.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Bool case analysis of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccEqFalseOfNeTrue (b : Bool) (h : ¬ (b = true)) : b = false := by
  cases b with
  | false => rfl
  | true => exact absurd rfl h

-- CEP:WHAT: String-list containment bridge: a finite string list contains a string as a boolean test exactly when the string is a member of the list.
-- CEP:WHY: The Ci gate and the improvement gate consume membership through List.contains on strings; every inclusion bridge below needs the membership equivalence as an iff.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: List.contains_iff_mem of Lean 4 core with the LawfulBEq String instance.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input; string comparison is structural.
theorem siAccContainsIff (l : List String) (x : String) : l.contains x = true ↔ x ∈ l :=
  List.contains_iff_mem

-- CEP:WHAT: Pointwise congruence under a bounded quantifier: equivalent predicates over a finite list give equivalent bounded universal statements.
-- CEP:WHY: The correctness, Ci, and Ce bridges turn List.all facts into pointwise universal facts; the transport of the predicate equivalence under the bounded quantifier is shared by all of them.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccForallMemIff {α : Type} {l : List α} {p q : α → Prop}
    (h : ∀ x, p x ↔ q x) : (∀ x ∈ l, p x) ↔ (∀ x ∈ l, q x) := by
  constructor
  · intro hall x hx; exact (h x).mp (hall x hx)
  · intro hall x hx; exact (h x).mpr (hall x hx)

-- CEP:WHAT: A string that is not a member of a finite list is not contained by the list's boolean membership test.
-- CEP:WHY: The proper-inclusion bridge produces its witness existence from a boolean any over negated containment tests; the backward direction of that bridge must convert a propositional non-membership into the false containment value.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: siAccContainsIff and siAccEqFalseOfNeTrue.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccContainsFalseOfNotMem (l : List String) (x : String) (hout : ¬ x ∈ l) :
    l.contains x = false :=
  siAccEqFalseOfNeTrue (l.contains x) (fun hct => hout ((siAccContainsIff l x).mp hct))

-- CEP:WHAT: Rational strictness transport: a at most b and b strictly below c give a strictly below c.
-- CEP:WHY: The error-bound rejection theorem chains the accepted non-strict bound with the violated strict bound; Lean core's Rat lemmas carry only the non-strict transitivity, so the strict variant is derived once here, mirroring the derivation pattern the repository already uses for tolerance arithmetic.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat.lt_iff_le_and_not_ge, Rat.le_trans, and Rat.le_of_lt of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccRatLtOfLeOfLt {a b c : Rat} (h1 : a ≤ b) (h2 : b < c) : a < c := by
  have hale : a ≤ c := Rat.le_trans h1 (Rat.le_of_lt h2)
  refine (Rat.lt_iff_le_and_not_ge (a := a) (b := c)).mpr ⟨hale, ?_⟩
  intro hcge
  have hcb : c ≤ b := Rat.le_trans hcge h1
  have hnge : ¬ c ≤ b := (Rat.lt_iff_le_and_not_ge (a := b) (b := c)).mp h2 |>.2
  exact hnge hcb

-- CEP:WHAT: Conjunction reassociation: a left-nested five-fold conjunction is equivalent to the right-nested five-fold conjunction.
-- CEP:WHY: Lean's boolean and chains associate to the left while the propositional performance-vector conjunction associates to the right; the weak-dominance bridge must cross that boundary exactly once, and the reassociation is stated here so the bridge stays a one-line application.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccAndFlat5Iff {a b c d e : Prop} :
    ((((a ∧ b) ∧ c) ∧ d) ∧ e) ↔ a ∧ b ∧ c ∧ d ∧ e := by
  constructor
  · intro h; exact ⟨h.1.1.1.1, h.1.1.1.2, h.1.1.2, h.1.2, h.2⟩
  · intro h; exact ⟨⟨⟨⟨h.1, h.2.1⟩, h.2.2.1⟩, h.2.2.2.1⟩, h.2.2.2.2⟩

-- CEP:WHAT: Disjunction reassociation: a left-nested three-fold disjunction is equivalent to the right-nested three-fold disjunction.
-- CEP:WHY: The improvement gate's boolean or chain associates to the left while its propositional mirror associates to the right; the improvement bridge reassociates the two boolean levels into the three disjuncts of the mirror through this lemma.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccOrFlat3Iff {a b c : Prop} : ((a ∨ b) ∨ c) ↔ a ∨ b ∨ c := by
  constructor
  · intro h
    rcases h with h | h
    · rcases h with h | h
      · exact Or.inl h
      · exact Or.inr (Or.inl h)
    · exact Or.inr (Or.inr h)
  · intro h
    rcases h with h | h
    · exact Or.inl (Or.inl h)
    · rcases h with h | h
      · exact Or.inl (Or.inr h)
      · exact Or.inr h

-- CEP:WHAT: Disjunction reassociation: a left-nested five-fold disjunction is equivalent to the right-nested five-fold disjunction.
-- CEP:WHY: The strict-improvement disjunct of the performance gate is a five-component boolean or chain on the boolean side and a five-component right-nested disjunction on the propositional side; the bridge needs the five-fold reassociation.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccOrFlat5Iff {a b c d e : Prop} :
    ((((a ∨ b) ∨ c) ∨ d) ∨ e) ↔ a ∨ b ∨ c ∨ d ∨ e := by
  constructor
  · intro h
    rcases h with h | h
    · rcases h with h | h
      · rcases h with h | h
        · rcases h with h | h
          · exact Or.inl h
          · exact Or.inr (Or.inl h)
        · exact Or.inr (Or.inr (Or.inl h))
      · exact Or.inr (Or.inr (Or.inr (Or.inl h)))
    · exact Or.inr (Or.inr (Or.inr (Or.inr h)))
  · intro h
    rcases h with h | h
    · exact Or.inl (Or.inl (Or.inl (Or.inl h)))
    · rcases h with h | h
      · exact Or.inl (Or.inl (Or.inl (Or.inr h)))
      · rcases h with h | h
        · exact Or.inl (Or.inl (Or.inr h))
        · rcases h with h | h
          · exact Or.inl (Or.inr h)
          · exact Or.inr h

/- Section 2: the per-gate Bool/Prop bridges. Each gate function of
PrnCore.SI.Basic is decidable; its propositional mirror is the check the
design text states. The bridges prove the two forms equivalent so that the
decomposition, rejection, and gate theorems of Sections 3 through 7 can be
stated in the propositional vocabulary while remaining verifiable facts about
the decidable controller. -/

-- CEP:WHAT: Correctness bridge: the decidable correctness test over an obligation list is true exactly when every obligation of the list is proven or conditional.
-- CEP:WHY: The Cm gate computes correctness as a List.all test; the propositional SiCorrect is the form the acceptance decomposition states, so the equivalence is the entry bridge of the whole module.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: List.all_eq_true of Lean 4 core; siStatusSatisfies and SiCorrect of PrnCore.SI.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccCorrectBIff (obs : List SiObligation) : siCorrectB obs = true ↔ SiCorrect obs :=
  List.all_eq_true

-- CEP:WHAT: Cm bridge: the Cm gate of the gate inputs is true exactly when the candidate's obligations are correct.
-- CEP:WHY: siCmB is the correctness test applied to the obligation field; this is the gate-level form the aggregate gate theorem and the rejection witness consume.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: siAccCorrectBIff.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccCmBIff (g : SiGateInputs) : siCmB g = true ↔ SiCorrect g.obligations :=
  siAccCorrectBIff g.obligations

-- CEP:WHAT: Cl bridge: the Lean gate is true exactly when the unresolved-proof count is zero and the disclosed-allowance bound on the count of declared foundational constants is respected.
-- CEP:WHY: The Cl gate conjoins two comparisons, a natural-number equality test and a decidable order test; the propositional mirror carries both as separate conjuncts, and the boolean conjunction splits into exactly those two.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: beq_iff_eq and decide_eq_true_iff of Lean 4 core with the Nat instances.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccClBIff (g : SiGateInputs) :
    siClB g = true ↔ (g.unprovenCount = 0 ∧ g.axiomCount ≤ g.allowedAxiomCount) := by
  unfold siClB
  rw [Bool.and_eq_true]
  exact and_congr (beq_iff_eq) (decide_eq_true_iff)

-- CEP:WHAT: Inclusion bridge: the decidable finite list inclusion test is true exactly when every element of the first list is a member of the second.
-- CEP:WHY: The Ci gate and the proper-inclusion gate both compute inclusions with List.all over List.contains; the pointwise membership equivalence of Section 1 transports the bounded universal statement.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: List.all_eq_true of Lean 4 core; siAccContainsIff and siAccForallMemIff.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccListInclBIff (l1 l2 : List String) : siListInclB l1 l2 = true ↔ siListIncl l1 l2 := by
  unfold siListInclB siListIncl
  rw [List.all_eq_true]
  exact siAccForallMemIff (fun x => siAccContainsIff l2 x)

-- CEP:WHAT: Ci bridge: the implementation-refinement gate is true exactly when every implementation trace is an allowed trace.
-- CEP:WHY: siCiB applies the inclusion test to the trace fields; the propositional mirror is the inclusion statement the acceptance decomposition projects.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: siAccListInclBIff.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccCiBIff (g : SiGateInputs) : siCiB g = true ↔ siListIncl g.traces g.allowedTraces :=
  siAccListInclBIff g.traces g.allowedTraces

-- CEP:WHAT: Cn bridge: the numerical-contract gate is true exactly when the observed error is within the permitted error bound.
-- CEP:WHY: siCnB is a decide on the rational order comparison; decide_eq_true_iff is the whole bridge, which is what makes the decidable controller and the propositional contract interchangeable.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: decide_eq_true_iff of Lean 4 core with the rational order decidability instance.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccCnBIff (g : SiGateInputs) : siCnB g = true ↔ g.errObserved ≤ g.errBound :=
  decide_eq_true_iff

-- CEP:WHAT: Ce bridge: the empirical-battery gate is true exactly when every test result of the battery is passing.
-- CEP:WHY: siCeB computes the battery as a List.all over the identity; the propositional mirror is the pointwise statement that every recorded result is true, which is the form the decomposition and the test-rejection theorem use.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: List.all_eq_true of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccCeBIff (g : SiGateInputs) : siCeB g = true ↔ ∀ b ∈ g.testResults, b = true :=
  List.all_eq_true

-- CEP:WHAT: Proper-inclusion witness bridge: the boolean existential over a second-list element outside the first list is true exactly when such an element exists propositionally.
-- CEP:WHY: The kind A improvement gate computes proper inclusion as an inclusion test conjoined with a List.any of negated containment tests; the bridge from the boolean existential to the propositional existence is the second conjunct of the proper-inclusion bridge.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: List.any_eq_true, siAccBoolNotTrueIffFalse, siAccContainsIff, and siAccContainsFalseOfNotMem.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccAnyNotMemIff (l1 l2 : List String) :
    l2.any (fun x => !l1.contains x) = true ↔ ∃ x ∈ l2, x ∉ l1 := by
  rw [List.any_eq_true]
  constructor
  · intro h
    obtain ⟨x, hx, hnc⟩ := h
    refine ⟨x, hx, ?_⟩
    intro hmem
    have hc : l1.contains x = true := (siAccContainsIff l1 x).mpr hmem
    have hf : l1.contains x = false := (siAccBoolNotTrueIffFalse (l1.contains x)).mp hnc
    rw [hc] at hf
    cases hf
  · intro h
    obtain ⟨x, hx, hout⟩ := h
    refine ⟨x, hx, ?_⟩
    exact (siAccBoolNotTrueIffFalse (l1.contains x)).mpr (siAccContainsFalseOfNotMem l1 x hout)

-- CEP:WHAT: Proper-inclusion bridge: the decidable proper inclusion test is true exactly when the propositional proper inclusion holds, that is inclusion plus a second-list element outside the first.
-- CEP:WHY: The kind A improvement disjunct is computed by siListProperInclB; its propositional mirror is what the improvement bridge and the capability-expansion theorems of the sibling modules state.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: siAccListInclBIff and siAccAnyNotMemIff.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccListProperInclBIff (l1 l2 : List String) :
    siListProperInclB l1 l2 = true ↔ siListProperIncl l1 l2 := by
  unfold siListProperInclB siListProperIncl
  rw [Bool.and_eq_true]
  exact and_congr (siAccListInclBIff l1 l2) (siAccAnyNotMemIff l1 l2)

-- CEP:WHAT: Weak-dominance bridge: the decidable weak-dominance test on the rational performance vector is true exactly when every component of the candidate is at most the baseline's.
-- CEP:WHY: The strict-improvement gate conjoins weak dominance with a strict component; the propositional mirror siPerfNoWorse is the five-fold conjunction the Pareto theorems of the sibling module consume, and the boolean chain and the conjunction associate differently, so the Section 1 reassociation closes the gap.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Bool.and_eq_true and decide_eq_true_iff of Lean 4 core; siAccAndFlat5Iff.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccPerfNoWorseBIff (base cand : SiPerfVector) :
    siPerfNoWorseB base cand = true ↔ siPerfNoWorse base cand := by
  unfold siPerfNoWorseB siPerfNoWorse
  rw [Bool.and_eq_true, Bool.and_eq_true, Bool.and_eq_true, Bool.and_eq_true,
      decide_eq_true_iff, decide_eq_true_iff, decide_eq_true_iff, decide_eq_true_iff,
      decide_eq_true_iff]
  exact siAccAndFlat5Iff

-- CEP:WHAT: Strict-improvement bridge: the decidable strict-improvement test is true exactly when weak dominance holds together with a strict improvement in at least one component.
-- CEP:WHY: The kind B improvement disjunct is computed by siPerfStrictlyImprovesB; the propositional mirror is the form the improvement gate bridge and the witness theorem state, and the five-fold strict disjunction is reassociated from the boolean or chain by the Section 1 tools.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Bool.and_eq_true, Bool.or_eq_true, and decide_eq_true_iff of Lean 4 core; siAccPerfNoWorseBIff and siAccOrFlat5Iff.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccPerfStrictlyImprovesBIff (base cand : SiPerfVector) :
    siPerfStrictlyImprovesB base cand = true ↔ siPerfStrictlyImproves base cand := by
  unfold siPerfStrictlyImprovesB siPerfStrictlyImproves
  rw [Bool.and_eq_true, siAccPerfNoWorseBIff, Bool.or_eq_true, Bool.or_eq_true,
      Bool.or_eq_true, Bool.or_eq_true,
      decide_eq_true_iff, decide_eq_true_iff, decide_eq_true_iff, decide_eq_true_iff,
      decide_eq_true_iff]
  constructor
  · intro h; exact ⟨h.1, siAccOrFlat5Iff.mp h.2⟩
  · intro h; exact ⟨h.1, siAccOrFlat5Iff.mpr h.2⟩

-- CEP:WHAT: Improvement-gate bridge: the I gate is true exactly when at least one of capability expansion, strict performance improvement, or numerical error improvement holds.
-- CEP:WHY: The I gate is the three-disjunct or of design.md section 80.1; the propositional mirror is the disjunction the acceptance decomposition projects and the valid-improvement classification of the sibling module reuses, so the equivalence is stated at the gate level.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Bool.or_eq_true and decide_eq_true_iff of Lean 4 core; siAccOrFlat3Iff, siAccListProperInclBIff, and siAccPerfStrictlyImprovesBIff.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccImprovementBIff (g : SiGateInputs) :
    siImprovementB g = true ↔
      (siListProperIncl g.domainBase g.domainNew ∨
        siPerfStrictlyImproves g.perfBase g.perfNew ∨
        g.perfNew.err < g.perfBase.err) := by
  unfold siImprovementB
  rw [Bool.or_eq_true, Bool.or_eq_true]
  exact Iff.trans siAccOrFlat3Iff (or_congr (siAccListProperInclBIff g.domainBase g.domainNew)
    (or_congr (siAccPerfStrictlyImprovesBIff g.perfBase g.perfNew) decide_eq_true_iff))

-- CEP:WHAT: The aggregate gate bridge: the decidable acceptance predicate siAcceptGateB is true exactly when the propositional acceptance predicate SiAccept holds.
-- CEP:WHY: design.md section 80.1 defines acceptance as the six-check conjunction; the decidable controller computes it and the theorems of this module reason in the propositional mirror, so the two forms are proved equivalent gate by gate, with the Cl gate covering the two Lean-gate conjuncts of the mirror.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Bool.and_eq_true of Lean 4 core; the six per-gate bridges above.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input; the gate reads only the recorded evidence fields.
theorem siAcceptGateBIff (g : SiGateInputs) : siAcceptGateB g = true ↔ SiAccept g := by
  unfold siAcceptGateB SiAccept
  rw [Bool.and_eq_true, Bool.and_eq_true, Bool.and_eq_true, Bool.and_eq_true, Bool.and_eq_true]
  constructor
  · intro h
    obtain ⟨⟨⟨⟨⟨hc, hl⟩, hi⟩, hn⟩, he⟩, him⟩ := h
    obtain ⟨hZero, hBound⟩ := (siAccClBIff g).mp hl
    exact ⟨(siAccCmBIff g).mp hc, hZero, hBound, (siAccCiBIff g).mp hi,
      (siAccCnBIff g).mp hn, (siAccCeBIff g).mp he, (siAccImprovementBIff g).mp him⟩
  · intro h
    exact ⟨⟨⟨⟨⟨(siAccCmBIff g).mpr h.1, (siAccClBIff g).mpr ⟨h.2.1, h.2.2.1⟩⟩,
      (siAccCiBIff g).mpr h.2.2.2.1⟩, (siAccCnBIff g).mpr h.2.2.2.2.1⟩,
      (siAccCeBIff g).mpr h.2.2.2.2.2.1⟩, (siAccImprovementBIff g).mpr h.2.2.2.2.2.2⟩

/- Section 3: the acceptance decomposition. Acceptance implies each of the six
checks of design.md section 80.1 individually; the Lean gate contributes two
conjuncts and the improvement gate one disjunction, so the decomposition is
stated as seven projection theorems. -/

-- CEP:WHAT: Decomposition, Cm: an accepted candidate's obligations are correct, every status proven or conditional.
-- CEP:WHY: design.md section 83 requires acceptance to imply each check individually; the correctness projection is the one the no-compensation theorem and the rejection witness negate.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: SiAccept of PrnCore.SI.Basic as the conjunction of the six checks.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccCorrectOfAccept (g : SiGateInputs) (h : SiAccept g) : SiCorrect g.obligations := h.1

-- CEP:WHAT: Decomposition, Cl part one: an accepted candidate has zero unresolved proof obligations.
-- CEP:WHY: The Lean gate of design.md section 80.1 requires compilation with no unresolved proof obligations; the acceptance decomposition projects the zero count.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: SiAccept of PrnCore.SI.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccSorryZeroOfAccept (g : SiGateInputs) (h : SiAccept g) : g.unprovenCount = 0 := h.2.1

-- CEP:WHAT: Decomposition, Cl part two: an accepted candidate respects the disclosed allowance on its count of declared foundational constants.
-- CEP:WHY: The audited-constants half of the Lean gate; the projection is the exact bound the rejection theorem negates.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: SiAccept of PrnCore.SI.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccAxiomBoundedOfAccept (g : SiGateInputs) (h : SiAccept g) :
    g.axiomCount ≤ g.allowedAxiomCount := h.2.2.1

-- CEP:WHAT: Decomposition, Ci: every implementation trace of an accepted candidate is an allowed trace.
-- CEP:WHY: The implementation-refinement check of design.md section 80.1; the projection is the inclusion statement over the recorded trace lists.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: SiAccept of PrnCore.SI.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccTracesOfAccept (g : SiGateInputs) (h : SiAccept g) :
    siListIncl g.traces g.allowedTraces := h.2.2.2.1

-- CEP:WHAT: Decomposition, Cn: the observed error of an accepted candidate is within its permitted error bound.
-- CEP:WHY: The numerical contract of design.md section 80.1; the projection is the rational inequality over the recorded error fields.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: SiAccept of PrnCore.SI.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccErrorBoundedOfAccept (g : SiGateInputs) (h : SiAccept g) :
    g.errObserved ≤ g.errBound := h.2.2.2.2.1

-- CEP:WHAT: Decomposition, Ce: every result of an accepted candidate's empirical battery is passing.
-- CEP:WHY: The independent empirical battery of design.md section 80.1; the projection is the pointwise statement over the recorded result list.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: SiAccept of PrnCore.SI.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccTestsOfAccept (g : SiGateInputs) (h : SiAccept g) :
    ∀ b ∈ g.testResults, b = true := h.2.2.2.2.2.1

-- CEP:WHAT: Decomposition, I: an accepted candidate demonstrates an improvement, at least one of capability expansion, strict performance improvement, or numerical error improvement.
-- CEP:WHY: Design.md section 80.2 condition 8 requires an actual improvement of a kind of section 79.3; the projection is exactly the improvement disjunction of the acceptance predicate.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: SiAccept of PrnCore.SI.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccImprovementOfAccept (g : SiGateInputs) (h : SiAccept g) :
    siListProperIncl g.domainBase g.domainNew ∨ siPerfStrictlyImproves g.perfBase g.perfNew ∨
      g.perfNew.err < g.perfBase.err := h.2.2.2.2.2.2

/- Section 4: the converse assembly. The decomposition projections are all
projections of one conjunction, so the checks also assemble back into
acceptance; the acceptance predicate is the exact conjunction of the parts. -/

-- CEP:WHAT: Converse assembly: a candidate whose obligations are correct, whose unresolved-proof count is zero, whose declared-constant count is within its allowance, whose traces are included in the allowed traces, whose observed error is within its bound, whose battery passes pointwise, and which demonstrates an improvement, is accepted.
-- CEP:WHY: The acceptance predicate of design.md section 80.1 is the conjunction of exactly these checks, so the controller is neither stronger nor weaker than its documented parts; this closes the decomposition loop and certifies that no silent extra condition was smuggled into SiAccept.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: SiAccept of PrnCore.SI.Basic as the plain conjunction of the six checks with the Lean gate contributing two conjuncts.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAcceptOfParts (g : SiGateInputs)
    (h1 : SiCorrect g.obligations) (h2 : g.unprovenCount = 0)
    (h3 : g.axiomCount ≤ g.allowedAxiomCount) (h4 : siListIncl g.traces g.allowedTraces)
    (h5 : g.errObserved ≤ g.errBound) (h6 : ∀ b ∈ g.testResults, b = true)
    (h7 : siListProperIncl g.domainBase g.domainNew ∨ siPerfStrictlyImproves g.perfBase g.perfNew ∨
      g.perfNew.err < g.perfBase.err) : SiAccept g := ⟨h1, h2, h3, h4, h5, h6, h7⟩

/- Section 5: per-check failure rejection. Design.md section 80.3: failure of
any single check rejects the candidate regardless of performance measurements,
scores, or the number of other checks passed. Each theorem negates one check
and concludes non-acceptance. -/

-- CEP:WHAT: Rejection by Cm: a candidate whose obligations are not correct is not accepted.
-- CEP:WHY: Design.md section 80.3: a failed correctness check rejects the candidate regardless of any other measurements; this is the correctness instance of that clause.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: SiAccept of PrnCore.SI.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccCmFailRejects (g : SiGateInputs) (h : ¬ SiCorrect g.obligations) : ¬ SiAccept g :=
  fun hacc => h hacc.1

-- CEP:WHAT: Rejection by Cl part one: a candidate with a nonzero unresolved-proof count is not accepted.
-- CEP:WHY: The Lean gate half of the section 80.3 rejection clause; a single unresolved proof obligation rejects regardless of the other checks.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: SiAccept of PrnCore.SI.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccSorryRejects (g : SiGateInputs) (h : g.unprovenCount ≠ 0) : ¬ SiAccept g :=
  fun hacc => h hacc.2.1

-- CEP:WHAT: Rejection by Cl part two: a candidate whose declared-constant count exceeds its disclosed allowance is not accepted.
-- CEP:WHY: The audited-constants half of the Lean gate; exceeding the allowance is a single-check failure, so section 80.3 applies and the candidate is rejected.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Nat.lt_of_le_of_lt and Nat.lt_irrefl of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccAxiomRejects (g : SiGateInputs) (h : g.allowedAxiomCount < g.axiomCount) :
    ¬ SiAccept g := by
  intro hacc
  exact Nat.lt_irrefl g.axiomCount (Nat.lt_of_le_of_lt hacc.2.2.1 h)

-- CEP:WHAT: Rejection by Ci: a candidate with an implementation trace outside the allowed traces is not accepted.
-- CEP:WHY: The implementation-refinement instance of the section 80.3 rejection clause.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: SiAccept of PrnCore.SI.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccTraceRejects (g : SiGateInputs) (h : ¬ siListIncl g.traces g.allowedTraces) :
    ¬ SiAccept g := fun hacc => h hacc.2.2.2.1

-- CEP:WHAT: Rejection by Cn: a candidate whose observed error exceeds its permitted bound is not accepted.
-- CEP:WHY: The numerical-contract instance of the section 80.3 rejection clause; the violated strict bound is chained against the accepted non-strict bound to derive the contradiction.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat.lt_irrefl of Lean 4 core; siAccRatLtOfLeOfLt of Section 1.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccErrorRejects (g : SiGateInputs) (h : g.errBound < g.errObserved) : ¬ SiAccept g := by
  intro hacc
  exact Rat.lt_irrefl (siAccRatLtOfLeOfLt hacc.2.2.2.2.1 h)

-- CEP:WHAT: Rejection by Ce: a candidate whose empirical battery records a failing result is not accepted.
-- CEP:WHY: The empirical instance of the section 80.3 rejection clause; one failing test result contradicts the pointwise passing conjunct of acceptance.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Bool case analysis of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siAccTestRejects (g : SiGateInputs) (h : ∃ b ∈ g.testResults, b = false) :
    ¬ SiAccept g := by
  intro hacc
  obtain ⟨b, hmem, hfalse⟩ := h
  have htrue : b = true := hacc.2.2.2.2.2.1 b hmem
  rw [hfalse] at htrue
  cases htrue

/- Section 6: the no-compensation theorem of design.md section 80.3. The
theorem carries an arbitrary rational weight vector as parameters so that the
statement itself records that no weight vector rescues a failed correctness
check; the proof ignores the weights by design, because the acceptance
predicate never consults the weighted score siScore. -/

-- CEP:WHAT: The no-compensation theorem: for every candidate and every rational weight vector w1 through w5, a candidate whose obligations are not correct is not accepted, regardless of its weighted performance score.
-- CEP:WHY: Design.md sections 79.3 and 80.3 prohibit a weighted score from compensating a correctness violation; carrying the five weights as parameters makes the quantification over all weight vectors part of the machine-checked statement, and the proof's ignoring of them is exactly the point: SiAccept does not consult siScore, so no weights can rescue a failed correctness check.
-- CEP:STATUS: complete
-- CEP:FAILURE: The weights are deliberately unused because the acceptance predicate is defined without them; the set_option directly below marks that deliberate non-consultation for the unused-variable linter, and any use of the weights or of siScore here would silently claim the theorem says something it does not.
-- CEP:ASSUMES: SiAccept of PrnCore.SI.Basic as the six-check conjunction; siScore and the weights exist only to be quantified over in the statement.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
set_option linter.unusedVariables false in
theorem siAccNoCompensation (g : SiGateInputs) (w1 w2 w3 w4 w5 : Rat)
    (h : ¬ SiCorrect g.obligations) : ¬ SiAccept g := fun hacc => h hacc.1

/- Section 7: the rejection witness. A concrete candidate that Pareto-improves
the baseline on every performance component and passes the Cl, Ci, Cn, Ce,
and I gates, yet fails the Cm gate on one invalid obligation, is rejected:
this is design.md section 80.3 made concrete, and it is the Lean counterpart
of the no-compensation test required for prn_core/si/acceptance.py in
section 84.3. -/

-- CEP:WHAT: The rejection witness: there is a concrete gate-input record whose new performance vector strictly Pareto-improves the baseline's, which passes the Lean, inclusion, numerical, empirical, and improvement gates, whose Cm gate is false, and which is not accepted.
-- CEP:WHY: Design.md section 83 requires the no-compensation theorem with an explicit witness: a candidate with a failed correctness check is rejected regardless of performance; the witness carries one invalid obligation named ob1, zero unresolved proofs, a within-bound observed error, a passing battery, and performance vectors of all ones against all zeros, so the improvement is a strict Pareto improvement and still the candidate fails acceptance through Cm alone.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The concrete rational comparisons 0 at most 1 and 0 strictly below 1 are decided by kernel evaluation of decide on rational literals, which is permitted; the five gate values and the status of the single invalid obligation are decided by kernel reduction of the definitions on the concrete record.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input; the witness is fully concrete.
theorem siAccRejectWitness :
    ∃ g : SiGateInputs,
      siPerfStrictlyImproves g.perfBase g.perfNew ∧
      siCmB g = false ∧ siClB g = true ∧ siCiB g = true ∧ siCnB g = true ∧
      siCeB g = true ∧ siImprovementB g = true ∧ ¬ SiAccept g := by
  refine ⟨{ obligations := [{ name := "ob1", status := SiProofStatus.invalid }],
            unprovenCount := 0, axiomCount := 0, allowedAxiomCount := 0,
            traces := [], allowedTraces := [], errObserved := 0, errBound := 1,
            testResults := [true],
            perfBase := { time := 1, memory := 1, work := 1, err := 1, scal := 1 },
            perfNew := { time := 0, memory := 0, work := 0, err := 0, scal := 0 },
            domainBase := [], domainNew := [], inputSupportBase := [], inputSupportNew := [] },
    ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_⟩
  · exact ⟨⟨by decide, by decide, by decide, by decide, by decide⟩, Or.inl (by decide)⟩
  · rfl
  · rfl
  · rfl
  · rfl
  · rfl
  · rfl
  · intro hacc
    have hbad : siStatusSatisfies SiProofStatus.invalid = true :=
      hacc.1 { name := "ob1", status := SiProofStatus.invalid } List.mem_cons_self
    have hbad' : false = true := hbad
    cases hbad'
