"""
Generates the two data figures of the paper as PNG files (600 dpi) in figures/.
Run from the repository root:  python src/generate_figures.py
  Figure2_parameter_sensitivity.png  change in net energy across the assumed range of each parameter (Section 4.2)
  Figure3_sobol_indices.png          total-order Sobol indices (Section 4.8), about 12 s
Needs matplotlib.
"""
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from sweeps_and_partial_lcoe import run_energy
from sobol_sensitivity import sobol_indices

OUT = 'figures'
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['DejaVu Sans', 'Arial'], 'font.size': 9,
                     'axes.labelsize': 9, 'axes.titlesize': 9, 'xtick.labelsize': 8, 'ytick.labelsize': 8})
BLUE = '#2a5c8a'


def save(name):
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, name), dpi=600)
    plt.close()
    print(name, 'saved')


def figure2_parameter_sensitivity():
    """Change in E_net (%) between the two ends of each parameter's assumed range."""
    labels = [r'$\gamma$' + '\n(0.90-0.99)', r'$\tau$' + '\n(0.90-0.97)', r'$\rho$' + '\n(0.90-0.96)', r'$\alpha$' + '\n(0.90-0.96)',
              r'Cleaning interval, $T_c$' + '\n(5-30 days)', r'Degradation rate, $\lambda_d$' + '\n(0.1-0.3%/yr, year 10)']
    base = run_energy()
    dE = lambda **k: (run_energy(**k) / base - 1) * 100
    ends = [(dE(gamma=0.90), dE(gamma=0.99)), (dE(tau=0.90), dE(tau=0.97)), (dE(rho=0.90), dE(rho=0.96)), (dE(alpha=0.90), dE(alpha=0.96)),
            (dE(cleaning_interval_days=5, soiling_rate_per_day=0.003), dE(cleaning_interval_days=30, soiling_rate_per_day=0.003)),
            (dE(year=10, degradation_rate_per_year=0.001), dE(year=10, degradation_rate_per_year=0.003))]
    fig, ax = plt.subplots(figsize=(6.5, 3.5), dpi=300)
    for i, e in enumerate(ends):
        ax.barh(i, max(e) - min(e), left=min(e), height=0.55, color=BLUE, edgecolor='none')
    ax.axvline(0, color='black', linewidth=0.8)
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlabel('Change in $E_{net}$ relative to baseline (%)')
    ax.spines[['top', 'right']].set_visible(False)
    save('Figure2_parameter_sensitivity.png')


def figure4_sobol_indices():
    """Total-order Sobol indices from the N = 300,000 analysis."""
    S, ST, _ = sobol_indices(n=300_000)
    keys = ['gamma', 'tau', 'alpha', 'rho', 'cleaning_interval_days', 'degradation_rate']
    labels = [r'$\gamma$' + '\n(intercept factor)', r'$\tau$' + '\n(transmissivity)', r'$\alpha$' + '\n(absorptivity)',
              r'$\rho$' + '\n(reflectivity)', r'Cleaning interval, $T_c$' + '\n(soiling)', r'Degradation rate, $\lambda_d$']
    values = [ST[k] for k in keys]
    fig, ax = plt.subplots(figsize=(6.5, 3.2), dpi=300)
    ax.barh(range(len(labels)), values, height=0.55, color=BLUE, edgecolor='none')
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlabel(r'Total-order Sobol index, $S_{Ti}$')
    ax.set_xlim(0, max(values) * 1.15)
    ax.spines[['top', 'right']].set_visible(False)
    save('Figure3_sobol_indices.png')


if __name__ == "__main__":
    figure2_parameter_sensitivity()
    figure4_sobol_indices()
