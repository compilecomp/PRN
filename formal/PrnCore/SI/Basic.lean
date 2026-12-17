/- CEP:FILE: formal/PrnCore/SI/Basic.lean
CEP:WHAT: The shared definitions of design.md Part XX (PRN-SI-001): the proof-status vocabulary (proven, conditional, empirically validated, unproven, invalid) and the correctness predicate over finite obligation lists; the rational performance vector with weak dominance and strict improvement; finite list inclusion and proper inclusion for verified capability domains and supported input domains; the gate-input record (obligations, Lean gate counts, trace lists, error contract, test results, performance vectors, capability domains, input-support domains) and the candidate artifact as gate inputs plus provenance; the six acceptance checks Cm, Cl, Ci, Cn, Ce, and I as decidable gate functions together with their propositional mirror SiAccept; and the improvement-gate disjunction over capability expansion, strict performance improvement, and numerical error improvement.
CEP:WHY: design.md section 83 requires the Lean formalization to cover the proof-status vocabulary and correctness predicate, the acceptance decomposition, the no-compensation theorem, rejection preservation, bypass-freedom, capability-domain monotonicity, Pareto dominance properties, and the valid-improvement classification; those theorems live in the five sibling modules (SI/Obligation, SI/Acceptance, SI/Improvement, SI/Generation, SI/TrustedBase) and all of them import this module so the shared definitions are fixed exactly once.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: This module contains definitions only; every theorem about them lives in the sibling SI modules and a failure there is a build failure. No definition silently weakens a Part I through XIX definition; all names carry the si/Si prefix and cannot collide.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); this module consumes nothing from PrnCore.Basic and imports nothing from the probability or mathematics modules. The model is finite and rational exactly as Parts I through XVIII model their domains: obligations are finite lists, performance components are rationals, capability domains are finite string lists, and the artifact's provenance string is never read by any gate function.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build PrnCore in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/SI/Basic.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none; native_decide is banned in this file and not used.
-/

/- Section 1: the proof-status vocabulary of PRN-SI-001 section 5.2. -/

-- CEP:WHAT: The five proof statuses of the PRN-SI-001 status table: kernel-checked proof, proof under recorded assumptions, empirical support without a universal proof, no accepted proof, and a disproven or violated obligation.
-- CEP:WHY: design.md section 83 requires the Lean formalization to carry the proof-status vocabulary of PRN-SI-001 section 5.2 as the foundation of the correctness predicate.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; an inductive type.
-- CEP:ASSUMES: Lean 4 core only; the five constructors are exactly the five PRN-SI-001 statuses.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build PrnCore in CI.
-- CEP:SECURITY: no untrusted input.
inductive SiProofStatus where
  | proven : SiProofStatus
  | conditional : SiProofStatus
  | empirical : SiProofStatus
  | unproven : SiProofStatus
  | invalid : SiProofStatus

-- CEP:WHAT: A status satisfies the correctness predicate exactly when it is proven or conditional; empirical support, missing proofs, and disproven obligations do not establish an obligation.
-- CEP:WHY: design.md section 83 defines the correctness predicate over exactly this satisfaction decision, and PRN-SI-001 section 5.2 forbids treating empirical-only support as a proof.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; total by the five constructors.
-- CEP:ASSUMES: the five constructors of SiProofStatus.
-- CEP:COST: constant per status.
-- CEP:EVIDENCE: the SiCorrect theorems of SI/Obligation.lean.
-- CEP:SECURITY: no untrusted input.
def siStatusSatisfies : SiProofStatus → Bool
  | SiProofStatus.proven => true
  | SiProofStatus.conditional => true
  | SiProofStatus.empirical => false
  | SiProofStatus.unproven => false
  | SiProofStatus.invalid => false

-- CEP:WHAT: An obligation is a named proof status.
-- CEP:WHY: design.md section 79.3 defines correctness over obligations, so the finite model carries the name-status pair as the atomic record.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a structure.
-- CEP:ASSUMES: the name is documentation only; no gate reads it.
-- CEP:COST: constant.
-- CEP:EVIDENCE: lake build PrnCore in CI.
-- CEP:SECURITY: no untrusted input.
structure SiObligation where
  name : String
  status : SiProofStatus

-- CEP:WHAT: Correctness over a finite obligation list: every obligation's status is proven or conditional (PRN-SI-001 section 4.2).
-- CEP:WHY: design.md section 83 requires the correctness predicate on finite obligation lists as the Cm foundation.
-- CEP:STATUS: complete
-- CEP:FAILURE: the SI/Obligation.lean theorems fail if an unproven or invalid status is ever treated as satisfying.
-- CEP:ASSUMES: finite obligation lists.
-- CEP:COST: linear in the list length when decided.
-- CEP:EVIDENCE: SI/Obligation.lean theorems siOblInvalidNotCorrect and siOblUnprovenNotCorrect.
-- CEP:SECURITY: no untrusted input.
def SiCorrect (obs : List SiObligation) : Prop :=
  ∀ o ∈ obs, siStatusSatisfies o.status = true

-- CEP:WHAT: The decidable form of SiCorrect: every obligation's status satisfies.
-- CEP:WHY: the acceptance gate Cm must be decidable so the generation step of SI/Generation.lean branches on it; the Bool/Prop bridge is proven in the sibling modules.
-- CEP:STATUS: complete
-- CEP:FAILURE: siCorrectB true with a non-satisfying status would contradict the bridge theorem siOblCorrectBIff.
-- CEP:ASSUMES: List.all over finite lists.
-- CEP:COST: linear in the list length.
-- CEP:EVIDENCE: SI/Obligation.lean theorem siOblCorrectBIff.
-- CEP:SECURITY: no untrusted input.
def siCorrectB (obs : List SiObligation) : Bool :=
  obs.all (fun o => siStatusSatisfies o.status)

-- CEP:WHAT: Status strengthening for monotone-strengthening proofs: proven stays proven, conditional, empirical, and unproven all strengthen to proven, and an invalid (disproven) obligation cannot be strengthened away.
-- CEP:WHY: design.md section 83 requires the monotone-strengthening theorem that strengthening statuses of a correct list keeps it correct; this function is that strengthening.
-- CEP:STATUS: complete
-- CEP:FAILURE: an invalid status mapping to a satisfying status would break siOblStrengthenFixesUnproven's hypothesis discipline.
-- CEP:ASSUMES: the five constructors.
-- CEP:COST: constant per status.
-- CEP:EVIDENCE: SI/Obligation.lean theorems siOblStrengthenPreservesCorrect and siOblStrengthenFixesUnproven.
-- CEP:SECURITY: no untrusted input.
def siStrengthenStatus : SiProofStatus → SiProofStatus
  | SiProofStatus.proven => SiProofStatus.proven
  | SiProofStatus.conditional => SiProofStatus.proven
  | SiProofStatus.empirical => SiProofStatus.proven
  | SiProofStatus.unproven => SiProofStatus.proven
  | SiProofStatus.invalid => SiProofStatus.invalid

/- Section 2: the rational performance vector (PRN-SI-001 section 4.4). -/

-- CEP:WHAT: The performance vector Q(P) of PRN-SI-001 section 4.4 with five rational components: execution time, memory consumption, computational work, numerical error, and scalability cost, every component a lower-is-better cost.
-- CEP:WHY: design.md section 79.3 requires the five-component performance vector over which Pareto dominance is defined and section 80.3 bans scalar compensation.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a structure.
-- CEP:ASSUMES: rational components model the measured quantities of the finite model.
-- CEP:COST: constant per vector.
-- CEP:EVIDENCE: SI/Improvement.lean dominance theorems.
-- CEP:SECURITY: no untrusted input.
structure SiPerfVector where
  time : Rat
  memory : Rat
  work : Rat
  err : Rat
  scal : Rat

-- CEP:WHAT: Weak dominance: the candidate is no worse than the baseline in every performance component.
-- CEP:WHY: design.md section 79.3 defines the multi-objective evaluation over exactly this relation and section 80.3 requires the dominated-candidate rejection through its negation.
-- CEP:STATUS: complete
-- CEP:FAILURE: the irreflexivity and transitivity theorems of SI/Improvement.lean fail if a component direction is inverted.
-- CEP:ASSUMES: all five components are lower-is-better costs.
-- CEP:COST: constant per pair.
-- CEP:EVIDENCE: SI/Improvement.lean theorems siImpNoWorseRefl and siImpNoWorseTrans.
-- CEP:SECURITY: no untrusted input.
def siPerfNoWorse (base cand : SiPerfVector) : Prop :=
  cand.time ≤ base.time ∧ cand.memory ≤ base.memory ∧ cand.work ≤ base.work ∧
    cand.err ≤ base.err ∧ cand.scal ≤ base.scal

-- CEP:WHAT: Strict Pareto improvement: weak dominance in every component plus a strict improvement in at least one component.
-- CEP:WHY: design.md section 79.3 kind B defines the computational improvement through this relation and section 83 requires its irreflexivity and transitivity.
-- CEP:STATUS: complete
-- CEP:FAILURE: siImpStrictIrrefl or siImpStrictTrans fails if the disjunction or the conjunction is mistyped.
-- CEP:ASSUMES: the five-component SiPerfVector.
-- CEP:COST: constant per pair.
-- CEP:EVIDENCE: SI/Improvement.lean theorems siImpStrictIrrefl and siImpStrictTrans.
-- CEP:SECURITY: no untrusted input.
def siPerfStrictlyImproves (base cand : SiPerfVector) : Prop :=
  siPerfNoWorse base cand ∧
    (cand.time < base.time ∨ cand.memory < base.memory ∨ cand.work < base.work ∨
      cand.err < base.err ∨ cand.scal < base.scal)

-- CEP:WHAT: The decidable form of siPerfNoWorse.
-- CEP:WHY: the improvement gate I of the acceptance predicate must be decidable, so the dominance relation needs its Bool mirror.
-- CEP:STATUS: complete
-- CEP:FAILURE: the bridge theorem siAccPerfNoWorseBIff of SI/Acceptance.lean fails on any component mismatch.
-- CEP:ASSUMES: Rat order decidability through decide.
-- CEP:COST: five comparisons per pair.
-- CEP:EVIDENCE: SI/Acceptance.lean bridge theorem siAccPerfNoWorseBIff.
-- CEP:SECURITY: no untrusted input.
def siPerfNoWorseB (base cand : SiPerfVector) : Bool :=
  decide (cand.time ≤ base.time) && decide (cand.memory ≤ base.memory) &&
    decide (cand.work ≤ base.work) && decide (cand.err ≤ base.err) &&
    decide (cand.scal ≤ base.scal)

-- CEP:WHAT: The decidable form of siPerfStrictlyImproves.
-- CEP:WHY: the improvement gate I of the acceptance predicate evaluates this Bool mirror so the generation step can branch on it.
-- CEP:STATUS: complete
-- CEP:FAILURE: the bridge theorem siAccPerfStrictlyImprovesBIff of SI/Acceptance.lean fails on any disjunct mismatch.
-- CEP:ASSUMES: Rat order decidability through decide.
-- CEP:COST: six comparisons per pair.
-- CEP:EVIDENCE: SI/Acceptance.lean bridge theorem siAccPerfStrictlyImprovesBIff.
-- CEP:SECURITY: no untrusted input.
def siPerfStrictlyImprovesB (base cand : SiPerfVector) : Bool :=
  siPerfNoWorseB base cand &&
    (decide (cand.time < base.time) || decide (cand.memory < base.memory) ||
      decide (cand.work < base.work) || decide (cand.err < base.err) ||
      decide (cand.scal < base.scal))

-- CEP:WHAT: A weighted performance score over the five components; acceptance never consults it.
-- CEP:WHY: design.md section 80.3 bans weighted-score compensation, so the score exists exactly so the no-compensation theorem of SI/Acceptance.lean can quantify over every positive weight vector and show no score rescues a correctness failure.
-- CEP:STATUS: complete
-- CEP:FAILURE: any reference to siScore inside the acceptance predicate would contradict the no-compensation theorem's proof structure.
-- CEP:ASSUMES: arbitrary rational weights, including adversarial ones.
-- CEP:COST: five multiplications and additions.
-- CEP:EVIDENCE: SI/Acceptance.lean theorem siAccNoCompensation and witness siAccRejectWitness.
-- CEP:SECURITY: no untrusted input.
def siScore (w1 w2 w3 w4 w5 : Rat) (q : SiPerfVector) : Rat :=
  w1 * q.time + w2 * q.memory + w3 * q.work + w4 * q.err + w5 * q.scal

/- Section 3: finite domain inclusion. -/

-- CEP:WHAT: Finite list inclusion: every element of the first list occurs in the second.
-- CEP:WHY: design.md section 79.3 expresses the verified capability domain inclusion and the Ci trace refinement through finite list inclusion.
-- CEP:STATUS: complete
-- CEP:FAILURE: the transitivity theorem siImpInclTrans fails if membership is misread.
-- CEP:ASSUMES: finite string lists.
-- CEP:COST: linear in the first list times the second.
-- CEP:EVIDENCE: SI/Improvement.lean theorem siImpInclTrans.
-- CEP:SECURITY: no untrusted input.
def siListIncl (l1 l2 : List String) : Prop := ∀ x ∈ l1, x ∈ l2

-- CEP:WHAT: Proper inclusion: inclusion plus a second-list element outside the first.
-- CEP:WHY: design.md section 79.3 kind A defines the capability expansion as a proper inclusion of the verified capability domains.
-- CEP:STATUS: complete
-- CEP:FAILURE: the irreflexivity theorem siImpProperInclNotRefl fails if the witness existence is dropped.
-- CEP:ASSUMES: finite string lists.
-- CEP:COST: linear in both lists.
-- CEP:EVIDENCE: SI/Improvement.lean theorem siImpProperInclNotRefl.
-- CEP:SECURITY: no untrusted input.
def siListProperIncl (l1 l2 : List String) : Prop :=
  siListIncl l1 l2 ∧ ∃ x ∈ l2, x ∉ l1

-- CEP:WHAT: The decidable form of siListIncl.
-- CEP:WHY: the Ci gate and the capability-expansion evidence of the improvement gate must be decidable over finite string lists.
-- CEP:STATUS: complete
-- CEP:FAILURE: the bridge theorem siAccListInclBIff of SI/Acceptance.lean fails on any membership mismatch.
-- CEP:ASSUMES: List.all and List.contains over strings.
-- CEP:COST: linear in the first list times the second.
-- CEP:EVIDENCE: SI/Acceptance.lean bridge theorem siAccListInclBIff.
-- CEP:SECURITY: no untrusted input.
def siListInclB (l1 l2 : List String) : Bool :=
  l1.all (fun x => l2.contains x)

-- CEP:WHAT: The decidable form of siListProperIncl.
-- CEP:WHY: the improvement gate I evaluates the capability-expansion evidence through this Bool mirror.
-- CEP:STATUS: complete
-- CEP:FAILURE: the bridge theorem siAccListProperInclBIff of SI/Acceptance.lean fails on any disjunct mismatch.
-- CEP:ASSUMES: List.any and List.contains over strings.
-- CEP:COST: linear in both lists.
-- CEP:EVIDENCE: SI/Acceptance.lean bridge theorem siAccListProperInclBIff.
-- CEP:SECURITY: no untrusted input.
def siListProperInclB (l1 l2 : List String) : Bool :=
  siListInclB l1 l2 && l2.any (fun x => !l1.contains x)

/- Section 4: the gate inputs and the candidate artifact. -/

-- CEP:WHAT: The gate inputs of a candidate: exactly the evidence the acceptance predicate of design.md section 80.1 consumes, with the candidate's provenance deliberately absent because SI/TrustedBase.lean proves acceptance is independent of it.
-- CEP:WHY: design.md section 81.3 requires the acceptance decision to be a function of the artifact's gate inputs only, so the finite model separates the gate inputs from the provenance at the type level.
-- CEP:STATUS: complete
-- CEP:FAILURE: adding a provenance field here would break the provenance-irrelevance theorem's type discipline.
-- CEP:ASSUMES: finite obligation lists, natural-number gate counts, string trace lists, rational error contract, and the two performance vectors and four domain lists.
-- CEP:COST: constant per record.
-- CEP:EVIDENCE: SI/TrustedBase.lean theorem siTbProvenanceIrrelevance.
-- CEP:SECURITY: no untrusted input.
structure SiGateInputs where
  obligations : List SiObligation
  unprovenCount : Nat
  axiomCount : Nat
  allowedAxiomCount : Nat
  traces : List String
  allowedTraces : List String
  errObserved : Rat
  errBound : Rat
  testResults : List Bool
  perfBase : SiPerfVector
  perfNew : SiPerfVector
  domainBase : List String
  domainNew : List String
  inputSupportBase : List String
  inputSupportNew : List String

-- CEP:WHAT: The candidate artifact: gate inputs plus the provenance string, with the provenance recording which agent produced the artifact and never read by any gate function.
-- CEP:WHY: design.md section 81.3 requires every candidate artifact to carry provenance while the acceptance predicate ignores it, and PRN-SI-001 section 8.3 requires the provenance in the reproducibility record.
-- CEP:STATUS: complete
-- CEP:FAILURE: any gate reading the provenance field would contradict siTbProvenanceIrrelevance.
-- CEP:ASSUMES: the provenance is an opaque string.
-- CEP:COST: constant per record.
-- CEP:EVIDENCE: SI/TrustedBase.lean theorem siTbProvenanceWitness.
-- CEP:SECURITY: no untrusted input.
structure SiCandidateArtifact where
  provenance : String
  gates : SiGateInputs

/- Section 5: the six acceptance checks (design.md section 80.1). -/

-- CEP:WHAT: Cm: mathematical correctness, every obligation proven or conditional.
-- CEP:WHY: design.md section 80.1 defines the first acceptance check as the mathematical correctness of the candidate's obligation ledger.
-- CEP:STATUS: complete
-- CEP:FAILURE: true on a non-satisfying status contradicts the cm bridge theorem.
-- CEP:ASSUMES: siCorrectB over the obligations field.
-- CEP:COST: linear in the obligations.
-- CEP:EVIDENCE: SI/Acceptance.lean theorem siAccCmBIff and siAccCmFailRejects.
-- CEP:SECURITY: no untrusted input.
def siCmB (g : SiGateInputs) : Bool := siCorrectB g.obligations

-- CEP:WHAT: Cl: the Lean gate, zero unresolved proof obligations and no axioms beyond the disclosed allowance.
-- CEP:WHY: design.md section 80.1 defines the second acceptance check as the Lean gate of the candidate's formal obligations.
-- CEP:STATUS: complete
-- CEP:FAILURE: true with a nonzero unproven count contradicts the cl bridge theorem.
-- CEP:ASSUMES: natural-number counts mirror the CI greps of the workflow.
-- CEP:COST: constant.
-- CEP:EVIDENCE: SI/Acceptance.lean theorem siAccClBIff and siAccSorryRejects.
-- CEP:SECURITY: no untrusted input.
def siClB (g : SiGateInputs) : Bool :=
  g.unprovenCount == 0 && g.axiomCount ≤ g.allowedAxiomCount

-- CEP:WHAT: Ci: implementation refinement, every implementation trace allowed by the specification's trace set.
-- CEP:WHY: design.md section 80.1 defines the third acceptance check as the refinement evidence, modeled as finite trace-list inclusion.
-- CEP:STATUS: complete
-- CEP:FAILURE: true with an unallowed trace contradicts the ci bridge theorem.
-- CEP:ASSUMES: finite string trace lists.
-- CEP:COST: linear in the traces.
-- CEP:EVIDENCE: SI/Acceptance.lean theorem siAccCiBIff and SI/TrustedBase.lean theorem siTbCiCompose.
-- CEP:SECURITY: no untrusted input.
def siCiB (g : SiGateInputs) : Bool := siListInclB g.traces g.allowedTraces

-- CEP:WHAT: Cn: the numerical contract, the observed error within the permitted error bound.
-- CEP:WHY: design.md section 80.1 defines the fourth acceptance check as the numerical error contract of section 5.4 of PRN-SI-001.
-- CEP:STATUS: complete
-- CEP:FAILURE: true with the observed error above the bound contradicts the cn bridge theorem.
-- CEP:ASSUMES: rational error measures with decide.
-- CEP:COST: one comparison.
-- CEP:EVIDENCE: SI/Acceptance.lean theorem siAccCnBIff and SI/TrustedBase.lean theorem siTbCnCompose.
-- CEP:SECURITY: no untrusted input.
def siCnB (g : SiGateInputs) : Bool := decide (g.errObserved ≤ g.errBound)

-- CEP:WHAT: Ce: the empirical battery, every mandatory test result passing.
-- CEP:WHY: design.md section 80.1 defines the fifth acceptance check as the independent empirical battery.
-- CEP:STATUS: complete
-- CEP:FAILURE: true with a failed test contradicts the ce bridge theorem.
-- CEP:ASSUMES: the test results are the battery's recorded booleans.
-- CEP:COST: linear in the tests.
-- CEP:EVIDENCE: SI/Acceptance.lean theorem siAccCeBIff and siAccTestRejects.
-- CEP:SECURITY: no untrusted input.
def siCeB (g : SiGateInputs) : Bool := g.testResults.all (fun b => b)

-- CEP:WHAT: I: demonstrated improvement, at least one of capability expansion (kind A), strict performance improvement (kind B), or numerical error improvement (kind C), with kinds D and E carried by the propositional classification SiValidImprovement instead of this decidable gate.
-- CEP:WHY: design.md section 80.1 defines the sixth acceptance check as the demonstrated improvement of section 79.3's five kinds.
-- CEP:STATUS: complete
-- CEP:FAILURE: true without any of the three decidable evidences contradicts the improvement bridge theorem.
-- CEP:ASSUMES: the decidable kinds A, B, and C; the D and E evidence is propositional.
-- CEP:COST: two list comparisons plus the dominance evaluation.
-- CEP:EVIDENCE: SI/Acceptance.lean theorem siAccImprovementBIff.
-- CEP:SECURITY: no untrusted input.
def siImprovementB (g : SiGateInputs) : Bool :=
  siListProperInclB g.domainBase g.domainNew ||
    siPerfStrictlyImprovesB g.perfBase g.perfNew ||
    decide (g.perfNew.err < g.perfBase.err)

-- CEP:WHAT: The decidable acceptance predicate over gate inputs: the conjunction of the six checks Cm, Cl, Ci, Cn, Ce, and I.
-- CEP:WHY: design.md section 80.1 defines the acceptance predicate as exactly this conjunction and section 84.1 mirrors it in the Python controller.
-- CEP:STATUS: complete
-- CEP:FAILURE: true with any failed check contradicts the acceptance bridge theorem.
-- CEP:ASSUMES: the six gate functions.
-- CEP:COST: the sum of the six gates' costs.
-- CEP:EVIDENCE: SI/Acceptance.lean theorem siAcceptGateBIff and siAcceptOfParts.
-- CEP:SECURITY: no untrusted input.
def siAcceptGateB (g : SiGateInputs) : Bool :=
  siCmB g && siClB g && siCiB g && siCnB g && siCeB g && siImprovementB g

-- CEP:WHAT: The decidable acceptance predicate over a candidate artifact; it reads only the gate inputs.
-- CEP:WHY: design.md section 81.3 requires the artifact-level acceptance to be the gate-input acceptance, which is the trust-boundary type discipline the bypass-freedom theorem quantifies over.
-- CEP:STATUS: complete
-- CEP:FAILURE: reading the provenance here would contradict siTbProvenanceIrrelevance.
-- CEP:ASSUMES: siAcceptGateB on the gates projection.
-- CEP:COST: the gate cost.
-- CEP:EVIDENCE: SI/TrustedBase.lean theorems siTbProvenanceIrrelevance and siTbProposalDetermined.
-- CEP:SECURITY: no untrusted input.
def siAcceptB (c : SiCandidateArtifact) : Bool := siAcceptGateB c.gates

-- CEP:WHAT: The propositional acceptance predicate: the conjunction of the six checks of design.md section 80.1 over the gate inputs.
-- CEP:WHY: the decomposition and rejection theorems of section 83 are stated over the propositional form, with the Bool/Prop bridge proven once in SI/Acceptance.lean.
-- CEP:STATUS: complete
-- CEP:FAILURE: the decomposition theorems fail if a conjunct is dropped.
-- CEP:ASSUMES: the propositional mirrors of the six gates.
-- CEP:COST: constant per record.
-- CEP:EVIDENCE: SI/Acceptance.lean theorems siAccCorrectOfAccept through siAccImprovementOfAccept.
-- CEP:SECURITY: no untrusted input.
def SiAccept (g : SiGateInputs) : Prop :=
  SiCorrect g.obligations ∧
    g.unprovenCount = 0 ∧ g.axiomCount ≤ g.allowedAxiomCount ∧
    siListIncl g.traces g.allowedTraces ∧
    g.errObserved ≤ g.errBound ∧
    (∀ b ∈ g.testResults, b = true) ∧
    (siListProperIncl g.domainBase g.domainNew ∨
      siPerfStrictlyImproves g.perfBase g.perfNew ∨
      g.perfNew.err < g.perfBase.err)

/- Section 6: the propositional valid-improvement classification
(design.md section 79.3). -/

-- CEP:WHAT: A candidate is a valid improvement when its obligations are correct and at least one of the five improvement kinds holds: A capability expansion, B strict performance improvement, C numerical error improvement, D full proof coverage, E supported-input-domain growth.
-- CEP:WHY: design.md section 79.3 defines the valid improvement as correctness preservation plus one of the five kinds, and section 83 requires the classification theorems.
-- CEP:STATUS: complete
-- CEP:FAILURE: the classification theorems of SI/Improvement.lean fail if the disjunct list drifts from section 79.3.
-- CEP:ASSUMES: the propositional evidence forms of the five kinds.
-- CEP:COST: constant per record.
-- CEP:EVIDENCE: SI/Improvement.lean theorems siImpCapabilityValid and siImpComputationalValid.
-- CEP:SECURITY: no untrusted input.
def SiValidImprovement (g : SiGateInputs) : Prop :=
  SiCorrect g.obligations ∧
    (siListProperIncl g.domainBase g.domainNew ∨
      siPerfStrictlyImproves g.perfBase g.perfNew ∨
      g.perfNew.err < g.perfBase.err ∨
      (∀ o ∈ g.obligations, o.status = SiProofStatus.proven) ∨
      siListIncl g.inputSupportBase g.inputSupportNew)
