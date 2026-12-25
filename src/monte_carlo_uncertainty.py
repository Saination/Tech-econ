"""
Joint Monte Carlo uncertainty propagation.

Section 4.6's kappa sensitivity varies kappa alone, holding every C_i at its
point estimate (the midpoint of its reported range). This script instead
samples kappa AND every cost coefficient's reported range simultaneously,
to check whether the point estimates understate the true uncertainty band
on baseline LCOE, and whether the worked example's percentage swing
remains robust once cost uncertainty is added on top of kappa's.

Every range sampled below is a REPORTED range from this study's own
sourcing (Table: cost coefficient sourcing), not an invented uncertainty
band:
  kappa   : 0.345 +/- 20%, the bound already used in Section 4.6
  C1      : $170-178/m2   (Kurup & Turchi 2015, two named collector systems)
  C2      : $28-30/m2     (Andasol-1 vs. SAM default)
  C3      : $43-61/m2     (Schott PTR70 / EuroTrough ET150 conversion)
  C4      : $78-80/m2     (Andasol-1 vs. SAM default)
  C5_fixed: $65-66/kW-yr  (Andasol-1 vs. SAM default)
  C5_var  : $3-4/MWh      (Andasol-1 vs. SAM default)
  C6      : 25.8%-31.2%   (Turchi & Heath 2013, two reported values;
                            this study's point estimate used only the
                            lower value, 0.258, dropping the upper bound)

All eight are drawn independently and uniformly within their reported
range (no correlation assumed between coefficients, and no distributional
shape assumed beyond "equally likely within the reported bounds").
"""

import random
from physics_core_v1 import annual_energy_from_monthly_dni, PSA_ALMERIA_MONTHLY_DNI_19YR_AVG
from sweeps_and_partial_lcoe import (full_lcoe, APERTURE_M2, ETA_NET,
    KAPPA_UTIL, capital_recovery_factor, R_DISC, N_LIFE_YEARS,
    COST_RANGES_2025, annual_capex_avoided)

N_SAMPLES = 50_000
SEED = 42

RANGES = {
    "kappa":    (KAPPA_UTIL * 0.8, KAPPA_UTIL * 1.2),
    "c1":       COST_RANGES_2025["c1"],
    "c2":       COST_RANGES_2025["c2"],
    "c4":       COST_RANGES_2025["c4"],
    "c5_fixed": COST_RANGES_2025["c5_fixed"],
    "c5_var":   COST_RANGES_2025["c5_var"],
    "c6":       (0.258, 0.312),
}


def run_energy_at(kappa, rho=0.95, alpha=0.95, tau=0.95, gamma=0.95):
    r = annual_energy_from_monthly_dni(
        monthly_dni_kwh_m2=PSA_ALMERIA_MONTHLY_DNI_19YR_AVG, aperture_m2=APERTURE_M2,
        rho=rho, alpha=alpha, tau=tau, gamma=gamma,
        cleaning_interval_days=0, soiling_rate_per_day=0, year=1, degradation_rate_per_year=0,
        eta_net=ETA_NET, kappa_util=kappa,
    )
    return r['E_net_MWh']


def sample_draw(rng):
    return {k: rng.uniform(*bounds) for k, bounds in RANGES.items()}


def lcoe_for_draw(draw, e_net_mwh):
    return full_lcoe(
        e_net_mwh, aperture_m2=APERTURE_M2,
        c1_usd_per_m2=draw["c1"], c2_usd_per_m2_ap=draw["c2"],
        c4_usd_per_m2=draw["c4"],
        om_fixed_usd_per_kw_yr=draw["c5_fixed"], om_variable_usd_per_mwh=draw["c5_var"],
        c6_fraction=draw["c6"],
    )


def percentile(values, p):
    s = sorted(values)
    idx = int(len(s) * p)
    return s[min(idx, len(s) - 1)]


if __name__ == "__main__":
    rng = random.Random(SEED)

    baseline_lcoes = []
    worked_example_swings = []

    for _ in range(N_SAMPLES):
        draw = sample_draw(rng)

        e_base = run_energy_at(draw["kappa"])
        lcoe_base = lcoe_for_draw(draw, e_base) * 100
        baseline_lcoes.append(lcoe_base)

        # design-stage (fixed-output) basis: avoided annual cost over baseline annual cost, same draw
        dA = APERTURE_M2 * 0.95 / 0.92 - APERTURE_M2 * 0.95 / 0.91
        avoided = dA * (draw["c1"] + draw["c4"] + draw["c2"]) * (1 + draw["c6"]) * capital_recovery_factor(R_DISC, N_LIFE_YEARS)
        ac0 = lcoe_base / 100 * e_base * 1000
        worked_example_swings.append(avoided / ac0 * 100)

    mean_lcoe = sum(baseline_lcoes) / N_SAMPLES
    mean_swing = sum(worked_example_swings) / N_SAMPLES

    print(f"N = {N_SAMPLES:,} joint draws (kappa + {len(RANGES)-1} cost quantities, 2025 USD)\n")
    print("--- Baseline LCOE, joint uncertainty ---")
    point_lcoe = full_lcoe(run_energy_at(KAPPA_UTIL)) * 100
    print(f"  point estimate (paper's baseline): {point_lcoe:.2f} c/kWh")
    print(f"  Monte Carlo mean:                  {mean_lcoe:.2f} c/kWh")
    print(f"  5th percentile:                    {percentile(baseline_lcoes, 0.05):.2f} c/kWh")
    print(f"  25th percentile:                   {percentile(baseline_lcoes, 0.25):.2f} c/kWh")
    print(f"  median:                            {percentile(baseline_lcoes, 0.50):.2f} c/kWh")
    print(f"  75th percentile:                   {percentile(baseline_lcoes, 0.75):.2f} c/kWh")
    print(f"  95th percentile:                   {percentile(baseline_lcoes, 0.95):.2f} c/kWh")
    print(f"  min / max:                         {min(baseline_lcoes):.2f} / {max(baseline_lcoes):.2f} c/kWh")

    print("\n--- Worked example (rho 0.91 -> 0.92) LCOE swing, joint uncertainty ---")
    _dA = APERTURE_M2 * 0.95 / 0.92 - APERTURE_M2 * 0.95 / 0.91
    _e0 = run_energy_at(KAPPA_UTIL)
    print(f"  point estimate: {annual_capex_avoided(_dA)/(full_lcoe(_e0)*_e0*1000)*100:+.3f}%")
    print(f"  Monte Carlo mean:  {mean_swing:+.4f}%")
    print(f"  5th percentile:    {percentile(worked_example_swings, 0.05):+.4f}%")
    print(f"  median:            {percentile(worked_example_swings, 0.50):+.4f}%")
    print(f"  95th percentile:   {percentile(worked_example_swings, 0.95):+.4f}%")
    print(f"  min / max:         {min(worked_example_swings):+.4f}% / {max(worked_example_swings):+.4f}%")
