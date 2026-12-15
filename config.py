import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
DATABASE_URL = os.getenv("DATABASE_URL")
DATA_PATH = ROOT / os.getenv("DATA_PATH", "data/raw/diabetic_data.csv")
ARTIFACT_DIR = ROOT / os.getenv("ARTIFACT_DIR", "artifacts/models")
MEDIUM_THRESHOLD = float(os.getenv("RISK_MEDIUM_THRESHOLD", "0.20"))
HIGH_THRESHOLD = float(os.getenv("RISK_HIGH_THRESHOLD", "0.50"))
