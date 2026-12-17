# CEP:FILE: prn_core/causal/discovery.py
# CEP:WHAT: Greedy causal discovery over a declared edge candidate set (design.md sections 67.1 and 67.2): the exact conditional-independence test on the enumerated joint (decidable only when every conditioning stratum has positive mass), the greedy pruning loop that removes a candidate edge exactly when its endpoints are conditionally independent given the other accepted parents of the target, and the final verification pass that re-tests every orderable candidate (kept edges must be dependent, pruned candidates must be independent) against the final parent sets while order-rejected candidates are reported as rejected and never re-tested, returning the discovered DAG or the insufficient status.
# CEP:WHY: design.md section 67.2 lists causal discovery as a required capability and section 67.1 forbids claiming structure the tests do not license; every kept edge is tested dependent, every removed edge is tested independent, and any undecidable test or any final-pass contradiction demotes the result to insufficient so a DAG is never claimed without the tests that support it.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: variable_position raises KeyError for undeclared candidate names (a loud caller error); a candidate whose source does not precede its target in the causal order is reported as rejected, never discovered, and is excluded from the final verification pass so an order-rejected candidate never demotes an otherwise fully supported DAG; any undecidable test or any final-pass contradiction returns the insufficient status with its reason.
# CEP:ASSUMES: models passed validate_scm; the enumerated joint is the model's induced joint; the declared candidate set is the search space, so pairs outside it are never tested.
# CEP:COST: each test is one pass over the enumerated joint per conditioning stratum; the greedy loop runs at most one pruning pass per removed edge; exact Fraction arithmetic, no sampling.
# CEP:EVIDENCE: tests/test_causal.py::test_discovery_recovers_chain, test_discovery_backwards_candidate_rejected, and test_discovery_insufficient_never_claims.
# CEP:SECURITY: no untrusted input; models are constructed by first-party code and tests.

"""Greedy causal discovery by exact conditional-independence tests (design.md 67.2)."""

from fractions import Fraction
from itertools import product
from typing import NamedTuple

from prn_core.causal.scm import joint_distribution
from prn_core.causal.scm import variable_position

# Zero mass accumulator of the stratum kernel.
K_ZERO_MASS: Fraction = Fraction(0)

# Independence verdict of a decidable test.
K_VERDICT_INDEPENDENT: str = "independent"

# Dependence verdict of a decidable test.
K_VERDICT_DEPENDENT: str = "dependent"

# Verdict of a test whose conditioning stratum has zero mass.
K_VERDICT_UNDECIDABLE: str = "undecidable"

# Discovery status: every test was decidable and consistent with the final DAG.
K_STATUS_DISCOVERED: str = "discovered"

# Discovery status: the tests do not license a DAG.
K_STATUS_INSUFFICIENT: str = "insufficient"


class CITestResult(NamedTuple):
    # CEP:WHAT: One conditional-independence test record: the source and target names, the conditioning names, the verdict (independent, dependent, or undecidable), and a detail string naming the deciding stratum.
    # CEP:WHY: design.md section 67.2 requires discovery decisions to rest on exact tests; returning every test with its verdict keeps the discovery trace auditable decision by decision instead of a bare edge list.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; data only.
    # CEP:ASSUMES: the verdict is one of the three declared verdict constants.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_causal.py::test_discovery_recovers_chain.
    # CEP:SECURITY: no untrusted input.
    source: str
    target: str
    given: tuple
    verdict: str
    detail: str


class DiscoveryResult(NamedTuple):
    # CEP:WHAT: The greedy discovery result: the status (discovered or insufficient), the discovered edges (a DAG over the model's causal order), every conditional-independence test executed, the candidates rejected as not orderable, and the reason string of the status.
    # CEP:WHY: design.md section 67.1 forbids claiming discovery without the tests; the result carries the tests and the reason so a caller can verify every edge decision before trusting the DAG.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; data only.
    # CEP:ASSUMES: the edges are strictly forward in the model's causal order.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_causal.py::test_discovery_recovers_chain.
    # CEP:SECURITY: no untrusted input.
    status: str
    edges: tuple
    tests: tuple
    rejected: tuple
    reason: str


# CEP:ID: CS-317
# CEP:WHAT: The exact conditional-independence test on the enumerated joint: the source is independent of the target given the conditioning names exactly when, for every conditioning stratum of positive mass, the conditional joint mass of each value pair equals the product of the two conditional marginals over that stratum; a coupling found at any positive stratum decides dependence outright, and a stratum of zero mass blocks the independence claim with the undecidable verdict.
# CEP:WHY: design.md section 67.2 requires discovery decisions to rest on exact conditional-independence tests over enumerated joints; the verdict is exact rational equality over the full domains of both variables, so the greedy loop never mistakes a sampling approximation or a missed value pair for independence.
# CEP:STATUS: complete
# CEP:FAILURE: the undecidable verdict is returned (never an exception) when a conditioning stratum has zero mass and no positive stratum couples the values, because a zero-mass stratum supports no conditional statement and independence cannot be verified on it.
# CEP:ASSUMES: joint rows enumerate the induced joint aligned with names; the domains tuple aligns with names; source, target, and conditioning names are declared.
# CEP:COST: one pass over the enumerated joint per conditioning stratum, with one exact comparison per value pair.
# CEP:EVIDENCE: tests/test_causal.py::test_discovery_insufficient_never_claims.
# CEP:SECURITY: no untrusted input.
def conditional_independence(joint_rows, names, domains, source, target, given):
    positions = {name: index for index, name in enumerate(names)}
    source_position = positions[source]
    target_position = positions[target]
    given_positions = tuple(positions[name] for name in given)
    given_domains = tuple(domains[position] for position in given_positions)
    coupled = False
    undecidable = False
    detail = ""
    for stratum in product(*(range(size) for size in given_domains)):
        stratum_mass = K_ZERO_MASS
        pair_masses = {}
        source_masses = {}
        target_masses = {}
        for assignment, mass in joint_rows:
            matches = all(
                assignment[given_positions[slot]] == stratum[slot]
                for slot in range(len(stratum))
            )
            if not matches:
                continue
            stratum_mass = stratum_mass + mass
            pair = (assignment[source_position], assignment[target_position])
            pair_masses[pair] = pair_masses.get(pair, K_ZERO_MASS) + mass
            source_value = assignment[source_position]
            source_masses[source_value] = (
                source_masses.get(source_value, K_ZERO_MASS) + mass
            )
            target_value = assignment[target_position]
            target_masses[target_value] = (
                target_masses.get(target_value, K_ZERO_MASS) + mass
            )
        if stratum_mass == K_ZERO_MASS:
            undecidable = True
            detail = "conditioning stratum " + str(stratum) + " has zero mass"
            continue
        coupled = any_pair_couples(
            domains[source_position],
            domains[target_position],
            pair_masses,
            source_masses,
            target_masses,
            stratum_mass,
        )
        if coupled:
            detail = "conditioning stratum " + str(stratum) + " couples the values"
            break
    if coupled:
        return CITestResult(
            source=source,
            target=target,
            given=tuple(given),
            verdict=K_VERDICT_DEPENDENT,
            detail=detail,
        )
    if undecidable:
        return CITestResult(
            source=source,
            target=target,
            given=tuple(given),
            verdict=K_VERDICT_UNDECIDABLE,
            detail=detail,
        )
    return CITestResult(
        source=source,
        target=target,
        given=tuple(given),
        verdict=K_VERDICT_INDEPENDENT,
        detail="every conditioning stratum factorizes",
    )


# CEP:WHAT: The exact factorization check of one conditioning stratum: some value pair couples the variables exactly when its conditional joint mass differs from the product of the two conditional marginals.
# CEP:WHY: The independence verdict of one stratum reduces to this one comparison over the full domains of both variables, including value pairs of zero joint mass, so a pair that never occurs jointly is still tested against its positive marginals.
# CEP:STATUS: complete
# CEP:FAILURE: none; the comparison is exact rational equality.
# CEP:ASSUMES: the stratum mass is positive (checked by the caller before the call).
# CEP:COST: the product of the two variable domain sizes.
# CEP:EVIDENCE: tests/test_causal.py::test_discovery_recovers_chain.
# CEP:SECURITY: no untrusted input.
def any_pair_couples(source_domain, target_domain, pair_masses, source_masses, target_masses, stratum_mass):
    for source_value in range(source_domain):
        for target_value in range(target_domain):
            joint_mass = pair_masses.get((source_value, target_value), K_ZERO_MASS)
            source_mass = source_masses.get(source_value, K_ZERO_MASS)
            target_mass = target_masses.get(target_value, K_ZERO_MASS)
            if joint_mass * stratum_mass != source_mass * target_mass:
                return True
    return False


# CEP:ID: CS-318
# CEP:WHAT: Greedy causal discovery over the declared edge candidate set: every orderable candidate starts accepted, the pruning loop removes an edge exactly when an exact conditional-independence test separates its endpoints given the other accepted parents of the target, and the final verification pass re-tests only the orderable candidates against the final parent sets (a kept edge must be tested dependent and a pruned candidate independent; order-rejected candidates are reported as rejected and never re-tested); the result is the discovered DAG when every test is decidable and consistent, and the insufficient status with its reason otherwise.
# CEP:WHY: design.md section 67.2 requires causal discovery and section 67.1 forbids claiming discovery the tests do not license; the final verification pass catches pruning decisions the joint contradicts (for example under deterministic variables), so the discovered status is claimed only when every kept edge is tested dependent and every pruned candidate is tested independent over the final graph, while an order-rejected candidate is a statement about the declared causal order rather than about the joint and therefore never re-enters the consistency check.
# CEP:STATUS: complete
# CEP:FAILURE: candidates whose source does not precede their target in the causal order are reported as rejected, never discovered; any undecidable test or any final-pass contradiction returns the insufficient status with its reason instead of a DAG.
# CEP:ASSUMES: models passed validate_scm; the candidate set declares the search space; pairs outside it are never tested.
# CEP:COST: the pruning loop runs at most one pass per removed edge, each pass testing every accepted edge once; the final pass tests every orderable candidate once.
# CEP:EVIDENCE: tests/test_causal.py::test_discovery_recovers_chain, test_discovery_backwards_candidate_rejected, and test_discovery_insufficient_never_claims.
# CEP:SECURITY: no untrusted input.
def greedy_discovery(scm, candidates):
    names = [variable.name for variable in scm.variables]
    domains = tuple(variable.domain for variable in scm.variables)
    joint = joint_distribution(scm)
    orderable = []
    rejected = []
    for source, target in candidates:
        if variable_position(scm, source) < variable_position(scm, target):
            orderable.append((source, target))
        else:
            rejected.append((source, target))
    accepted = list(orderable)
    tests = []
    undecidable = False
    changed = True
    while changed:
        changed = False
        for edge in tuple(accepted):
            others = tuple(
                sorted(
                    name
                    for (name, target) in accepted
                    if target == edge[1] and name != edge[0]
                )
            )
            test = conditional_independence(joint, names, domains, edge[0], edge[1], others)
            tests.append(test)
            if test.verdict == K_VERDICT_UNDECIDABLE:
                undecidable = True
            elif test.verdict == K_VERDICT_INDEPENDENT:
                accepted.remove(edge)
                changed = True
    consistent = True
    for source, target in orderable:
        others = tuple(
            sorted(
                name
                for (name, other_target) in accepted
                if other_target == target and name != source
            )
        )
        test = conditional_independence(joint, names, domains, source, target, others)
        tests.append(test)
        if test.verdict == K_VERDICT_UNDECIDABLE:
            undecidable = True
        elif (source, target) in accepted and test.verdict != K_VERDICT_DEPENDENT:
            consistent = False
        elif (source, target) not in accepted and test.verdict != K_VERDICT_INDEPENDENT:
            consistent = False
    reasons = []
    if undecidable:
        reasons.append("an undecidable test")
    if not consistent:
        reasons.append("a pruning decision the joint contradicts")
    if reasons:
        status = K_STATUS_INSUFFICIENT
        reason = "; ".join(reasons)
    else:
        status = K_STATUS_DISCOVERED
        reason = "every candidate decision is backed by a decidable test"
    return DiscoveryResult(
        status=status,
        edges=tuple(sorted(accepted)),
        tests=tuple(tests),
        rejected=tuple(rejected),
        reason=reason,
    )
