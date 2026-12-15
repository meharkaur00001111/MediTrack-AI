import hashlib
import pandas as pd

TARGET = "readmitted_30d"
ID_COLUMNS = ["encounter_id", "patient_nbr", "readmitted"]
DROP_COLUMNS = ID_COLUMNS + ["weight", "payer_code", "medical_specialty", "examide", "citoglipton"]

def load_and_validate(path):
    df = pd.read_csv(path, na_values=["?"], low_memory=False)
    required = {"encounter_id", "patient_nbr", "readmitted", "time_in_hospital"}
    missing = required - set(df.columns)
    if missing: raise ValueError(f"Missing required columns: {sorted(missing)}")
    df = df.drop_duplicates(subset=["encounter_id"]).copy()
    df = df[df.readmitted.isin(["<30", ">30", "NO"])].copy()
    # Expired encounters cannot be followed by readmission; exclude from the modeling cohort.
    df = df[df.discharge_disposition_id.astype(str) != "11"].copy()
    df[TARGET] = (df.readmitted == "<30").astype("int8")
    return df

def feature_frame(df):
    excluded = [c for c in DROP_COLUMNS + [TARGET, "discharge_disposition_id"] if c in df]
    X = df.drop(columns=excluded).copy()
    # Identifiers cannot be model predictors. Keep encounter and patient keys only for grouping/storage.
    X = X.drop(columns=[c for c in ["encounter_id", "patient_nbr"] if c in X], errors="ignore")
    for col in ["admission_type_id", "admission_source_id"]:
        if col in X: X[col] = X[col].astype("string")
    return X, df[TARGET]

def patient_group_split(df, test_size=.2, random_state=42):
    """Return stratified, patient-disjoint indices (size is approximately test_size)."""
    from sklearn.model_selection import StratifiedGroupKFold
    folds = max(2, round(1 / test_size))
    splitter = StratifiedGroupKFold(n_splits=folds, shuffle=True, random_state=random_state)
    train, test = next(splitter.split(df, df[TARGET], groups=df.patient_nbr))
    return train, test

def row_hash(row):
    return hashlib.sha256("|".join(map(str, row)).encode()).hexdigest()
