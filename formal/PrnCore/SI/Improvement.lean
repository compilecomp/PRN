/- CEP:FILE: formal/PrnCore/SI/Improvement.lean
CEP:WHAT: The improvement-classification layer of design.md Part XX (PRN-SI): two rational strictness-transport helpers; the Pareto-dominance theory of the five-component performance vector (reflexivity and transitivity of weak dominance, irreflexivity, transitivity in both hypothesis orders, and asymmetry of strict Pareto improvement); the inclusion theory of finite capability domains (reflexivity and transitivity of inclusion, irreflexivity of proper inclusion, and proper-inclusion transitivity through inclusion); and the valid-improvement classification of design.md section 83 (capability expansion, strict Pareto improvement, and numerical error improvement each yield a valid improvement under preserved correctness; an invalid obligation bars validity; a dominated candidate is not a strict Pareto improvement).
CEP:WHY: design.md section 83 requires the Lean formalization to prove that strict dominance on the rational performance vector is irreflexive and transitive, and that capability expansion with preserved correctness is a valid capability improvement while strict Pareto improvement with preserved correctness is a valid computational improvement; design.md section 80.3 makes the asymmetry of mutual strict improvement the dominance-rejection property of the acceptance controller; these are the theorems the Python acceptance controller (prn_core/si/acceptance.py) mirrors when it refuses dominated candidates and refuses to let any performance gain compensate a correctness failure.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every theorem is proved from the definitions of PrnCore.SI.Basic and Lean core's rational order lemmas alone; a failure here is a build failure. No theorem was weakened: transitivity is proved with a strict and a non-strict hypothesis exactly as design.md section 83 states the dominance laws, the symmetric strict-transitivity variant is proved in addition rather than instead, and every classification theorem carries preserved correctness as an explicit hypothesis because the model never lets a performance gain compensate a failed obligation.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain as leanprover/lean4:v4.37.0); PrnCore.SI.Basic for SiPerfVector, siPerfNoWorse, siPerfStrictlyImproves, siListIncl, siListProperIncl, SiGateInputs, SiCorrect, SiProofStatus, and SiValidImprovement. The model is finite and rational exactly as Basic.lean fixes it: performance components are rationals with every component lower-is-better, capability domains are finite string lists, and the propositional classification is the five-kind disjunction of design.md section 79.3.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake env lean PrnCore/SI/Improvement.lean in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/SI/Improvement.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none.
-/

import PrnCore.SI.Basic

/- Section 1: rational strictness-transport helpers. -/

-- CEP:WHAT: Strictness transport: a strictly below b and b at most c gives a strictly below c.
-- CEP:WHY: The strict-improvement transitivity and asymmetry proofs chain a strict and a non-strict rational order; Lean core's Rat lemmas carry only the non-strict transitivity, so the strict variant is derived once here, following the pattern of PrnCore.SBI.AbcPosterior.lean.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat.lt_iff_le_and_not_ge, Rat.le_trans, and Rat.le_of_lt of Lean core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Improvement.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siImpRatLtOfLtOfLe {a b c : Rat} (h1 : a < b) (h2 : b ≤ c) : a < c := by
  have hale : a ≤ c := Rat.le_trans (Rat.le_of_lt h1) h2
  refine (Rat.lt_iff_le_and_not_ge (a := a) (b := c)).mpr ⟨hale, ?_⟩
  intro hcge
  have hba : b ≤ a := Rat.le_trans h2 hcge
  have hnge : ¬ b ≤ a := (Rat.lt_iff_le_and_not_ge (a := a) (b := b)).mp h1 |>.2
  exact hnge hba

-- CEP:WHAT: Strictness transport: a at most b and b strictly below c gives a strictly below c.
-- CEP:WHY: The other strict-transitivity direction mixes a non-strict component bound with a strict separation; the performance-vector proofs select it when the non-strict hypothesis arrives first.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat.lt_iff_le_and_not_ge, Rat.le_trans, and Rat.le_of_lt of Lean core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Improvement.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siImpRatLtOfLeOfLt {a b c : Rat} (h1 : a ≤ b) (h2 : b < c) : a < c := by
  have hale : a ≤ c := Rat.le_trans h1 (Rat.le_of_lt h2)
  refine (Rat.lt_iff_le_and_not_ge (a := a) (b := c)).mpr ⟨hale, ?_⟩
  intro hcge
  have hcb : c ≤ b := Rat.le_trans hcge h1
  have hnge : ¬ c ≤ b := (Rat.lt_iff_le_and_not_ge (a := b) (b := c)).mp h2 |>.2
  exact hnge hcb

/- Section 2: Pareto dominance on the performance vector (design.md section 83). -/

-- CEP:WHAT: Weak dominance is reflexive: every performance vector is no worse than itself in all five components.
-- CEP:WHY: Design.md section 83 lists the Pareto dominance properties of the rational performance vector; reflexivity of weak dominance is the preorder half and is reused by the strict-transitivity proofs through the composed no-worse component.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat.le_refl of Lean core on each of the five components.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Improvement.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siImpNoWorseRefl : ∀ q : SiPerfVector, siPerfNoWorse q q := by
  intro q
  exact ⟨Rat.le_refl, Rat.le_refl, Rat.le_refl, Rat.le_refl, Rat.le_refl⟩

-- CEP:WHAT: Weak dominance is transitive: no-worse a to b and no-worse b to c give no-worse a to c.
-- CEP:WHY: Design.md section 83 requires transitivity of the dominance order over the rational performance vector; this is the non-strict half and the strict half below composes it.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat.le_trans of Lean core on each of the five components.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Improvement.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siImpNoWorseTrans : ∀ a b c : SiPerfVector,
    siPerfNoWorse a b → siPerfNoWorse b c → siPerfNoWorse a c := by
  intro a b c h1 h2
  obtain ⟨ht1, hm1, hw1, he1, hs1⟩ := h1
  obtain ⟨ht2, hm2, hw2, he2, hs2⟩ := h2
  exact ⟨Rat.le_trans ht2 ht1, Rat.le_trans hm2 hm1, Rat.le_trans hw2 hw1,
    Rat.le_trans he2 he1, Rat.le_trans hs2 hs1⟩

-- CEP:WHAT: Strict Pareto improvement is irreflexive: no vector strictly improves itself.
-- CEP:WHY: Design.md section 83 requires strict dominance on the rational performance vector to be irreflexive; a candidate cannot be its own strict improvement, and this law is the basis of the asymmetry proof below.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat.lt_irrefl of Lean core; the strict disjunction of siPerfStrictlyImproves is handled per component.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Improvement.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siImpStrictIrrefl : ∀ q : SiPerfVector, ¬ siPerfStrictlyImproves q q := by
  intro q h
  obtain ⟨_, hstr⟩ := h
  rcases hstr with h1 | h1 | h1 | h1 | h1
  · exact Rat.lt_irrefl h1
  · exact Rat.lt_irrefl h1
  · exact Rat.lt_irrefl h1
  · exact Rat.lt_irrefl h1
  · exact Rat.lt_irrefl h1

-- CEP:WHAT: Strict Pareto improvement is transitive on the right: strictly improves a to b and no-worse b to c give strictly improves a to c.
-- CEP:WHY: Design.md section 83 requires transitivity of strict dominance; the strict component of a to b survives the non-strict step b to c because a strict field inequality is preserved under composition with a field bound.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: siImpNoWorseTrans and siImpRatLtOfLeOfLt of this module.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Improvement.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siImpStrictTrans : ∀ a b c : SiPerfVector,
    siPerfStrictlyImproves a b → siPerfNoWorse b c → siPerfStrictlyImproves a c := by
  intro a b c h1 h2
  obtain ⟨hnw1, hstr1⟩ := h1
  obtain ⟨ht2, hm2, hw2, he2, hs2⟩ := h2
  refine ⟨siImpNoWorseTrans a b c hnw1 ⟨ht2, hm2, hw2, he2, hs2⟩, ?_⟩
  rcases hstr1 with h | h | h | h | h
  · exact Or.inl (siImpRatLtOfLeOfLt ht2 h)
  · exact Or.inr (Or.inl (siImpRatLtOfLeOfLt hm2 h))
  · exact Or.inr (Or.inr (Or.inl (siImpRatLtOfLeOfLt hw2 h)))
  · exact Or.inr (Or.inr (Or.inr (Or.inl (siImpRatLtOfLeOfLt he2 h))))
  · exact Or.inr (Or.inr (Or.inr (Or.inr (siImpRatLtOfLeOfLt hs2 h))))

-- CEP:WHAT: Strict Pareto improvement is transitive on the left: no-worse a to b and strictly improves b to c give strictly improves a to c.
-- CEP:WHY: The mirror direction of siImpStrictTrans for the design.md section 83 dominance law; both hypothesis orders occur when chaining a candidate lineage, and the symmetric variant removes any ambiguity about which side the strict step sits on.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: siImpNoWorseTrans and siImpRatLtOfLtOfLe of this module.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Improvement.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siImpStrictTransLeft : ∀ a b c : SiPerfVector,
    siPerfNoWorse a b → siPerfStrictlyImproves b c → siPerfStrictlyImproves a c := by
  intro a b c h1 h2
  obtain ⟨ht1, hm1, hw1, he1, hs1⟩ := h1
  obtain ⟨hnw2, hstr2⟩ := h2
  refine ⟨siImpNoWorseTrans a b c ⟨ht1, hm1, hw1, he1, hs1⟩ hnw2, ?_⟩
  rcases hstr2 with h | h | h | h | h
  · exact Or.inl (siImpRatLtOfLtOfLe h ht1)
  · exact Or.inr (Or.inl (siImpRatLtOfLtOfLe h hm1))
  · exact Or.inr (Or.inr (Or.inl (siImpRatLtOfLtOfLe h hw1)))
  · exact Or.inr (Or.inr (Or.inr (Or.inl (siImpRatLtOfLtOfLe h he1))))
  · exact Or.inr (Or.inr (Or.inr (Or.inr (siImpRatLtOfLtOfLe h hs1))))

-- CEP:WHAT: Strict Pareto improvement is asymmetric: strictly improves a to b and strictly improves b to a are jointly impossible.
-- CEP:WHY: Design.md section 80.3 rejects a dominated candidate regardless of any weighted score; two candidates cannot each strictly Pareto-dominate the other, so the dominance relation can never certify both directions of a swap, and this is the dominance-rejection property the acceptance controller mirrors.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: siImpRatLtOfLtOfLe of this module and Rat.lt_irrefl of Lean core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Improvement.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siImpStrictAsym : ∀ a b : SiPerfVector,
    siPerfStrictlyImproves a b → ¬ siPerfStrictlyImproves b a := by
  intro a b h1 h2
  obtain ⟨hnw1, hstr1⟩ := h1
  obtain ⟨hnw2, _⟩ := h2
  obtain ⟨ht2, hm2, hw2, he2, hs2⟩ := hnw2
  rcases hstr1 with h | h | h | h | h
  · exact Rat.lt_irrefl (siImpRatLtOfLtOfLe h ht2)
  · exact Rat.lt_irrefl (siImpRatLtOfLtOfLe h hm2)
  · exact Rat.lt_irrefl (siImpRatLtOfLtOfLe h hw2)
  · exact Rat.lt_irrefl (siImpRatLtOfLtOfLe h he2)
  · exact Rat.lt_irrefl (siImpRatLtOfLtOfLe h hs2)

/- Section 3: finite domain inclusion (design.md section 79.3 capability domains). -/

-- CEP:WHAT: Finite list inclusion is reflexive.
-- CEP:WHY: The verified capability domain of design.md section 79.3 includes itself; this closes the base case of the inclusion lattice that the proper-inclusion theory builds on.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Improvement.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siImpInclRefl : ∀ l : List String, siListIncl l l := by
  intro l x hx
  exact hx

-- CEP:WHAT: Finite list inclusion is transitive.
-- CEP:WHY: Capability domains grow across accepted generations of design.md section 79.3; chained inclusions compose so a domain included in an intermediate domain is included in the final one.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Improvement.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siImpInclTrans : ∀ a b c : List String,
    siListIncl a b → siListIncl b c → siListIncl a c := by
  intro a b c h1 h2 x hx
  exact h2 x (h1 x hx)

-- CEP:WHAT: Proper inclusion is irreflexive: no list properly includes itself.
-- CEP:WHY: A proper capability expansion of design.md section 79.3 demands a new element outside the old domain; a domain cannot properly expand into itself, so the kind-A improvement witness is never vacuous.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: siListProperIncl's second conjunct supplies the outside element directly.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Improvement.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siImpProperInclNotRefl : ∀ l : List String, ¬ siListProperIncl l l := by
  intro l h
  obtain ⟨_, ⟨x, hx, hxn⟩⟩ := h
  exact hxn hx

-- CEP:WHAT: Proper inclusion is transitive through inclusion: proper inclusion a to b and inclusion b to c give proper inclusion a to c.
-- CEP:WHY: Design.md section 79.3 chains capability expansion across generations while the mandatory preservation condition keeps the intermediate step inside the final domain; the expansion witness of a to b survives into c.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: siImpInclTrans of this module.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Improvement.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siImpProperInclTrans : ∀ a b c : List String,
    siListProperIncl a b → siListIncl b c → siListProperIncl a c := by
  intro a b c h1 h2
  obtain ⟨hincl, hex⟩ := h1
  obtain ⟨x, hxb, hxa⟩ := hex
  exact ⟨siImpInclTrans a b c hincl h2, ⟨x, h2 x hxb, hxa⟩⟩

/- Section 4: the valid-improvement classification (design.md section 83). -/

-- CEP:WHAT: Capability expansion with preserved correctness is a valid capability improvement: proper inclusion of the base domain in the new domain and correctness of the obligations give SiValidImprovement.
-- CEP:WHY: Design.md section 83 states that capability expansion with preserved correctness is a valid capability improvement; this is kind A of the section 79.3 table and the primary objective of the self-improvement subsystem.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Correctness is carried as an explicit hypothesis; no performance measurement can supply it, per the no-compensation rule of design.md section 80.3.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Improvement.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siImpCapabilityValid : ∀ g : SiGateInputs, SiCorrect g.obligations →
    siListProperIncl g.domainBase g.domainNew → SiValidImprovement g := by
  intro g hcorr hproper
  exact ⟨hcorr, Or.inl hproper⟩

-- CEP:WHAT: Strict Pareto improvement with preserved correctness is a valid computational improvement.
-- CEP:WHY: Design.md section 83 states that strict Pareto improvement with preserved correctness is a valid computational improvement; this is kind B of the section 79.3 table and the multi-objective performance objective the acceptance controller evaluates without any weighted score.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Correctness is carried as an explicit hypothesis; the strict improvement enters through the kind-B disjunct of SiValidImprovement.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Improvement.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siImpComputationalValid : ∀ g : SiGateInputs, SiCorrect g.obligations →
    siPerfStrictlyImproves g.perfBase g.perfNew → SiValidImprovement g := by
  intro g hcorr hstrict
  exact ⟨hcorr, Or.inr (Or.inl hstrict)⟩

-- CEP:WHAT: Numerical error improvement with preserved correctness is a valid numerical improvement.
-- CEP:WHY: Design.md section 79.3 kind C lists improved precision, stability, or certified approximation guarantees as valid improvement; the error component of the performance vector carries it, and a strictly smaller new error enters the classification even when no other component improves.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Correctness is carried as an explicit hypothesis; only the err component of the performance vectors is consulted.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Improvement.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siImpNumericalValid : ∀ g : SiGateInputs, SiCorrect g.obligations →
    g.perfNew.err < g.perfBase.err → SiValidImprovement g := by
  intro g hcorr herr
  exact ⟨hcorr, Or.inr (Or.inr (Or.inl herr))⟩

-- CEP:WHAT: An obligation list containing an invalid status does not satisfy correctness, so a candidate with a disproven obligation is not a valid improvement.
-- CEP:WHY: Design.md section 80.3 forbids any score from compensating a failed correctness check; the invalid status is the strongest failure (a disproven obligation), and this theorem bars the whole SiValidImprovement classification on it, since the classification demands correctness as its first conjunct.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: siStatusSatisfies evaluates the invalid status to false; the obligations list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Improvement.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siImpInvalidObligationNotValid : ∀ g : SiGateInputs,
    (∃ o ∈ g.obligations, o.status = SiProofStatus.invalid) → ¬ SiValidImprovement g := by
  intro g hex hvalid
  obtain ⟨hcorr, _⟩ := hvalid
  obtain ⟨o, ho, hstat⟩ := hex
  have hsat := hcorr o ho
  rw [hstat] at hsat
  simp only [siStatusSatisfies] at hsat
  exact Bool.noConfusion hsat

-- CEP:WHAT: A dominated candidate is not a strict Pareto improvement: not no-worse from the baseline bars strictly improves from the baseline.
-- CEP:WHY: Design.md section 80.3 rejects a candidate dominated in some performance component as an improvement regardless of any weighted score; strict Pareto improvement contains the no-worse conjunction, so failing the weak dominance kills the strict claim directly from the definition.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The first conjunct of siPerfStrictlyImproves is siPerfNoWorse.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Improvement.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siImpDominatedNotComputational : ∀ g : SiGateInputs,
    ¬ siPerfNoWorse g.perfBase g.perfNew → ¬ siPerfStrictlyImproves g.perfBase g.perfNew := by
  intro g hnw hstrict
  obtain ⟨hnw', _⟩ := hstrict
  exact hnw hnw'
