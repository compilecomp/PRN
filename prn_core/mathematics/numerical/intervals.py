# CEP:FILE: prn_core/mathematics/numerical/intervals.py
# CEP:WHAT: Rigorous binary64 interval arithmetic: a frozen Interval value type enforcing lo <= hi, directed-rounding enclosure operations (add, sub, neg, mul, div, abs, sqrt, integer pow), membership and singleton-equality tests, intersection with an explicit empty sentinel, and hull.
# CEP:WHY: design.md section 15.2 requires interval arithmetic for rigorous numerical bounds, requires the [1.99, 2.01] membership-versus-equality distinction to be preserved, and requires results without rigorous bounds to be labeled estimates rather than certificates; design.md section 39 additionally requires a numerical error estimate to be distinguished from a rigorous interval bound, which the rigor flag on every operation result implements.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: Interval construction raises ValueError when lo exceeds hi or an endpoint is NaN; div raises IntervalDivisionError (a ZeroDivisionError subclass) when the divisor interval contains zero; sqrt raises ValueError when the low endpoint is negative; pow raises IntervalDivisionError for a negative exponent on an interval containing zero and TypeError for a non-integer exponent (the declared exponent precondition, enforced rather than assumed).
# CEP:ASSUMES: binary64 floating-point with correctly rounded nextafter, per the CEP&CC Law 2 explicit floating-point rounding assumption; nearest-rounding arithmetic means one-ulp directed outward widening suffices for enclosure soundness.
# CEP:COST: constant work per operation; each rigorous op adds one nextafter call per endpoint over the plain float operation.
# CEP:EVIDENCE: tests/test_intervals.py.
# CEP:SECURITY: no untrusted input.

"""Rigorous float interval arithmetic for the PRN numerical engine (design.md 15.2).

Every operation returns an Interval carrying a rigor flag: operations computed
with math.nextafter-directed outward rounding are labeled rigorous enclosures
(candidates for certificates), while the estimate-only mode skips the directed
rounding and is labeled non-rigorous. Per design.md 15.2, membership of a point
in an interval such as [1.99, 2.01] never collapses to an equality claim on the
singleton {2}; contains_only refuses that claim for non-degenerate intervals.
"""

import math
from dataclasses import dataclass

# Midpoint coefficient shared by Interval.midpoint and the bisection solver.
K_HALF: float = 0.5


class EmptyInterval:
    """Sentinel returned by Interval.intersection when the operands are disjoint.

    The empty intersection is returned as this explicit sentinel rather than as
    a (flag, optional interval) pair; callers distinguish the empty case with an
    identity check against the module-level EMPTY_INTERVAL instance.
    """


# The single empty-intersection sentinel instance of the module.
EMPTY_INTERVAL: EmptyInterval = EmptyInterval()


class IntervalDivisionError(ZeroDivisionError):
    """Division by an interval that contains zero (design.md 15.2 NeZero precondition)."""


@dataclass(frozen=True)
class Interval:
    """A closed real interval [lo, hi] with a rigor label.

    The rigorous flag is the design.md 15.2 labeling contract: True marks an
    enclosure computed with directed outward rounding (usable as a certificate
    input), False marks an estimate-only value that must not be presented as a
    rigorous bound.
    """

    lo: float
    hi: float
    rigorous: bool = True

    # CEP:WHAT: Post-construction invariant check: lo must not exceed hi and both endpoints must be ordered reals.
    # CEP:WHY: design.md 15.2 intervals are closed ranges; the CEP&CC Law 3 rule forbids comment-only invariants, so the invariant is enforced at construction with a loud failure (NaN endpoints fail the ordered comparison too).
    # CEP:STATUS: complete
    # CEP:FAILURE: ValueError when lo exceeds hi or when either endpoint is NaN.
    # CEP:ASSUMES: endpoints are binary64 floats.
    # CEP:COST: two comparisons.
    # CEP:EVIDENCE: tests/test_intervals.py::test_reversed_endpoints_raise_on_construction.
    # CEP:SECURITY: no untrusted input.
    def __post_init__(self):
        if not (self.lo <= self.hi):
            raise ValueError("interval invariant lo <= hi violated by the given endpoints")

    # CEP:WHAT: Enclosure of the sum over the two operand intervals, widened one ulp outward in rigorous mode.
    # CEP:WHY: design.md 15.2 requires the operation result to enclose every possible sum of members of the operand intervals; directed nextafter rounding keeps the enclosure sound under nearest float arithmetic.
    # CEP:STATUS: complete
    # CEP:FAILURE: none beyond the constructor invariant.
    # CEP:ASSUMES: finite binary64 endpoints.
    # CEP:COST: two float additions plus two nextafter calls.
    # CEP:EVIDENCE: tests/test_intervals.py::test_enclosure_soundness_add_sub_mul_div.
    # CEP:SECURITY: no untrusted input.
    def add(self, other, rigorous=True):
        low = self.lo + other.lo
        high = self.hi + other.hi
        if rigorous:
            low = math.nextafter(low, -math.inf)
            high = math.nextafter(high, math.inf)
        return Interval(low, high, rigorous=rigorous and self.rigorous and other.rigorous)

    # CEP:WHAT: Enclosure of the difference self minus other with one-ulp directed outward rounding.
    # CEP:WHY: The difference of two range members spans [lo minus other hi, hi minus other lo]; design.md 15.2 requires the enclosure of that range.
    # CEP:STATUS: complete
    # CEP:FAILURE: none beyond the constructor invariant.
    # CEP:ASSUMES: finite binary64 endpoints.
    # CEP:COST: two float subtractions plus two nextafter calls.
    # CEP:EVIDENCE: tests/test_intervals.py::test_enclosure_soundness_add_sub_mul_div.
    # CEP:SECURITY: no untrusted input.
    def sub(self, other, rigorous=True):
        low = self.lo - other.hi
        high = self.hi - other.lo
        if rigorous:
            low = math.nextafter(low, -math.inf)
            high = math.nextafter(high, math.inf)
        return Interval(low, high, rigorous=rigorous and self.rigorous and other.rigorous)

    # CEP:WHAT: Enclosure of the negated interval with one-ulp directed outward rounding.
    # CEP:WHY: Negation maps [lo, hi] onto the negated range; design.md 15.2 enclosure semantics apply unchanged.
    # CEP:STATUS: complete
    # CEP:FAILURE: none beyond the constructor invariant.
    # CEP:ASSUMES: finite binary64 endpoints.
    # CEP:COST: two sign flips plus two nextafter calls.
    # CEP:EVIDENCE: tests/test_intervals.py::test_enclosure_soundness_add_sub_mul_div.
    # CEP:SECURITY: no untrusted input.
    def neg(self, rigorous=True):
        low = -self.hi
        high = -self.lo
        if rigorous:
            low = math.nextafter(low, -math.inf)
            high = math.nextafter(high, math.inf)
        return Interval(low, high, rigorous=rigorous and self.rigorous)

    # CEP:ID: CS-063
    # CEP:WHAT: Enclosure of the product over the two operand intervals: the four endpoint products combined by min and max, then widened one ulp outward in rigorous mode.
    # CEP:WHY: A product of interval members attains its extremes at the corners of the endpoint box, so min and max over the four endpoint products bound the true range; design.md 15.2 requires this enclosure, and the directed rounding absorbs nearest-mode evaluation error of the interior products.
    # CEP:STATUS: complete
    # CEP:FAILURE: none beyond the constructor invariant.
    # CEP:ASSUMES: finite binary64 endpoints.
    # CEP:COST: four float multiplications, two reductions, two nextafter calls.
    # CEP:EVIDENCE: tests/test_intervals.py::test_enclosure_soundness_add_sub_mul_div.
    # CEP:SECURITY: no untrusted input.
    def mul(self, other, rigorous=True):
        candidates = (
            self.lo * other.lo,
            self.lo * other.hi,
            self.hi * other.lo,
            self.hi * other.hi,
        )
        low = min(candidates)
        high = max(candidates)
        if rigorous:
            low = math.nextafter(low, -math.inf)
            high = math.nextafter(high, math.inf)
        return Interval(low, high, rigorous=rigorous and self.rigorous and other.rigorous)

    # CEP:ID: CS-064
    # CEP:WHAT: Enclosure of the quotient self over other: raises IntervalDivisionError when the divisor interval contains zero, otherwise combines the four endpoint quotients by min and max with one-ulp outward rounding.
    # CEP:WHY: On a zero-free divisor interval the quotient attains its extremes at the corners, so design.md 15.2 enclosure semantics hold; the NeZero divisor precondition of the design is enforced loudly instead of assumed silently.
    # CEP:STATUS: complete
    # CEP:FAILURE: IntervalDivisionError (ZeroDivisionError subclass) when other contains zero.
    # CEP:ASSUMES: the divisor interval excludes zero; finite binary64 endpoints.
    # CEP:COST: one containment test, four float divisions, two nextafter calls.
    # CEP:EVIDENCE: tests/test_intervals.py::test_division_by_zero_containing_interval_raises.
    # CEP:SECURITY: no untrusted input.
    def div(self, other, rigorous=True):
        if other.contains(0.0):
            raise IntervalDivisionError(
                "divisor interval contains zero; the NeZero precondition is violated"
            )
        candidates = (
            self.lo / other.lo,
            self.lo / other.hi,
            self.hi / other.lo,
            self.hi / other.hi,
        )
        low = min(candidates)
        high = max(candidates)
        if rigorous:
            low = math.nextafter(low, -math.inf)
            high = math.nextafter(high, math.inf)
        return Interval(low, high, rigorous=rigorous and self.rigorous and other.rigorous)

    # CEP:ID: CS-065
    # CEP:WHAT: Enclosure of the absolute value of the interval, branch-selected by the endpoint signs and widened one ulp outward in rigorous mode.
    # CEP:WHY: The absolute value of [lo, hi] is [lo, hi] for nonnegative endpoints, the negated range for nonpositive endpoints, and [0, max of the magnitudes] for straddling intervals, because zero is attained exactly; design.md 15.2 requires the enclosure to follow that case analysis.
    # CEP:STATUS: complete
    # CEP:FAILURE: none beyond the constructor invariant.
    # CEP:ASSUMES: finite binary64 endpoints.
    # CEP:COST: constant; two sign tests plus two nextafter calls in rigorous mode.
    # CEP:EVIDENCE: tests/test_intervals.py::test_abs_enclosure_branches.
    # CEP:SECURITY: no untrusted input.
    def abs(self, rigorous=True):
        if self.hi <= 0.0:
            low = -self.hi
            high = -self.lo
        elif self.lo >= 0.0:
            low = self.lo
            high = self.hi
        else:
            low = 0.0
            high = max(-self.lo, self.hi)
        if rigorous:
            low = math.nextafter(low, -math.inf)
            high = math.nextafter(high, math.inf)
        return Interval(low, high, rigorous=rigorous and self.rigorous)

    # CEP:WHAT: Enclosure of the square root over a nonnegative interval with one-ulp directed outward rounding.
    # CEP:WHY: The square root is monotone increasing, so the endpoint images bound the range; the math domain precondition of design.md 15.2 style operators is enforced loudly on a negative low endpoint.
    # CEP:STATUS: complete
    # CEP:FAILURE: ValueError when the low endpoint is negative.
    # CEP:ASSUMES: the low endpoint is nonnegative; finite binary64 endpoints.
    # CEP:COST: two math.sqrt calls plus two nextafter calls.
    # CEP:EVIDENCE: tests/test_intervals.py::test_sqrt_domain_and_enclosure.
    # CEP:SECURITY: no untrusted input.
    def sqrt(self, rigorous=True):
        if self.lo < 0.0:
            raise ValueError("sqrt domain precondition violated: the low endpoint is negative")
        low = math.sqrt(self.lo)
        high = math.sqrt(self.hi)
        if rigorous:
            low = math.nextafter(low, -math.inf)
            high = math.nextafter(high, math.inf)
        return Interval(low, high, rigorous=rigorous and self.rigorous)

    # CEP:ID: CS-066
    # CEP:WHAT: Enclosure of the interval raised to an integer exponent: endpoint images combined by min and max, plus the zero candidate for even exponents on zero-straddling intervals, with one-ulp outward rounding; negative exponents require a zero-free interval.
    # CEP:WHY: Integer powers attain their extremes at interval endpoints, with zero added for even powers on straddling intervals, so design.md 15.2 enclosure semantics follow from the endpoint candidate set; negative powers are divisions and inherit the NeZero precondition loudly; the CEP&CC Law 3 rule forbids a comment-only exponent precondition, so a non-integer exponent is rejected with a TypeError instead of failing later at the parity test or silently computing a non-rigorous range.
    # CEP:STATUS: complete
    # CEP:FAILURE: IntervalDivisionError when the exponent is negative and the interval contains zero; TypeError when the exponent is not an integer; the zero exponent returns the exact degenerate unit interval.
    # CEP:ASSUMES: the exponent is an integer, enforced by an explicit type check.
    # CEP:COST: one type check, two float pow evaluations, up to one extra candidate, two nextafter calls.
    # CEP:EVIDENCE: tests/test_intervals.py::test_pow_enclosures and test_pow_rejects_non_integer_exponent.
    # CEP:SECURITY: no untrusted input.
    def pow(self, exponent, rigorous=True):
        if not isinstance(exponent, int):
            raise TypeError(
                "exponent must be an integer; the interval pow enclosure is defined for integer exponents only"
            )
        if exponent == 0:
            return Interval(1.0, 1.0, rigorous=self.rigorous)
        if exponent < 0 and self.contains(0.0):
            raise IntervalDivisionError(
                "negative powers need a zero-free interval; the NeZero precondition is violated"
            )
        candidates = [self.lo ** exponent, self.hi ** exponent]
        if (exponent & 1) == 0 and self.contains(0.0):
            candidates.append(0.0)
        low = min(candidates)
        high = max(candidates)
        if rigorous:
            low = math.nextafter(low, -math.inf)
            high = math.nextafter(high, math.inf)
        return Interval(low, high, rigorous=rigorous and self.rigorous)

    # CEP:WHAT: Membership test of a float value in the closed interval.
    # CEP:WHY: design.md 15.2 membership semantics (x in [1.99, 2.01]) are the input side of the membership-versus-equality distinction that contains_only guards.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a computed boolean.
    # CEP:ASSUMES: the value is a finite float.
    # CEP:COST: two comparisons.
    # CEP:EVIDENCE: tests/test_intervals.py::test_regression_interval_does_not_collapse_to_singleton.
    # CEP:SECURITY: no untrusted input.
    def contains(self, value):
        return self.lo <= value <= self.hi

    # CEP:WHAT: Singleton-equality test: True only when both endpoints equal the value, so a non-degenerate interval never collapses membership to equality.
    # CEP:WHY: design.md 15.2 states that x in [1.99, 2.01] does not mean x equals two; the numerical subsystem must preserve that distinction, which this gate implements as the design.md 15.2 regression anchor.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a computed boolean.
    # CEP:ASSUMES: the value is a finite float.
    # CEP:COST: two comparisons.
    # CEP:EVIDENCE: tests/test_intervals.py::test_regression_interval_does_not_collapse_to_singleton.
    # CEP:SECURITY: no untrusted input.
    def contains_only(self, value):
        return self.lo == value and self.hi == value

    # CEP:WHAT: Width of the interval, the high endpoint minus the low endpoint.
    # CEP:WHY: design.md section 39 uses the bracket width as the numerical error estimate side of the certificate-versus-estimate separation, so the width is a first-class accessor rather than an ad hoc subtraction at call sites.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a computed float.
    # CEP:ASSUMES: finite endpoints keep the subtraction meaningful.
    # CEP:COST: one subtraction.
    # CEP:EVIDENCE: tests/test_numerical.py::test_bisection_sqrt_two_with_rigorous_residual.
    # CEP:SECURITY: no untrusted input.
    def width(self):
        return self.hi - self.lo

    # CEP:WHAT: Midpoint of the interval, the low endpoint plus half the width.
    # CEP:WHY: The bisection solver of the solvers module halves at this midpoint, and the Newton operator uses it as the expansion point, so the single shared formula keeps the probe position consistent across the engine.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a computed float inside the interval.
    # CEP:ASSUMES: finite endpoints; nearest-mode rounding keeps the midpoint inside the bracket for subdividable brackets.
    # CEP:COST: one subtraction, one multiplication, one addition.
    # CEP:EVIDENCE: tests/test_numerical.py::test_bisection_sqrt_two_with_rigorous_residual.
    # CEP:SECURITY: no untrusted input.
    def midpoint(self):
        return self.lo + (self.hi - self.lo) * K_HALF

    # CEP:WHAT: Degeneracy test: True when both endpoints coincide.
    # CEP:WHY: A degenerate interval is the only case where membership collapses to equality per design.md 15.2, so the certificate logic needs the explicit test.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a computed boolean.
    # CEP:ASSUMES: none.
    # CEP:COST: one comparison.
    # CEP:EVIDENCE: tests/test_intervals.py::test_regression_interval_does_not_collapse_to_singleton.
    # CEP:SECURITY: no untrusted input.
    def is_degenerate(self):
        return self.lo == self.hi

    # CEP:WHAT: Intersection of two intervals: the endpoint-overlap range, or the explicit EMPTY_INTERVAL sentinel when the operands are disjoint.
    # CEP:WHY: design.md 15.2 range combination needs the meet operation; the empty case is returned as a documented sentinel so an empty meet is never mistaken for a numeric interval (the design.md 39 rule that no plausible value may stand in for a failure).
    # CEP:STATUS: complete
    # CEP:FAILURE: none; emptiness is explicit, not an exception.
    # CEP:ASSUMES: finite binary64 endpoints.
    # CEP:COST: two reductions and one comparison.
    # CEP:EVIDENCE: tests/test_intervals.py::test_intersection_and_hull.
    # CEP:SECURITY: no untrusted input.
    def intersection(self, other):
        low = max(self.lo, other.lo)
        high = min(self.hi, other.hi)
        if low > high:
            return EMPTY_INTERVAL
        return Interval(low, high, rigorous=self.rigorous and other.rigorous)

    # CEP:WHAT: Hull (join) of two intervals: the smallest interval covering both operands.
    # CEP:WHY: The hull is the range-combination dual of the intersection in design.md 15.2 and the operation that assembles the residual estimate from point images in the solver module.
    # CEP:STATUS: complete
    # CEP:FAILURE: none.
    # CEP:ASSUMES: finite binary64 endpoints.
    # CEP:COST: two reductions.
    # CEP:EVIDENCE: tests/test_intervals.py::test_intersection_and_hull.
    # CEP:SECURITY: no untrusted input.
    def hull(self, other):
        return Interval(
            min(self.lo, other.lo),
            max(self.hi, other.hi),
            rigorous=self.rigorous and other.rigorous,
        )
