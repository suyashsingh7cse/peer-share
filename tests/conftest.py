import os
import shutil
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

os.environ["PEERSHARE_TESTING"] = "true"
os.environ["SECRET_KEY"] = "test-secret-key"

from peershare.app import create_app  # noqa: E402
from peershare.config import TestingConfig  # noqa: E402


@pytest.fixture()
def temp_data_dir():
    tmp_dir = tempfile.mkdtemp()
    yield tmp_dir
    shutil.rmtree(tmp_dir, ignore_errors=True)


@pytest.fixture()
def app(temp_data_dir, monkeypatch):
    monkeypatch.setenv("PEERSHARE_DATA_DIR", temp_data_dir)

    class _Config(TestingConfig):
        from pathlib import Path
        DATA_DIR = Path(temp_data_dir)
        UPLOAD_FOLDER = DATA_DIR / "uploads"
        DOWNLOAD_FOLDER = DATA_DIR / "downloads"
        LOCAL_STORAGE_DIR = DATA_DIR / "storage"
        PORT = 5111
        PUBLIC_URL = "http://127.0.0.1:5111"

    flask_app = create_app(_Config)
    flask_app.config.update(TESTING=True)
    return flask_app


@pytest.fixture()
def client(app):
    return app.test_client()
