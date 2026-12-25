"""
Displayed receiver (HCE) list prices projected to one reference receiver.
Rule: use displayed list prices only. When the exact size is not listed, scale by absorber surface area (pi * D * L).
Reference receiver: 70 mm absorber tube, 4.06 m long (PTR70-type), on a collector with 5.77 m aperture (EuroTrough-type).
"""
import math
W = 5.77; D_REF, L_REF = 0.070, 4.06
A_REF = math.pi * D_REF * L_REF
# (supplier, product, absorber diameter m, length m, low USD, high USD, MOQ)
OFFERS = [("MLSUN", "40 mm x 1.5 m", 0.040, 1.5, 119, 179, 6), ("MLSUN", "40 mm x 2.0 m", 0.040, 2.0, 129, 189, 6),
          ("MLSUN", "50 mm x 3.0 m", 0.050, 3.0, 180, 250, 12), ("MLSUN", "70 mm x 4.06 m (listed)", 0.070, 4.06, 530, 650, 12),
          ("Gaia", "40 mm x 2.0 m, 100 mm glass", 0.040, 2.0, 200, 250, 50), ("Gaia", "70 mm x 4.06 m, 130 mm glass", 0.070, 4.06, 1200, 1200, 50)]
print(f"reference absorber surface {A_REF:.3f} m2 per piece; tube per m2 of aperture {1/W:.3f} m/m2\n")
print(f"{'supplier / product':<38}{'area m2':>8}{'USD/m2 surf':>16}{'projected 70mm piece':>24}{'USD/m2 aperture':>20}")
allv = []
for s, p, d, l, lo, hi, moq in OFFERS:
    a = math.pi * d * l
    pl, ph = lo / a, hi / a
    pr_lo, pr_hi = pl * A_REF, ph * A_REF
    ap_lo, ap_hi = pr_lo / L_REF / W, pr_hi / L_REF / W
    allv += [ap_lo, ap_hi]
    print(f"{s+' '+p:<38}{a:>8.3f}{pl:>8.0f}-{ph:<7.0f}{pr_lo:>12.0f}-{pr_hi:<9.0f}{ap_lo:>12.1f}-{ap_hi:<7.1f}")
print(f"\nprojected range across all displayed offers: {min(allv):.1f} to {max(allv):.1f} USD per m2 of aperture")
mls = [v for (s, *_), v in zip(OFFERS, [None]*len(OFFERS))]
