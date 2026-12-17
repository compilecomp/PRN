# CEP:FILE: prn_core/si/acceptance.py
# CEP:WHAT: The trusted acceptance controller of design.md sections 80 and 84.1: the six decidable checks of section 80.1 as the Python mirrors of the Lean gate functions of formal/PrnCore/SI/Basic.lean — cm_pass mirrors siCmB (every obligation proven or conditional), cl_pass mirrors siClB (zero unproven obligations and the axiom count within the disclosed allowance), ci_pass mirrors siCiB (every implementation trace allowed by the specification's trace set), cn_pass mirrors siCnB (the observed error within the permitted error bound), ce_pass mirrors siCeB (every mandatory test result passing), and the improvement gate mirrors siImprovementB through improvement_kinds (capability expansion, strict performance improvement, or numerical error improvement) — together with evaluate_gates, which records one SiCheckResult per check in the canonical order cm, cl, ci, cn, ce, i with factual evidence and the justified not-applicable exclusion of section 80.1, and decide, whose acceptance is exactly the conjunction of the six check outcomes (the mirror of the Lean siAcceptGateB and SiAccept) with the no-compensation rule of section 80.3 (the Lean siAccNoCompensation theorem): no performance score is ever consulted, so no weighted score can rescue a failed check. In goal mode (a declared campaign goal of prn_core/si/goal.py passed to evaluate_gates or decide, design.md section 80.5) the improvement check I is additionally strengthened by the goal-advance predicate over the two recorded performance components, and the decision records the goal's name, the advance verdict, and the two-component evidence (the Python mirror of the Lean siGoalAcceptGateB, siGoalAcceptImpliesAccept, and siGoalNoCompensation of formal/PrnCore/SI/Goal.lean). In goal mode (a declared campaign goal of prn_core/si/goal.py passed to evaluate_gates or decide, design.md section 80.5) the improvement check I is additionally strengthened by the goal-advance predicate over the two recorded performance components, and the decision records the goal's name, the advance verdict, and the two-component evidence (the Python mirror of the Lean siGoalAcceptGateB, siGoalAcceptImpliesAccept, and siGoalNoCompensation of formal/PrnCore/SI/Goal.lean). In goal mode (a declared campaign goal of prn_core/si/goal.py passed to evaluate_gates or decide, design.md section 80.5) the improvement check I is additionally strengthened by the goal-advance predicate over the two recorded performance components, and the decision records the goal's name, the advance verdict, and the two-component evidence (the Python mirror of the Lean siGoalAcceptGateB, siGoalAcceptImpliesAccept, and siGoalNoCompensation of formal/PrnCore/SI/Goal.lean). In goal mode (a declared campaign goal of prn_core/si/goal.py passed to evaluate_gates or decide, design.md section 80.5) the improvement check I is additionally strengthened by the goal-advance predicate over the two recorded performance components, and the decision records the goal's name, the advance verdict, and the two-component evidence (the Python mirror of the Lean siGoalAcceptGateB, siGoalAcceptImpliesAccept, and siGoalNoCompensation of formal/PrnCore/SI/Goal.lean). In goal mode (a declared campaign goal of prn_core/si/goal.py passed to evaluate_gates or decide, design.md section 80.5) the improvement check I is additionally strengthened by the goal-advance predicate over the two recorded performance components, and the decision records the goal's name, the advance verdict, and the two-component evidence (the Python mirror of the Lean siGoalAcceptGateB, siGoalAcceptImpliesAccept, and siGoalNoCompensation of formal/PrnCore/SI/Goal.lean). In goal mode (a declared campaign goal of prn_core/si/goal.py passed to evaluate_gates or decide, design.md section 80.5) the improvement check I is additionally strengthened by the goal-advance predicate over the two recorded performance components, and the decision records the goal's name, the advance verdict, and the two-component evidence (the Python mirror of the Lean siGoalAcceptGateB, siGoalAcceptImpliesAccept, and siGoalNoCompensation of formal/PrnCore/SI/Goal.lean).
# CEP:WHY: design.md section 80.1 makes the acceptance predicate the six-check conjunction and forbids silently skipping a check (a non-applying check must be recorded as not applicable with a justification, and section 84.3 requires the controller to enforce that justification rule), section 80.3 forbids any score from compensating a failed correctness check, and section 84.1 fixes this module as the authoritative controller the isolated si_agent side calls one-way (section 81.1); mirroring the Lean gate functions field-for-field keeps the Python predicate and the Lean predicate in lockstep, so the Bool/Prop bridges and rejection theorems of formal/PrnCore/SI/Acceptance.lean (siAcceptGateBIff, the six per-check rejection theorems, siAccNoCompensation, and the siAccRejectWitness rejection witness) certify exactly what this module computes on the same evidence records.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a single failing check rejects the candidate regardless of performance measurements, because decide never consults any score (the siAccNoCompensation mirror); an unjustified not-applicable exclusion (an empty or whitespace-only justification, or a non-string justification value) raises ValueError instead of silently skipping the check (design.md section 80.1); an unrecognized obligation status does not raise — it is a non-satisfying status, so cm_pass is false; a check name absent from the six canonical names never excludes anything, so a typo'd exclusion key cannot silence a check (the exclusion is fail-safe toward evaluating).
# CEP:ASSUMES: the gate inputs were assembled by the trusted evaluation side, never by the agent (design.md section 80.4: the controller must not consume the agent's self-assessment as evidence); the performance components are finite floats (the Lean model carries rationals, and the mirrors compare with the same weak and strict orders); test_results is a list of bools; the improvement kinds D (full proof coverage) and E (input-support growth) of section 79.3 belong to the propositional Lean classification SiValidImprovement and are deliberately absent from this decidable gate, exactly as the Lean siImprovementB comment states.
# CEP:COST: each gate is linear in its own input list; evaluate_gates and decide are constant over the six checks plus one improvement-kind evaluation; no allocation beyond the returned records.
# CEP:EVIDENCE: tests/test_si_acceptance.py (acceptance, each of the six checks failing individually, the no-compensation rejection witness that mirrors the Lean siAccRejectWitness, the provenance-witness acceptance that mirrors the Lean siTbProvenanceWitness gates, the not-applicable justification rule, the unknown-status behavior, and the ledger determinism).
# CEP:SECURITY: no untrusted input; the controller consumes recorded gate reports only (design.md section 80.4).

"""The trusted acceptance controller: the six checks and the decision (section 80)."""

from prn_core.si.goal import SiCampaignGoal
from prn_core.si.goal import goal_advance
from prn_core.si.goal import goal_evidence
from prn_core.si.records import K_CHECK_CE
from prn_core.si.records import K_CHECK_CI
from prn_core.si.records import K_CHECK_CL
from prn_core.si.records import K_CHECK_CM
from prn_core.si.records import K_CHECK_CN
from prn_core.si.records import K_CHECK_I
from prn_core.si.records import K_IMPROVEMENT_CAPABILITY
from prn_core.si.records import K_IMPROVEMENT_COMPUTATIONAL
from prn_core.si.records import K_IMPROVEMENT_NUMERICAL
from prn_core.si.records import K_SATISFYING_STATUSES
from prn_core.si.records import SiCheckResult
from prn_core.si.records import SiDecision
from prn_core.si.records import SiGateInputs

# The canonical evaluation order of the six checks (design.md section 80.1:
# correctness, the Lean gate, refinement, the numerical contract, the empirical
# battery, and demonstrated improvement); the controller always emits the
# per-check results in exactly this order.
K_CHECK_ORDER: tuple = (
    K_CHECK_CM,
    K_CHECK_CL,
    K_CHECK_CI,
    K_CHECK_CN,
    K_CHECK_CE,
    K_CHECK_I,
)

# Evidence text of an excluded (not-applicable) check: the check was not evaluated.
K_EVIDENCE_NOT_APPLICABLE: str = (
    "the check was excluded as not applicable and was not evaluated"
)


# CEP:WHAT: Weak dominance on the performance vector (the mirror of the Lean siPerfNoWorse): the candidate's record is no worse than the baseline's in every one of the five components.
# CEP:WHY: design.md section 79.3 defines the multi-objective evaluation and section 80.3 requires the Pareto reading: a candidate that Pareto-improves the baseline while preserving every correctness guarantee is a valid computational improvement, and weak dominance is the first half of that analysis.
# CEP:STATUS: complete
# CEP:FAILURE: returns False when any single component is strictly worse, regardless of the others.
# CEP:ASSUMES: finite float components (the Lean order is over rationals).
# CEP:COST: five comparisons.
# CEP:EVIDENCE: tests/test_si_acceptance.py (the improvement-kind classification cases).
# CEP:SECURITY: no untrusted input.
def _perf_no_worse(base, new):
    return (
        new.time <= base.time
        and new.memory <= base.memory
        and new.work <= base.work
        and new.err <= base.err
        and new.scal <= base.scal
    )


# CEP:WHAT: Strict Pareto improvement on the performance vector (the mirror of the Lean siPerfStrictlyImproves): weak dominance in every component plus a strict improvement in at least one.
# CEP:WHY: design.md section 79.3's kind B and section 80.3's dominance rule: a dominated candidate is rejected as an improvement regardless of any weighted score, and a candidate that Pareto-improves the baseline is the valid computational improvement of the Lean siPerfStrictlyImproves disjunction.
# CEP:STATUS: complete
# CEP:FAILURE: returns False when the candidate is worse in one component without a compensating strict improvement elsewhere, exactly as the Pareto reading requires.
# CEP:ASSUMES: finite float components.
# CEP:COST: at most ten comparisons.
# CEP:EVIDENCE: tests/test_si_acceptance.py (the no-compensation witness and the improvement-kind classification cases).
# CEP:SECURITY: no untrusted input.
def _perf_strictly_improves(base, new):
    return _perf_no_worse(base, new) and (
        new.time < base.time
        or new.memory < base.memory
        or new.work < base.work
        or new.err < base.err
        or new.scal < base.scal
    )


# CEP:WHAT: Proper inclusion of the first string list in the second (the mirror of the Lean siListProperIncl): every element of the first occurs in the second, and some element of the second lies outside the first.
# CEP:WHY: design.md section 79.3 defines capability expansion as the verified capability domain growing strictly (the proper-inclusion form of D(Pn) subsetneq D(Pn+1)), and the Lean siListProperInclB is exactly the finite-list decidable form this helper mirrors.
# CEP:STATUS: complete
# CEP:FAILURE: returns False for equal lists (a domain that merely persists is no expansion) and for the empty-to-empty case.
# CEP:ASSUMES: finite string lists; element comparison is string equality, as in the Lean model.
# CEP:COST: linear in the list lengths.
# CEP:EVIDENCE: tests/test_si_acceptance.py (the capability fixtures and the provenance witness).
# CEP:SECURITY: no untrusted input.
def _list_proper_incl(small, large):
    included = all(element in large for element in small)
    grown = any(element not in small for element in large)
    return included and grown


# CEP:ID: CS-375
# CEP:WHAT: The Cm check, the mirror of the Lean siCmB: every obligation of the candidate carries a satisfying status, and a satisfying status is exactly proven or conditional (the Lean siStatusSatisfies over the five statuses).
# CEP:WHY: design.md section 80.1's first check is mathematical correctness of the candidate against the authoritative specifications, and design.md section 79.3 defines correctness over the obligation vocabulary; the Python mirror evaluates the same status vocabulary (the satisfying pair K_SATISFYING_STATUSES) so an empirical, unproven, invalid, or unrecognized status fails the check exactly as the Lean model does — the empirical status carries support without a universal proof and does not establish an obligation.
# CEP:STATUS: complete
# CEP:FAILURE: returns False when any obligation carries a non-satisfying status; an unrecognized status string is non-satisfying (no exception is raised, the check simply fails, so a corrupted status can never pass as a satisfying one).
# CEP:ASSUMES: the obligation statuses are strings; the empty obligation list passes vacuously, mirroring the Lean List.all on the empty list.
# CEP:COST: linear in the obligation count.
# CEP:EVIDENCE: tests/test_si_acceptance.py (the passing fixture, the Cm rejection, the unknown-status case, and the no-compensation witness whose single invalid obligation rejects an otherwise perfect candidate).
# CEP:SECURITY: no untrusted input.
def cm_pass(gate_inputs: SiGateInputs) -> bool:
    """Cm: every obligation is proven or conditional (Lean siCmB)."""
    return all(
        record.status in K_SATISFYING_STATUSES for record in gate_inputs.obligations
    )


# CEP:ID: CS-376
# CEP:WHAT: The Cl check, the mirror of the Lean siClB: zero unresolved proof obligations and the axiom count within the disclosed allowance.
# CEP:WHY: design.md section 80.1's second check is the Lean gate (compilation with zero unproven obligations and audited axioms); the two gate counts of the record are exactly what the Lean gate function reads (unprovenCount and the axiomCount-allowedAxiomCount comparison), so the mirror evaluates the same evidence the Lean kernel state would.
# CEP:STATUS: complete
# CEP:FAILURE: returns False when the unproven count is nonzero or when the axiom count exceeds the disclosed allowance (the design.md section 80.2 axiom-audit rule).
# CEP:ASSUMES: the counts were assembled from the real Lean build report by the trusted evaluation side.
# CEP:COST: two comparisons.
# CEP:EVIDENCE: tests/test_si_acceptance.py (the passing fixture, the unproven-count rejection, and the axiom-overage rejection).
# CEP:SECURITY: no untrusted input.
def cl_pass(gate_inputs: SiGateInputs) -> bool:
    """Cl: zero unproven obligations and audited axioms (Lean siClB)."""
    return (
        gate_inputs.unproven_count == 0
        and gate_inputs.axiom_count <= gate_inputs.allowed_axiom_count
    )


# CEP:ID: CS-377
# CEP:WHAT: The Ci check, the mirror of the Lean siCiB: every implementation trace of the candidate occurs in the allowed trace set of the specification.
# CEP:WHY: design.md section 80.1's third check is the applicable implementation refinement obligations; the Lean model states it as finite list inclusion of the candidate's traces in the specification's allowed traces (siListIncl), and the mirror evaluates exactly that inclusion.
# CEP:STATUS: complete
# CEP:FAILURE: returns False when any single trace lies outside the allowed set, regardless of the rest.
# CEP:ASSUMES: the traces and the allowed set are finite string lists; the empty trace list passes vacuously, mirroring the Lean List.all on the empty list.
# CEP:COST: linear in the trace count times the allowed-set length.
# CEP:EVIDENCE: tests/test_si_acceptance.py (the passing fixture and the disallowed-trace rejection).
# CEP:SECURITY: no untrusted input.
def ci_pass(gate_inputs: SiGateInputs) -> bool:
    """Ci: every implementation trace is allowed (Lean siCiB)."""
    return all(trace in gate_inputs.allowed_traces for trace in gate_inputs.traces)


# CEP:ID: CS-378
# CEP:WHAT: The Cn check, the mirror of the Lean siCnB: the observed error is within the permitted error bound.
# CEP:WHY: design.md section 80.1's fourth check is the applicable numerical contract; the Lean gate is the single rational comparison errObserved at most errBound, and the mirror evaluates the same weak order on the two recorded floats.
# CEP:STATUS: complete
# CEP:FAILURE: returns False when the observed error exceeds the bound (a strict violation), the only failing case of the weak order.
# CEP:ASSUMES: both values are finite floats (the Lean model carries rationals).
# CEP:COST: one comparison.
# CEP:EVIDENCE: tests/test_si_acceptance.py (the passing fixtures, including the witnesses whose observed error zero is within the bound one, and the over-bound rejection).
# CEP:SECURITY: no untrusted input.
def cn_pass(gate_inputs: SiGateInputs) -> bool:
    """Cn: the observed error is within its bound (Lean siCnB)."""
    return gate_inputs.err_observed <= gate_inputs.err_bound


# CEP:ID: CS-379
# CEP:WHAT: The Ce check, the mirror of the Lean siCeB: every mandatory test result of the empirical battery passes.
# CEP:WHY: design.md section 80.1's fifth check is the independent empirical battery and section 80.2 condition 4 requires all mandatory regression tests to pass; the Lean gate is the conjunction over the finite test-result list, and the mirror evaluates the same conjunction.
# CEP:STATUS: complete
# CEP:FAILURE: returns False when any single test result fails, regardless of how many others pass.
# CEP:ASSUMES: the test results are bools; the empty battery passes vacuously, mirroring the Lean List.all on the empty list (the mandatory set is declared by the evaluation side, not invented here).
# CEP:COST: linear in the test count.
# CEP:EVIDENCE: tests/test_si_acceptance.py (the passing fixtures and the failing-battery rejection).
# CEP:SECURITY: no untrusted input.
def ce_pass(gate_inputs: SiGateInputs) -> bool:
    """Ce: every mandatory test result passes (Lean siCeB)."""
    return all(gate_inputs.test_results)


# CEP:ID: CS-380
# CEP:WHAT: The improvement kinds of the candidate: the list of the section 79.3 kinds demonstrated by the gate inputs, in the fixed order capability, computational, numerical — capability when the baseline capability domain is a proper subset of the candidate's, computational when the candidate's performance vector is no worse in all five components and strictly better in at least one, and numerical when the candidate's error component is strictly below the baseline's.
# CEP:WHY: design.md section 80.1's sixth check is demonstrated improvement and section 79.3 classifies the valid improvements; the three decidable disjuncts of the Lean siImprovementB (siListProperIncl, siPerfStrictlyImproves, and the strict error comparison) map to the three kinds A, B, and C, and the returned list carries which of them hold so a decision can record the improvement evidence by kind (kinds D and E of section 79.3 stay on the propositional Lean classification SiValidImprovement side, exactly as the Lean gate comment declares); the fixed order keeps the record deterministic.
# CEP:STATUS: complete
# CEP:FAILURE: returns the empty list when no kind holds, which is exactly the failing case of the I check (no demonstrated improvement); kinds are reported independently of acceptance, so a rejected candidate can still carry its kinds — the no-compensation rule forbids the reverse direction, never the reporting.
# CEP:ASSUMES: the domains and performance vectors are the recorded evidence of the trusted evaluation side.
# CEP:COST: one proper-inclusion check, one Pareto check, and one error comparison.
# CEP:EVIDENCE: tests/test_si_acceptance.py (the capability, computational-only, numerical-only, all-three, and no-improvement classification cases).
# CEP:SECURITY: no untrusted input.
def improvement_kinds(gate_inputs: SiGateInputs) -> list[str]:
    """The demonstrated improvement kinds (the siImprovementB disjuncts)."""
    kinds = []
    if _list_proper_incl(gate_inputs.domain_base, gate_inputs.domain_new):
        kinds.append(K_IMPROVEMENT_CAPABILITY)
    if _perf_strictly_improves(gate_inputs.perf_base, gate_inputs.perf_new):
        kinds.append(K_IMPROVEMENT_COMPUTATIONAL)
    if gate_inputs.perf_new.err < gate_inputs.perf_base.err:
        kinds.append(K_IMPROVEMENT_NUMERICAL)
    return kinds


# CEP:WHAT: The not-applicable exclusion validator: every entry of the exclusion mapping must carry a non-empty, non-whitespace string justification, or the evaluation raises ValueError before any check is skipped.
# CEP:WHY: design.md section 80.1 forbids silently skipping a check: a check that does not apply must be recorded as not applicable with a justification, and section 84.3 requires the controller to enforce the justification rule; validating every provided entry upfront (over the sorted keys, so the validation itself is independent of dict insertion order, standard.md chapter 28.3) makes an unjustified exclusion an explicit failure rather than a silent skip.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError when any entry's justification is empty, whitespace-only, or not a string.
# CEP:ASSUMES: the mapping keys are check names (a key that is not one of the six canonical names never excludes any check, so a typo'd key is fail-safe: the check is still evaluated); the values are the justification texts.
# CEP:COST: linear in the entry count.
# CEP:EVIDENCE: tests/test_si_acceptance.py::test_not_applicable_empty_justification_raises.
# CEP:SECURITY: no untrusted input.
def _validate_exclusions(not_applicable):
    if not not_applicable:
        return
    for check in sorted(not_applicable):
        justification = not_applicable[check]
        if not isinstance(justification, str) or not justification.strip():
            raise ValueError(
                f"the not-applicable exclusion of check {check!r} must carry a "
                "non-empty justification (design.md section 80.1); got "
                f"{justification!r} of type "
                f"{type(justification).__name__}"
            )


# CEP:ID: CS-381
# CEP:WHAT: The factual evidence text of one evaluated (non-excluded) check: a short deterministic statement of the measured gate inputs, naming the failing detail (the first non-satisfying obligation, the first disallowed trace, the unproven or over-allowance count, the violated error bound, the failing test count, or the absence of any improvement kind) exactly when the check fails.
# CEP:WHY: design.md section 80.1 requires the six checks to be evaluated in order and section 84.1 requires the controller to return the decision with per-check evidence; the evidence strings state the measured inputs so a rejection is auditable without re-running the gates, and each string is a pure function of the gate inputs (first failing element in list order, fixed counts and values), so the same inputs always yield the same evidence text; in goal mode the I-check text additionally carries the goal module's two-component evidence of the goal evaluation (design.md section 80.5).
# CEP:STATUS: complete
# CEP:FAILURE: none from the check texts themselves; a text builder. A check that passes states the passing counts; a check that fails names the first failing detail. In goal mode the I-check text appends the goal evidence, and a malformed goal record raises the goal module's TypeError or ValueError before any text is built.
# CEP:ASSUMES: the check name is one of the six canonical names, the kinds list is the improvement_kinds result of the same gate inputs, and the goal is none or a SiCampaignGoal record validated by the goal module's guard.
# CEP:COST: linear in the check's own input list.
# CEP:EVIDENCE: tests/test_si_acceptance.py (the per-check failure tests assert the evidence is recorded; the no-compensation test asserts the failing Cm evidence names the invalid obligation).
# CEP:SECURITY: no untrusted input.
def _check_evidence(check, gate_inputs, kinds, goal=None):
    if check == K_CHECK_CM:
        failing = [
            record
            for record in gate_inputs.obligations
            if record.status not in K_SATISFYING_STATUSES
        ]
        if failing:
            first = failing[0]
            return (
                f"obligation {first.name!r} has the non-satisfying status "
                f"{first.status!r}"
            )
        return (
            f"all {len(gate_inputs.obligations)} obligations are proven or "
            "conditional"
        )
    if check == K_CHECK_CL:
        if gate_inputs.unproven_count != 0:
            return f"unproven count is {gate_inputs.unproven_count}, not zero"
        if gate_inputs.axiom_count > gate_inputs.allowed_axiom_count:
            return (
                f"axiom count {gate_inputs.axiom_count} exceeds the disclosed "
                f"allowance {gate_inputs.allowed_axiom_count}"
            )
        return (
            f"unproven count is zero and axiom count {gate_inputs.axiom_count} is "
            f"within the allowance {gate_inputs.allowed_axiom_count}"
        )
    if check == K_CHECK_CI:
        disallowed = [
            trace
            for trace in gate_inputs.traces
            if trace not in gate_inputs.allowed_traces
        ]
        if disallowed:
            return f"trace {disallowed[0]!r} is not in the allowed trace set"
        return (
            f"all {len(gate_inputs.traces)} implementation traces are allowed"
        )
    if check == K_CHECK_CN:
        if gate_inputs.err_observed > gate_inputs.err_bound:
            return (
                f"observed error {gate_inputs.err_observed} exceeds the bound "
                f"{gate_inputs.err_bound}"
            )
        return (
            f"observed error {gate_inputs.err_observed} is within the bound "
            f"{gate_inputs.err_bound}"
        )
    if check == K_CHECK_CE:
        failures = [result for result in gate_inputs.test_results if not result]
        if failures:
            return (
                f"{len(failures)} of {len(gate_inputs.test_results)} mandatory "
                "test results fail"
            )
        return (
            f"all {len(gate_inputs.test_results)} mandatory test results pass"
        )
    if check == K_CHECK_I:
        if kinds:
            text = "improvement demonstrated, kinds: " + ", ".join(kinds)
        else:
            text = "no improvement kind is demonstrated"
        if goal is not None:
            text += "; goal check: " + goal_evidence(
                gate_inputs.perf_base, gate_inputs.perf_new, goal
            )
        return text
    raise ValueError(f"unknown check name {check!r}")


# CEP:ID: CS-382
# CEP:WHAT: The per-check evaluation of one candidate: one SiCheckResult for each of the six checks in the canonical order cm, cl, ci, cn, ce, i, each carrying its outcome, its applicability, the recorded justification of a not-applicable exclusion, and the factual evidence text of an evaluated check; in goal mode (a declared campaign goal passed with the gate inputs) the improvement check I is additionally strengthened by the goal-advance predicate over the two recorded performance components.
# CEP:WHY: design.md section 80.1 defines the acceptance predicate as the six-check conjunction evaluated in that order and requires a non-applying check to be recorded as not applicable with a justification instead of being silently skipped; this function is that recorded evaluation — the single place where the exclusion rule is enforced (through the upfront validator) and where each check's outcome is paired with its evidence; the canonical order is iterated from the fixed tuple K_CHECK_ORDER, never from dict or set iteration order (standard.md chapter 28.3).
# CEP:STATUS: complete
# CEP:FAILURE: an unjustified exclusion raises ValueError before any check is evaluated; an exclusion key that is not one of the six canonical names excludes nothing (the check is still evaluated), so a typo'd key cannot silence a check; a malformed goal record raises the goal module's TypeError or ValueError before any result is returned.
# CEP:ASSUMES: the gate inputs were assembled by the trusted evaluation side (design.md section 80.4) and the goal, when declared, is a valid SiCampaignGoal record of prn_core/si/goal.py; an excluded check is recorded with passed false and not_applicable true (the decision formula treats a justified exclusion as satisfied, while a downstream consumer filtering on passed alone does not overcount excluded checks as evaluated passes) and the caller's justification text, while an evaluated check carries the empty justification string.
# CEP:COST: constant over the six checks plus the evidence texts' linear scans.
# CEP:EVIDENCE: tests/test_si_acceptance.py (the all-pass test, the per-check failure tests, and the not-applicable tests).
# CEP:SECURITY: no untrusted input.
def evaluate_gates(
    gate_inputs: SiGateInputs,
    not_applicable: dict[str, str] | None = None,
    goal: SiCampaignGoal | None = None,
) -> list[SiCheckResult]:
    """The six check results in the canonical order, with evidence per check."""
    _validate_exclusions(not_applicable)
    kinds = improvement_kinds(gate_inputs)
    gate_outcomes = {
        K_CHECK_CM: cm_pass(gate_inputs),
        K_CHECK_CL: cl_pass(gate_inputs),
        K_CHECK_CI: ci_pass(gate_inputs),
        K_CHECK_CN: cn_pass(gate_inputs),
        K_CHECK_CE: ce_pass(gate_inputs),
        K_CHECK_I: bool(kinds)
        and (
            goal is None
            or goal_advance(gate_inputs.perf_base, gate_inputs.perf_new, goal)
        ),
    }
    results = []
    for check in K_CHECK_ORDER:
        passed = gate_outcomes[check]
        if not_applicable is not None and check in not_applicable:
            results.append(
                SiCheckResult(
                    check=check,
                    passed=False,
                    not_applicable=True,
                    justification=not_applicable[check],
                    evidence=K_EVIDENCE_NOT_APPLICABLE,
                )
            )
        else:
            results.append(
                SiCheckResult(
                    check=check,
                    passed=passed,
                    not_applicable=False,
                    justification="",
                    evidence=_check_evidence(check, gate_inputs, kinds, goal),
                )
            )
    return results


# CEP:ID: CS-383
# CEP:WHAT: The acceptance decision: accepted exactly when every one of the six checks passed or is a justified not-applicable exclusion, with the per-check results, the improvement kinds found, and one short reason text per failing check; in goal mode (a declared campaign goal) the decision additionally records the goal's name, the advance verdict, and the two-component goal evidence on the SiDecision record (design.md section 80.5).
# CEP:WHY: design.md sections 80.1 and 80.3: the acceptance predicate is the conjunction of the six check outcomes, failure of any single check rejects the candidate regardless of performance measurements or scores, and a rejected candidate must not modify the authoritative implementation in any way — so this function is the mirror of the Lean siAcceptGateB (over SiGateInputs) and the SiAccept conjunction, with the no-compensation rule of the Lean siAccNoCompensation theorem built in structurally: the decision aggregates check outcomes only and never consults any performance score, weighted or otherwise, so no weight vector can rescue a failed correctness check; the reasons list names each failing check with its evidence so the rejection is auditable, and the improvement kinds are carried on the decision regardless of the verdict, because the reporting of a demonstrated improvement is evidence, never compensation.
# CEP:STATUS: complete
# CEP:FAILURE: a single failing check makes accepted false (the per-check rejection theorems of formal/PrnCore/SI/Acceptance.lean, mirrored in the per-check failure tests); in goal mode a candidate whose improvement kinds hold but that advances neither goal component is rejected through check i alone (the Lean siGoalAcceptImpliesAccept strengthening direction); the unjustified-exclusion ValueError of evaluate_gates and the goal module's TypeError or ValueError on a malformed goal record propagate from here as well; a not-applicable exclusion with a recorded justification never blocks acceptance.
# CEP:ASSUMES: the gate inputs were assembled by the trusted evaluation side; decide is a pure function of the gate inputs and the exclusion mapping alone (no provenance, no agent state, no clock, no random source — the provenance-independence of the Lean siTbProvenanceIrrelevance theorem holds by construction, because SiGateInputs carries no provenance field to read).
# CEP:COST: one evaluate_gates call plus one improvement-kind evaluation, both linear in the gate-input lists.
# CEP:EVIDENCE: tests/test_si_acceptance.py (the all-pass acceptance, the six per-check rejections, the no-compensation rejection of the strictly Pareto-improving witness, the provenance-witness acceptance, and the not-applicable acceptance); tests/test_si_goal.py (the goal-mode acceptance, the goal-mode strengthening rejection, the goal-mode no-compensation witness, and the goal-field serialization).
# CEP:SECURITY: no untrusted input; the agent's self-assessment is never an argument (design.md section 80.4).
def decide(
    gate_inputs: SiGateInputs,
    not_applicable: dict[str, str] | None = None,
    goal: SiCampaignGoal | None = None,
) -> SiDecision:
    """The acceptance decision over the six checks (no compensation, ever)."""
    checks = evaluate_gates(gate_inputs, not_applicable, goal)
    kinds = improvement_kinds(gate_inputs)
    accepted = all(result.passed or result.not_applicable for result in checks)
    reasons = []
    if not accepted:
        for result in checks:
            if not (result.passed or result.not_applicable):
                reasons.append(
                    f"check {result.check} failed: {result.evidence}"
                )
    goal_advanced = (
        goal_advance(gate_inputs.perf_base, gate_inputs.perf_new, goal)
        if goal is not None
        else False
    )
    return SiDecision(
        accepted=accepted,
        checks=list(checks),
        improvement_kinds=list(kinds),
        reasons=reasons,
        goal="" if goal is None else goal.name,
        goal_advanced=goal_advanced,
        goal_evidence=(
            goal_evidence(gate_inputs.perf_base, gate_inputs.perf_new, goal)
            if goal is not None
            else ""
        ),
    )
