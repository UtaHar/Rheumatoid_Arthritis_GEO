import argparse
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from pyproj import CRS, Transformer
from shapely.geometry import Point
from shapely.ops import transform


def _candidate_indices(
    coastline: gpd.GeoDataFrame,
    longitude: float,
    latitude: float,
    radius_m: float,
):
    latitude_delta = radius_m / 110_000
    south = max(-90, latitude - latitude_delta)
    north = min(90, latitude + latitude_delta)
    max_abs_latitude = max(abs(south), abs(north))
    if max_abs_latitude >= 89.9:
        longitude_delta = 180
    else:
        longitude_delta = min(
            180,
            radius_m / (111_000 * np.cos(np.radians(max_abs_latitude))),
        )

    index = coastline.sindex
    crosses_dateline = (
        longitude - longitude_delta < -180 or longitude + longitude_delta > 180
    )
    if longitude_delta >= 180 or crosses_dateline:
        if longitude_delta >= 180:
            bounds = [(-180, south, 180, north)]
        elif longitude - longitude_delta < -180:
            bounds = [
                (-180, south, longitude + longitude_delta, north),
                (longitude - longitude_delta + 360, south, 180, north),
            ]
        else:
            bounds = [
                (longitude - longitude_delta, south, 180, north),
                (-180, south, longitude + longitude_delta - 360, north),
            ]
    else:
        bounds = [(longitude - longitude_delta, south, longitude + longitude_delta, north)]

    indices = set()
    for query_bounds in bounds:
        indices.update(index.intersection(query_bounds))
    return sorted(indices)


def closest_coast_distance_m(
    longitude: float,
    latitude: float,
    coastline: gpd.GeoDataFrame,
) -> float:
    if not np.isfinite(longitude) or not np.isfinite(latitude):
        return np.nan
    if not -180 <= longitude <= 180 or not -90 <= latitude <= 90:
        raise ValueError(f"Invalid WGS84 coordinate: ({longitude}, {latitude})")

    radius_m = 25_000
    maximum_radius_m = 20_100_000
    while True:
        indices = _candidate_indices(coastline, longitude, latitude, radius_m)
        if indices:
            local_crs = CRS.from_proj4(
                f"+proj=aeqd +lat_0={latitude} +lon_0={longitude} "
                "+datum=WGS84 +units=m +no_defs"
            )
            project = Transformer.from_crs(
                coastline.crs, local_crs, always_xy=True
            ).transform
            origin = Point(0, 0)
            distances = [
                transform(project, geometry).distance(origin)
                for geometry in coastline.geometry.iloc[indices]
                if geometry is not None and not geometry.is_empty
            ]
            if distances:
                nearest = min(distances)
                if nearest <= radius_m or radius_m >= maximum_radius_m:
                    return float(nearest)
        if radius_m >= maximum_radius_m:
            break
        radius_m = min(radius_m * 2, maximum_radius_m)
    raise ValueError(f"No coastline found for coordinate ({longitude}, {latitude})")


def add_coast_distances(
    studies_path: str | Path,
    coastline_path: str | Path,
    output_path: str | Path,
) -> pd.DataFrame:
    studies = pd.read_csv(studies_path)
    required = {"latitude", "longitude"}
    missing = required.difference(studies.columns)
    if missing:
        raise ValueError(f"Studies file is missing columns: {', '.join(sorted(missing))}")

    coastline = gpd.read_file(coastline_path)
    if coastline.crs is None:
        raise ValueError("Coastline data must define its coordinate reference system")
    coastline = coastline.to_crs("EPSG:4326")
    if coastline.empty:
        raise ValueError("Coastline file contains no geometries")

    studies["latitude"] = pd.to_numeric(studies["latitude"], errors="coerce")
    studies["longitude"] = pd.to_numeric(studies["longitude"], errors="coerce")
    distances = [
        closest_coast_distance_m(lon, lat, coastline)
        for lon, lat in zip(studies["longitude"], studies["latitude"])
    ]
    studies["coast_distance_m"] = distances
    studies["coast_distance_km"] = studies["coast_distance_m"] / 1000

    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    studies.to_csv(target, index=False)
    print(f"Wrote {len(studies)} records with coast distances to {target}")
    return studies


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Calculate nearest-coast distances using local azimuthal equidistant projections."
    )
    parser.add_argument("--input", default="../data/geocoded_studies.csv")
    parser.add_argument("--coastlines", default="../data/coastlines-split-4326/lines.shp")
    parser.add_argument("--output", default="../data/studies_with_distances.csv")
    args = parser.parse_args()
    add_coast_distances(args.input, args.coastlines, args.output)


if __name__ == "__main__":
    main()
