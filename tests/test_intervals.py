# CEP:FILE: tests/test_intervals.py
# CEP:WHAT: Interval arithmetic tests: enclosure soundness of add, sub, mul, and div over a fixed grid with endpoint and midpoint samples, the design.md 15.2 [1.99, 2.01] non-collapse regression, rigor labeling of the estimate-only mode, declared failure raises (reversed endpoints, zero-containing divisor, negative sqrt domain, non-integer exponent), pow enclosures, and intersection and hull semantics with the empty sentinel.
# CEP:WHY: design.md section 15.2 requires interval operations to enclose every possible result consistent with the input intervals, requires the membership-versus-equality distinction to be preserved, and requires non-rigorous results to be labeled estimates; these tests verify the soundness property mechanically over deterministic grids with no randomness.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any containment or labeling disagreement fails.
# CEP:ASSUMES: binary64 arithmetic; sample points are interval endpoints and float midpoints.
# CEP:COST: constant-size grids; thousands of enclosure checks.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""Interval arithmetic soundness and labeling tests (design.md section 15.2)."""

import itertools
import math

import pytest

from prn_core.mathematics.numerical.intervals import EMPTY_INTERVAL
from prn_core.mathematics.numerical.intervals import Interval
from prn_core.mathematics.numerical.intervals import IntervalDivisionError

# Fixed deterministic grid of endpoint values for the enclosure soundness property.
K_GRID: tuple = (-2.0, -0.5, 0.5, 2.0)

# The design.md 15.2 regression interval around two.
K_REGRESSION_LOW: float = 1.99
K_REGRESSION_HIGH: float = 2.01

# Small positive grid values used by the branch tests.
K_ONE: float = 1.0
K_TWO: float = 2.0
K_THREE: float = 3.0
K_FOUR: float = 4.0
K_EIGHT: float = 8.0
K_NINE: float = 9.0
K_TWENTY_SEVEN: float = 27.0

# Integer exponents of the pow enclosure test.
K_SQUARE_EXPONENT: int = 2
K_CUBE_EXPONENT: int = 3

# A fractional exponent rejected by the integer-exponent precondition of pow.
K_FRACTIONAL_EXPONENT: float = 2.5


# CEP:WHAT: Verifies the enclosures of the sum, difference, and product of two intervals against direct float operations on sample points drawn from both intervals.
# CEP:WHY: The design.md 15.2 soundness property: whenever x is in the left interval and y is in the right interval, the direct float evaluations x + y, x - y, and x * y must lie inside the corresponding enclosures.
# CEP:STATUS: complete
# CEP:FAILURE: any containment failure fails.
# CEP:ASSUMES: samples are the endpoints and midpoints of the two intervals.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_intervals.py::test_enclosure_soundness_add_sub_mul_div.
# CEP:SECURITY: no untrusted input.
def _assert_sum_difference_product_enclosures(left, right, x, y):
    sum_enclosure = left.add(right)
    difference_enclosure = left.sub(right)
    product_enclosure = left.mul(right)
    assert sum_enclosure.lo <= x + y <= sum_enclosure.hi
    assert difference_enclosure.lo <= x - y <= difference_enclosure.hi
    assert product_enclosure.lo <= x * y <= product_enclosure.hi


# CEP:WHAT: Verifies the quotient enclosure against the direct float division, and the loud IntervalDivisionError when the divisor interval contains zero.
# CEP:WHY: The design.md 15.2 soundness property for division with the NeZero divisor precondition enforced as a declared failure instead of a silent assumption.
# CEP:STATUS: complete
# CEP:FAILURE: absence of the declared raise fails.
# CEP:ASSUMES: samples never hit a zero divisor outside the guarded branch.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_intervals.py::test_enclosure_soundness_add_sub_mul_div and test_division_by_zero_containing_interval_raises.
# CEP:SECURITY: no untrusted input.
def _assert_quotient_enclosure(left, right, x, y):
    if right.contains(0.0):
        with pytest.raises(IntervalDivisionError):
            left.div(right)
        return
    quotient_enclosure = left.div(right)
    assert quotient_enclosure.lo <= x / y <= quotient_enclosure.hi


# CEP:ID: CS-076
# CEP:WHAT: Enclosure soundness property over the fixed grid: for every pair of grid-built intervals and every endpoint or midpoint sample pair, the direct float operations x + y, x - y, x * y, and x / y (with zero-containing divisors raising instead) lie inside the interval-arithmetical enclosures.
# CEP:WHY: design.md section 15.2 requires interval operations to enclose every possible result consistent with the input intervals; this is the mechanical verification over deterministic itertools.product grids with no randomness, as the design.md section 50 testing requirements demand.
# CEP:STATUS: complete
# CEP:FAILURE: any containment or missing-raise disagreement fails.
# CEP:ASSUMES: binary64 arithmetic with nextafter-directed enclosures.
# CEP:COST: thousands of constant-time checks.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_enclosure_soundness_add_sub_mul_div():
    intervals = []
    for low, high in itertools.product(K_GRID, K_GRID):
        if low <= high:
            intervals.append(Interval(low, high))
    for left in intervals:
        for right in intervals:
            for x in (left.lo, left.hi, left.midpoint()):
                for y in (right.lo, right.hi, right.midpoint()):
                    _assert_sum_difference_product_enclosures(left, right, x, y)
                    _assert_quotient_enclosure(left, right, x, y)


# CEP:WHAT: The design.md 15.2 regression: x in [1.99, 2.01] has membership of two but does not collapse to the singleton, so the equality claim is refused while the degenerate interval supports it.
# CEP:WHY: design.md section 15.2 states that x in [1.99, 2.01] does not mean x equals two; the numerical subsystem must preserve that distinction, which contains_only implements as the singleton-equality gate.
# CEP:STATUS: complete
# CEP:FAILURE: any collapse of membership to equality fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_regression_interval_does_not_collapse_to_singleton():
    interval = Interval(K_REGRESSION_LOW, K_REGRESSION_HIGH)
    assert interval.contains(K_TWO) is True
    assert interval.contains_only(K_TWO) is False
    assert interval.is_degenerate() is False
    singleton = Interval(K_TWO, K_TWO)
    assert singleton.contains_only(K_TWO) is True
    assert singleton.is_degenerate() is True


# CEP:WHAT: Rigor labeling: directed-rounding operations are rigorous enclosures, the estimate-only mode is labeled non-rigorous, and non-rigorous operands propagate the estimate label.
# CEP:WHY: design.md section 15.2 requires results without rigorous bounds to be labeled estimates rather than certificates; the flag on every operation result is that label.
# CEP:STATUS: complete
# CEP:FAILURE: any labeling disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_rigor_labels_estimate_mode():
    left = Interval(K_ONE, K_TWO)
    right = Interval(K_THREE, K_FOUR)
    assert left.add(right).rigorous is True
    assert left.add(right, rigorous=False).rigorous is False
    estimate = Interval(K_ONE, K_TWO, rigorous=False)
    assert estimate.add(right).rigorous is False


# CEP:WHAT: Constructing an interval with reversed endpoints raises ValueError on the invariant check.
# CEP:WHY: The lo <= hi invariant of design.md 15.2 intervals is enforced loudly at construction; NaN endpoints also fail the ordered comparison and are rejected by the same check.
# CEP:STATUS: complete
# CEP:FAILURE: absence of the raise fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_reversed_endpoints_raise_on_construction():
    with pytest.raises(ValueError):
        Interval(K_TWO, K_ONE)
    with pytest.raises(ValueError):
        Interval(float("nan"), K_ONE)


# CEP:WHAT: Division by an interval containing zero raises the declared IntervalDivisionError, which is also a ZeroDivisionError.
# CEP:WHY: The NeZero divisor precondition of design.md 15.2 must surface as a declared failure rather than an infinite or silently wrong quotient.
# CEP:STATUS: complete
# CEP:FAILURE: absence of the raise fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_division_by_zero_containing_interval_raises():
    with pytest.raises(IntervalDivisionError):
        Interval(K_ONE, K_TWO).div(Interval(-K_ONE, K_ONE))
    with pytest.raises(ZeroDivisionError):
        Interval(K_ONE, K_TWO).div(Interval(0.0, K_TWO))


# CEP:WHAT: The sqrt domain precondition raises on a negative low endpoint, and the rigorous sqrt enclosure covers the direct float sqrt of interior samples.
# CEP:WHY: design.md 15.2 enclosure semantics for the monotone square root with the math domain precondition enforced loudly.
# CEP:STATUS: complete
# CEP:FAILURE: absence of the raise or a containment failure fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_sqrt_domain_and_enclosure():
    with pytest.raises(ValueError):
        Interval(-K_FOUR, K_ONE).sqrt()
    enclosure = Interval(K_ONE, K_FOUR).sqrt()
    assert enclosure.rigorous is True
    assert enclosure.lo <= math.sqrt(K_TWO) <= enclosure.hi


# CEP:WHAT: Integer pow enclosures: the even square of a straddling interval contains zero and reaches the endpoint square, and the odd cube covers the negative endpoint cube.
# CEP:WHY: design.md 15.2 enclosure semantics for integer powers, where even powers on straddling intervals attain zero and the endpoint candidates bound the range.
# CEP:STATUS: complete
# CEP:FAILURE: any containment disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_pow_enclosures():
    span = Interval(-K_TWO, K_THREE)
    square = span.pow(K_SQUARE_EXPONENT)
    assert square.contains(0.0) is True
    assert square.hi >= K_NINE
    cube = span.pow(K_CUBE_EXPONENT)
    assert cube.contains(-K_EIGHT) is True
    assert cube.hi >= K_TWENTY_SEVEN


# CEP:WHAT: The integer-exponent precondition of pow is enforced loudly: a fractional exponent raises the declared TypeError instead of failing later at the parity test or silently computing a non-rigorous range.
# CEP:WHY: CEP&CC Law 3 forbids comment-only invariants, so the CEP:ASSUMES integer exponent of Interval.pow must be backed by an explicit runtime check; the declared failure mode is asserted exactly.
# CEP:STATUS: complete
# CEP:FAILURE: absence of the raise fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: adversarial input.
def test_pow_rejects_non_integer_exponent():
    span = Interval(K_ONE, K_TWO)
    with pytest.raises(TypeError):
        span.pow(K_FRACTIONAL_EXPONENT)
    with pytest.raises(TypeError):
        span.pow(int(K_SQUARE_EXPONENT) + K_FRACTIONAL_EXPONENT)


# CEP:WHAT: The abs enclosure branch analysis: nonnegative intervals map to themselves in magnitude, nonpositive intervals map to the negated range, and straddling intervals contain zero with the larger magnitude as the high endpoint.
# CEP:WHY: design.md 15.2 enclosure semantics for the absolute value case analysis; the directed rounding keeps each branch sound.
# CEP:STATUS: complete
# CEP:FAILURE: any disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_abs_enclosure_branches():
    nonnegative = Interval(K_ONE, K_THREE).abs()
    assert nonnegative.lo <= K_ONE and nonnegative.hi >= K_THREE
    nonpositive = Interval(-K_THREE, -K_ONE).abs()
    assert nonpositive.lo <= K_ONE and nonpositive.hi >= K_THREE
    straddling = Interval(-K_TWO, K_ONE).abs()
    assert straddling.contains(0.0) is True
    assert straddling.hi >= K_TWO


# CEP:WHAT: Intersection returns the overlapping range and the EMPTY_INTERVAL sentinel for disjoint operands; hull returns the covering interval.
# CEP:WHY: design.md 15.2 range combination semantics; the empty intersection is an explicit sentinel so an empty meet is never mistaken for a numeric interval (the design.md 39 no-plausible-value rule).
# CEP:STATUS: complete
# CEP:FAILURE: any disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_intersection_and_hull():
    left = Interval(K_ONE, K_THREE)
    right = Interval(K_TWO, K_FOUR)
    crossed = left.intersection(right)
    assert crossed.lo == K_TWO and crossed.hi == K_THREE
    disjoint = Interval(K_ONE, K_TWO).intersection(Interval(K_THREE, K_FOUR))
    assert disjoint is EMPTY_INTERVAL
    joined = Interval(K_ONE, K_TWO).hull(Interval(K_THREE, K_FOUR))
    assert joined.lo == K_ONE and joined.hi == K_FOUR
