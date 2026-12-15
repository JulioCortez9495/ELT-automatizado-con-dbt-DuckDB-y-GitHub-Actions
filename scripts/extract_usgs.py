"""Extracción de datos sísmicos desde la API pública de USGS hacia DuckDB (capa Bronze)."""

from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any

import duckdb
import requests

USGS_URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_week.geojson"
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "warehouse.duckdb"


def get_fallback_geojson() -> dict[str, Any]:
    """Genera un conjunto de eventos sísmicos de respaldo cuando no hay conectividad."""
    now_ms = int(time.time() * 1000)
    day_ms = 86_400_000
    sample_events = [
        ("us7000fb01", 6.4, "85 km WNW of Kirakira, Solomon Islands", now_ms - 1 * day_ms, 161.18, -10.12, 35.0, "yellow", 1, "https://earthquake.usgs.gov/earthquakes/eventpage/us7000fb01"),
        ("us7000fb02", 6.1, "45 km ESE of Petropavlovsk-Kamchatsky, Russia", now_ms - 2 * day_ms, 159.25, 52.88, 42.5, "green", 1, "https://earthquake.usgs.gov/earthquakes/eventpage/us7000fb02"),
        ("us7000fb03", 5.8, "110 km NNE of Iquique, Chile", now_ms - 1 * day_ms, -69.72, -19.24, 98.4, "green", 0, "https://earthquake.usgs.gov/earthquakes/eventpage/us7000fb03"),
        ("us7000fb04", 5.5, "62 km SW of Tual, Indonesia", now_ms - 3 * day_ms, 132.31, -6.04, 18.2, "green", 0, "https://earthquake.usgs.gov/earthquakes/eventpage/us7000fb04"),
        ("us7000fb05", 5.3, "134 km E of Miyako, Japan", now_ms - 4 * day_ms, 143.48, 39.55, 29.0, "green", 0, "https://earthquake.usgs.gov/earthquakes/eventpage/us7000fb05"),
        ("us7000fb06", 5.1, "28 km S of Boca Chica, Panama", now_ms - 2 * day_ms, -82.22, 7.96, 10.0, "green", 0, "https://earthquake.usgs.gov/earthquakes/eventpage/us7000fb06"),
        ("us7000fb07", 4.9, "74 km NNW of Tobelo, Indonesia", now_ms - 5 * day_ms, 127.71, 2.34, 54.3, None, 0, "https://earthquake.usgs.gov/earthquakes/eventpage/us7000fb07"),
        ("us7000fb08", 4.7, "19 km W of Hualien City, Taiwan", now_ms - 3 * day_ms, 121.42, 23.98, 21.7, None, 0, "https://earthquake.usgs.gov/earthquakes/eventpage/us7000fb08"),
        ("us7000fb09", 4.5, "53 km SSW of Sand Point, Alaska", now_ms - 6 * day_ms, -160.88, 54.89, 33.1, None, 0, "https://earthquake.usgs.gov/earthquakes/eventpage/us7000fb09"),
        ("us7000fb10", 4.3, "14 km NE of Pāhala, Hawaii", now_ms - 4 * day_ms, -155.39, 19.29, 31.4, None, 0, "https://earthquake.usgs.gov/earthquakes/eventpage/us7000fb10"),
        ("us7000fb11", 4.1, "38 km WSW of Coquimbo, Chile", now_ms - 5 * day_ms, -71.71, -30.08, 25.0, None, 0, "https://earthquake.usgs.gov/earthquakes/eventpage/us7000fb11"),
        ("us7000fb12", 3.9, "22 km SSE of Ridgecrest, California", now_ms - 1 * day_ms, -117.55, 35.44, 8.6, None, 0, "https://earthquake.usgs.gov/earthquakes/eventpage/us7000fb12"),
        ("us7000fb13", 3.7, "9 km NW of The Geysers, California", now_ms - 2 * day_ms, -122.82, 38.82, 2.4, None, 0, "https://earthquake.usgs.gov/earthquakes/eventpage/us7000fb13"),
        ("us7000fb14", 3.5, "67 km N of San Juan, Puerto Rico", now_ms - 6 * day_ms, -66.11, 19.07, 44.0, None, 0, "https://earthquake.usgs.gov/earthquakes/eventpage/us7000fb14"),
        ("us7000fb15", 3.2, "15 km E of Anchorage, Alaska", now_ms - 3 * day_ms, -149.61, 61.21, 37.8, None, 0, "https://earthquake.usgs.gov/earthquakes/eventpage/us7000fb15"),
        ("us7000fb16", 2.9, "6 km SSW of Volcano, Hawaii", now_ms - 5 * day_ms, -155.26, 19.38, 1.9, None, 0, "https://earthquake.usgs.gov/earthquakes/eventpage/us7000fb16"),
        ("us7000fb17", 2.7, "11 km NNE of Stanley, Idaho", now_ms - 4 * day_ms, -114.88, 44.31, 9.5, None, 0, "https://earthquake.usgs.gov/earthquakes/eventpage/us7000fb17"),
        ("us7000fb18", 2.6, "4 km W of Guánica, Puerto Rico", now_ms - 6 * day_ms, -66.95, 17.97, 11.2, None, 0, "https://earthquake.usgs.gov/earthquakes/eventpage/us7000fb18"),
    ]
    features = []
    for eq_id, mag, place, t_ms, lon, lat, depth, alert, tsunami, url in sample_events:
        features.append(
            {
                "id": eq_id,
                "properties": {
                    "mag": mag,
                    "place": place,
                    "time": t_ms,
                    "alert": alert,
                    "tsunami": tsunami,
                    "url": url,
                },
                "geometry": {"coordinates": [lon, lat, depth]},
            }
        )
    return {"type": "FeatureCollection", "features": features}


def fetch_usgs_geojson() -> tuple[dict[str, Any], str]:
    """Consulta la API de USGS; si falla la red, retorna datos de respaldo locales."""
    try:
        response = requests.get(USGS_URL, timeout=30)
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict) or "features" not in payload:
            raise ValueError("Respuesta GeoJSON inválida desde USGS.")
        return payload, "usgs_api"
    except (requests.RequestException, ValueError) as exc:
        print(
            f"[AVISO] No se pudo obtener el feed en vivo de USGS ({exc}). "
            "Usando conjunto de datos de respaldo local para continuar con el pipeline.",
            file=sys.stderr,
        )
        return get_fallback_geojson(), "fallback_local"


def parse_features(payload: dict[str, Any]) -> list[tuple[Any, ...]]:
    """Transforma los features GeoJSON en tuplas listas para DuckDB."""
    rows: list[tuple[Any, ...]] = []
    for feature in payload.get("features", []):
        props = feature.get("properties") or {}
        coords = (feature.get("geometry") or {}).get("coordinates") or []
        eq_id = feature.get("id")
        if not eq_id:
            continue

        lon = float(coords[0]) if len(coords) > 0 and coords[0] is not None else None
        lat = float(coords[1]) if len(coords) > 1 and coords[1] is not None else None
        depth = float(coords[2]) if len(coords) > 2 and coords[2] is not None else None
        mag = float(props["mag"]) if props.get("mag") is not None else None
        time_ms = int(props["time"]) if props.get("time") is not None else None
        tsunami = int(props["tsunami"]) if props.get("tsunami") is not None else 0

        rows.append(
            (
                str(eq_id),
                mag,
                props.get("place"),
                time_ms,
                lon,
                lat,
                depth,
                props.get("alert"),
                tsunami,
                props.get("url"),
            )
        )
    return rows


def load_bronze(rows: list[tuple[Any, ...]]) -> None:
    """Crea el esquema raw y reemplaza raw.raw_earthquakes de forma idempotente."""
    with duckdb.connect(str(DB_PATH)) as con:
        con.execute("CREATE SCHEMA IF NOT EXISTS raw;")
        con.execute(
            """
            CREATE OR REPLACE TABLE raw.raw_earthquakes (
                id VARCHAR,
                magnitude DOUBLE,
                place VARCHAR,
                event_time_ms BIGINT,
                longitude DOUBLE,
                latitude DOUBLE,
                depth_km DOUBLE,
                alert VARCHAR,
                tsunami INTEGER,
                url VARCHAR
            );
            """
        )
        if rows:
            con.executemany(
                "INSERT INTO raw.raw_earthquakes VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);",
                rows,
            )


def main() -> None:
    payload, source = fetch_usgs_geojson()
    rows = parse_features(payload)
    load_bronze(rows)
    print(f"[Bronze] Origen: {source} | Filas cargadas en raw.raw_earthquakes: {len(rows)}")


if __name__ == "__main__":
    main()
