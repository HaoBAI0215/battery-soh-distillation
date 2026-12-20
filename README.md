# Battery SOH estimation with pulse and impedance measurements

Does measuring impedance during training improve a battery health estimator that receives only a pulse at test time? This repository compares the effect of adding electrochemical impedance spectroscopy (EIS) at diagnosis with the effect of adding it to the training teacher.

## Check the results offline

Download the repository, extract the outer download and run this command beside `analysis.zip` with Python 3.12. Keep `analysis.zip` intact for the check. No packages, network or GPU are needed.

```sh
python verify.py
```

The script checks file hashes, reads the archived KIT predictions, excludes the calibration cells and recomputes paired errors and driving-profile alert rates. It does not train a model. To inspect the code or repeat an analysis, extract `analysis.zip` into a separate working directory, preserving its UTF-8 folder names. The directories identify analysis stages and are used by relative imports.

## Matched tests

| KIT cohort | Test cells | Paired visits | Diagnostic change (pp) | Student change (pp) |
|---|---:|---:|---:|---:|
| Cycling | 96 | 998 | -0.042 | +0.062 |
| Driving profile | 36 | 633 | -0.124 | +0.178 |

Changes are differences in mean absolute error in percentage points of state of health (SOH). Negative values favor the added measurement. Diagnosis compares two ExtraTrees models on paired visits. Both neural students receive only the pulse. Their training targets use either the pulse teacher (`PulseKD`) or the fusion teacher (`Uniform`). The outer split holds out a complete aging temperature. The teacher predictions are cross-fitted within the source temperatures. We average within cell, then within temperature, then across temperatures.

In the driving group, all nine cells aged at 10 degrees Celsius had lower diagnostic error but higher student error. Two of nine did at 25 degrees Celsius. At the illustrative 80% SOH cutoff, the students missed 59 and 86 of 367 eligible driving visits, respectively. The 40-degree group accounted for 23 of the 27 additional misses. These retrospective counts concern check-ups, not subsequent failures.

- [paired_mae.csv](paired_mae.csv) gives baseline and augmented MAEs on the same paired visits. `cycle` and `profile` are the two KIT groups. Stanford uses equal weight per charge rate.
- [alert_rates.csv](alert_rates.csv) gives counts and equal-cell rates in percent. `kind=2` denotes cycling and `kind=3` driving. `n` counts eligible visits, `cells` counts contributing cells and `errors` counts wrong decisions. A measured or estimated SOH at or below the threshold is positive. Visit counts and equal-cell rates use different denominators.
- [analysis.zip](analysis.zip) contains model fitting and scoring code, the KIT split manifest, processed KIT inputs, predictions, study plans and aggregate results. The archive omits original laboratory archives, third-party review scripts and manuscript production files.

## Reproduce individual analyses

Run commands from the stated subdirectory of the extracted archive. Use a working copy because training and scoring overwrite results. Historical module notes may refer to earlier analyses; the commands here describe this distribution.

| Directory | Analysis and order |
|---|---|
| `V10/02_实验` | Run `python run.py verify` before changing any files. Install `python -m pip install -r requirements.txt`. Run `python run.py scores` for rescoring or `python run.py fit` to refit from the included features. `python run.py full` also downloads the KIT archive if absent. |
| `V10/06_审稿修订` | Run `models.py`, `mechanism.py`, `diagnostics.py` and `calibration.py` with Python for the KIT sensitivity analyses. |
| `V10/10_迁移边界` | Install this folder's requirements. Run `python baselines.py LGB`, then the same command for `CNN` and `MLP`. Run `representations.py`, `spectra.py`, `affine.py`, `score.py` and `verify.py` in order. |
| `V10/12_教师检验` | Run `python controls.py` after the representation fits for nested selection and shuffled targets. Other CSVs here include archived sensitivity results. |
| `V12_RESS/02_实验` | `python audit.py` independently checks stored estimates using the standard library. To refit, run `python fit.py time`, `python fit.py contrast`, `python fit.py source`, then `python score.py`. The contrastive fit uses the hidden targets from the preceding representation analysis. |
| `V10/07_独立验证` | Obtain the Stanford files listed in `raw_hashes.json` from the authors' data record and the associated article. Place them in `raw/`. Run `prepare_external.py`, `validate.py`, `coverage_check.py` and `verify_external.py`. The local analysis plan is not a public preregistration. |
| `V10/08_公平对照` and `V10/09_三审复核` | After Stanford preprocessing and fitting, run `fit_controls.py`, `paired.py` and `verify.py` in the first directory, then `sensitivity.py` in the second. |
| `V10/11_跨温验证` | Install this folder's requirements. Run `python fetch.py multi`, `python fetch.py bay`, `python fetch.py ncm` (about 11 GB total), followed by `prepare_multi.py`, `prepare_bay.py`, `prepare_ncm.py`, `audit_raw.py`, `fit.py`, `score.py` and `verify.py`. |

## Sources and measurement protocols

- **KIT:** Luh and Blank, [RADAR4KIT result data v2](https://doi.org/10.35097/1969), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The included modified KIT extracts use selected aging modes, matched check-ups, screened spectra, truncated pulses and recomputed nominal-capacity SOH. The modified extracts retain that license. The laboratory recorded the pulse after EIS at nominal 25 degrees Celsius and 50% state of charge.
- **Stanford:** Pozzato, Allam and Onori, [data article](https://doi.org/10.1016/j.dib.2022.107995), [OSF record](https://osf.io/qsabn/). Independent pulse and EIS measurements; only six cells contributed complete pairs. The article text snapshot is `PMC8892076.1.txt`, stored as `raw/paper.txt` for the input check.
- **Bayreuth:** Roeder et al., [Zenodo](https://doi.org/10.5281/zenodo.15755725). **Nuvoton:** Khan, Chu and Onori, [OSF](https://doi.org/10.17605/OSF.IO/J2SN4). Both use the start of the capacity-defining discharge and EIS, rather than a separate pulse.
- **Samsung:** Stroebl et al., [Figshare](https://doi.org/10.6084/m9.figshare.25975315.v1). The augmentation adds two pulse amplitudes, not EIS.

The external studies use separate fits and are reported separately. Consult each source for data access and reuse terms. The offline check covers KIT and does not independently reproduce the external fits.
