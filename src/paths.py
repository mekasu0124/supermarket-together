import json
import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel

APP_DIR = Path.home() / ".meks-apps" / "supermarket-together"
ENV_FILE = APP_DIR / ".env"
CONFIG_FILE = APP_DIR / "config.json"
DB_FILE = APP_DIR / "main.db"
SEED_FILE = Path(__file__).resolve().parents[1] / "inventory.json"


class AppConfig(BaseModel):
    theme: str = "dark"
    currency: str = "$"
    window_width: int = 1180
    window_height: int = 760
    days_per_year: int = 365


def ensure_home() -> None:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    if not ENV_FILE.exists():
        ENV_FILE.write_text(
            f"APP_HOME={APP_DIR}\nDB_URL=sqlite:///{DB_FILE}\nLOG_LEVEL=INFO\n"
        )
    if not CONFIG_FILE.exists():
        CONFIG_FILE.write_text(AppConfig().model_dump_json(indent=4))
    load_dotenv(ENV_FILE)


def load_config() -> AppConfig:
    ensure_home()
    return AppConfig(**json.loads(CONFIG_FILE.read_text()))


def db_url() -> str:
    ensure_home()
    return os.getenv("DB_URL", f"sqlite:///{DB_FILE}")
