from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app.record import get_inns_mapper_record
from app.tiles import search_tiles_by_bbox

app = FastAPI(
    title="INNSScraper Geospatial API",
    version="0.1.0",
    description="FastAPI wrapper around INNS Mapper records and vector-tile geospatial search.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/records/{record_id}")
def get_record(record_id: int) -> dict:
    try:
        return get_inns_mapper_record(record_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@app.get("/search")
def geospatial_search(
    west: Optional[float] = Query(
        default=None,
        description="Western longitude for bbox search.",
    ),
    south: Optional[float] = Query(
        default=None,
        description="Southern latitude for bbox search.",
    ),
    east: Optional[float] = Query(
        default=None,
        description="Eastern longitude for bbox search.",
    ),
    north: Optional[float] = Query(
        default=None,
        description="Northern latitude for bbox search.",
    ),
    zoom: int = Query(
        default=11,
        ge=0,
        le=16,
        description="Vector tile zoom level.",
    ),
    limit: int = Query(
        default=100,
        ge=1,
        le=1000,
        description="Maximum number of features to return.",
    ),
    enrich: bool = Query(
        default=False,
        description="If true, fetch full GraphQL record for each result ID.",
    ),
) -> dict:
    bbox_search = west is not None or south is not None or east is not None or north is not None

    if bbox_search:
        if west is None or south is None or east is None or north is None:
            raise HTTPException(
                status_code=400,
                detail="BBox search requires west, south, east and north.",
            )

    else:
        raise HTTPException(
            status_code=400,
            detail="Provide west/south/east/north.",
        )

    try:
        features = search_tiles_by_bbox(
            west=west,
            south=south,
            east=east,
            north=north,
            zoom=zoom,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    features = features[:limit]

    if enrich:
        enriched_features = []

        for feature in features:
            record_id = feature.get("id") or feature.get("properties", {}).get("id")

            if record_id is None:
                enriched_features.append(feature)
                continue

            try:
                record = get_inns_mapper_record(int(record_id))
                feature["properties"]["record"] = record
            except Exception as exc:
                feature["properties"]["record_error"] = str(exc)

            enriched_features.append(feature)

        features = enriched_features

    return {
        "type": "FeatureCollection",
        "count": len(features),
        "query": {
            "west": west,
            "south": south,
            "east": east,
            "north": north,
            "zoom": zoom,
            "enrich": enrich,
        },
        "features": features,
    }