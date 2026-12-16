"""Narrative text for the notebook, written from the numbers in the executed outputs."""

K_CLUSTERS = 12  # best silhouette beyond the trivial k=2 (see the elbow/silhouette chart)

TAKE = {
    "missing_bar": "Only `last_review` and `reviews_per_month` have meaningful missingness (10,052 rows, 20.6% each); `name` and `host_name` are missing for fewer than 25 rows.",
    "missing_drivers": "Missingness is not uniform: 52% of the newest id decile has no reviews versus 9% of the oldest, and the rate peaks at availability 0 (28%) and 365 (35%), so zero-review listings are new or dormant listings, not a random sample.",
    "price_hist": "Price is extremely right-skewed (median $106, 99th percentile $799, max $10,000) and roughly log-normal, so all price comparisons and the model use log price.",
    "num_hists": "Every count feature is heavy-tailed: `minimum_nights` spikes at 1–3 and at 30 (monthly rentals) with a tail out to 1,250, and `availability_365` is bimodal, with 17,533 listings at 0 days and a second peak at 365.",
    "cat_counts": "Entire homes (52%) and private rooms (46%) dominate while shared rooms are 2.4%, and Manhattan plus Brooklyn hold 85% of listings, so estimates for Staten Island (373 listings) and the Bronx (1,091) are noisy.",
    "box_borough_room": "Room type separates price more than borough does: in every borough an entire home costs about twice a private room (Manhattan $191 vs $90), and Manhattan is the priciest borough for every room type.",
    "neigh_bars": "All 12 priciest neighbourhoods (with ≥ 30 listings) are in Manhattan, led by Tribeca at $295, while the cheapest are in Queens, the Bronx and Brooklyn, down to Corona at $40: a 7x spread.",
    "hex_map": "For both room types, prices peak in lower and midtown Manhattan and along the north Brooklyn waterfront and fall with distance from there, so location matters even within a room type.",
    "corr_heatmap": "Only room type (ρ = 0.67), longitude (−0.44: further east is cheaper) and being in Manhattan (0.36) correlate meaningfully with price; reviews, host size, minimum nights and availability all have |ρ| ≤ 0.11.",
    "binned_lines": "Within a room type, median price barely moves with minimum nights or review count, but entire homes available all 365 days cost more (about $215 vs $150 at 0 days) and never-reviewed entire homes are pricier than reviewed ones (about $195 vs $155).",
    "anomaly_map": "Price anomalies (248) and 30+ night listings (747) concentrate in Manhattan and north Brooklyn, and big-host listings (2,205) cluster in Midtown and Downtown Manhattan (81% in Manhattan vs 44% overall), so any rule that drops them removes a Manhattan-heavy, non-random slice.",
    "elbow": "There is no clear elbow and silhouette is flat (0.38–0.43 for k = 2–16), so NYC listings have no natural cluster count; I use k = 12, the best silhouette beyond the trivial k = 2 (0.428), which is fine-grained enough to separate the Manhattan core from the outer boroughs.",
    "cluster_map": "The two priciest clusters sit in the Manhattan core: C11 (East Village/LES/Chelsea, $175) and C10 (Midtown/Hell's Kitchen/UES, $170). North Brooklyn (C8, C9, about $110) and Harlem (C7, $96) come next, and every outer-borough cluster is at $66–$76.",
    "cluster_box": "Cluster medians span 2.6x ($66 to $175; Kruskal–Wallis p ≈ 0), and the gap survives within room type (entire homes $100–$200, private rooms $52–$107), so location affects price on top of room mix.",
    "pred_vs_actual": "The model tracks price across two orders of magnitude but pulls extremes toward the middle (it overpredicts cheap listings and underpredicts luxury ones), with a typical error of 21–24% for every room type.",
    "importance": "Room type dominates (shuffling it drops test R² by 0.66). Location comes next (cluster, longitude, latitude), then availability and minimum nights; review features and borough add almost nothing once coordinates are in the model.",
}

INSIGHTS = """
# Key insights (NYC Airbnb 2019, 48,895 listings)

1. **Room type is the biggest price driver.** Shuffling it alone wipes out essentially all of the model's test R² (a 0.66 drop from 0.66) and the highest correlation with price (Spearman ρ = 0.67). In every borough an entire home costs about 2x a private room (Manhattan: $191 vs $90 median).
2. **Location is second, and it matters within room type.** Shuffling all location features drops R² by 0.35. The 12 KMeans location clusters range from a $66 to a $175 median. Two Manhattan-core clusters (East Village/LES/Chelsea; Midtown/Hell's Kitchen/UES) lead, then north Brooklyn (about $110); all outer-borough clusters sit at $66–$76. Within room type the cluster gap is still about 2x (entire homes $100–$200). By neighbourhood: Tribeca $295 vs Corona $40.
3. **Missing reviews data is structural, not random.** `reviews_per_month` and `last_review` are missing for the same 10,052 rows (20.6%), exactly the listings with `number_of_reviews == 0`. The data is not MCAR: other columns predict missingness with ROC AUC 0.85, and the missing rows skew to new listings (52% of the newest id decile vs 9% of the oldest) and to availability 0 or 365. **Imputation:** set `reviews_per_month` to 0; keep `last_review` as NaT with a `has_reviews` flag, plus a sentinel-filled `days_since_last_review`. Don't drop these rows, and don't use mean or median imputation.
4. **Price is heavy-tailed and partly dirty.** Median $106, p99 $799, max $10,000; 11 listings at $0. 221 listings exceed a 3×IQR log-price fence within their room type. The $8k–$10k listings have ≤ 6 reviews and often 30–100-night minimums, which looks like placeholder pricing. Rules: drop $0, exclude beyond-fence prices from modelling, analyse on a log scale.
5. **`minimum_nights` mixes two products.** Short stays cluster at 1–3 nights, but 747 listings (1.5%) require more than 30 nights, a monthly-rental segment. 14 listings require more than 365 nights (up to 1,250), which is implausible. Rules: drop > 365, and flag (and cap) > 30.
6. **A few commercial hosts form a distinct segment.** 86% of hosts have a single listing, but 38 hosts with > 20 listings own 2,205 listings (4.5%). Those listings have a median price of $189 vs $100, 68% require 30+ nights, and 81% are in Manhattan (Sonder, Blueground, corporate housing). They are real, not errors: flag them, don't drop them.
7. **A quick model explains about two-thirds of log-price variance.** Gradient boosting reaches test R² = 0.66 on log price (Ridge 0.57, median baseline 0.00). MAE is $47 and the median absolute error is $23, vs $46 for the baseline. Errors run about 21–24% per room type, and extremes are pulled toward the middle. Reviews (ΔR² 0.04) and host size (0.03) add little. The rest probably needs listing attributes the data lacks (size, bedrooms, amenities, photos).

*All numbers come from the executed cells below. The plan is in `PLAN.md`.*
"""
