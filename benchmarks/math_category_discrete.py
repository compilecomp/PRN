# CEP:FILE: benchmarks/math_category_discrete.py
# CEP:WHAT: The PRN-Math-Discrete category of PRN-MathBench (design.md section 46): exact combinatorics (factorial, binomial), number theory (gcd, modular inverse, primality), recurrences (linear recurrence terms), and graph properties (degrees, handshake edge count), each checked against independent stdlib or brute-force references.
# CEP:WHY: design.md section 46 defines the PRN-Math-Discrete category (combinatorics, number theory, graph theory, recurrences) and section 46.2 mandates independent references: the standard library (math.comb, math.gcd, math.factorial) and local brute-force loops, never prn_core itself.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any disagreement with the independent reference or any boolean property failing fails its row; a missing discrete subsystem raises a RuntimeError from the adapter naming the module.
# CEP:ASSUMES: the prn_core.mathematics.discrete subsystem is present on disk and reached only through benchmarks/math_suite_adapter.py.
# CEP:COST: the brute-force references are linear in their declared bounds; everything else is constant-time exact arithmetic.
# CEP:EVIDENCE: the discrete rows of the PRN-MathBench gate report.
# CEP:SECURITY: no untrusted input; deterministic (fixed fixture constants only).

"""PRN-Math-Discrete: exact discrete mathematics against stdlib and brute-force references."""

import math

from benchmarks import math_suite_adapter as adapter
from benchmarks.math_suite_rows import outcome

# Boolean-problem encoding: metric 0 passes against tolerance 0, metric 1 fails.
K_BOOLEAN_PASS: float = 0.0
K_BOOLEAN_FAIL: float = 1.0
K_BOOLEAN_TOLERANCE: float = 0.0

# Exact-rational comparison tolerance (Fraction equality is exact).
K_EXACT_TOLERANCE: float = 0.0

# Combinatorics problem constants.
K_FACTORIAL_N: int = 10
K_BINOMIAL_N: int = 20
K_BINOMIAL_K: int = 7

# Number theory problem constants.
K_GCD_A: int = 1071
K_GCD_B: int = 462
K_MOD_INVERSE_VALUE: int = 3
K_MOD_INVERSE_MODULUS: int = 1013

# The non-coprime loud-failure probe of the modular-inverse row (the pair's gcd is not one).
K_NON_INVERTIBLE_VALUE: int = 2
K_NON_INVERTIBLE_MODULUS: int = 4

K_PRIME_PROBE: int = 97
K_PRIME_COMPOSITE_PROBE: int = 91
K_PRIME_BOUND: int = 200

# Fibonacci recurrence constants: t(n) = t(n-1) + t(n-2).
K_FIB_COEFFICIENTS: tuple = (1, 1)
K_FIB_INITIAL: tuple = (0, 1)

# The count of pre-seeded initial terms.
K_FIB_INITIAL_TERMS: int = 2

K_FIB_INDEX: int = 16
K_FIB_TERM_16: int = 987

# The fixed adjacency fixture: a path triangle-plus-tail graph on four vertices.
K_ADJACENCY: tuple = ((0, 1, 0, 0), (1, 0, 1, 1), (0, 1, 0, 1), (0, 1, 1, 0))
K_DEGREES_EXPECTED: tuple = (1, 3, 2, 2)
K_EDGE_COUNT_EXPECTED: int = 4

# Trial-division reference constants of the primality brute force.
K_PRIME_FLOOR: int = 2
K_FIRST_DIVISOR: int = 2

# Index offsets of the last and penultimate terms of the reference sequence.
K_LAST_OFFSET: int = 1
K_PENULTIMATE_OFFSET: int = 2


# CEP:ID: CS-129
# CEP:WHAT: The reference trial-division primality test of the discrete brute force.
# CEP:WHY: The primality row must be confirmed by an independent local brute-force loop, not by the discrete module being tested (design.md section 46.2).
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: value is a non-negative int.
# CEP:COST: trial division up to the square root.
# CEP:EVIDENCE: the discrete rows of the gate report.
# CEP:SECURITY: no untrusted input.
def reference_is_prime(value):
    if value < K_PRIME_FLOOR:
        return False
    divisor = K_FIRST_DIVISOR
    while divisor * divisor <= value:
        if value % divisor == 0:
            return False
        divisor += 1
    return True


# CEP:WHAT: The reference brute-force modular inverse: the smallest positive x with value times x congruent to 1 modulo the modulus.
# CEP:WHY: The modular-inverse row must be confirmed by an independent exhaustive search over the residue range (design.md section 46.2), never through the core's extended Euclid algorithm.
# CEP:STATUS: complete
# CEP:FAILURE: returns None when no inverse exists; the category's non_invertible_modulus_raises row separately asserts the core's documented coprimality ValueError on the non-coprime probe.
# CEP:ASSUMES: modulus is greater than one.
# CEP:COST: linear in the modulus.
# CEP:EVIDENCE: the discrete rows of the gate report.
# CEP:SECURITY: no untrusted input.
def reference_modular_inverse(value, modulus):
    for candidate in range(1, modulus):
        if (value * candidate) % modulus == 1:
            return candidate
    return None


# CEP:WHAT: The reference term-by-term expansion of the Fibonacci recurrence.
# CEP:WHY: The recurrence row must be confirmed by an independent explicit sequence construction (design.md section 46.2), not by the core's own iteration.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: index is non-negative.
# CEP:COST: linear in index.
# CEP:EVIDENCE: the discrete rows of the gate report.
# CEP:SECURITY: no untrusted input.
def reference_fibonacci(index):
    terms = [K_FIB_INITIAL[0], K_FIB_INITIAL[1]]
    for _ in range(K_FIB_INITIAL_TERMS, index + 1):
        terms.append(
            terms[len(terms) - K_LAST_OFFSET] + terms[len(terms) - K_PENULTIMATE_OFFSET]
        )
    return terms[index]


# CEP:WHAT: The reference primality census below the declared bound: every value classified by the independent trial division.
# CEP:WHY: The primality-agreement row compares the core's verdicts against the brute-force verdicts over the whole fixed range, not just one probe.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the bound is small enough for exhaustive reference classification.
# CEP:COST: trial division per value below the bound.
# CEP:EVIDENCE: the discrete rows of the gate report.
# CEP:SECURITY: no untrusted input.
def reference_prime_census(bound):
    return [reference_is_prime(value) for value in range(bound)]


# CEP:ID: CS-175
# CEP:WHAT: Runs the PRN-Math-Discrete category: combinatorics, number theory, recurrences, and graph properties rows plus the non-invertible modulus loud-failure row, with per-problem metrics.
# CEP:WHY: design.md section 46 PRN-Math-Discrete with the standard library and local brute-force loops as the independent references of section 46.2; the loud-failure row exercises the core's documented failure path per design.md section 50 (invalid inputs tested as aggressively as valid ones).
# CEP:STATUS: complete
# CEP:FAILURE: any disagreement with the independent references fails its row; the non-invertible modulus loud-failure row fails when the core does not raise its documented ValueError.
# CEP:ASSUMES: the adapter's discrete wrappers delegate to the exact discrete mathematics modules.
# CEP:COST: constant per problem plus the linear brute-force references.
# CEP:EVIDENCE: the discrete rows of the gate report.
# CEP:SECURITY: no untrusted input.
def category_discrete():
    factorial_value = adapter.factorial_exact(K_FACTORIAL_N)
    binomial_value = adapter.binomial_exact(K_BINOMIAL_N, K_BINOMIAL_K)
    gcd_value = adapter.gcd_exact(K_GCD_A, K_GCD_B)
    gcd_reference = math.gcd(K_GCD_A, K_GCD_B)
    inverse = adapter.modular_inverse(K_MOD_INVERSE_VALUE, K_MOD_INVERSE_MODULUS)
    inverse_reference = reference_modular_inverse(
        K_MOD_INVERSE_VALUE, K_MOD_INVERSE_MODULUS
    )
    prime_verdict = adapter.is_prime_exact(K_PRIME_PROBE)
    composite_verdict = adapter.is_prime_exact(K_PRIME_COMPOSITE_PROBE)
    core_census = [adapter.is_prime_exact(value) for value in range(K_PRIME_BOUND)]
    reference_census = reference_prime_census(K_PRIME_BOUND)
    census_agrees = core_census == reference_census
    fib_term = adapter.linear_recurrence_term(
        list(K_FIB_COEFFICIENTS), list(K_FIB_INITIAL), K_FIB_INDEX
    )
    fib_reference = reference_fibonacci(K_FIB_INDEX)
    degrees = adapter.degrees_from_adjacency([list(row) for row in K_ADJACENCY])
    degrees_ok = tuple(degrees) == K_DEGREES_EXPECTED
    edge_count = adapter.edge_count_from_degrees(list(degrees))
    non_invertible_raises = False
    try:
        adapter.modular_inverse(K_NON_INVERTIBLE_VALUE, K_NON_INVERTIBLE_MODULUS)
    except ValueError:
        non_invertible_raises = True
    rows = [
        outcome(
            "factorial_exact",
            abs(float(factorial_value - math.factorial(K_FACTORIAL_N))),
            K_EXACT_TOLERANCE,
            f"exact factorial {factorial_value} reference {math.factorial(K_FACTORIAL_N)}",
        ),
        outcome(
            "binomial_exact",
            abs(float(binomial_value - math.comb(K_BINOMIAL_N, K_BINOMIAL_K))),
            K_EXACT_TOLERANCE,
            f"exact binomial {binomial_value} reference {math.comb(K_BINOMIAL_N, K_BINOMIAL_K)}",
        ),
        outcome(
            "gcd_exact",
            abs(float(gcd_value - gcd_reference)),
            K_EXACT_TOLERANCE,
            f"exact gcd {gcd_value} reference {gcd_reference}",
        ),
        outcome(
            "modular_inverse_bruteforce",
            K_BOOLEAN_PASS if inverse == inverse_reference else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            f"inverse {inverse} brute-force reference {inverse_reference}",
        ),
        outcome(
            "non_invertible_modulus_raises",
            K_BOOLEAN_PASS if non_invertible_raises else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            "modular_inverse of "
            + str(K_NON_INVERTIBLE_VALUE)
            + " under modulus "
            + str(K_NON_INVERTIBLE_MODULUS)
            + " raised the documented coprimality ValueError: "
            + str(non_invertible_raises),
        ),
        outcome(
            "primality_prime_probe",
            K_BOOLEAN_PASS if prime_verdict else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            f"core verdict for {K_PRIME_PROBE}: {prime_verdict}",
        ),
        outcome(
            "primality_composite_probe",
            K_BOOLEAN_PASS if not composite_verdict else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            f"core verdict for {K_PRIME_COMPOSITE_PROBE}: {composite_verdict}",
        ),
        outcome(
            "primality_census_agreement",
            K_BOOLEAN_PASS if census_agrees else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            f"census below {K_PRIME_BOUND} agrees over {len(core_census)} values",
        ),
        outcome(
            "recurrence_fibonacci_exact",
            abs(float(fib_term - fib_reference)),
            K_EXACT_TOLERANCE,
            f"term {K_FIB_INDEX} exact {fib_term} reference {fib_reference}",
        ),
        outcome(
            "recurrence_fibonacci_known",
            abs(float(fib_term - K_FIB_TERM_16)),
            K_EXACT_TOLERANCE,
            f"term {K_FIB_INDEX} equals the known value {K_FIB_TERM_16}",
        ),
        outcome(
            "graph_degrees_exact",
            K_BOOLEAN_PASS if degrees_ok else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            f"degrees {tuple(degrees)} reference {K_DEGREES_EXPECTED}",
        ),
        outcome(
            "graph_handshake_edges",
            abs(float(edge_count - K_EDGE_COUNT_EXPECTED)),
            K_EXACT_TOLERANCE,
            f"edge count {edge_count} reference {K_EDGE_COUNT_EXPECTED}",
        ),
    ]
    return "PRN-Math-Discrete", rows
