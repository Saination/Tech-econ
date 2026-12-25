"""
Sensitivity of baseline LCOE and the rho worked example to kappa_util.

Reproduces the manuscript's kappa-sensitivity table (Table 6 / tab:kappa_sensitivity).
kappa_util (Section 3.2) was fit to a single reference plant (Kuraymat) and
carries real uncertainty, so this checks how much of this study's results
actually depend on its exact value.

Two things are varied together at each kappa level:
  - baseline LCOE (a direct, near-linear function of kappa)
  - the rho 0.91 -> 0.92 worked example's LCOE swing (a same-plant ratio,
    where kappa enters both the baseline and improved case identically)

Run directly: python kappa_sensitivity.py
"""

from physics_core_v1 import annual_energy_from_monthly_dni, PSA_ALMERIA_MONTHLY_DNI_19YR_AVG
from sweeps_and_partial_lcoe import (annual_capex_avoided, full_lcoe, APERTURE_M2, ETA_NET, KAPPA_UTIL,
    ANDASOL1_REAL_LCOE_C_PER_KWH_2025)

ANDASOL1_REAL_LCOE_CENTS_PER_KWH = ANDASOL1_REAL_LCOE_C_PER_KWH_2025  # converted to 2025 USD

# The percentage changes to kappa to test. Edit this list to explore a
# different range or resolution.
KAPPA_PCT_CHANGES = [-20, -10, 0, 10, 20]


def run_energy_at_kappa(kappa, rho=0.95, alpha=0.95, tau=0.95, gamma=0.95):
    """Same as step5's run_energy(), but with kappa_util as an explicit
    argument instead of the fixed project default, so it can be swept."""
    r = annual_energy_from_monthly_dni(
        monthly_dni_kwh_m2=PSA_ALMERIA_MONTHLY_DNI_19YR_AVG, aperture_m2=APERTURE_M2,
        rho=rho, alpha=alpha, tau=tau, gamma=gamma,
        cleaning_interval_days=0, soiling_rate_per_day=0, year=1, degradation_rate_per_year=0,
        eta_net=ETA_NET, kappa_util=kappa,
    )
    return r['E_net_MWh']


def kappa_sensitivity_table(pct_changes=KAPPA_PCT_CHANGES, kappa_fitted=KAPPA_UTIL):
    rows = []
    for pct in pct_changes:
        kappa = kappa_fitted * (1 + pct / 100)

        e_base = run_energy_at_kappa(kappa)
        lcoe_base = full_lcoe(e_base) * 100  # c/kWh

        e_91 = run_energy_at_kappa(kappa, rho=0.91)
        e_92 = run_energy_at_kappa(kappa, rho=0.92)
        lcoe_91 = full_lcoe(e_91) * 100
        lcoe_92 = full_lcoe(e_92) * 100
        fixed_aperture_swing = (lcoe_92 / lcoe_91 - 1) * 100
        # design-stage (fixed-output) basis: avoided annual cost over baseline annual cost
        avoided = annual_capex_avoided(APERTURE_M2 * 0.95 / 0.92 - APERTURE_M2 * 0.95 / 0.91)
        worked_example_swing = avoided / (full_lcoe(e_base) * e_base * 1000) * 100

        vs_andasol1 = lcoe_base / ANDASOL1_REAL_LCOE_CENTS_PER_KWH * 100

        rows.append({
            "pct_change": pct, "kappa": kappa, "baseline_lcoe": lcoe_base,
            "vs_andasol1_pct": vs_andasol1, "worked_example_swing_pct": worked_example_swing,
            "worked_example_swing_fixed_aperture_pct": fixed_aperture_swing,
        })
    return rows


if __name__ == "__main__":
    print(f"{'kappa change':>13}{'kappa':>10}{'LCOE (c/kWh)':>15}{'vs Andasol-1':>15}{'worked-ex swing':>18}")
    for row in kappa_sensitivity_table():
        label = "0% (fitted)" if row["pct_change"] == 0 else f"{row['pct_change']:+d}%"
        print(f"{label:>13}{row['kappa']:>10.3f}{row['baseline_lcoe']:>15.2f}"
              f"{row['vs_andasol1_pct']:>14.1f}%{row['worked_example_swing_pct']:>17.3f}%")
