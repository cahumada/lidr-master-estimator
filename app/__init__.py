from __future__ import annotations

import json
import site
import time
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_REAL_APP_DIR = _ROOT / "estimador-cag" / "app"
_REAL_SITE_PACKAGES = _ROOT / "estimador-cag" / ".venv" / "Lib" / "site-packages"

# Allow `import app.*` from repo root by delegating submodules to estimador-cag/app.
__path__ = [str(_REAL_APP_DIR)]

if _REAL_SITE_PACKAGES.is_dir():
    site.addsitedir(str(_REAL_SITE_PACKAGES))

# region agent log
try:
    _payload = {
        "sessionId": "8c697b",
        "runId": "post-fix",
        "hypothesisId": "H1",
        "location": "app/__init__.py:1",
        "message": "root_app_shim_loaded",
        "data": {
            "real_app_dir_exists": _REAL_APP_DIR.is_dir(),
            "real_app_dir": str(_REAL_APP_DIR),
            "site_packages_dir_exists": _REAL_SITE_PACKAGES.is_dir(),
            "site_packages_dir": str(_REAL_SITE_PACKAGES),
        },
        "timestamp": int(time.time() * 1000),
    }
    _log_path = _ROOT / "debug-8c697b.log"
    with _log_path.open("a", encoding="utf-8") as _f:
        _f.write(json.dumps(_payload, ensure_ascii=True) + "\n")
except Exception:
    pass
# endregion
