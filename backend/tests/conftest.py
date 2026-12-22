import os
import tempfile

import pytest

# Set storage before application import, keeping tests away from the real workspace.
os.environ["CODESHIELD_ALLOWED_HOSTS"] = "testserver,localhost,127.0.0.1"
os.environ["CODESHIELD_DATA"] = tempfile.mkdtemp(prefix="codeshield-tests-")
from fastapi.testclient import TestClient

from app import database as db
from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as instance:
        yield instance
    with db.Session.begin() as session:
        for table in reversed(db.Base.metadata.sorted_tables):
            session.execute(table.delete())
