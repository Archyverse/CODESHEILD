"""Small, environment-based configuration; defaults suit a local laptop."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(os.getenv("CODESHIELD_DATA", str(ROOT / "data"))).resolve()
DATA.mkdir(parents=True, exist_ok=True)
MAX_UPLOAD = int(os.getenv("MAX_UPLOAD_BYTES", "5242880"))
MAX_EXTRACTED = int(os.getenv("MAX_EXTRACTED_BYTES", "15728640"))
MAX_FILE = int(os.getenv("MAX_FILE_BYTES", "524288"))
MAX_FILES = int(os.getenv("MAX_FILES", "200"))
SCAN_SECONDS = int(os.getenv("SCAN_SECONDS", "45"))
RETENTION_HOURS = int(os.getenv("RETENTION_HOURS", "24"))
MODEL_DIR = Path(os.getenv("CODESHIELD_MODEL_DIR", str(ROOT / "ml/artifacts/selected")))
EXTENSIONS = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".html": "html",
    ".sql": "sql",
    ".json": "json",
}
IGNORE = {".git", "node_modules", ".venv", "venv", "dist", "build", "coverage", "__pycache__", "vendor"}

ALLOWED_HOSTS = set(os.getenv("CODESHIELD_ALLOWED_HOSTS", "localhost,127.0.0.1,::1").split(","))
