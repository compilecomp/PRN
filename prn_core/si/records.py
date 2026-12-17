# CEP:FILE: prn_core/si/records.py
# CEP:WHAT: The reproducibility records and improvement ledger of design.md Part XX (sections 79.3, 80.1, 84.1, and 84.4): the proof-status vocabulary constants (proven, conditional, empirical, unproven, invalid) with the satisfying pair and the check-name and improvement-kind constants; the record dataclasses SiObligationRecord (a named status, the Python mirror of the Lean SiObligation structure), SiPerfRecord (the five lower-is-better performance components, the Python mirror of the Lean SiPerfVector structure), SiGateInputs (the gate-evidence mirror of the Lean SiGateInputs structure: the obligation list, the Lean gate counts, the trace lists, the error contract, the test results, the two performance vectors, and the capability and input-support domains), SiCheckResult and SiDecision (the per-check and overall outputs of the acceptance controller of section 80.1), and SiCycleRecord (one improvement cycle with its hypothesis, candidate description, provenance, gate inputs, decision, caller-provided environment and measurements dicts, and promotion) with its canonical deterministic JSON serialization, together with the SiImprovementLedger, which preserves the complete improvement history as a deterministic full-file rewrite of a JSON array of cycle records.
# CEP:WHY: design.md section 84.1 assigns this module the authoritative reproducibility record (source hashes, toolchain versions, seeds, benchmark parameters, results, carried verbatim in the caller-provided environment and measurements dicts) and the improvement ledger that preserves the complete history, and section 84.4 requires every cycle's full record appended to that ledger; section 80.1 requires every check a candidate is subjected to to be recorded with its outcome and evidence, so the decision and its per-check results are records here rather than ad hoc tuples; the gate-input record is the field-for-field Python mirror of formal/PrnCore/SI/Basic.lean's SiGateInputs structure so the acceptance predicate of prn_core/si/acceptance.py evaluates exactly the evidence the Lean gate functions evaluate, and the serialization is canonical (json.dumps with sorted keys and fixed separators, standard.md chapter 28.3) so two ledger instances given the same appends write byte-identical files.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: from_json raises ValueError when the text is not a JSON object, and json.loads' own error (a ValueError subclass) propagates on malformed text; the ledger load returns the empty list only for a missing file and raises when a present file does not hold a JSON list, so a corrupted ledger fails loudly instead of being silently replaced; append rewrites the whole file from the file's own contents plus the appended record, so history is never silently dropped; the serialization never consults the clock or any random source (timestamps are caller-provided data inside environment and measurements, standard.md chapter 28.3), and dict key order is normalized away by the sorted serialization.
# CEP:ASSUMES: obligation status strings are compared against the module status constants only, and an unrecognized status is a non-satisfying status for the acceptance side, never an exception; environment and measurements are caller-provided plain JSON-serializable dicts; the ledger path is controlled by the trusted caller (design.md section 84.1, authoritative tree).
# CEP:COST: serialization and reload are linear in the record size; the ledger append is one read plus one full-file rewrite, linear in the stored cycle count.
# CEP:EVIDENCE: tests/test_si_acceptance.py (the record round trip, the canonical-serialization and dict-order independence cases, and the byte-identical ledger determinism).
# CEP:SECURITY: no untrusted input; the ledger writes only the caller-provided path.

"""PRN-SI reproducibility records and the improvement ledger (design.md Part XX)."""

import dataclasses
import json
import os
import pathlib

# Proof status of a kernel-checked proof (Lean SiProofStatus.proven): satisfying.
K_STATUS_PROVEN: str = "proven"

# Proof status of a proof under recorded assumptions (Lean SiProofStatus.conditional): satisfying.
K_STATUS_CONDITIONAL: str = "conditional"

# Proof status of empirical support without a universal proof (Lean SiProofStatus.empirical): not satisfying.
K_STATUS_EMPIRICAL: str = "empirical"

# Proof status of no accepted proof (Lean SiProofStatus.unproven): not satisfying.
K_STATUS_UNPROVEN: str = "unproven"

# Proof status of a disproven or violated obligation (Lean SiProofStatus.invalid): not satisfying.
K_STATUS_INVALID: str = "invalid"

# The statuses that satisfy the correctness predicate (Lean siStatusSatisfies over
# the five statuses): proven and conditional only. An unrecognized status string is
# not in this tuple, so the Cm gate of the acceptance side fails on it instead of
# raising.
K_SATISFYING_STATUSES: tuple = (K_STATUS_PROVEN, K_STATUS_CONDITIONAL)

# Check name of mathematical correctness (Cm of design.md section 80.1, Lean siCmB).
K_CHECK_CM: str = "cm"

# Check name of the Lean gate (Cl of design.md section 80.1, Lean siClB).
K_CHECK_CL: str = "cl"

# Check name of implementation refinement (Ci of design.md section 80.1, Lean siCiB).
K_CHECK_CI: str = "ci"

# Check name of the numerical contract (Cn of design.md section 80.1, Lean siCnB).
K_CHECK_CN: str = "cn"

# Check name of the empirical battery (Ce of design.md section 80.1, Lean siCeB).
K_CHECK_CE: str = "ce"

# Check name of demonstrated improvement (I of design.md section 80.1, Lean siImprovementB).
K_CHECK_I: str = "i"

# Improvement kind A of design.md section 79.3: verified capability-domain
# expansion (Lean siListProperIncl over the capability domains).
K_IMPROVEMENT_CAPABILITY: str = "capability"

# Improvement kind B of design.md section 79.3: strict performance improvement
# (Lean siPerfStrictlyImproves: no worse in all five components and strictly
# better in at least one).
K_IMPROVEMENT_COMPUTATIONAL: str = "computational"

# Improvement kind C of design.md section 79.3: numerical error improvement (the
# candidate's error component strictly below the baseline's).
K_IMPROVEMENT_NUMERICAL: str = "numerical"

# Separator pair of the canonical record serialization: compact items, one space
# after each key's colon.
K_JSON_SEPARATORS: tuple = (",", ": ")

# Opening text of the ledger file (a JSON array, one cycle record per line).
K_LEDGER_OPEN: str = "[\n"

# Separator between two cycle records inside the ledger file.
K_LEDGER_SEPARATOR: str = ",\n"

# Closing text of the ledger file.
K_LEDGER_CLOSE: str = "\n]\n"


# CEP:WHAT: One obligation record: its name and its proof-status string.
# CEP:WHY: design.md section 79.3 defines correctness over the authoritative specification set's obligations and section 80.1's Cm check evaluates exactly this vocabulary; the record is the Python mirror of the Lean SiObligation structure (a named SiProofStatus) so the gate evaluates the same evidence the Lean model carries.
# CEP:STATUS: complete
# CEP:FAILURE: none; a frozen data record.
# CEP:ASSUMES: the status is one of the five module status constants; an unrecognized status is a non-satisfying status for the acceptance side, never an exception.
# CEP:COST: data only.
# CEP:EVIDENCE: tests/test_si_acceptance.py.
# CEP:SECURITY: no untrusted input.
@dataclasses.dataclass(frozen=True)
class SiObligationRecord:
    """One obligation: its name and its proof-status string (Lean SiObligation)."""

    name: str
    status: str


# CEP:WHAT: The performance vector record: the five lower-is-better cost components time, memory, work, err, and scal of design.md section 79.3's Q(P).
# CEP:WHY: section 79.3 defines the multi-objective performance vector with execution time, memory consumption, computational work, numerical error, and scalability, and evaluation is multi-objective with no scalar compensation, so the components are carried as five separate fields exactly as the Lean SiPerfVector structure carries five rationals (the Python side carries floats); the improvement classification of prn_core/si/acceptance.py then evaluates exactly the five components the Lean siPerfNoWorse and siPerfStrictlyImproves orders evaluate.
# CEP:STATUS: complete
# CEP:FAILURE: none; a frozen data record.
# CEP:ASSUMES: the components are finite floats (the Lean model carries rationals); every component is a lower-is-better cost.
# CEP:COST: data only.
# CEP:EVIDENCE: tests/test_si_acceptance.py.
# CEP:SECURITY: no untrusted input.
@dataclasses.dataclass(frozen=True)
class SiPerfRecord:
    """The five lower-is-better performance components (Lean SiPerfVector)."""

    time: float
    memory: float
    work: float
    err: float
    scal: float


# CEP:WHAT: The gate-input record of one candidate: the obligation list, the unproven and axiom counts with the disclosed axiom allowance, the implementation traces and the allowed trace set, the observed error and its bound, the mandatory test results, the baseline and candidate performance vectors, and the baseline and candidate capability and input-support domains.
# CEP:WHY: design.md section 80.1 defines the acceptance predicate over exactly this evidence, and section 80.4 requires the controller to consume the candidate artifact and the evaluation reports rather than the agent's self-assessment; this record is the field-for-field Python mirror of the Lean SiGateInputs structure of formal/PrnCore/SI/Basic.lean (the field unproven_count mirrors unprovenCount), and it deliberately carries no provenance field, because the Lean SiCandidateArtifact carries the provenance separately and the siTbProvenanceIrrelevance theorem of formal/PrnCore/SI/TrustedBase.lean proves acceptance reads only these gate inputs, so the Python mirror keeps the same separation and the controller cannot consult provenance even by accident.
# CEP:STATUS: complete
# CEP:FAILURE: none; a frozen data record whose evaluation belongs to prn_core/si/acceptance.py.
# CEP:ASSUMES: the record was assembled by the trusted evaluation side (design.md section 80.4); the status vocabulary and the finite-list model are the Lean model's; every list field defaults to empty and every numeric field to zero, so a bare SiGateInputs() is the vacuous record whose obligations, traces, and tests all pass vacuously while the improvement gate fails.
# CEP:COST: data only.
# CEP:EVIDENCE: tests/test_si_acceptance.py (the passing fixture, the Lean witness mirrors, and the per-check failure variants).
# CEP:SECURITY: no untrusted input.
@dataclasses.dataclass(frozen=True)
class SiGateInputs:
    """The gate inputs of one candidate (the Python mirror of Lean SiGateInputs)."""

    obligations: list[SiObligationRecord] = dataclasses.field(default_factory=list)
    unproven_count: int = 0
    axiom_count: int = 0
    allowed_axiom_count: int = 0
    traces: list[str] = dataclasses.field(default_factory=list)
    allowed_traces: list[str] = dataclasses.field(default_factory=list)
    err_observed: float = 0.0
    err_bound: float = 0.0
    test_results: list[bool] = dataclasses.field(default_factory=list)
    perf_base: SiPerfRecord = SiPerfRecord(
        time=0.0, memory=0.0, work=0.0, err=0.0, scal=0.0
    )
    perf_new: SiPerfRecord = SiPerfRecord(
        time=0.0, memory=0.0, work=0.0, err=0.0, scal=0.0
    )
    domain_base: list[str] = dataclasses.field(default_factory=list)
    domain_new: list[str] = dataclasses.field(default_factory=list)
    input_support_base: list[str] = dataclasses.field(default_factory=list)
    input_support_new: list[str] = dataclasses.field(default_factory=list)


# CEP:WHAT: One evaluated check record: the check name, the outcome, the applicability flag, the justification of a not-applicable exclusion, and the factual evidence text.
# CEP:WHY: design.md section 80.1 requires the controller to evaluate the six checks in order and to record a non-applying check as not applicable with a justification, forbidding the silent skipping of any check; the per-check record carries that outcome-and-evidence trail so every decision is auditable after the fact, and the justification field is the recorded exclusion reason (the empty string for an evaluated check, because no exclusion was claimed).
# CEP:STATUS: complete
# CEP:FAILURE: none; a frozen data record.
# CEP:ASSUMES: the check name is one of the module check constants; the evidence string is the controller's factual statement of the measured inputs.
# CEP:COST: data only.
# CEP:EVIDENCE: tests/test_si_acceptance.py.
# CEP:SECURITY: no untrusted input.
@dataclasses.dataclass(frozen=True)
class SiCheckResult:
    """One evaluated check: outcome, applicability, justification, evidence."""

    check: str
    passed: bool
    not_applicable: bool
    justification: str
    evidence: str


# CEP:WHAT: The acceptance decision record: the verdict, the per-check results in the canonical order, the improvement kinds found, one short reason text per failing check, and the goal-mode fields (the declared goal's name, the goal-advance verdict, and the two-component goal evidence text; empty, false, and empty without a declared goal).
# CEP:WHY: design.md sections 80.1 and 80.3 make acceptance the conjunction of the six check outcomes with the no-compensation rule, and section 84.1 requires the controller to return the decision with per-check evidence; the record carries no performance-score field anywhere so no weighted score can enter a decision after the fact (the Lean siAccNoCompensation theorem's non-consultation, mirrored structurally).
# CEP:STATUS: complete
# CEP:FAILURE: none; a data record produced by the decide function of prn_core/si/acceptance.py.
# CEP:ASSUMES: the checks list is the controller's canonical-order output; the reasons list is empty exactly when the verdict is accepted.
# CEP:COST: data only.
# CEP:EVIDENCE: tests/test_si_acceptance.py.
# CEP:SECURITY: no untrusted input.
@dataclasses.dataclass(frozen=True)
class SiDecision:
    """The acceptance decision: verdict, checks, kinds, reasons, goal fields."""

    accepted: bool
    checks: list[SiCheckResult] = dataclasses.field(default_factory=list)
    improvement_kinds: list[str] = dataclasses.field(default_factory=list)
    reasons: list[str] = dataclasses.field(default_factory=list)
    goal: str = ""
    goal_advanced: bool = False
    goal_evidence: str = ""


# CEP:WHAT: The JSON payload of one performance vector record: the five components under their field names.
# CEP:WHY: The cycle-record serialization expands every nested record into plain dictionaries so the payload is pure JSON data with no type tags; the five-key form is the SiPerfRecord mirror of the Lean SiPerfVector.
# CEP:STATUS: complete
# CEP:FAILURE: none; a pure dictionary builder.
# CEP:ASSUMES: the record is a SiPerfRecord.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_si_acceptance.py::test_cycle_record_serialization_is_canonical.
# CEP:SECURITY: no untrusted input.
def _perf_payload(perf):
    return {
        "time": perf.time,
        "memory": perf.memory,
        "work": perf.work,
        "err": perf.err,
        "scal": perf.scal,
    }


# CEP:ID: CS-367
# CEP:WHAT: The canonical JSON payload of one gate-input record: every field of the SiGateInputs mirror with the obligation list and the two performance vectors expanded into plain dictionaries, or none when no gate inputs are carried.
# CEP:WHY: The cycle record's serialization must carry the full gate evidence (design.md section 84.4: every cycle's full record), and the payload mirrors the Lean SiGateInputs structure field-for-field under the Python field names so the recorded evidence and the evaluated evidence are the same data; the none case covers cycle records recorded before any gate evaluation (a stage failure returns the cycle to recording without gate inputs, section 84.4).
# CEP:STATUS: complete
# CEP:FAILURE: none; a pure dictionary builder over the record's own fields.
# CEP:ASSUMES: the record is a SiGateInputs or none.
# CEP:COST: linear in the record's list lengths.
# CEP:EVIDENCE: tests/test_si_acceptance.py::test_cycle_record_serialization_is_canonical.
# CEP:SECURITY: no untrusted input.
def _gate_inputs_payload(gate_inputs):
    if gate_inputs is None:
        return None
    return {
        "obligations": [
            {"name": record.name, "status": record.status}
            for record in gate_inputs.obligations
        ],
        "unproven_count": gate_inputs.unproven_count,
        "axiom_count": gate_inputs.axiom_count,
        "allowed_axiom_count": gate_inputs.allowed_axiom_count,
        "traces": list(gate_inputs.traces),
        "allowed_traces": list(gate_inputs.allowed_traces),
        "err_observed": gate_inputs.err_observed,
        "err_bound": gate_inputs.err_bound,
        "test_results": list(gate_inputs.test_results),
        "perf_base": _perf_payload(gate_inputs.perf_base),
        "perf_new": _perf_payload(gate_inputs.perf_new),
        "domain_base": list(gate_inputs.domain_base),
        "domain_new": list(gate_inputs.domain_new),
        "input_support_base": list(gate_inputs.input_support_base),
        "input_support_new": list(gate_inputs.input_support_new),
    }


# CEP:ID: CS-368
# CEP:WHAT: The canonical JSON payload of one decision record: the verdict, the per-check results with each SiCheckResult expanded into a plain dictionary, the improvement kinds found, one reason text per failing check, and the three goal-mode fields (the goal name, the advance verdict, and the goal evidence), or none when no decision is carried.
# CEP:WHY: The cycle record's serialization must carry the controller's full per-check evidence trail (design.md section 80.1: every check recorded with its outcome and evidence; section 84.3: the decision is tested per check), and the payload expands each SiCheckResult into the five plain fields so the payload is pure JSON data with no type tags; the none case covers stage-failure cycles recorded without a decision.
# CEP:STATUS: complete
# CEP:FAILURE: none; a pure dictionary builder over the record's own fields.
# CEP:ASSUMES: the record is a SiDecision or none.
# CEP:COST: linear in the check count.
# CEP:EVIDENCE: tests/test_si_acceptance.py::test_ledger_round_trip_and_byte_identical_determinism.
# CEP:SECURITY: no untrusted input.
def _decision_payload(decision):
    if decision is None:
        return None
    return {
        "accepted": decision.accepted,
        "checks": [
            {
                "check": result.check,
                "passed": result.passed,
                "not_applicable": result.not_applicable,
                "justification": result.justification,
                "evidence": result.evidence,
            }
            for result in decision.checks
        ],
        "improvement_kinds": list(decision.improvement_kinds),
        "reasons": list(decision.reasons),
        "goal": decision.goal,
        "goal_advanced": decision.goal_advanced,
        "goal_evidence": decision.goal_evidence,
    }


# CEP:WHAT: The performance vector record rebuilt from its JSON payload.
# CEP:WHY: The reconstruction side of the canonical serialization; the five components are read under their field names so a record and its reconstruction compare equal.
# CEP:STATUS: complete
# CEP:FAILURE: a missing key raises KeyError with the component's name, an explicit failure rather than a silent default.
# CEP:ASSUMES: the payload was produced by the serialization side of this module.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_si_acceptance.py::test_cycle_record_serialization_is_canonical.
# CEP:SECURITY: no untrusted input.
def _perf_from_payload(payload):
    return SiPerfRecord(
        time=payload["time"],
        memory=payload["memory"],
        work=payload["work"],
        err=payload["err"],
        scal=payload["scal"],
    )


# CEP:ID: CS-369
# CEP:WHAT: The gate-input record rebuilt from its canonical JSON payload.
# CEP:WHY: The reconstruction side of the cycle-record serialization: the ledger reloads stored cycles as live SiGateInputs records so a reloaded record and the original compare equal field-for-field, which is what makes the improvement history auditable rather than merely archivable.
# CEP:STATUS: complete
# CEP:FAILURE: a missing key raises KeyError with the field's name, an explicit failure rather than a silent default.
# CEP:ASSUMES: the payload was produced by _gate_inputs_payload.
# CEP:COST: linear in the payload's list lengths.
# CEP:EVIDENCE: tests/test_si_acceptance.py::test_ledger_round_trip_and_byte_identical_determinism.
# CEP:SECURITY: no untrusted input.
def _gate_inputs_from_payload(payload):
    return SiGateInputs(
        obligations=[
            SiObligationRecord(name=entry["name"], status=entry["status"])
            for entry in payload["obligations"]
        ],
        unproven_count=payload["unproven_count"],
        axiom_count=payload["axiom_count"],
        allowed_axiom_count=payload["allowed_axiom_count"],
        traces=list(payload["traces"]),
        allowed_traces=list(payload["allowed_traces"]),
        err_observed=payload["err_observed"],
        err_bound=payload["err_bound"],
        test_results=list(payload["test_results"]),
        perf_base=_perf_from_payload(payload["perf_base"]),
        perf_new=_perf_from_payload(payload["perf_new"]),
        domain_base=list(payload["domain_base"]),
        domain_new=list(payload["domain_new"]),
        input_support_base=list(payload["input_support_base"]),
        input_support_new=list(payload["input_support_new"]),
    )


# CEP:ID: CS-370
# CEP:WHAT: The decision record rebuilt from its canonical JSON payload.
# CEP:WHY: The reconstruction side of the cycle-record serialization: each stored per-check result comes back as a SiCheckResult with its outcome, applicability, justification, and evidence, so a reloaded decision carries the same audit trail the controller produced.
# CEP:STATUS: complete
# CEP:FAILURE: a missing non-goal key raises KeyError with the field's name, an explicit failure rather than a silent default; the three goal keys carry the documented legacy defaults (empty name, false, empty evidence) for payloads written before the goal-directed revision, so a stored record reloads as the decision the controller produced at its own time.
# CEP:ASSUMES: the payload was produced by _decision_payload, or by the pre-goal-revision serialization that lacked the goal keys.
# CEP:COST: linear in the check count.
# CEP:EVIDENCE: tests/test_si_acceptance.py::test_ledger_round_trip_and_byte_identical_determinism; tests/test_si_goal.py::test_decision_payload_goal_round_trip_and_legacy_defaults.
# CEP:SECURITY: no untrusted input.
def _decision_from_payload(payload):
    return SiDecision(
        accepted=payload["accepted"],
        checks=[
            SiCheckResult(
                check=entry["check"],
                passed=entry["passed"],
                not_applicable=entry["not_applicable"],
                justification=entry["justification"],
                evidence=entry["evidence"],
            )
            for entry in payload["checks"]
        ],
        improvement_kinds=list(payload["improvement_kinds"]),
        reasons=list(payload["reasons"]),
        # The goal fields default for records written before the goal-directed
        # revision (the ledger's first cycle predates them), so a stored record
        # reloads as the decision the controller produced at its own time.
        goal=payload.get("goal", ""),
        goal_advanced=payload.get("goal_advanced", False),
        goal_evidence=payload.get("goal_evidence", ""),
    )


# CEP:WHAT: One improvement cycle record: the cycle identifier, the hypothesis text, the candidate description, the provenance string, the gate inputs (none before evaluation), the decision (none before evaluation), the caller-provided environment and measurements dicts of the reproducibility record, and the promotion disposition.
# CEP:WHY: design.md section 84.4 requires every cycle's full record appended to the ledger, and section 84.1 requires the reproducibility record to carry source hashes, toolchain versions, seeds, benchmark parameters, and results: the environment and measurements dicts carry exactly that caller-provided data, and this module never generates a timestamp or any other value itself (standard.md chapter 28.3: fixed seeds and no clock in tooling paths, so any time value inside the dicts is caller-supplied); the provenance field records which agent produced the candidate (design.md section 81.3) and no acceptance function ever reads it, mirroring the Lean separation of SiCandidateArtifact into provenance and gates.
# CEP:STATUS: complete
# CEP:FAILURE: to_json raises TypeError if the environment or measurements dicts hold non-JSON-serializable values, an explicit failure rather than a silently partial record.
# CEP:ASSUMES: environment and measurements are plain JSON-serializable dicts; the gate inputs and decision are none exactly for cycles recorded before or without evaluation.
# CEP:COST: data only; the serialization cost is to_json's.
# CEP:EVIDENCE: tests/test_si_acceptance.py.
# CEP:SECURITY: no untrusted input.
@dataclasses.dataclass
class SiCycleRecord:
    """One improvement cycle: hypothesis, candidate, gates, decision, environment."""

    cycle_id: str
    hypothesis: str
    candidate_description: str
    provenance: str
    gate_inputs: SiGateInputs | None = None
    decision: SiDecision | None = None
    environment: dict = dataclasses.field(default_factory=dict)
    measurements: dict = dataclasses.field(default_factory=dict)
    promotion: str = ""

    # CEP:ID: CS-371
    # CEP:WHAT: The canonical JSON serialization of one cycle record: every field with the gate inputs and the decision expanded into plain dictionaries, serialized with sorted keys and the fixed separator pair so the text is byte-identical for equal records regardless of dict insertion order.
    # CEP:WHY: design.md sections 84.1 and 84.4 require the complete improvement history preserved and reproducible, and standard.md chapter 28.3 requires sorted output where order is not semantic; sorting the keys makes the serialization independent of dict insertion order (a caller building the same environment dict in a different key order produces the identical ledger bytes), which is what the byte-identical ledger test pins.
    # CEP:STATUS: complete
    # CEP:FAILURE: raises TypeError on non-serializable environment or measurement values, an explicit failure rather than a partial record.
    # CEP:ASSUMES: the environment and measurements dicts are plain JSON data.
    # CEP:COST: linear in the record size.
    # CEP:EVIDENCE: tests/test_si_acceptance.py::test_cycle_record_serialization_is_canonical.
    # CEP:SECURITY: no untrusted input; no clock and no random source is consulted.
    def to_json(self) -> str:
        """The canonical JSON text of this cycle record (sorted keys)."""
        payload = {
            "cycle_id": self.cycle_id,
            "hypothesis": self.hypothesis,
            "candidate_description": self.candidate_description,
            "provenance": self.provenance,
            "gate_inputs": _gate_inputs_payload(self.gate_inputs),
            "decision": _decision_payload(self.decision),
            "environment": dict(self.environment),
            "measurements": dict(self.measurements),
            "promotion": self.promotion,
        }
        return json.dumps(payload, sort_keys=True, separators=K_JSON_SEPARATORS)

    # CEP:ID: CS-372
    # CEP:WHAT: The cycle record rebuilt from its canonical JSON text: the static inverse of to_json, reconstructing the gate inputs, the decision with its per-check results, and the environment and measurements dicts verbatim.
    # CEP:WHY: design.md section 84.1 requires the improvement ledger to preserve the complete history as live records, not as opaque text: reloading must answer SiCycleRecord objects that compare equal to the originals so recorded outcomes can replace synthetic training rows (section 82.3); the static form keeps the reconstruction callable on any stored text without an instance.
    # CEP:STATUS: complete
    # CEP:FAILURE: malformed text raises the json error (a ValueError subclass); a payload that is not a JSON object raises ValueError; a missing field key raises KeyError with the field's name.
    # CEP:ASSUMES: the text was produced by to_json.
    # CEP:COST: linear in the record size.
    # CEP:EVIDENCE: tests/test_si_acceptance.py::test_cycle_record_serialization_is_canonical and the ledger round-trip test of the same file.
    # CEP:SECURITY: no untrusted input; json.loads only (no eval, no exec, standard.md chapter 28.5).
    @staticmethod
    def from_json(text: str) -> "SiCycleRecord":
        """The cycle record reconstructed from canonical JSON text."""
        payload = json.loads(text)
        if not isinstance(payload, dict):
            raise ValueError(
                "a cycle record payload must be a JSON object; got "
                + type(payload).__name__
            )
        gate_inputs = payload["gate_inputs"]
        decision = payload["decision"]
        return SiCycleRecord(
            cycle_id=payload["cycle_id"],
            hypothesis=payload["hypothesis"],
            candidate_description=payload["candidate_description"],
            provenance=payload["provenance"],
            gate_inputs=(
                None if gate_inputs is None else _gate_inputs_from_payload(gate_inputs)
            ),
            decision=(
                None if decision is None else _decision_from_payload(decision)
            ),
            environment=dict(payload["environment"]),
            measurements=dict(payload["measurements"]),
            promotion=payload["promotion"],
        )


# CEP:WHAT: The improvement ledger of design.md sections 8.3 and 84.1: the append-only complete cycle history over one JSON array file, with deterministic canonical rewrites.
# CEP:WHY: design.md section 84.1 assigns this module the ledger that preserves the complete improvement history and section 84.4 requires every cycle's full record appended; the ledger is the authoritative record of accepted and rejected cycles alike, so it is a class with its own contract, not a helper of the cycle record.
# CEP:STATUS: complete
# CEP:FAILURE: a malformed existing file fails loudly in load; a crash during append cannot corrupt the stored history because the rewrite goes through a temporary sibling file replaced atomically.
# CEP:ASSUMES: single-writer use (the authoritative cycle runner of section 84.4); the parent directory is created when missing.
# CEP:COST: one full read plus one full-file rewrite, linear in the stored cycle count.
# CEP:EVIDENCE: tests/test_si_acceptance.py::test_ledger_round_trip_and_byte_identical_determinism.
# CEP:SECURITY: no untrusted input; writes only the caller-provided path and its temporary sibling.
class SiImprovementLedger:
    """The improvement ledger: complete cycle history, deterministic rewrites."""

    # CEP:WHAT: Creates a ledger bound to one JSON array path.
    # CEP:WHY: design.md section 84.1 makes the ledger the persistent complete history of improvement cycles; the path is the persistence boundary, and the ledger deliberately holds no other state so two instances over the same appends write byte-identical files.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; the path is only touched on load and append.
    # CEP:ASSUMES: the caller controls the directory of the path (the authoritative side or the test suite).
    # CEP:COST: constant.
    # CEP:EVIDENCE: tests/test_si_acceptance.py::test_ledger_round_trip_and_byte_identical_determinism.
    # CEP:SECURITY: no untrusted input; writes only the caller-provided path.
    def __init__(self, path):
        self._path = pathlib.Path(path)

    # CEP:ID: CS-373
    # CEP:WHAT: Every stored cycle record, reloaded from the ledger file; a missing file answers the empty list.
    # CEP:WHY: design.md section 84.1 requires the ledger that preserves the complete history, so queries answer from the persisted file rather than an in-process copy (the file is the single source of truth), and a not-yet-created ledger is legitimately empty rather than erroneous; each entry is re-serialized to the canonical text and rebuilt through SiCycleRecord.from_json so a reloaded cycle is exactly the recorded cycle.
    # CEP:STATUS: complete
    # CEP:FAILURE: a present file that is not valid JSON raises the json error (a ValueError subclass); a present file whose top level is not a JSON list raises ValueError; only a missing file yields the empty list, so a corrupted ledger fails loudly instead of silently reading as empty.
    # CEP:ASSUMES: the file, when present, holds the JSON array this module's append wrote.
    # CEP:COST: linear in the stored cycle count plus the record sizes.
    # CEP:EVIDENCE: tests/test_si_acceptance.py::test_ledger_round_trip_and_byte_identical_determinism.
    # CEP:SECURITY: no untrusted input; reads only the caller-provided path.
    def load(self):
        """Every stored cycle record; the empty list when the file is missing."""
        if not self._path.exists():
            return []
        entries = json.loads(self._path.read_text(encoding="utf-8"))
        if not isinstance(entries, list):
            raise ValueError(
                f"the ledger file {self._path} does not hold a JSON list of cycle records"
            )
        cycles = []
        for entry in entries:
            canonical = json.dumps(entry, sort_keys=True, separators=K_JSON_SEPARATORS)
            cycles.append(SiCycleRecord.from_json(canonical))
        return cycles

    # CEP:ID: CS-374
    # CEP:WHAT: Appends one cycle record to the ledger: the stored cycles are read from the file, the record joins them in insertion order, and the whole JSON array is rewritten with each record serialized by to_json.
    # CEP:WHY: design.md section 84.4 requires every cycle's full record appended to the ledger, including the cycles of rejected candidates and of stage failures (a stage failure returns the cycle to recording, so its record is appended without gate inputs or a decision); the full-file rewrite from the file's own contents preserves the complete history under single-writer use and keeps the file format one deterministic function of the record sequence, which is what the byte-identical determinism test pins: two ledger instances appending the same records write the same bytes, because no clock, no random source, and no instance state enters the text (standard.md chapter 28.3).
    # CEP:STATUS: complete
    # CEP:FAILURE: a malformed existing file fails loudly in load before anything is written, so append never silently discards history; the write propagates OSError when the directory cannot be created or the file cannot be written.
    # CEP:ASSUMES: single-writer use (the authoritative cycle runner of section 84.4); the parent directory is created when missing.
    # CEP:COST: one full read plus one full-file rewrite, linear in the stored cycle count.
    # CEP:EVIDENCE: tests/test_si_acceptance.py::test_ledger_round_trip_and_byte_identical_determinism.
    # CEP:SECURITY: no untrusted input; writes only the caller-provided path.
    def append(self, record):
        """Appends one cycle record and rewrites the whole ledger file atomically."""
        cycles = self.load()
        cycles.append(record)
        texts = [cycle.to_json() for cycle in cycles]
        self._path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self._path.with_suffix(self._path.suffix + ".tmp")
        temporary.write_text(
            K_LEDGER_OPEN + K_LEDGER_SEPARATOR.join(texts) + K_LEDGER_CLOSE,
            encoding="utf-8",
        )
        os.replace(temporary, self._path)

    # CEP:WHAT: The complete cycle history through the property surface: the stored cycles in insertion order.
    # CEP:WHY: design.md section 82.3 grows the hypothesis model's training corpus from the recorded real outcomes of the ledger as the improvement ledger grows; the property gives the agent side a read-only view of exactly the same file-sourced records load answers, with a fresh list so the caller cannot mutate the ledger's history through it.
    # CEP:STATUS: complete
    # CEP:FAILURE: the same failures as load (a corrupted file fails loudly).
    # CEP:ASSUMES: the file, when present, holds this module's array format.
    # CEP:COST: one full load per access, linear in the stored cycle count.
    # CEP:EVIDENCE: tests/test_si_acceptance.py::test_ledger_round_trip_and_byte_identical_determinism.
    # CEP:SECURITY: no untrusted input; reads only the caller-provided path.
    @property
    def cycles(self):
        return list(self.load())
