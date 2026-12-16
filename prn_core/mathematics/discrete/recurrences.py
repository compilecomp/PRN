# CEP:FILE: prn_core/mathematics/discrete/recurrences.py
# CEP:WHAT: Exact discrete recurrences: the term of a fixed-order integer linear recurrence evaluated by exact integer accumulation, and the finite geometric series sum in exact rational arithmetic.
# CEP:WHY: design.md section 46 category PRN-Math-Discrete lists recurrences among the benchmarked discrete capabilities and the design.md section 14 discrete mathematics block lists recurrences as a symbolic-engine capability, so both are evaluated exactly (integers for the recurrence, fractions.Fraction for the series) and no floating-point rounding enters a discrete result.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: linear_recurrence_term raises ValueError for empty coefficients, for an initial-term count that differs from the coefficient count, and for a negative index; geometric_series_sum raises ValueError for a negative count and returns Fraction(0) for the count zero, which is the documented empty-sum convention rather than a silent fallback.
# CEP:ASSUMES: The coefficient order is fixed as oldest-first: coefficients[i] multiplies the term at distance order - i below the target index; every input is an int or fractions.Fraction as annotated, and the length and sign contracts are enforced by explicit checks.
# CEP:COST: linear_recurrence_term is linear in the requested index with order-sized work per step; geometric_series_sum is linear in the count.
# CEP:EVIDENCE: tests/test_discrete_math.py (the Fibonacci, tribonacci, initial-window, and geometric-series tests).
# CEP:SECURITY: no untrusted input; deterministic.

"""Exact recurrence evaluation for design.md section 46 PRN-Math-Discrete."""

import fractions


# CEP:ID: CS-139
# CEP:WHAT: Evaluates the term at the given index of an integer linear recurrence of fixed order, with coefficients ordered oldest-first: t(n) equals the sum over i of coefficients[i] * t(n - order + i), computed by exact integer accumulation from the initial window.
# CEP:WHY: design.md section 14 discrete mathematics lists recurrences as a transformation target and design.md section 46 PRN-Math-Discrete benchmarks them, so the order of the coefficients is fixed and documented here (oldest-first) to keep the Python and Lean views of the recurrence in agreement, and accumulation over exact integers keeps every term exact.
# CEP:STATUS: complete
# CEP:FAILURE: Empty coefficients, an initial-term count that differs from the coefficient count, or a negative index raise ValueError carrying the offending sizes or value.
# CEP:ASSUMES: Coefficients are ordered oldest-first as stated in the WHAT field; indices inside the initial window return the stored initial terms, and the index is nonnegative, enforced by an explicit check.
# CEP:COST: linear in the requested index with one order-sized inner accumulation per step.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_linear_recurrence_matches_fibonacci_reference and the tribonacci, initial-window, and rejection tests.
# CEP:SECURITY: no untrusted input.
def linear_recurrence_term(
    coefficients: list[int], initial_terms: list[int], index: int
) -> int:
    if not coefficients:
        raise ValueError("coefficients must contain at least one entry")
    if len(initial_terms) != len(coefficients):
        raise ValueError(
            f"initial term count {len(initial_terms)} must equal the coefficient count {len(coefficients)}"
        )
    if index < 0:
        raise ValueError(f"index must be nonnegative: {index}")
    if index < len(initial_terms):
        return initial_terms[index]
    order = len(coefficients)
    sequence = list(initial_terms)
    for position in range(len(initial_terms), index + 1):
        total = 0
        for offset in range(order):
            total = total + coefficients[offset] * sequence[position - order + offset]
        sequence.append(total)
    return sequence[index]


# CEP:WHAT: Computes the exact finite geometric sum of the first count powers of the base, one plus base through base to the power count minus one, in fractions.Fraction arithmetic by termwise accumulation.
# CEP:WHY: The geometric series is the rational companion of the recurrence scope of design.md section 46 PRN-Math-Discrete, and termwise exact accumulation over fractions avoids both the closed-form division by (base - 1) and any floating-point rounding.
# CEP:STATUS: complete
# CEP:FAILURE: A negative count raises ValueError carrying the offending value; the count zero returns Fraction(0), the documented empty-sum convention rather than a silent fallback.
# CEP:ASSUMES: base is a fractions.Fraction of any value including one, and count is a nonnegative int, enforced by an explicit check.
# CEP:COST: linear in the count, one exact rational multiplication and addition per term.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_geometric_series_matches_closed_form_and_conventions and test_geometric_series_rejects_negative_count.
# CEP:SECURITY: no untrusted input.
def geometric_series_sum(base: fractions.Fraction, count: int) -> fractions.Fraction:
    if count < 0:
        raise ValueError(f"term count must be nonnegative: {count}")
    total = fractions.Fraction(0)
    term = fractions.Fraction(1)
    for _ in range(count):
        total = total + term
        term = term * base
    return total
