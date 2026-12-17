/- CEP:FILE: formal/PrnCore/Complexity/Verdict.lean
CEP:WHAT: The fueled execution semantics of the P versus NP campaign (plan.md sections 3.1, 3.2, and 7.2): the deterministic fueled verdict (none while the machine has neither accepted nor rejected within the fuel, some true at acceptance, some false at rejection, halting exactly at the named states), the nondeterministic fueled existential acceptance (some branch reaches the accept state within the fuel), and the machine-checked execution laws of the deterministic verdict: the accept-state and reject-state stability (a halted configuration keeps its verdict under every fuel) and the fuel monotonicity law (a verdict reached within a fuel is reached unchanged within every larger fuel).
CEP:WHY: plan.md section 7.2 requires explicit fuel or resource bounds so a bounded simulation is never silently read as an unbounded halting computation, and sections 3.1 and 3.2 require deterministic and nondeterministic acceptance to be separate explicit notions; the option verdict makes the none case (no verdict within the fuel) unambiguous, the Boolean branch search makes existential acceptance decidable over the finite branch list exactly as plan.md section 3.2 defines it, and the monotonicity law is what lets the time classes be stated with any polynomially dominating bound (a bigger fuel never changes a reached verdict), which the DTIME domination lemma of the complexity layer consumes.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every theorem is a full proof; a failing check here is a build failure.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); imports PrnCore.Complexity.Machine for the machine model. The fuel is a natural number of permitted transitions; a fuel of zero still reads the current state, so a machine whose start state is its accept state accepts within every fuel including zero; the deterministic verdict is a partial function of the fuel (none means no verdict yet, never a hidden rejection), and the nondeterministic acceptance quantifies existentially over the finite branch lists of Machine.lean only.
CEP:COST: compile-time only; the fueled functions are structural recursions on the fuel.
CEP:EVIDENCE: lake env lean PrnCore/Complexity/Verdict.lean in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Complexity/Verdict.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none; only Lean's own logical foundation through core lemmas.
CEP:FV-REFINEMENT: none; the Lean development is the artifact itself, with no extracted or hand written executable counterpart to refine.
-/

import PrnCore.Complexity.Machine

/- Section 1: the deterministic fueled verdict (plan.md sections 3.1 and 7.2). -/

-- CEP:WHAT: The deterministic fueled verdict: the verdict of running the machine from a configuration for at most the given number of transitions, where some true is acceptance, some false is rejection, and none is the absence of a verdict within the fuel.
-- CEP:WHY: plan.md section 7.2 requires explicit fuel so no bounded run is ever read as an unbounded halting computation; the option return type keeps the three outcomes (accept, reject, no verdict yet) and the nontermination case distinct, and reading the state at fuel zero keeps a machine that starts halted verdicted within every fuel, so the accept-state stability and the monotonicity law below have no fuel corner cases.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; total on all machines, fuels, and configurations.
-- CEP:ASSUMES: cmpStep of PrnCore.Complexity.Machine; the accept and reject states are the only halting states.
-- CEP:COST: linear in the fuel.
-- CEP:EVIDENCE: the stability and monotonicity theorems of this module.
-- CEP:SECURITY: no untrusted input.
def cmpDetVerdict (m : CmpMachine) : Nat → CmpConfig → Option Bool
  | 0, c =>
      if c.state = m.acceptState then some true
      else if c.state = m.rejectState then some false
      else none
  | t + 1, c =>
      if c.state = m.acceptState then some true
      else if c.state = m.rejectState then some false
      else
        match cmpStep m c with
        | none => none
        | some c' => cmpDetVerdict m t c'

-- CEP:WHAT: The accept-state stability law: a configuration at the accept state has verdict some true under every fuel.
-- CEP:WHY: plan.md section 7.1 requires acceptance explicit; the stability law is the halted base case of every fueled-execution argument and the zero-fuel corner of the monotonicity proof, and stating it for every fuel at once keeps those consumers one application each.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the accept state is halting.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: theorem cmpDetVerdictMono.
-- CEP:SECURITY: no untrusted input.
theorem cmpDetVerdictAcceptState (m : CmpMachine) (c : CmpConfig)
    (hacc : c.state = m.acceptState) (t : Nat) :
    cmpDetVerdict m t c = some true := by
  cases t with
  | zero =>
      simp only [cmpDetVerdict]
      rw [ite_eq_left hacc]
  | succ t =>
      simp only [cmpDetVerdict]
      rw [ite_eq_left hacc]

-- CEP:WHAT: The reject-state stability law: a configuration at the reject state (and not at the accept state) has verdict some false under every fuel.
-- CEP:WHY: plan.md section 7.1 requires rejection explicit and separate from nontermination; the stability law is the rejection base case, and the non-acceptance hypothesis is what keeps the two named states' verdicts distinct even for a machine that declares them equal, which the stability laws then expose instead of hiding.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the reject state is halting; the configuration is not at the accept state.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: theorem cmpDetVerdictMono.
-- CEP:SECURITY: no untrusted input.
theorem cmpDetVerdictRejectState (m : CmpMachine) (c : CmpConfig)
    (hrej : c.state = m.rejectState) (hne : ¬ c.state = m.acceptState) (t : Nat) :
    cmpDetVerdict m t c = some false := by
  cases t with
  | zero =>
      simp only [cmpDetVerdict]
      rw [ite_eq_right hne, ite_eq_left hrej]
  | succ t =>
      simp only [cmpDetVerdict]
      rw [ite_eq_right hne, ite_eq_left hrej]

-- CEP:WHAT: The fuel monotonicity law of the deterministic verdict: a verdict reached within a fuel is reached, unchanged, within every larger fuel.
-- CEP:WHY: plan.md section 3.1 defines the worst-case time as a transition count the machine must not exceed, so a machine meeting a bound also meets every dominating bound; this law is the machine-checked form of that principle, the exact lemma the DTIME bound-domination law of the complexity layer consumes, and its proof is the structural induction that splits the first fuel step into the halted cases (settled by the stability laws) and the stepping case (settled by the induction hypothesis on the successor configuration).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the accept-state and reject-state stability laws of this module.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpDetVerdictMono (m : CmpMachine) (t t' : Nat) (c : CmpConfig) (v : Bool)
    (h : cmpDetVerdict m t c = some v) :
    cmpDetVerdict m (t + t') c = some v := by
  induction t generalizing c with
  | zero =>
      simp only [cmpDetVerdict] at h
      split at h
      · next hacc' =>
          have hv : true = v := Option.some.inj h
          subst hv
          rw [Nat.zero_add]
          exact cmpDetVerdictAcceptState m c hacc' t'
      · next hne' =>
          split at h
          · next hrej' =>
              have hv : false = v := Option.some.inj h
              subst hv
              rw [Nat.zero_add]
              exact cmpDetVerdictRejectState m c hrej' hne' t'
          · exact absurd h (by simp)
  | succ t ih =>
      have hfuel : t + 1 + t' = (t + t') + 1 := by omega
      rw [hfuel]
      simp only [cmpDetVerdict] at h ⊢
      split at h
      · next hacc' =>
          rw [ite_eq_left hacc']
          exact h
      · next hne' =>
          split at h
          · next hrej' =>
              rw [ite_eq_right hne', ite_eq_left hrej']
              exact h
          · next hbad =>
              rw [ite_eq_right hne', ite_eq_right hbad]
              cases hc : cmpStep m c with
              | none =>
                  rw [hc] at h
                  exact absurd h (by simp)
              | some c' =>
                  rw [hc] at h
                  exact ih c' h

/- Section 2: the nondeterministic fueled acceptance (plan.md sections 3.2 and 7.2). -/

-- CEP:WHAT: The nondeterministic fueled existential acceptance: whether some branch of the machine reaches the accept state from the configuration within the fuel, computed as the decidable disjunction over the finite branch list of each step.
-- CEP:WHY: plan.md section 3.2 defines nondeterministic acceptance as the acceptance of at least one valid computation branch and requires that notion to be distinct from the behavior of any selected or simulated branch; the Boolean branch search states existential acceptance as a decidable finite disjunction exactly once, with the reject state settling false and the accept state settling true, so the branch semantics and the acceptance semantics can never silently merge, and the fuel keeps the bounded search explicit per plan.md section 7.2.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; total on all machines, fuels, and configurations.
-- CEP:ASSUMES: cmpNStep of PrnCore.Complexity.Machine; the branch lists are finite by construction; the accept state is checked first, so a machine declaring one state both accept and reject accepts there.
-- CEP:COST: exponential in the fuel in the worst case: the branch search may visit the entire depth-fuel computation tree (the product of the branch-list lengths along each path); linear in the fuel only when every branch list holds at most one element, the deterministic conversion case.
-- CEP:EVIDENCE: the nondeterministic fuel lemmas of PrnCore.Complexity.NTIME.
-- CEP:SECURITY: no untrusted input.
def cmpNAcceptsFrom (m : CmpNMachine) : Nat → CmpConfig → Bool
  | 0, c => decide (c.state = m.acceptState)
  | t + 1, c =>
      if c.state = m.acceptState then true
      else if c.state = m.rejectState then false
      else (cmpNStep m c).any (cmpNAcceptsFrom m t)
