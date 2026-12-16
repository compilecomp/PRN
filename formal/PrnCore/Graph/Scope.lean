/- CEP:FILE: formal/PrnCore/Graph/Scope.lean
CEP:WHAT: Scope-level structure theorems for the PRN cartesian enumeration core: every enumerated assignment has exactly the domain-list length, the number of enumerated assignments equals the product of the domain sizes, restriction of an assignment to a scope preserves length and carries domain boundedness positionally through List.getD, and the per-variable domain value lists are duplicate-free.
CEP:WHY: The Graph module's edge theorems and the Energy/Inference modules' exact sums are stated over assignments of the frozen enumeration; these theorems pin the shape (length), the cardinality (product of domain sizes), and the positional boundedness of restrict so downstream proofs never re-derive enumeration invariants.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every declaration below is a complete proof; there is no failure path. The getD helper theorems are vacuous for out-of-range indices, which is exactly guarded by explicit length hypotheses.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain as leanprover/lean4:v4.37.0); builds on the frozen PrnCore.Basic. Domains are finite and positional.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI (formal/); zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Graph/Scope.lean
CEP:FV-SORRY-COUNT: 0
-/

import PrnCore.Basic

/- Section 1: shape of the cartesian enumeration. -/

-- CEP:WHAT: Every enumerated assignment has exactly the domain-list length.
-- CEP:WHY: Positional access into an assignment (List.getD i) is only meaningful when the
--   assignment aligns with the domain list; this is that alignment invariant.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The enumeration of PrnCore.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem assignmentsLength (ds : List Nat) : ∀ l ∈ assignments ds, l.length = ds.length := by
  induction ds with
  | nil =>
    intro l hl
    cases l with
    | nil => rfl
    | cons head tail => exact absurd hl (by simp [assignments])
  | cons d dstail ih =>
    intro l hl
    rw [assignments] at hl
    rcases List.mem_flatMap.mp hl with ⟨v, hv, hmap⟩
    rcases List.mem_map.mp hmap with ⟨l', hl', hdef⟩
    rw [← hdef]
    have h1 : (v :: l').length = Nat.succ l'.length := rfl
    have h2 : (d :: dstail).length = Nat.succ dstail.length := rfl
    rw [h1, h2, ih l' hl']

/- Section 2: counting the cartesian enumeration. -/

-- CEP:WHAT: The explicit product of a list of domain sizes.
-- CEP:WHY: The count of joint assignments is stated against this clean recursive definition
--   rather than a foldr lambda, keeping the counting theorem readable and rewritable.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def prodList : List Nat → Nat
  | [] => 1
  | d :: ds => d * prodList ds

-- CEP:WHAT: The value list of a finite domain has exactly the domain size as its length.
-- CEP:WHY: The counting theorem reduces the flatMap block over a domain to its size.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The valuesN enumeration of PrnCore.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem valuesN_length (d : Nat) : (valuesN d).length = d := by
  induction d with
  | zero => rfl
  | succ d ih =>
    have h1 : valuesN (Nat.succ d) = d :: valuesN d := rfl
    have h2 : (d :: valuesN d).length = Nat.succ (valuesN d).length := rfl
    rw [h1, h2, ih]

-- CEP:WHAT: Length of a flatMap of cons-extending maps: the inner list length times the outer.
-- CEP:WHY: This is the cartesian product counting step: enumerating v from l1 and extending
--   every inner list of l2 by v :: · yields l1.length * l2.length rows.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The lists are finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem length_flatMap_map (l1 : List Nat) (l2 : List (List Nat)) :
    (l1.flatMap (fun v => l2.map (fun l => v :: l))).length = l1.length * l2.length := by
  induction l1 with
  | nil =>
    have h1 : (List.flatMap (fun v => l2.map (fun l => v :: l)) ([] : List Nat))
        = ([] : List (List Nat)) := rfl
    have h2 : ([] : List (List Nat)).length = 0 := rfl
    have h3 : ([] : List Nat).length = 0 := rfl
    rw [h1, h2, h3, Nat.zero_mul]
  | cons h t ih =>
    rw [show (h :: t).flatMap (fun v => l2.map (fun l => v :: l))
          = l2.map (fun l => h :: l) ++ t.flatMap (fun v => l2.map (fun l => v :: l)) from rfl]
    rw [List.length_append, List.length_map, ih]
    have hlen : (h :: t).length = Nat.succ t.length := rfl
    rw [hlen, Nat.succ_mul]
    omega

-- CEP:WHAT: The cartesian enumeration counts exactly the product of the domain sizes.
-- CEP:WHY: Exact inference sums over all joint assignments; this cardinality is the size
--   of the full joint table and the base of any exhaustive-sum complexity argument.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Domains are finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem assignmentsCount (ds : List Nat) : (assignments ds).length = prodList ds := by
  induction ds with
  | nil => rfl
  | cons d dstail ih =>
    have hprod : prodList (d :: dstail) = d * prodList dstail := rfl
    rw [assignments, length_flatMap_map, valuesN_length, ih, hprod]

/- Section 3: shape of restriction. -/

-- CEP:WHAT: Restricting an assignment to a scope preserves the scope length.
-- CEP:WHY: A factor weight consumes the restricted values positionally; the length invariant
--   keeps those positional accesses in range.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The restrict definition of PrnCore.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem restrictLength (a scope : List Nat) : (restrict a scope).length = scope.length := by
  rw [restrict, List.length_map]

/- Section 4: positional boundedness through getD. -/

-- CEP:WHAT: getD of a mapped list is the map of getD, in range.
-- CEP:WHY: The central helper for positional access into restrict: entry j of
--   scope.map f equals f applied to entry j of the scope.
-- CEP:STATUS: complete
-- CEP:FAILURE: Vacuous for out-of-range j; guarded by the explicit length hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem getD_map (scope : List Nat) (f : Nat → Nat) :
    ∀ j, j < scope.length → (scope.map f).getD j 0 = f (scope.getD j 0) := by
  induction scope with
  | nil =>
    intro j hj
    exact absurd hj (by have h0 : ([] : List Nat).length = 0 := rfl; omega)
  | cons v rest ih =>
    intro j hj
    cases j with
    | zero => rw [List.map_cons, getD_cons_zero, getD_cons_zero]
    | succ i =>
      have hlen : (v :: rest).length = rest.length + 1 := rfl
      have hi : i < rest.length := by omega
      rw [List.map_cons, getD_cons_succ, getD_cons_succ]
      exact ih i hi

-- CEP:WHAT: getD in range is a member of the list.
-- CEP:WHY: Bridges positional access to list membership so scope hypotheses apply to
--   the individual restricted values.
-- CEP:STATUS: complete
-- CEP:FAILURE: Vacuous for out-of-range j; guarded by the explicit length hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem getD_mem (l : List Nat) : ∀ j, j < l.length → l.getD j 0 ∈ l := by
  induction l with
  | nil =>
    intro j hj
    exact absurd hj (by have h0 : ([] : List Nat).length = 0 := rfl; omega)
  | cons v rest ih =>
    intro j hj
    cases j with
    | zero =>
      rw [getD_cons_zero]
      exact List.mem_cons.mpr (Or.inl rfl)
    | succ i =>
      have hlen : (v :: rest).length = rest.length + 1 := rfl
      have hi : i < rest.length := by omega
      rw [getD_cons_succ]
      exact List.mem_cons.mpr (Or.inr (ih i hi))

-- CEP:WHAT: Every entry of the restriction is bounded by the domain of its scope variable.
-- CEP:WHY: Level 1 graph correctness: factor weights are evaluated on restricted values;
--   this theorem guarantees those values lie in the finite domain of their variable.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The scope variables index existing variables and the assignment is
--   positionally bounded (assignmentsBounded provides both for enumerated assignments).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem restrictBounded (ds scope a : List Nat)
    (hscope : ∀ v ∈ scope, v < ds.length)
    (habounded : ∀ i, i < ds.length → a.getD i 0 < ds.getD i 0) :
    ∀ j, j < scope.length → (restrict a scope).getD j 0 < ds.getD (scope.getD j 0) 0 := by
  intro j hj
  have h1 : (restrict a scope).getD j 0 = a.getD (scope.getD j 0) 0 :=
    calc (restrict a scope).getD j 0
        = (scope.map (fun v => a.getD v 0)).getD j 0 := rfl
      _ = (fun v => a.getD v 0) (scope.getD j 0) := getD_map scope (fun v => a.getD v 0) j hj
      _ = a.getD (scope.getD j 0) 0 := rfl
  rw [h1]
  have hv : scope.getD j 0 < ds.length := hscope (scope.getD j 0) (getD_mem scope j hj)
  exact habounded (scope.getD j 0) hv

/- Section 5: duplicate-freeness of the per-variable domains. -/

-- CEP:WHAT: The value list of a finite domain contains no duplicates.
-- CEP:WHY: Uniqueness of enumerated per-variable values underlies counting without
--   double bookkeeping in any future marginalization-over-domains argument.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The valuesN enumeration and mem_valuesN_iff of PrnCore.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem valuesN_nodup (d : Nat) : List.Nodup (valuesN d) := by
  induction d with
  | zero => exact List.nodup_nil
  | succ n ih =>
    rw [show valuesN (Nat.succ n) = n :: valuesN n from rfl]
    rw [List.nodup_cons]
    refine ⟨?_, ih⟩
    intro hmem
    have hn := (mem_valuesN_iff n n).mp hmem
    omega
