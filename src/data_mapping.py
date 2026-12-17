from html import escape
from pathlib import Path

import folium
import pandas as pd


def map_df(
    input_path: str | Path = "../data/geocoded_studies.csv",
    output_path: str | Path = "mapped_studies.html",
) -> None:
    studies = pd.read_csv(input_path)
    required = {"citation", "latitude", "longitude"}
    missing = required.difference(studies.columns)
    if missing:
        raise ValueError(f"Input is missing columns: {', '.join(sorted(missing))}")
    studies["latitude"] = pd.to_numeric(studies["latitude"], errors="coerce")
    studies["longitude"] = pd.to_numeric(studies["longitude"], errors="coerce")
    studies = studies.dropna(subset=["latitude", "longitude"])
    if studies.empty:
        raise ValueError("No geocoded study locations are available to map")

    center = [studies["latitude"].mean(), studies["longitude"].mean()]
    map_view = folium.Map(location=center, tiles="OpenStreetMap", zoom_start=3)
    for row in studies.itertuples(index=False):
        folium.Marker(
            location=[row.latitude, row.longitude],
            popup=escape(str(row.citation)),
        ).add_to(map_view)

    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    map_view.save(target)
    print(f"Saved study map to {target}")
