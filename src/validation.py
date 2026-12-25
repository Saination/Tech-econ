"""
Consistency and plausibility checks.

1. Ratio check against El Ydrissi et al. (2020), Renewable Energy 161, 293-308. Measured mirror slope
   errors lower the optical efficiency to 65.4 % (a 12.44 % relative loss against ideal) and are reported
   to raise LCOE by 14.14 %. Cost is held fixed and only efficiency changes, so this tests the energy and
   LCOE arithmetic. It does not test any cost figure.
2. Plausibility check of the baseline LCOE against the 29.72 c/kWh (2006 USD) that the NREL SAM case study
   reports for Andasol-1, converted to 2025 USD. Andasol-1 includes storage, fossil backup and a power block,
   none of which is in this cost stack, so a ratio below 100 % is expected.
"""

from sweeps_and_partial_lcoe import (run_energy, partial_lcoe_c1_only, full_lcoe,
    ANDASOL1_REAL_LCOE_C_PER_KWH_NOMINAL, ANDASOL1_REAL_LCOE_C_PER_KWH_2025, PRICE_YEAR)

PUBLISHED_EFFICIENCY_DROP = 0.1244   # relative
PUBLISHED_LCOE_INCREASE = 0.1414     # relative
DEGRADED_ETA_OPT = 0.654             # reported experimental value

# Absolute-value validation, added after sourcing Andasol-1 real cost data.
# Andasol-1 real LCOE (2013 NREL SAM case study): 29.72 cents/kWh, real
# terms. Includes 7.5hr TES and 12% fossil backup, both outside this
# study's scope, so this is NOT a clean like-for-like check - it is the
# first absolute-value comparison available, where Step 6 previously had
# only a ratio-based check.

if __name__ == "__main__":
    eta_ideal = DEGRADED_ETA_OPT / (1 - PUBLISHED_EFFICIENCY_DROP)
    eta_degraded = DEGRADED_ETA_OPT

    # rho=alpha=tau=1 lets gamma alone carry the combined optical efficiency,
    # since eta_opt = rho*alpha*tau*gamma is a pure product
    e_ideal = run_energy(rho=1.0, alpha=1.0, tau=1.0, gamma=eta_ideal)
    e_degraded = run_energy(rho=1.0, alpha=1.0, tau=1.0, gamma=eta_degraded)

    lcoe_ideal = partial_lcoe_c1_only(e_ideal)
    lcoe_degraded = partial_lcoe_c1_only(e_degraded)
    pct_lcoe_change = (lcoe_degraded / lcoe_ideal - 1)

    print("--- Ratio-based validation (unchanged by cost-stack updates) ---")
    print(f"eta_opt: ideal={eta_ideal:.4f}, degraded={eta_degraded:.4f}")
    print(f"E_net: ideal={e_ideal:,.0f} MWh/yr, degraded={e_degraded:,.0f} MWh/yr")
    print(f"Partial LCOE: ideal={lcoe_ideal*100:.3f} c/kWh, degraded={lcoe_degraded*100:.3f} c/kWh")
    print(f"Our model LCOE increase: {pct_lcoe_change*100:.2f}%")
    print(f"Published LCOE increase: {PUBLISHED_LCOE_INCREASE*100:.2f}%")
    print(f"Difference: {abs(pct_lcoe_change*100 - PUBLISHED_LCOE_INCREASE*100):.2f} percentage points")

    print("\n--- Absolute-value validation (vs. Andasol-1), constant 2025 USD ---")
    baseline_e = run_energy()
    baseline_full_lcoe = full_lcoe(baseline_e) * 100
    bench_nom = ANDASOL1_REAL_LCOE_C_PER_KWH_NOMINAL
    bench_2025 = ANDASOL1_REAL_LCOE_C_PER_KWH_2025
    print(f"This model's baseline LCOE (2025 USD): {baseline_full_lcoe:.3f} c/kWh")
    print(f"Andasol-1 real LCOE as reported ({PRICE_YEAR['BENCHMARK']} USD): {bench_nom} c/kWh")
    print(f"Andasol-1 real LCOE converted to 2025 USD: {bench_2025:.2f} c/kWh")
    print(f"This model as % of Andasol-1 (like with like): {baseline_full_lcoe/bench_2025*100:.1f}%")
    print(f"(Wrong comparison, kept only as a trap check: {baseline_full_lcoe/bench_nom*100:.1f}%)")
    print("Andasol-1 includes TES and fossil backup, outside this study's scope,")
    print("so a ratio below 100% is expected.")
