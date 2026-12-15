"""Exporta las tablas Gold de DuckDB a JSON ligero para el dashboard estático."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "warehouse.duckdb"
DATA_DIR = BASE_DIR / "data"
RUN_RESULTS_PATH = BASE_DIR / "dbt_project" / "target" / "run_results.json"


def query_dicts(con: duckdb.DuckDBPyConnection, sql: str) -> list[dict[str, Any]]:
    """Ejecuta una consulta SQL y retorna una lista de diccionarios serializables."""
    cursor = con.execute(sql)
    columns = [desc[0] for desc in cursor.description]
    rows = []
    for record in cursor.fetchall():
        item: dict[str, Any] = {}
        for col, val in zip(columns, record):
            if hasattr(val, "isoformat"):
                item[col] = val.isoformat()
            else:
                item[col] = val
        rows.append(item)
    return rows


def read_dbt_test_summary() -> dict[str, Any]:
    """Lee el resultado de la última ejecución de dbt si existe en target/run_results.json."""
    if not RUN_RESULTS_PATH.exists():
        return {"status": "unknown", "total_checks": 0, "passed": 0}
    try:
        data = json.loads(RUN_RESULTS_PATH.read_text(encoding="utf-8"))
        results = data.get("results", [])
        test_results = [r for r in results if str(r.get("unique_id", "")).startswith("test.")]
        if not test_results:
            return {"status": "ready", "total_checks": len(results), "passed": len(results)}
        passed = sum(1 for r in test_results if r.get("status") == "pass")
        status = "passed" if passed == len(test_results) else "failed"
        return {"status": status, "total_checks": len(test_results), "passed": passed}
    except (OSError, json.JSONDecodeError):
        return {"status": "unknown", "total_checks": 0, "passed": 0}


def main() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"No se encontró la base de datos DuckDB en {DB_PATH}. "
            "Ejecuta primero extract_usgs.py y dbt run."
        )

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        kpi_row = con.execute(
            """
            SELECT
                COUNT(*) AS total_earthquakes,
                ROUND(COALESCE(MAX(magnitude), 0), 2) AS max_magnitude,
                ROUND(COALESCE(AVG(depth_km), 0), 2) AS avg_depth_km,
                SUM(CASE WHEN magnitude >= 5.0 THEN 1 ELSE 0 END) AS strong_events_count
            FROM stg_earthquakes
            """
        ).fetchone()

        bronze_count = con.execute("SELECT COUNT(*) FROM raw.raw_earthquakes").fetchone()[0]
        summary = query_dicts(con, "SELECT * FROM mart_seismic_summary")
        daily_trends = query_dicts(con, "SELECT * FROM mart_daily_trends ORDER BY event_date_utc ASC")
        top_events = query_dicts(con, "SELECT * FROM mart_top_events ORDER BY magnitude DESC")

    kpis = {
        "total_earthquakes": int(kpi_row[0] or 0),
        "max_magnitude": float(kpi_row[1] or 0.0),
        "avg_depth_km": float(kpi_row[2] or 0.0),
        "strong_events_count": int(kpi_row[3] or 0),
        "last_updated_utc": now_utc,
    }

    dbt_summary = read_dbt_test_summary()

    dashboard_payload = {
        "kpis": kpis,
        "summary": summary,
        "daily_trends": daily_trends,
        "top_events": top_events,
        "pipeline_status": {
            "dbt_tests_status": dbt_summary["status"],
            "dbt_tests_passed": dbt_summary["passed"],
            "dbt_tests_total": dbt_summary["total_checks"],
        },
    }

    meta_payload = {
        "project": "SeisFlow: Pipeline ELT Sísmico con dbt y DuckDB",
        "last_run_utc": now_utc,
        "bronze_rows": int(bronze_count),
        "silver_rows": kpis["total_earthquakes"],
        "gold_models": [
            "mart_seismic_summary",
            "mart_daily_trends",
            "mart_top_events",
        ],
        "dbt_tests": dbt_summary,
    }

    (DATA_DIR / "dashboard_data.json").write_text(
        json.dumps(dashboard_payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (DATA_DIR / "pipeline_meta.json").write_text(
        json.dumps(meta_payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(
        f"[Gold Export] Exportados {kpis['total_earthquakes']} eventos a "
        "data/dashboard_data.json y data/pipeline_meta.json"
    )


if __name__ == "__main__":
    main()
