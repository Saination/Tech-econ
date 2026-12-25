"""
Formal global sensitivity analysis (Sobol indices via Saltelli/Jansen
estimators), extending Step 5's one-at-a-time sweeps to simultaneous variation
of all parameters across their realistic ranges.

Uses this project's own validated physics core (sweeps_and_partial_lcoe.run_energy).

ESTIMATOR NOTE (v2): the first-order estimator is now centered on the output mean.
The earlier uncentered form suffered from cancellation noise because the mean output is
large compared with its spread, which made S_rho and S_alpha disagree (0.162 vs 0.127).

CONVERGENCE NOTE: the total-order (Jansen) estimator converges cleanly and
symmetrically (rho and alpha, which play identical mathematical roles at the
same range, converge to nearly equal ST_i). The first-order (Saltelli)
estimator is noisier for this multiplicative model structure - a known
property of the estimator, not a bug - and needs a larger N to stabilize.
Both are reported; ST_i (total-order) is the more reliable figure at
moderate N.
"""

import random
import time
from sweeps_and_partial_lcoe import run_energy

PARAMS = {
    "rho":   (0.90, 0.96),
    "alpha": (0.90, 0.96),   # same range as rho - symmetry check
    "tau":   (0.90, 0.97),
    "gamma": (0.90, 0.99),
    "cleaning_interval_days": (5, 30),
    "degradation_rate": (0.001, 0.003),
}
NAMES = list(PARAMS.keys())


def sample_matrix(n, rng):
    return [[rng.uniform(*PARAMS[name]) for name in NAMES] for _ in range(n)]


def eval_model(row):
    rho, alpha, tau, gamma, clean_days, degr = row
    return run_energy(rho=rho, alpha=alpha, tau=tau, gamma=gamma,
                       cleaning_interval_days=clean_days, soiling_rate_per_day=0.003,
                       year=10, degradation_rate_per_year=degr)


def sobol_indices(n=300_000, seed=42):
    rng = random.Random(seed)
    A = sample_matrix(n, rng)
    B = sample_matrix(n, rng)
    fA = [eval_model(row) for row in A]
    fB = [eval_model(row) for row in B]
    mean_f = sum(fA + fB) / (2 * n)
    var_f = sum((v - mean_f) ** 2 for v in (fA + fB)) / (2 * n)

    first_order, total_order = {}, {}
    for i, name in enumerate(NAMES):
        AB_i = [A[j][:i] + [B[j][i]] + A[j][i + 1:] for j in range(n)]
        fAB_i = [eval_model(row) for row in AB_i]
        S_i = sum((fB[j] - mean_f) * (fAB_i[j] - fA[j]) for j in range(n)) / n / var_f   # centered Saltelli 2010
        ST_i = sum((fA[j] - fAB_i[j]) ** 2 for j in range(n)) / (2 * n) / var_f
        first_order[name] = S_i
        total_order[name] = ST_i
    return first_order, total_order, var_f


if __name__ == "__main__":
    t0 = time.time()
    S, ST, var_f = sobol_indices(n=300_000)
    elapsed = time.time() - t0

    print(f"N=300,000, elapsed {elapsed:.1f}s, output variance {var_f:,.0f} (MWh/yr)^2\n")
    print(f"{'Parameter':<25}{'S_i':>10}{'ST_i':>10}")
    for name in NAMES:
        print(f"{name:<25}{S[name]:>10.4f}{ST[name]:>10.4f}")
    print(f"\nSum of S_i: {sum(S.values()):.4f}")
    print(f"Symmetry check (rho vs alpha): S_i diff={abs(S['rho']-S['alpha']):.4f}, "
          f"ST_i diff={abs(ST['rho']-ST['alpha']):.4f}")
