import json
import sys

from mathos.api import Api, endpoint_names
from mathos.core.config import Settings, SettingsStore
from mathos.core.paths import default_user_data_dir


def test_user_data_dir_respects_override(tmp_home):
    assert default_user_data_dir() == tmp_home.resolve()


def test_windows_user_data_dir(monkeypatch, tmp_path):
    monkeypatch.delenv("MATHOS_HOME", raising=False)
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("APPDATA", str(tmp_path))
    assert default_user_data_dir() == tmp_path / "MathOS"


def test_frozen_resources(monkeypatch, tmp_path):
    from mathos.core import paths
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert paths.resource_root() == tmp_path


def test_settings_roundtrip_and_clamping(tmp_path):
    store = SettingsStore(tmp_path / "settings.json")
    s = Settings(preferred_difficulty=0, theme="neon")
    store.save(s)
    loaded = store.load()
    assert loaded.preferred_difficulty == 1 and loaded.theme == "dark"


def test_settings_keep_unknown_keys(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"preferred_difficulty": 4, "future_option": [1, 2]}), encoding="utf-8")
    store = SettingsStore(path)
    s = store.load()
    store.save(s)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["future_option"] == [1, 2] and data["preferred_difficulty"] == 4


def test_corrupt_settings_fall_back_to_defaults(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text("{oops", encoding="utf-8")
    s = SettingsStore(path).load()
    assert s.preferred_difficulty == 2
    assert (tmp_path / "settings.json.corrupt").exists()


def test_app_builds_into_isolated_home(app, tmp_home):
    assert app.validation.ok, app.validation.summary()
    assert (tmp_home / "logs").is_dir() and (tmp_home / "backups").is_dir()


def test_api_envelopes(api):
    info = api.app_info()
    assert info["ok"] and info["data"]["content"]["formulas"] >= 8

    tree = api.get_curriculum()["data"]
    assert len(tree) == 10 and all(c["topics"] for c in tree)

    topic = api.get_topic("pythagorean-theorem")["data"]
    assert "triangles" in [p["id"] for p in topic["prerequisite_topics"]]
    assert "pythagorean-theorem" in [f["id"] for f in topic["formula_cards"]]

    formula = api.get_formula("triangle-area")["data"]
    assert formula["latex"] and formula["related_cards"]

    missing = api.get_formula("nope")
    assert not missing["ok"] and missing["error"]["code"] == "not_found" and missing["error"]["message_ka"]


def test_api_settings_persist(api, app):
    saved = api.save_settings({"preferred_difficulty": 5, "animations": False})["data"]
    assert saved["preferred_difficulty"] == 5
    loaded = SettingsStore(app.paths.settings_file).load()
    assert loaded.preferred_difficulty == 5 and loaded.animations is False


def test_api_check_answer(api):
    r = api.check_answer({"kind": "number", "value": "5/4"}, "1 1/4")["data"]
    assert r["correct"] and r["understood"]


def test_api_malformed_requests_are_rejected_clearly(api):
    r = api.check_answer({"kind": "number"}, "1")  # missing value
    assert not r["ok"] and r["error"]["code"] == "bad_request" and r["error"]["message_ka"]
    r = api.app_info("unexpected")                  # wrong number of arguments
    assert not r["ok"] and r["error"]["code"] == "bad_request"


def test_api_internal_errors_are_contained(api, monkeypatch):
    import mathos.api as api_module

    def boom(*_a, **_k):
        raise RuntimeError("unexpected")
    monkeypatch.setattr(api_module, "check_answer", boom)
    r = api.check_answer({"kind": "number", "value": "1"}, "1")
    assert not r["ok"] and r["error"]["code"] == "internal" and r["error"]["message_ka"]


def test_endpoint_registry_matches_public_methods():
    public = {n for n in dir(Api) if not n.startswith("_")}
    assert set(endpoint_names()) == public, "every public Api method must be an @_endpoint"
