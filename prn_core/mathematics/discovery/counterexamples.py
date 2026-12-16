# CEP:FILE: prn_core/mathematics/discovery/counterexamples.py
# CEP:WHAT: Bounded counterexample search over a declared finite domain of exact rationals: a deterministic linear congruential generator (no hidden global random state), exhaustive and pseudo-random search modes, and the Counterexample and NoCounterexampleFound records with the search budget recorded.
# CEP:WHY: design.md section 23 makes counterexample search stage two of discovery and requires that the absence of a counterexample never be recorded as a claim of truth; every record here either carries a witness or records the budget consumed with the explicit not-a-proof note.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: Exhaustive search over an empty domain returns NoCounterexampleFound with zero points tested; a found witness is returned exactly as the first failing point.
# CEP:ASSUMES: The domain is a finite list of exact rational values and the claim callable is deterministic on it.
# CEP:COST: Linear in the domain (exhaustive) or the budget (sampled).
# CEP:EVIDENCE: tests/test_discovery.py (the refutation, no-witness, determinism, and empty-domain tests).
# CEP:SECURITY: No subprocess; pseudo-randomness comes only from the caller-supplied seed through the local LCG.

"""Bounded counterexample search for design.md section 23."""

import dataclasses
import enum

from prn_core.mathematics.discovery.conjectures import ConjectureStatus

# Modulus of the linear congruential generator (a Lehmer generator).
K_LCG_MODULUS: int = 2147483647

# Multiplier of the linear congruential generator.
K_LCG_MULTIPLIER: int = 48271

# Increment of the linear congruential generator.
K_LCG_INCREMENT: int = 0

# Default seed of the sampled search.
K_DEFAULT_SEED: int = 12345

# Default budget of the sampled search in tested points.
K_DEFAULT_SEARCH_BUDGET: int = 50

# The note recorded on every NoCounterexampleFound record.
K_NOT_PROOF_NOTE: str = (
    "no counterexample was found within the declared domain and budget; "
    "the consumed budget is recorded as evidence, and this is never a claim "
    "that the claim holds"
)


class SearchMode(enum.Enum):
    """The two deterministic search modes of the bounded counterexample search."""

    EXHAUSTIVE = "exhaustive"
    SAMPLED = "sampled"


@dataclasses.dataclass
class Counterexample:
    """A found witness refuting a claim, with the refutation status."""

    claim_description: str
    witness: object
    points_tested: int
    status: ConjectureStatus = ConjectureStatus.REFUTED


@dataclasses.dataclass
class NoCounterexampleFound:
    """The exhausted search record: budget consumed, never a claim of truth."""

    claim_description: str
    points_tested: int
    note: str = K_NOT_PROOF_NOTE
    status: ConjectureStatus = ConjectureStatus.UNRESOLVED


class LinearCongruentialGenerator:
    """A deterministic Lehmer-style generator; the only randomness source.

    The generator holds its state explicitly, so no hidden global random
    state participates in a search (design.md reproducibility rules).
    """

    # CEP:WHAT: Initializes the generator state from a caller-supplied seed.
    # CEP:WHY: Deterministic searches need the seed folded into the state before the first draw.
    # CEP:STATUS: complete
    # CEP:FAILURE: none.
    # CEP:ASSUMES: The seed is an integer.
    # CEP:COST: constant.
    # CEP:EVIDENCE: tests/test_discovery.py::test_generator_is_deterministic_by_seed.
    # CEP:SECURITY: no untrusted input.
    def __init__(self, seed):
        self._state = seed % K_LCG_MODULUS

    # CEP:WHAT: Advances the state and returns the next raw integer.
    # CEP:WHY: The LCG recurrence is the documented deterministic source of pseudo-random indices.
    # CEP:STATUS: complete
    # CEP:FAILURE: none.
    # CEP:ASSUMES: The state stays below the modulus.
    # CEP:COST: constant.
    # CEP:EVIDENCE: tests/test_discovery.py::test_generator_is_deterministic_by_seed.
    # CEP:SECURITY: no untrusted input.
    def next_integer(self):
        self._state = (
            K_LCG_MULTIPLIER * self._state + K_LCG_INCREMENT
        ) % K_LCG_MODULUS
        return self._state

    # CEP:WHAT: Draws the next domain element by index.
    # CEP:WHY: The sampled search tests pseudo-random domain points deterministically.
    # CEP:STATUS: complete
    # CEP:FAILURE: Assumes a non-empty domain; the caller guards the empty case.
    # CEP:ASSUMES: The domain is a non-empty sequence.
    # CEP:COST: constant.
    # CEP:EVIDENCE: tests/test_discovery.py::test_sampled_search_is_deterministic.
    # CEP:SECURITY: no untrusted input.
    def next_fraction(self, domain):
        index = self.next_integer() % len(domain)
        return domain[index]


# CEP:WHAT: Exhaustive counterexample search: tests every domain point in order.
# CEP:WHY: design.md section 23 stage two; an exhaustive sweep of a declared finite domain is the strongest bounded search available without claiming truth.
# CEP:STATUS: complete
# CEP:FAILURE: None; an empty domain yields NoCounterexampleFound with zero tested points.
# CEP:ASSUMES: The domain is the declared finite list.
# CEP:COST: Linear in the domain size.
# CEP:EVIDENCE: tests/test_discovery.py::test_counterexample_search_refutes_false_identity.
# CEP:SECURITY: no untrusted input.
def exhaustive_counterexample_search(claim, domain, claim_description):
    points_tested = 0
    for point in domain:
        points_tested += 1
        if not claim(point):
            return Counterexample(claim_description=claim_description, witness=point, points_tested=points_tested)
    return NoCounterexampleFound(claim_description=claim_description, points_tested=points_tested)


# CEP:ID: CS-095
# CEP:WHAT: Pseudo-random bounded counterexample search: draws domain points with the seeded generator until the budget is consumed or a witness is found.
# CEP:WHY: design.md section 23 stage two also supports bounded sampling beyond the exhaustive sweep; the seed makes every run reproducible and independent of any global random state.
# CEP:STATUS: complete
# CEP:FAILURE: Never a claim of truth: the exhausted budget is recorded in NoCounterexampleFound.
# CEP:ASSUMES: The domain is non-empty and the claim is deterministic.
# CEP:COST: Linear in the budget.
# CEP:EVIDENCE: tests/test_discovery.py::test_sampled_search_is_deterministic.
# CEP:SECURITY: no untrusted input; randomness only from the caller seed.
def sampled_counterexample_search(claim, domain, seed, budget, claim_description):
    generator = LinearCongruentialGenerator(seed)
    points_tested = 0
    while points_tested < budget:
        point = generator.next_fraction(domain)
        points_tested += 1
        if not claim(point):
            return Counterexample(claim_description=claim_description, witness=point, points_tested=points_tested)
    return NoCounterexampleFound(claim_description=claim_description, points_tested=points_tested)


# CEP:ID: CS-181
# CEP:WHAT: The bounded counterexample search entry point: dispatches to the exhaustive or the seeded sampled mode.
# CEP:WHY: Callers declare a search domain and mode once; the entry point keeps the record types and budget accounting uniform.
# CEP:STATUS: complete
# CEP:FAILURE: The sampled mode on an empty domain returns NoCounterexampleFound with zero tested points instead of dividing by zero.
# CEP:ASSUMES: See the mode-specific functions.
# CEP:COST: Linear in the domain (exhaustive) or the budget (sampled).
# CEP:EVIDENCE: tests/test_discovery.py (all counterexample tests).
# CEP:SECURITY: no untrusted input.
def bounded_counterexample_search(
    claim,
    domain,
    claim_description,
    mode=SearchMode.EXHAUSTIVE,
    seed=K_DEFAULT_SEED,
    budget=K_DEFAULT_SEARCH_BUDGET,
):
    if mode is SearchMode.EXHAUSTIVE:
        return exhaustive_counterexample_search(claim, domain, claim_description)
    if not domain:
        return NoCounterexampleFound(
            claim_description=claim_description,
            points_tested=0,
        )
    return sampled_counterexample_search(
        claim, domain, seed, budget, claim_description
    )
