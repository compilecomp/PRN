/- CEP:FILE: formal/PrnCore/Causal/Identification.lean
CEP:WHAT: Causal identification over finite structural causal models (design.md section 67.4): the three-block causal query (pre-treatment confounder block, treatment, post-treatment outcome block), the observational block marginals of its joint, the interventional true effect P(Y = y | do(X = x)), the backdoor adjustment theorem (the adjustment formula equals the interventional distribution when the backdoor conditions hold over the finite structures), and the Manski-style identification interval whose endpoints contain the true effect when the effect is not identified.
CEP:WHY: design.md sections 67.4 and 67.5 require, on finite discrete structural causal models, that the truncated factorization equals the backdoor adjustment formula when the backdoor conditions hold, that a transformation applied outside its stated conditions is a failure rather than a shortcut, and that an unidentified effect returns an identification interval with sound endpoints; all three are proved here over exact rational arithmetic.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every division is by an observational mass and carries its positivity as an explicit hypothesis of the backdoor theorem; conditioning on a zero-mass stratum is not claimed. The bound theorems divide by nothing and need no positivity. No target was dropped or weakened.
CEP:ASSUMES: Lean 4 core only; PrnCore.Causal.SCM supplies the structural variables, mechanisms, joints, surgery, and the truncated factorization, and PrnCore.Probability.Distribution supplies the rational division and filter-sum helpers. The causal query is ordered (pre block strictly before the treatment, post block strictly after), which is the finite form of the backdoor conditions: the pre-treatment block contains no descendants of the treatment and blocks every backdoor path in the ordered representation. The backdoor adjustment theorem additionally requires positive stratum mass P(x, z) for every enumerated pre-block context, stated as an explicit hypothesis; without it the effect is only partially identified and the bound theorems apply.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:OPTIMAL: not applicable; definitional foundation, no performance claim.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Causal/Identification.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none; native_decide is banned in this file and not used.
-/

import PrnCore.Causal.SCM
import PrnCore.Probability.Distribution

/- Section 1: the division cancellation helper. -/

-- CEP:WHAT: Cancelling a common left factor under exact rational division: (a * b) / a = b for nonzero a.
-- CEP:WHY: The backdoor adjustment rewrites the stratum-conditional observational mass quotient into the post-block event mass; this cancellation is the algebraic step that only positivity licenses.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a nonzero divisor, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratMulDivCancelLeft (a b : Rat) (ha : a ≠ 0) : a * b / a = b := by
  rw [Rat.div_def, Rat.mul_comm a b, Rat.mul_assoc, Rat.mul_inv_cancel a ha, Rat.mul_one]

/- Section 2: the causal query and its block validity. -/

-- CEP:WHAT: A causal identification query over an ordered structural causal model: the pre-treatment block (all confounders and ancestors of the treatment), the treatment variable, the post-treatment block (the outcome and its descendants), and the causal-order proof of the concatenated variable list.
-- CEP:WHY: design.md section 67.4 treats identification as a transformation with stated conditions; the three-block split is the finite form of those conditions: the pre block precedes the treatment (so it contains no descendants of the treatment) and carries every backdoor path's blocking variables in the ordered representation, and the post block carries the outcome mechanisms the interventional marginal sums over.
-- CEP:STATUS: complete
-- CEP:FAILURE: The structure fields are proof-carrying: a query whose variable blocks are not causally ordered cannot be constructed.
-- CEP:ASSUMES: The pre block strictly precedes the treatment and the post block strictly follows it, carried by the order proof.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; the theorems below.
structure CausalQuery where
  pre : List CausalVar
  treat : CausalVar
  post : List CausalVar
  order : parentsBelow 0 (pre ++ (treat :: post))

-- CEP:WHAT: The query's full structural causal model with the treatment in the middle.
-- CEP:WHY: The observational joint of the query is the induced joint of this model, so the induced-joint normalization theorem applies to it directly.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The query's order proof is the model's causal-order proof.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; queryJointNormalized below.
def queryScm (q : CausalQuery) : Scm where
  vars := q.pre ++ (q.treat :: q.post)
  causal := q.order

-- CEP:WHAT: The pre block of a query is causally ordered on its own.
-- CEP:WHY: The pre-block marginal normalization runs the joint normalization theorem on the pre block alone.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The query's order proof.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem queryPreValid (q : CausalQuery) : parentsBelow 0 q.pre :=
  (parentsBelowAppendL 0 q.pre (q.treat :: q.post) q.order).1

-- CEP:WHAT: The post block of a query is causally ordered at the index past the pre block and the treatment.
-- CEP:WHY: The post-block normalization runs the joint normalization theorem on the post block with the context grown by the pre values and the treatment value.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The query's order proof.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem queryPostValid (q : CausalQuery) : parentsBelow (q.pre.length + 1) q.post := by
  have hsplit := (parentsBelowAppendL 0 q.pre (q.treat :: q.post) q.order).2
  have hpair : (∀ p ∈ q.treat.parents, p < 0 + q.pre.length)
      ∧ parentsBelow ((0 + q.pre.length) + 1) q.post := hsplit
  have hnorm : (0 + q.pre.length) + 1 = q.pre.length + 1 := by omega
  rw [hnorm] at hpair
  exact hpair.2

-- CEP:WHAT: The treatment's parents all lie in the pre block's positional range.
-- CEP:WHY: The treatment's mechanism reads its parent values from the enumerated pre-block context; this is the range condition making that lookup well-formed.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The query's order proof.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem treatParentsInPre (q : CausalQuery) : ∀ p ∈ q.treat.parents, p < q.pre.length := by
  intro p hp
  have hsplit := (parentsBelowAppendL 0 q.pre (q.treat :: q.post) q.order).2
  have hpair : (∀ p' ∈ q.treat.parents, p' < 0 + q.pre.length)
      ∧ parentsBelow ((0 + q.pre.length) + 1) q.post := hsplit
  have h1 := hpair.1 p hp
  omega

/- Section 3: the block masses and their normalizations. -/

-- CEP:WHAT: The pre-block mass of one enumerated pre-treatment context.
-- CEP:WHY: The pre-block marginal is the observational prior over confounder contexts and the mixing weight of the interventional marginal.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The context enumerates the pre-block variables.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; preMarginalNormalized below.
def preMass (q : CausalQuery) (z : List Nat) : Prob := jointMass q.pre [] z

-- CEP:WHAT: The treatment's mechanism mass at a context and a treatment value.
-- CEP:WHY: The treatment's conditional P(X = x | z) marginalized over its noise is the factor the backdoor quotient divides by.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The context enumerates the pre-block variables.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; mechXRowNormalized below.
def mechX (q : CausalQuery) (z : List Nat) (x : Nat) : Prob :=
  mechMass q.treat (parentVals z q.treat.parents) x

-- CEP:WHAT: The post-block mass of one enumerated post-treatment assignment given a context and a treatment value.
-- CEP:WHY: The post-block mechanisms conditioned on the context and the treatment value are the factors the interventional marginal sums over; this is the truncated factorization's post block at a fixed treatment value.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The context enumerates the pre-block variables and the assignment enumerates the post-block variables.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; postBlockNormalized below.
def postMass (q : CausalQuery) (z : List Nat) (x : Nat) (s : List Nat) : Prob :=
  jointMass q.post (z ++ [x]) s

-- CEP:WHAT: The pre-block mass is non-negative.
-- CEP:WHY: Every distribution built from block masses stays non-negative.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem preMassNonneg (q : CausalQuery) (z : List Nat) : 0 ≤ preMass q z :=
  jointMassNonneg q.pre [] z

-- CEP:WHAT: The post-block mass is non-negative.
-- CEP:WHY: Every distribution built from block masses stays non-negative.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem postMassNonneg (q : CausalQuery) (z : List Nat) (x : Nat) (s : List Nat) :
    0 ≤ postMass q z x s :=
  jointMassNonneg q.post (z ++ [x]) s

-- CEP:WHAT: The pre-block masses sum to one over the enumerated pre contexts.
-- CEP:WHY: The pre-block marginal is a normalized distribution; this is the joint normalization theorem specialized to the pre block.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The query's order proof.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem preMarginalNormalized (q : CausalQuery) :
    ((assignments (domainsOf q.pre)).map (preMass q)).sum = 1 :=
  jointSumAux q.pre [] (queryPreValid q)

-- CEP:WHAT: The post-block masses sum to one over the enumerated post assignments for every context and treatment value whose context matches the pre block.
-- CEP:WHY: The post block, conditioned on the context grown by the treatment value, is a normalized distribution; this is the joint normalization theorem specialized to the post block at the grown context.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The context length matches the pre-block variable count.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem postBlockNormalized (q : CausalQuery) (z : List Nat) (x : Nat)
    (hz : z.length = q.pre.length) :
    ((assignments (domainsOf q.post)).map (fun s => postMass q z x s)).sum = 1 := by
  have hctx : (z ++ [x]).length = q.pre.length + 1 := by rw [ctxsnocLength]; omega
  exact jointSumAux q.post (z ++ [x]) (by rw [hctx]; exact queryPostValid q)

-- CEP:WHAT: The treatment's mechanism row sums to one over its domain for every context.
-- CEP:WHY: The treatment's conditional over its domain is a normalized row; this is the mechanism row normalization specialized to the treatment.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem mechXRowNormalized (q : CausalQuery) (z : List Nat) :
    ((valuesN q.treat.domain).map (fun x => mechX q z x)).sum = 1 :=
  mechRowNormalized q.treat (parentVals z q.treat.parents)

-- CEP:WHAT: The query's full joint sums to one over its assignment enumeration.
-- CEP:WHY: The observational joint of the causal query is a normalized distribution (the induced-joint normalization of the query's model).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The query's order proof.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem queryJointNormalized (q : CausalQuery) :
    ((assignments (domainsOf (queryScm q).vars)).map
      (fun t => jointMass (queryScm q).vars [] t)).sum = 1 :=
  scmJointNormalized (queryScm q)

-- CEP:WHAT: The factorization of the query's joint at a split assignment: the pre mass times the treatment mechanism times the post mass.
-- CEP:WHY: This is the middle-split of the joint (the observational analogue of the surgery split); every observational marginal and conditional of the query reduces to these three block factors.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the pre-block assignment length to match the pre-block variable count, stated as an explicit hypothesis.
-- CEP:ASSUMES: The context enumerates the pre-block variables.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem obsMassFactorization (q : CausalQuery) (z : List Nat) (x : Nat) (s : List Nat)
    (hz : z.length = q.pre.length) :
    jointMass (queryScm q).vars [] (z ++ x :: s)
      = preMass q z * mechX q z x * postMass q z x s :=
  jointMassSplit q.pre q.treat q.post [] z x s hz

/- Section 4: the observational marginals and the interventional true effect. -/

-- CEP:WHAT: The post-block event mass: the sum of post-block masses over the enumerated post assignments satisfying the outcome event.
-- CEP:WHY: The interventional marginal mixes these event masses over the pre contexts; the bound endpoints clamp them between zero and one.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The context enumerates the pre-block variables.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; postEventMassLeOne below.
def postEventMass (q : CausalQuery) (z : List Nat) (x : Nat) (y : List Nat → Bool) : Prob :=
  (((assignments (domainsOf q.post)).filter y).map (fun s => postMass q z x s)).sum

-- CEP:WHAT: The post-block event mass is non-negative.
-- CEP:WHY: The interventional true effect and the bound endpoints built from it stay non-negative.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem postEventMassNonneg (q : CausalQuery) (z : List Nat) (x : Nat)
    (y : List Nat → Bool) : 0 ≤ postEventMass q z x y := by
  unfold postEventMass
  apply ratSumNonneg
  intro w hw
  rcases List.mem_map.mp hw with ⟨s, _, hdef⟩
  rw [← hdef]
  exact postMassNonneg q z x s

-- CEP:WHAT: The post-block event mass is at most one when the context matches the pre block.
-- CEP:WHY: A sub-event of a normalized block distribution has mass at most one; this is the clamp the upper bound endpoint uses.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the context length matching the pre block, stated as an explicit hypothesis.
-- CEP:ASSUMES: The context enumerates the pre-block variables.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem postEventMassLeOne (q : CausalQuery) (z : List Nat) (x : Nat) (y : List Nat → Bool)
    (hz : z.length = q.pre.length) : postEventMass q z x y ≤ 1 :=
  calc postEventMass q z x y
      = (((assignments (domainsOf q.post)).filter y).map
          (fun s => postMass q z x s)).sum := rfl
    _ ≤ ((assignments (domainsOf q.post)).map (fun s => postMass q z x s)).sum :=
        ratFilterSumLe (assignments (domainsOf q.post)) (fun s => postMass q z x s) y
          (fun s => postMassNonneg q z x s)
    _ = 1 := postBlockNormalized q z x hz

-- CEP:WHAT: THE interventional true effect: the pre-context mixture of the post-block event masses, P(Y satisfies y | do(X = x)) under graph surgery on the query's model.
-- CEP:WHY: design.md sections 67.1 and 67.4 make the interventional distribution the truncated factorization's marginal: the surgery theorem of PrnCore.Causal.SCM pins the treatment value x into every post mechanism's context, and this definition sums the resulting post-block event masses weighted by the pre-context masses; surgeryBlockEq below proves each summed term is exactly the surgery model's joint at the corresponding split assignment.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The query's order proof.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; surgeryBlockEq and backdoorAdjustmentEq below.
def trueEffect (q : CausalQuery) (x : Nat) (y : List Nat → Bool) : Rat :=
  ((assignments (domainsOf q.pre)).map (fun z =>
    preMass q z * postEventMass q z x y)).sum

-- CEP:WHAT: The true effect is non-negative.
-- CEP:WHY: The interventional marginal of a non-negative joint is non-negative.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem trueEffectNonneg (q : CausalQuery) (x : Nat) (y : List Nat → Bool) :
    0 ≤ trueEffect q x y := by
  unfold trueEffect
  apply ratSumNonneg
  intro w hw
  rcases List.mem_map.mp hw with ⟨z, _, hdef⟩
  rw [← hdef]
  exact Rat.mul_nonneg (preMassNonneg q z) (postEventMassNonneg q z x y)

-- CEP:WHAT: The true effect is at most one.
-- CEP:WHY: The interventional marginal of a normalized joint is at most one; the bound interval's endpoints stay inside the unit range accordingly.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The query's order proof.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem trueEffectLeOne (q : CausalQuery) (x : Nat) (y : List Nat → Bool) :
    trueEffect q x y ≤ 1 := by
  have hbound : ∀ z ∈ assignments (domainsOf q.pre),
      preMass q z * postEventMass q z x y ≤ preMass q z := by
    intro z hz
    have h1 : postEventMass q z x y ≤ 1 :=
      postEventMassLeOne q z x y (by
        rw [← domainsOfLength q.pre]
        exact assignmentsLength _ z hz)
    have h2 : preMass q z * postEventMass q z x y ≤ preMass q z * 1 :=
      Rat.mul_le_mul_of_nonneg_left h1 (preMassNonneg q z)
    rw [Rat.mul_one] at h2
    exact h2
  have hsumle := ratSumLeMap (assignments (domainsOf q.pre))
    (fun z => preMass q z * postEventMass q z x y) (preMass q) hbound
  rw [preMarginalNormalized q] at hsumle
  exact hsumle

-- CEP:WHAT: THE surgery bridge: the surgery model's joint at a split assignment equals the pre mass times the post-block mass, per summed term of the true effect.
-- CEP:WHY: design.md section 67.5 ties the interventional distribution to graph surgery; this termwise identity (the truncated factorization of PrnCore.Causal.SCM at the query's blocks) proves the true effect is the surgery model's joint marginalized over the outcome event, with the surgery joint's normalization carried by surgeryJointNormalized.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the treatment value inside the treatment domain and the context length matching, both stated as explicit hypotheses.
-- CEP:ASSUMES: The query's order proof.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem surgeryBlockEq (q : CausalQuery) (x : Nat) (hfix : x < q.treat.domain)
    (z s : List Nat) (hz : z.length = q.pre.length) :
    jointMass (q.pre ++ (interveneVar q.treat x hfix :: q.post)) [] (z ++ x :: s)
      = preMass q z * postMass q z x s :=
  truncatedFactorizationMass q.pre q.treat q.post x hfix z s hz

-- CEP:WHAT: The observational stratum mass P(X = x, Z = z) of the query: the pre mass times the treatment mechanism.
-- CEP:WHY: The backdoor quotient divides the joint stratum mass by this quantity; its positivity is the conditioning precondition.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The context enumerates the pre-block variables.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; obsMarginalXZ below.
def obsXZ (q : CausalQuery) (x : Nat) (z : List Nat) : Prob :=
  preMass q z * mechX q z x

-- CEP:WHAT: The observational event-stratum mass P(X = x, Z = z, Y satisfies y): the stratum mass times the post-block event mass.
-- CEP:WHY: The backdoor quotient's numerator; its factorization into the stratum mass times the post-block event mass is the identity the adjustment theorem cancels.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The context enumerates the pre-block variables.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; obsXYZEq below.
def obsXYZ (q : CausalQuery) (x : Nat) (y : List Nat → Bool) (z : List Nat) : Prob :=
  preMass q z * mechX q z x * postEventMass q z x y

-- CEP:WHAT: The event-stratum mass equals the stratum mass times the post-block event mass.
-- CEP:WHY: The backdoor cancellation rewrites the quotient obsXYZ / obsXZ into the post-block event mass through exactly this product identity.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem obsXYZEq (q : CausalQuery) (x : Nat) (y : List Nat → Bool) (z : List Nat) :
    obsXYZ q x y z = obsXZ q x z * postEventMass q z x y := rfl

-- CEP:WHAT: The observational marginal of a stratum: summing the query's joint over the post assignments at a fixed context and treatment value yields the stratum mass obsXZ.
-- CEP:WHY: Justifies obsXZ as the actual observational marginal P(X = x, Z = z) of the query's joint: the post block sums to one, leaving the pre mass times the treatment mechanism.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the context length matching the pre block, stated as an explicit hypothesis.
-- CEP:ASSUMES: The query's order proof.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem obsMarginalXZ (q : CausalQuery) (z : List Nat) (x : Nat)
    (hz : z.length = q.pre.length) :
    ((assignments (domainsOf q.post)).map
      (fun s => jointMass (queryScm q).vars [] (z ++ x :: s))).sum = obsXZ q x z := by
  unfold obsXZ
  rw [ratSumCongr (assignments (domainsOf q.post)) _ _ (fun s _ => by
    rw [obsMassFactorization q z x s hz, Rat.mul_assoc])]
  rw [sumMulLeftConst, sumMulLeftConst]
  rw [postBlockNormalized q z x hz, Rat.mul_one]

-- CEP:WHAT: The observational marginal of a context: summing the query's joint over the treatment values and post assignments at a fixed context yields the pre mass.
-- CEP:WHY: Justifies the pre mass as the actual observational marginal P(Z = z) of the query's joint: the treatment row and the post block each sum to one, leaving the pre mass alone; this is the mixing weight of both the adjustment formula and the true effect.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the context length matching the pre block, stated as an explicit hypothesis.
-- CEP:ASSUMES: The query's order proof.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem obsMarginalPre (q : CausalQuery) (z : List Nat) (hz : z.length = q.pre.length) :
    ((valuesN q.treat.domain).map (fun x =>
      ((assignments (domainsOf q.post)).map
        (fun s => jointMass (queryScm q).vars [] (z ++ x :: s))).sum)).sum
      = preMass q z := by
  rw [ratSumCongr (valuesN q.treat.domain) _ _ (fun x _ => obsMarginalXZ q z x hz)]
  unfold obsXZ
  rw [sumMulLeftConst, mechXRowNormalized q z, Rat.mul_one]

/- Section 5: the backdoor adjustment theorem. -/

-- CEP:WHAT: THE backdoor adjustment theorem: when the backdoor conditions hold over the finite structures (the query's causal order, so the pre-treatment block precedes the treatment) and every enumerated stratum has positive mass P(X = x, Z = z), the adjustment formula (the pre-context mixture of the stratum-conditional observational masses) equals the interventional true effect.
-- CEP:WHY: design.md section 67.5's second formal target: the truncated factorization equals the backdoor adjustment formula when the backdoor conditions hold. The proof cancels each stratum mass against the numerator's factorization (obsXYZEq and ratMulDivCancelLeft under positivity), turning every adjustment term into the corresponding true-effect term.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires positive stratum mass for every enumerated context, stated as an explicit hypothesis; outside it the theorem is not claimed and the bound theorems apply instead.
-- CEP:ASSUMES: The query's order proof and the positivity hypothesis.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem backdoorAdjustmentEq (q : CausalQuery) (x : Nat) (y : List Nat → Bool)
    (hpos : ∀ z ∈ assignments (domainsOf q.pre), 0 < obsXZ q x z) :
    ((assignments (domainsOf q.pre)).map (fun z =>
      preMass q z * (obsXYZ q x y z / obsXZ q x z))).sum = trueEffect q x y := by
  unfold trueEffect
  rw [ratSumCongr (assignments (domainsOf q.pre)) _ _ (fun z hz => by
    have hposz := hpos z hz
    have hne : obsXZ q x z ≠ 0 := ratPosNe _ hposz
    rw [obsXYZEq, ratMulDivCancelLeft (obsXZ q x z) (postEventMass q z x y) hne])]

/- Section 6: the identification interval. -/

-- CEP:WHAT: The identified-stratum indicator: true exactly when the stratum has positive observational mass.
-- CEP:WHY: The bound construction splits each pre context into an identified stratum (whose conditional is learnable from observation) and an unidentified stratum (whose conditional is only clamped); positivity is the declared split.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def identifiedZ (q : CausalQuery) (x : Nat) (z : List Nat) : Bool :=
  decide (0 < obsXZ q x z)

-- CEP:WHAT: The lower bound construction: identified strata contribute the adjustment term, unidentified strata contribute zero.
-- CEP:WHY: design.md section 67.4: when an effect is not identified the subsystem returns an identification interval with sound endpoints rather than an invented point estimate; the lower endpoint clamps every unidentified stratum's post-block event mass to its minimum zero.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The query's order proof.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; boundLowerLeTrueEffect below.
def boundLower (q : CausalQuery) (x : Nat) (y : List Nat → Bool) : Rat :=
  ((assignments (domainsOf q.pre)).map (fun z =>
    if identifiedZ q x z then preMass q z * (obsXYZ q x y z / obsXZ q x z) else 0)).sum

-- CEP:WHAT: The upper bound construction: identified strata contribute the adjustment term, unidentified strata contribute their full pre mass.
-- CEP:WHY: The upper endpoint clamps every unidentified stratum's post-block event mass to its maximum one, so the unidentified contribution is the whole context weight preMass q z.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The query's order proof.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; boundUpperGeTrueEffect below.
def boundUpper (q : CausalQuery) (x : Nat) (y : List Nat → Bool) : Rat :=
  ((assignments (domainsOf q.pre)).map (fun z =>
    if identifiedZ q x z then preMass q z * (obsXYZ q x y z / obsXZ q x z)
    else preMass q z)).sum

-- CEP:WHAT: THE lower bound containment: the lower endpoint of the identification interval is at most the true interventional effect.
-- CEP:WHY: design.md section 67.5's fourth formal target (the interval contains the true effect): per context, an identified stratum's bound term equals the true-effect term exactly (the same cancellation as the adjustment theorem), and an unidentified stratum contributes zero, which is at most the non-negative true-effect term.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The query's order proof; no positivity is required.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem boundLowerLeTrueEffect (q : CausalQuery) (x : Nat) (y : List Nat → Bool) :
    boundLower q x y ≤ trueEffect q x y := by
  unfold boundLower
  unfold trueEffect
  apply ratSumLeMap
  intro z hz
  by_cases hpos : 0 < obsXZ q x z
  · unfold identifiedZ
    rw [ite_eq_left (decide_eq_true_iff.mpr hpos), obsXYZEq,
      ratMulDivCancelLeft _ _ (ratPosNe _ hpos)]
    exact Rat.le_refl
  · have hbool : ¬ (identifiedZ q x z = true) := fun hc =>
      hpos (decide_eq_true_iff.mp hc)
    rw [ite_eq_right hbool]
    exact Rat.mul_nonneg (preMassNonneg q z) (postEventMassNonneg q z x y)

-- CEP:WHAT: THE upper bound containment: the true interventional effect is at most the upper endpoint of the identification interval.
-- CEP:WHY: design.md section 67.5's fourth formal target: per context, an identified stratum's bound term equals the true-effect term exactly, and an unidentified stratum's true-effect term is at most its full context weight because the post-block event mass is at most one.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The query's order proof; no positivity is required.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem boundUpperGeTrueEffect (q : CausalQuery) (x : Nat) (y : List Nat → Bool) :
    trueEffect q x y ≤ boundUpper q x y := by
  unfold trueEffect
  unfold boundUpper
  apply ratSumLeMap
  intro z hz
  by_cases hpos : 0 < obsXZ q x z
  · unfold identifiedZ
    rw [ite_eq_left (decide_eq_true_iff.mpr hpos), obsXYZEq,
      ratMulDivCancelLeft _ _ (ratPosNe _ hpos)]
    exact Rat.le_refl
  · have hbool : ¬ (identifiedZ q x z = true) := fun hc =>
      hpos (decide_eq_true_iff.mp hc)
    rw [ite_eq_right hbool]
    have h1 : postEventMass q z x y ≤ 1 :=
      postEventMassLeOne q z x y (by
        rw [← domainsOfLength q.pre]
        exact assignmentsLength _ z hz)
    have h2 : preMass q z * postEventMass q z x y ≤ preMass q z * 1 :=
      Rat.mul_le_mul_of_nonneg_left h1 (preMassNonneg q z)
    rw [Rat.mul_one] at h2
    exact h2

-- CEP:WHAT: THE identification interval containment: the declared bound construction's interval [boundLower, boundUpper] contains the true interventional effect.
-- CEP:WHY: design.md section 67.4 requires an identification interval with sound endpoints whenever the effect is not identified; this is the combined two-sided containment under the query's stated assumptions.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The query's order proof; no positivity is required.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem boundsContainTrueEffect (q : CausalQuery) (x : Nat) (y : List Nat → Bool) :
    boundLower q x y ≤ trueEffect q x y ∧ trueEffect q x y ≤ boundUpper q x y :=
  ⟨boundLowerLeTrueEffect q x y, boundUpperGeTrueEffect q x y⟩
