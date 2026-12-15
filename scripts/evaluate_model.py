"""Rebuild patient-disjoint holdout curves for the saved selected model."""
import json
import sys
from pathlib import Path
import joblib
from sklearn.metrics import roc_curve, precision_recall_curve
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DATA_PATH, ARTIFACT_DIR
from src.data.prepare import load_and_validate, feature_frame, patient_group_split

def main():
    data = load_and_validate(DATA_PATH)
    X, y = feature_frame(data)
    _, test_idx = patient_group_split(data)
    X_test, y_test = X.iloc[test_idx], y.iloc[test_idx]
    pipeline = joblib.load(ARTIFACT_DIR / "pipeline.joblib")
    probability = pipeline.predict_proba(X_test)[:, 1]
    fpr, tpr, _ = roc_curve(y_test, probability)
    precision, recall, _ = precision_recall_curve(y_test, probability)
    curves = {"roc": {"fpr": fpr.tolist(), "tpr": tpr.tolist()},
              "pr": {"precision": precision.tolist(), "recall": recall.tolist()}}
    (ARTIFACT_DIR / "curves.json").write_text(json.dumps(curves))
    print("Saved held-out ROC and precision-recall curve coordinates.")

if __name__ == "__main__": main()
