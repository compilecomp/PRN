/- CEP:FILE: formal/PrnCore/SI/Obligation.lean
CEP:WHAT: The obligation-status theorems of design.md Part XX (PRN-SI-001): the decidable-to-propositional bridge between siCorrectB and SiCorrect; the three rejection theorems (an obligation list containing an invalid, an unproven, or an empirically validated status does not satisfy correctness); the two sufficiency theorems (every status proven or conditional establishes correctness, and every status proven establishes correctness); and the two monotone-strengthening theorems (strengthening the statuses of a correct list preserves correctness, and strengthening the statuses of a list with no invalid obligation establishes correctness).
CEP:WHY: design.md section 83 requires the Lean formalization to prove over the finite obligation model that an obligation list containing an unproven or invalid status does not satisfy correctness, and that correctness is preserved under monotone strengthening of proven obligations; the sibling module SI/Acceptance.lean consumes these theorems for the Cm decomposition and the no-compensation theorem, and the Python acceptance controller (prn_core/si/acceptance.py) mirrors them as the per-check evidence for mathematical correctness.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every rejection theorem carries its witness explicitly (the failing obligation and its status), every sufficiency theorem quantifies over the whole finite list, and the strengthening theorems case-split over all five statuses of the vocabulary, so a proof that silently skipped a status would fail its case split. No target was dropped or weakened.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); PrnCore.SI.Basic supplies SiProofStatus, SiObligation, SiCorrect, siCorrectB, siStatusSatisfies, and siStrengthenStatus. Obligation lists are finite exactly as Basic.lean models them; no statement here adds an assumption beyond those definitions.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake env lean PrnCore/SI/Obligation.lean in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/SI/Obligation.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none; no native decision procedures are declared or used in this file.
-/

import PrnCore.SI.Basic

/- Section 1: status-satisfaction computation helpers. -/

-- CEP:WHAT: The proven status satisfies the correctness predicate; the computation is a definitional reflexive step.
-- CEP:WHY: The sufficiency and strengthening theorems close their goals by reducing siStatusSatisfies on a concrete status; these five lemmas pin each reduction once so every later proof rewrites with a named kernel-checked fact.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: siStatusSatisfies of PrnCore.SI.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Obligation.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siOblHelperSatProven : siStatusSatisfies SiProofStatus.proven = true := rfl

-- CEP:WHAT: The conditional status satisfies the correctness predicate.
-- CEP:WHY: The sufficiency theorem's second disjunct reduces to this fact.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: siStatusSatisfies of PrnCore.SI.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Obligation.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siOblHelperSatConditional : siStatusSatisfies SiProofStatus.conditional = true := rfl

-- CEP:WHAT: The empirically validated status does not satisfy the correctness predicate.
-- CEP:WHY: The empirical rejection theorem reduces a witness's satisfied-status equation to false = true through this fact.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: siStatusSatisfies of PrnCore.SI.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Obligation.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siOblHelperSatEmpirical : siStatusSatisfies SiProofStatus.empirical = false := rfl

-- CEP:WHAT: The unproven status does not satisfy the correctness predicate.
-- CEP:WHY: The unproven rejection theorem reduces a witness's satisfied-status equation to false = true through this fact.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: siStatusSatisfies of PrnCore.SI.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Obligation.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siOblHelperSatUnproven : siStatusSatisfies SiProofStatus.unproven = false := rfl

-- CEP:WHAT: The invalid (disproven) status does not satisfy the correctness predicate.
-- CEP:WHY: The invalid rejection theorem and the invalid branch of the strengthening helper reduce a satisfied-status equation to false = true through this fact.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: siStatusSatisfies of PrnCore.SI.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Obligation.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siOblHelperSatInvalid : siStatusSatisfies SiProofStatus.invalid = false := rfl

-- CEP:WHAT: Boolean falsehood never equals truth: the equation false = true has no proof.
-- CEP:WHY: The rejection theorems reduce an obligation's satisfied-status equation to false = true and must discharge that contradiction kernel-checkably; Bool.noConfusion of Lean core provides the elimination.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Bool.noConfusion of Lean core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Obligation.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siOblHelperFalseNeTrue : ¬ (false = true) := fun h => Bool.noConfusion h

/- Section 2: the decidable-to-propositional bridge. -/

-- CEP:WHAT: The decidable correctness test and the propositional correctness predicate coincide: the Boolean gate evaluates to true exactly when every obligation's status is proven or conditional.
-- CEP:WHY: The acceptance controller evaluates Cm as the Boolean siCorrectB while the Lean decomposition of acceptance reasons about SiCorrect; this bridge is the single point where the two forms are equated, so the sibling module SI/Acceptance.lean never repeats the argument.
-- CEP:STATUS: complete
-- CEP:FAILURE: A mismatch between the decidable and propositional forms would surface as a failed proof here, never as a silent divergence between the gate and the predicate.
-- CEP:ASSUMES: siCorrectB and SiCorrect of PrnCore.SI.Basic; List.all_eq_true of Lean core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Obligation.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siOblCorrectBIff : ∀ (obs : List SiObligation), siCorrectB obs = true ↔ SiCorrect obs := by
  intro obs
  unfold siCorrectB SiCorrect
  exact List.all_eq_true

/- Section 3: rejection — one bad status anywhere breaks correctness. -/

-- CEP:WHAT: An obligation list containing an invalid (disproven) obligation does not satisfy correctness.
-- CEP:WHY: design.md section 83 requires that a list containing an invalid status fails the correctness predicate; this is the strongest rejection case of the Cm check and the no-compensation theorem of SI/Acceptance.lean uses it to show that no weighted score rescues a disproven obligation.
-- CEP:STATUS: complete
-- CEP:FAILURE: The proof exhibits the failing obligation and its status; a candidate that hides a disproven obligation behind a passing aggregate is rejected by this theorem.
-- CEP:ASSUMES: SiCorrect and siStatusSatisfies of PrnCore.SI.Basic; siOblHelperSatInvalid and siOblHelperFalseNeTrue.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Obligation.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siOblInvalidNotCorrect : ∀ (obs : List SiObligation),
    (∃ o ∈ obs, o.status = SiProofStatus.invalid) → ¬ SiCorrect obs := by
  intro obs h hcorr
  obtain ⟨o, hom, hst⟩ := h
  have hsat : siStatusSatisfies o.status = true := hcorr o hom
  rw [hst, siOblHelperSatInvalid] at hsat
  exact siOblHelperFalseNeTrue hsat

-- CEP:WHAT: An obligation list containing an unproven obligation does not satisfy correctness.
-- CEP:WHY: design.md section 83 requires that a list containing an unproven status fails the correctness predicate; a candidate whose Lean artifact still carries unresolved proof obligations cannot pass Cm, which is the formal counterpart of the repository rule that a proof with unproven obligations is not a proof.
-- CEP:STATUS: complete
-- CEP:FAILURE: The proof exhibits the failing obligation and its status; an improvement candidate that leaves proof work open is rejected by this theorem regardless of its performance vector.
-- CEP:ASSUMES: SiCorrect and siStatusSatisfies of PrnCore.SI.Basic; siOblHelperSatUnproven and siOblHelperFalseNeTrue.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Obligation.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siOblUnprovenNotCorrect : ∀ (obs : List SiObligation),
    (∃ o ∈ obs, o.status = SiProofStatus.unproven) → ¬ SiCorrect obs := by
  intro obs h hcorr
  obtain ⟨o, hom, hst⟩ := h
  have hsat : siStatusSatisfies o.status = true := hcorr o hom
  rw [hst, siOblHelperSatUnproven] at hsat
  exact siOblHelperFalseNeTrue hsat

-- CEP:WHAT: An obligation list containing an empirically validated (but not universally proven) obligation does not satisfy correctness.
-- CEP:WHY: design.md section 83 requires the vocabulary's middle case to fail the correctness predicate: empirical support without a universal proof never establishes an obligation, so a candidate whose only evidence is a passing test battery is rejected by Cm.
-- CEP:STATUS: complete
-- CEP:FAILURE: The proof exhibits the failing obligation and its status; empirical validation cannot be laundered into mathematical correctness through this theorem.
-- CEP:ASSUMES: SiCorrect and siStatusSatisfies of PrnCore.SI.Basic; siOblHelperSatEmpirical and siOblHelperFalseNeTrue.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Obligation.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siOblEmpiricalNotCorrect : ∀ (obs : List SiObligation),
    (∃ o ∈ obs, o.status = SiProofStatus.empirical) → ¬ SiCorrect obs := by
  intro obs h hcorr
  obtain ⟨o, hom, hst⟩ := h
  have hsat : siStatusSatisfies o.status = true := hcorr o hom
  rw [hst, siOblHelperSatEmpirical] at hsat
  exact siOblHelperFalseNeTrue hsat

/- Section 4: sufficiency — all-good statuses establish correctness. -/

-- CEP:WHAT: If every obligation in the list is proven or conditional, the list satisfies correctness.
-- CEP:WHY: design.md section 83 states the positive side of the correctness predicate: exactly the proven and conditional statuses establish an obligation; this is the completeness half matching the three rejection theorems.
-- CEP:STATUS: complete
-- CEP:FAILURE: A status outside the two accepted ones is not covered by the hypothesis and is excluded by the rejection theorems, so no silent acceptance of a bad status is possible.
-- CEP:ASSUMES: SiCorrect and siStatusSatisfies of PrnCore.SI.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Obligation.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siOblAllProvenOrConditionalCorrect : ∀ (obs : List SiObligation),
    (∀ o ∈ obs, o.status = SiProofStatus.proven ∨ o.status = SiProofStatus.conditional) →
    SiCorrect obs := by
  intro obs h o ho
  rcases h o ho with hst | hst
  · rw [hst]
    exact rfl
  · rw [hst]
    exact rfl

-- CEP:WHAT: If every obligation in the list is proven, the list satisfies correctness.
-- CEP:WHY: The kind-D improvement criterion of design.md section 79.3 (full proof coverage strengthening every status to proven) reduces to this theorem inside SiValidImprovement; it is the strongest sufficiency case of the vocabulary.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: SiCorrect and siStatusSatisfies of PrnCore.SI.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Obligation.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siOblAllProvenCorrect : ∀ (obs : List SiObligation),
    (∀ o ∈ obs, o.status = SiProofStatus.proven) → SiCorrect obs := by
  intro obs h o ho
  rw [h o ho]
  exact rfl

/- Section 5: monotone strengthening of statuses. -/

-- CEP:WHAT: A satisfying status stays satisfying after strengthening: whenever a status passes the correctness predicate, its strengthened form (proven or conditional stay, everything valid strengthens to proven) also passes.
-- CEP:WHY: The monotone-strengthening theorem of design.md section 83 needs exactly this per-status step; it case-splits over all five statuses of the vocabulary so the invalid branch is discharged by the rejection contradiction rather than skipped.
-- CEP:STATUS: complete
-- CEP:FAILURE: Skipping a status in the case split would leave the goal unreduced; the invalid branch is closed from its contradictory hypothesis, so no branch is assumed.
-- CEP:ASSUMES: siStatusSatisfies and siStrengthenStatus of PrnCore.SI.Basic; siOblHelperSatInvalid and siOblHelperFalseNeTrue.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Obligation.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siOblHelperStrengthenSat : ∀ (s : SiProofStatus),
    siStatusSatisfies s = true → siStatusSatisfies (siStrengthenStatus s) = true := by
  intro s hsat
  cases s with
  | proven => exact rfl
  | conditional => exact rfl
  | empirical => exact rfl
  | unproven => exact rfl
  | invalid =>
      rw [siOblHelperSatInvalid] at hsat
      exact (siOblHelperFalseNeTrue hsat).elim

-- CEP:WHAT: Correctness is preserved under monotone strengthening: strengthening the status of every obligation in a correct list keeps the list correct.
-- CEP:WHY: design.md section 83 requires that correctness is preserved under monotone strengthening of proven obligations; a self-improvement cycle that replaces each conditional obligation by its discharged (proven) form must not be able to break the Cm check, and this theorem is that guarantee.
-- CEP:STATUS: complete
-- CEP:FAILURE: The proof tracks membership through the map explicitly, so an obligation that only appears in the strengthened list without a preimage is not covered.
-- CEP:ASSUMES: SiCorrect and siStrengthenStatus of PrnCore.SI.Basic; siOblHelperStrengthenSat; List.mem_map of Lean core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Obligation.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siOblStrengthenPreservesCorrect : ∀ (obs : List SiObligation), SiCorrect obs →
    SiCorrect (obs.map (fun o => {o with status := siStrengthenStatus o.status})) := by
  intro obs h o' ho'
  obtain ⟨o, hom, heq⟩ := List.mem_map.mp ho'
  subst heq
  exact siOblHelperStrengthenSat o.status (h o hom)

-- CEP:WHAT: Every non-invalid status strengthens to a satisfying status: unproven, proven, conditional, and empirical all strengthen to proven, which satisfies the correctness predicate.
-- CEP:WHY: The strengthening-fixes theorem of design.md section 83 needs this per-status step; it case-splits over the four non-invalid statuses of the vocabulary and computes the strengthened result in each.
-- CEP:STATUS: complete
-- CEP:FAILURE: The invalid status is deliberately absent from the hypothesis because strengthening cannot repair a disproven obligation; an invalid list is covered by the rejection theorem instead.
-- CEP:ASSUMES: siStatusSatisfies and siStrengthenStatus of PrnCore.SI.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Obligation.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siOblHelperStrengthenSatNonInvalid : ∀ (s : SiProofStatus),
    (s = SiProofStatus.unproven ∨ s = SiProofStatus.proven ∨ s = SiProofStatus.conditional ∨
      s = SiProofStatus.empirical) →
    siStatusSatisfies (siStrengthenStatus s) = true := by
  intro s h
  rcases h with h1 | h2 | h3 | h4
  · rw [h1]
    exact rfl
  · rw [h2]
    exact rfl
  · rw [h3]
    exact rfl
  · rw [h4]
    exact rfl

-- CEP:WHAT: Strengthening fixes open obligations: if every obligation in the list is unproven, proven, conditional, or empirical (no invalid obligation anywhere), then strengthening every status makes the list correct.
-- CEP:WHY: design.md section 83 and the kind-D improvement criterion require that a candidate that discharges every open obligation of a list without disproven obligations ends up correct; this is the self-improvement cycle's proof-coverage guarantee at the level of the obligation vocabulary.
-- CEP:STATUS: complete
-- CEP:FAILURE: A list containing a hidden invalid obligation violates the hypothesis and is rejected by siOblInvalidNotCorrect, so a disproven obligation cannot be strengthened into correctness.
-- CEP:ASSUMES: SiCorrect and siStrengthenStatus of PrnCore.SI.Basic; siOblHelperStrengthenSatNonInvalid; List.mem_map of Lean core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean PrnCore/SI/Obligation.lean in CI.
-- CEP:SECURITY: no untrusted input.
theorem siOblStrengthenFixesUnproven : ∀ (obs : List SiObligation),
    (∀ o ∈ obs, o.status = SiProofStatus.unproven ∨ o.status = SiProofStatus.proven ∨
      o.status = SiProofStatus.conditional ∨ o.status = SiProofStatus.empirical) →
    SiCorrect (obs.map (fun o => {o with status := siStrengthenStatus o.status})) := by
  intro obs h o' ho'
  obtain ⟨o, hom, heq⟩ := List.mem_map.mp ho'
  subst heq
  exact siOblHelperStrengthenSatNonInvalid o.status (h o hom)
