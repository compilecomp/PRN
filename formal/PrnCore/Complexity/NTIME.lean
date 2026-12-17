/- CEP:FILE: formal/PrnCore/Complexity/NTIME.lean
CEP:WHAT: The nondeterministic fueled-acceptance laws and the deterministic-to-nondeterministic acceptance bridge of the P versus NP campaign (plan.md sections 3.2 and 7.2): the accept-state and reject-state stability laws of the existential acceptance (a configuration at a halting state keeps its acceptance outcome under every fuel), the fuel-monotonicity law (an acceptance reached within a fuel is reached within every larger fuel, proved by induction with the witnessing branch extracted from the branch-list disjunction and rebuilt at the larger fuel), the conversion step law (the converted machine's step list is the empty list exactly when the deterministic step halts and the one-element successor list exactly when it steps), the initial-configuration identity of the conversion, the acceptance bridge theorem (the converted machine accepts from a configuration within a fuel exactly when the deterministic machine's fueled verdict from that configuration is acceptance), and the bridge's initial-configuration corollary (the converted machine's acceptance from its own initial configuration equals its acceptance from the deterministic machine's initial configuration).
CEP:WHY: plan.md section 3.2 defines nondeterministic acceptance as the acceptance of at least one valid computation branch and requires the formal semantics to distinguish existential acceptance from the behavior of any selected or simulated branch, and section 7.2 requires explicit fuel or resource bounds so a bounded simulation is never silently read as an unbounded halting computation; the stability and monotonicity laws keep the fueled acceptance of Verdict.lean auditable under exactly those two demands, the conversion laws reduce the converted machine's step and initial configuration to the deterministic machine's own, and the bridge theorem composes them into the machine-checked statement that reading a deterministic machine as a one-branch nondeterministic machine preserves acceptance exactly at every fuel. This module is the acceptance bridge the P subset NP theorem of the campaign consumes (theorem cmpPSubsetNP of PrnCore.Complexity.PEqualsNP), so the inclusion is one bridge application with no hidden simulation argument.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every theorem is a full proof; a failing check here is a build failure.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); imports PrnCore.Complexity.Machine for the machine model and the conversion cmpOfDet, and PrnCore.Complexity.Verdict for cmpNAcceptsFrom and cmpDetVerdict. The fuel is a natural number of permitted transitions, inherited unchanged from Verdict.lean, so a fuel of zero still reads the current state; the accept state is checked first, so a machine declaring one state both accept and reject accepts there.
CEP:COST: compile-time only; the theorems are proofs over the already-fueled definitions.
CEP:EVIDENCE: lake env lean PrnCore/Complexity/NTIME.lean in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Complexity/NTIME.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none; only Lean's own logical foundation through core lemmas.
CEP:FV-REFINEMENT: none; the Lean development is the artifact itself, with no extracted or hand written executable counterpart to refine.
-/

import PrnCore.Complexity.Machine
import PrnCore.Complexity.Verdict

/- Section 1: the fueled-acceptance stability and monotonicity laws (plan.md sections 3.2 and 7.2). -/

-- CEP:WHAT: The accept-state stability law of the nondeterministic fueled acceptance: a configuration at the accept state is accepted under every fuel.
-- CEP:WHY: plan.md section 3.2 requires acceptance to be explicit and separate from any simulated branch; the law is the halted base case of the monotonicity proof below, and stating it for every fuel at once keeps that consumer one application each.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the accept state is halting; the fuel-zero case reads the current state, exactly as in Verdict.lean.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpNAcceptsFromAcceptState (m : CmpNMachine) (c : CmpConfig)
    (hacc : c.state = m.acceptState) (t : Nat) :
    cmpNAcceptsFrom m t c = true := by
  cases t with
  | zero =>
      simp only [cmpNAcceptsFrom]
      exact decide_eq_true hacc
  | succ t =>
      simp only [cmpNAcceptsFrom]
      rw [ite_eq_left hacc]

-- CEP:WHAT: The reject-state stability law of the nondeterministic fueled acceptance: a configuration at the reject state, and not at the accept state, is not accepted under any fuel.
-- CEP:WHY: plan.md section 3.2 requires the existential acceptance to settle false at the reject state; the non-acceptance hypothesis keeps the two named states' outcomes distinct even for a machine that declares them equal, mirroring the deterministic stability law of Verdict.lean.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the configuration is not at the accept state; the accept state is checked first.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpNAcceptsFromRejectState (m : CmpNMachine) (c : CmpConfig)
    (hrej : c.state = m.rejectState) (hne : ¬ c.state = m.acceptState) (t : Nat) :
    cmpNAcceptsFrom m t c = false := by
  cases t with
  | zero =>
      simp only [cmpNAcceptsFrom]
      exact decide_eq_false hne
  | succ t =>
      simp only [cmpNAcceptsFrom]
      rw [ite_eq_right hne, ite_eq_left hrej]

-- CEP:WHAT: The fuel monotonicity law of the nondeterministic fueled acceptance: an acceptance reached within a fuel is reached within every larger fuel.
-- CEP:WHY: plan.md section 3.2 defines acceptance existentially over valid computation branches and section 7.2 requires the bounded branch search to carry its fuel explicitly; the induction extracts a witnessing branch from the finite branch-list disjunction, applies the induction hypothesis at that branch, and rebuilds the disjunction at the larger fuel, so the existential acceptance is never confused with a single simulated branch while the fuel grows.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the accept-state stability law of this module (the reject-state case closes by the guard's own contradiction, no stability law consumed); List.any_eq_true of Lean 4 core for the witness extraction; the fuel arithmetic of the successor case is closed by omega exactly as in the monotonicity proof of Verdict.lean.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpNAcceptsMono (m : CmpNMachine) (t t' : Nat) (c : CmpConfig)
    (h : cmpNAcceptsFrom m t c = true) :
    cmpNAcceptsFrom m (t + t') c = true := by
  induction t generalizing c with
  | zero =>
      simp only [cmpNAcceptsFrom] at h
      rw [decide_eq_true_iff] at h
      rw [Nat.zero_add]
      exact cmpNAcceptsFromAcceptState m c h t'
  | succ t ih =>
      have hfuel : t + 1 + t' = (t + t') + 1 := by omega
      rw [hfuel]
      simp only [cmpNAcceptsFrom] at h ⊢
      split at h
      · next hacc' =>
          rw [ite_eq_left hacc']
      · next hne' =>
          split at h
          · next hrej' => exact absurd h (by simp)
          · next hbad' =>
              rw [ite_eq_right hne', ite_eq_right hbad']
              rw [List.any_eq_true] at h ⊢
              obtain ⟨c', hc'mem, hc'acc⟩ := h
              exact ⟨c', hc'mem, ih c' hc'acc⟩

/- Section 2: the deterministic-to-nondeterministic step and initial-configuration bridge (plan.md section 3.2). -/

-- CEP:WHAT: The conversion step law: the step list of the converted machine is the empty list exactly when the deterministic step halts, and the one-element successor list exactly when the deterministic step moves.
-- CEP:WHY: the converted machine's step must be the deterministic step read as a singleton branch, so the length filter of Machine.lean's malformed-machine convention passes exactly when the deterministic length guard holds and the mapped branch is the deterministic successor; this law is what lets the acceptance bridge rewrite the converted machine's branch search into the deterministic step without any hidden simulation argument.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: cmpNStep, cmpStep, and cmpStepHalted of PrnCore.Complexity.Machine; the halted guards of the two step functions coincide because the conversion copies the named accept and reject states; the singleton branch list of cmpOfDet is restated by the show because the converted machine's transition must be unfolded to a literal singleton before the length-filter computation.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: theorem cmpOfDetVerdictIff.
-- CEP:SECURITY: no untrusted input.
theorem cmpOfDetStep (m : CmpMachine) (c : CmpConfig) :
    cmpNStep (cmpOfDet m) c = (match cmpStep m c with | none => [] | some c' => [c']) := by
  simp only [cmpNStep]
  show (if c.state = m.acceptState ∨ c.state = m.rejectState then ([] : List CmpConfig)
      else List.map (fun b => { state := b.1, tapes := cmpApplyActs b.2 c.tapes })
          (List.filter (fun b => decide (b.2.length = c.tapes.length))
            [m.trans c.state (c.tapes.map (fun t => t.head))])) =
    (match cmpStep m c with | none => [] | some c' => [c'])
  by_cases hguard : c.state = m.acceptState ∨ c.state = m.rejectState
  · rw [ite_eq_left hguard, cmpStepHalted m c hguard]
  · rw [ite_eq_right hguard]
    cases hc : cmpStep m c with
    | none =>
        simp only [cmpStep] at hc
        rw [ite_eq_right hguard] at hc
        split at hc
        · next hlen => exact absurd hc (by simp)
        · next hlen =>
            simp only [List.filter]
            rw [decide_eq_false hlen]
            rfl
    | some c' =>
        simp only [cmpStep] at hc
        rw [ite_eq_right hguard] at hc
        split at hc
        · next hlen =>
            rw [← Option.some.inj hc]
            simp only [List.filter]
            rw [decide_eq_true hlen]
            rfl
        · next hlen => exact absurd hc (by simp)

-- CEP:WHAT: The initial-configuration identity of the conversion: the converted machine's initial configuration on an input word is the deterministic machine's initial configuration.
-- CEP:WHY: the conversion copies every field, so the two placement rules of Machine.lean produce the same configuration by construction; stating the identity as a theorem keeps the bridge's initial-configuration corollary one rewrite.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the two initial-configuration definitions of PrnCore.Complexity.Machine.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI; theorem cmpOfDetInitialConfig closes by reflexivity.
-- CEP:SECURITY: no untrusted input.
theorem cmpOfDetInitialConfig (m : CmpMachine) (x : CmpWord) :
    cmpNInitialConfig (cmpOfDet m) x = cmpInitialConfig m x := rfl

/- Section 3: the acceptance bridge and its initial-configuration corollary (plan.md sections 3.2 and 7.2). -/

-- CEP:WHAT: The acceptance bridge: the converted machine accepts from a configuration within a fuel exactly when the deterministic machine's fueled verdict from that configuration is acceptance.
-- CEP:WHY: this is the deterministic-to-nondeterministic bridge the P subset NP theorem of the campaign consumes: the induction reduces the converted machine's branch search to the deterministic step through the conversion step law and closes both named-state cases by direct reduction of the halted branches, so a deterministic machine is a nondeterministic machine on the nose at every fuel, with the option verdict's none case (no verdict within the fuel) never conflated with rejection exactly as plan.md section 7.2 demands, and with the existential acceptance of plan.md section 3.2 preserved branch by branch.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the conversion step law of this module; the named-state guards are checked first on both sides, so the accept-state case is settled before the reject-state case in both semantics; the accept state is checked first on both sides, so the accept-state case is settled before the reject-state case in both semantics.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpOfDetVerdictIff (m : CmpMachine) (t : Nat) (c : CmpConfig) :
    cmpNAcceptsFrom (cmpOfDet m) t c = true ↔ cmpDetVerdict m t c = some true := by
  induction t generalizing c with
  | zero =>
      simp only [cmpNAcceptsFrom, cmpDetVerdict]
      by_cases hacc' : c.state = m.acceptState
      · rw [ite_eq_left hacc', decide_eq_true_iff]
        exact ⟨fun _ => rfl, fun _ => hacc'⟩
      · by_cases hrej' : c.state = m.rejectState
        · rw [ite_eq_right hacc', ite_eq_left hrej', decide_eq_true_iff]
          exact ⟨fun h => absurd h hacc', fun h => absurd h (by simp)⟩
        · rw [ite_eq_right hacc', ite_eq_right hrej', decide_eq_true_iff]
          exact ⟨fun h => absurd h hacc', fun h => absurd h (by simp)⟩
  | succ t ih =>
      simp only [cmpNAcceptsFrom, cmpDetVerdict]
      rw [show (cmpOfDet m).acceptState = m.acceptState from rfl,
          show (cmpOfDet m).rejectState = m.rejectState from rfl]
      by_cases hacc' : c.state = m.acceptState
      · rw [ite_eq_left hacc', ite_eq_left hacc']
        exact ⟨fun _ => rfl, fun _ => rfl⟩
      · by_cases hrej' : c.state = m.rejectState
        · rw [ite_eq_right hacc', ite_eq_right hacc', ite_eq_left hrej', ite_eq_left hrej']
          exact ⟨fun h => absurd h (by simp), fun h => absurd h (by simp)⟩
        · rw [ite_eq_right hacc', ite_eq_right hacc', ite_eq_right hrej', ite_eq_right hrej']
          rw [cmpOfDetStep m c]
          cases hc : cmpStep m c with
          | none =>
              exact ⟨fun h => absurd h (by simp), fun h => absurd h (by simp)⟩
          | some c' =>
              rw [List.any_eq_true]
              constructor
              · intro h
                obtain ⟨x, hx, hpt⟩ := h
                have hxe : x = c' := List.eq_of_mem_singleton hx
                subst hxe
                exact (ih _).mp hpt
              · intro h
                exact ⟨c', List.mem_cons_self, (ih c').mpr h⟩

-- CEP:WHAT: The bridge's initial-configuration corollary: the converted machine's acceptance from its own initial configuration on an input word equals its acceptance from the deterministic machine's initial configuration.
-- CEP:WHY: the P subset NP inclusion is stated over the machines' initial configurations on an input word; the corollary transports the bridge to that setting with the initial-configuration identity, so the next wave's inclusion theorem needs no separate placement argument.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the initial-configuration identity of the conversion.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpOfDetAcceptsFromDet (m : CmpMachine) (t : Nat) (x : CmpWord) :
    cmpNAcceptsFrom (cmpOfDet m) t (cmpNInitialConfig (cmpOfDet m) x) =
      cmpNAcceptsFrom (cmpOfDet m) t (cmpInitialConfig m x) := by
  rw [cmpOfDetInitialConfig m x]
