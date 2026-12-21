import os
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
_db = Path(tempfile.gettempdir()) / "eduplatform_test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_db}"

from fastapi.testclient import TestClient  # noqa: E402

from app.core.database import Database  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def db():
    database = Database()
    database.drop_all()
    database.create_all()
    session = database.session()
    yield session
    session.close()


@pytest.fixture()
def client(db):
    with TestClient(app) as c:
        yield c
