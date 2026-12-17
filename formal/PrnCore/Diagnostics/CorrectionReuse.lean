/- CEP:FILE: formal/PrnCore/Diagnostics/CorrectionReuse.lean
CEP:WHAT: The incremental cell-reuse weight identities of the closed-loop model correction of design.md section 65.4: the multiplicative factor-list weight prodWeight (the product of the factor potentials over an assignment, defined locally because the frozen jointWeight of Basic.lean aggregates factor weights by summation, the energy semantics, exactly as Regression.lean and Inference/SumProduct.lean define their product semantics locally), its non-negativity under non-negative factors, the appended-factor identity prodWeightAppend (the weight of a factor list with one factor appended equals the cached list product times the appended factor's weight; the added_factor candidate reuse), the replace-at list construction with its two structural reduction lemmas, and the replaced-factor identity prodReplaceAt (the product of a factor list with one factor replaced times the replaced factor's weight equals the original product times the replacement's weight; the alternative_distribution candidate reuse).
CEP:WHY: design.md section 79.2 requires each developed candidate to carry the formal correctness arguments for its applicable obligations, and the third goal-directed improvement cycle (si-cycle-003, campaign PRN-SI-GOAL-002 of section 79.5) targets the per-candidate re-enumeration limitation of run_correction_loop in prn_core/diagnostics/correction.py: the candidate reuses the cached base enumeration and the cached per-factor value columns and reconstructs the corrected weights by one appended multiply or one in-place factor swap, so the two identities here are the machine-checked statements that the reconstructed product equals the direct product of the corrected factor list; the Python battery's exact zero-difference comparisons are the finite evidence and these theorems are the mathematical statement that the reuse is not an approximation at all.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every theorem is a full proof; a failing check here is a build failure. The identities are stated over the multiplicative semantics: the frozen jointWeight of Basic.lean sums factor weights (the energy semantics) and does not factor under the reuse, which is why prodWeight is defined here following the documented precedent of Regression.lean's jointProduct and SumProduct.lean's prodFactors.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); PrnCore.Basic supplies Factor, restrict, factorNonneg, and Prob (Rat). The finite rational model of Parts I through XIX is inherited unchanged: factor weights are rational functions on scope-value lists, and the lists are finite.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake env lean PrnCore/Diagnostics/CorrectionReuse.lean in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Diagnostics/CorrectionReuse.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none; the only inherited logical foundation is Lean's own (propext, Classical.choice, Quot.sound) through Lean core lemmas, and no proof-bridge constant is used.
-/

import PrnCore.Basic

/- Section 1: the multiplicative factor-list weight of the correction loop. -/

-- CEP:WHAT: The multiplicative factor-list weight of an assignment: the product of every factor's potential evaluated on the assignment restricted to that factor's scope (one for the empty list).
-- CEP:WHY: The Gibbs cell probabilities of the correction loop of prn_core/diagnostics/correction.py normalize exactly this product over the assignment enumeration (the array counterpart is assignment_weights of prn_core/inference/exact.py); the frozen jointWeight of Basic.lean aggregates factor weights by summation (the energy semantics), so the product semantics is defined locally following the documented precedents of Regression.lean's jointProduct and SumProduct.lean's prodFactors, to which this definition is token-identical (the atomic-file policy keeps them separate; a future unification is a documented possibility, never a silent merge).
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a definition.
-- CEP:ASSUMES: the factor list is finite; every scope index is within the assignment length for well-formed graphs (restrict falls back to zero out of range, as Basic.lean documents).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: the theorems of this module.
-- CEP:SECURITY: no untrusted input.
def prodWeight : List Factor → List Nat → Prob
  | [], _ => 1
  | f :: fs, a => f.weight (restrict a f.scope) * prodWeight fs a

-- CEP:WHAT: The multiplicative weight of a list of non-negative factors is non-negative.
-- CEP:WHY: The correction loop normalizes the weights into cell probabilities, so the non-negativity of the reused product is the precondition of the normalization; this is the multiplicative counterpart of Basic.lean's jointWeightNonneg.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: every factor of the list is non-negative (factorNonneg).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem prodWeightNonneg (fs : List Factor) (a : List Nat)
    (h : ∀ f ∈ fs, factorNonneg f) : 0 ≤ prodWeight fs a := by
  induction fs with
  | nil => exact Rat.le_refl
  | cons f fs' ih =>
    have hhead : 0 ≤ f.weight (restrict a f.scope) :=
      h f List.mem_cons_self (restrict a f.scope)
    have htail : 0 ≤ prodWeight fs' a :=
      ih (fun g hg => h g (List.mem_cons_of_mem _ hg))
    exact Rat.mul_nonneg hhead htail

/- Section 2: the appended-factor identity (the added-factor candidate reuse). -/

-- CEP:WHAT: The appended-factor identity: the multiplicative weight of a factor list with one factor appended equals the cached product of the original list times the appended factor's weight on the assignment restriction.
-- CEP:WHY: This is the machine-checked statement of the added_factor reuse of the third goal-directed improvement cycle: the corrected factor list of an added_factor candidate is exactly the base list with the candidate's factor appended (apply_candidate of prn_core/diagnostics/correction.py), so the cached base product times one gathered column of the appended factor equals the direct product of the corrected list; the identity holds over the rationals exactly, which is why the float32 reuse replicating the multiplication order reproduces the direct enumeration bitwise (the recorded conditional obligation's argument).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the factor list is finite; the restriction aligns with the appended factor's scope.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem prodWeightAppend (fs : List Factor) (f : Factor) (a : List Nat) :
    prodWeight (fs ++ [f]) a
      = prodWeight fs a * f.weight (restrict a f.scope) := by
  induction fs with
  | nil =>
    show f.weight (restrict a f.scope) * 1 = 1 * f.weight (restrict a f.scope)
    rw [Rat.mul_one, Rat.one_mul]
  | cons f0 fs' ih =>
    show f0.weight (restrict a f0.scope) * prodWeight (fs' ++ [f]) a
        = f0.weight (restrict a f0.scope) * prodWeight fs' a
          * f.weight (restrict a f.scope)
    rw [ih, Rat.mul_assoc]

/- Section 3: the replaced-factor identity (the alternative_distribution candidate reuse). -/

-- CEP:WHAT: The replace-at list construction: replacing the factor at the given index with the replacement factor, keeping every other factor and the list order.
-- CEP:WHY: The corrected factor list of an alternative_distribution candidate is exactly the base list with the unary factor of the candidate's variable replaced in place (apply_candidate of prn_core/diagnostics/correction.py), so the construction here is the list counterpart of that replacement and the identity below is its reuse statement.
-- CEP:STATUS: complete
-- CEP:FAILURE: an index at or beyond the list length returns the list unchanged (the structural analogue of the Python constructor's unknown-kind path that also returns the base factors unchanged, not of its no-unary path, which appends), which the bounded hypothesis of the identity excludes.
-- CEP:ASSUMES: the index bounds the list for the identity's hypothesis.
-- CEP:COST: linear in the list prefix to the index.
-- CEP:EVIDENCE: theorem prodReplaceAt.
-- CEP:SECURITY: no untrusted input.
def replaceAt : List Factor → Nat → Factor → List Factor
  | [], _, _ => []
  | _ :: fs, 0, f' => f' :: fs
  | f :: fs, n + 1, f' => f :: replaceAt fs n f'

-- CEP:WHAT: The structural reduction of the replacement at the head index: the product of the replaced list is the replacement's weight times the tail product.
-- CEP:WHY: The base case of the replaced-factor identity; definitional.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: theorem prodReplaceAt.
-- CEP:SECURITY: no untrusted input.
theorem prodReplaceAtZero (f : Factor) (fs : List Factor) (f' : Factor)
    (a : List Nat) :
    prodWeight (replaceAt (f :: fs) 0 f') a
      = f'.weight (restrict a f'.scope) * prodWeight fs a := rfl

-- CEP:WHAT: The structural reduction of the replacement at a successor index: the product of the replaced list is the head factor's weight times the product of the replaced tail.
-- CEP:WHY: The induction step of the replaced-factor identity; definitional.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: theorem prodReplaceAt.
-- CEP:SECURITY: no untrusted input.
theorem prodReplaceAtSucc (f : Factor) (fs : List Factor) (n : Nat) (f' : Factor)
    (a : List Nat) :
    prodWeight (replaceAt (f :: fs) (n + 1) f') a
      = f.weight (restrict a f.scope) * prodWeight (replaceAt fs n f') a := rfl


/- Section 4: the general replaced-factor identity. -/

-- CEP:WHAT: The left-commutativity shuffle of rational multiplication, stated once here as the local helper the identity's base case normalizes with.
-- CEP:WHY: Lean 4 core carries Rat.mul_assoc and Rat.mul_comm but no mul_left_comm, and the replacement identity's base case is a pure associativity-commutativity normalization of the two equal products; the shuffle is the same statement Diagnostics/SBC.lean declares under its own local name ratMulLeftComm, restated here under a distinct name following the repository's local-helper precedent (SBC.lean's ratSumMulLeft versus PredictiveChecks.lean's sumMulLeftConst).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: theorem prodReplaceAt.
-- CEP:SECURITY: no untrusted input.
theorem ratMulSwapLeft (a b c : Rat) : a * (b * c) = b * (a * c) := by
  rw [← Rat.mul_assoc, Rat.mul_comm a b, Rat.mul_assoc]

-- CEP:WHAT: The replaced-factor identity: the product of a factor list with the factor at the bounded index replaced, times the replaced factor's weight on the assignment restriction, equals the original product times the replacement's weight.
-- CEP:WHY: This is the machine-checked statement of the alternative_distribution reuse of the third goal-directed improvement cycle: the corrected factor list of the candidate is the base list with one unary factor replaced in place, and the identity states that the in-place swap's product is exactly the original product rescaled by the replacement-over-replaced weight ratio (stated multiplicatively so no division hypothesis is needed); the in-place chain reconstruction of the candidate replicates the original multiplication order factor by factor, so over the rationals the identity is exact and over float32 the replication is bitwise, which the recorded conditional obligation argues.
-- CEP:STATUS: complete
-- CEP:FAILURE: the bounded-index hypothesis is required: the replacement at an out-of-range index is the identity function on the list, and the get of the replaced factor is undefined there, so the hypothesis is the boundary, never silently dropped.
-- CEP:ASSUMES: the index bounds the list; the assignment restriction aligns with both factors' scopes.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.

theorem prodReplaceAt (fs : List Factor) (i : Nat) (hi : i < fs.length)
    (f' : Factor) (a : List Nat) :
    prodWeight (replaceAt fs i f') a
        * (fs.get ⟨i, hi⟩).weight (restrict a (fs.get ⟨i, hi⟩).scope)
      = prodWeight fs a * f'.weight (restrict a f'.scope) := by
  have hgen : ∀ (fs' : List Factor) (k : Nat) (hk : k < fs'.length),
      prodWeight (replaceAt fs' k f') a
        * (fs'.get ⟨k, hk⟩).weight (restrict a (fs'.get ⟨k, hk⟩).scope)
      = prodWeight fs' a * f'.weight (restrict a f'.scope) := by
    intro fs'
    induction fs' with
    | nil =>
      intro k hk
      exact absurd hk (by simp)
    | cons f0 fs'' ih =>
      intro k hk
      cases k with
      | zero =>
        show (f'.weight (restrict a f'.scope) * prodWeight fs'' a)
            * f0.weight (restrict a f0.scope)
          = f0.weight (restrict a f0.scope) * prodWeight fs'' a
            * f'.weight (restrict a f'.scope)
        simp [Rat.mul_assoc, Rat.mul_comm, ratMulSwapLeft]
      | succ j =>
        have _hk' : j + 1 < fs''.length + 1 := hk
        have hj : j < fs''.length := by omega
        have hih := ih j hj
        have hget : ((f0 :: fs'').get ⟨j + 1, hk⟩).weight
            (restrict a ((f0 :: fs'').get ⟨j + 1, hk⟩).scope)
            = (fs''.get ⟨j, hj⟩).weight
              (restrict a (fs''.get ⟨j, hj⟩).scope) := rfl
        calc prodWeight (replaceAt (f0 :: fs'') (j + 1) f') a
                * ((f0 :: fs'').get ⟨j + 1, hk⟩).weight
                    (restrict a ((f0 :: fs'').get ⟨j + 1, hk⟩).scope)
            = f0.weight (restrict a f0.scope)
                * prodWeight (replaceAt fs'' j f') a
                * ((f0 :: fs'').get ⟨j + 1, hk⟩).weight
                    (restrict a ((f0 :: fs'').get ⟨j + 1, hk⟩).scope) :=
                rfl
          _ = f0.weight (restrict a f0.scope)
                * (prodWeight (replaceAt fs'' j f') a
                  * (fs''.get ⟨j, hj⟩).weight
                    (restrict a (fs''.get ⟨j, hj⟩).scope)) := by
                rw [Rat.mul_assoc, hget]
          _ = f0.weight (restrict a f0.scope)
                * (prodWeight fs'' a * f'.weight (restrict a f'.scope)) := by
                rw [hih]
          _ = f0.weight (restrict a f0.scope) * prodWeight fs'' a
                * f'.weight (restrict a f'.scope) := by
                rw [Rat.mul_assoc]
  exact hgen fs i hi
