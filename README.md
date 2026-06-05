# INNS Mapper / Coreo Geospatial Search

A scraper for accessing INNSMapper data programmatically. Some records can be accessed via API from the NBN Atlas but the resource has not been updated since Nov 2025 (https://registry.nbnatlas.org/public/show/dr3290, accessed 5/6/2026). So if you need historic records then use the NBN Atlas. However, there is no other way to programatically access the mroe recent data, motivating the creation of this scraper + API.

The data licence of INNS Mapper data is CC-BY. https://creativecommons.org/licenses/by/4.0/

It supports two main usage patterns:

1. **Python pipeline usage** — import the record/search functions directly into a data-processing workflow.
2. **API usage** — run the project as a FastAPI service with endpoints for record lookup and geospatial search.

The project wraps two INNS Mapper data access patterns:

- Fetching full records from the Coreo GraphQL API using a record ID.
- Searching map vector tiles spatially using a bounding box query.

---

## Project structure

```text
INNSscraper/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── record.py
│   ├── tiles.py
├── .env
├── requirements.txt
└── README.md
````

Recommended module responsibilities:

* `app/record.py`  
  Fetches individual INNS Mapper records from the GraphQL API.

* `app/tiles.py`  
  Fetches and decodes Mapbox vector tiles, returning GeoJSON-like features.

* `app/main.py`  
  Defines the FastAPI application and API endpoints.

***

## Installation

Clone or copy the project, then create a virtual environment.

```bash
python -m venv .venv
```

Activate it.

On Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

On Windows Command Prompt:

```cmd
.venv\Scripts\activate.bat
```

On macOS/Linux:

```bash
source .venv/bin/activate
```

Install dependencies.

```bash
pip install -r requirements.txt
```

***

## Configuration

Create a `.env` file in the project root.

```env
COREO_AUTHORIZATION=JWT your-token-here
GRAPHQL_URL=https://api.coreo.io/graphql
TILE_URL_TEMPLATE=https://maps.coreo.io/tiles/1622_fd9029091f95fe208c64705e743b6a15/{z}/{x}/{y}.mvt
```


***

# Usage 1: Python Function Usage in a Pipeline

You can import the project functions directly into a Python data pipeline, notebook, scheduled job, or ETL process.

This is useful when you want to:

* Fetch a list of known records.
* Enrich an existing dataset with INNSmapper record data.
* Search records within an area and process the results in Python.
* Save outputs to CSV, GeoJSON, Parquet, PostGIS, etc.

***

## Fetch a single record

```python
from app.record import get_inns_mapper_record

record_id = 30578853

record = get_inns_mapper_record(record_id)

print(record["id"])
print(record["geometry"])
print(record["data"])
```

The function returns a Python dictionary containing the record data returned by INNSMapper.

***

## Fetch multiple records in a pipeline

```python
from app.record import get_inns_mapper_record

record_ids = [
    30578853,
    30578854,
    30578855,
]

records = []

for record_id in record_ids:
    try:
        record = get_inns_mapper_record(record_id)
        records.append(record)
    except Exception as exc:
        print(f"Failed to fetch record {record_id}: {exc}")

print(f"Fetched {len(records)} records")
```

***

## Search records by bounding box

```python
from app.tiles import search_tiles_by_bbox

features = search_tiles_by_bbox(
    west=-1.25,
    south=51.45,
    east=-0.95,
    north=51.70,
    zoom=11,
)

print(f"Found {len(features)} features")

for feature in features[:5]:
    print(feature.get("id"), feature.get("geometry"))
```

***

# Usage 2: API Usage with FastAPI

The project can also be run as a web API using FastAPI.

This is useful when you want to:

* Query records from another application.
* Build a web map or dashboard.
* Expose geospatial search to other users or services.
* Use the data from R, JavaScript, Power BI, QGIS, or another client.

## Run the API locally

From the project root, run:

```bash
uvicorn app.main:app --reload
```

The API will start at:

```text
http://localhost:8000
```

Interactive API documentation is available at:

```text
http://localhost:8000/docs
```

Alternative documentation is available at:

```text
http://localhost:8000/redoc
```

## API endpoints

See swagger documentation.

## Search query parameters

### Bounding-box search parameters

| Parameter |  Type | Required | Description        |
| --------- | ----: | -------: | ------------------ |
| `west`    | float |      Yes | Western longitude. |
| `south`   | float |      Yes | Southern latitude. |
| `east`    | float |      Yes | Eastern longitude. |
| `north`   | float |      Yes | Northern latitude. |

### Shared search parameters

| Parameter |    Type | Default | Description                                             |
| --------- | ------: | ------: | ------------------------------------------------------- |
| `zoom`    | integer |    `11` | Vector tile zoom level.                                 |
| `limit`   | integer |   `100` | Maximum number of features returned.                    |
| `enrich`  | boolean | `false` | Whether to fetch the full INNSmapper record for each result. |