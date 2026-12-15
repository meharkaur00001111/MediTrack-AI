import json
from sqlalchemy import text
from config import ARTIFACT_DIR, HIGH_THRESHOLD
from database.connection import get_engine

def _insert_model_run(conn, report):
    model_name = report["selected_model"]
    metrics = report["models"][model_name]
    return conn.execute(text("""
        INSERT INTO model_runs(model_name, train_rows, test_rows, metrics, threshold)
        VALUES (:name, :train_rows, :test_rows, CAST(:metrics AS JSONB), :threshold)
        RETURNING model_run_id
    """), {
        "name": model_name,
        "train_rows": report["rows"] - report["test_rows"],
        "test_rows": report["test_rows"],
        "metrics": json.dumps(metrics),
        "threshold": HIGH_THRESHOLD,
    }).scalar_one()

def persist_model_run(report=None):
    """Record metrics from a completed training run in PostgreSQL."""
    if report is None:
        report = json.loads((ARTIFACT_DIR / "metrics.json").read_text(encoding="utf-8"))
    with get_engine().begin() as conn:
        return _insert_model_run(conn, report)

def persist_prediction(probability, risk_category):
    """Persist model provenance and score only; never persist entered feature values."""
    report = json.loads((ARTIFACT_DIR / "metrics.json").read_text(encoding="utf-8"))
    model_name = report["selected_model"]
    with get_engine().begin() as conn:
        model_run_id = conn.execute(text("SELECT model_run_id FROM model_runs WHERE model_name=:name ORDER BY created_at DESC LIMIT 1"), {"name": model_name}).scalar()
        if model_run_id is None:
            model_run_id = _insert_model_run(conn, report)
        conn.execute(text("""
            INSERT INTO readmission_predictions(model_run_id, probability, risk_category)
            VALUES (:run_id, :probability, :category)
        """), {"run_id": model_run_id, "probability": float(probability), "category": risk_category})
    return model_run_id
