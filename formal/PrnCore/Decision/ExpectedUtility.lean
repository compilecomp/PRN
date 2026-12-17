/- CEP:FILE: formal/PrnCore/Decision/ExpectedUtility.lean
CEP:WHAT: The expected-utility module of the PRN-Decision subsystem (design.md section 68.3 and 68.6) over the frozen rational core: the expected-utility functional on finite outcome grids, its linearity in the outcome distribution, the existence of an optimal action over any finite non-empty action set, the decision-problem structure tying actions to outcome conditionals and utilities, and the risk-sensitive exponential utility family over an abstract exponential interface with its monotonicity, zero, non-negativity, and outcome-bound theorems.
CEP:WHY: design.md section 68.6 lists EU linearity in the outcome distribution, optimal-action existence, and risk-sensitive utility properties as the formal targets of the decision subsystem; proving them over exact rationals with the frozen Prob idiom makes every downstream decision number (EU maximization, value of information in the sibling module) kernel-checked arithmetic instead of floating-point approximation, exactly as the design's Lean-to-JAX correspondence (section 43) pairs each JAX kernel with its frozen Lean statement.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every declaration is a definition or a complete proof; there is no failure path. Division by the risk parameter is guarded by explicit non-zero hypotheses where used; the exponential-interface theorems carry their sign hypotheses explicitly.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain as leanprover/lean4:v4.37.0); PrnCore.Basic (which supplies Prob, the rational sum helpers, and ratAddInterchange through PrnCore.Foundations) and PrnCore.Probability.Distribution (which supplies ratSumCongr, ratPosNe, ratInvNonneg, and ratDivNonnegDist). Actions, outcomes, and observations are finite lists; utilities and probabilities are exact rationals.
CEP:COST: compile-time only; definitions evaluate through the Lean compiler with exact rational arithmetic, so runtime cost is irrelevant to correctness and not measured here.
CEP:EVIDENCE: lake build in CI and the per-module `lake env lean PrnCore/Decision/ExpectedUtility.lean` gate; zero sorry enforced by the FV gate grepping for sorry and native_decide.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Decision/ExpectedUtility.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: the Lean logical foundation only (propext, Classical.choice, Quot.sound) for every theorem except the exponential-utility monotonicity and non-negativity theorems, which additionally carry the Lean compiler bridge axiom (ofReduceBool) transitively through Basic's native_decide-closed unit-interval fact via the rational-inverse lemmas, disclosed per CEP&CC 54.3.3; native_decide is banned in this file and not used.
CEP:FV-REFINEMENT: convexity or concavity of the exponential utility in the risk parameter requires the analytic curvature of the real exponential (a second-order argument), which the rational-level exponential interface does not carry; per the design's instruction to state and prove only what is provable cleanly, this file proves the order properties (monotone in the outcome, zero at zero, non-negative on non-negative outcomes, bounded above by the outcome for positive risk aversion) and leaves parameter curvature unclaimed rather than assumed. The ExpSpec carrier is kept abstract with no concrete realization in this file: its laws already hold for the degenerate linear carrier e t = 1 + t, so the interface imposes no exponential-specific curvature, and no realization of the real exponential exists at the rational level; the theorems above therefore certify the order properties of the exponential family over the abstract carrier (every future realization inherits them), and the Python exponential family of prn_core/decision/utility.py (the expm1 kernel in float32 with its zero-parameter identity branch) is the operational counterpart the theorems speak about.
-/

import PrnCore.Probability.Distribution

/- Section 1: the expected-utility functional and its linearity. -/

-- CEP:WHAT: The expected utility of one outcome mass function over a finite outcome grid: the mass-weighted sum of the utilities.
-- CEP:WHY: EU(a) = sum_i P(o_i | a) U(o_i) of design.md section 68.3 is the object the whole decision subsystem maximizes; stating it as a functional of the mass function over the frozen grid is what makes the linearity theorem below a statement about distributions rather than about one action.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a pure finite sum.
-- CEP:ASSUMES: The outcome list is finite; the mass function's behavior outside the grid is irrelevant because only grid entries are summed.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def expectedUtilityMass {β : Type} (outcomes : List β) (utility : β → Rat)
    (mass : β → Rat) : Rat :=
  (outcomes.map (fun o => mass o * utility o)).sum

-- CEP:WHAT: Expected utility is affine in the outcome distribution: the utility of a mixture mass c * p + (1 - c) * q equals the c-weighted sum of the utilities of p and q.
-- CEP:WHY: design.md section 68.6 requires EU linearity in the outcome distribution; the mixture form is the decision-theoretic statement (convexity of the preference functional over distributions), and the proof is the house finite-list induction with the interchange law of ordered rational addition.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The outcome list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem expectedUtilityLinear {β : Type} (outcomes : List β) (utility : β → Rat)
    (p q : β → Rat) (c : Rat) :
    expectedUtilityMass outcomes utility (fun o => c * p o + (1 - c) * q o)
      = c * expectedUtilityMass outcomes utility p
        + (1 - c) * expectedUtilityMass outcomes utility q := by
  induction outcomes with
  | nil =>
    unfold expectedUtilityMass
    rw [List.map_nil, List.sum_nil, List.map_nil, List.sum_nil, List.map_nil, List.sum_nil,
      Rat.mul_zero, Rat.mul_zero, Rat.add_zero]
  | cons head tail ih =>
    unfold expectedUtilityMass at ih ⊢
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, List.map_cons,
      List.sum_cons, ih, Rat.add_mul, Rat.mul_assoc c (p head) (utility head),
      Rat.mul_assoc (1 - c) (q head) (utility head),
      Rat.mul_add c (p head * utility head) ((tail.map (fun o => p o * utility o)).sum),
      Rat.mul_add (1 - c) (q head * utility head)
        ((tail.map (fun o => q o * utility o)).sum)]
    exact ratAddInterchange (c * (p head * utility head))
      ((1 - c) * (q head * utility head))
      (c * (tail.map (fun o => p o * utility o)).sum)
      ((1 - c) * (tail.map (fun o => q o * utility o)).sum)

-- CEP:WHAT: Additivity of expected utility in the outcome distribution: the utility of the pointwise sum of two masses is the sum of the two utilities.
-- CEP:WHY: The additive half of linearity, separated so the mixture theorem's weighting arithmetic stays auditable; the pair of theorems together is the full affine statement of design.md section 68.6.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The outcome list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem expectedUtilityAdd {β : Type} (outcomes : List β) (utility : β → Rat)
    (p q : β → Rat) :
    expectedUtilityMass outcomes utility (fun o => p o + q o)
      = expectedUtilityMass outcomes utility p + expectedUtilityMass outcomes utility q := by
  induction outcomes with
  | nil =>
    unfold expectedUtilityMass
    rw [List.map_nil, List.sum_nil, List.map_nil, List.sum_nil, List.map_nil, List.sum_nil,
      Rat.add_zero]
  | cons head tail ih =>
    unfold expectedUtilityMass at ih ⊢
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, List.map_cons,
      List.sum_cons, ih, Rat.add_mul]
    exact ratAddInterchange (p head * utility head) (q head * utility head)
      ((tail.map (fun o => p o * utility o)).sum)
      ((tail.map (fun o => q o * utility o)).sum)

/- Section 2: the decision problem and optimal-action existence. -/

-- CEP:WHAT: A finite decision problem: a non-empty finite action list, a finite outcome grid, a utility function, and per-action conditional outcome masses with non-negativity and normalization proofs.
-- CEP:WHY: design.md section 68.3 defines EU(a) = sum_i P(o_i | a) U(o_i); this structure carries exactly those objects with their Level-2 validity proofs so the optimal-action theorem is stated over a well-formed problem rather than loose hypotheses.
-- CEP:STATUS: complete
-- CEP:FAILURE: The structure fields are proof-carrying: an ill-formed problem (negative or unnormalized conditionals) cannot be constructed.
-- CEP:ASSUMES: The action and outcome lists are finite; mass outside the outcome grid is unconstrained.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
structure DecisionProblem (α β : Type) where
  actions : List α
  outcomes : List β
  utility : β → Rat
  prob : α → β → Rat
  probNonneg : ∀ a o, 0 ≤ prob a o
  probNormalized : ∀ a, (outcomes.map (prob a)).sum = 1
  actionsNonempty : actions ≠ []

-- CEP:WHAT: The expected utility of one action of a decision problem: the conditional-mass-weighted utility sum over the outcome grid.
-- CEP:WHY: The per-action EU of design.md section 68.3; defined as the expected-utility functional at the action's conditional mass so the linearity theorem applies to it directly.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a pure finite sum.
-- CEP:ASSUMES: The problem's grids are finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def expectedUtility {α β : Type} (d : DecisionProblem α β) (a : α) : Rat :=
  expectedUtilityMass d.outcomes d.utility (d.prob a)

-- CEP:WHAT: An optimal action exists over any finite non-empty action set under any score function: some listed action bounds every listed action's score from above.
-- CEP:WHY: design.md section 68.6 requires optimal-action existence over finite action sets; this is the finite-list induction that produces the arg-max witness (the maximum of a finite non-empty set of rationals is attained), and it is reused by the value-of-information module for the no-information optimum.
-- CEP:STATUS: complete
-- CEP:FAILURE: The non-empty hypothesis is explicit; the empty action set is not claimed to contain an optimum.
-- CEP:ASSUMES: The action list is finite and non-empty.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem optimalActionExists {α : Type} (actions : List α) (h : actions ≠ [])
    (score : α → Rat) :
    ∃ best ∈ actions, ∀ a ∈ actions, score a ≤ score best := by
  induction actions with
  | nil => exact absurd rfl h
  | cons head tail ih =>
    by_cases htail : tail = []
    · subst htail
      refine ⟨head, List.mem_cons_self, ?_⟩
      intro a ha
      have hahead : a = head := List.mem_singleton.mp ha
      rw [hahead]
      exact Rat.le_refl
    · obtain ⟨best, hmem, hbest⟩ := ih htail
      rcases (show score head ≤ score best ∨ score best ≤ score head from
        Rat.le_total) with hle | hge
      · refine ⟨best, List.mem_cons_of_mem _ hmem, ?_⟩
        intro a ha
        rcases List.mem_cons.mp ha with hhead | htailmem
        · rw [hhead]; exact hle
        · exact hbest a htailmem
      · refine ⟨head, List.mem_cons_self, ?_⟩
        intro a ha
        rcases List.mem_cons.mp ha with hhead | htailmem
        · rw [hhead]; exact Rat.le_refl
        · exact Rat.le_trans (hbest a htailmem) hge

-- CEP:WHAT: Every decision problem has an optimal action: some listed action's expected utility bounds every listed action's expected utility from above.
-- CEP:WHY: The decision-problem corollary of the general existence theorem; it is the existence half of EU maximization of design.md section 68.3 stated over the frozen problem structure.
-- CEP:STATUS: complete
-- CEP:FAILURE: The non-empty action list is carried by the structure.
-- CEP:ASSUMES: The problem is well formed (proof-carrying fields).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem decisionOptimalExists {α β : Type} (d : DecisionProblem α β) :
    ∃ best ∈ d.actions, ∀ a ∈ d.actions, expectedUtility d a ≤ expectedUtility d best :=
  optimalActionExists d.actions d.actionsNonempty (expectedUtility d)

/- Section 3: the risk-sensitive exponential utility family. -/

-- CEP:WHAT: An abstract ordered exponential carrier: a rational function pinned at one, monotone in the order, and lower-bounded by its tangent line at zero.
-- CEP:WHY: The exponential utility U(lam, o) = (1 - e(-lam * o)) / lam of design.md section 68.3 needs exponentials of rationals, which are not rational; the house LogSpec idiom (an interface of laws proved once, realized by every model) lets the utility's order properties be proved here against the interface and hold for every realization, including the real exponential of a future continuous extension. The tangent law is the mirror of LogSpec's logarithm tangent bound and is what pins the risk-averse discounting theorem.
-- CEP:STATUS: complete
-- CEP:FAILURE: The laws are hypotheses of the structure; no realization is claimed here.
-- CEP:ASSUMES: The tangent law is required for all rational arguments; the interface is silent on curvature, so no curvature theorem is claimed downstream.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
structure ExpSpec where
  e : Rat → Rat
  eZero : e 0 = 1
  eMono : ∀ a b, a ≤ b → e a ≤ e b
  eTangent : ∀ t, 1 + t ≤ e t

-- CEP:WHAT: The risk-sensitive exponential utility of one outcome: (1 - e(-lam * o)) / lam for the interface exponential.
-- CEP:WHY: design.md section 68.3 parameterizes utility curvature by the exponential family U_lam; defining it over the abstract carrier keeps the value exact in the interface sense and lets the sensitivity theorems below be kernel-checked without approximating an exponential by a floating-point number.
-- CEP:STATUS: complete
-- CEP:FAILURE: The division is meaningful only for a non-zero risk parameter; every consumer carries that hypothesis explicitly.
-- CEP:ASSUMES: The exponential carrier satisfies the interface laws.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def expUtility (spec : ExpSpec) (lam o : Rat) : Rat :=
  (1 - spec.e (- lam * o)) / lam

-- CEP:WHAT: The exponential utility is zero at the zero outcome.
-- CEP:WHY: The normalization anchor of the utility family: no outcome, no utility, following from the carrier's pinning at one.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a non-zero risk parameter, stated as an explicit hypothesis.
-- CEP:ASSUMES: The carrier satisfies eZero.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem expUtilityZero (spec : ExpSpec) (lam : Rat) (_hlam : lam ≠ 0) :
    expUtility spec lam 0 = 0 := by
  unfold expUtility
  rw [Rat.mul_zero, spec.eZero, Rat.sub_self, Rat.div_def, Rat.zero_mul]

-- CEP:WHAT: The exponential utility is monotone in the outcome for positive risk aversion.
-- CEP:WHY: design.md section 68.3's risk-sensitive family must respect the preference order: a better outcome cannot be worth less when the agent is risk-averse (positive lam); the proof chains multiplication monotonicity, negation order reversal, the carrier's monotonicity, and division monotonicity through a positive parameter.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a positive risk parameter, stated as an explicit hypothesis.
-- CEP:ASSUMES: The carrier satisfies eMono.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem expUtilityMono (spec : ExpSpec) (lam o1 o2 : Rat) (hlam : 0 < lam)
    (ho : o1 ≤ o2) :
    expUtility spec lam o1 ≤ expUtility spec lam o2 := by
  have hlamnonneg : 0 ≤ lam := Rat.le_of_lt hlam
  have hmul : lam * o1 ≤ lam * o2 := Rat.mul_le_mul_of_nonneg_left ho hlamnonneg
  have hneg : -lam * o2 ≤ -lam * o1 := by
    rw [Rat.neg_mul, Rat.neg_mul]
    exact Rat.neg_le_neg hmul
  have hE : spec.e (-lam * o2) ≤ spec.e (-lam * o1) := spec.eMono _ _ hneg
  have hnum : 1 - spec.e (-lam * o1) ≤ 1 - spec.e (-lam * o2) := by
    rw [Rat.sub_eq_add_neg, Rat.sub_eq_add_neg]
    exact Rat.add_le_add_left.mpr (Rat.neg_le_neg_iff.mpr hE)
  unfold expUtility
  rw [Rat.div_def, Rat.div_def]
  exact Rat.mul_le_mul_of_nonneg_right hnum (ratInvNonneg lam hlam)

-- CEP:WHAT: The exponential utility of a non-negative outcome is non-negative under positive risk aversion.
-- CEP:WHY: Sign sanity of the risk-sensitive family: a non-negative outcome cannot map to a negative utility when the parameter is positive; the proof pins the carrier value at or below one through the interface's monotonicity and zero pinning.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a positive risk parameter, stated as an explicit hypothesis.
-- CEP:ASSUMES: The carrier satisfies eZero and eMono.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem expUtilityNonnegOutcome (spec : ExpSpec) (lam o : Rat) (hlam : 0 < lam)
    (ho : 0 ≤ o) :
    0 ≤ expUtility spec lam o := by
  have hprod : 0 ≤ lam * o := Rat.mul_nonneg (Rat.le_of_lt hlam) ho
  have hneg : -lam * o ≤ 0 := by
    rw [Rat.neg_mul, ← Rat.neg_zero]
    exact Rat.neg_le_neg hprod
  have hE : spec.e (-lam * o) ≤ 1 := by
    rw [← spec.eZero]
    exact spec.eMono _ _ hneg
  have hnum : 0 ≤ 1 - spec.e (-lam * o) :=
    Rat.le_sub_iff.mpr (by rw [Rat.zero_add]; exact hE)
  unfold expUtility
  exact ratDivNonnegDist (1 - spec.e (-lam * o)) lam hnum hlam

-- CEP:WHAT: Under positive risk aversion the exponential utility of any outcome never exceeds the raw outcome.
-- CEP:WHY: The defining discounting property of the risk-averse exponential family: the curved utility lies below the identity utility; the proof is the carrier's tangent bound at the negated scaled outcome plus cancellation of the positive parameter, and the tangent bound carries no sign hypothesis so the conclusion needs none either.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a positive risk parameter, stated as an explicit hypothesis.
-- CEP:ASSUMES: The carrier satisfies eTangent.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem expUtilityLeOutcome (spec : ExpSpec) (lam o : Rat) (hlam : 0 < lam) :
    expUtility spec lam o ≤ o := by
  have hlamne : lam ≠ 0 := ratPosNe lam hlam
  have hT : 1 + -(lam * o) ≤ spec.e (-(lam * o)) := by
    have hraw := spec.eTangent (-lam * o)
    rw [Rat.neg_mul] at hraw
    exact hraw
  have h2 : 1 ≤ spec.e (-(lam * o)) + lam * o := by
    have hrw : (1 + -(lam * o)) + lam * o ≤ spec.e (-(lam * o)) + lam * o :=
      Rat.add_le_add_right.mpr hT
    rw [Rat.add_assoc, Rat.neg_add_cancel, Rat.add_zero] at hrw
    exact hrw
  have hnum : 1 - spec.e (-(lam * o)) ≤ lam * o := by
    have h3 : (1 - spec.e (-(lam * o))) + spec.e (-(lam * o))
        ≤ lam * o + spec.e (-(lam * o)) := by
      rw [Rat.sub_eq_add_neg, Rat.add_assoc, Rat.neg_add_cancel, Rat.add_zero,
        Rat.add_comm (lam * o) (spec.e (-(lam * o)))]
      exact h2
    exact Rat.add_le_add_right.mp h3
  have hkey : expUtility spec lam o * lam ≤ o * lam := by
    unfold expUtility
    rw [Rat.neg_mul, Rat.div_mul_cancel hlamne, Rat.mul_comm o lam]
    exact hnum
  exact Rat.le_of_mul_le_mul_right hkey hlam
