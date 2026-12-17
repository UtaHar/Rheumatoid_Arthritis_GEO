import argparse

from data_mapping import map_df


def main() -> None:
    parser = argparse.ArgumentParser(description="Map geocoded RA study locations.")
    parser.add_argument("--input", default="../data/geocoded_studies.csv")
    parser.add_argument("--output", default="mapped_studies.html")
    args = parser.parse_args()
    map_df(args.input, args.output)


if __name__ == "__main__":
    main()
