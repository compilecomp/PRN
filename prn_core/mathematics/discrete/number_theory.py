# CEP:FILE: prn_core/mathematics/discrete/number_theory.py
# CEP:WHAT: Exact elementary number theory: the greatest common divisor by the Euclidean remainder loop, its extended Bezout form, the modular inverse through the extended Euclidean algorithm, primality by trial division, and ascending prime factorization by trial division.
# CEP:WHY: design.md section 46 category PRN-Math-Discrete lists number theory among the benchmarked discrete capabilities and the design.md section 14 discrete mathematics block calls for number-theoretic identities, so the algorithms are implemented from first principles (the standard-library gcd is deliberately not used) and this module is itself the implementation.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: every public function raises ValueError when an input is not an exact int (floats and bools are rejected, never silently absorbed); modular_inverse raises ValueError for a modulus of one or less and for a value whose gcd with the modulus differs from one; prime_factors raises ValueError for a value below two; gcd_exact and extended_gcd otherwise return a nonnegative gcd for negative inputs.
# CEP:ASSUMES: Every input is an int, enforced by the explicit type gate _require_int; the coprimality and range contracts are enforced by explicit checks, and negative inputs of the divisor functions are reduced by absolute value as documented.
# CEP:COST: gcd_exact and extended_gcd run the Euclidean loop, which is logarithmic in the smaller input in the worst case; is_prime_exact and prime_factors are trial division, exponential in the bit length in the worst case; the type gate is constant-time.
# CEP:EVIDENCE: tests/test_discrete_math.py (the gcd, Bezout, modular-inverse, primality, factorization, and type-rejection tests).
# CEP:SECURITY: no untrusted input; deterministic.

"""Exact number-theoretic functions for design.md section 46 PRN-Math-Discrete."""

# The smallest prime and the first trial divisor.
K_TWO: int = 2

# The first odd trial divisor after the even divisor.
K_THREE: int = 3


# CEP:WHAT: The exact-int type gate shared by this module's public functions: it raises ValueError for any input that is not an int, with bools and floats explicitly rejected.
# CEP:WHY: The module's exact-integer contracts are enforced rather than assumed: Python silently accepts 4.5 or True where an int is declared, which would corrupt exact verdicts (is_prime_exact(4.5) would return a wrong True), so the CEP&CC no-silent-assumptions law requires a loud explicit gate.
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


# CEP:WHAT: Computes the nonnegative greatest common divisor of two integers by the Euclidean remainder loop, reducing negative inputs by absolute value first.
# CEP:WHY: The Euclidean loop is the classical exact algorithm of the design.md section 14 discrete mathematics scope, implemented here from first principles; absolute-value reduction makes the documented sign convention (a nonnegative result for every integer input) hold without silent special cases.
# CEP:STATUS: complete
# CEP:FAILURE: none; returns the nonnegative gcd for every pair of integer inputs, and zero exactly when both inputs are zero.
# CEP:ASSUMES: a and b are ints of any sign, reduced by absolute value as documented in the failure contract.
# CEP:COST: the Euclidean loop, logarithmic in the smaller absolute input in the worst case.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_gcd_matches_brute_divisor_scan and test_gcd_normalizes_zero_and_negative_inputs.
# CEP:SECURITY: no untrusted input.
def gcd_exact(a: int, b: int) -> int:
    _require_int(a, "a")
    _require_int(b, "b")
    first = a if a >= 0 else -a
    second = b if b >= 0 else -b
    while second != 0:
        first, second = second, first % second
    return first


# CEP:ID: CS-136
# CEP:WHAT: Computes the extended Euclidean triple (g, x, y) with g nonnegative and a * x + b * y == g, by forward-substitution of the quotients of the Euclidean loop.
# CEP:WHY: The Bezout identity is the certificate behind the modular inverse of the PRN-Math-Discrete number-theory scope of design.md section 46, and carrying the coefficients through the loop keeps the identity exact in integer arithmetic.
# CEP:STATUS: complete
# CEP:FAILURE: none; returns a triple with a nonnegative g for every pair of integer inputs, and (0, 1, 0) when both inputs are zero.
# CEP:ASSUMES: The sign convention is that g is the nonnegative gcd: when the raw loop result is negative the triple is negated in all three components, which preserves a * x + b * y == g.
# CEP:COST: the Euclidean loop with two extra integer updates per step.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_extended_gcd_satisfies_bezout_identity.
# CEP:SECURITY: no untrusted input.
def extended_gcd(a: int, b: int) -> tuple[int, int, int]:
    _require_int(a, "a")
    _require_int(b, "b")
    previous_remainder, current_remainder = a, b
    previous_bezout, current_bezout = 1, 0
    previous_complement, current_complement = 0, 1
    while current_remainder != 0:
        quotient = previous_remainder // current_remainder
        previous_remainder, current_remainder = (
            current_remainder,
            previous_remainder - quotient * current_remainder,
        )
        previous_bezout, current_bezout = (
            current_bezout,
            previous_bezout - quotient * current_bezout,
        )
        previous_complement, current_complement = (
            current_complement,
            previous_complement - quotient * current_complement,
        )
    if previous_remainder < 0:
        return (
            -previous_remainder,
            -previous_bezout,
            -previous_complement,
        )
    return previous_remainder, previous_bezout, previous_complement


# CEP:ID: CS-138
# CEP:WHAT: Computes the multiplicative inverse of a value modulo a modulus as the positive representative below the modulus, via the Bezout coefficient of the extended Euclidean algorithm.
# CEP:WHY: Modular inversion is the exact arithmetic backbone of the number-theory scope of design.md section 46 PRN-Math-Discrete; the Bezout path keeps the inverse exact and makes the coprimality precondition an explicit check instead of a silent wrong answer.
# CEP:STATUS: complete
# CEP:FAILURE: Raises ValueError when the modulus is one or less, when the gcd of the value and the modulus differs from one, or when either argument is not an exact int (floats and bools rejected).
# CEP:ASSUMES: The modulus is an int greater than one, enforced by an explicit check; the value is reduced modulo the modulus first (Python's percent sign yields the nonnegative residue for a positive modulus), so any integer value is accepted.
# CEP:COST: one Euclidean loop plus one nonnegative reduction.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_modular_inverse_satisfies_congruence and test_modular_inverse_rejects_invalid_contract.
# CEP:SECURITY: no untrusted input.
def modular_inverse(value: int, modulus: int) -> int:
    _require_int(value, "value")
    _require_int(modulus, "modulus")
    if modulus <= 1:
        raise ValueError(f"modulus must be greater than one: {modulus}")
    reduced = value % modulus
    greatest, coefficient, _ = extended_gcd(reduced, modulus)
    if greatest != 1:
        raise ValueError(
            f"value {value} is not invertible modulo {modulus} because the gcd is {greatest}"
        )
    return coefficient % modulus


# CEP:ID: CS-137
# CEP:WHAT: Decides exactly whether an integer is prime by trial division up to the square root, stepping over odd divisors after the even check.
# CEP:WHY: design.md section 46 PRN-Math-Discrete benchmarks exact primality; trial division is deterministic, exact for every fixed input, and free of probabilistic wrong answers.
# CEP:STATUS: complete
# CEP:FAILURE: returns a boolean for every exact int input; raises ValueError when the value is not an exact int (floats and bools rejected); negative values, zero, and one are not prime by definition, so the function returns False for them instead of raising.
# CEP:ASSUMES: value is an int, enforced by the explicit type gate; the sub-two and even checks are the explicit domain decisions.
# CEP:COST: trial division up to the square root of the value, exponential in the bit length in the worst case.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_is_prime_agrees_with_test_local_trial_division.
# CEP:SECURITY: no untrusted input.
def is_prime_exact(value: int) -> bool:
    _require_int(value, "value")
    if value < K_TWO:
        return False
    if value == K_TWO:
        return True
    if value % K_TWO == 0:
        return False
    divisor = K_THREE
    while divisor * divisor <= value:
        if value % divisor == 0:
            return False
        divisor = divisor + K_TWO
    return True


# CEP:ID: CS-178
# CEP:WHAT: Computes the ascending list of prime factors of an integer of at least two by trial division that strips each found prime completely before advancing the divisor.
# CEP:WHY: design.md section 46 PRN-Math-Discrete and the design.md section 14 discrete mathematics block list factorization among the exact discrete capabilities; full stripping guarantees each appended divisor is prime and the remaining tail factor is prime by construction.
# CEP:STATUS: complete
# CEP:FAILURE: Raises ValueError for a value below two, so the value one is rejected rather than returning an empty list, and negative values and zero are rejected the same way; raises ValueError when the value is not an exact int (floats and bools rejected).
# CEP:ASSUMES: value is an int of at least two, enforced by explicit checks; the factors are returned in ascending order with multiplicity.
# CEP:COST: trial division up to the square root of the remaining value.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_prime_factors_reconstruct_value_with_prime_factors and test_prime_factors_rejects_values_below_two.
# CEP:SECURITY: no untrusted input.
def prime_factors(value: int) -> list[int]:
    _require_int(value, "value")
    if value < K_TWO:
        raise ValueError(f"prime factorization requires a value of at least two: {value}")
    factors = []
    remaining = value
    divisor = K_TWO
    while divisor * divisor <= remaining:
        while remaining % divisor == 0:
            factors.append(divisor)
            remaining = remaining // divisor
        if divisor == K_TWO:
            divisor = K_THREE
        else:
            divisor = divisor + K_TWO
    if remaining > 1:
        factors.append(remaining)
    return factors
