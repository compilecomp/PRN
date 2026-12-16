# CEP:FILE: tests/test_discovery.py
# CEP:WHAT: Tests of the discovery subsystem: identity candidate generation with evidence and refutation witnesses, bounded counterexample search with its deterministic generator, and invariant detection on fixed integer sequences.
# CEP:WHY: design.md section 23 requires the three discovery stages, that surviving candidates stay conjectures, that failing candidates record their counterexample, and that the absence of a counterexample never claims truth.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: Any status, witness, budget, or invariant disagreement fails.
# CEP:ASSUMES: All arithmetic is exact through Fraction; the enumeration defaults are the module constants.
# CEP:COST: One candidate enumeration plus constant-size searches.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no subprocess; no untrusted input.

"""Discovery subsystem tests."""

from fractions import Fraction

from prn_core.mathematics.discovery.conjectures import K_SAMPLE_POINTS
from prn_core.mathematics.discovery.conjectures import ConjectureStatus
from prn_core.mathematics.discovery.conjectures import generate_polynomial_identity_candidates
from prn_core.mathematics.discovery.counterexamples import Counterexample
from prn_core.mathematics.discovery.counterexamples import LinearCongruentialGenerator
from prn_core.mathematics.discovery.counterexamples import NoCounterexampleFound
from prn_core.mathematics.discovery.counterexamples import SearchMode
from prn_core.mathematics.discovery.counterexamples import bounded_counterexample_search
from prn_core.mathematics.discovery.invariants import InvariantKind
from prn_core.mathematics.discovery.invariants import detect_invariant

# The full set of discovery record statuses: no theorem status exists.
K_EXPECTED_CONJECTURE_STATUS_VALUES: set = {"conjecture", "refuted", "unresolved"}

# A status the discovery vocabulary must never admit.
K_FORBIDDEN_STATUS_TEXT: str = "theorem"

# An empty search domain.
K_EMPTY_DOMAIN: list = []

# Description of the claim searched over the empty domain.
K_EMPTY_DOMAIN_CLAIM: str = "empty domain claim"

# The false linear-versus-square candidate of the enumeration.
K_LINEAR_VERSUS_SQUARE_STATEMENT: str = (
    "1 * linear(n) + 0 * linear(n) = 1 * square(n)"
)

# The first sample point where the false candidate fails.
K_LINEAR_VERSUS_SQUARE_WITNESS: int = 2

# The evidence collected before the false candidate fails.
K_LINEAR_VERSUS_SQUARE_EVIDENCE: list = [0, 1]

# The left family name of the odd-sum identity.
K_ODD_SUM_LEFT_FAMILY: str = "odd_cumulative"

# The right family name of the odd-sum identity.
K_SQUARE_FAMILY: str = "square"

# Text expected in the unresolved provenance stage.
K_UNRESOLVED_MARKER: str = "unresolved"

# Domain of the false identity search.
K_FALSE_CLAIM_DOMAIN: list = [Fraction(value) for value in (-3, -2, -1, 0, 1, 2, 3)]

# Domain without 1: every point of the guarded rewrite identity is defined.
K_DOMAIN_WITHOUT_ONE: list = [Fraction(value) for value in (-2, -1, 0, 2, 3, 4)]

# Description of the false identity under search.
K_FALSE_CLAIM_TEXT: str = "x + 0 = x + 1"

# Description of the guarded rewrite identity under search.
K_GUARDED_CLAIM_TEXT: str = "(x * x - 1) / (x - 1) = x + 1 with x ≠ 1"

# Seed of the deterministic generator in the determinism tests.
K_LCG_SEED: int = 424242

# A second, different seed.
K_LCG_OTHER_SEED: int = 999

# Number of raw draws compared in the generator determinism test.
K_LCG_SEQUENCE_LENGTH: int = 8

# Arithmetic progression test sequence.
K_ARITHMETIC_SEQUENCE: list = [2, 4, 6, 8]

# Geometric progression test sequence.
K_GEOMETRIC_SEQUENCE: list = [3, 9, 27]

# Quadratic test sequence.
K_QUADRATIC_SEQUENCE: list = [1, 4, 9, 16]

# Irregular sequence fitting no invariant family.
K_IRREGULAR_SEQUENCE: list = [1, 2, 4, 8, 17]

# Constant test sequence.
K_CONSTANT_SEQUENCE: list = [5, 5, 5]

# Expected Newton forward differences of the quadratic sequence.
K_NEWTON_COEFFICIENTS: list = [Fraction(1), Fraction(3), Fraction(2)]

# Expected degree text of the quadratic fit.
K_QUADRATIC_DEGREE_TEXT: str = "degree 2"

# Expected arithmetic common difference.
K_ARITHMETIC_DIFFERENCE: Fraction = Fraction(2)

# Expected geometric ratio.
K_GEOMETRIC_RATIO: Fraction = Fraction(3)

# Expected constant value.
K_CONSTANT_VALUE: Fraction = Fraction(5)

# Text expected in the no-counterexample note.
K_NOT_PROOF_MARKER: str = "never a claim"


# CEP:WHAT: The false identity claim used by the counterexample searches.
# CEP:WHY: The claim fails at every rational point, so any search mode must find a witness.
# CEP:STATUS: complete
# CEP:FAILURE: none; a boolean claim.
# CEP:ASSUMES: exact Fraction arithmetic.
# CEP:COST: constant.
# CEP:EVIDENCE: the refutation tests below.
# CEP:SECURITY: no untrusted input.
def false_identity_claim(value):
    return value + 0 == value + 1


# CEP:WHAT: The guarded rewrite identity claim of design.md section 60.
# CEP:WHY: On the domain without 1 the identity holds exactly, so a bounded search must record the consumed budget and never claim truth.
# CEP:STATUS: complete
# CEP:FAILURE: none; a boolean claim.
# CEP:ASSUMES: the value never equals 1 on the searched domain.
# CEP:COST: constant.
# CEP:EVIDENCE: the no-counterexample test below.
# CEP:SECURITY: no untrusted input.
def guarded_rewrite_claim(value):
    return (value * value - 1) / (value - 1) == value + 1


# CEP:WHAT: The sum-of-first-n-odd-numbers identity survives the whole sample grid as a CONJECTURE with full evidence.
# CEP:WHY: design.md section 23: surviving candidates are conjectures with their evidence; a conjecture is never a theorem.
# CEP:STATUS: complete
# CEP:FAILURE: A THEOREM-like status, partial evidence, or a missing provenance trail fails the test.
# CEP:ASSUMES: the enumeration defaults.
# CEP:COST: one full candidate enumeration.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_odd_sum_identity_survives_as_conjecture():
    candidates = generate_polynomial_identity_candidates()
    odd_sum = [c for c in candidates if c.status is ConjectureStatus.CONJECTURE and K_ODD_SUM_LEFT_FAMILY in c.statement_text and K_SQUARE_FAMILY in c.statement_text]
    assert odd_sum
    first = odd_sum[0]
    assert first.evidence == K_SAMPLE_POINTS
    assert first.counterexample is None
    assert first.provenance
    assert any(K_UNRESOLVED_MARKER in entry for entry in first.provenance)


# CEP:WHAT: A deliberately false candidate family is REFUTED with its first failing point recorded as the witness.
# CEP:WHY: design.md section 23: stage two records the counterexample of a failing candidate.
# CEP:STATUS: complete
# CEP:FAILURE: A missing refuted record or a wrong witness fails the test.
# CEP:ASSUMES: the enumeration defaults.
# CEP:COST: one full candidate enumeration.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_false_candidate_is_refuted_with_witness():
    candidates = generate_polynomial_identity_candidates()
    refuted = [c for c in candidates if c.statement_text == K_LINEAR_VERSUS_SQUARE_STATEMENT]
    assert refuted
    assert refuted[0].status is ConjectureStatus.REFUTED
    assert refuted[0].counterexample == K_LINEAR_VERSUS_SQUARE_WITNESS
    assert refuted[0].evidence == K_LINEAR_VERSUS_SQUARE_EVIDENCE


# CEP:WHAT: The exhaustive counterexample search finds a witness of the false identity.
# CEP:WHY: design.md section 23 stage two: a refuting witness is the decisive evidence for a false claim.
# CEP:STATUS: complete
# CEP:FAILURE: A NoCounterexampleFound result fails the test.
# CEP:ASSUMES: the claim fails somewhere on the domain.
# CEP:COST: linear in the domain.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_counterexample_search_refutes_false_identity():
    result = bounded_counterexample_search(false_identity_claim, K_FALSE_CLAIM_DOMAIN, K_FALSE_CLAIM_TEXT)
    assert isinstance(result, Counterexample)
    assert result.witness in K_FALSE_CLAIM_DOMAIN
    assert false_identity_claim(result.witness) is False
    assert result.points_tested > 0


# CEP:WHAT: The bounded search over the domain without 1 finds no counterexample for the guarded rewrite identity and records the consumed budget.
# CEP:WHY: design.md section 23: the absence of a counterexample is recorded evidence with an explicit never-a-claim-of-truth note.
# CEP:STATUS: complete
# CEP:FAILURE: A Counterexample result or a wrong points_tested count fails the test.
# CEP:ASSUMES: the identity holds on the whole searched domain.
# CEP:COST: linear in the domain.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_no_counterexample_for_guarded_rewrite_identity():
    result = bounded_counterexample_search(guarded_rewrite_claim, K_DOMAIN_WITHOUT_ONE, K_GUARDED_CLAIM_TEXT)
    assert isinstance(result, NoCounterexampleFound)
    assert result.points_tested == len(K_DOMAIN_WITHOUT_ONE)
    assert K_NOT_PROOF_MARKER in result.note


# CEP:WHAT: The linear congruential generator is deterministic by seed.
# CEP:WHY: design.md reproducibility: no hidden global random state may enter a search.
# CEP:STATUS: complete
# CEP:FAILURE: Identical seeds producing different draws, or different seeds producing identical draws, fail the test.
# CEP:ASSUMES: the modulus and multiplier constants.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_generator_is_deterministic_by_seed():
    first = LinearCongruentialGenerator(K_LCG_SEED)
    second = LinearCongruentialGenerator(K_LCG_SEED)
    other = LinearCongruentialGenerator(K_LCG_OTHER_SEED)
    first_draws = [first.next_integer() for _ in range(K_LCG_SEQUENCE_LENGTH)]
    second_draws = [second.next_integer() for _ in range(K_LCG_SEQUENCE_LENGTH)]
    other_draws = [other.next_integer() for _ in range(K_LCG_SEQUENCE_LENGTH)]
    assert first_draws == second_draws
    assert first_draws != other_draws


# CEP:WHAT: The sampled counterexample search is deterministic for a fixed seed.
# CEP:WHY: design.md reproducibility: the same seed, domain, and claim must yield the same witness and budget accounting.
# CEP:STATUS: complete
# CEP:FAILURE: Different witnesses or budgets across identical runs fail the test.
# CEP:ASSUMES: the claim fails somewhere on the domain.
# CEP:COST: linear in the budget.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_sampled_search_is_deterministic():
    first = bounded_counterexample_search(false_identity_claim, K_FALSE_CLAIM_DOMAIN, K_FALSE_CLAIM_TEXT, mode=SearchMode.SAMPLED, seed=K_LCG_SEED)
    second = bounded_counterexample_search(false_identity_claim, K_FALSE_CLAIM_DOMAIN, K_FALSE_CLAIM_TEXT, mode=SearchMode.SAMPLED, seed=K_LCG_SEED)
    assert isinstance(first, Counterexample)
    assert first.witness == second.witness
    assert first.points_tested == second.points_tested


# CEP:WHAT: The exhaustive search over an empty domain returns NoCounterexampleFound with zero tested points and the not-a-proof note.
# CEP:WHY: design.md section 23: an exhausted search records its consumed budget and never claims truth, including the degenerate zero-point case.
# CEP:STATUS: complete
# CEP:FAILURE: A Counterexample result, a nonzero point count, or a missing note fails the test.
# CEP:ASSUMES: the domain is empty, so the claim is never called.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_exhaustive_search_on_empty_domain_records_zero_budget():
    result = bounded_counterexample_search(false_identity_claim, K_EMPTY_DOMAIN, K_EMPTY_DOMAIN_CLAIM)
    assert isinstance(result, NoCounterexampleFound)
    assert result.points_tested == 0
    assert K_NOT_PROOF_MARKER in result.note


# CEP:WHAT: The sampled search on an empty domain returns NoCounterexampleFound with zero tested points instead of failing on the empty domain.
# CEP:WHY: The sampled mode draws by index into the domain, so the empty domain must be guarded before any draw; the record still carries the budget note.
# CEP:STATUS: complete
# CEP:FAILURE: Any exception, a Counterexample result, or a nonzero point count fails the test.
# CEP:ASSUMES: the domain is empty, so no draw happens.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_sampled_search_on_empty_domain_records_zero_budget():
    result = bounded_counterexample_search(false_identity_claim, K_EMPTY_DOMAIN, K_EMPTY_DOMAIN_CLAIM, mode=SearchMode.SAMPLED, seed=K_LCG_SEED)
    assert isinstance(result, NoCounterexampleFound)
    assert result.points_tested == 0
    assert K_NOT_PROOF_MARKER in result.note


# CEP:WHAT: The discovery status vocabulary admits exactly conjecture, refuted, and unresolved; no theorem status exists.
# CEP:WHY: design.md section 23: a conjecture is not a theorem, so no API path may even name a theorem status; pinning the enum keeps future edits honest.
# CEP:STATUS: complete
# CEP:FAILURE: A missing status value, an extra status value, or the forbidden theorem text fails the test.
# CEP:ASSUMES: the vocabulary is the ConjectureStatus enum.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_conjecture_status_vocabulary_admits_no_theorem_status():
    status_values = {member.value for member in ConjectureStatus}
    assert status_values == K_EXPECTED_CONJECTURE_STATUS_VALUES
    assert K_FORBIDDEN_STATUS_TEXT not in status_values


# CEP:WHAT: A constant sequence is detected as a CONSTANT invariant conjecture.
# CEP:WHY: design.md section 23 invariant discovery; the detection is a conjecture with its supporting prefix.
# CEP:STATUS: complete
# CEP:FAILURE: A None result or a non-CONJECTURE status fails the test.
# CEP:ASSUMES: the sequence meets the minimum prefix length.
# CEP:COST: linear in the sequence.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_invariant_detection_constant():
    conjecture = detect_invariant(K_CONSTANT_SEQUENCE)
    assert conjecture is not None
    assert conjecture.kind is InvariantKind.CONSTANT
    assert conjecture.status is ConjectureStatus.CONJECTURE
    assert conjecture.parameters == [K_CONSTANT_VALUE]
    assert conjecture.supporting_prefix_length == len(K_CONSTANT_SEQUENCE)


# CEP:WHAT: An arithmetic progression is detected as an ARITHMETIC invariant conjecture with its common difference.
# CEP:WHY: design.md section 23 invariant discovery: first differences constant over the observed prefix.
# CEP:STATUS: complete
# CEP:FAILURE: A wrong kind, status, or parameter fails the test.
# CEP:ASSUMES: the sequence meets the minimum prefix length.
# CEP:COST: linear in the sequence.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_invariant_detection_arithmetic():
    conjecture = detect_invariant(K_ARITHMETIC_SEQUENCE)
    assert conjecture is not None
    assert conjecture.kind is InvariantKind.ARITHMETIC
    assert conjecture.status is ConjectureStatus.CONJECTURE
    assert conjecture.parameters == [K_ARITHMETIC_DIFFERENCE]
    assert conjecture.supporting_prefix_length == len(K_ARITHMETIC_SEQUENCE)


# CEP:WHAT: A geometric progression is detected as a GEOMETRIC invariant conjecture with its ratio.
# CEP:WHY: design.md section 23 invariant discovery: a fixed ratio from the candidate list over the observed prefix.
# CEP:STATUS: complete
# CEP:FAILURE: A wrong kind, status, or parameter fails the test.
# CEP:ASSUMES: the ratio is one of the module's fixed candidates.
# CEP:COST: linear in the sequence.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_invariant_detection_geometric():
    conjecture = detect_invariant(K_GEOMETRIC_SEQUENCE)
    assert conjecture is not None
    assert conjecture.kind is InvariantKind.GEOMETRIC
    assert conjecture.status is ConjectureStatus.CONJECTURE
    assert conjecture.parameters == [K_GEOMETRIC_RATIO]
    assert conjecture.supporting_prefix_length == len(K_GEOMETRIC_SEQUENCE)


# CEP:WHAT: A quadratic sequence is detected as a POLYNOMIAL invariant conjecture of degree 2 with its Newton forward differences.
# CEP:WHY: design.md section 23 invariant discovery: exact finite differences over the observed prefix.
# CEP:STATUS: complete
# CEP:FAILURE: A wrong kind, degree text, or coefficient list fails the test.
# CEP:ASSUMES: second differences are constant and non-zero.
# CEP:COST: linear in the sequence.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_invariant_detection_quadratic():
    conjecture = detect_invariant(K_QUADRATIC_SEQUENCE)
    assert conjecture is not None
    assert conjecture.kind is InvariantKind.POLYNOMIAL
    assert conjecture.status is ConjectureStatus.CONJECTURE
    assert conjecture.parameters == K_NEWTON_COEFFICIENTS
    assert K_QUADRATIC_DEGREE_TEXT in conjecture.statement_text
    assert conjecture.supporting_prefix_length == len(K_QUADRATIC_SEQUENCE)


# CEP:WHAT: An irregular sequence fits no invariant family and detect_invariant returns None.
# CEP:WHY: design.md section 23: discovery must not fabricate an invariant where none fits the observed prefix.
# CEP:STATUS: complete
# CEP:FAILURE: Any detection on the irregular sequence fails the test.
# CEP:ASSUMES: the sequence fits no family up to the degree limit.
# CEP:COST: linear in the sequence.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_invariant_detection_returns_none_for_irregular():
    assert detect_invariant(K_IRREGULAR_SEQUENCE) is None
