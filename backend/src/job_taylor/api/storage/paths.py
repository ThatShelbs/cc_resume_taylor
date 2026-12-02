"""Where Job Taylor reads and writes. One object, so tests can point it at a
temp directory while still running the real pipeline scripts.

The data folder keeps the long-standing folder names `resume_input/` and `resume_archive/`
(existing users' data lives there); the command-line workflow's repo folders are
`workspace/input|output|archive` (see config.py)."""

import os
from dataclasses import dataclass
from pathlib import Path

from .fs import long_path


@dataclass(frozen=True)
class Paths:
    data_root: Path

    def __post_init__(self):
        # Every path derived from here is extended-length on Windows, so a
        # deep data folder can't hit MAX_PATH. Anything handed to Word or
        # shown to the user goes through plain_path() first.
        object.__setattr__(self, "data_root", long_path(Path(self.data_root)))

    @property
    def input_dir(self) -> Path:
        return self.data_root / "resume_input"

    @property
    def archive_dir(self) -> Path:
        return self.data_root / "resume_archive"

    @property
    def originals_dir(self) -> Path:
        return self.input_dir / "originals"

    @property
    def projects_dir(self) -> Path:
        return self.data_root / "projects"

    @property
    def trash_dir(self) -> Path:
        return self.projects_dir / "_trash"

    @property
    def fact_bank_path(self) -> Path:
        return self.input_dir / "fact_bank.yaml"

    @property
    def deny_path(self) -> Path:
        return self.data_root / "do_not_claim.txt"

    @property
    def settings_path(self) -> Path:
        return self.data_root / "app_settings.json"

    @property
    def secrets_path(self) -> Path:
        return self.data_root / "secrets.json"

    @property
    def sample_marker(self) -> Path:
        return self.data_root / ".sample_data.json"

    @property
    def scratch_dir(self) -> Path:
        return self.data_root / ".job_taylor_tmp"

    # The pipeline always runs from the code checkout, as `python <these args>`.
    @property
    def generator_command(self) -> list[str]:
        return ["-m", "job_taylor.pipeline"]

    @property
    def fact_bank_command(self) -> list[str]:
        return ["-m", "job_taylor.pipeline.build_fact_bank"]

    @property
    def interview_command(self) -> list[str]:
        return ["-m", "job_taylor.pipeline.interview"]

    @property
    def job_search_dir(self) -> Path:
        return self.data_root / "job_search"

    @property
    def search_command(self) -> list[str]:
        return ["-m", "job_taylor.search"]

    @property
    def search_login_command(self) -> list[str]:
        return ["-m", "job_taylor.search.browser", "login"]

    @property
    def search_discover_command(self) -> list[str]:
        return ["-m", "job_taylor.search.discover"]

    @property
    def search_suggest_command(self) -> list[str]:
        return ["-m", "job_taylor.search.suggest"]

    @property
    def search_draft_command(self) -> list[str]:
        return ["-m", "job_taylor.search.draft_prefs"]

    def latest(self, prefix: str, exts: tuple = (".docx",)) -> Path | None:
        """Newest resume_input/<prefix>* by modification time, like find_latest()."""
        if not self.input_dir.exists():
            return None
        candidates = [
            p for p in self.input_dir.glob(f"{prefix}*") if p.is_file() and p.suffix.lower() in exts
        ]
        return max(candidates, key=lambda p: p.stat().st_mtime) if candidates else None

    def ensure(self) -> None:
        for d in (self.input_dir, self.archive_dir, self.projects_dir):
            d.mkdir(parents=True, exist_ok=True)


DATA_FOLDER = "JobTaylor"
# The folder name used while the app was called Resume Taylor. Existing users' data
# is moved from here on launch (migrate_legacy_data_root); until then it is still used.
LEGACY_DATA_FOLDER = "ResumeTaylor"
LEGACY_DATA_ENV = "RESUME_TAYLOR_DATA"


def _data_base() -> Path:
    return Path(os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share"))


def default_data_root() -> Path:
    """Personal data lives outside the code folder so a re-download, `git pull`
    or accidental `git add .` can never touch it (and it stays off OneDrive's
    long paths). JOB_TAYLOR_DATA (or the older RESUME_TAYLOR_DATA) overrides;
    --data-root overrides that. Without an override, a Resume Taylor folder that
    has not been moved yet is still used, so no one ever sees an empty app."""
    override = (os.environ.get("JOB_TAYLOR_DATA") or os.environ.get(LEGACY_DATA_ENV) or "").strip()
    if override:
        return Path(override).expanduser().resolve()
    base = _data_base()
    new, legacy = base / DATA_FOLDER, base / LEGACY_DATA_FOLDER
    if not new.exists() and legacy.is_dir():
        return legacy
    return new


def migrate_legacy_data_root() -> str | None:
    """Rename the Resume Taylor data folder to JobTaylor once, if that is all there is.
    A plain rename (same parent folder), so it either fully happens or not at all; if it
    fails (a file is open, an old copy of the app is still running) the old folder simply
    keeps being used and the next launch tries again. Returns a line for the console, or
    None when there was nothing to do."""
    if (os.environ.get("JOB_TAYLOR_DATA") or os.environ.get(LEGACY_DATA_ENV) or "").strip():
        return None
    base = _data_base()
    new, legacy = base / DATA_FOLDER, base / LEGACY_DATA_FOLDER
    if new.exists() or not legacy.is_dir():
        return None
    try:
        os.rename(legacy, new)
    except OSError as e:
        return f"Could not move your data from {legacy} to {new} ({e.strerror or e}); still using {legacy}."
    return f"Moved your data from {legacy} to {new}."


def default_paths() -> Paths:
    return Paths(default_data_root())
