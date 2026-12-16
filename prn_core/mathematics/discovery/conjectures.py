# CEP:FILE: prn_core/mathematics/discovery/conjectures.py
# CEP:WHAT: Stage-one and stage-two discovery over fixed integer sequence families: deterministic enumeration of linear-combination identity candidates a*f(n) + b*g(n) = c*h(n), point-by-point testing on a fixed sample grid, and Conjecture records with evidence, counterexample, and a provenance trail.
# CEP:WHY: design.md section 23 divides discovery into conjecture generation, candidate testing with counterexample search, and formal proof or explicit unresolved status, and states that passing a finite collection of numerical tests is not a proof; every record this module emits carries CONJECTURE or REFUTED, never a theorem status.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: A candidate failing any sample point is recorded as REFUTED with the failing point as its counterexample; a surviving candidate is recorded as CONJECTURE with the full evidence list; no record ever claims theorem status.
# CEP:ASSUMES: The function families are the fixed five below, the coefficient grid and sample points are the module defaults unless overridden, and integer arithmetic is exact.
# CEP:COST: Linear in grid times families cubed times sample points (about one hundred thousand exact integer evaluations for the defaults).
# CEP:EVIDENCE: tests/test_discovery.py::test_odd_sum_identity_survives_as_conjecture and the refutation tests.
# CEP:SECURITY: No subprocess; pure integer enumeration.

"""Conjecture generation and candidate testing for design.md section 23."""

import dataclasses
import enum

# The fixed sample points n every candidate must satisfy to survive.
K_SAMPLE_POINTS: list = [0, 1, 2, 3, 4, 5, 6, 7, 8]

# The coefficient grid for a, b, and c.
K_COEFFICIENT_GRID: list = [-2, -1, 0, 1, 2]

# The even integer used by the family definitions.
K_TWO: int = 2


class ConjectureStatus(enum.Enum):
    """Status of a discovery record: never a theorem."""

    CONJECTURE = "conjecture"
    REFUTED = "refuted"
    UNRESOLVED = "unresolved"


@dataclasses.dataclass
class Conjecture:
    """One discovery candidate with its evidence and provenance trail.

    evidence holds the sample points the candidate satisfied;
    counterexample holds the first point it failed; provenance lists the
    three-stage trail of design.md section 23 in order.
    """

    statement_text: str
    status: ConjectureStatus
    evidence: list
    counterexample: object = None
    provenance: list = dataclasses.field(default_factory=list)


# CEP:WHAT: Family value: the linear sequence u(n) = n.
# CEP:WHY: One of the fixed families of the discovery enumeration.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: n is a non-negative integer sample point.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_discovery.py::test_false_candidate_is_refuted_with_witness.
# CEP:SECURITY: no untrusted input.
def linear_value(n):
    return n


# CEP:WHAT: Family value: the square sequence u(n) = n * n.
# CEP:WHY: One of the fixed families; the right-hand side of the odd-sum identity.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: n is a non-negative integer sample point.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_discovery.py::test_odd_sum_identity_survives_as_conjecture.
# CEP:SECURITY: no untrusted input.
def square_value(n):
    return n * n


# CEP:WHAT: Family value: the triangular numbers u(n) = n * (n + 1) / 2.
# CEP:WHY: One of the fixed families of the discovery enumeration.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: n is a non-negative integer sample point, so the division is exact.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_discovery.py.
# CEP:SECURITY: no untrusted input.
def triangular_value(n):
    return n * (n + 1) // K_TWO


# CEP:WHAT: Family value: the odd numbers u(n) = 2 * n + 1.
# CEP:WHY: One of the fixed families; the summand of the odd-sum identity.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: n is a non-negative integer sample point.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_discovery.py::test_odd_sum_identity_survives_as_conjecture.
# CEP:SECURITY: no untrusted input.
def odd_value(n):
    return K_TWO * n + 1


# CEP:WHAT: Family value: the running sum of the first n odd numbers, computed by accumulation.
# CEP:WHY: The left-hand side of the sum-of-first-n-odd-numbers identity of design.md section 23 discovery; accumulating instead of using a closed form keeps the identity a discovered fact rather than a definitional one.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: n is a non-negative integer sample point.
# CEP:COST: linear in n.
# CEP:EVIDENCE: tests/test_discovery.py::test_odd_sum_identity_survives_as_conjecture.
# CEP:SECURITY: no untrusted input.
def odd_cumulative_value(n):
    total = 0
    for index in range(n):
        total += odd_value(index)
    return total


# The fixed families of the enumeration: name and value function pairs.
K_FUNCTION_FAMILIES: list = [
    ("linear", linear_value),
    ("square", square_value),
    ("triangular", triangular_value),
    ("odd", odd_value),
    ("odd_cumulative", odd_cumulative_value),
]

# Provenance text for the generation stage.
K_PROVENANCE_GENERATION: str = (
    "stage: generation (fixed function families and coefficient grid)"
)

# Provenance text suffix for the testing stage of a refuted candidate.
K_PROVENANCE_TESTING_REFUTED: str = "stage: testing (refuted at the recorded point)"

# Provenance text suffix for the testing stage of a surviving candidate.
K_PROVENANCE_TESTING_SURVIVED: str = "stage: testing (all sample points agree)"

# Provenance text for the unresolved stage: finite evidence is not proof.
K_PROVENANCE_UNRESOLVED: str = (
    "stage: unresolved (finite evidence is not proof; no kernel proof attempted)"
)


# CEP:WHAT: Evaluates one identity candidate at a single integer point.
# CEP:WHY: Stage-two testing of design.md section 23 is point-by-point; a single failing point refutes the candidate.
# CEP:STATUS: complete
# CEP:FAILURE: none; returns a boolean.
# CEP:ASSUMES: All value functions accept the point.
# CEP:COST: constant (family calls are constant or linear).
# CEP:EVIDENCE: tests/test_discovery.py::test_false_candidate_is_refuted_with_witness.
# CEP:SECURITY: no untrusted input.
def identity_holds_at(a_value, f_value, b_value, g_value, c_value, h_value, point):
    left_side = a_value * f_value(point) + b_value * g_value(point)
    right_side = c_value * h_value(point)
    return left_side == right_side


# CEP:WHAT: Renders the human-readable statement text of one identity candidate.
# CEP:WHY: A Conjecture record must state exactly what was generated so later stages can quote it.
# CEP:STATUS: complete
# CEP:FAILURE: none; pure string construction.
# CEP:ASSUMES: Family names are lowercase identifiers.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_discovery.py::test_odd_sum_identity_survives_as_conjecture.
# CEP:SECURITY: no untrusted input.
def candidate_statement_text(a_value, f_name, b_value, g_name, c_value, h_name):
    return (
        f"{a_value} * {f_name}(n) + {b_value} * {g_name}(n)"
        f" = {c_value} * {h_name}(n)"
    )


# CEP:ID: CS-093
# CEP:WHAT: Tests one generated candidate on every sample point and produces the Conjecture record: REFUTED with the first failing point, or CONJECTURE with the full evidence and the unresolved provenance note.
# CEP:WHY: design.md section 23 stages two and three: testing decides refutation, and surviving candidates stay conjectures with an explicit unresolved status because finite evidence is not proof.
# CEP:STATUS: complete
# CEP:FAILURE: Never a theorem status: surviving candidates are CONJECTURE, failing candidates are REFUTED with the witness.
# CEP:ASSUMES: The sample points are integers and the families accept them.
# CEP:COST: Linear in the number of sample points.
# CEP:EVIDENCE: tests/test_discovery.py (the conjecture and refutation tests).
# CEP:SECURITY: no untrusted input.
def evaluate_candidate(
    statement,
    a_value,
    f_value,
    b_value,
    g_value,
    c_value,
    h_value,
    sample_points,
):
    evidence = []
    provenance = [K_PROVENANCE_GENERATION]
    for point in sample_points:
        if identity_holds_at(
            a_value, f_value, b_value, g_value, c_value, h_value, point
        ):
            evidence.append(point)
        else:
            return Conjecture(
                statement_text=statement,
                status=ConjectureStatus.REFUTED,
                evidence=evidence,
                counterexample=point,
                provenance=provenance
                + [f"{K_PROVENANCE_TESTING_REFUTED} (n = {point})"],
            )
    return Conjecture(
        statement_text=statement,
        status=ConjectureStatus.CONJECTURE,
        evidence=evidence,
        counterexample=None,
        provenance=provenance
        + [K_PROVENANCE_TESTING_SURVIVED]
        + [K_PROVENANCE_UNRESOLVED],
    )


# CEP:ID: CS-094
# CEP:WHAT: Enumerates every identity candidate a*f(n) + b*g(n) = c*h(n) over the coefficient grid and function families, tests each on all sample points, and returns every resulting Conjecture record.
# CEP:WHY: design.md section 23: the discovery operator D maps observations and knowledge through a bounded enumeration to conjectures and evidence; the enumeration is deterministic and its budget is the grid and family sizes.
# CEP:STATUS: complete
# CEP:FAILURE: Degenerate all-zero left sides and zero right-hand coefficients are skipped as documented; every other candidate is tested.
# CEP:ASSUMES: Coefficients, points, and families come from the module defaults or the caller; integer arithmetic is exact.
# CEP:COST: Grid times families cubed times sample points exact evaluations.
# CEP:EVIDENCE: tests/test_discovery.py::test_odd_sum_identity_survives_as_conjecture and the refutation test.
# CEP:SECURITY: no untrusted input; pure integer enumeration.
def generate_polynomial_identity_candidates(
    coefficients=K_COEFFICIENT_GRID,
    sample_points=K_SAMPLE_POINTS,
    function_families=K_FUNCTION_FAMILIES,
):
    conjectures = []
    for a_value in coefficients:
        for b_value in coefficients:
            if a_value == 0 and b_value == 0:
                continue
            for c_value in coefficients:
                if c_value == 0:
                    continue
                for f_name, f_value in function_families:
                    for g_name, g_value in function_families:
                        for h_name, h_value in function_families:
                            statement = candidate_statement_text(
                                a_value, f_name, b_value, g_name, c_value, h_name
                            )
                            conjectures.append(
                                evaluate_candidate(
                                    statement,
                                    a_value,
                                    f_value,
                                    b_value,
                                    g_value,
                                    c_value,
                                    h_value,
                                    sample_points,
                                )
                            )
    return conjectures
