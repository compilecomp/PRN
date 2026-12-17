/- CEP:FILE: formal/PrnCore/Causal/SCM.lean
CEP:WHAT: Finite structural causal models over Nat-coded states (design.md section 67.3): per-variable exogenous noise laws and structural equations bundled as CausalVar, the causally ordered Scm with its parents-below-position validity predicate, the mechanism mass obtained by marginalizing each equation over its noise, the induced joint by the chain of mechanisms, graph surgery (interveneVar) with the truncated factorization theorems, the exogenous noise joint (enumeration, product mass, normalization), the deterministic forward simulation of the structural equations, and the counterfactual construction (abduction by conditioning the noise joint on the evidence event, action by interveneVar, prediction by the simulation mixture) with its normalization theorem.
CEP:WHY: design.md sections 67.4 and 67.5 require, on finite discrete structural causal models, that the induced joint distribution is normalized, that graph surgery (removing the intervened variable's equation and fixing its value) yields a normalized interventional distribution satisfying the truncated factorization, and that the counterfactual distribution obtained by abduction, action, and prediction is a normalized distribution; all three are proved here over exact rational arithmetic so every causal probability of the three levels of causation in the discrete core is decided symbolically rather than approximated.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every declaration in this file is a definition or a complete proof; there is no failure path. Mechanism rows require the proof-carrying rangeOk field (equation outputs stay inside the variable domain) and surgery requires the fixed value to lie inside the intervened variable's domain, both stated as explicit hypotheses or structure fields.
CEP:ASSUMES: Lean 4 core only (toolchain pinned as leanprover/lean4:v4.37.0); PrnCore.Basic supplies Prob, FiniteDistribution, the cartesian assignment enumeration, and the rational sum helpers, and PrnCore.Probability.Distribution supplies the conditioning machinery the abduction step reuses. Variables are ordered positionally so that every parent list contains only strictly earlier positions (the topological-order encoding of the causal directed acyclic graph); parent-value lookups therefore read the accumulated context of already evaluated variables. Noise laws are finite distributions over Nat-coded states; probabilities live in Rat because the target scope is the finite discrete core.
CEP:COST: compile-time only; definitions evaluate through the Lean compiler with rational arithmetic of unbounded precision, so runtime cost is irrelevant to correctness and not measured here.
CEP:EVIDENCE: lake build in CI (formal/); zero unproven obligations enforced by the FV gate grepping for sorry and by review of the emitted axioms.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:OPTIMAL: not applicable; definitional foundation, no performance claim.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Causal/SCM.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none; native_decide is banned in this file and not used.
CEP:FV-REFINEMENT: probabilities are rational and domains are finite; extending to continuous noise and real-valued equations is a documented future milestone requiring a real-number library.
-/

import PrnCore.Basic
import PrnCore.Probability.Distribution

/- Section 1: indicator sums and enumeration-sum helpers. -/

-- CEP:WHAT: The point indicator over Nat-coded states as an exact rational mass.
-- CEP:WHY: Mechanism masses and truncated factorizations are built from indicators; a named indicator keeps every proof about them a rewrite of one shared function.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def indNat (w v : Nat) : Rat := if w = v then 1 else 0

-- CEP:WHAT: The indicator is non-negative.
-- CEP:WHY: Non-negativity of every mass built from indicators.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem indNatNonneg (w v : Nat) : 0 ≤ indNat w v := by
  unfold indNat
  split
  · exact Rat.le_of_lt ratZeroLtOne
  · exact Rat.le_refl

-- CEP:WHAT: The indicator is symmetric.
-- CEP:WHY: Comparing a value against an equation output and an equation output against a value are the same statement; this is the symmetry used by the intervened-mechanism theorem.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem indNatComm (w v : Nat) : indNat w v = indNat v w := by
  unfold indNat
  by_cases h : w = v
  · rw [h]
  · have h2 : ¬ v = w := fun hc => h (hc.symm)
    rw [ite_eq_right h, ite_eq_right h2]

-- CEP:WHAT: The self indicator is one.
-- CEP:WHY: The truncated factorization drops the intervened factor by reducing the self indicator to the unit of the product.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem indNatSelf (w : Nat) : indNat w w = 1 := by
  unfold indNat
  rw [ite_eq_left rfl]

-- CEP:WHAT: The indicator of unequal states is zero.
-- CEP:WHY: Off-support assignments of intervened variables contribute zero mass; this is the zero used by that case split.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem indNatNe (w v : Nat) (h : ¬ w = v) : indNat w v = 0 := by
  unfold indNat
  rw [ite_eq_right h]

-- CEP:WHAT: Summing the indicator over the domain enumeration of a finite domain yields one exactly when the target state is in range, zero otherwise.
-- CEP:WHY: Every counting argument of the causal core (mechanism row normalization, the valueN part of assignment counting) reduces to this once-per-value count of the enumeration.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The domain is the value list valuesN d of the domain size d.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem valuesNIndicatorSum (d v : Nat) :
    ((valuesN d).map (fun w => indNat v w)).sum = if v < d then 1 else 0 := by
  induction d with
  | zero =>
    have hv : ¬ v < 0 := Nat.not_lt_zero v
    rw [valuesN, List.map_nil, List.sum_nil, ite_eq_right hv]
  | succ d ih =>
    rw [show valuesN (d + 1) = d :: valuesN d from rfl, List.map_cons, List.sum_cons, ih]
    by_cases hv : v = d
    · subst hv
      have hnd : ¬ v < v := Nat.lt_irrefl v
      rw [indNatSelf, ite_eq_right hnd, Rat.add_zero, ite_eq_left (Nat.lt_succ_self v)]
    · have hdv : ¬ v = d := hv
      rw [indNatNe v d hdv, Rat.zero_add]
      by_cases hlt : v < d
      · rw [ite_eq_left hlt, ite_eq_left (by omega : v < d + 1)]
      · rw [ite_eq_right hlt, ite_eq_right (by omega : ¬ v < d + 1)]

-- CEP:WHAT: The sum of an appended list is the sum of the parts.
-- CEP:WHY: FlatMap sums of enumerated domains decompose into append-shaped sums; this is the append step of that decomposition.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Both lists are finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratSumAppend (l1 l2 : List Rat) : (l1 ++ l2).sum = l1.sum + l2.sum := by
  induction l1 with
  | nil => rw [List.nil_append, List.sum_nil, Rat.zero_add]
  | cons h t ih => rw [List.cons_append, List.sum_cons, List.sum_cons, ih, Rat.add_assoc]

-- CEP:WHAT: Summing over a flatMap is the nested sum over the mapped images.
-- CEP:WHY: The assignment enumeration is a flatMap over the first domain's values; summing over it in block form is exactly this decomposition.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The lists are finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem flatMapSum {α β : Type} (l : List α) (g : α → List β) (F : β → Rat) :
    ((l.flatMap g).map F).sum = (l.map (fun v => ((g v).map F).sum)).sum := by
  induction l with
  | nil => rw [List.flatMap_nil, List.map_nil, List.sum_nil, List.map_nil, List.sum_nil]
  | cons h t ih =>
    rw [List.flatMap_cons, List.map_append, ratSumAppend, List.map_cons, List.sum_cons, ih]

-- CEP:WHAT: Summing a mapped image is summing the composed function.
-- CEP:WHY: The inner map of the assignment enumeration pairs each enumerated tail with a chosen first value; its sum must fold into one composed summand.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratSumMapMap {α β : Type} (l : List α) (h : α → β) (F : β → Rat) :
    ((l.map h).map F).sum = (l.map (fun x => F (h x))).sum := by
  induction l with
  | nil => rfl
  | cons a t ih =>
    rw [List.map_cons, List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, ih]

-- CEP:WHAT: Summing over the assignment enumeration of a nonempty domain is the nested sum over the first variable's values and the tails.
-- CEP:WHY: This is the block-slicing step of every normalization and marginalization over the cartesian assignment enumeration: the outer sum peels the first variable exactly once per enumerated assignment.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The domains are finite and positional.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem assignmentsSumCons (d : Nat) (ds : List Nat) (F : List Nat → Rat) :
    ((assignments (d :: ds)).map F).sum
      = ((valuesN d).map (fun val =>
          ((assignments ds).map (fun t => F (val :: t))).sum)).sum := by
  rw [assignments, flatMapSum]
  exact ratSumCongr (valuesN d) _ _ (fun val _ =>
    ratSumMapMap (assignments ds) (fun l => val :: l) F)

-- CEP:WHAT: Folding a constant left factor out of a finite map-sum.
-- CEP:WHY: Mechanism masses multiply the remaining chain factor; normalization pulls the per-value mechanism out of the tail sum.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem sumMulLeftConst {α : Type} (l : List α) (f : α → Rat) (c : Rat) :
    (l.map (fun x => c * f x)).sum = c * (l.map f).sum := by
  induction l with
  | nil => rw [List.map_nil, List.sum_nil, List.map_nil, List.sum_nil, Rat.mul_zero]
  | cons h t ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, ih, Rat.mul_add]

-- CEP:WHAT: Folding a constant right factor out of a finite map-sum.
-- CEP:WHY: Noise masses multiply per-value indicators; row normalization pulls the noise mass out of the value sum.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem sumMulRightConst {α : Type} (l : List α) (g : α → Rat) (c : Rat) :
    (l.map (fun x => g x * c)).sum = (l.map g).sum * c := by
  induction l with
  | nil => rw [List.map_nil, List.sum_nil, List.map_nil, List.sum_nil, Rat.zero_mul]
  | cons h t ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, ih, ← Rat.add_mul]

-- CEP:WHAT: Ordered addition is monotone in both arguments.
-- CEP:WHY: Pointwise bound summation for the identification intervals adds two inequalities term by term.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratAddLeAdd (a b c d : Rat) (h1 : a ≤ b) (h2 : c ≤ d) : a + c ≤ b + d := by
  have h3 : c + a ≤ c + b := Rat.add_le_add_left.mpr h1
  have h4 : c + b ≤ d + b := Rat.add_le_add_right.mpr h2
  calc a + c = c + a := Rat.add_comm a c
    _ ≤ c + b := h3
    _ ≤ d + b := h4
    _ = b + d := Rat.add_comm d b

-- CEP:WHAT: Pointwise order of summands gives order of map-sums.
-- CEP:WHY: The identification interval containment sums per-state bounds over the adjustment domain; this is the summation step of both endpoints.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratSumLeMap {α : Type} (l : List α) (f g : α → Rat) (h : ∀ x ∈ l, f x ≤ g x) :
    (l.map f).sum ≤ (l.map g).sum := by
  induction l with
  | nil => exact Rat.le_refl
  | cons a t ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons]
    exact ratAddLeAdd (f a) (g a) ((t.map f).sum) ((t.map g).sum)
      (h a List.mem_cons_self)
      (ih (fun x hx => h x (List.mem_cons_of_mem _ hx)))

-- CEP:WHAT: The length of a context grown by one fixed value.
-- CEP:WHY: The causal-order validity index of the remaining variables after one more variable is evaluated; the normalization induction moves from k to k + 1 through this count.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ctxsnocLength (ctx : List Nat) (x : Nat) : (ctx ++ [x]).length = ctx.length + 1 := by
  induction ctx with
  | nil => rfl
  | cons h t ih =>
    rw [List.cons_append, List.length_cons, ih]
    have hlen : (h :: t).length = t.length + 1 := rfl
    omega

-- CEP:WHAT: Every enumerated assignment has the length of its domain list.
-- CEP:WHY: Block splitting of causal queries matches enumerated pre-block contexts to their variable list; the length is the matching datum.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The domains are finite and positional.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem assignmentsLength : ∀ (ds : List Nat) (t : List Nat), t ∈ assignments ds →
    t.length = ds.length := by
  intro ds
  induction ds with
  | nil =>
    intro t ht
    cases t with
    | nil => rfl
    | cons h t => exact absurd ht (by simp [assignments])
  | cons d dstail ih =>
    intro t ht
    rw [assignments] at ht
    rcases List.mem_flatMap.mp ht with ⟨v, hv, hlist⟩
    rcases List.mem_map.mp hlist with ⟨t', ht', hdef⟩
    rw [← hdef]
    have hlen : (v :: t').length = t'.length + 1 := rfl
    have hds : (d :: dstail).length = dstail.length + 1 := rfl
    have hrest := ih t' ht'
    omega

/- Section 2: the structural causal variables and their mechanisms. -/

-- CEP:WHAT: One endogenous variable of a structural causal model: a finite domain, its parent positions, its exogenous noise law over Nat-coded states, its structural equation from parent values and noise to a value, and the proof that equation outputs stay in the domain for noise values in the law's support.
-- CEP:WHY: design.md section 67.3 defines a structural causal model as a list of variables each with an exogenous noise variable and a structural equation mapping the noise and the variable's parents to its value; bundling the range proof keeps every mechanism row a well-defined conditional on the finite domain.
-- CEP:STATUS: complete
-- CEP:FAILURE: The structure fields are proof-carrying: an ill-formed variable cannot be constructed.
-- CEP:ASSUMES: Parent positions refer to strictly earlier positions of the full variable list (the causal order); the noise domain enumerates the noise states.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; mechanism and joint theorems below.
structure CausalVar where
  domain : Nat
  parents : List Nat
  noise : FiniteDistribution Nat
  equation : List Nat → Nat → Nat
  rangeOk : ∀ pa u, u ∈ noise.domain → equation pa u < domain

-- CEP:WHAT: The mechanism mass of one value: the noise-weighted indicator that the structural equation maps the parent values and the noise state to that value.
-- CEP:WHY: Marginalizing the structural equation over the exogenous noise is exactly the conditional P(x_i = val | pa) of design.md section 67.3's factorization over the causal directed acyclic graph; mechanisms are the objects the truncated factorization multiplies and surgery removes.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The noise law is a well-formed finite distribution, carried by the structure.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; mechRowNormalized below.
def mechMass (v : CausalVar) (pa : List Nat) (val : Nat) : Prob :=
  (v.noise.domain.map (fun u => indNat (v.equation pa u) val * v.noise.mass u)).sum

-- CEP:WHAT: Mechanism mass is non-negative.
-- CEP:WHY: Level-2 correctness: every distribution built from mechanism products stays non-negative.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The noise law is non-negative, carried by the structure.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem mechMassNonneg (v : CausalVar) (pa : List Nat) (val : Nat) :
    0 ≤ mechMass v pa val := by
  unfold mechMass
  apply ratSumNonneg
  intro y hy
  rcases List.mem_map.mp hy with ⟨u, _, hdef⟩
  rw [← hdef]
  exact Rat.mul_nonneg (indNatNonneg (v.equation pa u) val) (v.noise.nonneg u)

-- CEP:WHAT: THE mechanism row normalization theorem: summing the mechanism mass over the variable's domain yields one, for every parent value list.
-- CEP:WHY: design.md section 67.4's truncated factorization is a product of mechanism rows over all un-intervened variables; its renormalization and the induced joint's normalization both bottom out in this row theorem. The proof swaps the value and noise sums, folds the noise mass out of the value sum, uses the once-per-value count (valuesNIndicatorSum) with the rangeOk field, and finishes with the noise law's normalization.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires equation outputs in the domain, carried by the rangeOk field of the structure.
-- CEP:ASSUMES: The noise law is normalized, carried by the structure.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem mechRowNormalized (v : CausalVar) (pa : List Nat) :
    ((valuesN v.domain).map (fun val => mechMass v pa val)).sum = 1 := by
  unfold mechMass
  rw [sumSwap (valuesN v.domain) v.noise.domain
      (fun val u => indNat (v.equation pa u) val * v.noise.mass u)]
  have hinner : ∀ u ∈ v.noise.domain,
      ((valuesN v.domain).map (fun val => indNat (v.equation pa u) val * v.noise.mass u)).sum
        = v.noise.mass u := by
    intro u hu
    rw [sumMulRightConst, valuesNIndicatorSum, ite_eq_left (v.rangeOk pa u hu), Rat.one_mul]
  rw [ratSumCongr v.noise.domain _ _ hinner]
  exact v.noise.normalized

/- Section 3: the ordered structural causal model and its induced joint. -/

-- CEP:WHAT: The parent values of one variable read from an already evaluated context.
-- CEP:WHY: In the causal order every parent position is strictly earlier than the variable itself, so parent values are exactly the corresponding entries of the context of evaluated variables.
-- CEP:STATUS: complete
-- CEP:FAILURE: Out-of-range parent positions read the default zero through List.getD; the parentsBelow validity predicate excludes this for well-formed models.
-- CEP:ASSUMES: Parent positions are within the context for well-formed models.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def parentVals (a : List Nat) (ps : List Nat) : List Nat := ps.map (fun p => a.getD p 0)

-- CEP:WHAT: The domain sizes of a variable list, positionally aligned.
-- CEP:WHY: The assignment enumeration of the induced joint consumes exactly these domain sizes.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def domainsOf (vs : List CausalVar) : List Nat := vs.map (fun v => v.domain)

-- CEP:WHAT: The domain-size list of a variable list has the same length as the variable list.
-- CEP:WHY: The counterfactual count over the domain enumeration needs the simulated assignment's length stated over the domain list; this transfers the variable-list length into the domain-list length.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem domainsOfLength (vs : List CausalVar) : (domainsOf vs).length = vs.length :=
  List.length_map _

-- CEP:WHAT: The causal-order validity predicate: every variable at position k has parents strictly below k.
-- CEP:WHY: This is the finite encoding of the causal directed acyclic graph over the positional variable list (design.md section 67.3): acyclicity and the parent-before-child order in one inductive predicate.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Positions are the list positions.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def parentsBelow (k : Nat) : List CausalVar → Prop
  | [] => True
  | v :: vs => (∀ p ∈ v.parents, p < k) ∧ parentsBelow (k + 1) vs

-- CEP:WHAT: The joint mass of the remaining variables given the already evaluated context and the tail of their values: the product of mechanism masses along the causal order, with malformed (length-mismatched) tails carrying zero mass.
-- CEP:WHY: This is the induced joint distribution of the structural causal model written along its causal order (design.md section 67.3: the joint factorizes over the causal directed acyclic graph); the context threading makes every parent lookup read already fixed values, which is what makes the normalization proof a plain induction.
-- CEP:STATUS: complete
-- CEP:FAILURE: Tails shorter or longer than the remaining variable list carry zero mass; the induced distribution's domain enumerates exactly the matched lengths.
-- CEP:ASSUMES: The context holds the values of all strictly earlier positions.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; jointSumAux and the surgery theorems below.
def jointMass : List CausalVar → List Nat → List Nat → Prob
  | [], _, [] => 1
  | [], _, _ :: _ => 0
  | _ :: _, _, [] => 0
  | v :: vs, ctx, xv :: rest =>
      mechMass v (parentVals ctx v.parents) xv * jointMass vs (ctx ++ [xv]) rest

-- CEP:WHAT: The recursion equation of the joint at a consumed variable.
-- CEP:WHY: Every proof about the joint unfolds this one step; isolating it keeps the equation available as a rewrite.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem jointMass_cons (v : CausalVar) (vs : List CausalVar) (ctx : List Nat) (xv : Nat)
    (rest : List Nat) :
    jointMass (v :: vs) ctx (xv :: rest)
      = mechMass v (parentVals ctx v.parents) xv * jointMass vs (ctx ++ [xv]) rest := rfl

-- CEP:WHAT: The empty joint of no remaining variables at the empty tail.
-- CEP:WHY: The base case of the joint recursion, exposed as a rewrite.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem jointMass_nil_nil (ctx : List Nat) : jointMass [] ctx [] = 1 := rfl

-- CEP:WHAT: The joint of no remaining variables at a nonempty tail is zero.
-- CEP:WHY: The malformed-tail case of the joint recursion.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem jointMass_nil_cons (ctx : List Nat) (xv : Nat) (rest : List Nat) :
    jointMass [] ctx (xv :: rest) = 0 := rfl

-- CEP:WHAT: The joint of remaining variables at an empty tail is zero.
-- CEP:WHY: The malformed-tail case of the joint recursion.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem jointMass_cons_nil (v : CausalVar) (vs : List CausalVar) (ctx : List Nat) :
    jointMass (v :: vs) ctx [] = 0 := rfl

-- CEP:WHAT: The joint mass is non-negative for every context and tail.
-- CEP:WHY: The induced and interventional distributions must carry non-negative mass (Level 2 of the design's distribution contract).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem jointMassNonneg : ∀ (vs : List CausalVar) (ctx : List Nat) (t : List Nat),
    0 ≤ jointMass vs ctx t := by
  intro vs
  induction vs with
  | nil =>
    intro ctx t
    cases t with
    | nil => rw [jointMass_nil_nil]; exact Rat.le_refl
    | cons xv rest => rw [jointMass_nil_cons]; exact Rat.le_refl
  | cons v vs ih =>
    intro ctx t
    cases t with
    | nil => rw [jointMass_cons_nil]; exact Rat.le_refl
    | cons xv rest =>
      rw [jointMass_cons]
      exact Rat.mul_nonneg (mechMassNonneg v (parentVals ctx v.parents) xv)
        (ih (ctx ++ [xv]) rest)

-- CEP:WHAT: THE normalization core: summing the joint mass over the assignment enumeration of the remaining variables yields one, for every already evaluated context, under the causal-order validity of the remaining variables.
-- CEP:WHY: This is the chain-rule normalization of the factorization over the causal directed acyclic graph, proved by induction along the causal order: the enumeration peels one variable, the mechanism row normalizes over that variable's domain (mechRowNormalized), and the induction runs on the grown context whose length matches the validity index.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The causal-order validity predicate holds at the context length.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem jointSumAux : ∀ (vs : List CausalVar) (ctx : List Nat),
    parentsBelow ctx.length vs →
    ((assignments (domainsOf vs)).map (fun t => jointMass vs ctx t)).sum = 1 := by
  intro vs
  induction vs with
  | nil =>
    intro ctx _
    rw [show domainsOf [] = [] from rfl, assignments, List.map_cons, List.map_nil,
      List.sum_cons, List.sum_nil, jointMass_nil_nil, Rat.add_zero]
  | cons v vs ih =>
    intro ctx hok
    have hpair : (∀ p ∈ v.parents, p < ctx.length) ∧ parentsBelow (ctx.length + 1) vs := hok
    rw [show domainsOf (v :: vs) = v.domain :: domainsOf vs from rfl, assignmentsSumCons]
    rw [ratSumCongr (valuesN v.domain) _ _ (fun val _ => by
      rw [ratSumCongr (assignments (domainsOf vs)) _ _ (fun t _ => jointMass_cons v vs ctx val t),
        sumMulLeftConst,
        ih (ctx ++ [val]) (by rw [ctxsnocLength]; exact hpair.2), Rat.mul_one])]
    exact mechRowNormalized v (parentVals ctx v.parents)

-- CEP:WHAT: The structural causal model: the ordered variable list with its causal-order validity proof.
-- CEP:WHY: design.md section 67.3's structural causal model over finite variables: a list of variables each with an exogenous noise variable and a structural equation, whose induced joint factorizes over the causal directed acyclic graph; the validity proof is the finite form of the directed-acyclic requirement.
-- CEP:STATUS: complete
-- CEP:FAILURE: The structure fields are proof-carrying: an ill-ordered model cannot be constructed.
-- CEP:ASSUMES: Positions follow the causal order (parents strictly earlier).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; scmJointNormalized below.
structure Scm where
  vars : List CausalVar
  causal : parentsBelow 0 vars

-- CEP:WHAT: THE induced joint normalization theorem: summing the joint mass over all assignments of the model's domains yields one.
-- CEP:WHY: design.md section 67.5's first formal target: the joint distribution induced by the structural causal model over the finite variables is a normalized distribution.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The model is causally ordered, carried by the structure.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem scmJointNormalized (scm : Scm) :
    ((assignments (domainsOf scm.vars)).map (fun t => jointMass scm.vars [] t)).sum = 1 :=
  jointSumAux scm.vars [] scm.causal

-- CEP:WHAT: THE induced joint distribution of the structural causal model as a proof-carrying FiniteDistribution over the assignment enumeration.
-- CEP:WHY: Bundles the induced mass with its non-negativity and exact normalization so the causal layer composes with the probability module's conditioning machinery.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The model is causally ordered, carried by the structure.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def inducedDist (scm : Scm) : FiniteDistribution (List Nat) where
  domain := assignments (domainsOf scm.vars)
  mass := fun t => jointMass scm.vars [] t
  nonneg := fun t => jointMassNonneg scm.vars [] t
  normalized := scmJointNormalized scm

/- Section 4: graph surgery and the truncated factorization. -/

-- CEP:WHAT: The intervened variable: the same domain, parents, and noise law, with the structural equation replaced by the constant fixed value.
-- CEP:WHY: design.md section 67.4's graph surgery on the structural form: removing the intervened variable's equation and fixing its value; the constant equation is the surgery's finite encoding and the parents field keeps the validity predicate transferable.
-- CEP:STATUS: complete
-- CEP:FAILURE: Construction requires the fixed value inside the variable's domain, stated as an explicit hypothesis feeding the range proof.
-- CEP:ASSUMES: The fixed value is a state of the intervened variable.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; mechIntervenedEq and surgeryJointNormalized below.
def interveneVar (v : CausalVar) (fixed : Nat) (hfix : fixed < v.domain) : CausalVar where
  domain := v.domain
  parents := v.parents
  noise := v.noise
  equation := fun _ _ => fixed
  rangeOk := fun _ _ _ => hfix

-- CEP:WHAT: The intervened variable's mechanism is the point indicator of the fixed value.
-- CEP:WHY: Removing the equation's noise dependence makes the mechanism a point mass; this is the per-value content of surgery that the truncated factorization theorem consumes.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The fixed value is in the domain, carried by the hypothesis.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem mechIntervenedEq (v : CausalVar) (fixed : Nat) (hfix : fixed < v.domain)
    (pa : List Nat) (val : Nat) :
    mechMass (interveneVar v fixed hfix) pa val = indNat val fixed := by
  have hunfold : mechMass (interveneVar v fixed hfix) pa val
      = (v.noise.domain.map (fun u => indNat fixed val * v.noise.mass u)).sum := rfl
  rw [hunfold, sumMulLeftConst, v.noise.normalized, Rat.mul_one, indNatComm]

-- CEP:WHAT: Splitting the causal-order validity of an appended variable list.
-- CEP:WHY: Surgery reassembles variable lists around an intervened middle; the append split and rejoin are the transfer steps of that validity.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The lists are finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem parentsBelowAppendL : ∀ (k : Nat) (l1 l2 : List CausalVar),
    parentsBelow k (l1 ++ l2) → parentsBelow k l1 ∧ parentsBelow (k + l1.length) l2 := by
  intro k l1
  induction l1 generalizing k with
  | nil =>
    intro l2 h
    exact ⟨True.intro, by rw [show ([] : List CausalVar).length = 0 from rfl, Nat.add_zero]; exact h⟩
  | cons v rest ih =>
    intro l2 h
    have hpair : (∀ p ∈ v.parents, p < k) ∧ parentsBelow (k + 1) (rest ++ l2) := h
    have hrest := ih (k + 1) l2 hpair.2
    refine ⟨⟨hpair.1, hrest.1⟩, ?_⟩
    have hlen : (v :: rest).length = rest.length + 1 := rfl
    show parentsBelow (k + (v :: rest).length) l2
    rw [hlen]
    have harith : k + (rest.length + 1) = (k + 1) + rest.length := by omega
    rw [harith]
    exact hrest.2

-- CEP:WHAT: Rejoining the causal-order validity of an appended variable list.
-- CEP:WHY: The reverse transfer of the append split; surgery's reassembled list needs the validity of its parts rejoined.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The lists are finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem parentsBelowAppendR : ∀ (k : Nat) (l1 l2 : List CausalVar),
    parentsBelow k l1 → parentsBelow (k + l1.length) l2 → parentsBelow k (l1 ++ l2) := by
  intro k l1
  induction l1 generalizing k with
  | nil =>
    intro l2 _ h2
    exact h2
  | cons v rest ih =>
    intro l2 h1 h2
    have hpair : (∀ p ∈ v.parents, p < k) ∧ parentsBelow (k + 1) rest := h1
    have hlen : (v :: rest).length = rest.length + 1 := rfl
    have harith : k + (rest.length + 1) = (k + 1) + rest.length := by omega
    rw [hlen, harith] at h2
    exact ⟨hpair.1, ih (k + 1) l2 hpair.2 h2⟩

-- CEP:WHAT: The causal-order validity survives graph surgery at the middle position: intervening one variable (equation replaced by a constant, parents unchanged) preserves the parents-below-position predicate.
-- CEP:WHY: The interventional distribution must be the joint of a well-formed structural causal model; the transfer of the validity predicate is what makes the surgery a model and not an arbitrary list edit.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The original list is causally ordered; the fixed value is in the intervened variable's domain.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem surgeryCausalValid (pre : List CausalVar) (w : CausalVar) (post : List CausalVar)
    (fixed : Nat) (hfix : fixed < w.domain)
    (h : parentsBelow 0 (pre ++ (w :: post))) :
    parentsBelow 0 (pre ++ (interveneVar w fixed hfix :: post)) := by
  have hsplitL := parentsBelowAppendL 0 pre (w :: post) h
  have hnorm : 0 + pre.length = pre.length := Nat.zero_add pre.length
  rw [hnorm] at hsplitL
  have hpair : (∀ p ∈ w.parents, p < pre.length) ∧ parentsBelow (pre.length + 1) post :=
    hsplitL.2
  have hmid0 : ∀ p ∈ (interveneVar w fixed hfix).parents, p < 0 + pre.length := by
    intro p hp
    have h1 := hpair.1 p hp
    omega
  have hpair2 : parentsBelow ((0 + pre.length) + 1) post := by
    rw [show (0 + pre.length) + 1 = pre.length + 1 from by omega]
    exact hpair.2
  exact parentsBelowAppendR 0 pre (interveneVar w fixed hfix :: post)
    hsplitL.1 ⟨hmid0, hpair2⟩

-- CEP:WHAT: Rearranging a four-fold rational product: a * (b * c * d) equals a * b * c * d.
-- CEP:WHY: The middle-split joint factors out as a three-fold product on both sides of the equation in different association orders; this is the reassociation step of that split.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratMul4Shuffle (a b c d : Rat) : a * (b * c * d) = a * b * c * d := by
  rw [← Rat.mul_assoc a (b * c) d, ← Rat.mul_assoc a b c]

-- CEP:WHAT: Splitting the joint mass at the middle position of an ordered variable list: the mass of pre, the intervened middle mechanism, and the post tail factor out as a three-fold product.
-- CEP:WHY: Surgery and backdoor identification both need the joint at a middle split; the proof is an induction on the pre block along the causal order.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the pre-block assignment length to match the pre-block variable count, stated as an explicit hypothesis.
-- CEP:ASSUMES: The lists are positional and causally ordered for well-formed models.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem jointMassSplit : ∀ (pre : List CausalVar) (w : CausalVar) (post : List CausalVar)
    (ctx : List Nat) (z : List Nat) (xv : Nat) (s : List Nat), z.length = pre.length →
    jointMass (pre ++ (w :: post)) ctx (z ++ xv :: s)
      = jointMass pre ctx z * mechMass w (parentVals (ctx ++ z) w.parents) xv
        * jointMass post (ctx ++ z ++ [xv]) s := by
  intro pre
  induction pre with
  | nil =>
    intro w post ctx z xv s hz
    have hznil : z = [] := by
      cases z with
      | nil => rfl
      | cons zh zt => exact absurd hz (by simp [List.length_cons])
    rw [hznil, List.nil_append, List.nil_append, List.append_nil]
    rw [jointMass_cons w post ctx xv s, jointMass_nil_nil, Rat.one_mul]
  | cons v rest ih =>
    intro w post ctx z xv s hz
    cases z with
    | nil => exact absurd hz (by simp [List.length_cons])
    | cons zv zt =>
      have hlen : (zv :: zt).length = zt.length + 1 := rfl
      have hlen2 : (v :: rest).length = rest.length + 1 := rfl
      have hzt : zt.length = rest.length := by omega
      have hassoc1 : (v :: rest) ++ (w :: post) = v :: (rest ++ (w :: post)) := rfl
      have hctx1 : (ctx ++ [zv]) ++ zt = ctx ++ (zv :: zt) := by
        rw [List.append_assoc, List.cons_append, List.nil_append]
      rw [hassoc1, List.cons_append,
        jointMass_cons v (rest ++ (w :: post)) ctx zv (zt ++ (xv :: s)),
        ih w post (ctx ++ [zv]) zt xv s hzt, hctx1,
        jointMass_cons v rest ctx zv zt]
      exact ratMul4Shuffle _ _ _ _

-- CEP:WHAT: THE truncated factorization theorem: the surgery joint at an assignment with the intervened value fixed equals the product of the un-intervened mechanisms alone, with the fixed value flowing into the post-block context.
-- CEP:WHY: design.md section 67.4: removing the incoming edges of the intervened variables and renormalizing yields the interventional distribution; the mass-level content is that the intervened variable's factor disappears from the product (its mechanism was the point indicator) while its fixed value conditions all later mechanisms. The proof is the middle split plus the point-mass mechanism of interveneVar.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the fixed value inside the intervened variable's domain and the pre-block assignment length matching, both stated as explicit hypotheses.
-- CEP:ASSUMES: The pre-block assignment enumerates the pre-block variables.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem truncatedFactorizationMass (pre : List CausalVar) (w : CausalVar) (post : List CausalVar)
    (fixed : Nat) (hfix : fixed < w.domain) (z s : List Nat) (hz : z.length = pre.length) :
    jointMass (pre ++ (interveneVar w fixed hfix :: post)) [] (z ++ fixed :: s)
      = jointMass pre [] z * jointMass post (z ++ [fixed]) s := by
  have hsplit := jointMassSplit pre (interveneVar w fixed hfix) post [] z fixed s hz
  rw [hsplit, List.nil_append,
    mechIntervenedEq w fixed hfix (parentVals z (interveneVar w fixed hfix).parents) fixed,
    indNatSelf, Rat.mul_one]

-- CEP:WHAT: The surgery model: the ordered variable list with the intervened middle variable and its transferred causal-order proof.
-- CEP:WHY: Bundles the surgery construction into an Scm so the general normalization theorem applies to it directly.
-- CEP:STATUS: complete
-- CEP:FAILURE: Construction requires the fixed value inside the intervened variable's domain.
-- CEP:ASSUMES: The original variable list is causally ordered.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; surgeryJointNormalized below.
def surgeryScm (pre : List CausalVar) (w : CausalVar) (post : List CausalVar)
    (fixed : Nat) (hfix : fixed < w.domain) (h : parentsBelow 0 (pre ++ (w :: post))) :
    Scm where
  vars := pre ++ (interveneVar w fixed hfix :: post)
  causal := surgeryCausalValid pre w post fixed hfix h

-- CEP:WHAT: THE interventional normalization theorem: the joint of the surgery model sums to one over its assignment enumeration.
-- CEP:WHY: design.md section 67.5's first formal target on interventions: graph surgery (removing the intervened variable's equation and fixing its value) yields a normalized interventional distribution; this is the general induced-joint normalization applied to the surgery model, whose middle mechanism is the point indicator of the fixed value.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the fixed value inside the intervened variable's domain.
-- CEP:ASSUMES: The original variable list is causally ordered.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem surgeryJointNormalized (pre : List CausalVar) (w : CausalVar) (post : List CausalVar)
    (fixed : Nat) (hfix : fixed < w.domain) (h : parentsBelow 0 (pre ++ (w :: post))) :
    ((assignments (domainsOf (pre ++ (interveneVar w fixed hfix :: post)))).map
      (fun t => jointMass (pre ++ (interveneVar w fixed hfix :: post)) [] t)).sum = 1 :=
  jointSumAux (pre ++ (interveneVar w fixed hfix :: post)) []
    (surgeryCausalValid pre w post fixed hfix h)

-- CEP:WHAT: THE interventional distribution of graph surgery as a proof-carrying FiniteDistribution over the assignment enumeration.
-- CEP:WHY: design.md section 67.5's interventional distribution in the same proof-carrying form as the induced joint, so identification statements can condition on it.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The original variable list is causally ordered and the fixed value is in the domain.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def surgeryDist (pre : List CausalVar) (w : CausalVar) (post : List CausalVar)
    (fixed : Nat) (hfix : fixed < w.domain) (h : parentsBelow 0 (pre ++ (w :: post))) :
    FiniteDistribution (List Nat) where
  domain := assignments (domainsOf (pre ++ (interveneVar w fixed hfix :: post)))
  mass := fun t => jointMass (pre ++ (interveneVar w fixed hfix :: post)) [] t
  nonneg := fun t => jointMassNonneg (pre ++ (interveneVar w fixed hfix :: post)) [] t
  normalized := surgeryJointNormalized pre w post fixed hfix h

/- Section 5: counterfactuals by abduction, action, and prediction (design.md section 67.1 Level 3). -/

-- CEP:WHAT: The list indicator: the exact rational mass of the point event that two value lists are equal, defined as the per-position product of the Nat indicators.
-- CEP:WHY: The counterfactual prediction step deterministically maps each exogenous noise assignment to one endogenous assignment, so its mixture is built from point indicators over lists; the recursive product form makes the head equation a definitional rewrite.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def indList : List Nat → List Nat → Rat
  | [], [] => 1
  | [], _ :: _ => 0
  | _ :: _, [] => 0
  | w :: ws, t :: ts => indNat w t * indList ws ts

-- CEP:WHAT: The head equation of the list indicator: the indicator of a cons against a cons is the head indicator times the tail indicator.
-- CEP:WHY: The assignment-indicator count and the counterfactual mixture both peel assignments headwise; the definitional equation is exposed as a rewrite.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem indListCons (a : Nat) (w : List Nat) (b : Nat) (t : List Nat) :
    indList (a :: w) (b :: t) = indNat a b * indList w t := rfl

-- CEP:WHAT: The list indicator is non-negative.
-- CEP:WHY: Every distribution built from point indicators over lists stays non-negative.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem indListNonneg : ∀ (w t : List Nat), 0 ≤ indList w t := by
  intro w
  induction w with
  | nil =>
    intro t
    cases t with
    | nil =>
      have hz : indList [] [] = 1 := rfl
      rw [hz]
      exact Rat.le_of_lt ratZeroLtOne
    | cons x xs =>
      have hz : indList [] (x :: xs) = 0 := rfl
      rw [hz]
      exact Rat.le_refl
  | cons a wt ih =>
    intro t
    cases t with
    | nil =>
      have hz : indList (a :: wt) [] = 0 := rfl
      rw [hz]
      exact Rat.le_refl
    | cons b ts =>
      rw [indListCons]
      exact Rat.mul_nonneg (indNatNonneg a b) (ih ts)

-- CEP:WHAT: Distributing a finite map-sum over a pointwise addition.
-- CEP:WHY: The double-sum commutation of the counterfactual mixture splits the per-noise sums termwise; the addition interchange law is the only arithmetic content.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratSumAddSplit {α : Type} (l : List α) (p q : α → Rat) :
    (l.map (fun x => p x + q x)).sum = (l.map p).sum + (l.map q).sum := by
  induction l with
  | nil =>
    rw [List.map_nil, List.sum_nil, List.map_nil, List.sum_nil, List.map_nil, List.sum_nil,
      Rat.add_zero]
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, List.map_cons,
      List.sum_cons, ih]
    exact ratAddInterchange (p head) (q head) (tail.map p).sum (tail.map q).sum

-- CEP:WHAT: A finite map of zeros sums to zero, over any element type.
-- CEP:WHY: The empty-list side of the general sum swap collapses the inner map to a zero map; this is its sum for arbitrary (non-rational) element lists.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratMapZeroSum {α : Type} (l : List α) : (l.map (fun _ => (0 : Rat))).sum = 0 := by
  induction l with
  | nil => rw [List.map_nil, List.sum_nil]
  | cons head tail ih => rw [List.map_cons, List.sum_cons, ih, Rat.add_zero]

-- CEP:WHAT: Double sums over two finite lists commute.
-- CEP:WHY: The counterfactual mixture normalizes by swapping the endogenous assignment sum with the exogenous noise sum; this is the general-list swap the mixture theorem uses.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Both lists are finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratSumSwapGen {α β : Type} (lα : List α) (lβ : List β) (f : α → β → Rat) :
    (lβ.map (fun b => (lα.map (fun a => f a b)).sum)).sum
      = (lα.map (fun a => (lβ.map (fun b => f a b)).sum)).sum := by
  induction lβ with
  | nil =>
    rw [List.map_nil, List.sum_nil]
    rw [ratSumCongr lα (fun a => (([] : List β).map (fun b => f a b)).sum)
      (fun _ => 0) (fun a _ => by rw [List.map_nil, List.sum_nil])]
    exact (ratMapZeroSum lα).symm
  | cons b bs ih =>
    rw [List.map_cons, List.sum_cons, ih]
    rw [ratSumCongr lα (fun a => ((b :: bs).map (fun b' => f a b')).sum)
      (fun a => f a b + ((bs.map (fun b' => f a b')).sum))
      (fun a _ => by rw [List.map_cons, List.sum_cons])]
    rw [ratSumAddSplit]

-- CEP:WHAT: THE assignment indicator count: summing the list indicator of one fixed in-range assignment over the cartesian enumeration of the domain sizes yields exactly one.
-- CEP:WHY: The counterfactual prediction step deterministically maps each exogenous noise assignment to one in-range endogenous assignment; this count is what makes the simulation mixture a normalized distribution (design.md section 67.5's third formal target).
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the assignment's length to match the domain list and every position to be in range, both stated as explicit hypotheses.
-- CEP:ASSUMES: The enumeration is the cartesian assignments of the domain sizes.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem assignmentsIndicatorSum : ∀ (ds : List Nat) (w : List Nat),
    w.length = ds.length → (∀ i, i < ds.length → w.getD i 0 < ds.getD i 0) →
    ((assignments ds).map (fun t => indList w t)).sum = 1 := by
  intro ds
  induction ds with
  | nil =>
    intro w hlen _
    have hnil : w = [] := by
      cases w with
      | nil => rfl
      | cons x xs => exact absurd hlen (by simp [List.length_cons])
    rw [hnil]
    rw [assignments, List.map_cons, List.sum_cons, List.map_nil, List.sum_nil, Rat.add_zero]
    rfl
  | cons d dstail ih =>
    intro w hlen hrange
    cases w with
    | nil => exact absurd hlen (by simp [List.length_cons])
    | cons w0 wt =>
      have hlen' : wt.length = dstail.length := by
        have h1 : (w0 :: wt).length = wt.length + 1 := rfl
        have h2 : (d :: dstail).length = dstail.length + 1 := rfl
        omega
      have hr' : ∀ i, i < dstail.length → wt.getD i 0 < dstail.getD i 0 := by
        intro i hi
        have hpos : i + 1 < (d :: dstail).length := by
          have h2 : (d :: dstail).length = dstail.length + 1 := rfl
          omega
        have h := hrange (i + 1) hpos
        have h1 : (w0 :: wt).getD (i + 1) 0 = wt.getD i 0 := rfl
        have h2 : (d :: dstail).getD (i + 1) 0 = dstail.getD i 0 := rfl
        rw [h1, h2] at h
        exact h
      have h0lt : w0 < d := by
        have hpos : 0 < (d :: dstail).length := by
          have h2 : (d :: dstail).length = dstail.length + 1 := rfl
          omega
        have h := hrange 0 hpos
        have h1 : (w0 :: wt).getD 0 0 = w0 := rfl
        have h2 : (d :: dstail).getD 0 0 = d := rfl
        rw [h1, h2] at h
        exact h
      rw [assignmentsSumCons]
      rw [ratSumCongr (valuesN d) _ _ (fun val _ => by
        rw [ratSumCongr (assignments dstail) _ _
            (fun t _ => indListCons w0 wt val t),
          sumMulLeftConst, ih wt hlen' hr', Rat.mul_one])]
      rw [valuesNIndicatorSum d w0, ite_eq_left h0lt]

-- CEP:WHAT: The sound noise-assignment predicate: the assignment's head lies in the head variable's noise domain and its tail is sound for the remaining variables.
-- CEP:WHY: The forward simulation and the counterfactual mixture theorems consume noise values headwise; the recursive predicate is the finite form of that positional alignment.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The noise domains are finite lists.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def noiseAssignment : List CausalVar → List Nat → Prop
  | [], [] => True
  | [], _ :: _ => False
  | _ :: _, [] => False
  | v :: vs, u :: rest => u ∈ v.noise.domain ∧ noiseAssignment vs rest

-- CEP:WHAT: The deterministic forward simulation: each variable's value is its structural equation applied to the parent values read from the already simulated context and the noise value consumed headwise.
-- CEP:WHY: design.md section 67.3's structural equations define the model as the deterministic map from exogenous noise assignments to endogenous assignments; the counterfactual prediction step is exactly this map on the acted model.
-- CEP:STATUS: complete
-- CEP:FAILURE: A noise assignment shorter than the variable list truncates the simulation; the sound-assignment predicate excludes this for well-formed inputs.
-- CEP:ASSUMES: The noise assignment aligns positionally with the variable list.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; simulateLengthEq and simulateRange below.
def simulate : List CausalVar → List Nat → List Nat → List Nat
  | [], _, _ => []
  | v :: vs, u :: rest, ctx =>
      v.equation (parentVals ctx v.parents) u
        :: simulate vs rest (ctx ++ [v.equation (parentVals ctx v.parents) u])
  | _ :: _, [], _ => []

-- CEP:WHAT: The simulation of no variables is the empty assignment.
-- CEP:WHY: The base case of the simulation recursion, exposed as a rewrite.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem simulateNil (u ctx : List Nat) : simulate [] u ctx = [] := rfl

-- CEP:WHAT: The recursion equation of the simulation at a consumed variable and noise value.
-- CEP:WHY: Every proof about the simulation unfolds this one step; exposing it keeps the equation term available as a definitional rewrite.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem simulateConsCons (v : CausalVar) (vs : List CausalVar) (u : Nat) (rest ctx : List Nat) :
    simulate (v :: vs) (u :: rest) ctx
      = v.equation (parentVals ctx v.parents) u
        :: simulate vs rest (ctx ++ [v.equation (parentVals ctx v.parents) u]) := rfl

-- CEP:WHAT: The simulation of a sound noise assignment has the length of the variable list.
-- CEP:WHY: The assignment-indicator count over the domain enumeration requires the simulated assignment to match the enumeration's length.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a sound noise assignment, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem simulateLengthEq : ∀ (vs : List CausalVar) (u : List Nat) (ctx : List Nat),
    noiseAssignment vs u → (simulate vs u ctx).length = vs.length := by
  intro vs
  induction vs with
  | nil =>
    intro u ctx _
    rw [simulateNil]
    rfl
  | cons v vs' ih =>
    intro u ctx hnoise
    cases u with
    | nil => exact False.elim hnoise
    | cons u0 rest =>
      have hpair : u0 ∈ v.noise.domain ∧ noiseAssignment vs' rest := hnoise
      rw [simulateConsCons]
      have h1 : (v.equation (parentVals ctx v.parents) u0
          :: simulate vs' rest (ctx ++ [v.equation (parentVals ctx v.parents) u0])).length
          = (simulate vs' rest (ctx ++ [v.equation (parentVals ctx v.parents) u0])).length + 1 :=
        rfl
      have h2 : (v :: vs').length = vs'.length + 1 := rfl
      have h3 := ih rest (ctx ++ [v.equation (parentVals ctx v.parents) u0]) hpair.2
      omega

-- CEP:WHAT: Every position of the simulation of a sound noise assignment lies inside the corresponding variable's domain.
-- CEP:WHY: The assignment-indicator count over the domain enumeration requires every simulated value to be in range; the range proof is the equation's rangeOk field applied per consumed noise value.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a sound noise assignment, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem simulateRange : ∀ (vs : List CausalVar) (u : List Nat) (ctx : List Nat),
    noiseAssignment vs u → ∀ i, i < vs.length →
    (simulate vs u ctx).getD i 0 < (domainsOf vs).getD i 0 := by
  intro vs
  induction vs with
  | nil =>
    intro u ctx _ i hi
    have h0 : List.length ([] : List CausalVar) = 0 := rfl
    exact absurd hi (by omega)
  | cons v vs' ih =>
    intro u ctx hnoise i hi
    cases u with
    | nil => exact False.elim hnoise
    | cons u0 rest =>
      have hpair : u0 ∈ v.noise.domain ∧ noiseAssignment vs' rest := hnoise
      rw [simulateConsCons]
      show (v.equation (parentVals ctx v.parents) u0
          :: simulate vs' rest (ctx ++ [v.equation (parentVals ctx v.parents) u0])).getD i 0
          < (v.domain :: domainsOf vs').getD i 0
      cases i with
      | zero =>
        have hz : (v.equation (parentVals ctx v.parents) u0
            :: simulate vs' rest (ctx ++ [v.equation (parentVals ctx v.parents) u0])).getD 0 0
            = v.equation (parentVals ctx v.parents) u0 := rfl
        have hd : (v.domain :: domainsOf vs').getD 0 0 = v.domain := rfl
        rw [hz, hd]
        exact v.rangeOk (parentVals ctx v.parents) u0 hpair.1
      | succ i' =>
        have hs : (v.equation (parentVals ctx v.parents) u0
            :: simulate vs' rest (ctx ++ [v.equation (parentVals ctx v.parents) u0])).getD
            (i' + 1) 0
            = (simulate vs' rest (ctx ++ [v.equation (parentVals ctx v.parents) u0])).getD i' 0 :=
          rfl
        have hd : (v.domain :: domainsOf vs').getD (i' + 1) 0 = (domainsOf vs').getD i' 0 := rfl
        rw [hs, hd]
        have hl : (v :: vs').length = vs'.length + 1 := rfl
        have hi' : i' < vs'.length := by omega
        exact ih rest (ctx ++ [v.equation (parentVals ctx v.parents) u0]) hpair.2 i' hi'

-- CEP:WHAT: The cartesian enumeration of the exogenous noise assignments: every combination of one noise state per variable, in causal order.
-- CEP:WHY: The abduction step conditions a joint distribution over exactly this enumeration; it is the noise-space counterpart of the endogenous assignments enumeration.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The noise domains are finite lists.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; noiseAssignmentsSound below.
def noiseAssignments : List CausalVar → List (List Nat)
  | [] => [[]]
  | v :: vs => v.noise.domain.flatMap (fun u => (noiseAssignments vs).map (fun r => u :: r))

-- CEP:WHAT: The enumeration equations of the noise assignments.
-- CEP:WHY: The noise joint normalization proof unfolds the enumeration through these definitional equations.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem noiseAssignmentsNil : noiseAssignments [] = [[]] := rfl

-- CEP:WHAT: The cons equation of the noise assignment enumeration.
-- CEP:WHY: The noise joint normalization proof unfolds the enumeration through this definitional equation.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem noiseAssignmentsCons (v : CausalVar) (vs : List CausalVar) :
    noiseAssignments (v :: vs)
      = v.noise.domain.flatMap (fun u => (noiseAssignments vs).map (fun r => u :: r)) := rfl

-- CEP:WHAT: The joint mass of one noise assignment: the product of the per-variable noise masses.
-- CEP:WHY: design.md section 67.3 gives each endogenous variable one exogenous noise variable, so the exogenous noises are jointly independent and their joint is this product; it is the prior the abduction step conditions.
-- CEP:STATUS: complete
-- CEP:FAILURE: A noise assignment shorter or longer than the variable list carries zero mass.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; noiseJointNormalized below.
def noiseMass : List CausalVar → List Nat → Rat
  | [], _ => 1
  | _ :: _, [] => 0
  | v :: vs, u :: rest => v.noise.mass u * noiseMass vs rest

-- CEP:WHAT: The cons equation of the noise joint mass.
-- CEP:WHY: The noise joint normalization proof unfolds the mass through this definitional equation.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem noiseMassConsCons (v : CausalVar) (vs : List CausalVar) (u0 : Nat) (rest : List Nat) :
    noiseMass (v :: vs) (u0 :: rest) = v.noise.mass u0 * noiseMass vs rest := rfl

-- CEP:WHAT: Every enumerated noise assignment is sound: its head lies in the head variable's noise domain and its tail is sound for the remaining variables.
-- CEP:WHY: The simulation theorems consume exactly this soundness; proving it for the enumeration is what licenses them for the abduced posterior's domain.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem noiseAssignmentsSound : ∀ (vs : List CausalVar) (u : List Nat),
    u ∈ noiseAssignments vs → noiseAssignment vs u := by
  intro vs
  induction vs with
  | nil =>
    intro u hu
    rw [noiseAssignmentsNil] at hu
    have hnil : u = [] := by
      cases u with
      | nil => rfl
      | cons x xs => exact absurd hu (by simp)
    rw [hnil]
    exact True.intro
  | cons v vs' ih =>
    intro u hu
    rw [noiseAssignmentsCons] at hu
    rcases List.mem_flatMap.mp hu with ⟨u0, hu0, hlist⟩
    rcases List.mem_map.mp hlist with ⟨r, hr, hdef⟩
    have hpair : u0 ∈ v.noise.domain ∧ noiseAssignment vs' r :=
      ⟨hu0, ih r hr⟩
    rw [← hdef]
    exact hpair

-- CEP:WHAT: The noise joint mass is non-negative for every noise assignment.
-- CEP:WHY: The noise joint is a distribution; its non-negativity is the nonneg field of the noise distribution below.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The noise laws are non-negative, carried by the structures.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem noiseMassNonneg : ∀ (vs : List CausalVar) (u : List Nat), 0 ≤ noiseMass vs u := by
  intro vs
  induction vs with
  | nil =>
    intro u
    have hz : noiseMass [] u = 1 := rfl
    rw [hz]
    exact Rat.le_of_lt ratZeroLtOne
  | cons v vs' ih =>
    intro u
    cases u with
    | nil =>
      have hz : noiseMass (v :: vs') [] = 0 := rfl
      rw [hz]
      exact Rat.le_refl
    | cons u0 rest =>
      have hz : noiseMass (v :: vs') (u0 :: rest) = v.noise.mass u0 * noiseMass vs' rest := rfl
      rw [hz]
      exact Rat.mul_nonneg (v.noise.nonneg u0) (ih rest)

-- CEP:WHAT: THE noise joint normalization: the noise masses over the noise-assignment enumeration sum to one.
-- CEP:WHY: The exogenous noises are jointly independent and individually normalized, so their product mixture sums to one; this is the prior the abduction step conditions (the abduction half of design.md section 67.5's counterfactual target).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The noise laws are normalized, carried by the structures.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem noiseJointNormalized : ∀ (vs : List CausalVar),
    ((noiseAssignments vs).map (noiseMass vs)).sum = 1 := by
  intro vs
  induction vs with
  | nil =>
    rw [noiseAssignmentsNil, List.map_cons, List.sum_cons, List.map_nil, List.sum_nil]
    rw [Rat.add_zero]
    rfl
  | cons v vs' ih =>
    rw [noiseAssignmentsCons, flatMapSum]
    rw [ratSumCongr v.noise.domain _ _ (fun u0 _ => by
      rw [ratSumMapMap,
        ratSumCongr (noiseAssignments vs') _ _
          (fun r _ => noiseMassConsCons v vs' u0 r),
        sumMulLeftConst,
        ratSumCongr (noiseAssignments vs') (fun r => noiseMass vs' r) (noiseMass vs')
          (fun r _ => rfl),
        ih, Rat.mul_one])]
    exact v.noise.normalized

-- CEP:WHAT: The exogenous noise joint as a proof-carrying finite distribution over the noise-assignment enumeration.
-- CEP:WHY: design.md section 67.1's Level 3 abduction conditions this distribution on the evidence event; bundling the joint with its non-negativity and normalization lets the probability module's conditioning machinery run on it directly.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The noise laws are well-formed, carried by the structures.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def noiseDist (vs : List CausalVar) : FiniteDistribution (List Nat) where
  domain := noiseAssignments vs
  mass := noiseMass vs
  nonneg := fun u => noiseMassNonneg vs u
  normalized := noiseJointNormalized vs

-- CEP:WHAT: THE counterfactual mass of one endogenous assignment: the abduced posterior's mixture of the point indicators of the acted model's forward simulations.
-- CEP:WHY: design.md section 67.1's Level 3 quantity: each abduced noise assignment contributes its posterior mass times the indicator of the deterministic simulation outcome; summing over the posterior domain is the prediction step's mixture.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The posterior domain enumerates sound noise assignments of the acted variable list.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; counterfactualNormalized below.
def counterfactualMass (ivs : List CausalVar) (post : FiniteDistribution (List Nat))
    (t : List Nat) : Rat :=
  ((post.domain).map (fun u => post.mass u * indList (simulate ivs u []) t)).sum

-- CEP:WHAT: The counterfactual mass is non-negative.
-- CEP:WHY: The counterfactual distribution's nonneg field.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem counterfactualMassNonneg (ivs : List CausalVar) (post : FiniteDistribution (List Nat))
    (t : List Nat) : 0 ≤ counterfactualMass ivs post t := by
  unfold counterfactualMass
  apply ratSumNonneg
  intro w hw
  rcases List.mem_map.mp hw with ⟨u, _, hdef⟩
  rw [← hdef]
  exact Rat.mul_nonneg (post.nonneg u) (indListNonneg (simulate ivs u []) t)

-- CEP:WHAT: THE counterfactual normalization: the mixture of the acted model's forward simulations over any normalized posterior of sound noise assignments sums to one over the endogenous assignment enumeration.
-- CEP:WHY: design.md section 67.5's third formal target: the counterfactual distribution obtained by abduction, action, and prediction is a normalized distribution. The proof swaps the endogenous and exogenous sums, factors each posterior mass out, and applies the assignment-indicator count to the in-range simulation.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires every posterior-domain noise assignment to be sound for the acted variable list, stated as an explicit hypothesis.
-- CEP:ASSUMES: The posterior is normalized, carried by the structure.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem counterfactualNormalized (ivs : List CausalVar) (post : FiniteDistribution (List Nat))
    (hnoise : ∀ u ∈ post.domain, noiseAssignment ivs u) :
    ((assignments (domainsOf ivs)).map (counterfactualMass ivs post)).sum = 1 := by
  show ((assignments (domainsOf ivs)).map (fun t =>
    ((post.domain).map (fun u => post.mass u * indList (simulate ivs u []) t)).sum)).sum = 1
  rw [ratSumSwapGen (post.domain) (assignments (domainsOf ivs))
    (fun u t => post.mass u * indList (simulate ivs u []) t)]
  rw [ratSumCongr (post.domain) _ _ (fun u hu => by
    have hcount : ((assignments (domainsOf ivs)).map
      (fun t => indList (simulate ivs u []) t)).sum = 1 :=
      assignmentsIndicatorSum (domainsOf ivs) (simulate ivs u [])
        (by rw [domainsOfLength ivs]; exact simulateLengthEq ivs u [] (hnoise u hu))
        (by rw [domainsOfLength ivs]; exact simulateRange ivs u [] (hnoise u hu))
    rw [sumMulLeftConst, hcount, Rat.mul_one])]
  exact post.normalized

-- CEP:WHAT: THE counterfactual distribution: the acted model's forward-simulation mixture over the abduced posterior, bundled with its non-negativity and normalization as a proof-carrying finite distribution over the endogenous assignment enumeration.
-- CEP:WHY: design.md section 67.5's third formal target states the counterfactual distribution obtained by abduction, action, and prediction is normalized; this bundles the prediction-step mass with its proofs so the causal layer composes with the probability module's conditioning machinery.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires every posterior-domain noise assignment to be sound for the acted variable list, stated as an explicit hypothesis of the normalized field.
-- CEP:ASSUMES: The posterior is a finite distribution over sound noise assignments.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def counterfactualDist (ivs : List CausalVar) (post : FiniteDistribution (List Nat))
    (hnoise : ∀ u ∈ post.domain, noiseAssignment ivs u) : FiniteDistribution (List Nat) where
  domain := assignments (domainsOf ivs)
  mass := counterfactualMass ivs post
  nonneg := fun t => counterfactualMassNonneg ivs post t
  normalized := counterfactualNormalized ivs post hnoise

-- CEP:WHAT: The sound-noise predicate survives graph surgery: intervening one variable (its equation replaced by the constant fixed value, its noise law untouched) preserves the headwise alignment of noise assignments.
-- CEP:WHY: The counterfactual pipeline runs abduction on the original model's noise joint and prediction on the acted model; this transfer is what licenses the acted model's simulation on the abduced posterior.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The surgery keeps the noise law, by the definition of interveneVar.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem surgeryNoiseAssignment : ∀ (pre : List CausalVar) (w : CausalVar) (post : List CausalVar)
    (fixed : Nat) (hfix : fixed < w.domain) (u : List Nat),
    noiseAssignment (pre ++ (w :: post)) u →
    noiseAssignment (pre ++ (interveneVar w fixed hfix :: post)) u := by
  intro pre
  induction pre with
  | nil =>
    intro w post fixed hfix u h
    cases u with
    | nil => exact False.elim h
    | cons u0 rest =>
      have hpair : u0 ∈ w.noise.domain ∧ noiseAssignment post rest := h
      exact ⟨hpair.1, hpair.2⟩
  | cons v pre' ih =>
    intro w post fixed hfix u h
    cases u with
    | nil => exact False.elim h
    | cons u0 rest =>
      have hpair : u0 ∈ v.noise.domain ∧ noiseAssignment (pre' ++ (w :: post)) rest := h
      exact ⟨hpair.1, ih w post fixed hfix rest hpair.2⟩

-- CEP:WHAT: Every noise assignment in the abduced posterior's domain is sound for the original variable list.
-- CEP:WHY: The abduction conditions the noise joint, whose domain is exactly the noise-assignment enumeration; this carries the enumeration's soundness into the conditioned domain.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The evidence event has positive mass under the noise joint, stated as an explicit hypothesis.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem abducedNoiseAssignment (vs : List CausalVar) (e : List Nat → Bool)
    (hpos : 0 < marginalMass (noiseDist vs) e) (u : List Nat)
    (hu : u ∈ (condDist (noiseDist vs) e hpos).domain) : noiseAssignment vs u := by
  have hfilter : u ∈ (noiseDist vs).domain.filter e := hu
  have hdom : u ∈ (noiseDist vs).domain := (List.mem_filter.mp hfilter).1
  have henum : u ∈ noiseAssignments vs := hdom
  exact noiseAssignmentsSound vs u henum

-- CEP:WHAT: The endogenous evidence event of the Level 3 counterfactual query: a noise assignment passes exactly when the original model's forward simulation reproduces the observed endogenous assignment.
-- CEP:WHY: design.md section 67.1 states the counterfactual as P(Y_x | X=x', Y=y'): the conditioning evidence is the observed endogenous assignment, and abduction conditions the noise joint on the simulations that reproduce it; this predicate is the bridge from endogenous evidence to the noise event.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The observed assignment has the model's length for meaningful evidence.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; counterfactualSurgeryNormalized below.
def evidenceMatches (vs : List CausalVar) (obs : List Nat) : List Nat → Bool :=
  fun u => decide (simulate vs u [] = obs)

-- CEP:WHAT: THE three-step counterfactual pipeline theorem: for the original model, an endogenous evidence assignment with positive mass, and the surgery fixing the intervened variable, the counterfactual distribution over the acted model's assignments (abduction on the noise joint, action by interveneVar, prediction by the simulation mixture) is normalized.
-- CEP:WHY: design.md section 67.5's third formal target in its full three-step form: the abducted posterior (conditioning by the evidence event), the acted variable list (graph surgery), and the prediction mixture combine into a normalized distribution over the endogenous enumeration.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the evidence to have positive mass under the noise joint, stated as an explicit hypothesis; outside it the counterfactual is not claimed.
-- CEP:ASSUMES: The fixed value is inside the intervened variable's domain.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem counterfactualSurgeryNormalized (pre : List CausalVar) (w : CausalVar)
    (post : List CausalVar) (fixed : Nat) (hfix : fixed < w.domain) (obs : List Nat)
    (hpos : 0 < marginalMass (noiseDist (pre ++ (w :: post)))
      (evidenceMatches (pre ++ (w :: post)) obs)) :
    ((assignments (domainsOf (pre ++ (interveneVar w fixed hfix :: post)))).map
      (counterfactualMass (pre ++ (interveneVar w fixed hfix :: post))
        (condDist (noiseDist (pre ++ (w :: post)))
          (evidenceMatches (pre ++ (w :: post)) obs) hpos))).sum = 1 := by
  apply counterfactualNormalized
  intro u hu
  apply surgeryNoiseAssignment pre w post fixed hfix u
  exact abducedNoiseAssignment (pre ++ (w :: post))
    (evidenceMatches (pre ++ (w :: post)) obs) hpos u hu
