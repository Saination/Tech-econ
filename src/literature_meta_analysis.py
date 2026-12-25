"""
Re-costing of published efficiency changes at the reference plant (fixed-output basis).

Every entry applies a reported RELATIVE efficiency change to this model's own baseline
(rho = alpha = tau = gamma = 0.95), so it is a stylized economic conversion and not a reproduction of
the source plant. CONVERTIBLE lists entries that report a direct efficiency change. EXCLUDED lists entries
that report a Nusselt number or a similar performance factor and cannot be converted without a thermal model.
The paper uses the first and the last CONVERTIBLE entries (slope error, secondary flat reflector).
"""

from sweeps_and_partial_lcoe import (run_energy, full_lcoe,
    capital_recovery_factor, R_DISC, N_LIFE_YEARS, C1_MIDPOINT_USD_PER_M2,
    C2_SITE_USD_PER_M2_AP, ROLE_O_EXTRA_DIRECT_USD_PER_M2_AP, C4_HTF_USD_PER_M2_AP,
    C6_INDIRECTS_FRACTION, APERTURE_M2, USD_TO_EUR_RATE)

CRF = capital_recovery_factor(R_DISC, N_LIFE_YEARS)

BASELINE_ETA_OPT = 0.95 ** 4  # rho=alpha=tau=gamma=0.95

CONVERTIBLE = [
    # (technique, relative efficiency delta, sourcing note)
    ("Slope error removal, degraded to ideal (validation case)", 1 / (1 - 0.1244) - 1, "PRIMARY - El Ydrissi et al. 2020, Renewable Energy 161, 293-308 (12.44% loss relative to ideal = 14.21% gain relative to degraded)"),
    ("Spectrally-selective double-coating absorber",  +0.0525, "PRIMARY (exact citation needs re-verification)"),
    ("Internally finned absorber (non-evacuated)",    +0.021,  "PRIMARY - Bellos et al., Energies 2018, 11(5):1129"),
    ("Roughened receiver, dual twisted tape",          +0.14,   "PRIMARY - Mehta et al. 2024, Appl. Therm. Eng. 250, 123566 (thermal efficiency)"),
    ("Al2O3/synthetic oil nanofluid, annular porous",  +0.115,  "SECONDARY citation (explicit 'thermal efficiency' metric, midpoint of 8-15% range)"),
    ("Secondary flat reflector, worst case mirror 1",  -0.035, "PRIMARY - Rodriguez-Sanchez and Rosengarten 2023, abstract: worst-case reduction below 3.5 %, concentration +20 %"),
    ("Secondary flat reflector, worst case mirror 2",  -0.020, "PRIMARY - Rodriguez-Sanchez and Rosengarten 2023, abstract: worst-case reduction below 2 %, concentration +80 %"),
]

EXCLUDED = [
    # (technique, reported figure, why excluded, sourcing note)
    ("Booster secondary reflector", "59.36-75.38% 'thermal performance'",
     "likely Nusselt/performance-factor, not direct efficiency", "SECONDARY citation"),
    ("Secondary reflector + heat pipe integration", "19.9% 'thermal improvement'",
     "metric ambiguous, not confirmed as direct efficiency", "SECONDARY citation"),
    ("Twisted copper dimple tube", "31.25% 'efficiency gain'",
     "own-study baseline unknown, likely far below this model's 81.45% assumption", "SECONDARY citation"),
    ("Helical rotor in heat collecting tube", "~30% increase in 'heat collection and efficiency'",
     "metric ambiguous, not confirmed as direct efficiency", "SECONDARY citation"),
]


def run_table():
    """
    Returns both ΔLCOE (%) and Δannual cost (USD/yr) using the fuller cost
    stack (C1, C2, C3, C4, C6 for CAPEX; C5 for O&M), sourced from
    Andasol-1 (NREL SAM case study, 2013), Kurup & Turchi (2015), and
    Schott PTR70/EuroTrough ET150 for C3. Only C7 (reflector material
    delta, renumbered from C8) remains excluded from CAPEX.

    Δannual cost uses the fixed-output framing: how much smaller - and
    cheaper - could the solar field be while still delivering the SAME
    baseline energy output, given the new efficiency. Now captures CAPEX
    avoided across C1+C2+C4 (with C6 indirects applied), not just C1.
    """
    baseline_e = run_energy(rho=0.95, alpha=0.95, tau=0.95, gamma=0.95)
    baseline_lcoe = full_lcoe(baseline_e)

    rows = []
    for name, delta, sourcing in CONVERTIBLE:
        eta_new = BASELINE_ETA_OPT * (1 + delta)
        e = run_energy(rho=1.0, alpha=1.0, tau=1.0, gamma=eta_new)
        lcoe = full_lcoe(e)
        pct_lcoe = (lcoe / baseline_lcoe - 1) * 100

        # fixed-output framing: E_net is linear in both aperture and eta_opt,
        # so A_new = A0 * (eta_baseline / eta_new) delivers the same E_net
        A_new = APERTURE_M2 * (BASELINE_ETA_OPT / eta_new)
        delta_A = A_new - APERTURE_M2
        direct_delta = delta_A * (C1_MIDPOINT_USD_PER_M2 + ROLE_O_EXTRA_DIRECT_USD_PER_M2_AP + C4_HTF_USD_PER_M2_AP
                                   + C2_SITE_USD_PER_M2_AP)
        delta_annual_cost_usd = direct_delta * (1 + C6_INDIRECTS_FRACTION) * CRF

        rows.append({"technique": name, "delta_eta_pct": delta * 100,
                     "E_net_MWh": e, "delta_LCOE_pct": pct_lcoe, "delta_LCOE_fixed_output_pct": delta_annual_cost_usd / (baseline_lcoe * baseline_e * 1000) * 100,
                     "delta_annual_cost_usd": delta_annual_cost_usd,
                     "delta_annual_cost_eur": delta_annual_cost_usd * USD_TO_EUR_RATE,
                     "sourcing": sourcing})
    return rows


if __name__ == "__main__":
    print("=== CONVERTIBLE (direct efficiency metric, translated) ===")
    for row in run_table():
        print(f"{row['technique']:<50} Δη={row['delta_eta_pct']:+.2f}%  "
              f"E_net={row['E_net_MWh']:,.0f} MWh/yr  ΔLCOE(fixed aperture)={row['delta_LCOE_pct']:+.2f}%  ΔLCOE(fixed output)={row['delta_LCOE_fixed_output_pct']:+.2f}%  "
              f"Δannual_cost=${row['delta_annual_cost_usd']:+,.0f} (€{row['delta_annual_cost_eur']:+,.0f})  [{row['sourcing']}]")

    print("\n=== EXCLUDED (metric mismatch - kept in record, not converted) ===")
    for name, figure, reason, sourcing in EXCLUDED:
        print(f"{name}: {figure} - {reason} [{sourcing}]")
