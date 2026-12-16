/- CEP:FILE: formal/PrnCore/Foundations.lean
CEP:WHAT: Enumeration and finite-sum foundations for the PRN Lean formalization: domain value lists, cartesian assignment enumeration, positional access equations, domain boundedness of enumerated assignments, and the finite list-sum lemmas (zero sums, the addition interchange law, sum distribution, and double-sum commutation).
CEP:WHY: These are the lowest-level shared facts of the discrete probabilistic core: exact marginalization, the partition function, and sum-product correctness all reduce to them. Isolating them keeps every file inside the atomic file line limit while preserving one frozen import surface (PrnCore.Basic re-imports this module transitively).
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every declaration is a definition or a complete proof; there is no failure path.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain as leanprover/lean4:v4.37.0); finite domains given positionally.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI (formal/); zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Foundations.lean
CEP:FV-SORRY-COUNT: 0
-/

import Init.Data.Rat.Lemmas
import Init.Data.Rat.Basic

/- Section 2: cartesian enumeration of assignments over finite domains. -/

-- CEP:WHAT: A list of rational zeros sums to zero.
-- CEP:WHY: Base case of sum-swap and indicator-sum manipulations in the marginalization and sum-product proofs.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sumZero (l : List Rat) : (l.map (fun _ => (0 : Rat))).sum = 0 := by
  induction l with
  | nil => rw [List.map_nil, List.sum_nil]
  | cons head tail ih => rw [List.map_cons, List.sum_cons, ih, Rat.add_zero]

-- CEP:WHAT: The interchange law of ordered commutative addition: (a + b) + (c + d) = (a + c) + (b + d).
-- CEP:WHY: Distributing a sum over a pointwise addition and swapping double sums both bottom out in this rearrangement.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratAddInterchange (a b c d : Rat) : (a + b) + (c + d) = (a + c) + (b + d) := by
  calc (a + b) + (c + d)
      = a + (b + (c + d)) := Rat.add_assoc a b (c + d)
    _ = a + ((b + c) + d) := by rw [← Rat.add_assoc b c d]
    _ = a + ((c + b) + d) := by rw [Rat.add_comm b c]
    _ = a + (c + (b + d)) := by rw [Rat.add_assoc c b d]
    _ = (a + c) + (b + d) := by rw [← Rat.add_assoc a c (b + d)]

-- CEP:WHAT: Sum of a pointwise sum equals the sum of the two component sums.
-- CEP:WHY: Swapping the order of double sums in marginalization and sum-product correctness proofs requires distributing a sum over a pointwise addition first.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sumDistrib (m : List Nat) (p q : Nat → Rat) :
    (m.map (fun x => p x + q x)).sum = (m.map p).sum + (m.map q).sum := by
  induction m with
  | nil =>
    rw [List.map_nil, List.sum_nil, List.map_nil, List.sum_nil, List.map_nil, List.sum_nil, Rat.add_zero]
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, ih]
    exact ratAddInterchange (p head) (q head) (tail.map p).sum (tail.map q).sum

-- CEP:WHAT: Auxiliary nil split for double-sum commutation.
-- CEP:WHY: Isolated lemma so the inner induction runs in a clean context free of outer hypotheses.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sumSwapNil (m : List Nat) (f : Nat → Nat → Rat) :
    (m.map (fun x => ([].map (fun a => f a x)).sum)).sum = 0 := by
  induction m with
  | nil => rw [List.map_nil, List.sum_nil]
  | cons headx tailx ihx =>
    rw [List.map_cons, List.sum_cons, List.map_nil, List.sum_nil, ihx, Rat.zero_add]

-- CEP:WHAT: Auxiliary cons split for double-sum commutation.
-- CEP:WHY: Isolated lemma so the inner induction runs in a clean context free of outer hypotheses.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The lists are finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sumSwapCons (head : Nat) (tail : List Nat) (m : List Nat) (f : Nat → Nat → Rat) :
    (m.map (fun x => ((head :: tail).map (fun a => f a x)).sum)).sum
    = (m.map (f head)).sum + (m.map (fun x => (tail.map (fun a => f a x)).sum)).sum := by
  induction m with
  | nil =>
    rw [List.map_nil, List.sum_nil, List.map_nil, List.sum_nil, List.map_nil, List.sum_nil,
      Rat.add_zero]
  | cons headx tailx ihx =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, List.map_cons,
      List.sum_cons, ihx, List.map_cons, List.sum_cons]
    exact ratAddInterchange (f head headx) ((tail.map (fun a => f a headx)).sum)
      (tailx.map (f head)).sum (tailx.map (fun x => (tail.map (fun a => f a x)).sum)).sum

-- CEP:WHAT: Double sums over two finite lists commute.
-- CEP:WHY: The exact marginalization theorem and the sum-product correctness proof both swap the order of finite sums; this is the shared swap lemma.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Both lists are finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sumSwap (l : List Nat) (m : List Nat) (f : Nat → Nat → Rat) :
    (l.map (fun a => (m.map (f a)).sum)).sum
    = (m.map (fun x => (l.map (fun a => f a x)).sum)).sum := by
  induction l with
  | nil => rw [List.map_nil, List.sum_nil, sumSwapNil]
  | cons head tail ih => rw [List.map_cons, List.sum_cons, ih, sumSwapCons]


-- CEP:WHAT: The value list of a finite domain of the given size.
-- CEP:WHY: Domain enumeration is the basis of every joint assignment and every exact sum in the discrete core.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Domain sizes are natural numbers; PRN v0.1 variables are finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def valuesN : Nat → List Nat
  | 0 => []
  | Nat.succ n => n :: valuesN n

-- CEP:WHAT: All joint assignments of a list of finite domain sizes.
-- CEP:WHY: Exact inference sums over all joint assignments; this enumeration is the reference semantics of the full joint table.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Domains are finite and given positionally: variable i has domain size domains[i].
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def assignments : List Nat → List (List Nat)
  | [] => [[]]
  | d :: ds => (valuesN d).flatMap (fun v => (assignments ds).map (fun l => v :: l))

-- CEP:WHAT: Equation lemmas for List.getD on a cons.
-- CEP:WHY: Positional access into assignments is defined through List.getD; the recursion equations are definitional and collected here for rewrite use.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem getD_cons_zero (a : Nat) (l : List Nat) : (a :: l).getD 0 0 = a := rfl

-- CEP:WHAT: Successor-index equation for List.getD on a cons.
-- CEP:WHY: Positional access into assignments is defined through List.getD; the recursion equations are definitional and collected here for rewrite use.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem getD_cons_succ (a : Nat) (l : List Nat) (i : Nat) :
    (a :: l).getD (i + 1) 0 = l.getD i 0 := rfl

-- CEP:WHAT: Membership in a domain value list is the boundedness relation.
-- CEP:WHY: The indicator-sum lemma and the assignment domain property both reduce value membership to the order on Nat.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem mem_valuesN_iff (a d : Nat) : a ∈ valuesN d ↔ a < d := by
  induction d with
  | zero =>
    constructor
    · intro hmem; exact absurd hmem (by simp [valuesN])
    · intro hlt; exact absurd hlt (Nat.not_lt_zero a)
  | succ d ih =>
    constructor
    · intro hmem
      rcases List.mem_cons.mp hmem with hhead | htail
      · rw [hhead]; omega
      · have hbound : a < d := ih.mp htail
        omega
    · intro hlt
      rcases Nat.lt_or_ge a d with hlt' | hge'
      · exact List.mem_cons.mpr (Or.inr (ih.mpr hlt'))
      · have hhead : a = d := Nat.le_antisymm (Nat.le_of_succ_le_succ hlt) hge'
        exact List.mem_cons.mpr (Or.inl hhead)

-- CEP:WHAT: Every enumerated assignment is bounded by the domain sizes at every position.
-- CEP:WHY: The exact marginalization theorem needs each indicator variable to hit its domain; this is the shared domain-boundedness fact of the enumeration.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Domains are finite and positional.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem assignmentsBounded (ds : List Nat) :
    ∀ l ∈ assignments ds, ∀ i, i < ds.length → l.getD i 0 < ds.getD i 0 := by
  induction ds with
  | nil =>
    intro l hl i hi
    cases l with
    | nil =>
      have hlen : List.length ([] : List Nat) = 0 := rfl
      omega
    | cons head tail => exact absurd hl (by simp [assignments])
  | cons d dstail ih =>
    intro l hl i hi
    rw [assignments] at hl
    rcases List.mem_flatMap.mp hl with ⟨v, hv, hlist⟩
    rcases List.mem_map.mp hlist with ⟨l', hl', hdef⟩
    rw [← hdef]
    have hvbound : v < d := (mem_valuesN_iff v d).mp hv
    cases i with
    | zero =>
      have hdom : (d :: dstail).getD 0 0 = d := rfl
      rw [getD_cons_zero, hdom]
      exact hvbound
    | succ i' =>
      have hdom : (d :: dstail).getD (i' + 1) 0 = dstail.getD i' 0 := rfl
      have hlen : (d :: dstail).length = dstail.length + 1 := rfl
      have hi' : i' < dstail.length := by omega
      rw [getD_cons_succ, hdom]
      exact ih l' hl' i' hi'
