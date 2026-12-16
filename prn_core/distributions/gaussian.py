# CEP:FILE: prn_core/distributions/gaussian.py
# CEP:WHAT: Gaussian-family kernels of the PRN continuous core: information-form potentials (one unary prior potential per node and one pairwise coupling potential per chain edge), the combine and Schur-marginalize message kernels, forward-backward chain marginalization to exact per-node (mean, variance), the closed-form normal log density, mixture-component posteriors, and Gaussian scale-mixture moments for the heavy-tailed (Student-t) family.
# CEP:WHY: design.md section 45 lists Gaussian graphical models, nonlinear latent-variable models, multimodal distributions, and heavy-tailed distributions as the PRN-Continuous suite; the information-form kernels are the continuous analogue of the discrete sum-product chain kernels in prn_core/inference/message_passing.py: combining two information potentials mirrors multiplying two messages over a shared variable and the Schur-complement elimination mirrors summing a variable out, so the whole chain admits the same two-sweep exact schedule.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: information_pair_marginalize divides by the eliminated node's precision and yields inf or NaN when it is zero; chain_gaussian_marginals yields NaNs whenever a node's total precision is zero (an improper chain); every such value is returned as the NaN or inf it is and never silently clamped.
# CEP:ASSUMES: strictly positive variances and transition variances; chain-ordered lists (one unary potential per node, one pairwise precision per adjacent pair), matching the shape contract of the discrete chain kernels.
# CEP:COST: two chain-length sweeps of constant-size Schur eliminations (unrolled Python loops, jittable per chain shape); every other kernel is constant-size array algebra.
# CEP:EVIDENCE: tests/test_gaussian.py (hand closed forms) and benchmarks/run_continuous_suite.py (dense NumPy inverse and scipy.stats references).
# CEP:SECURITY: no untrusted input; no randomness anywhere.

"""Gaussian kernels: information-form chains, log densities, mixtures."""

from typing import NamedTuple

import jax
import jax.numpy as jnp

# Sign skeleton of the pairwise precision contribution: scaled by the
# inverse transition variance it is [[1, -1], [-1, 1]] on the pair
# (x_i, x_{i+1}), the precision form of the coupling term (x_{i+1} - x_i)
# squared over 2 s.
K_PAIRWISE_SKELETON = jnp.asarray([[1.0, -1.0], [-1.0, 1.0]], dtype=jnp.float32)

# The log of 2 pi, the normalization constant of the normal log density.
K_LOG_TWO_PI: jax.Array = jnp.log(2.0 * jnp.pi)

# The half factor of the normal log density exponent.
K_HALF: float = 0.5


class InformationPair(NamedTuple):
    # CEP:WHAT: One information-form Gaussian potential: the precision matrix and the information vector of the node set the potential covers.
    # CEP:WHY: Information form is closed under the chain message algebra (potential addition and Schur complements), so a single record type carries every kernel's input, message, and intermediate; the covered mean is h over precision whenever a moment is needed.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a data record.
    # CEP:ASSUMES: precision and h cover the same node set with matching shapes.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_gaussian.py.
    # CEP:SECURITY: no untrusted input.
    precision: jax.Array
    h: jax.Array


# CEP:WHAT: The information-form potential of one Gaussian prior node N(mean, variance): precision 1/variance and information mean/variance.
# CEP:WHY: The unary prior is the continuous counterpart of the discrete unary factor table; keeping it in information form lets the chain sweeps combine it with messages by pure addition.
# CEP:STATUS: complete
# CEP:FAILURE: a zero or negative variance yields inf or NaN precision, which propagates loudly.
# CEP:ASSUMES: strictly positive variance.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_gaussian.py::test_chain_marginals_match_two_node_closed_form.
# CEP:SECURITY: no untrusted input.
def unary_information_potential(mean, variance):
    variance_value = jnp.asarray(variance, dtype=jnp.float32)
    return InformationPair(
        precision=1.0 / variance_value,
        h=jnp.asarray(mean, dtype=jnp.float32) / variance_value,
    )


# CEP:WHAT: The 2x2 precision contribution of one chain edge: [[1/s, -1/s], [-1/s, 1/s]] over the pair (x_i, x_{i+1}) where s is the transition variance, the precision form of the coupling term (x_{i+1} - x_i) squared over 2 s.
# CEP:WHY: The pairwise coupling is the continuous counterpart of the discrete pairwise factor table; its information vector is zero because the coupling penalizes disagreement, not location, and its precision is the scaled sign skeleton.
# CEP:STATUS: complete
# CEP:FAILURE: a zero or negative transition variance yields inf or NaN entries, which propagate loudly.
# CEP:ASSUMES: strictly positive transition variance.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_gaussian.py::test_chain_marginals_match_two_node_closed_form.
# CEP:SECURITY: no untrusted input.
def pairwise_information_potential(transition_variance):
    return K_PAIRWISE_SKELETON / jnp.asarray(
        transition_variance, dtype=jnp.float32
    )


# CEP:WHAT: Composes two information-form potentials over a shared variable: the sum of precisions and the sum of information vectors, the information-form counterpart of multiplying two Gaussian messages.
# CEP:WHY: Product-of-Gaussians is addition in information form, so combining a prior potential with an incoming message is one record of additions; this is the kernel the forward, backward, and marginal assembly steps share.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: both potentials cover the same node set with matching shapes.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_gaussian.py::test_chain_marginals_match_two_node_closed_form.
# CEP:SECURITY: no untrusted input.
def information_pair_combine(prior_potential, incoming):
    return InformationPair(
        precision=prior_potential.precision + incoming.precision,
        h=prior_potential.h + incoming.h,
    )


# CEP:WHAT: Marginalizes (sums) the first node out of a two-node information-form potential by the Schur complement, returning the kept second node's potential.
# CEP:WHY: Summing a variable out of a Gaussian is exactly the Schur elimination kept_precision = J_11 - J_10 J_00^-1 J_01 and kept_h = h_1 - J_10 h_0 / J_00; this is the continuous analogue of the discrete pairwise message sum, and the elimination kernel every chain sweep step calls.
# CEP:STATUS: complete
# CEP:FAILURE: division by a zero first-node precision yields inf or NaN, which propagates loudly.
# CEP:ASSUMES: precision is 2x2 and h has one entry per covered node.
# CEP:COST: constant-size algebra.
# CEP:EVIDENCE: tests/test_gaussian.py::test_chain_marginals_match_two_node_closed_form.
# CEP:SECURITY: no untrusted input.
def information_pair_marginalize(potential):
    shared_precision = potential.precision[0, 0]
    coupling = potential.precision[1, 0]
    kept_precision = potential.precision[1, 1] - (
        coupling * potential.precision[0, 1]
    ) / shared_precision
    kept_h = potential.h[1] - coupling * potential.h[0] / shared_precision
    return InformationPair(precision=kept_precision, h=kept_h)


# CEP:WHAT: Builds the two-node joint potential of a single-node potential placed in the first slot of a chain edge: information vector [h_node, 0] and the edge precision with the node's precision added to its first diagonal entry.
# CEP:WHY: The elimination kernel consumes one two-node record, so each sweep step must first place the accumulated node potential and the edge precision into that one record; placing the node in the first slot fixes the elimination direction (the first node is the one summed out).
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: node_potential covers exactly one node and pair_precision is 2x2 over that node and its neighbor.
# CEP:COST: constant-size array assembly.
# CEP:EVIDENCE: tests/test_gaussian.py::test_chain_marginals_match_two_node_closed_form.
# CEP:SECURITY: no untrusted input.
def pair_joint_potential(node_potential, pair_precision):
    h = jnp.stack([node_potential.h, jnp.zeros_like(node_potential.h)])
    precision = pair_precision.at[0, 0].add(node_potential.precision)
    return InformationPair(precision=precision, h=h)


# CEP:ID: CS-197
# CEP:WHAT: Pure forward information messages along a Gaussian chain: the first node's message is the trivial zero potential and each next node's message is the Schur elimination of the current node (its unary prior combined with the incoming message) out of the edge joint.
# CEP:WHY: The two-sweep exact schedule of the discrete chain kernels carries over unchanged: the forward message of node i carries exactly the information flowing from the strict left of the chain, so the marginal assembly can add unary, forward, and backward potentials; eliminating the combined left information through the edge joint keeps the sweep a chain of constant-size Schur complements.
# CEP:STATUS: complete
# CEP:FAILURE: an empty chain raises IndexError from the first unary access (the caller contract requires at least one node); zero precisions inside the sweep yield inf or NaN messages that propagate loudly.
# CEP:ASSUMES: one unary potential per node and one pairwise precision per adjacent pair, ordered along the chain.
# CEP:COST: one Schur elimination per edge (unrolled loop; jit per chain shape).
# CEP:EVIDENCE: tests/test_gaussian.py::test_chain_marginals_match_two_node_closed_form.
# CEP:SECURITY: no untrusted input.
def chain_forward_information(unary_potentials, pairwise_potentials):
    variable_count = len(unary_potentials)
    messages = [None] * variable_count
    incoming = InformationPair(
        precision=jnp.zeros_like(unary_potentials[0].precision),
        h=jnp.zeros_like(unary_potentials[0].h),
    )
    for index in range(variable_count):
        messages[index] = incoming
        if index < variable_count - 1:
            combined = information_pair_combine(
                unary_potentials[index], incoming
            )
            joint = pair_joint_potential(
                combined, pairwise_potentials[index]
            )
            incoming = information_pair_marginalize(joint)
    return messages


# CEP:ID: CS-198
# CEP:WHAT: Pure backward information messages along a Gaussian chain: the last node's message is the trivial zero potential and each previous node's message is the Schur elimination of the current node (its unary prior combined with the incoming right message) out of the edge joint taken in reversed node order.
# CEP:WHY: The backward sweep is the mirror of the forward one: reversing the edge precision places the accumulated right-side information in the first slot of the joint so the same elimination kernel sums the right node out; the pure message of node i then carries exactly the information flowing from the strict right of the chain.
# CEP:STATUS: complete
# CEP:FAILURE: an empty chain raises IndexError from the first unary access (the caller contract requires at least one node); zero precisions inside the sweep yield inf or NaN messages that propagate loudly.
# CEP:ASSUMES: one unary potential per node and one pairwise precision per adjacent pair, ordered along the chain.
# CEP:COST: one Schur elimination per edge (unrolled loop).
# CEP:EVIDENCE: tests/test_gaussian.py::test_chain_marginals_match_two_node_closed_form.
# CEP:SECURITY: no untrusted input.
def chain_backward_information(unary_potentials, pairwise_potentials):
    variable_count = len(unary_potentials)
    messages = [None] * variable_count
    incoming = InformationPair(
        precision=jnp.zeros_like(unary_potentials[0].precision),
        h=jnp.zeros_like(unary_potentials[0].h),
    )
    for index in reversed(range(variable_count)):
        messages[index] = incoming
        if index > 0:
            combined = information_pair_combine(
                unary_potentials[index], incoming
            )
            reversed_pair = jnp.flip(pairwise_potentials[index - 1])
            joint = pair_joint_potential(combined, reversed_pair)
            incoming = information_pair_marginalize(joint)
    return messages


# CEP:ID: CS-199
# CEP:WHAT: Exact per-node marginal means and variances of the whole Gaussian chain: the node's total potential is its unary prior combined with its pure forward and pure backward messages, and the marginal moments are h over precision and its reciprocal.
# CEP:WHY: The product of the unary potential with the two pure messages is the marginal numerator of each node (the continuous counterpart of the discrete chain marginal assembly), and information form turns that product into one addition and the moments into two divisions, so the chain's exact marginals come out of two sweeps plus per-node constant work.
# CEP:STATUS: complete
# CEP:FAILURE: a zero total precision at any node yields NaN moments (an improper chain); returned as is.
# CEP:ASSUMES: one unary potential per node, one pairwise precision per adjacent pair, all variances strictly positive.
# CEP:COST: two chain sweeps plus constant per-node assembly.
# CEP:EVIDENCE: tests/test_gaussian.py::test_chain_marginals_match_two_node_closed_form and benchmarks/run_continuous_suite.py (dense NumPy inverse reference).
# CEP:SECURITY: no untrusted input.
def chain_gaussian_marginals(unary_potentials, pairwise_potentials):
    forward = chain_forward_information(unary_potentials, pairwise_potentials)
    backward = chain_backward_information(unary_potentials, pairwise_potentials)
    means = []
    variances = []
    for index in range(len(unary_potentials)):
        left = information_pair_combine(
            unary_potentials[index], forward[index]
        )
        total = information_pair_combine(left, backward[index])
        means.append(total.h / total.precision)
        variances.append(1.0 / total.precision)
    return jnp.stack(means), jnp.stack(variances)


# CEP:WHAT: The closed-form normal log density of x under N(mean, variance): minus half of (log 2 pi plus log variance plus the squared deviation over variance).
# CEP:WHY: The nonlinear-latent benchmark builds its likelihood table from this kernel and the mixture posterior consumes its outputs as log component densities; the closed form keeps the kernel exact with no sampling and no numerical floor (the variance positivity is the caller contract, so no floor is applied).
# CEP:STATUS: complete
# CEP:FAILURE: a zero or negative variance yields inf or NaN, which propagates loudly; no floor is applied by design.
# CEP:ASSUMES: strictly positive variance; x, mean, variance broadcast against each other.
# CEP:COST: constant-size elementwise algebra.
# CEP:EVIDENCE: tests/test_gaussian.py::test_normal_log_density_matches_hand_value.
# CEP:SECURITY: no untrusted input.
def normal_log_density(x, mean, variance):
    x_value = jnp.asarray(x, dtype=jnp.float32)
    mean_value = jnp.asarray(mean, dtype=jnp.float32)
    variance_value = jnp.asarray(variance, dtype=jnp.float32)
    deviation = x_value - mean_value
    return -K_HALF * (
        K_LOG_TWO_PI
        + jnp.log(variance_value)
        + deviation * deviation / variance_value
    )


# CEP:WHAT: The normalized posterior over mixture components given their log densities at one observation and their prior weights: the softmax of log weights plus log densities.
# CEP:WHY: Bayes rule for a discrete mixture is exactly this softmax; the max subtraction keeps it numerically stable in log space, and the result is the multimodal-distribution posterior of the PRN-Continuous suite.
# CEP:STATUS: complete
# CEP:FAILURE: all-minus-infinity scores (every component density zero and every weight zero) yield NaNs; returned as is.
# CEP:ASSUMES: non-negative weights, at least one positive, aligned component lists.
# CEP:COST: constant-size elementwise algebra.
# CEP:EVIDENCE: tests/test_gaussian.py::test_mixture_posterior_sums_to_one_and_matches_hand_value.
# CEP:SECURITY: no untrusted input.
def mixture_component_posterior(log_component_densities, weights):
    scores = jnp.log(jnp.asarray(weights, dtype=jnp.float32)) + jnp.asarray(
        log_component_densities, dtype=jnp.float32
    )
    shifted = scores - jnp.max(scores)
    exponentials = jnp.exp(shifted)
    return exponentials / jnp.sum(exponentials)


# CEP:WHAT: The moments of a marginalized Gaussian scale mixture: the mean is the weighted mean of component means and the variance is the weighted second moment minus the squared mean (component variances plus the spread of component means).
# CEP:WHY: The Student-t family is a scale mixture of zero-mean Gaussians over inverse-scale components; the heavy-tailed PRN-Continuous problem discretizes that mixture onto a fixed grid, and these moments are the exact discretized answers the closed-form t variance is compared against.
# CEP:STATUS: complete
# CEP:FAILURE: weights not summing to one bias both moments; NaN inputs propagate loudly.
# CEP:ASSUMES: weights are non-negative and normalized, aligned component lists.
# CEP:COST: constant-size reductions.
# CEP:EVIDENCE: tests/test_gaussian.py::test_scale_mixture_moments_nonzero_means (the nonzero-mean hand value that pins the spread term) and benchmarks/run_continuous_suite.py (Student-t scale-mixture row).
# CEP:SECURITY: no untrusted input.
def scale_mixture_moments(weights, means, variances):
    weight_values = jnp.asarray(weights, dtype=jnp.float32)
    mean_values = jnp.asarray(means, dtype=jnp.float32)
    variance_values = jnp.asarray(variances, dtype=jnp.float32)
    mixture_mean = jnp.sum(weight_values * mean_values)
    second_moment = jnp.sum(
        weight_values * (variance_values + mean_values * mean_values)
    )
    return mixture_mean, second_moment - mixture_mean * mixture_mean
