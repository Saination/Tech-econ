"""
Extra ratio-based validation cases and the break-even coating premium.

Ratio check: cost is held fixed, so LCOE changes only through energy:
    model dLCOE = 1 / (1 + dE) - 1
Published cases (abstract values):
  El Ydrissi et al. 2020 : optical efficiency -12.44 %  -> LCOE +14.14 %
  Yang et al. 2018       : production +2.94 .. +8.21 %  -> LCOE -2.78 .. -7.34 % (ends paired low-low, high-high)
  Yang et al. 2020       : production +8.5, +10.5, +14.4 % -> LCOE -6.9, -8.5, -11.6 % (Phoenix, Sevilla, Tuotuohe)
"""
from sweeps_and_partial_lcoe import (run_energy, full_lcoe, annual_capex_avoided, APERTURE_M2, C6_INDIRECTS_FRACTION,
    C1_MIDPOINT_USD_PER_M2, C2_SITE_USD_PER_M2_AP, C4_HTF_USD_PER_M2_AP)
model = lambda dE: (1 / (1 + dE) - 1) * 100
CASES = [("El Ydrissi et al. (2020), slope error", -12.44, 14.14, "el2020"),
         ("Yang et al. (2018), low end", 2.94, -2.78, "yang2018"), ("Yang et al. (2018), high end", 8.21, -7.34, "yang2018"),
         ("Yang et al. (2020), Phoenix", 8.5, -6.9, "yang2020"), ("Yang et al. (2020), Sevilla", 10.5, -8.5, "yang2020"),
         ("Yang et al. (2020), Tuotuohe", 14.4, -11.6, "yang2020")]
rows = []
print(f"{'case':<42}{'dE %':>8}{'reported':>10}{'model':>9}{'diff pp':>9}")
for name, dE, rep, key in CASES:
    m = model(dE / 100) if dE > 0 else (1 / (1 + dE / 100) - 1) * 100
    rows.append((name, dE, rep, m, m - rep, key)); print(f"{name:<42}{dE:>8.2f}{rep:>10.2f}{m:>9.2f}{m-rep:>9.2f}")
imp = [((1 + dE / 100) * (1 + rep / 100) - 1) * 100 for _, dE, rep, _ in CASES[3:]]
print("implied added cost, Yang 2020 sites (%):", [round(x, 2) for x in imp])
E0 = run_energy(); AC0 = full_lcoe(E0) * E0 * 1000
per_m2 = C1_MIDPOINT_USD_PER_M2 + C4_HTF_USD_PER_M2_AP + C2_SITE_USD_PER_M2_AP
dA1 = APERTURE_M2 * (1 - 0.95 / 0.96)
be = dA1 * per_m2 * (1 + C6_INDIRECTS_FRACTION) / APERTURE_M2
dA5 = APERTURE_M2 * (1 - 1 / 1.0525)
av5 = dA5 * per_m2 * (1 + C6_INDIRECTS_FRACTION) * 0.0 + annual_capex_avoided(-dA5)
print(f"break-even premium per point of absorptivity: ${be:.2f}/m2 aperture")
print(f"+5.25% efficiency: avoided annual cost ${av5:,.0f} = {av5/AC0*100:.2f}% of annual cost; implied added cost / avoided = {imp[0]/(av5/AC0*100):.2f} .. {imp[-1]/(av5/AC0*100):.2f}")
import json; json.dump({"rows": rows, "imp": imp, "be": be, "av5pct": av5 / AC0 * 100}, open("results/validation_values.json", "w"))
