"""
Application settings for Student Study Planner MCP.
Loads configuration from environment variables with sensible defaults.
"""

import os
from pathlib import Path
from zoneinfo import ZoneInfo
from dotenv import load_dotenv

# Base directory of the project
BASE_DIR = Path(__file__).resolve().parent.parent

# Load .env file if present
load_dotenv(BASE_DIR / ".env")

# Timezone configuration (defaults to Asia/Dhaka)
TIMEZONE_NAME: str = os.getenv("STUDY_PLANNER_TIMEZONE", "Asia/Dhaka")
TIMEZONE: ZoneInfo = ZoneInfo(TIMEZONE_NAME)

# SQLite database path
DEFAULT_DB_PATH = BASE_DIR / "database" / "study_planner.db"
DB_PATH: Path = Path(os.getenv("STUDY_PLANNER_DB_PATH", str(DEFAULT_DB_PATH)))

# Reports output directory
REPORTS_DIR: Path = Path(os.getenv("STUDY_PLANNER_REPORTS_DIR", str(BASE_DIR / "reports")))
