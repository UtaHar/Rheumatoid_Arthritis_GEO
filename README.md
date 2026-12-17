# Rheumatoid Arthritis epidemiology project

This project explores whether rheumatoid arthritis (RA) prevalence varies with latitude and distance from coastlines. The source metadata is available from the [IHME GBD Sources collection](https://sources.healthdata.org/collection/sources-2023?components=5&causes=627&impairments=0&locations=1); coastline data can be downloaded from [OpenStreetMap data](https://osmdata.openstreetmap.de/data/coastlines.html).

## Data pipeline

The scripts require Python 3.10+ and the libraries already used by the project: pandas, GeoPandas, geopy, NumPy, pyproj, and Folium.

The scripts expect a CSV (or a ZIP containing a CSV) with one or more RA prevalence records. The input must include citation, study location, and a numeric prevalence column. Keep relevant stratifiers such as year, age, sex, metric, and uncertainty bounds in the file; they are preserved by the preparation step. Set the actual column names and filters from the export rather than assuming a particular IHME schema.

Run commands from the repository root:

```bash
python src/prepare_ihme_data.py \
  --input data/ihme_ra_export.csv \
  --output data/prepared_studies.csv \
  --citation-column Citation \
  --location-column Location \
  --prevalence-column VALUE_COLUMN \
  --filter cause_id=627

python src/geocode_studies.py \
  --input data/prepared_studies.csv \
  --output data/geocoded_studies.csv \
  --cache data/geocode_cache.csv

python src/calculating_distances.py \
  --input data/geocoded_studies.csv \
  --coastlines data/coastlines-split-4326/lines.shp \
  --output data/studies_with_distances.csv

python src/analyze_associations.py \
  --input data/studies_with_distances.csv \
  --output data/association_results.csv

python src/map_studies.py \
  --input data/geocoded_studies.csv \
  --output src/mapped_studies.html
```

Replace `VALUE_COLUMN` and the filter with the fields and values present in the downloaded export. The preparation step standardizes `citation`, `location`, and `prevalence` while retaining the other source columns. Geocoding uses Nominatim, observes its request delay, caches successful lookups, and reports locations without coordinates. Coast distances are calculated in a local azimuthal equidistant projection centered on each study point, with units in metres and kilometres.

The association script reports descriptive Pearson and Spearman correlations for signed latitude, absolute latitude, and coast distance. It does not calculate p-values or adjust for repeated records, study design, or covariates; treat results as exploratory. Distance to the coast is not itself a measure of maritime climate. A climate association requires adding a climate dataset and specifying the relevant climate variables. Ensure prevalence records are comparable (including measure, metric, year, age, and sex) before interpreting correlations. The project does not include the IHME or coastline input files; download them separately and review their licensing and attribution terms.
