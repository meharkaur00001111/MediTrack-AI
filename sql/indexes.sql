CREATE INDEX IF NOT EXISTS idx_encounters_patient ON encounters(patient_id);
CREATE INDEX IF NOT EXISTS idx_encounters_readmitted ON encounters(readmitted_30d);
CREATE INDEX IF NOT EXISTS idx_encounters_admission_disposition ON encounters(admission_type_id, discharge_disposition_id);
CREATE INDEX IF NOT EXISTS idx_encounters_month ON encounters(admission_month);
CREATE INDEX IF NOT EXISTS idx_diagnoses_code ON diagnoses(diagnosis_code);
CREATE INDEX IF NOT EXISTS idx_predictions_probability ON readmission_predictions(probability DESC);
CREATE INDEX IF NOT EXISTS idx_predictions_created ON readmission_predictions(created_at DESC);
