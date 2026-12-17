/- CEP:FILE: formal/PrnCore/SI/Generation.lean
CEP:WHAT: The generation dynamics of design.md Part XX (PRN-SI-001 sections 79.3, 80.3, 81.3, and 83) on top of the shared vocabulary of PrnCore.SI.Basic: the authoritative implementation state (the implementation identifier, the verified capability domain, the rational performance vector), the promotion that installs an accepted candidate's identifier, domain, and performance as the new authoritative state, the acceptance-guarded generation step, the left fold of a finite candidate list into the authoritative state, and the integration entry point fed by an arbitrary proposal function; plus the Lean theorem targets of design.md section 83 for this dynamics: rejection preservation, acceptance promotion, bypass-freedom quantified over every proposal function including adversarial ones, stationarity of an all-rejected run, capability-domain monotonicity under the mandatory preservation condition of section 80.2 (2), change-only-through-acceptance, the empty-run law, and the single-step domain law.
CEP:WHY: design.md sections 80.3 and 83 require the Lean theorem base to prove that a rejected candidate leaves the authoritative implementation unchanged in every way, that no proposal function (learned, arbitrary, or adversarial) can bypass the acceptance controller, that the verified capability domain never shrinks below the initial domain across a run whose accepted candidates each preserve the initial domain, and that the authoritative implementation changes only through an accepted candidate; these are the formal guarantees that the Python acceptance controller and cycle runner of sections 84.1 and 84.2 mirror operationally, and the bypass-freedom theorem is the Lean side of the section 84.3 bypass test.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every theorem is proved over the full definition set with zero unproven obligations; a rejected candidate provably cannot alter the authoritative state (siGenRejectPreserves, siGenAllRejected, siGenBypassFree), the state can only change through an accepted candidate (siGenChangeNeedsAccept), and the monotonicity conclusion is conditioned exactly on the mandatory preservation hypothesis of design.md section 80.2 (2) carried per accepted candidate. No target of design.md section 83 was dropped or weakened for this module.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); PrnCore.SI.Basic supplies SiGateInputs, siAcceptGateB, siListIncl, and SiPerfVector. The model is finite exactly as Parts I through XIX: the candidate list is finite, capability domains are finite string lists, performance components are rationals, and the state carries an implementation identifier rather than source text. Promotion is stateless: the new authoritative state is built entirely from the accepted candidate, which the local linter option at the promotion records by the deliberate non-use of the state parameter.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake env lean PrnCore/SI/Generation.lean in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/SI/Generation.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none; no execution-based decision tactic is used.
-/

import PrnCore.SI.Basic

/- Section 1: the authoritative state and the generation dynamics. -/

/-- The authoritative implementation state of design.md section 79.3: the identifier
of the current implementation, its verified capability domain, and its rational
performance vector. -/
-- CEP:WHAT: The authoritative implementation state: an implementation identifier string, the verified capability domain as a finite string list, and the rational performance vector.
-- CEP:WHY: design.md section 79.3 fixes the state that the acceptance controller guards as the current implementation together with its capability domain and performance vector; every preservation, bypass-freedom, monotonicity, and change-only-through-acceptance theorem of this module is a statement about transitions of exactly this state.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a plain three-field record with no invariant, so no proof can fail here.
-- CEP:ASSUMES: SiPerfVector from PrnCore.SI.Basic; the implementation field carries an identifier, not source text, exactly as the finite rational model of Part XX records generation states.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input; pure mathematics.
structure SiAuthoritativeState where
  implementation : String
  domain : List String
  perf : SiPerfVector

-- CEP:WHAT: The promotion step of design.md section 79.3: the new authoritative state carries the candidate's identifier, the candidate's verified domain g.domainNew, and the candidate's performance g.perfNew.
-- CEP:WHY: design.md section 79.3 defines the accepted generation as the candidate's data replacing the current state's data; the mandatory preservation conditions (1) and (2) of section 80.2 are separate obligations, carried as the hypothesis of the domain-monotonicity theorem below rather than folded into the promotion itself.
-- CEP:STATUS: complete
-- CEP:FAILURE: The state parameter is deliberately unused because promotion installs the candidate wholesale; the underscore in the parameter name marks that deliberate non-dependence for the unused-variable linter, and any use of the old state's fields here would silently break the atomicity of promotion.
-- CEP:ASSUMES: the SiGateInputs fields domainNew and perfNew of PrnCore.SI.Basic; the old domain and the old performance vector are replaced, never merged.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input; pure mathematics.
def siGenPromote (_s : SiAuthoritativeState) (id : String) (g : SiGateInputs) :
    SiAuthoritativeState :=
  { implementation := id, domain := g.domainNew, perf := g.perfNew }

/-- The acceptance-guarded generation step: the candidate is promoted exactly when
the decidable acceptance predicate evaluates to true, and the state is returned
unchanged otherwise. -/
-- CEP:WHAT: The generation step: siGenStep s id g promotes the candidate through siGenPromote exactly when siAcceptGateB g = true, and returns s otherwise.
-- CEP:WHY: design.md sections 80.1 through 80.3 make the six-check conjunction the only route from a candidate into the authoritative tree; this conditional is the whole controller in the finite model, and every theorem of Section 2 below is a guarantee about it.
-- CEP:STATUS: complete
-- CEP:FAILURE: A proof of any preservation theorem in this module fails if this guard is ever removed or weakened; the gate value is the only branch condition of the step.
-- CEP:ASSUMES: siAcceptGateB from PrnCore.SI.Basic as the acceptance decision; the candidate's provenance is absent from SiGateInputs by construction (section 81.3), so the step reads the gate inputs only.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input; the gate value decides, nothing else.
def siGenStep (s : SiAuthoritativeState) (id : String) (g : SiGateInputs) :
    SiAuthoritativeState :=
  if siAcceptGateB g = true then siGenPromote s id g else s

/-- The generation fold: the left fold of a finite candidate list into the
authoritative state, each candidate stepping the accumulator by its own
acceptance decision. -/
-- CEP:WHAT: The run: siGenRun s cs folds cs from the left with the guarded step, starting from s, so the final state is the accumulation of one step per candidate.
-- CEP:WHY: design.md sections 79.4 (level SI-A5) and 84.4 run whole improvement cycles; the fold is the finite model of a run of consecutive generation steps and is the object of the stationarity, monotonicity, and change-only-through-acceptance theorems below.
-- CEP:STATUS: complete
-- CEP:FAILURE: none for the definition itself; the run-level guarantees are carried by the theorems of Section 2.
-- CEP:ASSUMES: List.foldl of Lean 4 core; the candidate list is finite, matching the finite rational model of Part XX.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input; pure mathematics.
def siGenRun (s : SiAuthoritativeState) (cs : List (String × SiGateInputs)) :
    SiAuthoritativeState :=
  cs.foldl (fun acc p => siGenStep acc p.1 p.2) s

/-- The integration entry point: an arbitrary proposal function and a handle select
a candidate, and the candidate passes through the same acceptance-guarded step. -/
-- CEP:WHAT: The integration entry point of design.md section 81.3: siGenIntegrateWith s proposal h applies the guarded step to the identifier and gate inputs that the proposal function returns for the handle h.
-- CEP:WHY: design.md section 81.3 requires that for every proposal function the agent might realize, including an arbitrary or adversarial one, an artifact that fails acceptance never reaches the authoritative implementation; giving the proposal function's whole type as a parameter is what lets the bypass-freedom theorem below quantify over all such functions.
-- CEP:STATUS: complete
-- CEP:FAILURE: The definition itself cannot fail; the bypass-freedom theorem below is the machine check that no proposal function escapes the guard through this entry point.
-- CEP:ASSUMES: The proposal function is total from handles to identifier and gate-input pairs; its output reaches the state only through siGenStep, unchanged.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: the proposal function is untrusted by design (section 81.3) and reaches the authoritative state only through the acceptance guard.
def siGenIntegrateWith (s : SiAuthoritativeState)
    (proposal : String → String × SiGateInputs) (h : String) : SiAuthoritativeState :=
  siGenStep s (proposal h).1 (proposal h).2

/- Section 2: the Lean theorem targets of design.md section 83 for the
generation dynamics. -/

-- CEP:WHAT: Rejection preservation (design.md section 80.3): a candidate whose gate value is false leaves the authoritative state exactly unchanged.
-- CEP:WHY: design.md section 80.3 mandates that a rejected candidate must not modify the authoritative implementation in any way, regardless of performance measurements or of how many other checks passed; section 83 lists rejection preservation as a Lean theorem target, and this is its single-step form.
-- CEP:STATUS: complete
-- CEP:FAILURE: The proof fails if the else-branch of the generation step ever differs from the identity; the branch is literally the identity here.
-- CEP:ASSUMES: the gate value is a Bool computed by siAcceptGateB; false is rejection.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input; pure mathematics.
theorem siGenRejectPreserves (s : SiAuthoritativeState) (id : String) (g : SiGateInputs)
    (h : siAcceptGateB g = false) : siGenStep s id g = s := by
  simp [siGenStep, h]

-- CEP:WHAT: Acceptance promotion: a candidate whose gate value is true is promoted through siGenPromote.
-- CEP:WHY: design.md section 79.3 defines the accepted generation as Accept applied to the candidate or the current state kept; this is the Accept case, and together with rejection preservation it makes the step exhaustive over the two gate outcomes.
-- CEP:STATUS: complete
-- CEP:FAILURE: The proof fails if acceptance leads anywhere other than the promotion; the branch is literally the promotion here.
-- CEP:ASSUMES: none beyond the definitions of Section 1.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input; pure mathematics.
theorem siGenAcceptPromotes (s : SiAuthoritativeState) (id : String) (g : SiGateInputs)
    (h : siAcceptGateB g = true) : siGenStep s id g = siGenPromote s id g := by
  simp [siGenStep, h]

-- CEP:WHAT: Bypass-freedom (design.md section 81.3): for every proposal function, including an arbitrary or adversarial one, a proposal whose gate value is false leaves the authoritative state unchanged through the integration entry point.
-- CEP:WHY: design.md section 81.3 requires that no proposal function can route a failing candidate into the authoritative implementation; the universal quantifier over the proposal function's whole type is what makes the theorem cover adversarial proposals, and it is the Lean counterpart of the section 84.3 bypass test that the Python runner must mirror.
-- CEP:STATUS: complete
-- CEP:FAILURE: The proof fails if the integration entry point ever consults anything beyond the guarded step; the entry point feeds the proposal output directly into siGenStep, so rejection preservation applies verbatim.
-- CEP:ASSUMES: the proposal function is arbitrary and untrusted; only the gate value of the proposed candidate is read, never the provenance (section 81.3).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input reaches the authoritative state except through the acceptance guard.
theorem siGenBypassFree (s : SiAuthoritativeState)
    (proposal : String → String × SiGateInputs) (h : String)
    (hrej : siAcceptGateB (proposal h).2 = false) : siGenIntegrateWith s proposal h = s := by
  unfold siGenIntegrateWith
  exact siGenRejectPreserves s (proposal h).1 (proposal h).2 hrej

-- CEP:WHAT: The run unfolding law: running a candidate list with a head is the run of the tail from the stepped state.
-- CEP:WHY: The run-level theorems (stationarity, monotonicity, change-only-through-acceptance) are proved by induction over the candidate list with the accumulator generalized; this law is the definitional unfolding of List.foldl that every induction step consumes.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; the law holds by reflexivity because List.foldl steps definitionally.
-- CEP:ASSUMES: List.foldl of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input; pure mathematics.
theorem siGenRunCons (s : SiAuthoritativeState) (p : String × SiGateInputs)
    (cs : List (String × SiGateInputs)) :
    siGenRun s (p :: cs) = siGenRun (siGenStep s p.1 p.2) cs := rfl

-- CEP:WHAT: Stationarity of an all-rejected run (design.md section 80.3): if every candidate in the list is rejected, the run returns the initial state.
-- CEP:WHY: design.md section 80.3 rules that the failure of a single check rejects the candidate; iterated over a whole run, a list of rejections accumulates no change at all. This is the list-level strengthening of rejection preservation.
-- CEP:STATUS: complete
-- CEP:FAILURE: The proof fails if any rejected step perturbs the state; it chains rejection preservation through the fold by induction.
-- CEP:ASSUMES: the hypothesis gives the rejection of every list element; the initial state is arbitrary.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input; pure mathematics.
theorem siGenAllRejected (s : SiAuthoritativeState) (cs : List (String × SiGateInputs)) :
    (∀ p ∈ cs, siAcceptGateB p.2 = false) → siGenRun s cs = s := by
  induction cs generalizing s with
  | nil => intro _; rfl
  | cons p cs ih =>
    intro hall
    have hp : siAcceptGateB p.2 = false := hall p (List.mem_cons.2 (Or.inl rfl))
    have hstep : siGenStep s p.1 p.2 = s := siGenRejectPreserves s p.1 p.2 hp
    have htail : ∀ q ∈ cs, siAcceptGateB q.2 = false :=
      fun q hq => hall q (List.mem_cons.2 (Or.inr hq))
    rw [siGenRunCons, hstep]
    exact ih s htail

-- CEP:WHAT: The domain invariant of the run: if every accepted candidate of the list preserves the origin domain into its own new domain, and the accumulator's domain already contains the origin domain, then the run's final domain contains the origin domain.
-- CEP:WHY: design.md section 83's capability-domain monotonicity is proved by induction over the candidate list with the accumulator generalized; this lemma is that induction, carrying the invariant siListIncl orig.domain acc.domain, and the public theorem below instantiates the origin as the initial state.
-- CEP:STATUS: complete
-- CEP:FAILURE: The proof fails if a rejection shrinks the domain (a rejection returns the accumulator unchanged) or if an accepted candidate can drop the origin domain (the per-candidate hypothesis forbids exactly that).
-- CEP:ASSUMES: siListIncl over finite string lists from PrnCore.SI.Basic; the invariant is on the run's origin, matching the hypothesis shape of the public theorem.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input; pure mathematics.
theorem siGenDomainInvar (orig : SiAuthoritativeState) (cs : List (String × SiGateInputs))
    (acc : SiAuthoritativeState) :
    (∀ p ∈ cs, siAcceptGateB p.2 = true → siListIncl orig.domain p.2.domainNew) →
    siListIncl orig.domain acc.domain →
    siListIncl orig.domain (siGenRun acc cs).domain := by
  induction cs generalizing acc with
  | nil => intro _ hacc; exact hacc
  | cons p cs ih =>
    intro hcand hacc
    rw [siGenRunCons]
    cases hb : siAcceptGateB p.2 with
    | true =>
      have hp : siListIncl orig.domain (siGenPromote acc p.1 p.2).domain :=
        hcand p (List.mem_cons.2 (Or.inl rfl)) hb
      rw [siGenAcceptPromotes acc p.1 p.2 hb]
      exact ih (siGenPromote acc p.1 p.2)
        (fun q hq => hcand q (List.mem_cons.2 (Or.inr hq))) hp
    | false =>
      rw [siGenRejectPreserves acc p.1 p.2 hb]
      exact ih acc (fun q hq => hcand q (List.mem_cons.2 (Or.inr hq))) hacc

-- CEP:WHAT: Capability-domain monotonicity (design.md section 83): when every accepted candidate's verified domain includes the initial domain, the run's final domain includes the initial domain.
-- CEP:WHY: design.md section 83 requires the verified capability domain never to shrink across accepted generations; the mandatory preservation condition (2) of section 80.2 (no existing verified capability silently removed) enters as the hypothesis imposed on every accepted candidate, and the conclusion is the non-shrinkage of the whole run with respect to the initial domain.
-- CEP:STATUS: complete
-- CEP:FAILURE: The theorem is conditional by design, not by weakening: promotion replaces the domain wholesale, so without the per-candidate preservation hypothesis a single accepted candidate could legally install a smaller domain; the hypothesis is exactly the design.md section 80.2 (2) condition, and the proof is the invariant induction of siGenDomainInvar instantiated at the initial state.
-- CEP:ASSUMES: siListIncl from PrnCore.SI.Basic; capability domains are finite string lists; rejected candidates preserve the domain automatically (siGenRejectPreserves).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input; pure mathematics.
theorem siGenDomainMonotone (s : SiAuthoritativeState) (cs : List (String × SiGateInputs))
    (h : ∀ p ∈ cs, siAcceptGateB p.2 = true → siListIncl s.domain p.2.domainNew) :
    siListIncl s.domain (siGenRun s cs).domain :=
  siGenDomainInvar s cs s h (fun _ hx => hx)

-- CEP:WHAT: Change only through acceptance: if the run's final implementation identifier differs from the initial one, then some candidate in the list was accepted.
-- CEP:WHY: design.md sections 80.3 and 81.3 require that the authoritative implementation changes only through acceptance promotion; this is the run-level statement of that rule and the Lean counterpart of the section 84.3 check that a rejected run leaves the authoritative tree unchanged.
-- CEP:STATUS: complete
-- CEP:FAILURE: The proof fails if any state change can occur without a true gate value; the induction exhibits the accepted candidate as the witness.
-- CEP:ASSUMES: the implementation field is a string identifier, so change is inequality of identifiers; the initial state is arbitrary.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input; pure mathematics.
theorem siGenChangeNeedsAccept (s : SiAuthoritativeState) (cs : List (String × SiGateInputs)) :
    (siGenRun s cs).implementation ≠ s.implementation →
    ∃ p ∈ cs, siAcceptGateB p.2 = true := by
  induction cs generalizing s with
  | nil => intro h; simp [siGenRun, List.foldl_nil] at h
  | cons p cs ih =>
    intro h
    rw [siGenRunCons] at h
    cases hb : siAcceptGateB p.2 with
    | true => exact ⟨p, List.mem_cons.2 (Or.inl rfl), hb⟩
    | false =>
      rw [siGenRejectPreserves s p.1 p.2 hb] at h
      obtain ⟨q, hq, haccq⟩ := ih s h
      exact ⟨q, List.mem_cons.2 (Or.inr hq), haccq⟩

-- CEP:WHAT: The empty run is the identity: running the empty candidate list returns the initial state.
-- CEP:WHY: The base law of the generation fold and the finite-model statement that an empty generation cycle cannot change anything, matching the section 84.4 rule that a stage failure returns the cycle to recording without touching the authoritative tree.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; the law holds by reflexivity because List.foldl on the empty list returns its initial accumulator.
-- CEP:ASSUMES: List.foldl of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input; pure mathematics.
theorem siGenRunNil (s : SiAuthoritativeState) : siGenRun s [] = s := rfl

-- CEP:WHAT: The single-step domain law: after one generation step the state's domain is the candidate's domainNew exactly when the gate accepted, and the current domain otherwise.
-- CEP:WHY: design.md section 83's capability-domain monotonicity reduces locally to this case split: the domain moves only to an accepted candidate's new domain, and rejection leaves the domain field untouched; the law also documents that acceptance is the sole branch condition for the domain field.
-- CEP:STATUS: complete
-- CEP:FAILURE: The proof fails if the domain of a rejected step differs from the state's domain or if an accepted step installs anything other than the candidate's domainNew.
-- CEP:ASSUMES: the Boolean case split on the gate value; the domain field is a finite string list.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input; pure mathematics.
theorem siGenPromoteDomain (s : SiAuthoritativeState) (id : String) (g : SiGateInputs) :
    (siGenStep s id g).domain = (if siAcceptGateB g = true then g.domainNew else s.domain) := by
  cases hb : siAcceptGateB g with
  | true =>
    rw [siGenAcceptPromotes s id g hb]
    rfl
  | false =>
    rw [siGenRejectPreserves s id g hb]
    rfl
