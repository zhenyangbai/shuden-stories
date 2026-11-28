"""Environment configuration loader for the Shuden Stories pipeline."""
import os
import pathlib

_PIPELINE_DIR = pathlib.Path(__file__).resolve().parent
_REPO_ROOT = _PIPELINE_DIR.parent
_LOADED = False


def load_dotenv() -> None:
    """Load KEY=VALUE pairs from repo-root or pipeline .env without overriding existing env vars."""
    global _LOADED
    if _LOADED:
        return
    _LOADED = True
    for candidate in (_REPO_ROOT / ".env", _PIPELINE_DIR / ".env"):
        if not candidate.is_file():
            continue
        for raw_line in candidate.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            if key.startswith("export "):
                key = key[7:].strip()
            val = val.strip().strip('"').strip("'")
            os.environ.setdefault(key, val)


def gcp_project() -> str:
    """Return GOOGLE_CLOUD_PROJECT from environment or .env, raising a clear error if unset."""
    load_dotenv()
    project = os.environ.get("GOOGLE_CLOUD_PROJECT", "").strip()
    if not project:
        raise RuntimeError(
            "GOOGLE_CLOUD_PROJECT is not set. Export it or define it in .env (see .env.example)."
        )
    return project
