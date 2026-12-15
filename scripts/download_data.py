from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile
from io import BytesIO
import shutil
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DATA_PATH

URL = "https://archive.ics.uci.edu/static/public/296/diabetes%2B130-us%2Bhospitals%2Bfor%2Byears%2B1999-2008.zip"

def main():
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DATA_PATH.exists():
        raise SystemExit(f"Refusing to overwrite existing dataset: {DATA_PATH}")
    print(f"Downloading UCI dataset to {DATA_PATH.parent}")
    with urlopen(URL, timeout=60) as response:
        archive = ZipFile(BytesIO(response.read()))
    source = next((n for n in archive.namelist() if n.lower().endswith("diabetic_data.csv")), None)
    if not source:
        raise RuntimeError("Dataset archive did not contain diabetic_data.csv")
    with archive.open(source) as src, DATA_PATH.open("wb") as dst:
        shutil.copyfileobj(src, dst)
    print(f"Saved {DATA_PATH}; review source terms at the UCI dataset page before reuse.")

if __name__ == "__main__": main()
