#!/usr/bin/env bash
set -euo pipefail
SCRIPT_PATH="$1"
OUT_JSON="$2"

docker_args=(run --rm -i --init --network bridge -w /workspace -v "${PWD}:/workspace")
if [ -e "${HOME}/.config/earthengine" ]; then
  docker_args+=(-v "${HOME}/.config/earthengine:/root/.config/earthengine:ro")
fi
if [ -e "${HOME}/.config/gcloud" ]; then
  docker_args+=(-v "${HOME}/.config/gcloud:/root/.config/gcloud:ro")
fi
for var in GEE_PROJECT EARTHENGINE_PROJECT GEE_SERVICE_ACCOUNT EE_SERVICE_ACCOUNT; do
  if [ -n "${!var+x}" ]; then
    docker_args+=(-e "$var")
  fi
done
if [ -n "${GOOGLE_APPLICATION_CREDENTIALS:-}" ] && [ -f "${GOOGLE_APPLICATION_CREDENTIALS}" ]; then
  docker_args+=(-v "${GOOGLE_APPLICATION_CREDENTIALS}:/run/geostars_secrets/GOOGLE_APPLICATION_CREDENTIALS:ro")
  docker_args+=(-e GOOGLE_APPLICATION_CREDENTIALS=/run/geostars_secrets/GOOGLE_APPLICATION_CREDENTIALS)
fi
if [ -n "${GEE_PRIVATE_KEY_PATH:-}" ] && [ -f "${GEE_PRIVATE_KEY_PATH}" ]; then
  docker_args+=(-v "${GEE_PRIVATE_KEY_PATH}:/run/geostars_secrets/GEE_PRIVATE_KEY_PATH:ro")
  docker_args+=(-e GEE_PRIVATE_KEY_PATH=/run/geostars_secrets/GEE_PRIVATE_KEY_PATH)
fi

docker "${docker_args[@]}" geostars-skill-gee-analysis:latest python - "$SCRIPT_PATH" "$OUT_JSON" << 'PYEOF'
import contextlib
import importlib.util
import io
import json
import sys
import time
import traceback
from pathlib import Path
from gee_analysis.auth import initialize_gee

script_path = Path(sys.argv[1])
out_json = Path(sys.argv[2])
out_json.parent.mkdir(parents=True, exist_ok=True)

t0 = time.monotonic()
stdout_buf = io.StringIO()
stderr_buf = io.StringIO()
payload = {
    "script_path": str(script_path),
    "exec_ok": False,
    "stdout": "",
    "stderr": "",
    "return_value": None,
    "error": None,
    "traceback": None,
    "duration_s": 0.0,
}

try:
    initialize_gee()
    spec = importlib.util.spec_from_file_location("candidate_gee_codegen", script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load script: {script_path}")
    mod = importlib.util.module_from_spec(spec)
    with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
        spec.loader.exec_module(mod)
        if not hasattr(mod, "gee_main"):
            raise AttributeError("Script does not define gee_main()")
        ret = mod.gee_main()
    payload["exec_ok"] = True
    try:
        json.dumps(ret)
        payload["return_value"] = ret
    except TypeError:
        if isinstance(ret, tuple) and len(ret) >= 1:
            payload["return_value"] = {"result_xml": str(ret[0]), "type": "tuple_with_map"}
        else:
            payload["return_value"] = repr(ret)
except Exception as exc:
    payload["exec_ok"] = False
    payload["error"] = f"{type(exc).__name__}: {exc}"
    payload["traceback"] = traceback.format_exc()

payload["duration_s"] = round(time.monotonic() - t0, 4)
payload["stdout"] = stdout_buf.getvalue()
payload["stderr"] = stderr_buf.getvalue()
out_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
print(json.dumps({"exec_ok": payload["exec_ok"], "duration_s": payload["duration_s"], "error": payload["error"]}))
PYEOF
