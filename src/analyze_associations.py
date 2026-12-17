import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def calculate_associations(input_path: str | Path, output_path: str | Path) -> pd.DataFrame:
    studies = pd.read_csv(input_path)
    required = {"prevalence", "latitude", "coast_distance_km"}
    missing = required.difference(studies.columns)
    if missing:
        raise ValueError(f"Input is missing columns: {', '.join(sorted(missing))}")

    predictors = {
        "latitude": pd.to_numeric(studies["latitude"], errors="coerce"),
        "absolute_latitude": pd.to_numeric(studies["latitude"], errors="coerce").abs(),
        "coast_distance_km": pd.to_numeric(studies["coast_distance_km"], errors="coerce"),
    }
    prevalence = pd.to_numeric(studies["prevalence"], errors="coerce")
    prevalence = prevalence.where(np.isfinite(prevalence))
    results = []
    for predictor_name, predictor in predictors.items():
        predictor = predictor.where(np.isfinite(predictor))
        valid = pd.DataFrame({"prevalence": prevalence, "predictor": predictor}).dropna()
        for method in ("pearson", "spearman"):
            correlation = float("nan")
            note = ""
            if len(valid) < 3:
                note = "At least three complete records are required"
            elif valid["prevalence"].nunique() < 2 or valid["predictor"].nunique() < 2:
                note = "Correlation is undefined for a constant variable"
            else:
                correlation = valid["prevalence"].corr(valid["predictor"], method=method)
            results.append(
                {
                    "predictor": predictor_name,
                    "method": method,
                    "n": len(valid),
                    "correlation": correlation,
                    "note": note,
                }
            )

    result = pd.DataFrame(results)
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(target, index=False)
    print(f"Wrote exploratory correlation results to {target}")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Calculate exploratory correlations between RA prevalence, latitude, and coast distance."
    )
    parser.add_argument("--input", default="../data/studies_with_distances.csv")
    parser.add_argument("--output", default="../data/association_results.csv")
    args = parser.parse_args()
    calculate_associations(args.input, args.output)


if __name__ == "__main__":
    main()
