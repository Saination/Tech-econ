# Supplementary Material for manuscript "A Fixed-Output Techno-Economic Valuation of Optical Gains in Parabolic Trough Collectors."

## By Sainath A. Waghmare, Gabriel Cardona, and Ramón Pujol-Nadal

# Contents of the repository

## 1\. `src`

Folder containing the Python scripts of the study. Every script prints its results to the console. `run\\\\\\\\\\\\\\\_all.py` runs them in order and saves each output as `results/<script>.txt`. Section numbers refer to the manuscript.

* **`physics\\\\\\\\\\\\\\\_core\\\\\\\\\\\\\\\_v1.py`**:
Energy model (optical efficiency, soiling, degradation, cloud loss, net electrical output) and the monthly DNI series (2005–2023 average, 2010 and 2019).
* **`price\\\\\\\\\\\\\\\_year.py`**:
CPI-U table and conversion of any source year to constant 2025 US dollars.
* **`sweeps\\\\\\\\\\\\\\\_and\\\\\\\\\\\\\\\_partial\\\\\\\\\\\\\\\_lcoe.py`**:
Cost model and all input constants (calibration factor κ, discount rate, lifetime, cost coefficients). One-at-a-time sweeps, cleaning cost, and the worked example. Sections 3.1, 4.2 and 4.4. Generates Table 8.
* **`validation.py`**:
Ratio check against El Ydrissi et al. and the Andasol-1 plausibility check. Section 4.1.
* **`literature\\\\\\\\\\\\\\\_meta\\\\\\\\\\\\\\\_analysis.py`**:
Re-costing of published efficiency changes at the reference plant. Section 4.7. Generates Table 13.
* **`sobol\\\\\\\\\\\\\\\_sensitivity.py`**:
Sobol first-order and total-order indices. Section 4.8. Generates Table 14.
* **`convergence.py`**:
Convergence of the Sobol indices with the base sample size. Section 4.8.
* **`kappa\\\\\\\\\\\\\\\_sensitivity.py`**:
Sensitivity of the results to κ. Section 4.6. Generates Table 11.
* **`monte\\\\\\\\\\\\\\\_carlo\\\\\\\\\\\\\\\_uncertainty.py`**:
Joint Monte Carlo propagation of κ and the six cost quantities. Section 4.6. Generates Table 12.
* **`additional\\\\\\\\\\\\\\\_results.py`**:
Material-choice example, profit view, scenarios, site climate, price-year and cleaning-basis checks. Sections 3.1, 4.2, 4.3, 4.5 and 4.9. Generates Table 9 and Table 10.
* **`validation\\\\\\\\\\\\\\\_cases.py`**:
Consistency check against El Ydrissi et al. and Yang et al. (2018, 2020), and the break-even coating premium. Sections 4.1 and 4.5. Generates Table 6.
* **`receiver\\\\\\\\\\\\\\\_price\\\\\\\\\\\\\\\_projection.py`**:
Public list price of a receiver tube per square meter of aperture. Section 4.5.
* **`generate\\\\\\\\\\\\\\\_figures.py`**:
Draws Figure 2 and Figure 3 of the manuscript.



\---

## 2\. `data`

* **`monthly\\\\\\\\\\\\\\\_dni\\\\\\\\\\\\\\\_psa.csv`**:
Monthly direct normal irradiation (kWh/m² per month) at Plataforma Solar de Almería (37.097° N, 2.365° W): 2005–2023 average, 2010 (cloudiest year) and 2019 (sunniest year). Source: PVGIS 5.3 monthly radiation tool, which uses the SARAH-3 satellite climate data record (Pfeifroth et al., 2024, *Earth System Science Data* 16, 5243–5265, https://doi.org/10.5194/essd-16-5243-2024). The code reads the same series from `physics\\\\\\\\\\\\\\\_core\\\\\\\\\\\\\\\_v1.py`.
* **`sam\\\\\\\_runs.csv`**:
Results of the SAM runs used for the cross-check in Section 4.1. Columns: case, SAM version, storage hours, mirror reflectance, loops, aperture, annual energy, LCOE. The generic plant (99.9 MWe, solar multiple 1, SkyFuel SkyTrough, storage 0 h) was run in SAM 2026.7.3. The Andasol-1 case file was run in SAM 2013.1.15 with storage 0 h (original with storage: LCOE real 29.72 c/kWh). Only the mirror reflectance, the number of loops and the storage hours were changed. Content for Table 7.
* **`Andasol\_1\_Modified.zsam`:** Modified SAM file for Andasol\_1. 



\---

## 3\. `figures`

* **`Figure2\\\\\\\\\\\\\\\_parameter\\\\\\\\\\\\\\\_sensitivity.png`**: Figure 2 of the manuscript (Section 4.2).
* **`Figure4\\\\\\\\\\\\\\\_sobol\\\\\\\\\\\\\\\_indices.png`**: Figure 3 of the manuscript (Section 4.8).

\---

## 4\. Files in the root

* **`run\\\\\\\\\\\\\\\_all.py`**: Runs all scripts of `src` in order and writes the logs to `results/`.
* **`check\\\\\\\\\\\\\\\_results.py`**: Compares the headline numbers of the manuscript with the code output and prints PASS or FAIL.
* **`LICENSE`**: MIT licence.
* **`CITATION.cff`**: Citation information.

\---

# Running the code

```
git clone https://github.com/otsun-uib/Tech-econ.git
cd Tech-econ
python run\\\\\\\\\\\\\\\_all.py
python check\\\\\\\\\\\\\\\_results.py
```

Run both commands from the repository root. `run\\\\\\\\\\\\\\\_all.py` creates the folder `results/` with one log per script, and `check\\\\\\\\\\\\\\\_results.py` should end with `All checks passed.`

To run one script alone, for example the Monte Carlo analysis: `python src/step10\\\\\\\\\\\\\\\_monte\\\\\\\\\\\\\\\_carlo\\\\\\\\\\\\\\\_uncertainty.py`.



**Dependencies:** Python 3.9 or later (tested with 3.12). The calculations use only the Python standard library. Figures need `matplotlib`:

```
pip install matplotlib
```



# Important Notes:

```

1\\\\\\\\. The full run takes about one minute. The Monte Carlo and Sobol analyses use a fixed seed (42), so a rerun gives identical results.



2\\\\\\\\. All constants are in `src/step5\\\\\\\\\\\\\\\_sweeps\\\\\\\\\\\\\\\_and\\\\\\\\\\\\\\\_partial\\\\\\\\\\\\\\\_lcoe.py`. Each carries a comment with its source and year.



3\\\\\\\\. To use another reference plant or site, change `KAPPA\\\\\\\\\\\\\\\_UTIL` with κ = y\\\\\\\\\\\\\\\_ref / (DNI\\\\\\\\\\\\\\\_ref · η\\\\\\\\\\\\\\\_opt · η\\\\\\\\\\\\\\\_PB), and rerun `run\\\\\\\\\\\\\\\_all.py`.



4\\\\\\\\. The cost stack holds the solar field, site improvements, the heat transfer fluid system, indirect costs and O\\\\\\\\\\\\\\\&M. It holds no power-block capital, storage, fossil backup, taxes or financing structure.



```

