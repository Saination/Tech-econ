"""
Physics-to-energy core for the parabolic trough fixed-output study.

Turns direct normal irradiation into thermal energy at the power block and then into net
electrical output, for a collector with optical parameters rho, alpha, tau and gamma,
reversible soiling, permanent degradation, and a monthly cloud-loss profile. The module has
no cost logic. Costs live in sweeps_and_partial_lcoe.py.

Scope: thermal storage is off. The power block is a fixed conversion efficiency. Resolution is
annual, with monthly DNI as input. kappa_util is the capacity-utilization calibration factor.

Symbols: rho mirror reflectivity, alpha absorber absorptivity, tau glass transmissivity,
gamma intercept factor, s soiling loss (reversible), d degradation factor (permanent).
"""

from dataclasses import dataclass


# ---------------------------------------------------------------------------
# STAGE 1: Sunlight input 
# ---------------------------------------------------------------------------
# This core works at ANNUAL resolution (one number per year), with monthly DNI as input.

@dataclass
class SiteInput:
    dni_annual_kwh_m2: float   # annual DNI at the site
    aperture_m2: float         # total mirror aperture area


# Real reference site: PSA Almeria (CIEMAT), Tabernas, Spain - 37.097N, -2.365E
# Source: PVGIS-SARAH3, Hb(n)_m (direct normal irradiation), 19-year record 2005-2023
# Long-term monthly average (kWh/m2/month), Jan-Dec:
PSA_ALMERIA_MONTHLY_DNI_19YR_AVG = [
    157.5, 147.8, 170.6, 185.7, 212.8, 239.0,
    256.2, 235.9, 182.8, 163.1, 141.7, 148.2,
]  # annual total 2241.3 kWh/m2/yr

# Monthly DNI of the two extreme years on record (kWh/m2/month, Jan-Dec), same source and units.
# Sunniest year: 2019 (2381.2 kWh/m2/yr). Cloudiest year: 2010 (2108.4 kWh/m2/yr).
PSA_ALMERIA_MONTHLY_DNI_2019 = [181.75, 198.83, 187.58, 186.35, 240.55, 262.44, 250.08, 243.96, 170.26, 185.43, 137.58, 136.43]
PSA_ALMERIA_MONTHLY_DNI_2010 = [137.88, 107.91, 137.8, 158.93, 244.19, 221.86, 256.83, 226.8, 182.99, 158.9, 132.77, 141.5]
# Sunniest year on record: 2019 (2381.2 kWh/m2/yr)
# Cloudiest year on record: 2010 (2108.4 kWh/m2/yr)
# Notable anomaly: March 2022 = 81.4 kWh/m2/mo, far below any other March 2005-2023


# ---------------------------------------------------------------------------
# STAGE 2: Optical losses (box 2) - rho, alpha, tau, gamma
# ---------------------------------------------------------------------------
# gamma (intercept factor) is left as a single combined number here for
# simplicity. The major/minor decomposition (slope/tracking error vs.
# specularity, per Sutter et al. 2016) plugs in as an alternative way to
# COMPUTE gamma - it does not change how gamma is used downstream.

def optical_efficiency(rho: float, alpha: float, tau: float, gamma: float) -> float:
    """
    Combined optical efficiency = fraction of incoming sunlight that ends up
    as usable thermal energy at the receiver, before soiling/degradation/clouds.
    All four inputs are dimensionless fractions in [0, 1].
    """
    return rho * alpha * tau * gamma


# ---------------------------------------------------------------------------
# STAGE 3: Soiling & degradation (box 3) - s(t) vs d(t), kept SEPARATE
# ---------------------------------------------------------------------------

def soiling_loss_fraction(cleaning_interval_days: float, soiling_rate_per_day: float) -> float:
    """
    s(t): REVERSIBLE loss. A wash resets it to zero, so this is expressed as
    an average loss over one cleaning cycle, not a function of plant age.
    """
    return 0.5 * soiling_rate_per_day * cleaning_interval_days


def degradation_factor(year: int, degradation_rate_per_year: float) -> float:
    """
    d(t): PERMANENT loss. Compounds with plant age and does NOT reset.
    Returns a multiplier in (0, 1], applied once per year of operation.
    """
    return (1 - degradation_rate_per_year) ** (year - 1)


# ---------------------------------------------------------------------------
# STAGE 4: Cloud derating (box 4) - two independent modes
# ---------------------------------------------------------------------------

def monthly_cloud_profile_loss(monthly_loss_fractions: list, monthly_dni: list = None) -> float:
    """
    Mode (a): regional/seasonal. Pass 12 loss fractions (0-1), one per month.
    Returns the ANNUAL loss weighted by monthly DNI, since a loss in a high-DNI
    month removes more energy than the same fraction in a low-DNI month:
        L_cloud = sum(DNI_m * L_m) / sum(DNI_m)
    With no DNI supplied, equal weights are used. No reported result depends on
    this function, because real monthly DNI already contains the actual clouds.
    """
    assert len(monthly_loss_fractions) == 12
    w = monthly_dni if monthly_dni is not None else [1.0] * 12
    return sum(d * l for d, l in zip(w, monthly_loss_fractions)) / sum(w)


# ---------------------------------------------------------------------------
# STAGE 5 + 6: Thermal energy to power block, then electrical output
# ---------------------------------------------------------------------------

def annual_energy_from_monthly_dni(monthly_dni_kwh_m2: list, aperture_m2: float,
                                    rho: float, alpha: float, tau: float, gamma: float,
                                    cleaning_interval_days: float, soiling_rate_per_day: float,
                                    year: int, degradation_rate_per_year: float,
                                    eta_net: float, kappa_util: float = 1.0) -> dict:
    """
    Alternative to annual_energy(): use REAL, absolute monthly DNI data (e.g. from
    PVGIS) directly, rather than an illustrative loss-fraction shape applied to an
    assumed flat annual number. Real monthly data already embeds whatever actual
    cloud cover occurred in the source years - no separate cloud-loss step needed.

    monthly_dni_kwh_m2: 12 real monthly DNI values (kWh/m2/month), e.g. from
    PVGIS "Monthly radiation" tool, Hb(n)_m field.
    """
    assert len(monthly_dni_kwh_m2) == 12
    dni_annual_kwh_m2 = sum(monthly_dni_kwh_m2)
    site = SiteInput(dni_annual_kwh_m2=dni_annual_kwh_m2, aperture_m2=aperture_m2)
    return annual_energy(
        site=site, rho=rho, alpha=alpha, tau=tau, gamma=gamma,
        cleaning_interval_days=cleaning_interval_days, soiling_rate_per_day=soiling_rate_per_day,
        year=year, degradation_rate_per_year=degradation_rate_per_year,
        monthly_loss_fractions=[0.0]*12,  # real data already reflects actual cloud cover
        eta_net=eta_net, kappa_util=kappa_util,
    )


def annual_energy(site: SiteInput, rho: float, alpha: float, tau: float, gamma: float,
                   cleaning_interval_days: float, soiling_rate_per_day: float,
                   year: int, degradation_rate_per_year: float,
                   monthly_loss_fractions: list, eta_net: float,
                   kappa_util: float = 1.0) -> dict:
    """
    Runs stages 1-6 for one year, given one full set of parameters.
    eta_net is the FIXED power block conversion efficiency (TES off, per scope).

    kappa_util: single calibration factor representing "fraction of the flat
    annual-efficiency estimate that a real plant actually realizes" - it stands
    in for the missing power-block capacity ceiling (no cap on instantaneous
    throughput in this simplified annual model, so some collected heat would
    in reality be wasted rather than converted). Default 1.0 = no calibration
    (the original, uncalibrated, physically optimistic result).

    HONESTY NOTE: kappa_util is a rough single-number stand-in, not a derived
    physical constant. It was back-calculated by comparing this model's
    near-ideal case (rho=alpha=tau=gamma=0.95) against a REAL plant's output
    (Kuraymat, Egypt: ~260 kWh_e/m2/yr). Because Kuraymat's actual optical
    parameters aren't 0.95 each, this one number is absorbing both the missing
    capacity-ceiling effect AND the gap between our idealized optics and
    Kuraymat's real (unknown to us) optics. Treat as a placeholder for the
    overall model scale, not a precise physical mechanism.
    """
    eta_opt = optical_efficiency(rho, alpha, tau, gamma)
    s_t = soiling_loss_fraction(cleaning_interval_days, soiling_rate_per_day)
    d_t = degradation_factor(year, degradation_rate_per_year)
    cloud_loss = monthly_cloud_profile_loss(monthly_loss_fractions)

    q_in_kwh = site.dni_annual_kwh_m2 * site.aperture_m2
    q_to_pb_kwh = q_in_kwh * eta_opt * (1 - s_t) * d_t * (1 - cloud_loss)
    e_net_kwh = q_to_pb_kwh * eta_net * kappa_util

    return {
        "eta_opt": eta_opt,
        "s_t": s_t,
        "d_t": d_t,
        "cloud_loss": cloud_loss,
        "kappa_util": kappa_util,
        "Q_to_PB_MWh": q_to_pb_kwh / 1000,
        "E_net_MWh": e_net_kwh / 1000,
    }
