import os
import tempfile

# Database test terpisah, dipasang sebelum modul app diimpor
_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["MODE_SIMULASI"] = "true"
os.environ["SMS_WEBHOOK_SIGNING_KEY"] = "kunci-test"

import pytest  # noqa: E402

from app.db import Base, SessionLocal, engine  # noqa: E402


@pytest.fixture
def db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as sesi:
        yield sesi
