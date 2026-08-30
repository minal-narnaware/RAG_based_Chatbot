from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DATA_RAW = DATA_DIR / "raw"
DATA_CHUNKS = DATA_DIR / "chunks"
DATA_EMBEDDINGS = DATA_DIR / "embeddings"
DATA_CHROMA = DATA_DIR / "chroma"
