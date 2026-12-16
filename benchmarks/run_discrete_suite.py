# CEP:FILE: benchmarks/run_discrete_suite.py
# CEP:WHAT: The PRN-Discrete benchmark harness: generates random binary networks, computes PRN exact marginals and the independent reference marginals, and reports the worst marginal error, KL, and TV per network.
# CEP:WHY: design.md section 13 defines the PRN-Discrete suite and section 14 requires the five evaluation dimensions' first three (marginal error, KL, TV) to be reported per benchmark without collapsing into one score.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: exits non-zero if any marginal error exceeds the declared tolerance (the benchmark is a gate, not decoration).
# CEP:ASSUMES: enumerable binary networks.
# CEP:COST: O(2^n) per network.
# CEP:EVIDENCE: CI benchmark job (ci.yml) and the output artifact.
# CEP:SECURITY: deterministic generation only.

"""PRN-Discrete benchmark harness (exact marginals vs independent reference)."""

import sys

import jax.numpy as jnp
import numpy as np

from prn_core.evaluation.benchmarks import network_to_factor_tables
from prn_core.evaluation.benchmarks import random_binary_network
from prn_core.evaluation.benchmarks import reference_marginals
from prn_core.evaluation.metrics import kl_divergence
from prn_core.evaluation.metrics import marginal_error
from prn_core.evaluation.metrics import total_variation
from prn_core.models.prn import build_model
from prn_core.models.prn import query_marginals

# Benchmark network sizes (design.md: varying number of variables).
K_BENCH_VARIABLE_COUNTS: tuple = (5, 6, 7)

# Benchmark seeds per size (fixed for reproducibility).
K_BENCH_SEEDS: tuple = (2021, 2022, 2023)

# Gate tolerance on the marginal error against the independent reference.
K_BENCH_TOLERANCE: float = 1e-5


# CEP:ID: CS-001
# CEP:WHAT: Runs the benchmark matrix and prints per-network worst marginal error, KL, and TV; returns the worst error overall.
# CEP:WHY: The harness is the evidence artifact for the design.md evaluation protocol; separate metrics per network (no collapsed score).
# CEP:STATUS: complete
# CEP:FAILURE: reports and returns the worst error; the caller gates on the tolerance.
# CEP:ASSUMES: enumerable sizes.
# CEP:COST: O(2^n) per network.
# CEP:EVIDENCE: CI benchmark job.
# CEP:SECURITY: deterministic generation.
def run_suite():
    worst_overall = 0.0
    for variable_count in K_BENCH_VARIABLE_COUNTS:
        for seed in K_BENCH_SEEDS:
            network = random_binary_network(seed, variable_count)
            reference = reference_marginals(network, variable_count)
            graph = build_model(
                [2] * variable_count,
                network_to_factor_tables(network, variable_count),
            )
            prn = query_marginals(graph)
            worst_error = 0.0
            worst_kl = 0.0
            worst_tv = 0.0
            for variable in range(variable_count):
                reference_row = jnp.asarray(reference[variable])
                prn_row = prn[variable]
                worst_error = max(
                    worst_error, float(marginal_error(reference_row, prn_row))
                )
                worst_kl = max(
                    worst_kl, float(kl_divergence(reference_row, prn_row))
                )
                worst_tv = max(
                    worst_tv, float(total_variation(reference_row, prn_row))
                )
            print(
                f"n={variable_count} seed={seed} "
                f"marginal_error={worst_error:.3e} "
                f"kl={worst_kl:.3e} tv={worst_tv:.3e}"
            )
            worst_overall = max(worst_overall, worst_error)
    return worst_overall


if __name__ == "__main__":
    worst = run_suite()
    if worst > K_BENCH_TOLERANCE:
        print(f"BENCHMARK GATE FAILED: worst marginal error {worst}")
        sys.exit(1)
    print(f"benchmark gate passed: worst marginal error {worst}")
