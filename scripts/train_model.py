import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.models.train import train
import json
from config import ARTIFACT_DIR
from src.predictions.service import persist_model_run
selected, metrics = train()
report = json.loads((ARTIFACT_DIR / "metrics.json").read_text(encoding="utf-8"))
run_id = persist_model_run(report)
print(json.dumps({"selected_model": selected, "model_run_id": run_id, "metrics": metrics}, indent=2))
