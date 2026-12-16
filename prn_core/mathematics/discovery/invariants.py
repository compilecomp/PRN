# CEP:FILE: prn_core/mathematics/discovery/invariants.py
# CEP:WHAT: Invariant discovery on integer sequences: constant-sequence, arithmetic-progression, geometric-progression (ratio from a fixed candidate list), and polynomial-fit detection up to a fixed degree through exact Fraction finite differences, each returning an InvariantConjecture with the supporting prefix length.
# CEP:WHY: design.md section 23 requires invariant discovery and repeats that passing a finite collection of numerical tests is not a proof; every detection returns CONJECTURE status with the observed prefix recorded, never a theorem status.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: Detection returns None when the sequence fits no invariant family; a detected invariant is a conjecture over the observed prefix only.
# CEP:ASSUMES: Sequences are integer-valued and long enough for the minimum evidence prefix; all arithmetic is exact through Fraction.
# CEP:COST: Linear in the sequence length per detector.
# CEP:EVIDENCE: tests/test_discovery.py (the arithmetic, geometric, constant, quadratic, and negative detection tests).
# CEP:SECURITY: no untrusted input; no subprocess.

"""Invariant discovery on integer sequences for design.md section 23.

Finite evidence is not proof: every detector returns an InvariantConjecture
whose status is CONJECTURE and whose supporting prefix length records how
much of the sequence actually satisfies the pattern. The whole observed
prefix must satisfy the pattern; no detector extrapolates beyond it, and no
detection is ever recorded as a theorem.
"""

import dataclasses
import enum

from fractions import Fraction

from prn_core.mathematics.discovery.conjectures import ConjectureStatus

# Minimum sequence length accepted as evidence for any invariant.
K_MIN_PREFIX_LENGTH: int = 3

# Fixed candidate ratios of the geometric detector.
K_GEOMETRIC_CANDIDATE_RATIOS: list = [Fraction(2), Fraction(3), Fraction(-2), Fraction(-3), Fraction(1, 2)]

# Maximum polynomial degree of the finite-difference fit.
K_MAX_POLYNOMIAL_DEGREE: int = 3

# Minimum number of same-order differences required to call them constant.
K_MIN_DIFFERENCE_COUNT: int = 2


class InvariantKind(enum.Enum):
    """The invariant families detected by this module."""

    CONSTANT = "constant"
    ARITHMETIC = "arithmetic"
    GEOMETRIC = "geometric"
    POLYNOMIAL = "polynomial"


@dataclasses.dataclass
class InvariantConjecture:
    """One detected invariant: a conjecture over the observed prefix."""

    kind: InvariantKind
    statement_text: str
    status: ConjectureStatus
    supporting_prefix_length: int
    parameters: list


# CEP:WHAT: Detects a constant sequence.
# CEP:WHY: design.md section 23 invariant discovery; the constant family is the simplest invariant and must not shadow the other detectors.
# CEP:STATUS: complete
# CEP:FAILURE: None for sequences shorter than the minimum prefix or with any varying term.
# CEP:ASSUMES: The sequence is integer-valued.
# CEP:COST: Linear in the sequence length.
# CEP:EVIDENCE: tests/test_discovery.py::test_invariant_detection_constant.
# CEP:SECURITY: no untrusted input.
def detect_constant_sequence(sequence):
    terms = [Fraction(term) for term in sequence]
    if len(terms) < K_MIN_PREFIX_LENGTH or any(term != terms[0] for term in terms):
        return None
    return InvariantConjecture(kind=InvariantKind.CONSTANT, statement_text=f"u(n) = {terms[0]} for every observed index (constant sequence)", status=ConjectureStatus.CONJECTURE, supporting_prefix_length=len(terms), parameters=[terms[0]])


# CEP:ID: CS-096
# CEP:WHAT: Detects an arithmetic progression: first differences constant and non-zero over the observed prefix.
# CEP:WHY: design.md section 23 invariant discovery; the first-difference family covers arithmetic progressions with the exact common difference as a parameter.
# CEP:STATUS: complete
# CEP:FAILURE: None for sequences shorter than the minimum prefix or with varying first differences (a zero common difference is the constant family, detected earlier).
# CEP:ASSUMES: The sequence is integer-valued.
# CEP:COST: Linear in the sequence length.
# CEP:EVIDENCE: tests/test_discovery.py::test_invariant_detection_arithmetic.
# CEP:SECURITY: no untrusted input.
def detect_arithmetic_progression(sequence):
    terms = [Fraction(term) for term in sequence]
    if len(terms) < K_MIN_PREFIX_LENGTH:
        return None
    differences = [later - earlier for earlier, later in zip(terms, terms[1:])]
    common = differences[0]
    if common == 0 or any(difference != common for difference in differences):
        return None
    return InvariantConjecture(kind=InvariantKind.ARITHMETIC, statement_text=f"u(n + 1) - u(n) = {common} for every observed index (arithmetic progression)", status=ConjectureStatus.CONJECTURE, supporting_prefix_length=len(terms), parameters=[common])


# CEP:WHAT: Detects a geometric progression with a ratio from the fixed candidate list.
# CEP:WHY: design.md section 23 invariant discovery; the ratio list keeps the detector deterministic and exact through Fractions.
# CEP:STATUS: complete
# CEP:FAILURE: None for short sequences, zero terms, or ratios outside the candidate list.
# CEP:ASSUMES: The sequence is integer-valued and non-zero when geometric.
# CEP:COST: Linear in the sequence length times the candidate count.
# CEP:EVIDENCE: tests/test_discovery.py::test_invariant_detection_geometric.
# CEP:SECURITY: no untrusted input.
def detect_geometric_progression(sequence):
    terms = [Fraction(term) for term in sequence]
    if len(terms) < K_MIN_PREFIX_LENGTH or any(term == 0 for term in terms):
        return None
    for ratio in K_GEOMETRIC_CANDIDATE_RATIOS:
        if all(later == earlier * ratio for earlier, later in zip(terms, terms[1:])):
            return InvariantConjecture(kind=InvariantKind.GEOMETRIC, statement_text=f"u(n + 1) = {ratio} * u(n) for every observed index (geometric progression)", status=ConjectureStatus.CONJECTURE, supporting_prefix_length=len(terms), parameters=[ratio])
    return None


# CEP:WHAT: Builds the finite-difference table of a sequence as rows of Fractions.
# CEP:WHY: The polynomial detector reads constant higher-order differences from the table; the table keeps all arithmetic exact.
# CEP:STATUS: complete
# CEP:FAILURE: None; a single-term sequence yields a one-row table.
# CEP:ASSUMES: The terms are Fractions.
# CEP:COST: Quadratic in the sequence length.
# CEP:EVIDENCE: tests/test_discovery.py::test_invariant_detection_quadratic.
# CEP:SECURITY: no untrusted input.
def difference_table(terms):
    rows = [list(terms)]
    while len(rows[len(rows) - 1]) > 1:
        current = rows[len(rows) - 1]
        next_row = [current[index + 1] - current[index] for index in range(len(current) - 1)]
        rows.append(next_row)
    return rows


# CEP:ID: CS-097
# CEP:WHAT: Detects a polynomial fit of degree at most the fixed maximum through exact finite differences.
# CEP:WHY: design.md section 23 invariant discovery; a constant non-zero d-th difference row over the observed prefix is a degree-d polynomial conjecture reported in the Newton forward form.
# CEP:STATUS: complete
# CEP:FAILURE: None for short sequences or when no difference row is constant and non-zero up to the maximum degree.
# CEP:ASSUMES: The sequence is integer-valued; degree-d detection requires at least d + 2 terms.
# CEP:COST: Linear in the sequence length times the maximum degree.
# CEP:EVIDENCE: tests/test_discovery.py::test_invariant_detection_quadratic.
# CEP:SECURITY: no untrusted input.
def detect_polynomial_fit(sequence):
    terms = [Fraction(term) for term in sequence]
    if len(terms) < K_MIN_PREFIX_LENGTH:
        return None
    rows = difference_table(terms)
    for degree in range(1, K_MAX_POLYNOMIAL_DEGREE + 1):
        differences = rows[degree]
        if len(differences) < K_MIN_DIFFERENCE_COUNT:
            continue
        if any(difference != differences[0] for difference in differences):
            continue
        if differences[0] == 0:
            continue
        coefficients = [row[0] for row in rows[: degree + 1]]
        return InvariantConjecture(kind=InvariantKind.POLYNOMIAL, statement_text=f"u(n) fits a polynomial of degree {degree} over the observed prefix (Newton forward differences {coefficients})", status=ConjectureStatus.CONJECTURE, supporting_prefix_length=len(terms), parameters=coefficients)
    return None


# The invariant detectors in detection order: cheapest families first.
K_INVARIANT_DETECTORS: tuple = (
    detect_constant_sequence,
    detect_arithmetic_progression,
    detect_geometric_progression,
    detect_polynomial_fit,
)


# CEP:WHAT: Runs every invariant detector in order and returns the first detection.
# CEP:WHY: design.md section 23 invariant discovery; the fixed order keeps the result deterministic and inspectable.
# CEP:STATUS: complete
# CEP:FAILURE: None when no detector fires.
# CEP:ASSUMES: The sequence is integer-valued.
# CEP:COST: Linear in the sequence length per detector.
# CEP:EVIDENCE: tests/test_discovery.py (all invariant tests).
# CEP:SECURITY: no untrusted input.
def detect_invariant(sequence):
    for detector in K_INVARIANT_DETECTORS:
        conjecture = detector(sequence)
        if conjecture is not None:
            return conjecture
    return None
