/- CEP:FILE: formal/PrnCore/Decision/ValueOfInformation.lean
CEP:WHAT: The value-of-information module of the PRN-Decision subsystem (design.md sections 68.4 to 68.6): the finite decision-information problem over a prior on observations and posterior conditional expected utilities, the information and no-information values, the non-negativity theorem for the expected value of information (the discrete averaging argument by hand), the zero-information equality case for an action that is optimal under every observation, the two-stage sequential decision problem with the backward-induction value dominating every strategy, the general finite-horizon sequential decision problem over an arbitrary state type whose backward-induction value both dominates every admissible strategy tree and is attained by one of them (the optimal policy, by construction from the arg-max witnesses), and the stopping rule whose acceptance condition proves a positive net value and rejects negative-value observations.
CEP:WHY: design.md section 68.6 requires the formal targets VOI non-negativity, backward-induction optimality over a finite sequential problem, and the never-accept-a-negative-observation stopping guarantee; proving them over exact rationals with the frozen Prob idiom makes the subsystem's acquisition kernel (E_f[max_a E[U|f,a]] - max_a E[U|a]) a kernel-checked inequality instead of a floating-point accident, and the averaging proof is exactly the discrete Jensen argument the design demands by hand.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every declaration is a definition or a complete proof; there is no failure path. Hypotheses (non-empty action lists, non-negative priors and transitions, membership of strategy actions) are explicit wherever consumed.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); PrnCore.Decision.ExpectedUtility (optimal-action existence and the rational sum helpers through PrnCore.Basic and PrnCore.Probability.Distribution) and PrnCore.Mathematics.Interval (the pairwise rational maximum with its order lemmas). Actions, observations, and states are finite lists; all masses and utilities are exact rationals.
CEP:COST: compile-time only; definitions evaluate through the Lean compiler with exact rational arithmetic, so runtime cost is irrelevant to correctness and not measured here.
CEP:EVIDENCE: lake build in CI and the per-module `lake env lean PrnCore/Decision/ValueOfInformation.lean` gate; zero sorry enforced by the FV gate grepping for sorry and native_decide.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Decision/ValueOfInformation.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: the Lean logical foundation only (propext, Classical.choice, Quot.sound); no compiler bridge axioms are added by this file's declarations, and native_decide is banned in this file and not used.
CEP:FV-REFINEMENT: the general finite-horizon problem is formalized with additive rational stage rewards and deterministic state transitions per action (total-reward form); discounted objectives, risk-sensitive sequential objectives, and infinite-horizon problems carry transition or utility structure this module does not assume and are left unclaimed rather than assumed.
-/

import PrnCore.Decision.ExpectedUtility
import PrnCore.Mathematics.Interval

/- Section 1: finite list maxima and monotone sums. -/

-- CEP:WHAT: The maximum of a finite list of rationals: the singleton is itself, and a longer list takes the pairwise maximum of the head with the maximum of the rest.
-- CEP:WHY: Both the information value (the maximum over actions of the posterior expected utility) and the no-information value (the maximum over actions of the prior expected utility) are maxima over finite action lists; the singleton base case keeps the order theorems true for negative-valued lists.
-- CEP:STATUS: complete
-- CEP:FAILURE: The empty list maps to the rational zero by totality; every theorem below that reads the maximum's order properties carries a non-empty hypothesis, so the degenerate base is never consumed.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def ratListMax : List Rat → Rat
  | [] => 0
  | [x] => x
  | x :: y :: ys => ratMax x (ratListMax (y :: ys))

-- CEP:WHAT: Every member of a finite rational list is bounded above by the list's maximum.
-- CEP:WHY: The pointwise comparison of a fixed action's posterior expected utility against the posterior maximum is exactly a membership-to-maximum bound.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratListMaxLeMem (l : List Rat) (x : Rat) (hx : x ∈ l) : x ≤ ratListMax l := by
  induction l with
  | nil => exact absurd hx (by simp)
  | cons head tail ih =>
    cases tail with
    | nil =>
      rw [ratListMax]
      have hxhead : x = head := List.mem_singleton.mp hx
      rw [hxhead]
      exact Rat.le_refl
    | cons y ys =>
      rw [ratListMax]
      rcases List.mem_cons.mp hx with hhead | htail
      · rw [hhead]
        exact ratMaxLeLeft _ _
      · exact Rat.le_trans (ih htail) (ratMaxLeRight _ _)

-- CEP:WHAT: If every member of a non-empty finite rational list is bounded above by a constant, the list's maximum is too.
-- CEP:WHY: The no-information value (a maximum over actions) is bounded above by the expected utility of the fixed no-information-optimal action through exactly this lemma applied to the action list's mapped utilities.
-- CEP:STATUS: complete
-- CEP:FAILURE: The non-empty hypothesis is explicit; the degenerate empty maximum is outside the lemma's claim.
-- CEP:ASSUMES: The list is finite and non-empty.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratListMaxLeAll (l : List Rat) (m : Rat) (h : l ≠ [])
    (hle : ∀ x ∈ l, x ≤ m) : ratListMax l ≤ m := by
  induction l with
  | nil => exact absurd rfl h
  | cons head tail ih =>
    cases tail with
    | nil =>
      rw [ratListMax]
      exact hle head List.mem_cons_self
    | cons y ys =>
      rw [ratListMax]
      have hhead : head ≤ m := hle head List.mem_cons_self
      have htailne : y :: ys ≠ [] := fun hnil => nomatch hnil
      have htailmax : ratListMax (y :: ys) ≤ m :=
        ih htailne (fun x hx => hle x (List.mem_cons_of_mem _ hx))
      show ratMax head (ratListMax (y :: ys)) ≤ m
      unfold ratMax
      by_cases hcmp : head ≤ ratListMax (y :: ys)
      · rw [ite_eq_left hcmp]
        exact htailmax
      · rw [ite_eq_right hcmp]
        exact hhead

-- CEP:WHAT: Mapping a non-empty finite list yields a non-empty list.
-- CEP:WHY: The list-maximum order lemmas are stated for non-empty lists; the action list's non-emptiness must survive the map into utilities.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite and non-empty.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem mapNeNil {α β : Type} (l : List α) (h : l ≠ []) (f : α → β) :
    l.map f ≠ [] := by
  intro hmap
  cases l with
  | nil => exact absurd rfl h
  | cons head tail =>
    rw [List.map_cons] at hmap
    nomatch hmap

-- CEP:WHAT: Pointwise domination of one summable function by another over a finite list dominates the map-sum.
-- CEP:WHY: The averaging argument of the value-of-information theorem lifts a pointwise posterior-expected-utility bound through a non-negative prior-weighted sum; this is the lifting lemma.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratSumLeOfPointwise {γ : Type} (l : List γ) (f g : γ → Rat)
    (h : ∀ x ∈ l, f x ≤ g x) : (l.map f).sum ≤ (l.map g).sum := by
  induction l with
  | nil => exact Rat.le_refl
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons]
    exact Rat.le_trans
      (Rat.add_le_add_right.mpr (h head List.mem_cons_self))
      (Rat.add_le_add_left.mpr (ih (fun x hx => h x (List.mem_cons_of_mem _ hx))))

/- Section 2: the decision-information problem and the value of information. -/

-- CEP:WHAT: A finite decision-information problem: a non-empty finite action list, a finite observation grid with a prior, and the posterior conditional expected utilities E[U | f, a] with prior non-negativity and normalization proofs.
-- CEP:WHY: design.md section 68.4 defines VOI over an information source F with observations f and actions a; carrying the conditional expected utilities as the primitive (with the prior over observations) is exactly the influence-diagram reading, and the law of total expectation is definitional in the marginal below.
-- CEP:STATUS: complete
-- CEP:FAILURE: The structure fields are proof-carrying: an ill-formed problem (negative or unnormalized prior) cannot be constructed.
-- CEP:ASSUMES: The action and observation lists are finite; the conditional utilities carry no sign constraint because decisions may face losses.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
structure DecisionInformation (α γ : Type) where
  actions : List α
  observations : List γ
  prior : γ → Rat
  priorNonneg : ∀ f, 0 ≤ prior f
  priorNormalized : (observations.map prior).sum = 1
  condEU : γ → α → Rat
  actionsNonempty : actions ≠ []

-- CEP:WHAT: The marginal (no-information) expected utility of an action: the prior-weighted sum of the conditional expected utilities, the law of total expectation.
-- CEP:WHY: The subtraction term max_a E[U|a] of design.md section 68.4 is the maximum of exactly this marginal; defining it as the prior-weighted sum makes the total-expectation identity definitional.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a pure finite sum.
-- CEP:ASSUMES: The observation grid is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def marginalEU {α γ : Type} (d : DecisionInformation α γ) (a : α) : Rat :=
  (d.observations.map (fun f => d.prior f * d.condEU f a)).sum

-- CEP:WHAT: The best posterior expected utility after one observation: the maximum over the action list of the conditional expected utility given that observation.
-- CEP:WHY: The inner maximum max_a E[U|f,a] of design.md section 68.4; the finite-list maximum over the action list.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The action list is finite (non-emptiness is carried by the structure for the order theorems).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def posteriorBestEU {α γ : Type} (d : DecisionInformation α γ) (f : γ) : Rat :=
  ratListMax (d.actions.map (d.condEU f))

-- CEP:WHAT: The expected value with information: the prior-weighted sum of the best posterior expected utilities.
-- CEP:WHY: The outer expectation E_f[max_a E[U|f,a]] of design.md section 68.4.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The observation grid is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def valueWithInformation {α γ : Type} (d : DecisionInformation α γ) : Rat :=
  (d.observations.map (fun f => d.prior f * posteriorBestEU d f)).sum

-- CEP:WHAT: The value without information: the maximum over the action list of the marginal expected utilities.
-- CEP:WHY: The subtraction term max_a E[U|a] of design.md section 68.4.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The action list is finite and non-empty.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def valueWithoutInformation {α γ : Type} (d : DecisionInformation α γ) : Rat :=
  ratListMax (d.actions.map (marginalEU d))

-- CEP:WHAT: The expected value of information: the value with information minus the value without.
-- CEP:WHY: design.md section 68.4's VOI(F) = E_f[max_a E[U|f,a]] - max_a E[U|a] as one definition.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; the non-negativity of this difference is a theorem, not an assumption.
-- CEP:ASSUMES: The problem structure's validity proofs.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def expectedValueOfInformation {α γ : Type} (d : DecisionInformation α γ) : Rat :=
  valueWithInformation d - valueWithoutInformation d

-- CEP:WHAT: The averaging inequality: the value without information is at most the value with information.
-- CEP:WHY: The hand proof of design.md section 68.6's VOI non-negativity: the no-information optimal action's marginal utility equals the prior-weighted sum of its conditional utilities, each conditional is bounded by the posterior maximum (a membership bound), and the non-negative prior weights lift the pointwise bound through the sum; this is the discrete Jensen/averaging argument.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The action list is non-empty (carried by the structure).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem valueWithoutLeValueWith {α γ : Type} (d : DecisionInformation α γ) :
    valueWithoutInformation d ≤ valueWithInformation d := by
  obtain ⟨astar, hmem, hbest⟩ := optimalActionExists d.actions d.actionsNonempty (marginalEU d)
  have hmapne : d.actions.map (marginalEU d) ≠ [] := mapNeNil d.actions d.actionsNonempty (marginalEU d)
  have h1 : valueWithoutInformation d ≤ marginalEU d astar :=
    ratListMaxLeAll _ _ hmapne (fun x hx => by
      rcases List.mem_map.mp hx with ⟨a, ha, hxa⟩
      rw [← hxa]
      exact hbest a ha)
  have h2 : marginalEU d astar ≤ valueWithInformation d := by
    unfold marginalEU valueWithInformation
    exact ratSumLeOfPointwise d.observations
      (fun f => d.prior f * d.condEU f astar)
      (fun f => d.prior f * posteriorBestEU d f)
      (fun f _ => Rat.mul_le_mul_of_nonneg_left
        (ratListMaxLeMem _ _ (List.mem_map.mpr ⟨astar, hmem, rfl⟩))
        (d.priorNonneg f))
  exact Rat.le_trans h1 h2

-- CEP:WHAT: The expected value of information is non-negative.
-- CEP:WHY: design.md section 68.6's formal target: acquiring information can never lower the achievable expected utility; the content is the averaging inequality above.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The problem structure's validity proofs.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem voiNonneg {α γ : Type} (d : DecisionInformation α γ) :
    0 ≤ expectedValueOfInformation d := by
  rw [expectedValueOfInformation]
  exact Rat.le_sub_iff.mpr (by rw [Rat.zero_add]; exact valueWithoutLeValueWith d)

-- CEP:WHAT: The equality case: if one action is posterior-optimal under every observation, the expected value of information is exactly zero.
-- CEP:WHY: The uninformative-observation edge of the non-negativity theorem: when no observation can change which action is best, information has no value; the proof pins the posterior maximum to that action's conditional utility and closes with antisymmetry against the averaging inequality.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The globally optimal action is a member of the action list.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem voiZeroOfGloballyOptimalAction {α γ : Type} (d : DecisionInformation α γ)
    (astar : α) (hmem : astar ∈ d.actions)
    (hopt : ∀ f ∈ d.observations, ∀ a ∈ d.actions, d.condEU f a ≤ d.condEU f astar) :
    expectedValueOfInformation d = 0 := by
  have hbest : ∀ f ∈ d.observations, posteriorBestEU d f = d.condEU f astar := by
    intro f hf
    have hmapne : d.actions.map (d.condEU f) ≠ [] :=
      mapNeNil d.actions d.actionsNonempty (d.condEU f)
    exact Rat.le_antisymm
      (ratListMaxLeAll _ _ hmapne (fun x hx => by
        rcases List.mem_map.mp hx with ⟨a, ha, hxa⟩
        rw [← hxa]
        exact hopt f hf a ha))
      (ratListMaxLeMem _ _ (List.mem_map.mpr ⟨astar, hmem, rfl⟩))
  have hEq : valueWithInformation d = marginalEU d astar := by
    unfold valueWithInformation marginalEU
    rw [ratSumCongr d.observations
      (fun f => d.prior f * posteriorBestEU d f)
      (fun f => d.prior f * d.condEU f astar)
      (fun f hf => by rw [hbest f hf])]
  have hge : marginalEU d astar ≤ valueWithoutInformation d :=
    ratListMaxLeMem _ _ (List.mem_map.mpr ⟨astar, hmem, rfl⟩)
  rw [← hEq] at hge
  have hEq2 : valueWithoutInformation d = valueWithInformation d :=
    Rat.le_antisymm (valueWithoutLeValueWith d) hge
  rw [expectedValueOfInformation, hEq2]
  exact Rat.sub_self

/- Section 3: two-stage backward induction. -/

-- CEP:WHAT: A finite two-stage sequential decision problem: a non-empty list of first-stage actions, a finite state grid, a non-empty list of second-stage actions, terminal utilities per state and second action, and a non-negative transition mass over the state grid per first action.
-- CEP:WHY: design.md section 68.6 requires backward induction over a finite sequential decision problem to yield an optimal policy; the two-stage finite form is the stated target and is the induction's base pattern for longer horizons.
-- CEP:STATUS: complete
-- CEP:FAILURE: The structure fields are proof-carrying: negative transition masses cannot be constructed.
-- CEP:ASSUMES: All grids are finite; the transition mass's normalization is not needed for the domination theorem and is therefore not carried.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
structure TwoStageProblem where
  firstActions : List Nat
  states : List Nat
  secondActions : List Nat
  terminalValue : Nat → Nat → Rat
  transition : Nat → Nat → Rat
  transitionNonneg : ∀ a1 s, 0 ≤ transition a1 s
  firstActionsNonempty : firstActions ≠ []
  secondActionsNonempty : secondActions ≠ []

-- CEP:WHAT: The second-stage (terminal-decision) value of a state: the maximum over second actions of the terminal utility in that state.
-- CEP:WHY: Backward induction starts at the horizon; this is the value function of the last decision stage.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The second action list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def secondStageValue (p : TwoStageProblem) (s : Nat) : Rat :=
  ratListMax (p.secondActions.map (fun a2 => p.terminalValue s a2))

-- CEP:WHAT: The first-stage value of a first action: the transition-weighted sum of the second-stage values it leads to.
-- CEP:WHY: The one-step-back value function of backward induction: choose a first action today, collect the expected continuation value of the second stage.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The state grid is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def firstStageValueOf (p : TwoStageProblem) (a1 : Nat) : Rat :=
  (p.states.map (fun s => p.transition a1 s * secondStageValue p s)).sum

-- CEP:WHAT: The backward-induction value of the problem: the maximum over first actions of the first-stage values.
-- CEP:WHY: The value of the greedy-from-the-back policy; the domination theorem below shows no strategy exceeds it.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The first action list is finite and non-empty.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def backwardValue (p : TwoStageProblem) : Rat :=
  ratListMax (p.firstActions.map (fun a1 => firstStageValueOf p a1))

-- CEP:WHAT: The value of one strategy (a first action plus a per-state second action choice): the transition-weighted sum of the terminal utilities it collects.
-- CEP:WHY: An arbitrary strategy is what backward induction must dominate; its value is the same expectation as the first-stage value but with arbitrary second actions instead of the per-state maxima.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The state grid is finite; the second-action function is a total function on states.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def strategyValue (p : TwoStageProblem) (a1 : Nat) (a2of : Nat → Nat) : Rat :=
  (p.states.map (fun s => p.transition a1 s * p.terminalValue s (a2of s))).sum

-- CEP:WHAT: Backward induction is optimal over the two-stage problem: every strategy's value is at most the backward-induction value.
-- CEP:WHY: design.md section 68.6's formal target that backward induction yields an optimal policy: the domination form states that the value computed from the back (per-state terminal maxima, then the max over first actions) bounds every possible strategy; the inner step is the membership bound, the lifting is the non-negative weighted sum, and the outer step is the membership bound again.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The first action is available and the second-action function only picks available second actions.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem backwardInductionDominates (p : TwoStageProblem) (a1 : Nat)
    (ha1 : a1 ∈ p.firstActions) (a2of : Nat → Nat)
    (ha2 : ∀ s ∈ p.states, a2of s ∈ p.secondActions) :
    strategyValue p a1 a2of ≤ backwardValue p := by
  have hinner : ∀ s ∈ p.states, p.terminalValue s (a2of s) ≤ secondStageValue p s :=
    fun s hs => ratListMaxLeMem _ _
      (List.mem_map.mpr ⟨a2of s, ha2 s hs, rfl⟩)
  have hlift : strategyValue p a1 a2of ≤ firstStageValueOf p a1 :=
    ratSumLeOfPointwise p.states
      (fun s => p.transition a1 s * p.terminalValue s (a2of s))
      (fun s => p.transition a1 s * secondStageValue p s)
      (fun s hs => Rat.mul_le_mul_of_nonneg_left (hinner s hs) (p.transitionNonneg a1 s))
  have houter : firstStageValueOf p a1 ≤ backwardValue p :=
    ratListMaxLeMem _ _ (List.mem_map.mpr ⟨a1, ha1, rfl⟩)
  exact Rat.le_trans hlift houter

/- Section 4: the stopping rule. -/

-- CEP:WHAT: The stopping rule's acceptance predicate: an observation is accepted only when its expected value of information strictly exceeds its cost.
-- CEP:WHY: design.md section 68.5's stopping question ("when to stop gathering information") is decided by the surplus of the value of information over the cost of obtaining it; the predicate is the design's halt condition EVI at most cost means stop.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The cost and the value are commensurable rationals in the same units.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def stoppingAccepts (evi cost : Rat) : Prop := cost < evi

-- CEP:WHAT: Every accepted observation has strictly positive net value.
-- CEP:WHY: The positive half of design.md section 68.6's stopping target: the rule never accepts a non-positive-value observation because acceptance is the strict inequality whose net value is exactly the difference.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem acceptedNetValuePositive (evi cost : Rat) (h : stoppingAccepts evi cost) :
    0 < evi - cost := by
  unfold stoppingAccepts at h
  exact (Rat.lt_iff_sub_pos cost evi).mp h

-- CEP:WHAT: An observation whose net value is negative is never accepted.
-- CEP:WHY: design.md section 68.6's formal stopping target: the rule that halts when the expected value of the next observation is at most its cost never accepts a negative-value observation.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem neverAcceptsNegativeNetValue (evi cost : Rat) (h : evi - cost < 0) :
    ¬ stoppingAccepts evi cost := by
  intro hacc
  unfold stoppingAccepts at hacc
  have hpos : 0 < evi - cost := (Rat.lt_iff_sub_pos cost evi).mp hacc
  have h1 : evi - cost ≤ 0 := Rat.le_of_lt h
  have h2 : 0 ≤ evi - cost := Rat.le_of_lt hpos
  have h3 : evi - cost = 0 := Rat.le_antisymm h1 h2
  rw [h3] at hpos
  exact Rat.lt_irrefl hpos

/- Section 5: the general finite-horizon sequential decision problem. -/

-- CEP:WHAT: One stage of a general finite-horizon sequential decision problem over an arbitrary state type: the state-dependent action list, the deterministic state transition per action, the immediate rational reward per state and action, and the action list's non-emptiness proof per state.
-- CEP:WHY: design.md section 68.6 states the backward-induction target for finite-horizon sequential decision problems generally, not only for two stages; a stage record parameterized by an abstract state type lets the horizon be any finite list of stages, each with its own action set, transition, and reward, while the state type stays abstract so the caller can encode histories in it.
-- CEP:STATUS: complete
-- CEP:FAILURE: The structure fields are proof-carrying: a stage whose action list is empty for some state cannot be constructed.
-- CEP:ASSUMES: The action list is finite for every state; actions are natural-number labels; states live in the caller's type.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
structure SeqStage (S : Type) where
  actions : S → List Nat
  next : S → Nat → S
  reward : S → Nat → Rat
  actionsNonempty : ∀ s, actions s ≠ []

-- CEP:WHAT: A strategy tree over the state type: halt, or a per-state action choice together with a continuation strategy per state and taken action.
-- CEP:WHY: Backward induction must be compared against arbitrary adaptive policies, and design.md section 68.2 lists sequential decision-making over such policies; the tree gives every history-dependent non-stationary policy a finite representation: the choice function selects the stage's action at the reached state and the continuation branch depends on both the state and the action taken.
-- CEP:STATUS: complete
-- CEP:FAILURE: A halt strategy at a live stage is inadmissible (the admissibility predicate is False there), so a strategy that proposes no action is never consumed by the theorems.
-- CEP:ASSUMES: The tree's depth is bounded by the stage list it is evaluated against; branches deeper than the horizon are ignored by the value recursion.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
inductive Strategy (S : Type) where
  | stop : Strategy S
  | step (choice : S → Nat) (cont : S → Nat → Strategy S) : Strategy S

-- CEP:WHAT: Strategy admissibility: along the path the strategy actually walks from the given state, every chosen action belongs to its stage's action list, and the continuation is admissible for the rest of the horizon.
-- CEP:WHY: The domination and attainment theorems quantify over admissible strategies; label choices outside the declared action sets are outside the problem and must not contaminate the backward-induction claim.
-- CEP:STATUS: complete
-- CEP:FAILURE: A halt strategy at a live stage makes the predicate False, so the hypothesis can never be satisfied for it.
-- CEP:ASSUMES: The stage list is finite; states outside the walked path are not constrained.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def strategyAdmissible {S : Type} : List (SeqStage S) → S → Strategy S → Prop
  | [], _, _ => True
  | _ :: _, _, .stop => False
  | st :: rest, s, .step choice cont =>
      choice s ∈ st.actions s ∧
        strategyAdmissible rest (st.next s (choice s)) (cont s (choice s))

-- CEP:WHAT: The value of a strategy tree from a state: the immediate reward of the action it chooses plus the value of the continuation strategy from the successor state, with a halt strategy at a live stage contributing the zero of the degenerate mismatch (never consumed under admissibility).
-- CEP:WHY: The quantity backward induction must dominate is the value of an arbitrary adaptive policy; the recursion mirrors the stage list exactly so the policy tree and the problem share one horizon, and the name distinguishes the general-horizon tree value from the two-stage strategyValue of Section 3.
-- CEP:STATUS: complete
-- CEP:FAILURE: none on admissible strategies; the zero of the mismatched halt case is outside the admissible domain.
-- CEP:ASSUMES: The stage list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def strategyTreeValue {S : Type} : List (SeqStage S) → S → Strategy S → Rat
  | [], _, _ => 0
  | _ :: _, _, .stop => 0
  | st :: rest, s, .step choice cont =>
      st.reward s (choice s) + strategyTreeValue rest (st.next s (choice s)) (cont s (choice s))

-- CEP:WHAT: The backward-induction value of a stage list from a state: the maximum over the stage's action list of the immediate reward plus the backward-induction value of the successor state, with the empty horizon worth zero.
-- CEP:WHY: design.md section 68.6's backward-induction operator for the general finite horizon: the value function is computed from the horizon backward, one stage at a time, by maximizing reward plus continuation over the declared per-state action list.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a pure finite recursion.
-- CEP:ASSUMES: The stage list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def inductionValue {S : Type} : List (SeqStage S) → S → Rat
  | [], _ => 0
  | st :: rest, s =>
      ratListMax ((st.actions s).map
        (fun a => st.reward s a + inductionValue rest (st.next s a)))

-- CEP:WHAT: Backward induction dominates every admissible strategy over the general finite-horizon problem: the value of any strategy from any state is at most the backward-induction value of the stage list from that state.
-- CEP:WHY: design.md section 68.6's formal target that backward induction over a finite-horizon sequential decision problem yields an optimal policy, domination half: the proof is the list induction lifting the per-stage membership bound (the chosen action's reward plus continuation is an element of the maximized list) through the admissibility hypothesis and the induction hypothesis on the continuation.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The strategy is admissible from the given state (its chosen actions belong to the declared action lists along the walked path).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem strategyTreeValueLeInduction {S : Type} (stages : List (SeqStage S)) :
    ∀ (s : S) (strat : Strategy S), strategyAdmissible stages s strat →
      strategyTreeValue stages s strat ≤ inductionValue stages s := by
  induction stages with
  | nil =>
      intro s strat _
      show (0 : Rat) ≤ 0
      exact Rat.le_refl
  | cons st rest ih =>
      intro s strat h
      cases strat with
      | stop =>
          have hfalse : strategyAdmissible (st :: rest) s Strategy.stop = False := rfl
          rw [hfalse] at h
          exact h.elim
      | step choice cont =>
          obtain ⟨hmem, hcont⟩ := h
          have h2 : strategyTreeValue rest (st.next s (choice s)) (cont s (choice s))
              ≤ inductionValue rest (st.next s (choice s)) :=
              ih (st.next s (choice s)) (cont s (choice s)) hcont
          have h3 : st.reward s (choice s) + inductionValue rest (st.next s (choice s))
              ≤ ratListMax ((st.actions s).map
                (fun a => st.reward s a + inductionValue rest (st.next s a))) :=
              ratListMaxLeMem _ _
                (List.mem_map.mpr ⟨choice s, hmem, rfl⟩)
          have h4 : strategyTreeValue (st :: rest) s (Strategy.step choice cont)
              = st.reward s (choice s)
                + strategyTreeValue rest (st.next s (choice s)) (cont s (choice s)) := rfl
          have h5 : inductionValue (st :: rest) s
              = ratListMax ((st.actions s).map
                (fun a => st.reward s a + inductionValue rest (st.next s a))) := rfl
          rw [h4, h5]
          exact Rat.le_trans (Rat.add_le_add_left.mpr h2) h3

-- CEP:WHAT: Backward induction is attained over the general finite-horizon problem: from any state there exists an admissible strategy whose value equals the backward-induction value of the stage list.
-- CEP:WHY: design.md section 68.6's formal target that backward induction yields an optimal policy, attainment half: the witness is built inductively from the per-state arg-max action (the optimalActionExists witness) and the continuation strategy of the successor state; the value closes by the antisymmetry of the two list-maximum bounds.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; the witness is constructed, not assumed.
-- CEP:ASSUMES: Every stage's action list is non-empty for every state (carried by the structure).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem existsOptimalStrategy {S : Type} (stages : List (SeqStage S)) (s0 : S) :
    ∃ strat : Strategy S, strategyAdmissible stages s0 strat ∧
      strategyTreeValue stages s0 strat = inductionValue stages s0 := by
  induction stages generalizing s0 with
  | nil =>
      refine ⟨Strategy.stop, trivial, ?_⟩
      rfl
  | cons st rest ih =>
      obtain ⟨a0, hmem, hbest⟩ :=
        optimalActionExists (st.actions s0) (st.actionsNonempty s0)
          (fun a => st.reward s0 a + inductionValue rest (st.next s0 a))
      obtain ⟨substrat, hadm, hval⟩ := ih (st.next s0 a0)
      refine ⟨Strategy.step (fun _ => a0) (fun _ _ => substrat), ⟨hmem, hadm⟩, ?_⟩
      have hstep : strategyTreeValue (st :: rest) s0
          (Strategy.step (fun _ => a0) (fun _ _ => substrat))
          = st.reward s0 a0 + strategyTreeValue rest (st.next s0 a0) substrat := rfl
      have hind : inductionValue (st :: rest) s0
          = ratListMax ((st.actions s0).map
            (fun a => st.reward s0 a + inductionValue rest (st.next s0 a))) := rfl
      rw [hstep, hind, hval]
      have hmapne : (st.actions s0).map
          (fun a => st.reward s0 a + inductionValue rest (st.next s0 a)) ≠ [] :=
        mapNeNil _ (st.actionsNonempty s0) _
      have hge : ∀ x ∈ (st.actions s0).map
          (fun a => st.reward s0 a + inductionValue rest (st.next s0 a)),
          x ≤ st.reward s0 a0 + inductionValue rest (st.next s0 a0) := by
        intro x hx
        rcases List.mem_map.mp hx with ⟨a, ha, hxa⟩
        rw [← hxa]
        exact hbest a ha
      exact Rat.le_antisymm
        (ratListMaxLeMem _ _ (List.mem_map.mpr ⟨a0, hmem, rfl⟩))
        (ratListMaxLeAll _ _ hmapne hge)