"""
Results that were previously computed only in session snippets.

  A. Material-choice example (C7): polymer film vs. silvered glass.
  B. Profit view (Equation for Profit) at the sourced day-ahead price.
  C. Scenario table that separates the two changes made in v2:
       (1) conversion of every cost to constant 2025 USD, and
       (2) removal of C3 from CAPEX (receiver already inside C1).

All dollar values are constant 2025 USD.
"""

from price_year import to_2025
from sweeps_and_partial_lcoe import (
    run_energy, full_lcoe, capital_recovery_factor, R_DISC, N_LIFE_YEARS, APERTURE_M2,
    C6_INDIRECTS_FRACTION, PRICE_YEAR, ANDASOL1_REAL_LCOE_C_PER_KWH_NOMINAL,
    ANDASOL1_REAL_LCOE_C_PER_KWH_2025)

CRF = capital_recovery_factor(R_DISC, N_LIFE_YEARS)
E0 = run_energy()
LCOE0 = full_lcoe(E0)                       # USD/kWh
AC0 = LCOE0 * E0 * 1000                     # USD/yr

# ---------------- A. material choice ----------------
POLYMER_RAW, GLASS_RAW_LOW, GLASS_RAW_HIGH = 18.84, 42.0, 45.0     # $/m2, 2010 USD
polymer = to_2025(POLYMER_RAW, PRICE_YEAR["C7"])
glass = to_2025((GLASS_RAW_LOW + GLASS_RAW_HIGH) / 2, PRICE_YEAR["C7"])
delta = glass - polymer
d_capex = delta * APERTURE_M2 * (1 + C6_INDIRECTS_FRACTION)
d_annual = d_capex * CRF
lcoe_glass = LCOE0 + d_annual / (E0 * 1000)

print("A. Material choice (C7), constant 2025 USD")
print(f"   polymer film   : ${polymer:.2f}/m2   (reported ${POLYMER_RAW}/m2, {PRICE_YEAR['C7']} USD)")
print(f"   silvered glass : ${to_2025(GLASS_RAW_LOW, PRICE_YEAR['C7']):.2f}-{to_2025(GLASS_RAW_HIGH, PRICE_YEAR['C7']):.2f}/m2  (midpoint ${glass:.2f})")
print(f"   delta          : ${delta:.2f}/m2")
print(f"   annualized cost difference: ${d_annual:,.0f}/yr")
print(f"   LCOE change    : {LCOE0*100:.2f} -> {lcoe_glass*100:.2f} c/kWh ({(lcoe_glass/LCOE0-1)*100:+.2f}%)\n")

# ---------------- B. profit view ----------------
P_E_USD_PER_MWH = 65.29 * 1.1300   # EUR 65.29/MWh (REE 2025 average) at the ECB 2025 annual-average rate, USD per EUR 1.1300
revenue = E0 * P_E_USD_PER_MWH
profit = revenue - AC0
print("B. Profit view at the sourced day-ahead price (2025)")
print(f"   baseline E_net: {E0:,.0f} MWh/yr, annual cost: ${AC0:,.0f}/yr")
print(f"   revenue: ${revenue:,.0f}/yr, profit: ${profit:,.0f}/yr\n")

# ---------------- C. scenario table ----------------
def scenario(label, to25, c3_in):
    f = (lambda v, y: to_2025(v, y)) if to25 else (lambda v, y: v)
    c1 = f(174.0, 2015); c2 = f(29.0, 2006); c4 = f(79.0, 2006)
    om_f = f(65.5, 2006); om_v = f(3.5, 2006)
    c3 = (f(52.0, 2015) if c3_in else 0.0)   # earlier C3 value, price year not recorded (2015 used)
    lc = full_lcoe(E0, c1_usd_per_m2=c1, c2_usd_per_m2_ap=c2, extra_direct_usd_per_m2_ap=c3,
                   c4_usd_per_m2=c4, om_fixed_usd_per_kw_yr=om_f, om_variable_usd_per_mwh=om_v) * 100
    bench = ANDASOL1_REAL_LCOE_C_PER_KWH_2025 if to25 else ANDASOL1_REAL_LCOE_C_PER_KWH_NOMINAL
    A91 = APERTURE_M2 * 0.95 / 0.91; A92 = APERTURE_M2 * 0.95 / 0.92
    per_m2 = c1 + c3 + c4 + c2
    avoided = (A91 - A92) * per_m2 * (1 + C6_INDIRECTS_FRACTION) * CRF
    print(f"   {label:<46}{lc:>8.2f}{lc/bench*100:>10.1f}%{avoided:>14,.0f}")

print("C. Scenarios (baseline LCOE c/kWh, ratio to Andasol-1, reflectivity example $/yr)")
print(f"   {'':<46}{'LCOE':>8}{'ratio':>11}{'avoided':>14}")
scenario("S0 legacy: nominal mixed years, C3 in CAPEX", False, True)
scenario("S1 nominal mixed years, C3 removed", False, False)
scenario("S2 constant 2025 USD, C3 in CAPEX (double count)", True, True)
scenario("S3 constant 2025 USD, C3 removed  [v2 default]", True, False)

# ---------------- D. site climate (sunniest / average / cloudiest year) ----------------
from physics_core_v1 import annual_energy_from_monthly_dni, PSA_ALMERIA_MONTHLY_DNI_19YR_AVG
from sweeps_and_partial_lcoe import ETA_NET, KAPPA_UTIL
from physics_core_v1 import PSA_ALMERIA_MONTHLY_DNI_2019, PSA_ALMERIA_MONTHLY_DNI_2010
DATA_2019 = PSA_ALMERIA_MONTHLY_DNI_2019
DATA_2010 = PSA_ALMERIA_MONTHLY_DNI_2010
print("\nD. Site climate sensitivity (constant 2025 USD)")
rows = []
for label, prof in [("2010 cloudiest", DATA_2010), ("19-yr average", PSA_ALMERIA_MONTHLY_DNI_19YR_AVG), ("2019 sunniest", DATA_2019)]:
    r = annual_energy_from_monthly_dni(monthly_dni_kwh_m2=prof, aperture_m2=APERTURE_M2, rho=0.95, alpha=0.95,
        tau=0.95, gamma=0.95, cleaning_interval_days=0, soiling_rate_per_day=0, year=1,
        degradation_rate_per_year=0, eta_net=ETA_NET, kappa_util=KAPPA_UTIL)
    e = r["E_net_MWh"]; rows.append((label, e, full_lcoe(e) * 100))
    print(f"   {label:<16} E_net {e:>9,.0f} MWh/yr   LCOE {full_lcoe(e)*100:6.2f} c/kWh")
print(f"   swing: E_net {(rows[2][1]/rows[0][1]-1)*100:+.2f}%, LCOE {(rows[2][2]/rows[0][2]-1)*100:+.2f}%")


# ---------------- E. sensitivity to the assumed price year of the Andasol-1 case-study inputs ----------------
# C2, C4, C5 and the 29.72 c/kWh benchmark all come from the same case study.
# The case study labels its total installed cost 2006$. This table shows how
# much the result depends on that assumption (benchmark shifts with the inputs).
print("\nE. Price year of the Andasol-1 inputs and benchmark (C1 stays 2015 USD)")
print(f"   {'year':<6}{'LCOE c/kWh':>12}{'benchmark':>12}{'ratio':>9}{'avoided $/yr':>15}")
for y in (2006, 2010, 2013):
    c1 = to_2025(174.0, 2015); c2 = to_2025(29.0, y); c4 = to_2025(79.0, y)
    om_f = to_2025(65.5, y); om_v = to_2025(3.5, y)
    lc = full_lcoe(E0, c1_usd_per_m2=c1, c2_usd_per_m2_ap=c2, c4_usd_per_m2=c4,
                   om_fixed_usd_per_kw_yr=om_f, om_variable_usd_per_mwh=om_v) * 100
    bench = to_2025(ANDASOL1_REAL_LCOE_C_PER_KWH_NOMINAL, y)
    A91 = APERTURE_M2 * 0.95 / 0.91; A92 = APERTURE_M2 * 0.95 / 0.92
    avoided = (A91 - A92) * (c1 + c4 + c2) * (1 + C6_INDIRECTS_FRACTION) * CRF
    print(f"   {y:<6}{lc:>12.2f}{bench:>12.2f}{lc/bench*100:>8.1f}%{avoided:>15,.0f}")

# ---------------- F. cleaning cost basis: weekly (sourced) vs. monthly (earlier assumption) ----------------
from sweeps_and_partial_lcoe import annual_cleaning_cost, CLEANING_COST_USD_PER_M2_PER_MONTH
def cleaning_old_monthly_basis(d):
    # earlier assumption: $0.10 per wash at a 30-day reference
    return to_2025(0.10, PRICE_YEAR["CLEANING"]) * (365 / 30) * (30 / d) * APERTURE_M2

def lcoe_with_cleaning(d, cost_fn):
    e = run_energy(cleaning_interval_days=d, soiling_rate_per_day=0.003)
    return (full_lcoe(e) * e * 1000 + cost_fn(d)) / (e * 1000) * 100, full_lcoe(e) * 100, cost_fn(d)

print("\nF. Cleaning interval, LCOE with cleaning (constant 2025 USD)")
print(f"   {'days':<6}{'energy only':>13}{'weekly basis':>14}{'cost $/yr':>13}{'old monthly basis':>19}")
for d in (5, 10, 15, 20, 25, 30):
    w, eo, wc = lcoe_with_cleaning(d, annual_cleaning_cost)
    o, _, _ = lcoe_with_cleaning(d, cleaning_old_monthly_basis)
    print(f"   {d:<6}{eo:>13.2f}{w:>14.2f}{wc:>13,.0f}{o:>19.2f}")
grid = list(range(2, 31))
best_w = min(grid, key=lambda d: lcoe_with_cleaning(d, annual_cleaning_cost)[0])
best_o = min(grid, key=lambda d: lcoe_with_cleaning(d, cleaning_old_monthly_basis)[0])
print(f"   optimum interval (2-30 day grid): weekly basis {best_w} days, old monthly basis {best_o} days")
