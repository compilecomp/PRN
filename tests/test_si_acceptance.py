# CEP:FILE: tests/test_si_acceptance.py
# CEP:WHAT: Tests of the authoritative PRN-SI acceptance-controller subpackage of design.md Part XX: the full acceptance of a passing gate record with its capability improvement kind and canonical six-check order; each of the six checks failing individually and rejecting the candidate through the decide conjunction; the no-compensation rule on the exact Python mirror of the Lean siAccRejectWitness record (an invalid obligation plus a strict Pareto improvement plus five passing gates, rejected); the Bool/Prop bridge mirror of the Lean siTbProvenanceWitness gates (the passing record accepted with the capability kind); the not-applicable justification rule of design.md section 80.1 (a justified Lean-gate exclusion accepts, an empty or whitespace justification raises ValueError); the improvement-kind classification (computational only, numerical only, all three kinds, and none); the unknown-status behavior (an unrecognized status fails Cm without raising); and the improvement ledger's round trip with byte-identical file content across ledger instances and the canonical record serialization (sorted keys, dict-order independence, from_json equality).
# CEP:WHY: design.md section 84.3 requires the acceptance controller to be tested on acceptance, on every check failing individually, on the not-applicable justification rule, and on the no-compensation rule (a high score with a failed correctness check is rejected); the fixtures mirror the Lean witnesses exactly (the siAccRejectWitness gate inputs for the rejection and the siTbWitnessGates gate inputs for the acceptance) so the Python predicate and the Lean predicate are pinned to agree on the same evidence, and the ledger tests pin the determinism that standard.md chapter 28.3 mandates (sorted serialization, no dict-iteration-order dependence, no clock, no random source).
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any acceptance, gate-value, per-check rejection, justification, improvement-kind, unknown-status, serialization, or ledger assertion failing.
# CEP:ASSUMES: the module-level fixtures (the passing record, the two Lean witness mirrors, and the cycle-record fixtures built from them); float literals round-trip exactly through the canonical JSON.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""Acceptance-controller tests: six gates, no compensation, ledger determinism."""

import dataclasses
import json

import pytest

from prn_core.si.acceptance import ce_pass
from prn_core.si.acceptance import ci_pass
from prn_core.si.acceptance import cl_pass
from prn_core.si.acceptance import cm_pass
from prn_core.si.acceptance import cn_pass
from prn_core.si.acceptance import decide
from prn_core.si.acceptance import evaluate_gates
from prn_core.si.acceptance import improvement_kinds
from prn_core.si.records import K_CHECK_CE
from prn_core.si.records import K_CHECK_CI
from prn_core.si.records import K_CHECK_CL
from prn_core.si.records import K_CHECK_CM
from prn_core.si.records import K_CHECK_CN
from prn_core.si.records import K_CHECK_I
from prn_core.si.records import K_IMPROVEMENT_CAPABILITY
from prn_core.si.records import K_IMPROVEMENT_COMPUTATIONAL
from prn_core.si.records import K_IMPROVEMENT_NUMERICAL
from prn_core.si.records import K_STATUS_CONDITIONAL
from prn_core.si.records import K_STATUS_EMPIRICAL
from prn_core.si.records import K_STATUS_INVALID
from prn_core.si.records import K_STATUS_PROVEN
from prn_core.si.records import SiCycleRecord
from prn_core.si.records import SiGateInputs
from prn_core.si.records import SiImprovementLedger
from prn_core.si.records import SiObligationRecord
from prn_core.si.records import SiPerfRecord

# The canonical six-check order of design.md section 80.1 (cm, cl, ci, cn, ce, i),
# used to assert the per-check results come out in exactly this order.
K_SIX_CHECKS: tuple = (
    K_CHECK_CM,
    K_CHECK_CL,
    K_CHECK_CI,
    K_CHECK_CN,
    K_CHECK_CE,
    K_CHECK_I,
)

# The separator pair of the canonical record serialization (must match records.py).
K_JSON_SEPARATORS: tuple = (",", ": ")

# The passing gate fixture: two satisfying obligations, a clean Lean gate with one
# axiom inside the disclosed allowance of two, an allowed trace, an error inside
# its bound, a passing battery, equal performance vectors, and one capability
# domain grown from cap_a to cap_a+cap_b.
K_PASSING_GATES: SiGateInputs = SiGateInputs(
    obligations=[
        SiObligationRecord(name="ob1", status=K_STATUS_PROVEN),
        SiObligationRecord(name="ob2", status=K_STATUS_CONDITIONAL),
    ],
    unproven_count=0,
    axiom_count=1,
    allowed_axiom_count=2,
    traces=["trace_a"],
    allowed_traces=["trace_a", "trace_b"],
    err_observed=0.5,
    err_bound=1.0,
    test_results=[True, True],
    perf_base=SiPerfRecord(time=1.0, memory=1.0, work=1.0, err=1.0, scal=1.0),
    perf_new=SiPerfRecord(time=1.0, memory=1.0, work=1.0, err=1.0, scal=1.0),
    domain_base=["cap_a"],
    domain_new=["cap_a", "cap_b"],
    input_support_base=["support_a"],
    input_support_new=["support_a"],
)

# The no-compensation witness fixture: the exact Python mirror of the Lean
# siAccRejectWitness gate inputs of formal/PrnCore/SI/Acceptance.lean (one invalid
# obligation named ob1, zero unproven, a zero-over-zero axiom allowance, no traces,
# an observed error of zero within the bound of one, one passing test, all-ones
# baseline against all-zeros candidate performance, and empty domains).
K_NO_COMPENSATION_GATES: SiGateInputs = SiGateInputs(
    obligations=[SiObligationRecord(name="ob1", status=K_STATUS_INVALID)],
    unproven_count=0,
    axiom_count=0,
    allowed_axiom_count=0,
    traces=[],
    allowed_traces=[],
    err_observed=0.0,
    err_bound=1.0,
    test_results=[True],
    perf_base=SiPerfRecord(time=1.0, memory=1.0, work=1.0, err=1.0, scal=1.0),
    perf_new=SiPerfRecord(time=0.0, memory=0.0, work=0.0, err=0.0, scal=0.0),
    domain_base=[],
    domain_new=[],
    input_support_base=[],
    input_support_new=[],
)

# The provenance-witness gate fixture: the exact Python mirror of the Lean
# siTbWitnessGates of formal/PrnCore/SI/TrustedBase.lean (one proven obligation
# named ob1, a clean Lean gate, an observed error of zero within the bound of one,
# one passing test, equal performance vectors with error one and the rest zero,
# and the capability domain grown from empty to newcap).
K_WITNESS_GATES: SiGateInputs = SiGateInputs(
    obligations=[SiObligationRecord(name="ob1", status=K_STATUS_PROVEN)],
    unproven_count=0,
    axiom_count=0,
    allowed_axiom_count=0,
    traces=[],
    allowed_traces=[],
    err_observed=0.0,
    err_bound=1.0,
    test_results=[True],
    perf_base=SiPerfRecord(time=0.0, memory=0.0, work=0.0, err=1.0, scal=0.0),
    perf_new=SiPerfRecord(time=0.0, memory=0.0, work=0.0, err=1.0, scal=0.0),
    domain_base=[],
    domain_new=["newcap"],
    input_support_base=[],
    input_support_new=[],
)

# The environment fixture of the reproducibility record: caller-provided toolchain,
# seed, and source-hash data (no clock or random source is consulted anywhere).
K_ENVIRONMENT: dict = {
    "python": "3.12.16",
    "jax": "0.12.1",
    "seed": 7,
    "source_hash": "prn-core-0.6.0-fixed",
}

# The measurements fixture of the reproducibility record: caller-provided benchmark
# results as plain JSON data.
K_MEASUREMENTS: dict = {
    "runtime_seconds": 1.0,
    "peak_memory_mb": 2.0,
    "work_units": 3,
    "observed_error": 0.5,
}

# The not-applicable justification fixture: a real justification for excluding the
# Lean gate from a candidate that formalizes nothing.
K_CL_EXCLUSION: str = (
    "the candidate changes no Lean-formalized module, so the Lean gate does not apply"
)

# The evidence text recorded for an excluded check (must match acceptance.py).
K_EVIDENCE_EXCLUDED: str = (
    "the check was excluded as not applicable and was not evaluated"
)


# CEP:WHAT: The shared rejection assertion: the candidate is rejected with exactly one failing check, every other check passing, and one reason text naming the failing check.
# CEP:WHY: design.md section 84.3 requires each of the six checks to be tested failing individually, and section 80.3 requires a single failing check to reject the candidate regardless of the other outcomes; the helper pins the exact per-check pattern once so the six tests differ only in their mutated evidence.
# CEP:STATUS: complete
# CEP:FAILURE: any assertion failing (a wrong verdict, an extra failing check, a missing check, or a reason text that does not name the failing check).
# CEP:ASSUMES: the mutated gates fail exactly the named check.
# CEP:COST: one decide call.
# CEP:EVIDENCE: the six per-check failure tests of this module.
# CEP:SECURITY: no untrusted input.
def assert_single_failure_rejection(gates, failing_check):
    decision = decide(gates)
    assert decision.accepted is False
    by_check = {result.check: result for result in decision.checks}
    assert set(by_check) == set(K_SIX_CHECKS)
    for check in K_SIX_CHECKS:
        if check == failing_check:
            assert by_check[check].passed is False
            assert by_check[check].not_applicable is False
            assert by_check[check].evidence != ""
        else:
            assert by_check[check].passed is True
    assert len(decision.reasons) == 1
    assert decision.reasons[0].startswith(f"check {failing_check} failed")


# CEP:WHAT: The cycle-record fixture builder: one full record over the given gate fixture with the controller's own decision recorded verbatim.
# CEP:WHY: The ledger tests need full cycle records whose decisions were produced by the controller itself (the accepted cycle over the passing fixture and the rejected cycle over the no-compensation witness), so the round trip is tested on the real record shape, not on a hand-built stub.
# CEP:STATUS: complete
# CEP:FAILURE: none; a pure fixture builder over fixed data.
# CEP:ASSUMES: the fixed environment and measurement constants.
# CEP:COST: one decide call per record.
# CEP:EVIDENCE: the ledger round-trip test of this module.
# CEP:SECURITY: no untrusted input.
def cycle_record(cycle_id, gate_inputs, promotion):
    decision = decide(gate_inputs)
    return SiCycleRecord(
        cycle_id=cycle_id,
        hypothesis=f"improvement hypothesis of cycle {cycle_id}",
        candidate_description=f"candidate description of cycle {cycle_id}",
        provenance="agentA",
        gate_inputs=gate_inputs,
        decision=decision,
        environment=dict(K_ENVIRONMENT),
        measurements=dict(K_MEASUREMENTS),
        promotion=promotion,
    )


# One accepted cycle over the passing fixture.
K_RECORD_FIRST: SiCycleRecord = cycle_record(
    "cycle-001", K_PASSING_GATES, "promoted"
)

# One rejected cycle over the no-compensation witness (a rejected record with a
# failing check and a reason must round-trip through the ledger too).
K_RECORD_SECOND: SiCycleRecord = cycle_record(
    "cycle-002", K_NO_COMPENSATION_GATES, "rejected"
)


# CEP:WHAT: The full acceptance of a passing gate record: the verdict is accepted, the improvement kind is capability, no reasons are recorded, and the six per-check results come out in the canonical order, all passed, all applicable, all carrying evidence and the empty justification.
# CEP:WHY: design.md section 80.1 defines acceptance as the six-check conjunction evaluated in order, and section 84.3 requires the acceptance case to be tested; this pins the order (cm, cl, ci, cn, ce, i), the per-check record fields, and the empty reason list of a full pass.
# CEP:STATUS: complete
# CEP:FAILURE: any verdict, kind, reason, order, applicability, justification, or evidence assertion failing.
# CEP:ASSUMES: the passing fixture.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_all_pass_acceptance_with_capability():
    decision = decide(K_PASSING_GATES)
    assert decision.accepted is True
    assert decision.improvement_kinds == [K_IMPROVEMENT_CAPABILITY]
    assert decision.reasons == []
    assert [result.check for result in decision.checks] == list(K_SIX_CHECKS)
    for result in decision.checks:
        assert result.passed is True
        assert result.not_applicable is False
        assert result.justification == ""
        assert result.evidence != ""


# CEP:WHAT: The six gate mirrors pass on the passing fixture and the improvement-kind evaluation answers the capability kind alone.
# CEP:WHY: design.md section 84.3 tests the controller per check; pinning the six gate functions' values on the shared fixture guards the mirrors against drifting from the Lean definitions (siCmB, siClB, siCiB, siCnB, siCeB, and the siImprovementB disjuncts) while the equal performance vectors and the grown capability domain leave capability as the only kind.
# CEP:STATUS: complete
# CEP:FAILURE: any gate function returning False on the fixture or the kinds list differing from the capability kind alone.
# CEP:ASSUMES: the passing fixture.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_gate_functions_pass_on_passing_fixture():
    assert cm_pass(K_PASSING_GATES) is True
    assert cl_pass(K_PASSING_GATES) is True
    assert ci_pass(K_PASSING_GATES) is True
    assert cn_pass(K_PASSING_GATES) is True
    assert ce_pass(K_PASSING_GATES) is True
    assert improvement_kinds(K_PASSING_GATES) == [K_IMPROVEMENT_CAPABILITY]


# CEP:WHAT: The Cm failure: one obligation with the empirical status (support without a universal proof) rejects the candidate through Cm alone.
# CEP:WHY: design.md section 84.3 requires each check failing individually; the empirical status is the Lean siStatusSatisfies false case that is neither unproven nor invalid, so this test pins the vocabulary boundary the Lean siOblEmpiricalNotCorrect theorem states.
# CEP:STATUS: complete
# CEP:FAILURE: an accepted verdict, a passing Cm, any other check failing, or a reason text that does not name the empirical obligation.
# CEP:ASSUMES: the passing fixture with the second obligation's status replaced by empirical.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_cm_failure_rejects():
    gates = dataclasses.replace(
        K_PASSING_GATES,
        obligations=[
            SiObligationRecord(name="ob1", status=K_STATUS_PROVEN),
            SiObligationRecord(name="ob2", status=K_STATUS_EMPIRICAL),
        ],
    )
    assert cm_pass(gates) is False
    assert_single_failure_rejection(gates, K_CHECK_CM)
    assert decide(gates).reasons == [
        "check cm failed: obligation 'ob2' has the non-satisfying status 'empirical'"
    ]


# CEP:WHAT: The Cl failure: a nonzero unproven count rejects the candidate through Cl alone.
# CEP:WHY: design.md section 80.1's Lean gate requires compilation with zero unproven obligations; the mirror of the Lean siAccSorryRejects theorem must reject on a single unresolved proof obligation regardless of the other evidence.
# CEP:STATUS: complete
# CEP:FAILURE: an accepted verdict, a passing Cl, any other check failing, or a wrong reason text.
# CEP:ASSUMES: the passing fixture with the unproven count set to one.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_cl_failure_rejects():
    gates = dataclasses.replace(K_PASSING_GATES, unproven_count=1)
    assert cl_pass(gates) is False
    assert_single_failure_rejection(gates, K_CHECK_CL)
    assert decide(gates).reasons == [
        "check cl failed: unproven count is 1, not zero"
    ]


# CEP:WHAT: The Cl axiom-overage failure: an axiom count above the disclosed allowance rejects the candidate through Cl alone.
# CEP:WHY: design.md section 80.1's Lean gate requires audited axioms, and the mirror of the Lean siAccAxiomRejects theorem must reject when the axiom count exceeds the allowance even though the unproven count is zero.
# CEP:STATUS: complete
# CEP:FAILURE: an accepted verdict, a passing Cl, any other check failing, or a wrong reason text.
# CEP:ASSUMES: the passing fixture with the axiom count set to three against the allowance of two.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_cl_axiom_overage_rejects():
    gates = dataclasses.replace(K_PASSING_GATES, axiom_count=3)
    assert cl_pass(gates) is False
    assert_single_failure_rejection(gates, K_CHECK_CL)
    assert decide(gates).reasons == [
        "check cl failed: axiom count 3 exceeds the disclosed allowance 2"
    ]


# CEP:WHAT: The Ci failure: one implementation trace outside the allowed trace set rejects the candidate through Ci alone.
# CEP:WHY: design.md section 80.1's third check is the applicable implementation refinement obligations, stated as list inclusion; the mirror of the Lean siAccTraceRejects theorem must reject on a single disallowed trace.
# CEP:STATUS: complete
# CEP:FAILURE: an accepted verdict, a passing Ci, any other check failing, or a wrong reason text.
# CEP:ASSUMES: the passing fixture with a second, disallowed trace.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_ci_failure_rejects():
    gates = dataclasses.replace(
        K_PASSING_GATES, traces=["trace_a", "trace_c"]
    )
    assert ci_pass(gates) is False
    assert_single_failure_rejection(gates, K_CHECK_CI)
    assert decide(gates).reasons == [
        "check ci failed: trace 'trace_c' is not in the allowed trace set"
    ]


# CEP:WHAT: The Cn failure: an observed error above the permitted bound rejects the candidate through Cn alone.
# CEP:WHY: design.md section 80.1's fourth check is the applicable numerical contract; the mirror of the Lean siAccErrorRejects theorem must reject on a single violated error bound.
# CEP:STATUS: complete
# CEP:FAILURE: an accepted verdict, a passing Cn, any other check failing, or a wrong reason text.
# CEP:ASSUMES: the passing fixture with the observed error raised above the bound.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_cn_failure_rejects():
    gates = dataclasses.replace(K_PASSING_GATES, err_observed=1.5)
    assert cn_pass(gates) is False
    assert_single_failure_rejection(gates, K_CHECK_CN)
    assert decide(gates).reasons == [
        "check cn failed: observed error 1.5 exceeds the bound 1.0"
    ]


# CEP:WHAT: The Ce failure: one failing mandatory test result rejects the candidate through Ce alone.
# CEP:WHY: design.md section 80.2 condition 4 requires all mandatory regression tests to pass; the mirror of the Lean siAccTestRejects theorem must reject on a single failing battery entry.
# CEP:STATUS: complete
# CEP:FAILURE: an accepted verdict, a passing Ce, any other check failing, or a wrong reason text.
# CEP:ASSUMES: the passing fixture with the second test result failing.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_ce_failure_rejects():
    gates = dataclasses.replace(K_PASSING_GATES, test_results=[True, False])
    assert ce_pass(gates) is False
    assert_single_failure_rejection(gates, K_CHECK_CE)
    assert decide(gates).reasons == [
        "check ce failed: 1 of 2 mandatory test results fail"
    ]


# CEP:WHAT: The I failure: no demonstrated improvement (equal domains and equal performance vectors) rejects the candidate through I alone.
# CEP:WHY: design.md section 80.2 condition 8 requires the candidate to demonstrate an actual improvement of a kind of section 79.3; with the capability domain merely persisted (equal lists) and no performance or error improvement, the improvement gate fails and the candidate is rejected even though every correctness gate passes.
# CEP:STATUS: complete
# CEP:FAILURE: an accepted verdict, a passing I, any other check failing, or a wrong reason text.
# CEP:ASSUMES: the passing fixture with the candidate capability domain equal to the baseline's.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_i_failure_rejects():
    gates = dataclasses.replace(K_PASSING_GATES, domain_new=["cap_a"])
    assert improvement_kinds(gates) == []
    assert_single_failure_rejection(gates, K_CHECK_I)
    decision = decide(gates)
    assert decision.improvement_kinds == []
    assert decision.reasons == [
        "check i failed: no improvement kind is demonstrated"
    ]


# CEP:WHAT: The no-compensation rule: the exact Python mirror of the Lean siAccRejectWitness record — one invalid obligation, an otherwise perfect gate set, and a candidate performance vector of all zeros against an all-ones baseline — is rejected, with the computational and numerical improvement kinds still reported.
# CEP:WHY: design.md sections 79.3 and 80.3 prohibit any weighted score from compensating a correctness violation, and section 83 requires the Lean no-compensation theorem with an explicit witness; this test mirrors the Lean witness exactly (the same obligations, counts, traces, error contract, battery, performance vectors, and domains), asserts the five gate values the Lean witness asserts (siCmB false, siClB, siCiB, siCnB, siCeB, and siImprovementB true), and asserts the rejection: no score field exists anywhere in the decision path, so the strict Pareto improvement cannot rescue the failed correctness check.
# CEP:STATUS: complete
# CEP:FAILURE: an accepted verdict, any gate value departing from the Lean witness, a kind list other than computational and numerical, or a reason text that does not name the invalid obligation.
# CEP:ASSUMES: the witness fixture mirrors formal/PrnCore/SI/Acceptance.lean's siAccRejectWitness field-for-field.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test; the Lean counterpart is siAccRejectWitness in formal/PrnCore/SI/Acceptance.lean.
# CEP:SECURITY: no untrusted input.
def test_no_compensation_rejects_strict_improvement():
    gates = K_NO_COMPENSATION_GATES
    assert cm_pass(gates) is False
    assert cl_pass(gates) is True
    assert ci_pass(gates) is True
    assert cn_pass(gates) is True
    assert ce_pass(gates) is True
    assert improvement_kinds(gates) == [
        K_IMPROVEMENT_COMPUTATIONAL,
        K_IMPROVEMENT_NUMERICAL,
    ]
    decision = decide(gates)
    assert decision.accepted is False
    assert decision.improvement_kinds == [
        K_IMPROVEMENT_COMPUTATIONAL,
        K_IMPROVEMENT_NUMERICAL,
    ]
    assert decision.reasons == [
        "check cm failed: obligation 'ob1' has the non-satisfying status 'invalid'"
    ]
    by_check = {result.check: result for result in decision.checks}
    assert by_check[K_CHECK_CM].passed is False
    for check in (K_CHECK_CL, K_CHECK_CI, K_CHECK_CN, K_CHECK_CE, K_CHECK_I):
        assert by_check[check].passed is True


# CEP:WHAT: The Bool/Prop bridge acceptance on the provenance-witness gates: the exact Python mirror of the Lean siTbWitnessGates record is accepted with the capability improvement kind, the decision is pure (the same inputs give the identical decision twice), and the gate inputs carry no provenance field at all.
# CEP:WHY: design.md section 81.3 requires the acceptance decision to be a function of the artifact's evidence only, never of the provenance or the model that produced the artifact, and the Lean siTbProvenanceWitness and siTbProvenanceWitnessAccepted theorems exhibit the passing side of that boundary on this exact gate record (one proven obligation, an error budget of one, a capability expansion to newcap); the structural assertion (no provenance field on SiGateInputs) is the Python-side mirror of the Lean siTbProvenanceIrrelevance theorem: the decision cannot read what the record does not carry.
# CEP:STATUS: complete
# CEP:FAILURE: a rejected verdict, a kind list other than capability, a reason recorded, a non-canonical check order, an unstable repeated decision, or a provenance field discovered on the gate inputs.
# CEP:ASSUMES: the witness fixture mirrors formal/PrnCore/SI/TrustedBase.lean's siTbWitnessGates field-for-field.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test; the Lean counterpart is siTbProvenanceWitnessAccepted in formal/PrnCore/SI/TrustedBase.lean.
# CEP:SECURITY: no untrusted input.
def test_provenance_witness_accepted():
    decision = decide(K_WITNESS_GATES)
    assert decision.accepted is True
    assert decision.improvement_kinds == [K_IMPROVEMENT_CAPABILITY]
    assert decision.reasons == []
    assert [result.check for result in decision.checks] == list(K_SIX_CHECKS)
    assert all(result.passed for result in decision.checks)
    assert all(field.name != "provenance" for field in dataclasses.fields(SiGateInputs))
    assert decide(K_WITNESS_GATES) == decision


# CEP:WHAT: The justified not-applicable exclusion: marking the Lean gate not applicable with a real justification accepts a candidate whose unproven count would otherwise fail Cl, the exclusion is recorded with the caller's justification text and the not-evaluated evidence, every other check stays evaluated, and without the exclusion the same gates are rejected.
# CEP:WHY: design.md section 80.1 requires a check that does not apply to be recorded as not applicable with a justification instead of silently skipped, and section 84.3 requires the justification rule to be tested; the exclusion must change the verdict exactly for the excluded check, which the with-and-without pair pins.
# CEP:STATUS: complete
# CEP:FAILURE: a rejected verdict under the exclusion, a missing justification on the excluded check, an exclusion leaking onto another check, or the unexcluded gates being accepted.
# CEP:ASSUMES: the passing fixture with the unproven count set to two.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_not_applicable_with_justification_accepts():
    gates = dataclasses.replace(K_PASSING_GATES, unproven_count=2)
    assert cl_pass(gates) is False
    assert decide(gates).accepted is False
    decision = decide(gates, not_applicable={K_CHECK_CL: K_CL_EXCLUSION})
    assert decision.accepted is True
    assert decision.reasons == []
    by_check = {result.check: result for result in decision.checks}
    excluded = by_check[K_CHECK_CL]
    assert excluded.not_applicable is True
    assert excluded.passed is False
    assert excluded.justification == K_CL_EXCLUSION
    assert excluded.evidence == K_EVIDENCE_EXCLUDED
    for check in K_SIX_CHECKS:
        if check != K_CHECK_CL:
            assert by_check[check].not_applicable is False
            assert by_check[check].justification == ""


# CEP:WHAT: The unjustified exclusion: an empty or whitespace-only justification for a not-applicable check raises ValueError from evaluate_gates and from decide.
# CEP:WHY: design.md section 80.1 forbids silently skipping a check: an exclusion without a justification is exactly the silent skip the design prohibits, so the controller must fail loudly (section 84.3 requires the not-applicable justification rule to be tested, and the whitespace-only case must not slip through a bare truthiness check).
# CEP:STATUS: complete
# CEP:FAILURE: any of the three calls not raising ValueError.
# CEP:ASSUMES: the failing-Cl fixture of the not-applicable test.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_not_applicable_empty_justification_raises():
    gates = dataclasses.replace(K_PASSING_GATES, unproven_count=2)
    with pytest.raises(ValueError):
        evaluate_gates(gates, {K_CHECK_CL: ""})
    with pytest.raises(ValueError):
        evaluate_gates(gates, {K_CHECK_CL: "   "})
    with pytest.raises(ValueError):
        decide(gates, {K_CHECK_CL: ""})


# CEP:WHAT: The unknown-status behavior: an obligation carrying a status string outside the five-status vocabulary fails Cm without raising any exception.
# CEP:WHY: design.md section 80.1's Cm check is defined over the closed status vocabulary, and the acceptance side documents the closed-world choice: an unrecognized status is not a satisfying status (it cannot establish an obligation), so the gate fails rather than raising or defaulting to a pass; this pins that a corrupted or adversarial status string can never pass as satisfying.
# CEP:STATUS: complete
# CEP:FAILURE: cm_pass raising, cm_pass returning True, an accepted verdict, or a reason text not naming the unknown status.
# CEP:ASSUMES: the passing fixture with the single obligation's status replaced by the unknown string legendary.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_unknown_status_fails_cm_without_raising():
    gates = dataclasses.replace(
        K_PASSING_GATES,
        obligations=[SiObligationRecord(name="ob1", status="legendary")],
    )
    assert cm_pass(gates) is False
    decision = decide(gates)
    assert decision.accepted is False
    assert decision.reasons == [
        "check cm failed: obligation 'ob1' has the non-satisfying status 'legendary'"
    ]


# CEP:WHAT: The computational-only improvement kind: a strictly better work component with all other components equal and equal domains answers exactly the computational kind.
# CEP:WHY: design.md section 79.3's kind B is the strict Pareto improvement (no worse anywhere, strictly better somewhere); the work component alone carries it here, and the equal error and the persisted domain keep kinds C and A out, so the classification answers the single kind.
# CEP:STATUS: complete
# CEP:FAILURE: a kind list other than the computational kind alone.
# CEP:ASSUMES: the passing fixture with the candidate work halved and the domain persisted.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_improvement_kinds_computational_only():
    gates = dataclasses.replace(
        K_PASSING_GATES,
        perf_new=SiPerfRecord(time=1.0, memory=1.0, work=0.5, err=1.0, scal=1.0),
        domain_new=["cap_a"],
    )
    assert improvement_kinds(gates) == [K_IMPROVEMENT_COMPUTATIONAL]


# CEP:WHAT: The numerical-only improvement kind: a strictly smaller error with a strictly worse time (so no weak dominance) and a persisted domain answers exactly the numerical kind.
# CEP:WHY: design.md section 79.3's kind C is the precision or stability improvement, which holds without any Pareto dominance: the candidate is strictly worse in time and strictly better in error, so kind B is out and kind C alone answers, which pins the independence of the three disjuncts.
# CEP:STATUS: complete
# CEP:FAILURE: a kind list other than the numerical kind alone.
# CEP:ASSUMES: the passing fixture with the candidate error halved and the time doubled.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_improvement_kinds_numerical_only():
    gates = dataclasses.replace(
        K_PASSING_GATES,
        perf_new=SiPerfRecord(time=2.0, memory=1.0, work=1.0, err=0.5, scal=1.0),
        domain_new=["cap_a"],
    )
    assert improvement_kinds(gates) == [K_IMPROVEMENT_NUMERICAL]


# CEP:WHAT: The all-three improvement kinds: a grown capability domain, a strict memory improvement with everything else no worse, and a strictly smaller error answer all three kinds in the fixed order capability, computational, numerical.
# CEP:WHY: design.md section 79.3's kinds A, B, and C are disjuncts of the improvement gate, and a candidate may demonstrate several at once; the fixed order of the returned list is part of the deterministic record contract, so the all-three case pins both the classification and the ordering.
# CEP:STATUS: complete
# CEP:FAILURE: a kind list other than the three kinds in the fixed order.
# CEP:ASSUMES: the passing fixture with the candidate memory halved and error halved.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_improvement_kinds_all_three():
    gates = dataclasses.replace(
        K_PASSING_GATES,
        perf_new=SiPerfRecord(time=1.0, memory=0.5, work=1.0, err=0.5, scal=1.0),
    )
    assert improvement_kinds(gates) == [
        K_IMPROVEMENT_CAPABILITY,
        K_IMPROVEMENT_COMPUTATIONAL,
        K_IMPROVEMENT_NUMERICAL,
    ]


# CEP:WHAT: The canonical record serialization: to_json is stable across calls, equals the sorted re-dump of its own parsed payload, is independent of the environment dict's insertion order, and from_json reconstructs an equal record.
# CEP:WHY: design.md sections 84.1 and 84.4 require the complete history preserved reproducibly, and standard.md chapter 28.3 requires sorted output where order is not semantic and no dict-insertion-order dependence; the three pins (stability, canonicality, order independence) together with the from_json equality are what make two ledger appends of the same records byte-identical.
# CEP:STATUS: complete
# CEP:FAILURE: an unstable text, a non-canonical text, an order-dependent text, or a reconstructed record that differs from the original.
# CEP:ASSUMES: the accepted cycle fixture.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_cycle_record_serialization_is_canonical():
    text = K_RECORD_FIRST.to_json()
    assert K_RECORD_FIRST.to_json() == text
    assert (
        json.dumps(json.loads(text), sort_keys=True, separators=K_JSON_SEPARATORS)
        == text
    )
    assert SiCycleRecord.from_json(text) == K_RECORD_FIRST
    first_ordered = SiCycleRecord(
        cycle_id="cycle-000",
        hypothesis="hypothesis",
        candidate_description="description",
        provenance="agentA",
        environment={"seed": 7, "jax": "0.12.1"},
        measurements={},
        promotion="pending",
    )
    second_ordered = SiCycleRecord(
        cycle_id="cycle-000",
        hypothesis="hypothesis",
        candidate_description="description",
        provenance="agentA",
        environment={"jax": "0.12.1", "seed": 7},
        measurements={},
        promotion="pending",
    )
    assert first_ordered.to_json() == second_ordered.to_json()


# CEP:WHAT: The ledger round trip and byte-identical determinism: a missing file loads as the empty list, two appended cycles reload through from_json equal to the originals (through the cycles property too), a second ledger instance appending the same records to a fresh path writes byte-identical file content, a third instance rewriting the first path after deletion reproduces the same bytes, and the file holds a JSON array of the two records.
# CEP:WHY: design.md section 84.1 requires the improvement ledger that preserves the complete history, and section 84.4 requires every cycle's full record appended; standard.md chapter 28.3 requires deterministic output, so the ledger's file must be one pure function of the record sequence — no clock, no random source, no instance state, no dict-iteration-order dependence — which the cross-instance byte-identity pins (the from_json equality pins that the preserved history is the live record, not an opaque archive).
# CEP:STATUS: complete
# CEP:FAILURE: a non-empty initial load, a reloaded record differing from the original, a cycles property differing from the load, byte-differing files across instances, or a file that is not the JSON array of the two records.
# CEP:ASSUMES: the two cycle fixtures (one accepted, one rejected); the pytest tmp_path fixture.
# CEP:COST: linear in the two records.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input; writes only under the pytest temporary directory.
def test_ledger_round_trip_and_byte_identical_determinism(tmp_path):
    first_path = tmp_path / "ledger_first.json"
    ledger = SiImprovementLedger(first_path)
    assert ledger.load() == []
    ledger.append(K_RECORD_FIRST)
    ledger.append(K_RECORD_SECOND)
    assert ledger.load() == [K_RECORD_FIRST, K_RECORD_SECOND]
    assert ledger.cycles == [K_RECORD_FIRST, K_RECORD_SECOND]
    second_path = tmp_path / "ledger_second.json"
    second = SiImprovementLedger(second_path)
    second.append(K_RECORD_FIRST)
    second.append(K_RECORD_SECOND)
    assert first_path.read_bytes() == second_path.read_bytes()
    first_path.unlink()
    third = SiImprovementLedger(first_path)
    third.append(K_RECORD_FIRST)
    third.append(K_RECORD_SECOND)
    assert first_path.read_bytes() == second_path.read_bytes()
    entries = json.loads(first_path.read_text(encoding="utf-8"))
    assert len(entries) == 2
    assert SiCycleRecord.from_json(
        json.dumps(entries[0], sort_keys=True, separators=K_JSON_SEPARATORS)
    ) == K_RECORD_FIRST
# CEP:ID: CS-435
# CEP:WHAT: The corrupted-ledger refusal: a present file that is not a JSON array fails load loudly.
# CEP:WHY: standard.md chapter 61's reality curve requires the persistence layer's worst-case inputs pinned by tests rather than by prose; a silent skip would hide corrupted history.
# CEP:STATUS: complete
# CEP:FAILURE: load not raising ValueError fails the test.
# CEP:ASSUMES: the temporary file holds a JSON object instead of the array format.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_corrupted_ledger_load_raises(tmp_path):
    corrupted = tmp_path / "ledger.json"
    corrupted.write_text('{"not": "an array"}', encoding="utf-8")
    with pytest.raises(ValueError):
        SiImprovementLedger(corrupted).load()
# CEP:ID: CS-436
# CEP:WHAT: The non-object payload refusal of from_json: a JSON array payload raises ValueError naming the payload type.
# CEP:WHY: the documented from_json failure behavior must be pinned by a test, not stated only in prose.
# CEP:STATUS: complete
# CEP:FAILURE: a different exception type or no exception fails the test.
# CEP:ASSUMES: the payload is a JSON array.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_from_json_non_object_raises():
    with pytest.raises(ValueError, match="list"):
        SiCycleRecord.from_json("[]")
# CEP:ID: CS-437
# CEP:WHAT: The non-serializable environment refusal of to_json: a set inside the environment dict raises TypeError.
# CEP:WHY: the documented serialization failure behavior must be pinned; json.dumps of a set is not canonical JSON.
# CEP:STATUS: complete
# CEP:FAILURE: a silent success fails the test.
# CEP:ASSUMES: the record otherwise carries valid fields.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_to_json_non_serializable_environment_raises():
    record = dataclasses.replace(K_RECORD_FIRST, environment={"seeds": {1, 2}})
    with pytest.raises(TypeError):
        record.to_json()
# CEP:ID: CS-438
# CEP:WHAT: The typo'd-exclusion fail-safe: an exclusion key that is not one of the six canonical check names excludes nothing, so the evaluation proceeds and the typo'd check itself is still evaluated.
# CEP:WHY: design.md section 80.1 forbids silently skipping checks; a misspelled key must not silently silence the intended check, and this pins the fail-safe.
# CEP:STATUS: complete
# CEP:FAILURE: an accepted decision on failing gates (the typo'd key silently excluding a real check) fails the test.
# CEP:ASSUMES: the K_WITNESS_GATES record passes every real check.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_typo_exclusion_key_is_fail_safe():
    decision = decide(
        K_WITNESS_GATES,
        not_applicable={"cmm": "a misspelled check name excludes nothing"},
    )
    assert decision.accepted is True
    evaluated = [result for result in decision.checks if not result.not_applicable]
    assert len(evaluated) == 6
