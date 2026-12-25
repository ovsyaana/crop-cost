import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PyQt5.QtWidgets import QApplication
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import chart_tab
import database
import input_tab


@pytest.fixture(scope="session", autouse=True)
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def clean_db(monkeypatch, tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'harvest.db'}")
    database.Base.metadata.create_all(engine)
    test_session = sessionmaker(bind=engine)
    for module in (database, input_tab, chart_tab):
        monkeypatch.setattr(module, "Session", test_session)
    yield test_session
    engine.dispose()
