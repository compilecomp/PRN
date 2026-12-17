/- CEP:FILE: formal/PrnCore/SI/TrustedBase.lean
CEP:WHAT: The trust-boundary theorems of design.md Part XX (PRN-SI-001): acceptance is determined by the gate inputs alone (the definitional bridge siTbAcceptBFromGates), provenance irrelevance of acceptance (siTbProvenanceIrrelevance), a concrete two-agent provenance witness with distinct provenance strings, equal gates, and equal acceptance over a passing improvement gate (siTbProvenanceWitness and the accepted-witness companion), agent-function irrelevance for arbitrary proposal functions (siTbProposalDetermined), trace-refinement transitivity and the Ci gate-composition theorem that bridges the Prop-level inclusion to the Bool gate (siTbTraceInclTrans, siTbInclBiff, siTbCiCompose), the rational two-stage numerical-contract composition (siTbErrCompose) and the Cn gate theorem built on it (siTbCnCompose).
CEP:WHY: design.md section 81.3 requires that the acceptance decision be a function of the artifact and its evaluation only, never of the provenance or of the model that produced the artifact, and section 83 lists the Lean theorem targets of the trust boundary; this module discharges them so the acceptance controller of section 80 can be audited, at the level of the finite rational model, to ignore who produced a candidate, to compose refinement obligations transitively, and to compose numerical error budgets additively.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every theorem is proved outright; a failure of any gate-independence claim would surface as a compile failure of this file. No theorem silently weakens a Part XX requirement: the witness is a fully passing gate (all six checks true), not a trivially rejected pair.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); PrnCore.SI.Basic for the shared finite rational model (SiCandidateArtifact, SiGateInputs, the Bool gates siAcceptB/siAcceptGateB/siCiB/siCnB, the inclusion predicates siListIncl/siListInclB); PrnCore.Robustness.Sensitivity for the rational triangle inequality ratAbsAddLe and the sign-transport helper ratNegNonnegOfNonpos. The witness theorems close finite concrete data by kernel evaluation (decide on String and Bool literals) only.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake env lean PrnCore/SI/TrustedBase.lean in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics over the finite rational model.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/SI/TrustedBase.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none.
-/

import PrnCore.SI.Basic
import PrnCore.Robustness.Sensitivity

/- Section 1: the trust boundary between provenance and acceptance. -/

-- CEP:WHAT: Acceptance of a candidate artifact is literally the gate evaluation on its gate inputs: siAcceptB c = siAcceptGateB c.gates.
-- CEP:WHY: design.md section 81.3 makes acceptance a function of the gate inputs only; this is the definitional bridge that every later independence theorem in this module reduces to, and it is the single place where the record projection enters the decision.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; the equality holds by the definition of siAcceptB in PrnCore.SI.Basic.
-- CEP:ASSUMES: PrnCore.SI.Basic definitions unchanged.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: kernel defeq check (rfl); lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem siTbAcceptBFromGates (c : SiCandidateArtifact) :
    siAcceptB c = siAcceptGateB c.gates :=
  rfl

-- CEP:WHAT: Provenance irrelevance: two candidate artifacts with equal gate inputs have equal acceptance, whatever their provenance strings.
-- CEP:WHY: design.md section 81.3 requires the acceptance decision to be a function of the artifact's gate inputs and its evaluation only, never of the provenance that produced it; this is that statement for the finite rational model, and it is the trust boundary between the untrusted agent side and the authoritative acceptance controller.
-- CEP:STATUS: complete
-- CEP:FAILURE: A counterexample would need siAcceptB to read c.provenance, which the record layout of SiCandidateArtifact forbids by construction; the proof is congruence on the gates projection.
-- CEP:ASSUMES: PrnCore.SI.Basic definitions unchanged.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input; the theorem is the audited guarantee that no provenance string can influence a Bool decision.
theorem siTbProvenanceIrrelevance (c1 c2 : SiCandidateArtifact) (h : c1.gates = c2.gates) :
    siAcceptB c1 = siAcceptB c2 :=
  congrArg siAcceptGateB h

/- Section 1.1: the concrete two-agent provenance witness. -/

-- CEP:WHAT: The concrete gate inputs of the provenance witness: one proven obligation, a clean Lean gate (no unresolved obligations and no disclosed assumptions beyond a zero allowance), empty implementation and allowed trace lists, an observed error of zero against a bound of one, a single passing test result, identical performance vectors, and a capability expansion from the empty base domain to ["newcap"], so the improvement gate passes by capability expansion.
-- CEP:WHY: design.md section 81.3 is not merely a vacuous equality between rejected candidates; the witness demonstrates provenance independence on a fully passing gate (all six checks true), which is the adversarially interesting case: an accepted artifact from one agent is interchangeable with an artifact from another agent carrying the same evidence.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; the data is finite and every gate evaluates on it.
-- CEP:ASSUMES: PrnCore.SI.Basic definitions unchanged; the numerical literals 0 and 1 are rational.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: siTbProvenanceWitnessAccepted evaluates every gate on this data by kernel reduction; lake build in CI.
-- CEP:SECURITY: no untrusted input.
def siTbWitnessGates : SiGateInputs where
  obligations := [{ name := "ob1", status := SiProofStatus.proven }]
  unprovenCount := 0
  axiomCount := 0
  allowedAxiomCount := 0
  traces := []
  allowedTraces := []
  errObserved := 0
  errBound := 1
  testResults := [true]
  perfBase := { time := 0, memory := 0, work := 0, err := 1, scal := 0 }
  perfNew := { time := 0, memory := 0, work := 0, err := 1, scal := 0 }
  domainBase := []
  domainNew := ["newcap"]
  inputSupportBase := []
  inputSupportNew := []

-- CEP:WHAT: The first witness artifact: the same passing gate inputs produced by agent A.
-- CEP:WHY: The provenance witness needs two concrete artifacts whose provenance strings differ while their evidence is identical.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: PrnCore.SI.Basic definitions unchanged.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def siTbWitnessA : SiCandidateArtifact where
  provenance := "agentA"
  gates := siTbWitnessGates

-- CEP:WHAT: The second witness artifact: the same passing gate inputs produced by agent B.
-- CEP:WHY: The second artifact of the provenance witness; only the provenance string differs from siTbWitnessA.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: PrnCore.SI.Basic definitions unchanged.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def siTbWitnessB : SiCandidateArtifact where
  provenance := "agentB"
  gates := siTbWitnessGates

-- CEP:WHAT: The witness gate inputs pass the full acceptance predicate: both agent A's and agent B's artifacts are accepted.
-- CEP:WHY: design.md section 81.3 demands that acceptance never consult the producing model; exhibiting two accepted artifacts with distinct provenance strings but identical evidence shows the boundary holds on the positive side (acceptance itself), not only on the rejection side, so the witness theorem that follows is not vacuous.
-- CEP:STATUS: complete
-- CEP:FAILURE: If any of the six checks were engineered to fail, this theorem would fail to kernel-reduce to true and the witness would degrade to the trivial equal-rejection case, which this file does not rely on.
-- CEP:ASSUMES: The evaluation is kernel reduction of the finite data (decide on Bool and String literals), never a native procedure.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: kernel evaluation of the concrete record; lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem siTbProvenanceWitnessAccepted :
    siAcceptB siTbWitnessA = true ∧ siAcceptB siTbWitnessB = true := by
  decide

-- CEP:WHAT: The concrete provenance witness: two artifacts with different provenance strings, equal gates, and equal acceptance.
-- CEP:WHY: design.md section 81.3 states provenance independence as a universal property; a concrete witness with distinct provenance strings and a fully passing gate makes the property falsifiable and demonstrates it on realistic data (one proven obligation, an error budget of one, a capability expansion).
-- CEP:STATUS: complete
-- CEP:FAILURE: The provenance distinction is closed by kernel evaluation of the string literals; a failure would mean the two strings compared equal.
-- CEP:ASSUMES: The witness artifacts siTbWitnessA and siTbWitnessB and the shared gate inputs siTbWitnessGates; string inequality is decided by the kernel (decide), never a native procedure.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; the companion siTbProvenanceWitnessAccepted shows the shared acceptance value is true.
-- CEP:SECURITY: no untrusted input.
theorem siTbProvenanceWitness : ∃ c1 c2 : SiCandidateArtifact,
    c1.provenance ≠ c2.provenance ∧ c1.gates = c2.gates ∧ siAcceptB c1 = siAcceptB c2 := by
  refine ⟨siTbWitnessA, siTbWitnessB, ?_, rfl, rfl⟩
  show "agentA" ≠ "agentB"
  decide

-- CEP:WHAT: Agent-function irrelevance: for arbitrary proposal functions f and g out of the agent side, if they agree on a hint h then their outputs are accepted identically; the acceptance of an agent's output depends only on the artifact.
-- CEP:WHY: design.md sections 81.3 and 83 phrase bypass-freedom for every proposal function the agent might realize, including an arbitrary or adversarial one; this theorem internalizes the universal quantification over proposal functions so no concrete agent model can smuggle provenance into the decision.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; the proof is congruence of siAcceptB on the propositional equality of the artifacts.
-- CEP:ASSUMES: Nothing about f and g; they range over all functions from hints to artifacts, adversarial ones included.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input; the theorem is exactly the statement that proposal functions cannot influence acceptance except through the artifact they produce.
theorem siTbProposalDetermined (f g : String → SiCandidateArtifact) (h : String)
    (heq : f h = g h) : siAcceptB (f h) = siAcceptB (g h) :=
  congrArg siAcceptB heq

/- Section 2: trace-refinement transitivity and the Ci gate composition. -/

-- CEP:WHAT: Trace-refinement transitivity: if every trace of t1 occurs in t2 and every trace of t2 occurs in t3, then every trace of t1 occurs in t3.
-- CEP:WHY: design.md Part XX composes refinement obligations transitively (implementation traces within specification traces, specification traces within allowed traces); the Ci gate composition theorem consumes this transitivity directly, and PRN-SI-001's refinement chains rest on it.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; inclusion is a pointwise membership statement, so transitivity is function composition.
-- CEP:ASSUMES: Finite string trace lists, as in all Parts I through XIX.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem siTbTraceInclTrans (t1 t2 t3 : List String) (h12 : siListIncl t1 t2)
    (h23 : siListIncl t2 t3) : siListIncl t1 t3 :=
  fun x hx => h23 x (h12 x hx)

-- CEP:WHAT: The inclusion bridge: the Bool form siListInclB l1 l2 equals true exactly when the Prop form siListIncl l1 l2 holds.
-- CEP:WHY: The acceptance gates of PrnCore.SI.Basic are Bool-valued while the refinement obligations of design.md section 83 are propositional; this bridge connects the two levels for the Ci gate so that a proof of inclusion at the Prop level can discharge the Bool gate.
-- CEP:STATUS: complete
-- CEP:FAILURE: The bridge uses List.all_eq_true for the all-quantifier and List.contains_iff_mem for membership, both requiring String's LawfulBEq, which Lean core provides; a failure would be a core lemma name change, surfacing at compile time.
-- CEP:ASSUMES: Lean core's List.all_eq_true and List.contains_iff_mem with the LawfulBEq String instance.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem siTbInclBiff (l1 l2 : List String) : siListInclB l1 l2 = true ↔ siListIncl l1 l2 := by
  constructor
  · intro h x hx
    have hc : l2.contains x = true := List.all_eq_true.mp h x hx
    exact List.contains_iff_mem.mp hc
  · intro h
    refine List.all_eq_true.mpr (fun x hx => ?_)
    exact List.contains_iff_mem.mpr (h x hx)

-- CEP:WHAT: Ci gate composition: if the implementation traces are within an intermediate trace set t and t is within the specification's allowed traces, the Ci gate passes.
-- CEP:WHY: design.md section 83 requires the refinement obligations to compose: implementation traces within specification traces and specification traces within allowed traces must suffice for the decidable Ci gate, which is exactly how the two-stage refinement of PRN-SI-001 reaches the acceptance predicate.
-- CEP:STATUS: complete
-- CEP:FAILURE: The Prop-to-Bool direction of the bridge is essential; without siTbInclBiff the composed inclusion could not discharge the Bool gate.
-- CEP:ASSUMES: siTbTraceInclTrans and siTbInclBiff from this module; PrnCore.SI.Basic's siCiB as the unfolding of siListInclB on the gate record.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem siTbCiCompose (g : SiGateInputs) (t : List String)
    (h1 : siListIncl g.traces t) (h2 : siListIncl t g.allowedTraces) : siCiB g = true := by
  have h : siListIncl g.traces g.allowedTraces :=
    siTbTraceInclTrans g.traces t g.allowedTraces h1 h2
  exact (siTbInclBiff g.traces g.allowedTraces).mpr h

/- Section 3: the numerical-contract composition and the Cn gate. -/

-- CEP:WHAT: Every rational is bounded by its absolute value: x ≤ Rat.abs x.
-- CEP:WHY: The Cn gate compares the observed error, not its absolute value, against the bound; transporting the composed absolute bound of siTbErrCompose to the raw observation requires this sign bridge, derived from the sign case split on Rat.le_total.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; the nonneg case is reflexivity after Rat.abs_of_nonneg and the nonpos case transports through the nonnegativity of the negation.
-- CEP:ASSUMES: Rat.le_total, Rat.abs_of_nonneg, Rat.abs_of_nonpos, and ratNegNonnegOfNonpos from PrnCore.Robustness.Sensitivity.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem siTbLeAbs (x : Rat) : x ≤ Rat.abs x := by
  rcases (show 0 ≤ x ∨ x ≤ 0 from Rat.le_total) with hx | hx
  · rw [Rat.abs_of_nonneg hx]
    exact Rat.le_refl
  · rw [Rat.abs_of_nonpos hx]
    exact Rat.le_trans hx (ratNegNonnegOfNonpos x hx)

-- CEP:WHAT: The two-stage numerical-contract composition: if the first stage error e1 is within eps1 and the second stage error e2 is within eps2, the total error e1 + e2 is within eps1 + eps2.
-- CEP:WHY: design.md Part XX composes numerical contracts additively across refinement stages, and PRN-SI-001 kind C (numerical improvement) candidates must certify the composed budget; the proof chains the rational triangle inequality ratAbsAddLe with the two monotone additions of the per-stage bounds.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; Rat has no two-argument add_le_add in Lean core, so the bound is transported in two single-sided steps through Rat.add_le_add_right and Rat.add_le_add_left.
-- CEP:ASSUMES: ratAbsAddLe from PrnCore.Robustness.Sensitivity (the rational triangle inequality) and Rat's order lemmas from Lean core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem siTbErrCompose (e1 e2 eps1 eps2 : Rat) (h1 : Rat.abs e1 ≤ eps1)
    (h2 : Rat.abs e2 ≤ eps2) : Rat.abs (e1 + e2) ≤ eps1 + eps2 :=
  Rat.le_trans (ratAbsAddLe e1 e2)
    (Rat.le_trans
      ((Rat.add_le_add_right (a := Rat.abs e1) (b := eps1) (c := Rat.abs e2)).mpr h1)
      ((Rat.add_le_add_left (a := Rat.abs e2) (b := eps2) (c := eps1)).mpr h2))

-- CEP:WHAT: The Cn gate with composed bounds: if the gate's observed error is the two-stage sum e1 + e2, each stage error is within its budget, and the gate's bound is the composed budget eps1 + eps2, then the Cn gate passes.
-- CEP:WHY: design.md Part XX requires the composed numerical contract to reach the acceptance predicate: a candidate whose two-stage error budget is certified stage by stage must clear the decidable Cn gate, and this theorem is that bridge for the finite rational model.
-- CEP:STATUS: complete
-- CEP:FAILURE: The observation is compared raw (not its absolute value), so the sign transport siTbLeAbs is required; omitting it would leave the goal e1 + e2 ≤ eps1 + eps2 unprovable from the absolute bounds.
-- CEP:ASSUMES: siTbLeAbs and siTbErrCompose from this module; siCnB as decide of the recorded observation against the recorded bound.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem siTbCnCompose (g : SiGateInputs) (e1 e2 eps1 eps2 : Rat)
    (hobs : g.errObserved = e1 + e2) (h1 : Rat.abs e1 ≤ eps1) (h2 : Rat.abs e2 ≤ eps2)
    (hbound : g.errBound = eps1 + eps2) : siCnB g = true := by
  have hsum : e1 + e2 ≤ eps1 + eps2 :=
    Rat.le_trans (siTbLeAbs (e1 + e2)) (siTbErrCompose e1 e2 eps1 eps2 h1 h2)
  show decide (g.errObserved ≤ g.errBound) = true
  rw [hobs, hbound]
  exact decide_eq_true hsum
