"""Runs every step in order (the scripts are in src/) and saves the console output of each to results/<script>.txt.
Usage (from the repository root):  python run_all.py
Total run time is about three minutes. generate_figures.py needs matplotlib and is skipped if it is missing."""
import subprocess, sys, os, time
os.makedirs("results", exist_ok=True)
STEPS = ["price_year.py", "sweeps_and_partial_lcoe.py", "validation.py",
         "literature_meta_analysis.py", "sobol_sensitivity.py", "convergence.py", "kappa_sensitivity.py",
         "monte_carlo_uncertainty.py", "additional_results.py", "validation_cases.py",
         "receiver_price_projection.py", "generate_figures.py"]
for s in STEPS:
    t = time.time()
    if s == "generate_figures.py":
        try:
            import matplotlib  # noqa: F401
        except ImportError:
            print(f"{s:<40} skipped (matplotlib not installed)"); continue
    out = subprocess.run([sys.executable, os.path.join("src", s)], capture_output=True, text=True)
    open(f"results/{s[:-3]}.txt", "w").write(out.stdout + (("\nSTDERR\n" + out.stderr) if out.stderr else ""))
    print(f"{s:<40} {'ok' if out.returncode == 0 else 'FAILED':<7} {time.time()-t:5.0f} s")
