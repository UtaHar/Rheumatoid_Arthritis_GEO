from pathlib import Path

import pandas as pd
from geopy.extra.rate_limiter import RateLimiter
from geopy.geocoders import Nominatim


def geocode_locations(
    studies: pd.DataFrame,
    cache_path: str | Path,
    user_agent: str = "ra-epidemiology-project",
    min_delay_seconds: float = 1.0,
) -> pd.DataFrame:
    required = {"citation", "location"}
    missing = required.difference(studies.columns)
    if missing:
        raise ValueError(f"Input is missing required columns: {', '.join(sorted(missing))}")

    cache_file = Path(cache_path)
    if cache_file.exists():
        cache = pd.read_csv(cache_file)
        if not {"location", "latitude", "longitude"}.issubset(cache.columns):
            raise ValueError(f"Geocode cache must contain location, latitude, longitude: {cache_file}")
        cache = cache[["location", "latitude", "longitude"]].drop_duplicates(
            subset="location", keep="last"
        )
    else:
        cache = pd.DataFrame(columns=["location", "latitude", "longitude"])

    cached_locations = set(cache["location"].dropna().astype(str))
    locations = (
        studies["location"].dropna().astype(str).str.strip().drop_duplicates().tolist()
    )
    locations = [location for location in locations if location and location not in cached_locations]

    if locations:
        geolocator = Nominatim(user_agent=user_agent, timeout=10)
        geocode = RateLimiter(geolocator.geocode, min_delay_seconds=min_delay_seconds)
        new_rows = []
        for location in locations:
            result = geocode(location)
            if result is None:
                print(f"Could not geocode: {location}")
                continue
            new_rows.append(
                {
                    "location": location,
                    "latitude": result.latitude,
                    "longitude": result.longitude,
                }
            )
        if new_rows:
            cache = pd.concat([cache, pd.DataFrame(new_rows)], ignore_index=True)
            cache = cache.drop_duplicates(subset="location", keep="last")
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            cache.to_csv(cache_file, index=False)

    result = studies.copy()
    result["location"] = result["location"].astype("string").str.strip()
    result = result.merge(cache, on="location", how="left", validate="many_to_one")
    unresolved = result["latitude"].isna().sum()
    if unresolved:
        print(f"Rows without coordinates: {unresolved}")
    return result


def get_df(
    input_path: str | Path = "../data/prepared_studies.csv",
    cache_path: str | Path = "../data/geocode_cache.csv",
) -> pd.DataFrame:
    studies = pd.read_csv(input_path)
    return geocode_locations(studies, cache_path)
