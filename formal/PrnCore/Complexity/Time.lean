/- CEP:FILE: formal/PrnCore/Complexity/Time.lean
CEP:WHAT: The complexity classes of the P versus NP campaign (plan.md sections 3.1, 3.2, and 7.2): the deterministic time class cmpInDTIME (a deterministic machine that reaches a verdict within the bound f of the input length on every input, stated as the isSome of the fueled verdict, with acceptance exactly on the members of the language), the nondeterministic time class cmpInNTIME (a nondeterministic machine whose fueled existential acceptance within the bound f is exactly the language), the classes cmpInP and cmpInNP as the unions over the explicit polynomial bounds c times (n plus one) to the k of plan.md section 3.1's permitted formulation, the campaign question cmpPEqualsNP (every language in cmpInNP is in cmpInP), the two verdict domination helpers (the isSome witness extraction and the dominating fuel law), the DTIME bound domination theorem (a machine meeting a bound meets every dominating bound), its successor bound corollary, the P and NP witness unpacking theorems, and the member acceptance theorems.
CEP:WHY: plan.md section 3.1 defines P as the class of the languages decided by deterministic machines within polynomial bounds, section 3.2 defines NP as the class of the languages accepted by nondeterministic machines within polynomial bounds, and section 7.2 requires the complexity layer to formalize the DTIME and NTIME conventions, P and NP, and the time bound monotonicity laws; these definitions are the campaign's canonical P and NP, the exact objects every later wave consumes (the verifier characterization of section 3.3, the reductions of section 4.1, the SAT layer of section 7.5, and the main theorem attempt of Phase 8), and the halting conjunct of cmpInDTIME is what keeps a bounded verdict a total worst case transition count so the bounded is never read as an unbounded halting computation, exactly as plan.md section 7.2 demands; the domination theorem is the machine checked form of that same monotonicity, so any polynomially dominating bound witnesses the same membership.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every theorem is a full proof; a failing check here is a build failure.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); imports the three foundation modules Word, Machine, and Verdict and adds nothing else: cmpWordLength of Word.lean is the input length, CmpMachine, CmpNMachine, cmpInitialConfig, and cmpNInitialConfig of Machine.lean are the machine model, and cmpDetVerdict, cmpNAcceptsFrom, and cmpDetVerdictMono of Verdict.lean are the fueled semantics and its monotonicity law; the polynomial bounds of the classes are the explicit c times (n plus one) to the k functions stated in the definitions, not compositions with the Poly.lean predicate (the explicit form is what keeps every input's fuel uniform, the property the review round verified is load bearing on the nondeterministic side where no halting conjunct exists). A cmpInDTIME membership witness is a machine that halts within the bound on every input, never a partially halted simulation.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake env lean PrnCore/Complexity/Time.lean in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Complexity/Time.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none declared; the proofs inherit only Lean's own logical foundation (propext, Classical.choice, Quot.sound) through core lemmas, and no proof bridge constant is used.
CEP:FV-REFINEMENT: none; the Lean development is the artifact itself, with no extracted or hand written executable counterpart to refine.
-/

import PrnCore.Complexity.Word
import PrnCore.Complexity.Machine
import PrnCore.Complexity.Verdict

/- Section 1: the time classes DTIME and NTIME (plan.md sections 3.1, 3.2, and 7.2). -/

-- CEP:WHAT: The deterministic time class: the language L is in DTIME of the bound f when some deterministic machine reaches a verdict within f of the input length on every input (the isSome conjunct of the fueled verdict) and its verdict is acceptance exactly on the members of L (the acceptance iff between the verdict being some true and membership).
-- CEP:WHY: plan.md sections 3.1 and 7.2 require the DTIME convention explicit over the canonical deterministic machine model with fuel, never reading a bounded simulation as an unbounded halting computation; splitting membership into the halting conjunct and the acceptance conjunct keeps the total worst case running time and the decided language separately auditable, and the halting conjunct is exactly what the reverse direction of the domination theorem consumes, so no dominating bound ever turns a total bound into a partial one.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a predicate.
-- CEP:ASSUMES: the fueled verdict cmpDetVerdict of Verdict.lean with its monotonicity law; the input length is cmpWordLength of Word.lean.
-- CEP:COST: constant per membership check.
-- CEP:EVIDENCE: theorems cmpInDTIMEDomination and cmpInDTIMEAcceptsMember.
-- CEP:SECURITY: no untrusted input.
def cmpInDTIME (L : CmpWord → Prop) (f : Nat → Nat) : Prop :=
  ∃ m : CmpMachine,
    (∀ x : CmpWord,
      (cmpDetVerdict m (f (cmpWordLength x)) (cmpInitialConfig m x)).isSome = true) ∧
    (∀ x : CmpWord,
      cmpDetVerdict m (f (cmpWordLength x)) (cmpInitialConfig m x) = some true ↔ L x)

-- CEP:WHAT: The nondeterministic time class: the language L is in NTIME of the bound f when some nondeterministic machine accepts within f of the input length exactly on the members of L, where acceptance is the fueled existential branch search of Verdict.lean.
-- CEP:WHY: plan.md sections 3.2 and 7.2 require the NTIME convention explicit with existential acceptance kept distinct from the behavior of any selected or simulated branch; the single iff states that acceptance law once over the finite branch search, and no halting conjunct is stated because the plan's NP definition quantifies existential acceptance only, keeping the nondeterministic model's halting freedom explicit instead of silently importing the deterministic totality.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a predicate.
-- CEP:ASSUMES: the fueled existential acceptance cmpNAcceptsFrom of Verdict.lean over the finite branch lists of Machine.lean; the input length is cmpWordLength of Word.lean.
-- CEP:COST: constant per membership check.
-- CEP:EVIDENCE: theorem cmpInNPAcceptsMember.
-- CEP:SECURITY: no untrusted input.
def cmpInNTIME (L : CmpWord → Prop) (f : Nat → Nat) : Prop :=
  ∃ m : CmpNMachine, ∀ x : CmpWord,
    cmpNAcceptsFrom m (f (cmpWordLength x)) (cmpNInitialConfig m x) = true ↔ L x

/- Section 2: P and NP and the campaign question (plan.md sections 3.1 and 3.2). -/

-- CEP:WHAT: The class P: the language L is in P when some explicit polynomial bound of the c times (n plus one) to the k form is a deterministic time bound of L.
-- CEP:WHY: plan.md sections 3.1 and 7.2 define P as the union of the deterministic time classes over the polynomial bounds; the union over the explicit bounds c times (n plus one) to the k states that union directly (the plan permits this exact equivalent formulation), and requiring the bound to be an explicit polynomial rather than an arbitrary polynomially bounded function is what keeps the class inside the plan's definition: an arbitrary bounded function could starve the fuel on selected input lengths, while an explicit bound is a single uniform polynomial every input consumes.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a predicate.
-- CEP:ASSUMES: cmpInDTIME of this module; the explicit bound convention of plan.md section 3.1's c times (n plus one) to the k form.
-- CEP:COST: constant per membership check.
-- CEP:EVIDENCE: theorem cmpInPWitness.
-- CEP:SECURITY: no untrusted input.
def cmpInP (L : CmpWord → Prop) : Prop :=
  ∃ c k : Nat, cmpInDTIME L (fun n => c * (n + 1) ^ k)

-- CEP:WHAT: The class NP: the language L is in NP when some explicit polynomial bound of the c times (n plus one) to the k form is a nondeterministic time bound of L.
-- CEP:WHY: plan.md sections 3.2 and 7.2 define NP as the union of the nondeterministic time classes over the polynomial bounds, and the union over the explicit bounds is that definition stated directly; the explicit form is load bearing on this side: NTIME membership carries no halting conjunct, so an arbitrary polynomially bounded function could equal zero on selected input lengths and starve the fuel exactly there, admitting languages outside the standard class, while an explicit c times (n plus one) to the k bound gives every input the uniform polynomial fuel the plan's union fixes.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a predicate.
-- CEP:ASSUMES: cmpInNTIME of this module; the explicit bound convention shared with cmpInP, so the two classes of the campaign question differ only in the machine model, never in the bound convention.
-- CEP:COST: constant per membership check.
-- CEP:EVIDENCE: theorem cmpInNPWitness.
-- CEP:SECURITY: no untrusted input.
def cmpInNP (L : CmpWord → Prop) : Prop :=
  ∃ c k : Nat, cmpInNTIME L (fun n => c * (n + 1) ^ k)

-- CEP:WHAT: The campaign question: P equals NP when every language in NP is also in P.
-- CEP:WHY: plan.md section 1 fixes the classical P versus NP question as the campaign's terminal objective and sections 3.1 and 3.2 define the two classes it ranges over; naming the proposition over the canonical classes keeps the eventual resolution (a proof of this proposition, or a separation witness refuting it) anchored to exactly the definitions of this module and to no model variant.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a proposition.
-- CEP:ASSUMES: cmpInNP and cmpInP of this module.
-- CEP:COST: constant.
-- CEP:EVIDENCE: lake env lean on this module in CI; zero unproven obligations.
-- CEP:SECURITY: no untrusted input.
def cmpPEqualsNP : Prop :=
  ∀ L : CmpWord → Prop, cmpInNP L → cmpInP L

/- Section 3: the verdict domination helpers (plan.md section 7.2). -/

-- CEP:WHAT: The halting witness extraction: a fueled verdict whose isSome holds is some verdict value.
-- CEP:WHY: The halting conjunct of cmpInDTIME states totality as the isSome of the verdict, while the monotonicity law of Verdict.lean and the acceptance law are stated over the some form; the bridge is proved once here (the none case contradicts the isSome hypothesis) so the domination theorem consumes a single lemma instead of repeating the case analysis at every use.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Option.isSome of Lean 4 core; the none case is refuted by simp on the rewritten hypothesis.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: theorem cmpInDTIMEDomination.
-- CEP:SECURITY: no untrusted input.
theorem cmpDetVerdictIsSomeWitness (m : CmpMachine) (t : Nat) (c : CmpConfig)
    (h : (cmpDetVerdict m t c).isSome = true) :
    ∃ v : Bool, cmpDetVerdict m t c = some v := by
  cases hv : cmpDetVerdict m t c with
  | none =>
      rw [hv] at h
      exact absurd h (by simp)
  | some v =>
      exact ⟨v, rfl⟩

-- CEP:WHAT: The verdict domination law: a verdict reached within a fuel t is reached, unchanged, within every dominating fuel u.
-- CEP:WHY: The DTIME domination theorem is the class level form of the fuel monotonicity of Verdict.lean; the helper splits the dominating fuel into the reached fuel plus the nonnegative remainder with omega and applies cmpDetVerdictMono once, keeping the class level proof free of arithmetic detail and reusable by every later bound analysis.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: cmpDetVerdictMono of Verdict.lean and omega over natural truncated subtraction.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: theorem cmpInDTIMEDomination.
-- CEP:SECURITY: no untrusted input.
theorem cmpDetVerdictDominate (m : CmpMachine) (t u : Nat) (hle : t ≤ u) (c : CmpConfig)
    (v : Bool) (h : cmpDetVerdict m t c = some v) : cmpDetVerdict m u c = some v := by
  have hu : u = t + (u - t) := by omega
  rw [hu]
  exact cmpDetVerdictMono m t (u - t) c v h

/- Section 4: the bound domination laws (plan.md section 7.2). -/

-- CEP:WHAT: The DTIME bound domination theorem: a language in DTIME of a bound f is in DTIME of every bound g that pointwise dominates f.
-- CEP:WHY: plan.md section 7.2 requires the time bound monotonicity results under stated hypotheses; the same machine witnesses the dominating bound in both conjuncts: the halting conjunct transports the reached verdict to the dominating fuel by cmpDetVerdictDominate, the acceptance reverse direction transports the verdict reached at g back to the verdict reached at f and identifies the two verdict values through the halting conjunct at f (the total bound is what makes the reverse direction hold, so a partial simulation never sneaks through), and the acceptance forward direction is one monotonicity step.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; the theorem is a full proof.
-- CEP:ASSUMES: cmpDetVerdictIsSomeWitness and cmpDetVerdictDominate of this module and the acceptance iff of the membership witness.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpInDTIMEDomination (L : CmpWord → Prop) (f g : Nat → Nat)
    (hmem : cmpInDTIME L f) (hle : ∀ n, f n ≤ g n) : cmpInDTIME L g := by
  obtain ⟨m, hhalt, hiff⟩ := hmem
  refine ⟨m, ?_, ?_⟩
  · intro x
    obtain ⟨v, hv⟩ :=
      cmpDetVerdictIsSomeWitness m (f (cmpWordLength x)) (cmpInitialConfig m x) (hhalt x)
    rw [cmpDetVerdictDominate m (f (cmpWordLength x)) (g (cmpWordLength x))
      (hle (cmpWordLength x)) (cmpInitialConfig m x) v hv]
    rfl
  · intro x
    constructor
    · intro h
      obtain ⟨v, hv⟩ :=
        cmpDetVerdictIsSomeWitness m (f (cmpWordLength x)) (cmpInitialConfig m x) (hhalt x)
      have hvg : cmpDetVerdict m (g (cmpWordLength x)) (cmpInitialConfig m x) = some v :=
        cmpDetVerdictDominate m (f (cmpWordLength x)) (g (cmpWordLength x))
          (hle (cmpWordLength x)) (cmpInitialConfig m x) v hv
      rw [hvg] at h
      have hv' : v = true := Option.some.inj h
      rw [hv'] at hv
      exact (hiff x).mp hv
    · intro h
      exact cmpDetVerdictDominate m (f (cmpWordLength x)) (g (cmpWordLength x))
        (hle (cmpWordLength x)) (cmpInitialConfig m x) true ((hiff x).mpr h)

-- CEP:WHAT: The successor bound corollary: a language in DTIME of a bound f is in DTIME of the bound that adds one to f.
-- CEP:WHY: This is the every domination consequence of plan.md section 7.2: a single bookkeeping step added to a bound keeps the class membership, and stating it as a named corollary gives the later encoding constructions (the pairing separators and the verification passes of the verifier layer) a one line bound adjustment law.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: cmpInDTIMEDomination of this module; the pointwise bound is the successor law of the natural order, proved by omega.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpInDTIMESuccBound (L : CmpWord → Prop) (f : Nat → Nat) (hmem : cmpInDTIME L f) :
    cmpInDTIME L (fun n => f n + 1) :=
  cmpInDTIMEDomination L f (fun n => f n + 1) hmem (fun n => by omega)

/- Section 5: the witness and member theorems (plan.md sections 3.1, 3.2, and 7.2). -/

-- CEP:WHAT: The P witness theorem: a language in P has an explicit polynomial deterministic time bound, with the constant and the exponent.
-- CEP:WHY: The class membership hides the witness behind the existential; the unpacking theorem gives the later constructions direct access to the explicit bound and the machine without unfolding the class definition at every use, and the statement is the class definition itself, so the proof is the definitional equality.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: cmpInP as defined.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpInPWitness (L : CmpWord → Prop) (hmem : cmpInP L) :
    ∃ c k : Nat, cmpInDTIME L (fun n => c * (n + 1) ^ k) := hmem

-- CEP:WHAT: The NP witness theorem: a language in NP has an explicit polynomial nondeterministic time bound, with the constant and the exponent.
-- CEP:WHY: The nondeterministic counterpart of the P witness theorem, stated as the class definition itself so the later constructions (the verifier conversion of section 3.3 and the SAT membership of section 7.5) unpack the explicit bound and the machine in one step.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: cmpInNP as defined.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpInNPWitness (L : CmpWord → Prop) (hmem : cmpInNP L) :
    ∃ c k : Nat, cmpInNTIME L (fun n => c * (n + 1) ^ k) := hmem

-- CEP:WHAT: The deterministic member acceptance theorem: if L is in DTIME of the bound f and x is a member of L, then some deterministic machine accepts x within f of the input length.
-- CEP:WHY: The theorem is the consumption interface between the class layer and the concrete machines of the later waves: any construction that establishes a DTIME membership yields, for every member, the machine and the accepting verdict at the declared bound, obtained by unpacking the witness and applying the acceptance iff in the membership direction.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the acceptance iff of the membership witness.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpInDTIMEAcceptsMember (L : CmpWord → Prop) (f : Nat → Nat)
    (hmem : cmpInDTIME L f) (x : CmpWord) (hx : L x) :
    ∃ m : CmpMachine,
      cmpDetVerdict m (f (cmpWordLength x)) (cmpInitialConfig m x) = some true := by
  obtain ⟨m, _, hiff⟩ := hmem
  exact ⟨m, (hiff x).mpr hx⟩

-- CEP:WHAT: The nondeterministic member acceptance theorem: if L is in NTIME of the bound f and x is a member of L, then some nondeterministic machine accepts x within f of the input length.
-- CEP:WHY: The nondeterministic counterpart of the deterministic member theorem, stated over the NTIME membership so the existential acceptance of plan.md section 3.2 is exported to the later waves as a concrete machine and a true branch search at the declared bound.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the acceptance iff of the NTIME membership witness.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpInNPAcceptsMember (L : CmpWord → Prop) (f : Nat → Nat)
    (hmem : cmpInNTIME L f) (x : CmpWord) (hx : L x) :
    ∃ m : CmpNMachine,
      cmpNAcceptsFrom m (f (cmpWordLength x)) (cmpNInitialConfig m x) = true := by
  obtain ⟨m, hiff⟩ := hmem
  exact ⟨m, (hiff x).mpr hx⟩
