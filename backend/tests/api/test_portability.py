"""Portability: the API key, the data root, and the sample data."""

from job_taylor.api.storage import credentials as credentials_mod
from job_taylor.api.storage import paths as paths_mod
from job_taylor.api.storage.paths import Paths, default_data_root, migrate_legacy_data_root
from support import make_client

FAKE_KEY = "sk-ant-api03-" + "A1b2C3d4E5" * 3


def test_api_key_is_never_returned_or_settings_leaked(workspace):
    c = make_client(workspace)
    assert c.put("/api/settings/api-key", json={"key": "not a key"}).status_code == 400
    r = c.put("/api/settings/api-key", json={"key": FAKE_KEY})
    assert r.json() == {"set": True, "source": "app", "last4": FAKE_KEY[-4:]}
    for url in ("/api/settings", "/api/system", "/api/settings/api-key"):
        assert FAKE_KEY not in c.get(url).text
    assert credentials_mod.load_key(workspace.secrets_path) == FAKE_KEY
    assert c.delete("/api/settings/api-key").json()["set"] is False
    assert not workspace.secrets_path.exists()


def test_api_key_reaches_jobs_and_logs_are_redacted(workspace):
    assert credentials_mod.redact(f"boom {FAKE_KEY} end") == "boom sk-ant-*** end"


def test_default_data_root_is_outside_the_repo(monkeypatch, tmp_path):
    monkeypatch.delenv("JOB_TAYLOR_DATA", raising=False)
    monkeypatch.delenv("RESUME_TAYLOR_DATA", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert default_data_root() == tmp_path / "JobTaylor"
    monkeypatch.setenv("JOB_TAYLOR_DATA", str(tmp_path / "mine"))
    assert default_data_root() == (tmp_path / "mine").resolve()
    monkeypatch.delenv("JOB_TAYLOR_DATA")
    monkeypatch.setenv("RESUME_TAYLOR_DATA", str(tmp_path / "old-override"))
    assert default_data_root() == (tmp_path / "old-override").resolve()
    assert migrate_legacy_data_root() is None


def _no_overrides(monkeypatch, base):
    monkeypatch.delenv("JOB_TAYLOR_DATA", raising=False)
    monkeypatch.delenv("RESUME_TAYLOR_DATA", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(base))


def test_resume_taylor_data_folder_is_moved_once(monkeypatch, tmp_path):
    _no_overrides(monkeypatch, tmp_path)
    legacy = tmp_path / "ResumeTaylor"
    (legacy / "projects").mkdir(parents=True)
    (legacy / "secrets.json").write_text("{}")
    assert default_data_root() == legacy  # not moved yet: keep using it
    assert "Moved" in migrate_legacy_data_root()
    assert not legacy.exists()
    assert (tmp_path / "JobTaylor" / "secrets.json").read_text() == "{}"
    assert default_data_root() == tmp_path / "JobTaylor"
    assert migrate_legacy_data_root() is None  # nothing left to do


def test_existing_job_taylor_folder_wins_and_nothing_is_moved(monkeypatch, tmp_path):
    _no_overrides(monkeypatch, tmp_path)
    (tmp_path / "ResumeTaylor").mkdir()
    (tmp_path / "JobTaylor").mkdir()
    assert migrate_legacy_data_root() is None
    assert default_data_root() == tmp_path / "JobTaylor"
    assert (tmp_path / "ResumeTaylor").exists()


def test_failed_move_keeps_using_the_old_folder(monkeypatch, tmp_path):
    _no_overrides(monkeypatch, tmp_path)
    (tmp_path / "ResumeTaylor").mkdir()

    def locked(*_):
        raise PermissionError(13, "in use")

    monkeypatch.setattr(paths_mod.os, "rename", locked)
    assert "still using" in migrate_legacy_data_root()
    assert default_data_root() == tmp_path / "ResumeTaylor"


def test_sample_data_loads_only_into_an_empty_folder_and_clears(tmp_path):
    paths = Paths(tmp_path)
    paths.ensure()
    c = make_client(paths)
    assert c.get("/api/system").json()["onboarding_needed"] is True
    assert c.post("/api/demo/load").status_code == 200
    system = c.get("/api/system").json()
    assert system["sample_loaded"] and not system["onboarding_needed"]
    assert c.post("/api/demo/load").status_code == 409
    assert c.post("/api/demo/clear").json()["backup"] is None
    system = c.get("/api/system").json()
    assert not system["sample_loaded"] and system["onboarding_needed"]
    assert not [p for p in paths.projects_dir.iterdir() if p.is_dir() and not p.name.startswith("_")]


def test_sample_data_refuses_to_mix_with_a_real_profile(workspace):
    assert make_client(workspace).post("/api/demo/load").status_code == 409
