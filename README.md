---
title: SeisFlow Data Pipeline
emoji: 🌍
colorFrom: blue
colorTo: green
sdk: static
pinned: false
---

<div align="center">

# 🌍 SeisFlow: Pipeline ELT Sísmico con dbt y DuckDB

**Pipeline de Ingeniería de Datos 100% Serverless, libre de AWS, automatizado con GitHub Actions y desplegado como dashboard interactivo en Hugging Face Spaces.**

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![DuckDB](https://img.shields.io/badge/DuckDB-OLAP%20Embebido-FFF000?style=for-the-badge&logo=duckdb&logoColor=black)](https://duckdb.org/)
[![dbt](https://img.shields.io/badge/dbt--core-Silver%20%26%20Gold-FF694B?style=for-the-badge&logo=dbt&logoColor=white)](https://www.getdbt.com/)
[![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-CI%2FCD%20Diario-2088FF?style=for-the-badge&logo=github-actions&logoColor=white)](https://github.com/features/actions)
[![Hugging Face Spaces](https://img.shields.io/badge/HF%20Spaces-Static%20SDK-FFD21E?style=for-the-badge&logo=huggingface&logoColor=black)](https://huggingface.co/spaces)

</div>

---

## ✨ ¿Qué es SeisFlow?

**SeisFlow** ingesta en tiempo real los sismos globales reportados por el **USGS (United States Geological Survey)** con magnitud $\ge 2.5$ de los últimos 7 días, los procesa bajo una **Arquitectura Medallón** usando **DuckDB** y **dbt**, valida su integridad con **27 pruebas automatizadas** (`dbt test`) y publica un dashboard web oscuro e interactivo sin servidores ni costos de nube.

### 🎯 Características principales
- **Zero-Cloud Cost (0% AWS)**: toda la analítica OLAP corre en **DuckDB** embebido dentro del runner de GitHub Actions.
- **Idempotente y resiliente**: la extracción reemplaza limpiamente la capa Bronze en cada ejecución e incluye un *fallback* local para pruebas sin conexión.
- **Calidad garantizada**: `dbt test` verifica unicidad, nulidad y dominios permitidos antes de exportar los datos al frontend.
- **Dashboard estático ultrarrápido**: consume JSON preagregados (`data/dashboard_data.json`) con **Chart.js** y filtros interactivos.

---

## 🏗️ Arquitectura Medallón

```mermaid
flowchart LR
    A["🌐 API Pública USGS<br/>(GeoJSON M ≥ 2.5)"] -->|extract_usgs.py| B["🥉 Bronze<br/>DuckDB: raw.raw_earthquakes"]
    B -->|dbt run| C["🥈 Silver<br/>View: stg_earthquakes"]
    C -->|dbt run + dbt test| D["🥇 Gold<br/>Marts Analíticos (3 Tablas)"]
    D -->|export_gold.py| E["📦 JSON Ligeros<br/>dashboard_data.json"]
    E -->|GitHub Actions| F["🚀 Hugging Face Spaces<br/>Dashboard Static SDK"]
```

| Capa | Objeto | Materialización | Responsabilidad |
| :--- | :--- | :--- | :--- |
| **Bronze** | `raw.raw_earthquakes` | Tabla DuckDB | Ingesta cruda e idempotente desde USGS GeoJSON (`id`, `magnitude`, `place`, `event_time_ms`, coordenadas, `depth_km`, `alert`, `tsunami`, `url`). |
| **Silver** | `stg_earthquakes` | `view` (dbt) | Limpieza de nulos, casteo de tipos, conversión de `event_time_ms` a `TIMESTAMP` UTC, extracción de región/país y clasificación de magnitud (`Menor`, `Moderado`, `Fuerte`, `Mayor`). |
| **Gold** | `mart_seismic_summary` | `table` (dbt) | Agregación por categoría de magnitud: total de eventos, magnitud promedio/máxima, profundidad promedio y alertas de tsunami. |
| **Gold** | `mart_daily_trends` | `table` (dbt) | Serie temporal diaria (UTC) con conteo de sismos, magnitud máxima y magnitud promedio. |
| **Gold** | `mart_top_events` | `table` (dbt) | Top 15 eventos más fuertes ordenados descendentemente con fecha legible y enlace oficial USGS. |

---

## 🛡️ Pruebas de Calidad (`dbt test`)

El pipeline ejecuta **27 validaciones automáticas** sobre las capas Bronze, Silver y Gold:
- **`unique`**: garantiza ausencia de duplicados en `id` (`stg_earthquakes`, `mart_top_events`), `magnitude_category` (`mart_seismic_summary`) y `event_date_utc` (`mart_daily_trends`).
- **`not_null`**: verifica integridad en llaves, magnitudes, fechas, regiones y métricas agregadas.
- **`accepted_values`**: valida que `magnitude_category` pertenezca estrictamente a `['Menor', 'Moderado', 'Fuerte', 'Mayor']`.

---

## 📂 Estructura del Repositorio

```text
├── .github/workflows/
│   └── elt-deploy.yml          # Workflow CI/CD + ELT diario (06:00 UTC)
├── data/
│   ├── dashboard_data.json     # KPIs, series, resumen y Top 15 para la web
│   └── pipeline_meta.json      # Metadatos de ejecución y estado de dbt test
├── dbt_project/
│   ├── dbt_project.yml         # Configuración principal del proyecto dbt
│   ├── profiles.yml            # Conexión local a DuckDB (warehouse.duckdb)
│   └── models/
│       ├── staging/            # Capa Silver (stg_earthquakes.sql + schema.yml)
│       └── marts/              # Capa Gold (3 marts + schema.yml)
├── scripts/
│   ├── extract_usgs.py         # Extracción USGS -> Capa Bronze (DuckDB)
│   └── export_gold.py          # Exportación Capa Gold -> JSON estáticos
├── index.html                  # Dashboard interactivo en modo oscuro
├── styles.css                  # Estilos modernos y responsive
├── app.js                      # Renderizado de KPIs, Chart.js y tabla filtrable
├── requirements.txt            # duckdb, dbt-core, dbt-duckdb, requests
└── README.md                   # Documentación + configuración HF Spaces
```

---

## 🚀 Ejecución Local

### 1. Clonar e instalar dependencias

```bash
git clone <URL_DE_TU_REPOSITORIO>
cd ELT-automatizado-con-dbt-DuckDB-y-GitHub-Actions

python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Ejecutar el pipeline ELT completo

```bash
# 1. Extraer datos de USGS hacia DuckDB (Bronze)
python scripts/extract_usgs.py

# 2. Construir modelos Silver y Gold con dbt
dbt run --project-dir dbt_project --profiles-dir dbt_project

# 3. Validar calidad de datos con dbt test
dbt test --project-dir dbt_project --profiles-dir dbt_project

# 4. Exportar tablas Gold a JSON para el dashboard
python scripts/export_gold.py
```

### 3. Abrir el dashboard en tu navegador

```bash
python -m http.server 8000
```

Visita **`http://localhost:8000`** para explorar los KPIs, las gráficas interactivas y el Top 15 de sismos.

---

## ⚙️ Automatización y Despliegue en Hugging Face Spaces

El workflow [`.github/workflows/elt-deploy.yml`](.github/workflows/elt-deploy.yml) se ejecuta automáticamente:
- En cada **`push`** a la rama `main`.
- Todos los días a las **06:00 UTC** (`cron: '0 6 * * *'`).
- De forma manual mediante **`workflow_dispatch`**.

### Pasos para activar el despliegue automático
1. Crea un Space en [Hugging Face Spaces](https://huggingface.co/new-space) seleccionando el SDK **Static**.
2. Genera un Access Token con permisos de escritura (`write`) en tu perfil de Hugging Face.
3. En tu repositorio de GitHub, ve a **Settings → Secrets and variables → Actions** y crea el secreto **`HF_TOKEN`**.
4. En [`.github/workflows/elt-deploy.yml`](.github/workflows/elt-deploy.yml), reemplaza `[TU_USUARIO_HF]` y `[TU_SPACE_HF]` por tu usuario y el nombre de tu Space.

> **Nota**: `warehouse.duckdb` se excluye en `.gitignore` y nunca se sube al repositorio; únicamente se versionan los archivos JSON ligeros (`data/dashboard_data.json` y `data/pipeline_meta.json`).

---

## 🌐 Fuente de Datos

Datos sísmicos abiertos proporcionados por el **[USGS Earthquake Hazards Program](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php)** (*Past 7 Days, M2.5+ Earthquakes*).
