/- CEP:FILE: formal/PrnCore/SI/Goal.lean
CEP:WHAT: The campaign-goal theorems of design.md Part XX section 79.5 (PRN-SI-GOAL-002, maximum speed and thinking accuracy): the goal record with its declared regression limits, the goal-advance predicate over the two rational objective components (execution time and the thinking-accuracy error, both lower-is-better), its decidable Bool mirror, the goal-mode acceptance predicate (the six-check conjunction strengthened by the goal advance), the strict-transitivity helper, the campaign chain predicate with its two last-element lemmas, and the theorems: the decidability bridge, irreflexivity, the strict-component decomposition (a goal advance strictly improves at least one declared objective component), transitivity for the no-regression campaign (both declared limits one, with the multiplicative-composition boundary of larger limits documented in the module header), the goal-mode acceptance implication (goal-mode acceptance implies plain acceptance: the goal strengthens the improvement gate and never weakens a correctness check), the Bool/Prop bridge of the goal mode, the no-compensation theorem under the goal (a goal-advancing candidate with a failed correctness check is rejected regardless of any weighted score of the two components), the goal-mode rejection witness, the goal-mode acceptance witness, and the campaign chain theorem (across a chain of goal-advancing generations the campaign objective strictly improves from the first to the last generation without either component regressing).
CEP:WHY: design.md section 79.5 declares the campaign goal as a two-component target-specific objective inside section 79.3's multi-objective evaluation, section 80.5 defines the goal mode of the improvement gate as a strengthening of the acceptance predicate, and section 83 requires the Lean formalization to cover the goal: decidability, irreflexivity, transitivity, the decomposition into a strict component improvement, the goal-mode acceptance implication, the no-compensation survival, and the campaign monotonicity. This module is the machine-checked statement of those guarantees and the Lean counterpart of the Python goal module prn_core/si/goal.py.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every theorem is a full proof; a failing check here is a build failure. The transitivity and campaign-chain theorems carry the explicit hypothesis that both declared regression limits equal one (the no-regression campaign of the declared goal PRN-SI-GOAL-002): limit factors above one compose multiplicatively (a chain of two k-limit regressions is a k-squared regression), so they are outside those theorems' hypotheses by design, never silently inside.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); PrnCore.SI.Basic supplies SiPerfVector, SiGateInputs, the gate functions, SiAccept, and the correctness predicate, PrnCore.SI.Improvement supplies the two rational strict-order transports, and PrnCore.SI.Acceptance supplies the plain acceptance bridge. The finite rational model of Parts I through XIX is inherited unchanged: performance components are rationals, obligations are finite lists, and the goal's limits are rationals. Kernel evaluation of decide on concrete rational literals is used for the witnesses and is permitted by design; the compiled compiler bridge is never used.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake env lean PrnCore/SI/Goal.lean in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/SI/Goal.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none; the only inherited logical foundation is Lean's own (propext, Classical.choice, Quot.sound) through Lean core lemmas, and no proof-bridge constant is used.
-/

import PrnCore.SI.Basic
import PrnCore.SI.Improvement
import PrnCore.SI.Acceptance

/- Section 1: the campaign goal record and the goal-advance predicate
(design.md section 79.5). -/

-- CEP:WHAT: The campaign goal record: the goal's name and the two declared regression limits, one per objective component (the time limit bounds the execution-time regression purchased by a thinking-accuracy improvement, and the error limit bounds the thinking-accuracy-error regression purchased by a speed improvement).
-- CEP:WHY: design.md section 79.5 defines the goal as a declared target-specific objective whose regression limits are declared policy data fixed before evaluation and binding both directions; the record is that declaration, the Lean counterpart of the Python goal record of prn_core/si/goal.py.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a structure.
-- CEP:ASSUMES: the limits are rational policy data; the declared campaign goal PRN-SI-GOAL-002 carries both limits at one (no regression purchased in either direction), and that value is the hypothesis of the transitivity and campaign-chain theorems below.
-- CEP:COST: constant per record.
-- CEP:EVIDENCE: lake build PrnCore in CI.
-- CEP:SECURITY: no untrusted input.
structure SiGoal where
  name : String
  timeLimit : Rat
  errLimit : Rat

-- CEP:WHAT: The goal-advance predicate: the candidate strictly improves at least one of the two objective components (execution time or the thinking-accuracy error) while the other component regresses at most to its declared limit times the baseline value.
-- CEP:WHY: design.md section 79.5 defines goal advance as strict improvement in one objective component with neither component regressed beyond the declared regression limit; the multiplicative limit form states the bound exactly once for both directions.
-- CEP:STATUS: complete
-- CEP:FAILURE: the irreflexivity theorem siGoalAdvanceIrrefl fails if a strict comparison is mistyped.
-- CEP:ASSUMES: both objective components are lower-is-better rationals exactly as SiPerfVector declares them.
-- CEP:COST: constant per pair.
-- CEP:EVIDENCE: the theorems of this module.
-- CEP:SECURITY: no untrusted input.
def siGoalAdvance (goal : SiGoal) (base cand : SiPerfVector) : Prop :=
  (cand.time < base.time ∧ cand.err ≤ goal.errLimit * base.err) ∨
    (cand.err < base.err ∧ cand.time ≤ goal.timeLimit * base.time)

-- CEP:WHAT: The decidable form of siGoalAdvance.
-- CEP:WHY: the goal mode of the improvement gate must be decidable so the Python controller mirrors it as a Bool evaluation over the recorded floats; the Bool/Prop bridge is proven once here.
-- CEP:STATUS: complete
-- CEP:FAILURE: the bridge theorem siGoalAdvanceBIff fails on any comparison mismatch.
-- CEP:ASSUMES: Rat order decidability through decide.
-- CEP:COST: four comparisons per pair.
-- CEP:EVIDENCE: theorem siGoalAdvanceBIff.
-- CEP:SECURITY: no untrusted input.
def siGoalAdvanceB (goal : SiGoal) (base cand : SiPerfVector) : Bool :=
  (decide (cand.time < base.time) && decide (cand.err ≤ goal.errLimit * base.err)) ||
    (decide (cand.err < base.err) && decide (cand.time ≤ goal.timeLimit * base.time))

/- Section 2: the goal mode of the acceptance predicate (design.md section 80.5). -/

-- CEP:WHAT: The goal-mode acceptance gate: the plain six-check conjunction strengthened by the goal advance over the recorded performance vectors.
-- CEP:WHY: design.md section 80.5 defines the goal mode as the improvement gate additionally requiring the goal advance; implementing it as the conjunction with the plain gate makes the strengthening explicit at the definition level, so every correctness check is untouched by the goal.
-- CEP:STATUS: complete
-- CEP:FAILURE: theorem siGoalAcceptImpliesAccept fails if the goal mode ever drops or weakens one of the six checks.
-- CEP:ASSUMES: siAcceptGateB and siGoalAdvanceB of the imported definitions.
-- CEP:COST: the plain gate cost plus four comparisons.
-- CEP:EVIDENCE: theorems siGoalAcceptImpliesAccept and siGoalAcceptBIff.
-- CEP:SECURITY: no untrusted input.
def siGoalAcceptGateB (goal : SiGoal) (g : SiGateInputs) : Bool :=
  siAcceptGateB g && siGoalAdvanceB goal g.perfBase g.perfNew

-- CEP:WHAT: The propositional goal-mode acceptance: plain acceptance plus the goal advance.
-- CEP:WHY: the decomposition and no-compensation theorems are stated over the propositional form, with the Bool/Prop bridge proven once as siGoalAcceptBIff.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: SiAccept and siGoalAdvance of the imported definitions.
-- CEP:COST: constant per record.
-- CEP:EVIDENCE: theorem siGoalAcceptBIff.
-- CEP:SECURITY: no untrusted input.
def SiGoalAccept (goal : SiGoal) (g : SiGateInputs) : Prop :=
  SiAccept g ∧ siGoalAdvance goal g.perfBase g.perfNew

/- Section 3: the goal-advance order laws (design.md section 83, goal bullets). -/

-- CEP:WHAT: Strict rational transitivity: two strict less-than steps compose.
-- CEP:WHY: The goal-advance transitivity proof composes the strict time and error improvements of consecutive generations; core's rational strict transports carry one strict and one weak step, so the strict-strict composition is derived once here from the imported strict-weak transport.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: siImpRatLtOfLtOfLe of PrnCore.SI.Improvement and Rat.le_of_lt of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: theorem siGoalAdvanceTrans.
-- CEP:SECURITY: no untrusted input.
theorem siGoalRatLtTrans {a b c : Rat} (h1 : a < b) (h2 : b < c) : a < c :=
  siImpRatLtOfLtOfLe h1 (Rat.le_of_lt h2)

-- CEP:WHAT: The Bool/Prop bridge of the goal-advance predicate.
-- CEP:WHY: every decidable gate the Python controller mirrors needs its bridge theorem once; this is the goal's, stated with the same unfold-and-rewrite discipline as the plain bridges of PrnCore.SI.Acceptance.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Bool.and_eq_true, Bool.or_eq_true, and decide_eq_true_iff of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siGoalAdvanceBIff (goal : SiGoal) (base cand : SiPerfVector) :
    siGoalAdvanceB goal base cand = true ↔ siGoalAdvance goal base cand := by
  unfold siGoalAdvanceB siGoalAdvance
  rw [Bool.or_eq_true, Bool.and_eq_true, Bool.and_eq_true,
      decide_eq_true_iff, decide_eq_true_iff, decide_eq_true_iff, decide_eq_true_iff]

-- CEP:WHAT: Irreflexivity of goal advance: no performance vector advances the goal against itself.
-- CEP:WHY: design.md section 83 requires the goal-advance predicate to be irreflexive; both disjuncts demand a strict component self-improvement, which the strict rational order forbids.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat.lt_irrefl of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siGoalAdvanceIrrefl (goal : SiGoal) (base : SiPerfVector) :
    ¬ siGoalAdvance goal base base := by
  intro h
  rcases h with ⟨ht, _⟩ | ⟨he, _⟩
  · exact Rat.lt_irrefl ht
  · exact Rat.lt_irrefl he

-- CEP:WHAT: The strict-component decomposition: a goal advance strictly improves the execution time or strictly improves the thinking-accuracy error.
-- CEP:WHY: design.md section 79.5 defines the goal as the two-component objective and section 83 requires the decomposition; this is also the bridge into the improvement-kind evidence (a goal advance implies the candidate demonstrates strict improvement in a declared objective component).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the two disjuncts of siGoalAdvance.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siGoalAdvanceStrictComponent (goal : SiGoal) (base cand : SiPerfVector)
    (h : siGoalAdvance goal base cand) :
    cand.time < base.time ∨ cand.err < base.err := by
  rcases h with ⟨ht, _⟩ | ⟨he, _⟩
  · exact Or.inl ht
  · exact Or.inr he

-- CEP:WHAT: Transitivity of goal advance for the no-regression campaign (both declared limits one): if the second vector advances the goal against the first, and the third against the second, then the third advances the goal against the first.
-- CEP:WHY: design.md section 83 requires the goal-advance order to be transitive; the declared campaign goal carries both limits at one (no regression purchased in either direction), and under that declaration the chain of strict improvements and weak bounds composes exactly; limit factors above one compose multiplicatively (k times k) and are documented as outside this theorem's hypothesis, never silently inside.
-- CEP:STATUS: complete
-- CEP:FAILURE: the proof fails if the limit hypotheses are dropped, which is the point: the hypotheses are the declared campaign's own limit values.
-- CEP:ASSUMES: the imported rational strict transports and Rat.le_trans of Lean 4 core; the limit hypotheses are the declared goal record's limit values, not inequalities on arbitrary records.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siGoalAdvanceTrans (goal : SiGoal) (ht : goal.timeLimit = 1) (he : goal.errLimit = 1)
    (a b c : SiPerfVector) (h1 : siGoalAdvance goal a b) (h2 : siGoalAdvance goal b c) :
    siGoalAdvance goal a c := by
  unfold siGoalAdvance at h1 h2 ⊢
  rw [ht, he] at h1 h2 ⊢
  simp only [Rat.one_mul] at h1 h2 ⊢
  rcases h1 with ⟨tb, eb⟩ | ⟨eb, tb⟩
  · rcases h2 with ⟨tc, ec⟩ | ⟨ec, tc⟩
    · exact Or.inl ⟨siGoalRatLtTrans tc tb, Rat.le_trans ec eb⟩
    · exact Or.inl ⟨siImpRatLtOfLeOfLt tc tb, Rat.le_of_lt (siImpRatLtOfLtOfLe ec eb)⟩
  · rcases h2 with ⟨tc, ec⟩ | ⟨ec, tc⟩
    · exact Or.inl ⟨siImpRatLtOfLtOfLe tc tb, Rat.le_of_lt (siImpRatLtOfLeOfLt ec eb)⟩
    · exact Or.inr ⟨siGoalRatLtTrans ec eb, Rat.le_trans tc tb⟩

/- Section 4: the goal mode of the acceptance predicate (design.md section 80.5). -/

-- CEP:WHAT: Goal-mode acceptance implies plain acceptance: strengthening the improvement gate with the goal advance never weakens any of the six checks.
-- CEP:WHY: design.md section 80.5 states the goal mode as a strengthening, never a weakening, and section 83 requires the implication as a theorem; the definition-level conjunction makes it immediate, and the immediacy is itself the guarantee that the goal touches no correctness check.
-- CEP:STATUS: complete
-- CEP:FAILURE: the proof fails if siGoalAcceptGateB ever drops the plain conjunction term.
-- CEP:ASSUMES: siGoalAcceptGateB as defined.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siGoalAcceptImpliesAccept (goal : SiGoal) (g : SiGateInputs)
    (h : siGoalAcceptGateB goal g = true) : siAcceptGateB g = true := by
  unfold siGoalAcceptGateB at h
  rw [Bool.and_eq_true] at h
  exact h.1

-- CEP:WHAT: The Bool/Prop bridge of the goal-mode acceptance predicate.
-- CEP:WHY: the Python controller mirrors the goal mode as a Bool decision, so the bridge is proven once here exactly as siAcceptGateBIff is for the plain mode.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: siAcceptGateBIff of PrnCore.SI.Acceptance and siGoalAdvanceBIff above.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siGoalAcceptBIff (goal : SiGoal) (g : SiGateInputs) :
    siGoalAcceptGateB goal g = true ↔ SiGoalAccept goal g := by
  constructor
  · intro h
    simp only [siGoalAcceptGateB, Bool.and_eq_true] at h
    exact ⟨(siAcceptGateBIff g).mp h.1,
      (siGoalAdvanceBIff goal g.perfBase g.perfNew).mp h.2⟩
  · intro h
    simp only [siGoalAcceptGateB, Bool.and_eq_true]
    exact ⟨(siAcceptGateBIff g).mpr h.1,
      (siGoalAdvanceBIff goal g.perfBase g.perfNew).mpr h.2⟩

-- CEP:WHAT: The no-compensation theorem under the goal: for every candidate and every pair of rational weights on the two objective components, a goal-advancing candidate whose obligations are not correct is not goal-mode accepted, regardless of its weighted score.
-- CEP:WHY: design.md sections 79.5 and 80.3 prohibit any weighted score of the two components from compensating a failed correctness check, and section 83 requires the no-compensation rule to survive the goal; carrying the two weights as parameters makes the quantification part of the machine-checked statement, and the proof ignoring them is the point: neither gate consults any score.
-- CEP:STATUS: complete
-- CEP:FAILURE: the weights are deliberately unused because neither acceptance predicate consults a score; the set_option directly below marks that deliberate non-consultation for the unused-variable linter, and any use of the weights would silently claim the theorem says something it does not.
-- CEP:ASSUMES: SiGoalAccept as the conjunction; the goal advance is a hypothesis so the theorem covers exactly the goal-advancing candidates.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
set_option linter.unusedVariables false in
theorem siGoalNoCompensation (goal : SiGoal) (g : SiGateInputs) (w1 w2 : Rat)
    (h : ¬ SiCorrect g.obligations) (hadv : siGoalAdvance goal g.perfBase g.perfNew) :
    ¬ SiGoalAccept goal g := fun hacc => h hacc.1.1

-- CEP:WHAT: The goal-mode rejection witness: a concrete goal and a concrete candidate that strictly Pareto-improves both objective components (so the goal advance holds and every decidable improvement kind holds), which passes the Lean, inclusion, numerical, empirical, and improvement gates, whose Cm gate is false, and which the goal mode rejects.
-- CEP:WHY: design.md section 83 requires the no-compensation rule under the goal to hold with an explicit witness: a goal-advancing candidate with a single invalid obligation is rejected by the goal mode exactly as by the plain mode, so no degree of goal advance rescues a correctness failure.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: kernel evaluation of decide on the concrete rational literals is permitted; the witness goal carries both limits at one, the declared campaign values.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input; the witness is fully concrete.
theorem siGoalRejectWitness :
    ∃ (goal : SiGoal) (g : SiGateInputs),
      siGoalAdvance goal g.perfBase g.perfNew ∧
      siCmB g = false ∧ siClB g = true ∧ siCiB g = true ∧ siCnB g = true ∧
      siCeB g = true ∧ siImprovementB g = true ∧ ¬ SiGoalAccept goal g := by
  refine ⟨{ name := "PRN-SI-GOAL-002", timeLimit := 1, errLimit := 1 },
    { obligations := [{ name := "ob1", status := SiProofStatus.invalid }],
      unprovenCount := 0, axiomCount := 0, allowedAxiomCount := 0,
      traces := [], allowedTraces := [], errObserved := 0, errBound := 1,
      testResults := [true],
      perfBase := { time := 1, memory := 1, work := 1, err := 1, scal := 1 },
      perfNew := { time := 0, memory := 0, work := 0, err := 0, scal := 0 },
      domainBase := [], domainNew := [], inputSupportBase := [], inputSupportNew := [] },
    ?hadv, ?cm, ?cl, ?ci, ?cn, ?ce, ?imp, ?hnot⟩
  case hadv =>
    refine Or.inl ⟨?_, ?_⟩
    · decide
    · show (0 : Rat) ≤ (1 : Rat) * (1 : Rat)
      rw [Rat.one_mul]
      decide
  case cm => rfl
  case cl => rfl
  case ci => rfl
  case cn => rfl
  case ce => rfl
  case imp => rfl
  case hnot =>
    intro hacc
    have hbad : siStatusSatisfies SiProofStatus.invalid = true :=
      hacc.1.1 { name := "ob1", status := SiProofStatus.invalid } List.mem_cons_self
    have hbad' : false = true := hbad
    cases hbad'

-- CEP:WHAT: The goal-mode acceptance witness: a concrete goal-advancing candidate whose obligations are all proven and whose gates all pass is accepted by the goal mode.
-- CEP:WHY: design.md section 80.5 requires the goal mode to accept a correct candidate that demonstrates its improvement kinds and advances the goal; the witness is the positive counterpart of the rejection witness, so both directions of the goal mode's decision behavior are kernel-checked on concrete records.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: kernel evaluation of decide on the concrete rational literals is permitted.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input; the witness is fully concrete.
theorem siGoalAcceptWitness :
    ∃ (goal : SiGoal) (g : SiGateInputs),
      siGoalAdvance goal g.perfBase g.perfNew ∧ siGoalAcceptGateB goal g = true := by
  refine ⟨{ name := "PRN-SI-GOAL-002", timeLimit := 1, errLimit := 1 },
    { obligations := [{ name := "ob1", status := SiProofStatus.proven }],
      unprovenCount := 0, axiomCount := 0, allowedAxiomCount := 0,
      traces := [], allowedTraces := [], errObserved := 0, errBound := 1,
      testResults := [true],
      perfBase := { time := 1, memory := 1, work := 1, err := 1, scal := 1 },
      perfNew := { time := 0, memory := 0, work := 0, err := 0, scal := 0 },
      domainBase := [], domainNew := [], inputSupportBase := [], inputSupportNew := [] },
    ?hadv, ?hgate⟩
  case hadv =>
    refine Or.inl ⟨?_, ?_⟩
    · decide
    · show (0 : Rat) ≤ (1 : Rat) * (1 : Rat)
      rw [Rat.one_mul]
      decide
  case hgate =>
    unfold siGoalAcceptGateB siGoalAdvanceB
    dsimp only
    rw [Rat.one_mul]
    decide

/- Section 5: the campaign chain (design.md section 83, campaign monotonicity). -/

-- CEP:WHAT: The last element of the two-element list under getLast?.
-- CEP:WHY: The campaign-chain theorem consumes the last element of the generation chain as an explicit hypothesis so no core getLast lemma name is guessed at; the two reduction facts the proof needs are stated once here.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: List.getLast? of Lean 4 core with the two-element and three-plus-element patterns.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: theorem siGoalCampaignMonotone.
-- CEP:SECURITY: no untrusted input.
theorem siGoalLastNil (b : SiPerfVector) : (b :: []).getLast? = some b := rfl

-- CEP:WHAT: The last element of a list of at least two elements ignores the head under getLast?.
-- CEP:WHY: The campaign-chain induction steps the last element through the tail exactly once per generation; the head-irrelevance reduction is stated here as reflexivity of the core definition's structural match.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: List.getLast? of Lean 4 core with the three-plus-element pattern.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: theorem siGoalCampaignMonotone.
-- CEP:SECURITY: no untrusted input.
theorem siGoalLastCons (b c : SiPerfVector) (tl : List SiPerfVector) :
    (b :: c :: tl).getLast? = (c :: tl).getLast? := rfl

-- CEP:WHAT: A goal-advancing chain of performance vectors: every consecutive pair advances the goal.
-- CEP:WHY: design.md section 79.5's campaign is the sequence of accepted generations, each advancing the goal against its predecessor; the chain predicate is the finite model of that sequence, stated over the performance vectors the generations record.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the chain is finite; the empty and singleton chains are vacuously chains.
-- CEP:COST: linear in the chain length.
-- CEP:EVIDENCE: theorem siGoalCampaignMonotone.
-- CEP:SECURITY: no untrusted input.
def siGoalChain (goal : SiGoal) : List SiPerfVector → Prop
  | [] => True
  | [_] => True
  | a :: b :: rest => siGoalAdvance goal a b ∧ siGoalChain goal (b :: rest)

-- CEP:WHAT: The campaign monotonicity theorem: in a goal-advancing chain under the no-regression campaign (both declared limits one), there is a last performance vector of the chain that advances the goal against the campaign's first.
-- CEP:WHY: design.md section 83 requires the campaign objective to strictly improve across accepted goal-advancing generations without either component regressing beyond the limits; the chain carries one performance vector per accepted generation, every consecutive pair advances the goal, and the theorem closes the chain into the head-to-tail advance, which is exactly the campaign's strict two-component improvement from its first generation to its last (the existence form states that the chain has a last vector and that the first-to-last advance holds).
-- CEP:STATUS: complete
-- CEP:FAILURE: the proof needs the limit hypotheses for the same reason siGoalAdvanceTrans does; dropping them breaks the composition of the weak bounds by multiplication.
-- CEP:ASSUMES: siGoalAdvanceTrans, the chain's own pair advances, and the last-element reduction lemmas; the chain has at least two vectors, stated by the two explicit head arguments.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem siGoalCampaignMonotone (goal : SiGoal) (ht : goal.timeLimit = 1) (he : goal.errLimit = 1)
    (a b : SiPerfVector) (rest : List SiPerfVector) (h : siGoalChain goal (a :: b :: rest)) :
    ∃ last, (b :: rest).getLast? = some last ∧ siGoalAdvance goal a last := by
  induction rest generalizing a b with
  | nil =>
    refine ⟨b, siGoalLastNil b, ?_⟩
    have hpair : siGoalAdvance goal a b := by
      simpa [siGoalChain] using h
    exact hpair
  | cons c tl ih =>
    obtain ⟨hpair, hchain⟩ : siGoalAdvance goal a b ∧ siGoalChain goal (b :: c :: tl) := h
    obtain ⟨last, hlast', hstep⟩ := ih b c hchain
    refine ⟨last, ?_, siGoalAdvanceTrans goal ht he a b last hpair hstep⟩
    rw [siGoalLastCons]
    exact hlast'
