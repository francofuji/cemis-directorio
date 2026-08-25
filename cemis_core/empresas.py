"""cemis_core.empresas — carga de empresas_data.json, la fuente de verdad del
directorio de empresas. Extraído de generate.py (2026-08-24) para que
generate.py y mcp_server/server.py compartan la misma lectura sin que uno
dependa del otro."""

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EMPRESAS_JSON = PROJECT_ROOT / "empresas_data.json"


def load_empresas():
    try:
        with open(EMPRESAS_JSON, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []
    return [e for e in data.get("empresas", []) if e.get("estado") == "aprobado"]
