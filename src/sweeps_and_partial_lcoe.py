"""
One-parameter-at-a-time sweeps, plus LCOE conversion (v2).

CHANGES IN v2 (co-author review, item 1, plus the C3 correction)

1. Every historical USD cost is converted to constant 2025 USD with the
   annual-average CPI-U before it is combined (see price_year.py). The
   price year of each source is recorded in PRICE_YEAR below.
2. The Andasol-1 benchmark LCOE is converted the same way, so the
   plausibility check compares like with like.
3. C3 is no longer a cost. C3 is the absorber-coating delta (role o, outside CAPEX,
   no sourced value). Kurup and Turchi (2015) include receivers inside the solar-field
   cost C1, so the earlier C3 term of $43-61/m2 counted the receiver twice and was
   deleted. A sourced role-o difference can be added through
   ROLE_O_EXTRA_DIRECT_USD_PER_M2_AP.

partial_lcoe_c1_only() - the C1-only lower bound used by Step 6's
ratio-based validation (cost cancels out of a same-plant ratio).

full_lcoe() - C1 (solar field, receiver included), C2 (site improvements),
C4 (HTF system), C5 (O&M), C6 (indirects). C7 (reflector material delta)
stays external to CAPEX by design.
"""

from physics_core_v1 import annual_energy_from_monthly_dni, PSA_ALMERIA_MONTHLY_DNI_19YR_AVG
from price_year import to_2025

# APERTURE_M2 set to Andasol-1's real, reported aperture area (510,120 m2),
# rather than an arbitrary round-number test aperture. This keeps every
# dollar figure in this project consistent with the same real plant used
# to source C1, C2, C4, C5, C6, the land ratio, and the absolute-value
# validation benchmark - a reviewer can cross-check any dollar figure
# against a real, named plant of the same scale. Previously used
# 1,000,000 m2 (~2x Andasol-1's real size), which inflated every
# annual-cost figure without being tied to anything real - corrected here.
APERTURE_M2 = 510_120
KAPPA_UTIL = 0.3451          # Step 3 calibration, see physics_core_v1.py
ETA_NET = 0.37
DNI_PROFILE = PSA_ALMERIA_MONTHLY_DNI_19YR_AVG

# Currency: all cost data in this project is sourced in USD (NREL/SAM
# lineage). A stated conversion to EUR is applied only at the point of
# reporting results (not to the underlying C_i), using a round current
# rate. This is a currency conversion of USD-sourced data, not
# independent EUR-native sourcing - re-sourcing every C_i from EUR-
# native data would be more rigorous but was not pursued given the
# strength of the existing USD/SAM lineage.
USD_TO_EUR_RATE = 0.87  # August 2026, mid-market rate, rounded

# ---------------------------------------------------------------------
# PRICE YEARS (dollar year of each source value). All values below are
# converted to constant 2025 USD with to_2025().
#   C1       : 2015  - stated in Kurup & Turchi (2015)
#   C2,C4,C5 : 2006  - ASSUMPTION. The Andasol-1 SAM case study states
#              "2006$" for the total installed cost. SAM builds that total
#              from these inputs, but the document does not state the year
#              for each input separately.
#   CLEANING : 2021  - publication year of Azouzoute et al. (2021). The
#              paper's own price year should be confirmed.
#   C7       : 2010  - publication year of the CSP Today article.
#   BENCHMARK: 2006  - the case study's real LCOE, same basis as above.
# ---------------------------------------------------------------------
PRICE_YEAR = {"C1": 2015, "C2": 2006, "C4": 2006, "C5": 2006,
              "CLEANING": 2021, "C7": 2010, "BENCHMARK": 2006}

# Reported (nominal) ranges, as sourced.
RAW_RANGES = {
    "C1": (170.0, 178.0),         # $/m2 aperture, SkyTrough to Ultimate Trough
    "C2": (28.0, 30.0),           # $/m2 of solar-field APERTURE (SAM prices site improvements per m2 of aperture), Andasol-1 vs. SAM default
    "C4": (78.0, 80.0),           # $/m2 aperture
    "C5_FIXED": (65.0, 66.0),     # $/kW-yr
    "C5_VAR": (3.0, 4.0),         # $/MWh
}

# Ranges in constant 2025 USD (used by the Monte Carlo in step10).
COST_RANGES_2025 = {
    "c1":       tuple(to_2025(v, PRICE_YEAR["C1"]) for v in RAW_RANGES["C1"]),
    "c2":       tuple(to_2025(v, PRICE_YEAR["C2"]) for v in RAW_RANGES["C2"]),
    "c4":       tuple(to_2025(v, PRICE_YEAR["C4"]) for v in RAW_RANGES["C4"]),
    "c5_fixed": tuple(to_2025(v, PRICE_YEAR["C5"]) for v in RAW_RANGES["C5_FIXED"]),
    "c5_var":   tuple(to_2025(v, PRICE_YEAR["C5"]) for v in RAW_RANGES["C5_VAR"]),
}
_mid = lambda r: (r[0] + r[1]) / 2

# C1 midpoint (Kurup & Turchi 2015). nu1 = 1 (reference case).
C1_MIDPOINT_USD_PER_M2 = _mid(COST_RANGES_2025["c1"])

# C2, C4, C5 from the NREL SAM Andasol-1 case study. SAM prices C2 (site improvements) per m2 of solar-field APERTURE.
C2_SITE_USD_PER_M2_AP = _mid(COST_RANGES_2025["c2"])
C4_HTF_USD_PER_M2_AP = _mid(COST_RANGES_2025["c4"])
C5_OM_FIXED_USD_PER_KW_YR = _mid(COST_RANGES_2025["c5_fixed"])
C5_OM_VARIABLE_USD_PER_MWH = _mid(COST_RANGES_2025["c5_var"])

# Role o (outside CAPEX): C3 (absorber-coating delta) and C7 (reflector-material
# delta). Neither enters the CAPEX equation. To add a sourced difference in
# $/m2 of aperture as a direct capital cost, set it here in constant 2025 USD.
ROLE_O_EXTRA_DIRECT_USD_PER_M2_AP = 0.0

# C6 indirects, sourced from Turchi & Heath (2013), SAM default.
C6_INDIRECTS_FRACTION = 0.258

# Cleaning cost, from Azouzoute et al. (2021), Energy 228, 120565. The paper
# reports $0.10/m2/month for manual CSP mirror washing and finds a SINGLE
# CLEANING PER WEEK to be the most profitable schedule. The $0.10/m2/month
# is therefore the cost of a weekly schedule. Cost is assumed to scale
# linearly with wash frequency for other intervals. The CSP plant in that
# study is a linear Fresnel plant, so applying its per-m2 cost to a
# parabolic trough field is an assumption (same mirror-washing operation).
CLEANING_COST_USD_PER_M2_PER_MONTH = to_2025(0.10, PRICE_YEAR["CLEANING"])  # 2025 USD
CLEANING_REFERENCE_INTERVAL_DAYS = 7    # weekly schedule

# Andasol-1 real LCOE (NREL SAM case study), real terms, 2006 USD. Converted
# to 2025 USD so that the plausibility check compares like with like.
ANDASOL1_REAL_LCOE_C_PER_KWH_NOMINAL = 29.72
ANDASOL1_REAL_LCOE_C_PER_KWH_2025 = to_2025(ANDASOL1_REAL_LCOE_C_PER_KWH_NOMINAL, PRICE_YEAR["BENCHMARK"])


# Aperture-to-capacity ratio, derived from Andasol-1's own real design
# (50 MW net / 510,120 m2 aperture), used ONLY to convert O&M's $/kW-yr
# basis into a figure usable without reintroducing an independent capacity
# rating - grounded in a real plant's ratio, not a new assumption.
ANDASOL1_APERTURE_M2 = 510_120
ANDASOL1_NET_CAPACITY_KW = 50_000
KW_PER_M2_APERTURE = ANDASOL1_NET_CAPACITY_KW / ANDASOL1_APERTURE_M2  # ~0.098

# Discount rate (r) and plant lifetime (N): standard literature assumptions,
# NOT sourced from a specific case - flagged explicitly, common in CSP LCOE
# studies (e.g. NREL/SAM defaults are in a similar range).
R_DISC = 0.07
N_LIFE_YEARS = 25


def capital_recovery_factor(r: float, n_years: int) -> float:
    """Standard CRF: annualizes a one-time capital cost over n_years at rate r."""
    return r * (1 + r) ** n_years / ((1 + r) ** n_years - 1)


def partial_lcoe_c1_only(e_net_mwh: float, c1_usd_per_m2: float = C1_MIDPOINT_USD_PER_M2,
                          aperture_m2: float = APERTURE_M2,
                          r: float = R_DISC, n_years: int = N_LIFE_YEARS) -> float:
    """
    ORIGINAL function. Returns PARTIAL LCOE in USD/kWh, using only C1
    (solar field). Kept for comparison - see module docstring.
    """
    crf = capital_recovery_factor(r, n_years)
    c1_annualized = c1_usd_per_m2 * aperture_m2 * crf
    return c1_annualized / (e_net_mwh * 1000)


def full_lcoe(e_net_mwh: float, aperture_m2: float = APERTURE_M2,
              c1_usd_per_m2: float = C1_MIDPOINT_USD_PER_M2,
              c2_usd_per_m2_ap: float = C2_SITE_USD_PER_M2_AP,
              extra_direct_usd_per_m2_ap: float = ROLE_O_EXTRA_DIRECT_USD_PER_M2_AP,
              c4_usd_per_m2: float = C4_HTF_USD_PER_M2_AP,
              om_fixed_usd_per_kw_yr: float = C5_OM_FIXED_USD_PER_KW_YR,
              om_variable_usd_per_mwh: float = C5_OM_VARIABLE_USD_PER_MWH,
              c6_fraction: float = C6_INDIRECTS_FRACTION,
              r: float = R_DISC, n_years: int = N_LIFE_YEARS) -> float:
    """
    Returns LCOE in constant 2025 USD/kWh, incorporating C1 (receiver
    included), C2, C4, C5, and C6. Role-o items enter only through extra_direct_usd_per_m2_ap.
    C7 is external to CAPEX by design.
    """
    crf = capital_recovery_factor(r, n_years)

    direct_capex = ((c1_usd_per_m2 * aperture_m2) + (c2_usd_per_m2_ap * aperture_m2)
                     + (extra_direct_usd_per_m2_ap * aperture_m2) + (c4_usd_per_m2 * aperture_m2))
    capex_with_indirects = direct_capex * (1 + c6_fraction)
    annualized_capex = capex_with_indirects * crf

    implied_capacity_kw = aperture_m2 * KW_PER_M2_APERTURE
    om_annual = (om_fixed_usd_per_kw_yr * implied_capacity_kw) + (om_variable_usd_per_mwh * e_net_mwh)

    total_annual_cost = annualized_capex + om_annual
    return total_annual_cost / (e_net_mwh * 1000)


def annual_cleaning_cost(cleaning_interval_days: float, aperture_m2: float = APERTURE_M2,
                          monthly_cost_at_reference: float = CLEANING_COST_USD_PER_M2_PER_MONTH,
                          reference_interval_days: float = CLEANING_REFERENCE_INTERVAL_DAYS) -> float:
    """
    Direct annual cost of mirror washing in USD/yr (constant 2025 USD).
    The sourced $/m2/month applies to a weekly schedule (reference interval
    7 days) and scales linearly with wash frequency. Kept outside
    full_lcoe()'s default cost stack, because the baseline case
    (cleaning_interval_days=0) is a zero-soiling reference.
    """
    annual_reference_cost_per_m2 = monthly_cost_at_reference * 12
    return annual_reference_cost_per_m2 * (reference_interval_days / cleaning_interval_days) * aperture_m2


def annual_capex_avoided(delta_A_ap: float) -> float:
    """Annualized CAPEX change for a change in aperture area (fixed-output
    framing). Field-related categories scale with aperture. C2 scales with
    land area (A_land = ratio x A_ap). C6 scales with the direct total.
    O&M and everything tied to the output target stay fixed."""
    crf = capital_recovery_factor(R_DISC, N_LIFE_YEARS)
    direct = delta_A_ap * (C1_MIDPOINT_USD_PER_M2 + ROLE_O_EXTRA_DIRECT_USD_PER_M2_AP + C4_HTF_USD_PER_M2_AP
                            + C2_SITE_USD_PER_M2_AP)
    return direct * (1 + C6_INDIRECTS_FRACTION) * crf


def run_energy(rho=0.95, alpha=0.95, tau=0.95, gamma=0.95,
               cleaning_interval_days=0, soiling_rate_per_day=0,
               year=1, degradation_rate_per_year=0) -> float:
    r = annual_energy_from_monthly_dni(
        monthly_dni_kwh_m2=DNI_PROFILE, aperture_m2=APERTURE_M2,
        rho=rho, alpha=alpha, tau=tau, gamma=gamma,
        cleaning_interval_days=cleaning_interval_days, soiling_rate_per_day=soiling_rate_per_day,
        year=year, degradation_rate_per_year=degradation_rate_per_year,
        eta_net=ETA_NET, kappa_util=KAPPA_UTIL,
    )
    return r['E_net_MWh']


if __name__ == "__main__":
    baseline_e = run_energy()
    baseline_lcoe = full_lcoe(baseline_e)
    print(f"Baseline E_net: {baseline_e:,.0f} MWh/yr")
    print(f"Baseline LCOE (full cost stack, 2025 USD): {baseline_lcoe*100:.3f} cents/kWh")
    print(f"Aperture used: {APERTURE_M2:,} m2 (matches Andasol-1's real aperture)\n")
    print("This reproduces Table 1 from the manuscript.\n")

    sweeps = {
        "rho":   [0.90, 0.92, 0.94, 0.95, 0.96],
        "alpha": [0.90, 0.92, 0.94, 0.95, 0.96],
        "tau":   [0.90, 0.92, 0.94, 0.95, 0.97],
        "gamma": [0.90, 0.93, 0.96, 0.95, 0.99],
    }
    for label, values in sweeps.items():
        print(f"--- {label} ---")
        baseline_eta = 0.95 ** 3 * 0.95  # placeholder, recomputed per-value below
        for v in values:
            kwargs = dict(rho=0.95, alpha=0.95, tau=0.95, gamma=0.95)
            kwargs[label] = v
            e = run_energy(**kwargs)
            lcoe = full_lcoe(e)
            pct_lcoe = (lcoe / baseline_lcoe - 1) * 100
            eta_new = 0.95 ** 3 * v
            eta_base = 0.95 ** 4
            A_new = APERTURE_M2 * (eta_base / eta_new)
            delta_A = A_new - APERTURE_M2
            delta_cost = annual_capex_avoided(delta_A)
            print(f"  {v:.2f}: E_net={e:,.0f} MWh  dE={(e/baseline_e-1)*100:+.2f}%  dLCOE(fixed aperture)={pct_lcoe:+.2f}%  "
                  f"dLCOE(fixed output)={delta_cost/(baseline_lcoe*baseline_e*1000)*100:+.2f}%  Dcost=${delta_cost:+,.0f}/yr")
        print()

    print("--- cleaning_interval_days (soiling rate 0.3%/day) ---")
    print("    Two effects shown: energy/CAPEX-avoided (as other rows), and the")
    print("    direct recurring cleaning cost itself (Azouzoute et al. 2021).")
    for days in [5, 10, 15, 20, 25, 30]:
        e = run_energy(cleaning_interval_days=days, soiling_rate_per_day=0.003)
        lcoe = full_lcoe(e)
        pct_lcoe = (lcoe / baseline_lcoe - 1) * 100
        A_new = APERTURE_M2 * (baseline_e / e)
        delta_cost = annual_capex_avoided(A_new - APERTURE_M2)
        clean_cost = annual_cleaning_cost(days)
        lcoe_with_clean = (lcoe * e * 1000 + clean_cost) / (e * 1000)
        pct_lcoe_with_clean = (lcoe_with_clean / baseline_lcoe - 1) * 100
        print(f"  {days:2d} days: E_net={e:,.0f} MWh  dE={(e/baseline_e-1)*100:+.2f}%  LCOE={lcoe*100:.3f} c/kWh ({pct_lcoe:+.2f}%)  "
              f"dLCOE(fixed output)={delta_cost/(baseline_lcoe*baseline_e*1000)*100:+.2f}%  Dcost(capex-avoided)=${delta_cost:+,.0f}/yr  "
              f"cleaning_cost=${clean_cost:,.0f}/yr  "
              f"LCOE_with_cleaning={lcoe_with_clean*100:.3f} c/kWh ({pct_lcoe_with_clean:+.2f}%)")
    print()

    print("--- degradation_rate_per_year (evaluated at year 10) ---")
    for rate in [0.001, 0.002, 0.003]:
        e = run_energy(year=10, degradation_rate_per_year=rate)
        lcoe = full_lcoe(e)
        pct_lcoe = (lcoe / baseline_lcoe - 1) * 100
        A_new = APERTURE_M2 * (baseline_e / e)
        delta_cost = annual_capex_avoided(A_new - APERTURE_M2)
        print(f"  {rate*100:.1f}%/yr: E_net={e:,.0f} MWh  dE={(e/baseline_e-1)*100:+.2f}%  LCOE={lcoe*100:.3f} c/kWh ({pct_lcoe:+.2f}%)  "
              f"dLCOE(fixed output)={delta_cost/(baseline_lcoe*baseline_e*1000)*100:+.2f}%  Dcost=${delta_cost:+,.0f}/yr")

    print("\n--- Worked example: rho 0.91 -> 0.92 (Section 4.4) ---")
    e_91 = run_energy(rho=0.91)
    e_92 = run_energy(rho=0.92)
    eta_91 = 0.95 ** 3 * 0.91
    eta_92 = 0.95 ** 3 * 0.92
    A_91 = APERTURE_M2 * (0.95 ** 4 / eta_91)
    A_92 = APERTURE_M2 * (0.95 ** 4 / eta_92)
    delta_cost_we = annual_capex_avoided(A_92 - A_91)
    lcoe_91 = full_lcoe(e_91)
    lcoe_92 = full_lcoe(e_92)
    print(f"  E_net: {e_91:,.0f} -> {e_92:,.0f} MWh/yr ({(e_92/e_91-1)*100:+.2f}%)")
    print(f"  LCOE: {lcoe_91*100:.3f} -> {lcoe_92*100:.3f} c/kWh ({(lcoe_92/lcoe_91-1)*100:+.2f}%)")
    print(f"  Annual cost avoided: ${delta_cost_we:+,.0f}/yr = {-delta_cost_we/(baseline_lcoe*baseline_e*1000)*100:.2f}% of the reference annual cost, "
          f"{-delta_cost_we/(baseline_e*1000)*100:.3f} c/kWh")
