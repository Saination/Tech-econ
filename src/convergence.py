"""
Convergence of the Sobol estimators with the base sample size N.
rho and alpha play an identical role and share the same range, so their indices must agree.
The gaps below are the built-in convergence check described in the paper (Section 3.5).
Same seed (42) and same estimators as sobol_sensitivity.py.
"""
from sobol_sensitivity import sobol_indices

print(f"{'N':>9}{'|S_rho - S_alpha|':>20}{'|ST_rho - ST_alpha|':>22}{'sum of S_i':>12}")
for n in (2_000, 20_000, 50_000, 300_000):
    S, ST, _ = sobol_indices(n=n)
    print(f"{n:>9,}{abs(S['rho'] - S['alpha']):>20.4f}{abs(ST['rho'] - ST['alpha']):>22.4f}{sum(S.values()):>12.4f}")
