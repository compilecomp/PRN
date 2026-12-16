# CEP:FILE: benchmarks/run_structured_suite.py
# CEP:WHAT: The PRN-Structured benchmark gate (design.md section 45): random tree and cyclic factor-graph families, a sparse-versus-dense contrast sharing its base instances, exact partition and marginal agreement against an independent variable-elimination reference, and the structural-uncertainty model-averaging mixture of two candidate structures, each reported as per-problem rows with independent plain-NumPy references and a non-zero exit on any breached tolerance.
# CEP:WHY: design.md section 45 defines the PRN-Structured suite (sparse and dense graphs, trees and cyclic graphs, variable elimination, structural uncertainty) and section 46.2 mandates independent references (a deliberately naive enumeration and a deliberately different elimination algorithm; never prn_core itself as ground truth); section 44 forbids a single combined score.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: exits non-zero if any declared tolerance is breached (the gate is evidence, not decoration); a malformed generated graph raises from the build_model validation airlock and fails the run loudly.
# CEP:ASSUMES: enumerable binary instances sized for the O(2^n) reference; deterministic seeded generation only.
# CEP:COST: O(2^n) reference enumeration per instance plus the exact-core queries; sized for n at most 6 by the named family constants.
# CEP:EVIDENCE: CI benchmark job (ci.yml) and the printed gate report.
# CEP:SECURITY: no untrusted input; deterministic generation only.

"""PRN-Structured benchmark gate: trees, cycles, variable elimination, structure mixtures."""

import itertools
import sys

import numpy as np

from benchmarks.suite_rows import outcome
from prn_core.evaluation.metrics import kl_divergence
from prn_core.evaluation.metrics import marginal_error
from prn_core.evaluation.metrics import total_variation
from prn_core.models.prn import build_model
from prn_core.models.prn import query_marginals
from prn_core.models.prn import query_partition

# Binary domain size of every generated instance.
K_BINARY_DOMAIN: int = 2

# Instance sizes of the tree and cyclic families (bounded for the reference enumeration).
K_FAMILY_VARIABLE_COUNTS: tuple = (5, 6)

# Seeds per size (fixed for reproducibility).
K_FAMILY_SEEDS: tuple = (211, 212)

# Table entry floor so no generated factor row is degenerate.
K_TABLE_FLOOR: float = 0.05

# Number of parents sampled per tree node (a spanning tree links each node to exactly one earlier variable).
K_TREE_PARENT_COUNT: int = 1

# Extra cross-link count of the dense family (non-tree pairs creating cycles).
K_EXTRA_PAIR_COUNT: int = 2

# Gate tolerances: enumeration-agreement rows and the partition rows.
K_MARGINAL_TOLERANCE: float = 1e-5
K_PARTITION_TOLERANCE: float = 1e-4

# Prior weights of the two candidate structures of the structural-uncertainty mixture.
K_STRUCTURE_PRIOR_FIRST: float = 0.6
K_STRUCTURE_PRIOR_SECOND: float = 0.4

# Structure-uncertainty instance size (four binary variables).
K_STRUCTURE_VARIABLE_COUNT: int = 4

# Unary prior of the root A of the chain structure.
K_STRUCTURE_CHAIN_ROOT_PRIOR: tuple = (0.65, 0.35)

# Pairwise CPT tables of the chain structure (B given A, C given B, D given C), rows over the parent value.
K_STRUCTURE_CHAIN_PAIRWISE: tuple = (((0.6, 0.4), (0.3, 0.7)), ((0.55, 0.45), (0.2, 0.8)), ((0.7, 0.3), (0.45, 0.55)))

# Unary priors of the two collider parents A and B.
K_STRUCTURE_COLLIDER_PARENT_PRIOR: tuple = (0.5, 0.5)

# Joint CPT of the collider node C given (A, B): rows over A x B in binary order.
K_STRUCTURE_COLLIDER_JOINT: tuple = (((0.9, 0.1), (0.4, 0.6)), ((0.75, 0.25), (0.15, 0.85)))

# Child CPT of D given C in the collider structure, rows over the C value.
K_STRUCTURE_D_GIVEN_C: tuple = ((0.35, 0.65), (0.7, 0.3))

# Variable indices of the structure-uncertainty problem beyond the allowed literals 0 and 1.
K_STRUCTURE_VAR_C: int = 2
K_STRUCTURE_VAR_D: int = 3

# Index of the C-given-D pairwise table (the third chain CPT) in its declared tuple.
K_STRUCTURE_PAIR_CD_INDEX: int = 2


# CEP:WHAT: Draws a positive random potential table of the declared shape with a fixed RandomState, normalized to total mass one.
# CEP:WHY: The generated factors must be non-degenerate so every reference marginal stays well-defined; the floor constant names the minimum entry and the normalization keeps total mass one.
# CEP:STATUS: complete
# CEP:FAILURE: none; deterministic given the state.
# CEP:ASSUMES: rng is an np.random.RandomState.
# CEP:COST: linear in the table size.
# CEP:EVIDENCE: this suite's rows.
# CEP:SECURITY: deterministic generation.
def random_table(rng, shape):
    raw = rng.uniform(K_TABLE_FLOOR, 1.0 - K_TABLE_FLOOR, size=shape)
    return raw / raw.sum()


# CEP:ID: CS-190
# CEP:WHAT: Generates a random tree-structured instance: one unary factor per variable plus one pairwise factor linking each variable to a random earlier variable (a spanning tree by construction) with positive random tables.
# CEP:WHY: design.md section 45 requires tree instances; linking each node to one earlier variable guarantees acyclicity, and the exact-core marginals on these trees against the enumeration reference are the tree-inference evidence the suite reports.
# CEP:STATUS: complete
# CEP:FAILURE: none; deterministic given the seed.
# CEP:ASSUMES: binary domains; NumPy RandomState.
# CEP:COST: linear in the variable count.
# CEP:EVIDENCE: the tree rows of this gate's report and tests/test_structured_suite.py.
# CEP:SECURITY: deterministic generation.
def random_tree_factors(seed, variable_count):
    rng = np.random.RandomState(seed)
    factors = []
    for variable in range(variable_count):
        factors.append(([variable], random_table(rng, (K_BINARY_DOMAIN,))))
    for variable in range(K_TREE_PARENT_COUNT, variable_count):
        parent = int(rng.randint(0, variable))
        factors.append(
            (
                [parent, variable],
                random_table(rng, (K_BINARY_DOMAIN, K_BINARY_DOMAIN)),
            )
        )
    return factors


# CEP:ID: CS-191
# CEP:WHAT: Generates a dense cyclic instance: the same seed's spanning-tree instance plus two extra pairwise factors between randomly chosen variable pairs, creating cycles in the factor graph.
# CEP:WHY: design.md section 45 requires cyclic graphs and a sparse-versus-dense contrast; the two extra non-tree pairs guarantee cycles while staying enumerable, and reusing the tree seed makes the dense instance the sparse instance plus links, so the two families share their base.
# CEP:STATUS: complete
# CEP:FAILURE: none; deterministic given the seed.
# CEP:ASSUMES: binary domains; variable count of at least three so a distinct pair exists.
# CEP:COST: constant extra tables.
# CEP:EVIDENCE: the cyclic and dense rows of this gate's report.
# CEP:SECURITY: deterministic generation.
def random_dense_factors(seed, variable_count):
    rng = np.random.RandomState(seed)
    factors = list(random_tree_factors(seed, variable_count))
    for _ in range(K_EXTRA_PAIR_COUNT):
        first = int(rng.randint(0, variable_count))
        second = int(rng.randint(0, variable_count))
        if second == first:
            second = (second + 1) % variable_count
        factors.append(
            (
                sorted((first, second)),
                random_table(rng, (K_BINARY_DOMAIN, K_BINARY_DOMAIN)),
            )
        )
    return factors


# CEP:ID: CS-192
# CEP:WHAT: INDEPENDENT reference marginals and partition of one instance: plain NumPy enumeration over every mixed-radix assignment with running weight products, accumulating per-variable masses, with no prn_core code involved.
# CEP:WHY: design.md section 46.2 forbids PRN validating itself against its own output; this deliberately naive loop implementation is the ground truth for the tree, cyclic, and mixture rows.
# CEP:STATUS: complete
# CEP:FAILURE: none; exact enumeration.
# CEP:ASSUMES: factors are (scope list, NumPy table) pairs whose axis order matches the scope order.
# CEP:COST: O(2^n) per instance.
# CEP:EVIDENCE: tests/test_structured_suite.py::test_reference_agrees_with_prn_on_trees.
# CEP:SECURITY: deterministic.
def reference_marginals_and_partition(variable_count, factors):
    joint = np.zeros((K_BINARY_DOMAIN ** variable_count,), dtype=np.float64)
    for assignment_index in range(K_BINARY_DOMAIN ** variable_count):
        bits = [
            (assignment_index >> shift) & 1 for shift in range(variable_count)
        ]
        weight = 1.0
        for scope, table in factors:
            row_index = 0
            for variable in scope:
                row_index = row_index * K_BINARY_DOMAIN + bits[variable]
            weight = weight * table.flat[row_index]
        joint[assignment_index] = weight
    partition = float(joint.sum())
    marginals = []
    for variable in range(variable_count):
        column = np.array(
            [
                (assignment_index >> variable) & 1
                for assignment_index in range(K_BINARY_DOMAIN ** variable_count)
            ],
            dtype=np.int64,
        )
        mass = np.zeros((K_BINARY_DOMAIN,), dtype=np.float64)
        np.add.at(mass, column, joint)
        marginals.append(mass / mass.sum())
    return marginals, partition


# CEP:ID: CS-193
# CEP:WHAT: INDEPENDENT variable-elimination reference in plain NumPy: for each eliminated variable, gathers the factors whose scope touches it, multiplies them on the union scope by explicit mixed-radix cell arithmetic, sums the eliminated axis out, and replaces the gathered factors with the reduced one.
# CEP:WHY: design.md section 45 lists variable elimination as a PRN-Structured task; this reference is a deliberately different algorithm from the exact core's full enumeration, so the partition and marginal agreement rows compare two independent computation paths (46.2).
# CEP:STATUS: complete
# CEP:FAILURE: a variable touched by no factor is skipped silently by the continue branch (documented); eliminating every variable leaves a scalar-only working set the caller never requests.
# CEP:ASSUMES: factors are (scope list, NumPy table) pairs over binary domains with scope order matching table axes.
# CEP:COST: one union-scope table product and one summation per eliminated variable.
# CEP:EVIDENCE: the variable-elimination rows of this gate's report.
# CEP:SECURITY: deterministic.
def reference_variable_elimination(factors, eliminate_order):
    working = [(list(scope), np.asarray(table)) for scope, table in factors]
    for variable in eliminate_order:
        touching = [f for f in working if variable in f[0]]
        resting = [f for f in working if variable not in f[0]]
        if not touching:
            continue
        union_scope = []
        for scope, _ in touching:
            for one in scope:
                if one not in union_scope:
                    union_scope.append(one)
        cells = itertools.product(
            range(K_BINARY_DOMAIN), repeat=len(union_scope)
        )
        reduced = np.zeros(
            [K_BINARY_DOMAIN for _ in union_scope if _ != variable],
            dtype=np.float64,
        )
        kept_variables = [one for one in union_scope if one != variable]
        for cell in cells:
            value = 1.0
            for scope, table in touching:
                flat_index = 0
                for one in scope:
                    flat_index = (
                        flat_index * K_BINARY_DOMAIN
                        + cell[union_scope.index(one)]
                    )
                value = value * table.flat[flat_index]
            kept_cell = tuple(
                cell[union_scope.index(one)] for one in kept_variables
            )
            reduced[kept_cell] = reduced[kept_cell] + value
        working = resting + [(kept_variables, reduced)]
    return working


# CEP:ID: CS-194
# CEP:WHAT: The reference partition and kept-variable marginal by the elimination path: eliminates every variable except the kept one, multiplies the remaining factors by the same cell arithmetic, and normalizes the kept table.
# CEP:WHY: The PRN partition and marginal agreement rows need ground truth computed by an algorithm different from enumeration; sum-product elimination with the mixed-radix gather is that path in plain NumPy with no prn_core code.
# CEP:STATUS: complete
# CEP:FAILURE: an empty remaining-factor list would index out of range; the caller always keeps exactly one variable.
# CEP:ASSUMES: binary instances whose factors cover the full variable set.
# CEP:COST: one elimination pass plus one final product.
# CEP:EVIDENCE: the variable-elimination rows of this gate's report.
# CEP:SECURITY: deterministic.
def reference_elimination_query(variable_count, factors, keep):
    eliminate_order = [
        variable
        for variable in range(variable_count)
        if variable != keep
    ]
    remaining = reference_variable_elimination(factors, eliminate_order)
    final_scope = remaining[0][0]
    cells = itertools.product(
        range(K_BINARY_DOMAIN), repeat=len(final_scope)
    )
    final = np.zeros(
        [K_BINARY_DOMAIN for _ in final_scope], dtype=np.float64
    )
    for cell in cells:
        value = 1.0
        for scope, table in remaining:
            flat_index = 0
            for one in scope:
                flat_index = (
                    flat_index * K_BINARY_DOMAIN
                    + cell[final_scope.index(one)]
                )
            value = value * table.flat[flat_index]
        final[cell] = value
    partition = float(final.sum())
    return final / partition, partition


# CEP:ID: CS-195
# CEP:WHAT: The structural-uncertainty problem constants: two candidate structures over four binary variables (the chain A to B to C to D and the collider A to C from B with D a child of C), each as a (scope, table) factor list.
# CEP:WHY: design.md section 45 requires structural uncertainty; Bayesian model averaging over two declared structures with fixed priors is the honest v0-scope instance: the gate builds and queries both structures through the exact core and mixes the marginals with the prior weights, while the independent reference enumerates both structures and mixes the same way.
# CEP:STATUS: complete
# CEP:FAILURE: none; both structures have positive mass by construction.
# CEP:ASSUMES: binary variables; the declared CPT constants above.
# CEP:COST: two exact-core queries and one reference enumeration per structure.
# CEP:EVIDENCE: the structural-uncertainty rows of this gate's report and tests/test_structured_suite.py.
# CEP:SECURITY: deterministic.
def structural_uncertainty_problem():
    chain_factors = [
        ([0], np.asarray(K_STRUCTURE_CHAIN_ROOT_PRIOR)),
        ([0, 1], np.asarray(K_STRUCTURE_CHAIN_PAIRWISE[0])),
        ([1, K_STRUCTURE_VAR_C], np.asarray(K_STRUCTURE_CHAIN_PAIRWISE[1])),
        ([K_STRUCTURE_VAR_C, K_STRUCTURE_VAR_D], np.asarray(K_STRUCTURE_CHAIN_PAIRWISE[K_STRUCTURE_PAIR_CD_INDEX])),
    ]
    collider_factors = [
        ([0], np.asarray(K_STRUCTURE_COLLIDER_PARENT_PRIOR)),
        ([1], np.asarray(K_STRUCTURE_COLLIDER_PARENT_PRIOR)),
        (
            [0, 1, K_STRUCTURE_VAR_C],
            np.asarray(K_STRUCTURE_COLLIDER_JOINT),
        ),
        ([K_STRUCTURE_VAR_C, K_STRUCTURE_VAR_D], np.asarray(K_STRUCTURE_D_GIVEN_C)),
    ]
    return chain_factors, collider_factors


# CEP:ID: CS-196
# CEP:WHAT: Runs the full PRN-Structured gate: tree-family, cyclic-family, variable-elimination, and structural-uncertainty rows, each printed with metric, tolerance, and detail, with the per-family summary counts and the breached-row verdict.
# CEP:WHY: design.md section 44 forbids a combined score and section 45 defines this suite's coverage; the gate driver wires every family into rows with declared tolerances and returns the failure count for the exit contract.
# CEP:STATUS: complete
# CEP:FAILURE: returns the number of breached rows; the caller exits non-zero on a positive count.
# CEP:ASSUMES: the exact core and the reference enumeration agree on well-formed instances.
# CEP:COST: the sum of the family costs, bounded by the reference enumeration.
# CEP:EVIDENCE: the printed gate report of this run and CI.
# CEP:SECURITY: no untrusted input; deterministic.
def run_structured_suite():
    summaries = []
    for name, generator in (
        ("tree", random_tree_factors),
        ("cyclic", random_dense_factors),
    ):
        rows = []
        for variable_count in K_FAMILY_VARIABLE_COUNTS:
            for seed in K_FAMILY_SEEDS:
                factors = generator(seed, variable_count)
                reference, _ = reference_marginals_and_partition(
                    variable_count, factors
                )
                graph = build_model(
                    [K_BINARY_DOMAIN] * variable_count, factors
                )
                prn = query_marginals(graph)
                worst_error = 0.0
                worst_kl = 0.0
                worst_tv = 0.0
                for variable in range(variable_count):
                    worst_error = max(
                        worst_error,
                        float(marginal_error(reference[variable], prn[variable])),
                    )
                    worst_kl = max(
                        worst_kl,
                        float(kl_divergence(reference[variable], prn[variable])),
                    )
                    worst_tv = max(
                        worst_tv,
                        float(total_variation(reference[variable], prn[variable])),
                    )
                rows.append(
                    outcome(
                        f"{name}_n{variable_count}_seed{seed}_marginal_error",
                        worst_error,
                        K_MARGINAL_TOLERANCE,
                        f"worst over {variable_count} variables",
                    )
                )
                rows.append(
                    outcome(
                        f"{name}_n{variable_count}_seed{seed}_kl",
                        worst_kl,
                        K_MARGINAL_TOLERANCE,
                        "worst KL over variables",
                    )
                )
                rows.append(
                    outcome(
                        f"{name}_n{variable_count}_seed{seed}_tv",
                        worst_tv,
                        K_MARGINAL_TOLERANCE,
                        "worst TV over variables",
                    )
                )
        summaries.append((f"PRN-Structured {name} families", rows))

    elimination_rows = []
    for seed in K_FAMILY_SEEDS:
        variable_count = K_FAMILY_VARIABLE_COUNTS[0]
        factors = random_dense_factors(seed, variable_count)
        keep = variable_count - 1
        reference_marginal, reference_partition = (
            reference_elimination_query(variable_count, factors, keep)
        )
        graph = build_model(
            [K_BINARY_DOMAIN] * variable_count, factors
        )
        prn_partition = float(query_partition(graph))
        prn = query_marginals(graph)
        log_gap = abs(
            float(np.log(prn_partition)) - float(np.log(reference_partition))
        )
        marginal_gap = float(marginal_error(reference_marginal, prn[keep]))
        elimination_rows.append(
            outcome(
                f"variable_elimination_partition_seed{seed}",
                log_gap,
                K_PARTITION_TOLERANCE,
                f"prn logZ {float(np.log(prn_partition)):.6f} "
                f"reference logZ {float(np.log(reference_partition)):.6f}",
            )
        )
        elimination_rows.append(
            outcome(
                f"variable_elimination_marginal_seed{seed}",
                marginal_gap,
                K_MARGINAL_TOLERANCE,
                "kept-variable marginal of the elimination path",
            )
        )
    summaries.append(("PRN-Structured variable elimination", elimination_rows))

    chain_factors, collider_factors = structural_uncertainty_problem()
    chain_reference, _ = reference_marginals_and_partition(
        K_STRUCTURE_VARIABLE_COUNT, chain_factors
    )
    collider_reference, _ = reference_marginals_and_partition(
        K_STRUCTURE_VARIABLE_COUNT, collider_factors
    )
    mixture_reference = [
        K_STRUCTURE_PRIOR_FIRST * chain
        + K_STRUCTURE_PRIOR_SECOND * collider
        for chain, collider in zip(chain_reference, collider_reference)
    ]
    chain_graph = build_model(
        [K_BINARY_DOMAIN] * K_STRUCTURE_VARIABLE_COUNT, chain_factors
    )
    collider_graph = build_model(
        [K_BINARY_DOMAIN] * K_STRUCTURE_VARIABLE_COUNT, collider_factors
    )
    chain_marginals = query_marginals(chain_graph)
    collider_marginals = query_marginals(collider_graph)
    mixture_prn = [
        K_STRUCTURE_PRIOR_FIRST * chain
        + K_STRUCTURE_PRIOR_SECOND * collider
        for chain, collider in zip(chain_marginals, collider_marginals)
    ]
    mixture_rows = []
    worst_mixture_error = 0.0
    worst_mixture_tv = 0.0
    for variable in range(K_STRUCTURE_VARIABLE_COUNT):
        worst_mixture_error = max(
            worst_mixture_error,
            float(
                marginal_error(
                    mixture_reference[variable], mixture_prn[variable]
                )
            ),
        )
        worst_mixture_tv = max(
            worst_mixture_tv,
            float(
                total_variation(
                    mixture_reference[variable], mixture_prn[variable]
                )
            ),
        )
    mixture_rows.append(
        outcome(
            "structural_uncertainty_marginal_error",
            worst_mixture_error,
            K_MARGINAL_TOLERANCE,
            f"chain prior {K_STRUCTURE_PRIOR_FIRST}, collider prior {K_STRUCTURE_PRIOR_SECOND}",
        )
    )
    mixture_rows.append(
        outcome(
            "structural_uncertainty_tv",
            worst_mixture_tv,
            K_MARGINAL_TOLERANCE,
            "mixture marginal TV, worst over variables",
        )
    )
    summaries.append(("PRN-Structured structural uncertainty", mixture_rows))

    print("[PRN-Structured]")
    failed_rows = 0
    for _, rows in summaries:
        for row in rows:
            marker = "PASS" if row.passed else "FAIL"
            print(
                f"  {row.problem}: metric={row.metric:.6g} "
                f"tolerance={row.tolerance:.6g} {marker}"
            )
            print(f"    {row.detail}")
            if not row.passed:
                failed_rows += 1
    print("[PRN-Structured summary]")
    for name, rows in summaries:
        passed_count = len([row for row in rows if row.passed])
        failed_count = len(rows) - passed_count
        print(
            f"  {name}: problems={len(rows)} passed={passed_count} "
            f"failed={failed_count}"
        )
    return failed_rows


if __name__ == "__main__":
    exit_code = run_structured_suite()
    if exit_code > 0:
        print(f"STRUCTURED GATE FAILED: {exit_code} breached rows")
        sys.exit(1)
    print("structured gate passed: all declared tolerances held")
