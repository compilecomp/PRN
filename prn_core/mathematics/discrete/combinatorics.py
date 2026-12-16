# CEP:FILE: prn_core/mathematics/discrete/combinatorics.py
# CEP:WHAT: Exact integer counting functions of elementary combinatorics: the factorial by iterated multiplication, the binomial coefficient by the multiplicative recurrence whose partial products are themselves exact binomial values, and the ordered k-permutation count by the falling factorial.
# CEP:WHY: design.md section 46 category PRN-Math-Discrete lists combinatorics among the benchmarked discrete capabilities and the design.md section 14 discrete mathematics block lists combinatorics as a symbolic-engine capability, and design.md 46.2 demands exact answers wherever they can be calculated, so every count is implemented here from first principles rather than delegated to the standard library.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: every public function raises ValueError when an input is not an exact int (floats and bools rejected, never silently absorbed); a negative n or a negative k raises ValueError naming the argument and the offending value; k above n returns zero, which is the documented empty-selection convention of the binomial coefficient and the falling factorial and not a silent fallback.
# CEP:ASSUMES: Every input is an int, enforced by the explicit type gate _require_int; the sign contract is enforced by explicit checks and the k-above-n behavior is the stated zero convention.
# CEP:COST: factorial_exact is linear in n; binomial_exact is linear in min(k, n - k); permutations_count is linear in k; the type gate is constant-time.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_binomial_matches_pascal_triangle and the factorial, permutation-count, rejection, and type-rejection tests.
# CEP:SECURITY: no untrusted input; deterministic.

"""Exact combinatorial counts for design.md section 46 PRN-Math-Discrete."""

# The first factor of the factorial product above the multiplicative identity.
K_TWO: int = 2


# CEP:WHAT: The exact-int type gate shared by this module's public functions: it raises ValueError for any input that is not an int, with bools and floats explicitly rejected.
# CEP:WHY: Python silently accepts 2.5 or True where an int is declared, which would let non-integer counts produce non-integer polluting values downstream; the CEP&CC no-silent-assumptions law requires the loud explicit gate this module's exact contracts claim.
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


# CEP:WHAT: Computes the exact factorial of a nonnegative integer as an iterated product of the integers from two up to n.
# CEP:WHY: The factorial is the base counting function of the combinatorics scope of design.md section 46 PRN-Math-Discrete, and the iterated product keeps every intermediate value an exact integer.
# CEP:STATUS: complete
# CEP:FAILURE: A negative n raises ValueError carrying the offending value.
# CEP:ASSUMES: n is an int; the documented domain is enforced by the explicit nonnegativity check.
# CEP:COST: linear in n multiplications.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_factorial_matches_permutation_count and test_factorial_rejects_negative_argument.
# CEP:SECURITY: no untrusted input.
def factorial_exact(n: int) -> int:
    _require_int(n, "n")
    if n < 0:
        raise ValueError(f"factorial requires a nonnegative n: {n}")
    result = 1
    for factor in range(K_TWO, n + 1):
        result = result * factor
    return result


# CEP:ID: CS-134
# CEP:WHAT: Computes the exact binomial coefficient C(n, k) by the multiplicative recurrence that multiplies by (n - offset) and divides by (offset + 1) at each step, with the running value kept small by symmetry.
# CEP:WHY: design.md section 14 discrete mathematics calls for number-theoretic and combinatorial identities with exact values, and the multiplicative recurrence is exact at every step because after step offset the running value equals C(n, offset + 1), so the integer division never truncates.
# CEP:STATUS: complete
# CEP:FAILURE: A negative n or a negative k raises ValueError carrying the offending value; k above n returns zero by the empty-selection convention of the binomial coefficient, which is a documented mathematical convention rather than a silent fallback.
# CEP:ASSUMES: n and k are ints; the sign contract is enforced by explicit checks and the k-above-n convention is stated in the failure contract.
# CEP:COST: linear in min(k, n - k) exact-integer multiply-divide steps.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_binomial_matches_pascal_triangle and test_binomial_zero_above_diagonal_is_documented_convention.
# CEP:SECURITY: no untrusted input.
def binomial_exact(n: int, k: int) -> int:
    _require_int(n, "n")
    _require_int(k, "k")
    if n < 0:
        raise ValueError(f"binomial coefficient requires a nonnegative n: {n}")
    if k < 0:
        raise ValueError(f"binomial coefficient requires a nonnegative k: {k}")
    if k > n:
        return 0
    reduced = k
    if k > n - k:
        reduced = n - k
    result = 1
    for offset in range(reduced):
        result = result * (n - offset) // (offset + 1)
    return result


# CEP:ID: CS-179
# CEP:WHAT: Computes the exact count of ordered k-element selections from n elements, the falling factorial n * (n - 1) through (n - k + 1).
# CEP:WHY: The falling factorial is the companion counting function of the PRN-Math-Discrete combinatorics scope of design.md section 46, and accumulating the exact factors in order keeps every intermediate value an exact integer.
# CEP:STATUS: complete
# CEP:FAILURE: A negative n or a negative k raises ValueError carrying the offending value; k above n returns zero because no ordered selection of more than n elements exists, which is a documented mathematical convention rather than a silent fallback.
# CEP:ASSUMES: n and k are ints; the sign contract is enforced by explicit checks and the k-above-n convention is stated in the failure contract.
# CEP:COST: linear in k multiplications.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_permutations_count_matches_itertools_enumeration and test_permutations_count_conventions_and_rejections.
# CEP:SECURITY: no untrusted input.
def permutations_count(n: int, k: int) -> int:
    _require_int(n, "n")
    _require_int(k, "k")
    if n < 0:
        raise ValueError(f"permutation count requires a nonnegative n: {n}")
    if k < 0:
        raise ValueError(f"permutation count requires a nonnegative k: {k}")
    if k > n:
        return 0
    result = 1
    for offset in range(k):
        result = result * (n - offset)
    return result
