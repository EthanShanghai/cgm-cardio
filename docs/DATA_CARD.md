# Data card: PhysioNet BUT CGM v1.0.0

## Identity

- **Dataset:** Brno University of Technology Continuous Glycaemia, ECG, Activity and Food Intake Database (BUT CGM)
- **Version:** 1.0.0
- **DOI:** https://doi.org/10.13026/hv8f-3w60
- **Source:** https://physionet.org/content/but-cgm/1.0.0/
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0), as stated in the dataset README
- **Access:** Public download; credentialing and identifiable clinical records are not required

## Cohort

- 60 unique participants; 65 measurement records
- Healthy sporting population, age 20–46 years
- Approximately 10 consecutive days of free-living measurement per record
- Participants 154 and 155 have repeated measurements

## Modalities used by cgm-cardio v0.1

| Modality | File pattern | Native format | Use |
|---|---|---|---|
| Interstitial glucose | `*_CGM.csv` | One value every 5 minutes; mmol/L | CGM metrics and target |
| ECG-derived beats | `*_date_HR.csv` | QRS sample index, HR, RR interval | Mean HR and HRV |
| ECG waveform | `*_date_ECG.h5` | 1,000 Hz single-lead ECG | Not downloaded in the minimal run |
| Activity | `*_date_ACC.h5` | 100 Hz triaxial accelerometer | Future work |
| CPET | `*_CPET_*.csv` | Laboratory summaries/features | Future stratification |

## Quality and privacy notes from the data provider

- Dates are shifted participant-specifically into 2100–2199 while preserving clock time, weekday and within-participant timing.
- Cross-participant calendar alignment is not meaningful.
- Missing recording periods are represented in the source data.
- Repeated records from the same participant must not be split across training and test folds.

## Permitted use in this project

- Method development for CGM–cardiac signal alignment.
- Exploratory within-participant physiological association analysis.
- Reproducible baseline prediction of next-day glucose variability.

## Explicitly not supported

- No adjudicated myocardial infarction, stroke, hospitalization or cardiovascular mortality outcomes.
- No clinical diagnosis, risk score or treatment recommendation.
- No claim of external validity in diabetic or cardiovascular-disease populations.

## Citation

Šaclová, L., Nemcova, A., Goldschmidt, T., Kralik, M., Chlíbková, D., Smital, L., Smisek, R., & Hubálek, J. (2026). *Brno University of Technology Continuous Glycaemia, ECG, Activity and Food Intake Database (BUT CGM)* (version 1.0.0). PhysioNet. https://doi.org/10.13026/hv8f-3w60

---

# Data card: simglucose 0.2.11 in-silico cohort

## Identity

- **Package:** simglucose 0.2.11
- **License:** MIT
- **Source:** https://pypi.org/project/simglucose/0.2.11/
- **Provenance:** Open-source Python implementation of the UVA/Padova 2008 type 1 diabetes simulator, for research only.
- **Regulatory context:** The original S2008 simulator was accepted by the FDA in 2008 as a substitute for certain preclinical closed-loop insulin-treatment tests. simglucose is not the proprietary FDA-accepted software package.

## Cohort

- 30 virtual patients: 10 adolescents, 10 adults, 10 children.
- Each patient has published physiological parameters.
- Simulation includes meal absorption, subcutaneous insulin kinetics, CGM sensor noise/lag and pump limits.

## Generated modalities

| Field | Meaning | Unit |
|---|---|---|
| `BG` | Simulated blood glucose | mg/dL |
| `CGM` | Sensor-measured interstitial glucose | mg/dL |
| `CHO` | Meal carbohydrate rate | g/min |
| `insulin` | Delivered insulin rate | U/min |
| `LBGI` / `HBGI` | Low/high blood glucose risk index | risk units |
| `Risk` | Composite risk index | risk units |

## Scenarios

- `nominal`: meals at 07:00 (45 g), 12:00 (70 g), 18:00 (60 g).
- `meal_size_shift`: meals at 07:00 (65 g), 12:00 (90 g), 18:00 (45 g).
- `meal_timing_shift`: meals at 06:30 (45 g), 13:00 (70 g), 19:00 (60 g).

## Permitted use

- In-silico development of glucose forecasting and AID safety-layer evaluation.
- Reproducible controller comparison using standardized CGM clinical endpoints.
- Task-aware evaluation of whether prediction metrics translate into downstream safety utility.

## Explicitly not supported

- No real patient data, no clinical outcomes, no adverse-event adjudication.
- No claim of real-world hypoglycemia reduction or device safety.
- No regulatory submission or clinical decision support.

## Citations

- Xie, J. *simglucose v0.2.1* (2018). https://github.com/jxx123/simglucose
- Visentin, R., Dalla Man, C., Kovatchev, B., & Cobelli, C. (2014). The University of Virginia/Padova Type 1 Diabetes Simulator Matches the Glucose Traces of a Clinical Trial. *Diabetes Technology & Therapeutics*. PMID 24571584.
