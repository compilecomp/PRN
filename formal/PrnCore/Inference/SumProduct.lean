/- CEP:FILE: formal/PrnCore/Inference/SumProduct.lean
CEP:WHAT: The sum-product inference layer of the PRN discrete core: the flatMap-sum split (sumFlatMap), the head-variable split of assignment sums (sumAssignmentsHead), the head-factor split of the additive joint weight (jointWeightHead), the scope-shift calculus for chain-shaped factor systems (getDShift, restrictShift, restrictHeadSingleton, mapShift, prodFactors, chainWeight, factorShiftWeight, prodFactorsShift, chainWeightHeadEq), the sum-product marginal theorem for the head variable of a chain (chainHeadMarginal), and the marginal-sum corollary reassembling the chain total (chainHeadMarginalSum).
CEP:WHY: Level 4 correctness of sum-product style variable elimination: eliminating the head variable of a chain-shaped system by multiplying the head potential with the tail message evaluated on shifted scopes must equal the brute-force indicator marginal over all assignments, and summing the returned head marginals over the head domain must reassemble the chain total. The frozen foundation's jointWeight is an additive (energy) semantics, so the multiplicative chain semantics (chainWeight = head potential times product of tail potentials) is defined here and the main theorem is stated over it.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every declaration is a complete proof. The additive-semantics variant of the head-marginal theorem (a summing head factor over jointWeight) is mathematically false (a sum of factor weights does not factor as head potential times message) and was replaced by the multiplicative chain semantics; the jointWeightG graph-construction helper of the design sketch is not used by the final statements and is omitted.
CEP:ASSUMES: Lean 4 core only, on top of PrnCore/Basic.lean and PrnCore/Energy/Partition.lean; the chain hypotheses are explicit: the head scope is exactly [0], every tail scope index is at least 1 (the head owns variable 0), and the head value lies in the head domain (v < d).
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Inference/SumProduct.lean
CEP:FV-SORRY-COUNT: 0
-/

import PrnCore.Energy.Partition

/- Section 1: splitting finite sums over flatMap enumeration. -/

-- CEP:WHAT: The sum over a flatMap enumeration splits into a sum of per-element sums.
-- CEP:WHY: The cartesian enumeration of assignments is a flatMap; every sum-product step that eliminates a variable splits its assignment sum through this law first.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sumFlatMap (l1 : List Nat) (g : Nat → List (List Nat)) (h : List Nat → Prob) :
    ((l1.flatMap g).map h).sum = (l1.map (fun v => ((g v).map h).sum)).sum := by
  induction l1 with
  | nil => rfl
  | cons a rest ih =>
    rw [show (a :: rest).flatMap g = g a ++ (rest.flatMap g) from rfl, List.map_append,
      List.sum_append, List.map_cons, List.sum_cons, ih]

-- CEP:WHAT: Map fusion for the prepend function: mapping h after mapping (v :: ·) equals mapping h (v :: ·).
-- CEP:WHY: The head split of assignment sums needs to re-associate the inner map over the tail assignments; this is the pointwise congruence that performs it.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem mapMapPrepend (l : List (List Nat)) (v : Nat) (h : List Nat → Prob) :
    ((l.map (fun x => v :: x)).map h) = l.map (fun x => h (v :: x)) := by
  induction l with
  | nil => rfl
  | cons head tail ih => exact congrArg (List.cons (h (v :: head))) ih

-- CEP:WHAT: Head-variable split of an assignment sum: summing over assignments (d :: ds) equals summing over v in the head domain of the sums over the tail assignments with head value v.
-- CEP:WHY: This is the elimination step of sum-product: the outer sum over head values and the inner sum over tail assignments is exactly the flatMap split plus map fusion, and every marginalization proof starts from it.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: all domains are finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sumAssignmentsHead (d : Nat) (ds : List Nat) (h : List Nat → Prob) :
    ((assignments (d :: ds)).map h).sum
      = ((valuesN d).map (fun v => ((assignments ds).map (fun l => h (v :: l))).sum)).sum := by
  have hA := sumFlatMap (valuesN d) (fun v => (assignments ds).map (fun l => v :: l)) h
  have hF := sumMapCongrPartition (valuesN d)
    (fun v => (((assignments ds).map (fun l => v :: l)).map h).sum)
    (fun v => ((assignments ds).map (fun l => h (v :: l))).sum)
    (fun v _ => congrArg (fun xs => xs.sum) (mapMapPrepend (assignments ds) v h))
  calc ((assignments (d :: ds)).map h).sum
      = (((valuesN d).flatMap (fun v => (assignments ds).map (fun l => v :: l))).map h).sum :=
          rfl
    _ = ((valuesN d).map (fun v => (((assignments ds).map (fun l => v :: l)).map h).sum)).sum :=
          hA
    _ = ((valuesN d).map (fun v => ((assignments ds).map (fun l => h (v :: l))).sum)).sum :=
          hF

/- Section 2: head-factor split of the additive joint weight. -/

-- CEP:WHAT: Splitting the additive joint weight of a graph whose factor list is f :: fs into the head factor weight plus the tail sum.
-- CEP:WHY: The additive (energy) semantics of the frozen foundation allows a per-factor split; recorded here as the counterpart of the multiplicative chainWeightHeadEq for the head of the factor list.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the factor list is a cons.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem jointWeightHead (g : FactorGraph) (f : Factor) (fs : List Factor) (a : List Nat)
    (hdef : g.factors = f :: fs) :
    jointWeight g a = f.weight (restrict a f.scope) + (fs.map (fun f' => f'.weight (restrict a f'.scope))).sum := by
  show (g.factors.map (fun f' => f'.weight (restrict a f'.scope))).sum
    = f.weight (restrict a f.scope) + (fs.map (fun f' => f'.weight (restrict a f'.scope))).sum
  rw [hdef, List.map_cons, List.sum_cons]

/- Section 3: the scope-shift calculus of chain-shaped systems. -/

-- CEP:WHAT: The getD of a successor index into a cons assignment equals the getD of the shifted index into the tail, for indices at least 1.
-- CEP:WHY: After eliminating the head variable, every tail factor scope index must be re-based by one; this is the positional arithmetic of the shift.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the index is at least 1.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem getDShift (v : Nat) (l : List Nat) (x : Nat) (hx : 1 ≤ x) :
    (v :: l).getD x 0 = l.getD (x - 1) 0 := by
  cases x with
  | zero => exact absurd hx (by omega)
  | succ k => show (v :: l).getD (k + 1) 0 = l.getD k 0; exact getD_cons_succ v l k

-- CEP:WHAT: Restricting a cons assignment to a scope of indices at least 1 equals restricting the tail to the scope shifted down by one.
-- CEP:WHY: This is the correctness of the variable-elimination scope shift: the tail message is evaluated on tail assignments with scopes re-based after removing the head variable.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: every scope index is at least 1, stated as an explicit hypothesis.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem restrictShift (v : Nat) (l : List Nat) (scope : List Nat) (hge : ∀ x ∈ scope, 1 ≤ x) :
    restrict (v :: l) scope = restrict l (scope.map (fun x => x - 1)) := by
  have hgen : ∀ (s : List Nat), (∀ x ∈ s, 1 ≤ x) →
      restrict (v :: l) s = restrict l (s.map (fun x => x - 1)) := by
    intro s
    induction s with
    | nil => intro _; rfl
    | cons x xs ih =>
      intro hxs
      show (v :: l).getD x 0 :: (xs.map (fun w => (v :: l).getD w 0))
        = l.getD (x - 1) 0 :: ((xs.map (fun w => w - 1)).map (fun w => l.getD w 0))
      rw [getDShift v l x (hxs x List.mem_cons_self)]
      exact congrArg (List.cons (l.getD (x - 1) 0))
        (ih (fun y hy => hxs y (List.mem_cons_of_mem _ hy)))
  exact hgen scope hge

-- CEP:WHAT: Restricting a cons assignment to the singleton head scope [0] yields the singleton head value.
-- CEP:WHY: The head potential of a chain is evaluated on the head value alone; this is the base case of the scope calculus.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem restrictHeadSingleton (v : Nat) (l : List Nat) : restrict (v :: l) [0] = [v] := rfl

-- CEP:WHAT: The tail of a chain with all scopes re-based by one: each factor keeps its weight and has its scope shifted down.
-- CEP:WHY: The message passed from the tail to the head is exactly this shifted factor list; sum-product eliminates the head variable against it.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def mapShift (fs : List Factor) : List Factor :=
  fs.map (fun f => {scope := f.scope.map (fun x => x - 1), weight := f.weight})

-- CEP:WHAT: The product of the tail factor weights evaluated on an assignment: the multiplicative potential of a factor list.
-- CEP:WHY: Chain semantics multiply potentials (p(x) ∝ ∏ ψ_k); this is the unnormalized tail message of the chain.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the factor list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def prodFactors : List Factor → List Nat → Prob
  | [], _ => 1
  | f :: fs', l => f.weight (restrict l f.scope) * prodFactors fs' l

-- CEP:WHAT: The chain weight of an assignment: the head potential times the product of the tail potentials.
-- CEP:WHY: This is the multiplicative chain semantics over which the sum-product marginal theorem is stated; the additive jointWeight of the foundation is an energy semantics and does not factor under elimination.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the head factor owns variable 0 for the chain theorem.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def chainWeight (f0 : Factor) (fs : List Factor) (l : List Nat) : Prob :=
  f0.weight (restrict l f0.scope) * prodFactors fs l

-- CEP:WHAT: A tail factor evaluated on a cons assignment equals the same factor evaluated on the tail with the scope shifted down.
-- CEP:WHY: Pointwise form of the scope shift at the single-factor level, used to lift the shift through the product over the tail factor list.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: every scope index of the factor is at least 1.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem factorShiftWeight (f : Factor) (v : Nat) (l : List Nat) (hge : ∀ x ∈ f.scope, 1 ≤ x) :
    f.weight (restrict (v :: l) f.scope) = f.weight (restrict l (f.scope.map (fun x => x - 1))) := by
  rw [restrictShift v l f.scope hge]

-- CEP:WHAT: The tail product on a cons assignment equals the product of the shifted tail on the tail assignment.
-- CEP:WHY: This is the tail-message invariance under head elimination: the value of the tail product does not depend on the eliminated head value once scopes are shifted.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: every scope index of every tail factor is at least 1.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem prodFactorsShift (fs : List Factor) (v : Nat) (l : List Nat)
    (hge : ∀ f ∈ fs, ∀ x ∈ f.scope, 1 ≤ x) :
    prodFactors fs (v :: l) = prodFactors (mapShift fs) l := by
  have hgen : ∀ (fs' : List Factor), (∀ f ∈ fs', ∀ x ∈ f.scope, 1 ≤ x) →
      prodFactors fs' (v :: l) = prodFactors (mapShift fs') l := by
    intro fs'
    induction fs' with
    | nil => intro _; rfl
    | cons f rest ih =>
      intro hrest
      show f.weight (restrict (v :: l) f.scope) * prodFactors rest (v :: l)
        = prodFactors (mapShift (f :: rest)) l
      rw [factorShiftWeight f v l (hrest f List.mem_cons_self),
        ih (fun f' hf' => hrest f' (List.mem_cons_of_mem _ hf'))]
      rfl
  exact hgen fs hge

-- CEP:WHAT: The chain weight of a cons assignment equals the head potential at the head value times the shifted tail product on the tail.
-- CEP:WHY: This is the factorization step of sum-product: the head variable separates from the tail message.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the head scope is exactly [0] and every tail scope index is at least 1.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem chainWeightHeadEq (f0 : Factor) (fs : List Factor) (v : Nat) (l : List Nat)
    (hscope0 : f0.scope = [0]) (hfs : ∀ f ∈ fs, ∀ x ∈ f.scope, 1 ≤ x) :
    chainWeight f0 fs (v :: l) = f0.weight [v] * prodFactors (mapShift fs) l := by
  show f0.weight (restrict (v :: l) f0.scope) * prodFactors fs (v :: l)
    = f0.weight [v] * prodFactors (mapShift fs) l
  rw [hscope0, restrictHeadSingleton v l, prodFactorsShift fs v l hfs]

/- Section 4: indicator-sum and constant-factoring lemmas. -/

-- CEP:WHAT: Mirrored domain indicator-sum: summing (if a = x then w else 0) over the domain values returns w.
-- CEP:WHY: The sum-product head collapse leaves the indicator in the element-side orientation; this mirror of sumIndValuesN consumes it.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the indicated value lies in the domain (x < d).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sumIndValuesN' (x d : Nat) (hx : x < d) (w : Prob) :
    ((valuesN d).map (fun a => if a = x then w else 0)).sum = w := by
  have hcongr := sumMapCongrPartition (valuesN d)
    (fun a => if a = x then w else 0)
    (fun a => if x = a then w else 0)
    (fun a _ => by
      by_cases hax : a = x
      · rw [ite_eq_left hax, ite_eq_left (Eq.symm hax)]
      · have hxa : ¬ (x = a) := fun h => hax (Eq.symm h)
        rw [ite_eq_right hax, ite_eq_right hxa])
  rw [hcongr]
  exact sumIndValuesN x d hx w

-- CEP:WHAT: Factoring a constant multiplier out of a finite mapped sum, on the left.
-- CEP:WHY: The head potential is a constant multiplier of the tail message sum in the factorized marginal; this extracts it from the sum over tail assignments.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sumMulConstL {α : Type} (l : List α) (T : α → Prob) (c : Prob) :
    ((l.map (fun x => c * T x)).sum) = c * ((l.map T).sum) := by
  induction l with
  | nil =>
    rw [List.map_nil, List.sum_nil, List.map_nil, List.sum_nil]
    exact Eq.symm (Rat.mul_zero c)
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, ih]
    exact Eq.symm (Rat.mul_add c (T head) ((tail.map T).sum))

-- CEP:WHAT: A mapped sum of constant zeros is zero, for any element type.
-- CEP:WHY: The sum-product head collapse zeroes all inner sums when the head value misses the indicator; this closes them.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sumMapZero {α : Type} (l : List α) : ((l.map (fun _ => (0 : Prob))).sum) = 0 := by
  induction l with
  | nil => rfl
  | cons head tail ih => rw [List.map_cons, List.sum_cons, ih, Rat.add_zero]

/- Section 5: the sum-product head-marginal theorem and its corollary. -/

-- CEP:WHAT: Sum-product marginal correctness for the head variable of a chain: the brute-force indicator marginal of the chain weight equals the head potential times the shifted tail message summed over the tail assignments.
-- CEP:WHY: This is the Level 4 correctness of the A→B→C chain elimination: eliminating the head variable by multiplying the head potential with the (shifted) tail product reproduces the exact marginal computed over all assignments.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: head scope is [0], every tail scope index is at least 1, and v < d.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem chainHeadMarginal (d : Nat) (ds : List Nat) (f0 : Factor) (fs : List Factor)
    (hscope0 : f0.scope = [0]) (hfs : ∀ f ∈ fs, ∀ x ∈ f.scope, 1 ≤ x)
    (v : Nat) (hv : v < d) :
    ((assignments (d :: ds)).map (fun l => if l.getD 0 0 = v then chainWeight f0 fs l else 0)).sum
      = f0.weight [v] * ((assignments ds).map (fun l => prodFactors (mapShift fs) l)).sum := by
  have hsplit := sumAssignmentsHead d ds
    (fun l => if l.getD 0 0 = v then chainWeight f0 fs l else 0)
  have hinner : ∀ v' : Nat,
      ((assignments ds).map
        (fun l => if (v' :: l).getD 0 0 = v then chainWeight f0 fs (v' :: l) else 0)).sum
        = (if v' = v then f0.weight [v] * ((assignments ds).map (fun l => prodFactors (mapShift fs) l)).sum else 0) := by
    intro v'
    by_cases hvv : v' = v
    · rw [hvv]
      have hcongr := sumMapCongrPartition (assignments ds)
        (fun l => if (v :: l).getD 0 0 = v then chainWeight f0 fs (v :: l) else 0)
        (fun l => f0.weight [v] * prodFactors (mapShift fs) l)
        (fun l _ => Eq.trans (ite_eq_left (getD_cons_zero v l))
          (chainWeightHeadEq f0 fs v l hscope0 hfs))
      calc ((assignments ds).map
          (fun l => if (v :: l).getD 0 0 = v then chainWeight f0 fs (v :: l) else 0)).sum
          = ((assignments ds).map (fun l => f0.weight [v] * prodFactors (mapShift fs) l)).sum :=
              hcongr
        _ = f0.weight [v] * ((assignments ds).map (fun l => prodFactors (mapShift fs) l)).sum :=
            sumMulConstL (assignments ds) (fun l => prodFactors (mapShift fs) l) (f0.weight [v])
        _ = (if v = v then f0.weight [v] * ((assignments ds).map (fun l => prodFactors (mapShift fs) l)).sum else 0) :=
            Eq.symm (ite_eq_left rfl)
    · have hcongr := sumMapCongrPartition (assignments ds)
        (fun l => if (v' :: l).getD 0 0 = v then chainWeight f0 fs (v' :: l) else 0)
        (fun _ => (0 : Prob))
        (fun l _ => ite_eq_right (fun hcon =>
          hvv (Eq.trans (Eq.symm (getD_cons_zero v' l)) hcon)))
      calc ((assignments ds).map
          (fun l => if (v' :: l).getD 0 0 = v then chainWeight f0 fs (v' :: l) else 0)).sum
          = ((assignments ds).map (fun _ => (0 : Prob))).sum := hcongr
        _ = 0 := sumMapZero (assignments ds)
        _ = (if v' = v then f0.weight [v] * ((assignments ds).map (fun l => prodFactors (mapShift fs) l)).sum else 0) :=
            Eq.symm (ite_eq_right hvv)
  have houter := sumMapCongrPartition (valuesN d)
    (fun v' => ((assignments ds).map
      (fun l => if (v' :: l).getD 0 0 = v then chainWeight f0 fs (v' :: l) else 0)).sum)
    (fun v' => if v' = v then f0.weight [v] * ((assignments ds).map (fun l => prodFactors (mapShift fs) l)).sum else 0)
    (fun v' _ => hinner v')
  calc ((assignments (d :: ds)).map
      (fun l => if l.getD 0 0 = v then chainWeight f0 fs l else 0)).sum
      = ((valuesN d).map (fun v' => ((assignments ds).map
          (fun l => if (v' :: l).getD 0 0 = v then chainWeight f0 fs (v' :: l) else 0)).sum)).sum :=
          hsplit
    _ = ((valuesN d).map (fun v' => if v' = v then f0.weight [v] * ((assignments ds).map (fun l => prodFactors (mapShift fs) l)).sum else 0)).sum :=
          houter
    _ = f0.weight [v] * ((assignments ds).map (fun l => prodFactors (mapShift fs) l)).sum :=
          sumIndValuesN' v d hv
            (f0.weight [v] * ((assignments ds).map (fun l => prodFactors (mapShift fs) l)).sum)

-- CEP:WHAT: Summing the chain head marginals over the whole head domain reassembles the chain total: the partition-like sum of chain weights over all assignments.
-- CEP:WHY: The marginals returned by sum-product elimination are lossless: their total is exactly the unnormalized chain mass, the analog of marginalSumTotal for the multiplicative chain semantics.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: all domains are finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem chainHeadMarginalSum (d : Nat) (ds : List Nat) (f0 : Factor) (fs : List Factor) :
    ((valuesN d).map (fun v => ((assignments (d :: ds)).map
      (fun l => if l.getD 0 0 = v then chainWeight f0 fs l else 0)).sum)).sum
      = ((assignments (d :: ds)).map (chainWeight f0 fs)).sum := by
  have hswap := sumSwapGen (valuesN d) (assignments (d :: ds))
    (fun a l => if l.getD 0 0 = a then chainWeight f0 fs l else 0)
  have hcongr := sumMapCongrPartition (assignments (d :: ds))
    (fun l => ((valuesN d).map (fun a => if l.getD 0 0 = a then chainWeight f0 fs l else 0)).sum)
    (chainWeight f0 fs)
    (fun l hl =>
      sumIndValuesN (l.getD 0 0) d
        (by
          have hbd := assignmentsBounded (d :: ds) l hl 0
            (by have hlen : (d :: ds).length = ds.length + 1 := rfl; omega)
          rwa [getD_cons_zero d ds] at hbd)
        (chainWeight f0 fs l))
  calc ((valuesN d).map (fun v => ((assignments (d :: ds)).map
      (fun l => if l.getD 0 0 = v then chainWeight f0 fs l else 0)).sum)).sum
      = ((assignments (d :: ds)).map (fun l => ((valuesN d).map
          (fun a => if l.getD 0 0 = a then chainWeight f0 fs l else 0)).sum)).sum := hswap
    _ = ((assignments (d :: ds)).map (chainWeight f0 fs)).sum := hcongr
