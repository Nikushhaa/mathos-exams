from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture()
def tmp_home(tmp_path, monkeypatch):
    """Isolated user-data dir: tests never touch real progress."""
    monkeypatch.setenv("MATHOS_HOME", str(tmp_path / "home"))
    return tmp_path / "home"


@pytest.fixture()
def app(tmp_home):
    from mathos.app import Application
    from mathos.core.paths import AppPaths

    return Application.build(AppPaths(resources=ROOT, user_data=tmp_home))


@pytest.fixture()
def api(app):
    from mathos.api import Api

    return Api(app)
