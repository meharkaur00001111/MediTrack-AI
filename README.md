# MediTrack AI

An educational, research-oriented pipeline for exploring 30-day readmission in the UCI Diabetes 130-US Hospitals dataset. It is not a clinical decision system. The dataset reflects 1999–2008 records from 130 US hospitals; it is not representative of current care. See the [UCI dataset record](https://archive.ics.uci.edu/dataset/296/diabetes+130-us+hospitals+for+years+1999+2008), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), and cite DOI [10.24432/C5230J](https://doi.org/10.24432/C5230J).

## Development plan and status

1. Build reproducible data ingestion, validation, feature preparation, and relational schema.
2. Train and evaluate baseline and comparison classifiers without encounter-target leakage.
3. Add explanations, database-grounded analytics, and a Streamlit interface.
4. Document setup, limitations, and reproducibility; run available validation.

Verified locally on Windows: PostgreSQL 18 service is running on port 5432; `.env` connects to the private local `meditrack` database. The complete UCI cohort is imported (100,124 encounters), 15 analytical SQL statements execute, all four tests pass, and the Streamlit dashboard displays PostgreSQL-backed results at `http://127.0.0.1:8501`.

## Architecture

```mermaid
flowchart LR
  UCI[UCI dataset] --> Ingest[Download and validation]
  Ingest --> Clean[Feature preparation]
  Clean --> DB[(PostgreSQL)]
  Clean --> Train[Train and evaluate]
  Train --> Artifacts[Model and metrics artifacts]
  DB --> App[Streamlit analytics]
  Artifacts --> App
  App --> Explain[SHAP or feature attribution]
```

## Stack and schema

Python 3.11+, pandas, NumPy, scikit-learn, XGBoost, SHAP, SQLAlchemy, PostgreSQL, Streamlit, Plotly. `patients` stores source patient keys, `hospitals` is reserved for a later source with encounter-level facility mapping, `encounters` stores encounter-level features/outcomes, and `model_runs`/`readmission_predictions` record model provenance and predictions. Training through `scripts/train_model.py` records each completed run; an individual prediction is saved only when the prediction workflow is submitted. The supplied source has encounter and patient identifiers; ingestion keeps the source identifiers within this research database. Do not load identifiable production data.

## Setup

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Set DATABASE_URL in .env using your own local credentials (never commit .env).
# Example format is documented in .env.example; URL-encode special characters in a password.
# Then create the empty database once in pgAdmin or with `createdb -U postgres meditrack`.
python scripts/download_data.py
python scripts/prepare_data.py
python scripts/train_model.py
streamlit run app.py
```

On Windows, after creating the environment and installing dependencies, you can also double-click `run_app.bat`. Keep its terminal window open while using the dashboard; closing that window stops the local server.

On the configured Windows project, `setup_database.bat` verifies PostgreSQL credentials using a hidden password prompt and creates the `meditrack` database if it is missing. It never prints the password. After setup, use `scripts/prepare_data.py` to import data. The loader is append-only and ignores duplicate source rows.

PostgreSQL is required for the supplied schema and analytics. If it is not installed, use the [PostgreSQL Windows installer page](https://www.postgresql.org/download/windows/) and install the PostgreSQL server (pgAdmin is optional). Choose the default port 5432 and set a local superuser password during installation; keep it private. Confirm the `postgresql-x64-<major>` service is running in Windows Services, then create the `meditrack` database using pgAdmin or `createdb -U postgres meditrack`. Create `.env` from the example and enter the credentials you chose. The loader uses `ON CONFLICT DO NOTHING`, so it adds absent source rows without deleting or overwriting existing rows. Dataset acquisition is explicit and writes only to `data/raw/`. Do not commit downloaded data, `.env`, or generated artifacts. The public dataset reports 130 hospitals but does not provide an encounter-to-facility mapping or admission dates, so facility comparisons and monthly trends cannot be computed; the pipeline leaves these fields unavailable instead of manufacturing them.

## Modeling decisions

The target is `readmitted == '<30'`; `>30` and `NO` are negatives. The target is defined from the observed subsequent-admission label, not inferred from encounter sequence. Discharge disposition ID 11 (expired) and encounters with missing/invalid labels are excluded. Patient identifiers, encounter identifiers, `readmitted`, and the post-outcome `discharge_*`/label columns are excluded from predictors. Both the holdout and stratified CV folds are grouped by patient so repeat patients cannot cross evaluation partitions.

Training compares Logistic Regression, Random Forest, and XGBoost when installed (otherwise reports the optional model as unavailable), with patient-grouped stratified CV, train-only preprocessing, class weighting, randomized parameter search, and held-out metrics including recall, precision, F1, ROC-AUC, PR-AUC, and confusion matrix. Thresholds (0.20 and 0.50) are demonstration operating points, not clinical cutoffs. Results are written only by a completed training run to `artifacts/models/metrics.json`. Run `python scripts/evaluate_model.py` to generate held-out ROC/PR curve data.

### Actual run (UCI file downloaded and training completed)

The expired-encounter exclusion left 100,124 records (positive target share 11.34%). The grouped patient holdout contains 20,025 encounters. At the demonstration threshold of 0.50, the measured held-out results were:

| Model | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|
| Logistic Regression | 0.169 | 0.516 | 0.255 | 0.644 | 0.194 |
| Random Forest | 0.208 | 0.330 | 0.255 | 0.652 | 0.197 |
| XGBoost (selected by grouped CV PR-AUC) | 0.176 | 0.510 | 0.262 | 0.645 | 0.199 |

These are benchmark outputs on a historical, selected cohort. They do not establish clinical utility or validity. Accuracy is omitted from model selection; PR-AUC leads selection, with recall as tie-breaker.

SHAP is used when installed and supported; a model's permutation/coefficients fallback is provided for global inspection. Explanations describe associations in model output, not causes. Follow-up considerations are generic operational prompts, not patient-care recommendations.

## SQL analytics

See `sql/analytical_queries.sql`, `sql/views.sql`, and `sql/indexes.sql`. They include 15 analyses, five views, CTEs, joins, aggregations, subqueries, and window functions. `database/schema.sql` defines relational tables and constraints. `scripts/prepare_data.py` writes normalized patient, hospital, encounter, diagnosis, and medication tables.

## AI insights

The assistant retrieves aggregates from the connected database and responds with deterministic rule-based summaries. It does not transmit patient-level data to an LLM. Gemini integration is optional and intentionally not enabled by default; any future integration should receive aggregate-only, verified result rows. Prediction submission stores the score and model-run provenance but does not save the values entered into the form.

## Validation and limitations

Verified against the local PostgreSQL database: 100,124 encounters, 70,446 patients, 300,372 diagnosis rows, and 118,700 medication rows. The `hospitals` table is empty because the source has no encounter-to-facility mapping. `model_runs` contains the recorded completed training run; `readmission_predictions` stays empty until a real prediction is submitted in the app. No facility IDs, predictions, or patient data are fabricated. All 15 analytical SQL statements and all four project tests passed. The dashboard is running at `http://127.0.0.1:8501` and its overview, patient analytics, and SQL analytics pages were checked against PostgreSQL. The historical diabetes cohort has selection and temporal limitations; no prospective validation, calibration study, fairness assessment, or clinical review is provided. Never use predictions for diagnosis or treatment.
