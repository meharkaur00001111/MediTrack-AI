CREATE TABLE IF NOT EXISTS patients (
  patient_id BIGINT PRIMARY KEY,
  race VARCHAR(40), gender VARCHAR(20), age_group VARCHAR(20)
);
CREATE TABLE IF NOT EXISTS hospitals (
  hospital_id INTEGER PRIMARY KEY,
  source_name VARCHAR(100) NOT NULL
);
CREATE TABLE IF NOT EXISTS encounters (
  encounter_id BIGINT PRIMARY KEY,
  patient_id BIGINT NOT NULL REFERENCES patients(patient_id),
  hospital_id INTEGER REFERENCES hospitals(hospital_id),
  admission_type_id INTEGER,
  discharge_disposition_id INTEGER,
  admission_source_id INTEGER,
  time_in_hospital INTEGER CHECK (time_in_hospital >= 0),
  num_lab_procedures INTEGER, num_procedures INTEGER, num_medications INTEGER,
  number_outpatient INTEGER, number_emergency INTEGER, number_inpatient INTEGER,
  number_diagnoses INTEGER, diabetes_medication_changed BOOLEAN,
  readmitted_30d BOOLEAN NOT NULL,
  readmission_label VARCHAR(8),
  admission_month INTEGER,
  source_row_hash VARCHAR(64)
);
CREATE TABLE IF NOT EXISTS diagnoses (
  encounter_id BIGINT REFERENCES encounters(encounter_id) ON DELETE CASCADE,
  diagnosis_position SMALLINT CHECK (diagnosis_position BETWEEN 1 AND 3),
  diagnosis_code VARCHAR(20), PRIMARY KEY(encounter_id, diagnosis_position)
);
CREATE TABLE IF NOT EXISTS medications (
  encounter_id BIGINT REFERENCES encounters(encounter_id) ON DELETE CASCADE,
  medication_name VARCHAR(80), medication_status VARCHAR(30),
  PRIMARY KEY(encounter_id, medication_name)
);
CREATE TABLE IF NOT EXISTS model_runs (
  model_run_id BIGSERIAL PRIMARY KEY, model_name VARCHAR(80) NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
  train_rows INTEGER NOT NULL, test_rows INTEGER NOT NULL,
  metrics JSONB NOT NULL, threshold DOUBLE PRECISION NOT NULL
);
CREATE TABLE IF NOT EXISTS readmission_predictions (
  prediction_id BIGSERIAL PRIMARY KEY,
  encounter_id BIGINT REFERENCES encounters(encounter_id),
  model_run_id BIGINT REFERENCES model_runs(model_run_id),
  probability DOUBLE PRECISION NOT NULL CHECK(probability BETWEEN 0 AND 1),
  risk_category VARCHAR(10) NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
