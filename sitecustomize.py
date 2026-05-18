import json
import os
import sys
import time
from pathlib import Path

# region agent log
try:
    log_path = Path(__file__).resolve().parent / "debug-8c697b.log"
    payload = {
        "sessionId": "8c697b",
        "runId": "pre-fix",
        "hypothesisId": "H1_H2_H3",
        "location": "sitecustomize.py:1",
        "message": "python_process_bootstrap",
        "data": {
            "cwd": os.getcwd(),
            "argv": sys.argv,
            "sys_path_head": sys.path[:5],
            "python_executable": sys.executable,
            "pythonpath_env_set": bool(os.environ.get("PYTHONPATH")),
        },
        "timestamp": int(time.time() * 1000),
    }
    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(payload, ensure_ascii=True) + "\n")
except Exception:
    pass
# endregion
