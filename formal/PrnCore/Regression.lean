/- CEP:FILE: formal/PrnCore/Regression.lean
CEP:WHAT: THE design.md section 17 initial regression test: the three-variable Bayesian network A->B->C with P(A=1)=2/5, P(B=1|A=1)=4/5, P(B=1|A=0)=1/5, P(C=1|B=1)=9/10, P(C=1|B=0)=1/10, encoded as a factor graph over positional binary domains, and the exact values of P(C=1), P(A=1,C=1), P(A=1|C=1), and the partition function, all decided by compiler evaluation.
CEP:WHY: design.md section 17 makes this chain the initial regression test that the Lean and JAX implementations must agree on; every value is exact rational arithmetic, so kernel-side decidability is replaced by exact compiler evaluation (the Rat operations are irreducible to the kernel but evaluate exactly in the compiler).
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: none; every obligation below is discharged with zero sorry.
CEP:ASSUMES: Lean 4 core only; PrnCore.Basic (frozen). The joint used here is the product of the factor weights (Bayesian-network semantics); the frozen jointWeight/partitionZ of Basic.lean is a sum of factor weights (energy semantics), which is why jointProduct/partitionProduct are defined here and frozenPartitionZIsSum records the frozen sum-semantics value for transparency.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI; zero unproven obligations; the numeric values are cross-checked with exact rational arithmetic outside the prover.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Regression.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: Lean compiler bridge axiom (ofReduceBool) via native_decide for the concrete regression numerics; this is the only file of this task where native_decide is permitted (it is banned in the other three files, which are pure symbolic proofs).
-/

import PrnCore.Basic

/- NUMERIC DISCREPANCY NOTE (corrected regression values; read before editing):
   design.md section 17 states the inputs above and claims P(C=1) = 0.42 and
   P(A=1|C=1) = 37/70. design.md's own expansion
     P(C=1) = 0.4(0.8)(0.9) + 0.4(0.2)(0.1) + 0.6(0.2)(0.9) + 0.6(0.8)(0.1)
   evaluates to 0.288 + 0.008 + 0.108 + 0.048 = 0.452 = 113/250, which contradicts
   its boxed 0.42 (= 21/50). Consequently
     P(A=1|C=1) = P(A=1,C=1)/P(C=1) = (37/125)/(113/250) = 74/113 (about 0.6549),
   not 37/70 (about 0.5286) and not 74/105 (which presupposes the incorrect 0.42).
   The theorems below prove the TRUE values 113/250, 37/125, and 74/113; these are
   the corrected regression values and the JAX side must test the same true values. -/

/- Section 1: the model as a factor graph. -/

-- CEP:WHAT: Positional domain sizes for the three variables A, B, C: each is binary (valuesN 2 = [1, 0]).
-- CEP:WHY: The chain A->B->C over binary variables is the design.md initial test problem; positional domain sizes drive the assignment enumeration.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Variable i has domain size domains[i].
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def kDomains : List Nat := [2, 2, 2]

-- CEP:WHAT: The prior factor P(A): P(A=1)=2/5, P(A=0)=3/5 over scope [0].
-- CEP:WHY: The root node of the chain; a single-variable factor on the positional index of A.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The scope [0] restricts a full assignment to the value of A.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def priorA : Factor := {
  scope := [0],
  weight := fun v => if v.getD 0 0 = 1 then 2 / 5 else 3 / 5 }

-- CEP:WHAT: The CPT factor P(B|A): P(B=1|A=1)=4/5, P(B=0|A=1)=1/5, P(B=1|A=0)=1/5, P(B=0|A=0)=4/5 over scope [0,1].
-- CEP:WHY: The middle node of the chain; a two-variable factor on the positional indices of A and B.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The scope [0,1] restricts a full assignment to the values of A then B.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def cptB : Factor := {
  scope := [0, 1],
  weight := fun v =>
    if v.getD 0 0 = 1 then
      (if v.getD 1 0 = 1 then 4 / 5 else 1 / 5)
    else
      (if v.getD 1 0 = 1 then 1 / 5 else 4 / 5) }

-- CEP:WHAT: The CPT factor P(C|B): P(C=1|B=1)=9/10, P(C=0|B=1)=1/10, P(C=1|B=0)=1/10, P(C=0|B=0)=9/10 over scope [1,2].
-- CEP:WHY: The leaf node of the chain; a two-variable factor on the positional indices of B then C, making the full joint a proper normalized distribution.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The scope [1,2] restricts a full assignment to the values of B then C.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def cptC : Factor := {
  scope := [1, 2],
  weight := fun v =>
    if v.getD 0 0 = 1 then
      (if v.getD 1 0 = 1 then 9 / 10 else 1 / 10)
    else
      (if v.getD 1 0 = 1 then 1 / 10 else 9 / 10) }

-- CEP:WHAT: The chain factor graph A->B->C: domains [2,2,2] with factors [priorA, cptB, cptC].
-- CEP:WHY: The factor-graph encoding of the design.md initial test problem.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Positional alignment of scopes with the domain list.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def chainGraph : FactorGraph := {
  domains := kDomains,
  factors := [priorA, cptB, cptC] }

/- Section 2: the product-semantics joint (Bayesian-network semantics). -/

-- CEP:WHAT: jointProduct g a = the product of the factor weights of the assignment restriction; partitionProduct g = its sum over all assignments.
-- CEP:WHY: The Bayesian-network joint P(a,b,c) = P(a)P(b|a)P(c|b) is the product of the CPT factors; the frozen jointWeight of Basic.lean sums the factor weights (energy semantics), so the product semantics is defined here for the regression, and frozenPartitionZIsSum below records the frozen sum-semantics value for full transparency.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The frozen definitions of restrict/jointWeight/partitionZ/allAssignments in PrnCore.Basic; only the aggregation (product vs sum) differs.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def jointProduct (g : FactorGraph) (a : List Nat) : Prob :=
  (g.factors.map (fun f => f.weight (restrict a f.scope))).prod

-- CEP:WHAT: The product-semantics partition function: the sum over assignments of the product of factor weights.
-- CEP:WHY: The regression network factors are normalized CPTs whose joint weight is their PRODUCT (design.md section 2 defines the Gibbs measure with product potentials); the product semantics is used for the regression so the partition is one.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The frozen definitions of restrict/allAssignments in PrnCore.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; regression_Z below proves partitionProduct chainGraph = 1.
def partitionProduct (g : FactorGraph) : Prob :=
  (allAssignments g).map (jointProduct g) |>.sum

/- Section 3: the exact regression quantities and their theorems. -/

-- CEP:WHAT: The marginal P(C=1), the joint P(A=1,C=1) as indicator sums over all assignments, and the frozen sum-semantics partition function.
-- CEP:WHY: The design.md regression quantities; indicator filtering on the enumerated joint assignments gives the exact marginal and joint.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: kDomains enumerates all 8 joint assignments.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def marginalCOne : Prob :=
  (assignments kDomains).map
    (fun l => if l.getD 2 0 = 1 then jointProduct chainGraph l else 0) |>.sum

-- CEP:WHAT: The joint regression quantity P(A=1, C=1) as an indicator sum over all assignments.
-- CEP:WHY: The numerator of the conditional P(A=1|C=1); the indicator product selects the assignments with A=1 and C=1.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: kDomains enumerates all 8 joint assignments.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; theorem regression_JointAOneCOne below.
def jointAOneCOne : Prob :=
  (assignments kDomains).map
    (fun l =>
      if l.getD 0 0 = 1 then
        (if l.getD 2 0 = 1 then jointProduct chainGraph l else 0)
      else 0) |>.sum

-- CEP:WHAT: THE regression theorem: P(C=1) = 113/250 = 0.452 exactly.
-- CEP:WHY: The primary design.md section 17 regression value; corrected: design.md's boxed 0.42 (21/50) contradicts its own expansion (0.288+0.008+0.108+0.048 = 0.452), so the true value 113/250 is proved here and the JAX side tests the same true value.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Exact compiler evaluation of rational arithmetic (native_decide).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; independent exact-rational cross-check of 113/250.
theorem regression_MarginalC : marginalCOne = 113 / 250 := by native_decide

-- CEP:WHAT: The joint regression value: P(A=1,C=1) = 37/125 = 0.296 exactly.
-- CEP:WHY: The numerator of the conditional regression; P(A=1,C=1) = 0.4(0.8(0.9)+0.2(0.1)) = 0.296.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Exact compiler evaluation of rational arithmetic (native_decide).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; independent exact-rational cross-check of 37/125.
theorem regression_JointAOneCOne : jointAOneCOne = 37 / 125 := by native_decide

-- CEP:WHAT: THE conditional regression theorem: P(A=1|C=1) = jointAOneCOne/marginalCOne = 74/113 exactly.
-- CEP:WHY: The conditional inference value of design.md section 17; corrected: with the true P(C=1) = 113/250 the conditional is 74/113 (about 0.6549), not the design's 37/70 (about 0.5286) and not 74/105 (which presupposes the incorrect 0.42); the JAX side tests the same true value.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Exact compiler evaluation of rational arithmetic (native_decide); marginalCOne > 0 is implicit in the exact quotient 74/113.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; independent exact-rational cross-check of 74/113.
theorem regression_ConditionalAOneGivenCOne :
    jointAOneCOne / marginalCOne = 74 / 113 := by native_decide

-- CEP:WHAT: The partition function of the product-semantics joint: partitionProduct chainGraph = 1.
-- CEP:WHY: The prior and both CPTs are proper conditional tables, so the full joint normalizes; this is the sanity anchor of the regression (the design.md intent of regression_Z).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Exact compiler evaluation of rational arithmetic (native_decide).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; independent exact-rational cross-check that the 8 joint entries sum to 1.
theorem regression_Z : partitionProduct chainGraph = 1 := by native_decide

-- CEP:WHAT: Transparency lemma: the frozen Basic.lean partitionZ (sum of factor weights, energy semantics) evaluates to 12 on this graph.
-- CEP:WHY: Documents why the regression uses the locally defined jointProduct/partitionProduct instead of the frozen jointWeight/partitionZ: the frozen definitions aggregate factor weights by summation, which is not the Bayesian-network joint and yields 12, not 1, on this graph.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Exact compiler evaluation of rational arithmetic (native_decide); frozen definitions are untouched.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem frozenPartitionZIsSum : partitionZ chainGraph = 12 := by native_decide
