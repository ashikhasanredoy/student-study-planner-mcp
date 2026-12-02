"""
Pytest fixtures for isolated database testing.
"""

import pytest
import database.database as db_module
from database.database import init_db


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    """Point DB_PATH to a fresh temporary SQLite file for every test."""
    test_db = tmp_path / "test_study_planner.db"
    monkeypatch.setattr(db_module, "DB_PATH", test_db)
    init_db(test_db)
    return test_db
