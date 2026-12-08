"""Caminhos locais compartilhados, independentes do diretório de execução."""
from pathlib import Path

from dotenv import load_dotenv

APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = APP_DIR.parent
ENV_PATH = PROJECT_ROOT / ".env"
DB_PATH = APP_DIR / "db.json"
MEMORY_DB_PATH = APP_DIR / "memory.db"
MEMORY_DB_URL = f"sqlite:///{MEMORY_DB_PATH.as_posix()}"

# Variáveis já definidas no ambiente têm precedência sobre o arquivo local.
load_dotenv(dotenv_path=ENV_PATH, override=False)
