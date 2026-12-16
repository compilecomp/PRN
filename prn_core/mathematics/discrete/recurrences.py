# CEP:FILE: prn_core/mathematics/discrete/recurrences.py
# CEP:WHAT: Exact discrete recurrences: the term of a fixed-order integer linear recurrence evaluated by exact integer accumulation, and the finite geometric series sum in exact rational arithmetic.
# CEP:WHY: design.md section 46 category PRN-Math-Discrete lists recurrences among the benchmarked discrete capabilities and the design.md section 14 discrete mathematics block lists recurrences as a symbolic-engine capability, so both are evaluated exactly (integers for the recurrence, fractions.Fraction for the series) and no floating-point rounding enters a discrete result.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: linear_recurrence_term raises ValueError for empty coefficients, for an initial-term count that differs from the coefficient count, for a negative index, and for any non-int coefficient, initial term, or index (floats and bools rejected); geometric_series_sum raises ValueError for a negative or non-int count (floats and bools rejected) and returns Fraction(0) for the count zero, which is the documented empty-sum convention rather than a silent fallback.
# CEP:ASSUMES: The coefficient order is fixed as oldest-first: coefficients[i] multiplies the term at distance order - i below the target index; every input is an int or fractions.Fraction as annotated, and the length, sign, and type contracts are enforced by explicit checks.
# CEP:COST: linear_recurrence_term is linear in the requested index with order-sized work per step; geometric_series_sum is linear in the count; the type gates are constant-time.
# CEP:EVIDENCE: tests/test_discrete_math.py (the Fibonacci, tribonacci, initial-window, geometric-series, and type-rejection tests).
# CEP:SECURITY: no untrusted input; deterministic.

"""Exact recurrence evaluation for design.md section 46 PRN-Math-Discrete."""

import fractions


# CEP:WHAT: The exact-int type gate shared by this module's public functions: it raises ValueError for any input that is not an int, with bools and floats explicitly rejected.
# CEP:WHY: A recurrence term silently computed from 1.5 or True entries would still return an int-looking value while being arithmetically wrong, which is exactly the silent-coercion class the CEP&CC no-silent-assumptions law bans; the gate keeps the module's exact-integer contract honest.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError naming the parameter when the value is not an int (bools are ints by subclassing and are rejected by their own check).
# CEP:ASSUMES: value is any Python object; the check is total.
# CEP:COST: constant-time isinstance checks.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_discrete_modules_reject_non_integer_inputs.
# CEP:SECURITY: no untrusted input.
def _require_int(value, parameter_name):
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(parameter_name + " must be an exact int")
    return value


# CEP:ID: CS-139
# CEP:WHAT: Evaluates the term at the given index of an integer linear recurrence of fixed order, with coefficients ordered oldest-first: t(n) equals the sum over i of coefficients[i] * t(n - order + i), computed by exact integer accumulation from the initial window.
# CEP:WHY: design.md section 14 discrete mathematics lists recurrences as a transformation target and design.md section 46 PRN-Math-Discrete benchmarks them, so the order of the coefficients is fixed and documented here (oldest-first) to keep the Python and Lean views of the recurrence in agreement, and accumulation over exact integers keeps every term exact.
# CEP:STATUS: complete
# CEP:FAILURE: Empty coefficients, an initial-term count that differs from the coefficient count, a negative index, or any non-int coefficient, initial term, or index raise ValueError carrying the offending sizes or value.
# CEP:ASSUMES: Coefficients are ordered oldest-first as stated in the WHAT field, and every coefficient, initial term, and index is an int enforced by the type gate; indices inside the initial window return the stored initial terms, and the index is nonnegative, enforced by an explicit check.
# CEP:COST: linear in the requested index with one order-sized inner accumulation per step.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_linear_recurrence_matches_fibonacci_reference and the tribonacci, initial-window, and rejection tests.
# CEP:SECURITY: no untrusted input.
def linear_recurrence_term(
    coefficients: list[int], initial_terms: list[int], index: int
) -> int:
    for position, coefficient in enumerate(coefficients):
        _require_int(coefficient, f"coefficients[{position}]")
    for position, term in enumerate(initial_terms):
        _require_int(term, f"initial_terms[{position}]")
    _require_int(index, "index")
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
# CEP:FAILURE: A negative or non-int count (floats and bools rejected) raises ValueError carrying the offending value; the count zero returns Fraction(0), the documented empty-sum convention rather than a silent fallback.
# CEP:ASSUMES: base is a fractions.Fraction of any value including one, and count is a nonnegative int, enforced by explicit checks.
# CEP:COST: linear in the count, one exact rational multiplication and addition per term.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_geometric_series_matches_closed_form_and_conventions and test_geometric_series_rejects_negative_count.
# CEP:SECURITY: no untrusted input.
def geometric_series_sum(base: fractions.Fraction, count: int) -> fractions.Fraction:
    _require_int(count, "count")
    if count < 0:
        raise ValueError(f"term count must be nonnegative: {count}")
    total = fractions.Fraction(0)
    term = fractions.Fraction(1)
    for _ in range(count):
        total = total + term
        term = term * base
    return total
