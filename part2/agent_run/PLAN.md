# EDA plan: NYC Airbnb listings 2019 (`AB_NYC_2019.csv`)

Deliverable: `agentic_eda_airbnb.ipynb`, run top to bottom with `jupyter nbconvert --execute --inplace`.
Every chart gets a one-sentence takeaway in a markdown cell right after it. The 7 key insights go in a markdown cell at the top of the notebook.

## 0. Setup
- Imports, plotting style (one consistent palette: a fixed categorical order, a single-hue sequential ramp, grey for context points), a fixed random seed.
- Load the CSV and parse `last_review` as a date.

## 1. Data quality
- Shape, dtypes, a few sample rows.
- Duplicate `id`s. Also check for duplicate (host, location, name) rows.
- Domain checks: `price == 0`, `minimum_nights` > 365, coordinates inside the NYC bounding box, `availability_365 == 0`, `last_review` date range.
- Cardinality of the categorical columns (`neighbourhood_group`, `neighbourhood`, `room_type`).
- Hosts: how concentrated listings are among the top hosts.

## 2. Missing values (task 3)
- Count and percentage missing per column, plus a chart.
- Test whether missing `reviews_per_month`/`last_review` is random:
  - cross-tabulate missingness against `number_of_reviews == 0`;
  - compare missing vs. non-missing rows on price, availability, room type, borough and listing id (id works as a proxy for listing age);
  - fit a small classifier that predicts missingness *without* `number_of_reviews` and check its AUC. AUC well above 0.5 means the data is not MCAR.
- Recommend imputation: `reviews_per_month` → 0; `last_review` → leave as NaT, add a `has_reviews` flag, and derive `days_since_last_review` with a sentinel value plus the flag. `name`/`host_name` → "unknown" (they are text and not used for modelling).

## 3. Univariate distributions
- `price` on raw and log scales; `minimum_nights`, `number_of_reviews`, `reviews_per_month`, `availability_365`, `calculated_host_listings_count`.
- Counts by `room_type` and `neighbourhood_group`.

## 4. Outliers / anomalies (task 4)
- Flag rules (IQR on log price, domain thresholds):
  - price: `price == 0`, or `price` above a high quantile / outside the log-IQR fence *within its room type*;
  - minimum_nights: > 365 (not plausible) and > 30 (falls under NYC's long-term-rental rules);
  - host listing count: hosts with very many listings (commercial operators), e.g. above the 99th percentile of listings.
- Table of the most extreme rows; a map of flagged listings over the grey background of all listings.
- Propose cleaning rules, and say whether each one drops, caps or just flags.

## 5. Bivariate: what drives price
- Price by borough and room type (boxplots on a log scale).
- Median price by neighbourhood (top/bottom N, with a minimum listing count).
- Spatial price map (hexbin of median log price).
- Spearman correlations of numeric features with price.
- Price vs. minimum_nights, reviews and availability.

## 6. Location clustering (task 5)
- KMeans on standardised (lat, lon) after cleaning. Choose k with the elbow and silhouette on a sample.
- Map the clusters with labelled centroids, colouring each cluster by its median price.
- Price per cluster: median, IQR and room-type mix, plus a Kruskal–Wallis test.

## 7. Baseline model + feature importance (task 6)
- Target: `log1p(price)` on the cleaned data.
- Features: borough, room type, lat/lon, location cluster, minimum_nights, reviews, reviews_per_month (imputed), host listing count, availability, has_reviews, days since last review.
- Models: a dummy median baseline, a linear model (Ridge) and a RandomForest / HistGradientBoosting. Report R² and MAE in dollars on a held-out split.
- Feature importance: permutation importance on the test set, plus mutual information as a model-free check.

## 8. Insights
- Write the 7 most important insights into the top markdown cell, using numbers produced by the notebook.
