"""Checks that the key numbers of the paper are reproduced. Run after run_all.py:  python check_results.py"""
import os, re, sys
sys.path.insert(0, "src")
from sweeps_and_partial_lcoe import (run_energy, full_lcoe, annual_capex_avoided, APERTURE_M2, ETA_NET, KAPPA_UTIL,
                                           ANDASOL1_REAL_LCOE_C_PER_KWH_2025, annual_cleaning_cost)
from physics_core_v1 import (annual_energy_from_monthly_dni, PSA_ALMERIA_MONTHLY_DNI_2010, PSA_ALMERIA_MONTHLY_DNI_2019)
FAILS = []
def check(name, value, expected, tol):
    ok = abs(value - expected) <= tol
    print(f"{'PASS' if ok else 'FAIL'}  {name:<52}{value:>16,.4f}  (paper {expected:,}, tolerance {tol})")
    if not ok: FAILS.append(name)
E0 = run_energy(); L0 = full_lcoe(E0) * 100; AC0 = L0 / 100 * E0 * 1000
check("baseline net energy, MWh/yr", E0, 118909, 1)
check("baseline LCOE, c/kWh (2025 USD)", L0, 23.89, 0.01)
check("Andasol-1 LCOE in 2025 USD, c/kWh", ANDASOL1_REAL_LCOE_C_PER_KWH_2025, 47.46, 0.01)
check("plausibility ratio, %", L0 / ANDASOL1_REAL_LCOE_C_PER_KWH_2025 * 100, 50.3, 0.05)
avoided = -annual_capex_avoided(APERTURE_M2 * 0.95 / 0.92 - APERTURE_M2 * 0.95 / 0.91)
check("worked example, avoided cost USD/yr", avoided, 255456, 5)
check("worked example, aperture saving m2", APERTURE_M2 * (0.95 / 0.91 - 0.95 / 0.92), 5789, 1)
check("worked example, saving as % of annual cost", avoided / AC0 * 100, 0.90, 0.005)
check("ratio check, El Ydrissi model LCOE change, %", (1 / (1 - 0.1244) - 1) * 100, 14.21, 0.005)
def cl(d):
    e = run_energy(cleaning_interval_days=d, soiling_rate_per_day=0.003)
    return (full_lcoe(e) * e * 1000 + annual_cleaning_cost(d)) / (e * 1000) * 100
check("cleaning optimum, days (flat between 10 and 12)", min(range(2, 31), key=cl), 11, 0)
def site(prof):
    return annual_energy_from_monthly_dni(monthly_dni_kwh_m2=prof, aperture_m2=APERTURE_M2, rho=.95, alpha=.95, tau=.95, gamma=.95,
        cleaning_interval_days=0, soiling_rate_per_day=0, year=1, degradation_rate_per_year=0, eta_net=ETA_NET, kappa_util=KAPPA_UTIL)["E_net_MWh"]
s10, s19 = site(PSA_ALMERIA_MONTHLY_DNI_2010), site(PSA_ALMERIA_MONTHLY_DNI_2019)
check("site swing, net energy, %", (s19 / s10 - 1) * 100, 12.94, 0.005)
check("site swing, LCOE, %", (full_lcoe(s19) / full_lcoe(s10) - 1) * 100, -11.21, 0.005)
if os.path.exists("results/monte_carlo_uncertainty.txt"):
    t = open("results/monte_carlo_uncertainty.txt").read()
    check("Monte Carlo 5th percentile LCOE, c/kWh", float(re.search(r"5th percentile:\s+([\d.]+)", t).group(1)), 20.67, 0.01)
    check("Monte Carlo maximum LCOE, c/kWh", float(re.search(r"min / max:\s+[\d.]+ / ([\d.]+)", t).group(1)), 30.99, 0.01)
print("\nAll checks passed." if not FAILS else f"\n{len(FAILS)} check(s) failed: {FAILS}")
sys.exit(1 if FAILS else 0)
