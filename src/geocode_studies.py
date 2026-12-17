import argparse
from pathlib import Path

import pandas as pd

from data_wrangling import geocode_locations


def main() -> None:
    parser = argparse.ArgumentParser(description="Geocode unique study locations and cache results.")
    parser.add_argument("--input", default="../data/prepared_studies.csv")
    parser.add_argument("--output", default="../data/geocoded_studies.csv")
    parser.add_argument("--cache", default="../data/geocode_cache.csv")
    parser.add_argument("--user-agent", default="ra-epidemiology-project")
    parser.add_argument("--delay", type=float, default=1.0, help="Minimum seconds between geocoding requests")
    args = parser.parse_args()
    if args.delay < 1:
        parser.error("--delay must be at least one second")

    geocoded = geocode_locations(
        pd.read_csv(args.input),
        args.cache,
        user_agent=args.user_agent,
        min_delay_seconds=args.delay,
    )
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    geocoded.to_csv(output_path, index=False)
    print(f"Wrote {len(geocoded)} records to {output_path}")


if __name__ == "__main__":
    main()
