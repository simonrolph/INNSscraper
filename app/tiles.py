import os
import gzip
from typing import Dict, Iterable, List

import mercantile
import requests
import mapbox_vector_tile
from dotenv import load_dotenv

load_dotenv()

TILE_URL_TEMPLATE = os.getenv(
    "TILE_URL_TEMPLATE",
    "https://maps.coreo.io/tiles/1622_fd9029091f95fe208c64705e743b6a15/{z}/{x}/{y}.mvt",
)

TILE_HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/x-protobuf,*/*",
}


def fetch_tile(z: int, x: int, y: int) -> bytes:
    url = TILE_URL_TEMPLATE.format(z=z, x=x, y=y)

    response = requests.get(
        url,
        headers=TILE_HEADERS,
        timeout=30,
    )

    response.raise_for_status()

    content = response.content

    # Some MVT servers gzip responses without always making it obvious.
    if content[:2] == b"\x1f\x8b":
        content = gzip.decompress(content)

    return content



def decode_tile(
    tile_bytes: bytes,
    z: int,
    x: int,
    y: int,
) -> dict:
    """
    Decode an MVT tile into GeoJSON-like WGS84 coordinates.

    MVT geometry coordinates are in tile pixel/grid space, typically 0..4096.
    The correct conversion is:
      tile grid -> Web Mercator metres -> lon/lat
    """

    xy_bounds = mercantile.xy_bounds(x, y, z)

    extent = 4096

    def transformer(tile_x: float, tile_y: float) -> tuple[float, float]:
        mercator_x = xy_bounds.left + (tile_x / extent) * (
            xy_bounds.right - xy_bounds.left
        )

        mercator_y = xy_bounds.top - (tile_y / extent) * (
            xy_bounds.top - xy_bounds.bottom
        )

        lonlat = mercantile.lnglat(mercator_x, mercator_y)

        return lonlat.lng, lonlat.lat

    return mapbox_vector_tile.decode(
        tile_bytes,
        default_options={
            "transformer": transformer,
            "geojson": True,
        },
    )



def features_from_tile(
    z: int,
    x: int,
    y: int,
) -> List[dict]:
    tile_bytes = fetch_tile(z=z, x=x, y=y)
    decoded = decode_tile(tile_bytes, z=z, x=x, y=y)

    features: List[dict] = []

    for layer_name, layer in decoded.items():
        layer_features = layer.get("features", [])

        for feature in layer_features:
            properties = feature.get("properties") or {}
            geometry = feature.get("geometry")

            record_id = (
                properties.get("id")
                or properties.get("record_id")
                or properties.get("recordId")
                or feature.get("id")
            )

            features.append(
                {
                    "type": "Feature",
                    "id": record_id,
                    "geometry": geometry,
                    "properties": {
                        **properties,
                        "layer": layer_name,
                        "tile_z": z,
                        "tile_x": x,
                        "tile_y": y,
                    },
                }
            )

    return features


def search_tiles_by_bbox(
    west: float,
    south: float,
    east: float,
    north: float,
    zoom: int = 11,
    max_tiles: int = 200,
) -> List[dict]:
    tiles = list(mercantile.tiles(west, south, east, north, zooms=[zoom]))

    if len(tiles) > max_tiles:
        raise ValueError(
            f"Search covers {len(tiles)} tiles, exceeding max_tiles={max_tiles}. "
            "Reduce bbox size or lower zoom."
        )

    all_features: List[dict] = []

    for tile in tiles:
        try:
            all_features.extend(
                features_from_tile(
                    z=tile.z,
                    x=tile.x,
                    y=tile.y,
                )
            )
        except requests.HTTPError as exc:
            # Skip missing/empty tiles.
            if exc.response is not None and exc.response.status_code in {204, 404}:
                continue
            raise

    return dedupe_features(all_features)


def dedupe_features(features: Iterable[dict]) -> List[dict]:
    seen: Dict[str, dict] = {}
    fallback: List[dict] = []

    for feature in features:
        record_id = feature.get("id") or feature.get("properties", {}).get("id")

        if record_id is None:
            fallback.append(feature)
            continue

        seen[str(record_id)] = feature

    return list(seen.values()) + fallback