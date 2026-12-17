import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def _parse_filter(value: str) -> tuple[str, str]:
    column, separator, expected = value.partition("=")
    if not separator or not column.strip():
        raise argparse.ArgumentTypeError("Filters must use COLUMN=VALUE format")
    return column.strip(), expected.strip()


def prepare_data(
    input_path: str | Path,
    output_path: str | Path,
    prevalence_column: str,
    citation_column: str = "Citation",
    location_column: str = "Location",
    filters: list[tuple[str, str]] | None = None,
) -> pd.DataFrame:
    if len({citation_column, location_column, prevalence_column}) != 3:
        raise ValueError("Citation, location, and prevalence columns must be distinct")
    frame = pd.read_csv(input_path)
    required = {citation_column, location_column, prevalence_column}
    for column, _ in filters or []:
        required.add(column)
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Input is missing columns: {', '.join(sorted(missing))}")
    renames = {
        citation_column: "citation",
        location_column: "location",
        prevalence_column: "prevalence",
    }
    collisions = [
        target
        for source, target in renames.items()
        if source != target and target in frame.columns
    ]
    if collisions:
        raise ValueError(
            "Standardized output columns already exist in input: "
            + ", ".join(sorted(set(collisions)))
        )

    for column, expected in filters or []:
        frame = frame.loc[frame[column].astype("string").str.strip() == expected]

    output = frame.copy().rename(columns=renames)
    output["citation"] = output["citation"].astype("string").str.strip()
    output["location"] = output["location"].astype("string").str.strip()
    output["prevalence"] = pd.to_numeric(output["prevalence"], errors="coerce")
    output.loc[~np.isfinite(output["prevalence"]), "prevalence"] = np.nan

    before = len(output)
    output = output.dropna(subset=["citation", "location", "prevalence"])
    output = output.loc[
        output["citation"].str.len().gt(0) & output["location"].str.len().gt(0)
    ]
    dropped = before - len(output)
    if output.empty:
        raise ValueError("No rows remain after filtering and validating citation, location, prevalence")
    if dropped:
        print(f"Dropped {dropped} rows with missing or non-numeric required values")

    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(target, index=False)
    print(f"Wrote {len(output)} study records to {target}")
    return output


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Select RA prevalence records and standardize their citation/location fields."
    )
    parser.add_argument("--input", required=True, help="IHME CSV or ZIP export")
    parser.add_argument("--output", default="../data/prepared_studies.csv")
    parser.add_argument("--prevalence-column", required=True, help="Column containing prevalence values")
    parser.add_argument("--citation-column", default="Citation")
    parser.add_argument("--location-column", default="Location")
    parser.add_argument(
        "--filter",
        action="append",
        type=_parse_filter,
        default=[],
        metavar="COLUMN=VALUE",
        help="Exact filter; repeat to apply multiple filters (for example cause_id=627)",
    )
    args = parser.parse_args()
    prepare_data(
        args.input,
        args.output,
        args.prevalence_column,
        args.citation_column,
        args.location_column,
        args.filter,
    )


if __name__ == "__main__":
    main()
