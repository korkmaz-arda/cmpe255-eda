"""Builds agentic_eda_airbnb.ipynb from the cells below.

Takeaway texts and the insights cell live in takeaways.py, so the narrative can be
updated after reading the executed outputs without touching the code cells.
"""
import nbformat as nbf
from takeaways import TAKE, INSIGHTS, K_CLUSTERS

nb = nbf.v4.new_notebook()
cells = []


def md(text):
    cells.append(nbf.v4.new_markdown_cell(text.strip("\n")))


def code(text):
    cells.append(nbf.v4.new_code_cell(text.strip("\n").replace("__K__", str(K_CLUSTERS))))


def takeaway(key):
    md(f"**Takeaway:** {TAKE[key]}")


# ---------------------------------------------------------------- header
md(INSIGHTS)
md("""
# Exploratory data analysis: New York City Airbnb listings, 2019

The plan is in `PLAN.md`. Sections:
1. Setup and loading
2. Data quality
3. Missing values: is the missingness random?
4. Univariate distributions
5. What drives price (bivariate)
6. Anomalous listings and cleaning rules
7. Location clustering
8. Baseline price model and feature importance
""")

# ---------------------------------------------------------------- 1 setup
md("## 1. Setup and loading")
code(r'''
import os
# Multi-threaded OpenMP is extremely slow on this machine (measured: 2.8s on 1 thread vs 100s on 4),
# so pin BLAS/OpenMP to a single thread before importing numpy / scikit-learn.
for v in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:
    os.environ[v] = "1"
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from scipy import stats
from IPython.display import display
from threadpoolctl import threadpool_limits
threadpool_limits(1)  # also covers the case where numpy was imported before the env vars were set

SEED = 42
pd.set_option("display.width", 160)
pd.set_option("display.max_columns", 40)
pd.set_option("display.float_format", lambda v: f"{v:,.3f}")

# One palette for the whole notebook: a fixed categorical order (max 3 hues on maps/scatters),
# grey for context, a single-hue blue ramp for magnitude and a blue/grey/red diverging ramp.
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
CAT3 = [BLUE, ORANGE, AQUA]
GREY, INK, INK2 = "#c8c8c8", "#191919", "#666666"
SEQ = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
seq_cmap = LinearSegmentedColormap.from_list("seq_blue", SEQ)
div_cmap = LinearSegmentedColormap.from_list("div", ["#0f4a96", "#6aabf1", "#efefef", "#f08a8a", "#c0292a"])
ROOM_COLORS = {"Entire home/apt": BLUE, "Private room": ORANGE, "Shared room": AQUA}

mpl.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 110, "figure.facecolor": "white",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#9c9c9c", "axes.labelcolor": INK2, "axes.titlecolor": INK,
    "axes.titlesize": 11, "axes.titleweight": "bold", "axes.labelsize": 9.5,
    "axes.grid": True, "grid.color": "#e8e8e8", "grid.linewidth": 0.8, "axes.axisbelow": True,
    "xtick.color": INK2, "ytick.color": INK2, "xtick.labelsize": 8.5, "ytick.labelsize": 8.5,
    "text.color": INK, "lines.linewidth": 2, "legend.frameon": False, "legend.fontsize": 8.5,
    "font.size": 9.5,
})

def nyc_map_axes(ax, title):
    """Equal-ish aspect for lat/lon at NYC latitude, no grid."""
    ax.set_aspect(1 / np.cos(np.deg2rad(40.73)))
    ax.set_xlabel("longitude"); ax.set_ylabel("latitude")
    ax.grid(False); ax.set_title(title, loc="left")
''')
code(r'''
df_raw = pd.read_csv("AB_NYC_2019.csv", parse_dates=["last_review"])
df = df_raw.copy()
print(f"{df.shape[0]:,} rows x {df.shape[1]} columns")
df.head()
''')

# ---------------------------------------------------------------- 2 quality
md("""
## 2. Data quality
Column types, missingness and cardinality first, then domain checks: impossible or suspicious values, duplicates, coordinates, dates, and whether the provided `calculated_host_listings_count` agrees with the data.
""")
code(r'''
overview = pd.DataFrame({
    "dtype": df.dtypes.astype(str),
    "n_missing": df.isna().sum(),
    "pct_missing": (df.isna().mean() * 100).round(2),
    "n_unique": df.nunique(),
})
overview
''')
code(r'''
host_count_in_data = df.groupby("host_id")["id"].transform("count")
checks = {
    "duplicate id": df["id"].duplicated().sum(),
    "duplicate rows ignoring id": df.drop(columns="id").duplicated().sum(),
    "same host + same coordinates + same name": df.duplicated(["host_id", "latitude", "longitude", "name"]).sum(),
    "price == 0": (df["price"] == 0).sum(),
    "price < 20": (df["price"] < 20).sum(),
    "price > 1,000": (df["price"] > 1000).sum(),
    "minimum_nights > 30": (df["minimum_nights"] > 30).sum(),
    "minimum_nights > 365": (df["minimum_nights"] > 365).sum(),
    "availability_365 == 0": (df["availability_365"] == 0).sum(),
    "reviews_per_month > 30": (df["reviews_per_month"] > 30).sum(),
    "outside NYC bounding box": (~df["latitude"].between(40.49, 40.92) | ~df["longitude"].between(-74.26, -73.69)).sum(),
    "number_of_reviews > 0 but reviews_per_month missing": ((df["number_of_reviews"] > 0) & df["reviews_per_month"].isna()).sum(),
    "host count column != listings of host in file": (host_count_in_data != df["calculated_host_listings_count"]).sum(),
}
display(pd.Series(checks, name="rows").to_frame())
print("last_review range:", df["last_review"].min().date(), "->", df["last_review"].max().date())
print("price range: $%d -> $%d" % (df["price"].min(), df["price"].max()))
print("minimum_nights range:", df["minimum_nights"].min(), "->", df["minimum_nights"].max())
''')
code(r'''
host_sizes = df.groupby("host_id").size().sort_values(ascending=False)
print(f"{host_sizes.size:,} hosts for {len(df):,} listings")
print(f"hosts with 1 listing: {(host_sizes == 1).mean():.1%} of hosts")
print(f"listings owned by multi-listing hosts: {host_sizes[host_sizes > 1].sum() / len(df):.1%}")
print(f"listings owned by the top 1% of hosts: {host_sizes.head(int(len(host_sizes) * 0.01)).sum() / len(df):.1%}")
top_hosts = (df.assign(is_entire=df["room_type"].eq("Entire home/apt"))
             .groupby(["host_id", "host_name"]).agg(listings=("id", "size"), median_price=("price", "median"),
             median_min_nights=("minimum_nights", "median"), pct_entire=("is_entire", "mean"))
             .sort_values("listings", ascending=False).head(10))
top_hosts
''')

# ---------------------------------------------------------------- 3 missing
md("""
## 3. Missing values: random or explained?
`reviews_per_month` and `last_review` are missing for the same ~20% of rows; `name` and `host_name` are missing for a handful. The question is whether that missingness is random (MCAR) or explained by another column.
""")
code(r'''
miss = (df.isna().mean() * 100).loc[lambda s: s > 0].sort_values()
fig, ax = plt.subplots(figsize=(7, 2.4))
ax.barh(miss.index, miss.values, color=BLUE, height=0.55)
for y, v in enumerate(miss.values):
    ax.text(v + 0.3, y, f"{v:.2f}%  ({int(round(v / 100 * len(df))):,} rows)", va="center", fontsize=8.5, color=INK)
ax.set_xlabel("% of listings missing"); ax.set_xlim(0, miss.max() * 1.35); ax.grid(axis="y", visible=False)
ax.set_title("Missing values by column", loc="left")
plt.tight_layout(); plt.show()
''')
takeaway("missing_bar")
code(r'''
df["rpm_missing"] = df["reviews_per_month"].isna()
print("last_review missing == reviews_per_month missing on every row:",
      (df["last_review"].isna() == df["rpm_missing"]).all())
pd.crosstab(df["rpm_missing"], df["number_of_reviews"] == 0,
            rownames=["reviews_per_month missing"], colnames=["number_of_reviews == 0"], margins=True)
''')
md("""
Missingness lines up exactly with `number_of_reviews == 0`: a listing that has never been reviewed has no last review date and no review rate. So the data is **not missing at random**. The value is *structurally* absent, and for `reviews_per_month` the true value is known: **0**.

There is a second question. Are zero-review listings a random subset of listings, or do they differ systematically? If they differ, dropping them would bias any analysis. The checks below compare the two groups and then ask a classifier to predict missingness **without** using `number_of_reviews`.
""")
code(r'''
grp = df.groupby("rpm_missing").agg(
    n=("id", "size"), median_price=("price", "median"), mean_log_price=("price", lambda s: np.log1p(s).mean()),
    median_min_nights=("minimum_nights", "median"), median_availability=("availability_365", "median"),
    pct_availability_0=("availability_365", lambda s: (s == 0).mean() * 100),
    median_host_listings=("calculated_host_listings_count", "median"), median_listing_id=("id", "median"))
display(grp)

rows = []
for col in ["price", "minimum_nights", "availability_365", "calculated_host_listings_count", "id"]:
    a, b = df.loc[df.rpm_missing, col], df.loc[~df.rpm_missing, col]
    u = stats.mannwhitneyu(a, b)
    rows.append({"variable": col, "test": "Mann-Whitney U", "p_value": u.pvalue,
                 "effect (AUC of missing>present)": u.statistic / (len(a) * len(b))})
for col in ["room_type", "neighbourhood_group"]:
    chi = stats.chi2_contingency(pd.crosstab(df[col], df.rpm_missing))
    rows.append({"variable": col, "test": "chi-square", "p_value": chi.pvalue, "effect (AUC of missing>present)": np.nan})
pd.DataFrame(rows)
''')
code(r'''
df["id_decile"] = pd.qcut(df["id"], 10, labels=False) + 1
df["avail_bin"] = pd.cut(df["availability_365"], [-1, 0, 30, 90, 180, 270, 364, 365],
                         labels=["0", "1-30", "31-90", "91-180", "181-270", "271-364", "365"])
fig, axes = plt.subplots(1, 3, figsize=(13, 3.4), sharey=True)
r = df.groupby("id_decile")["rpm_missing"].mean() * 100
axes[0].bar(r.index, r.values, color=BLUE, width=0.7)
axes[0].set_xlabel("listing id decile (1 = oldest, 10 = newest)"); axes[0].set_ylabel("% with no reviews")
axes[0].set_title("By listing age (id as proxy)", loc="left"); axes[0].set_xticks(range(1, 11))
r = df.groupby("avail_bin", observed=True)["rpm_missing"].mean() * 100
axes[1].bar(r.index.astype(str), r.values, color=BLUE, width=0.7)
axes[1].set_xlabel("availability_365 (days)"); axes[1].set_title("By availability", loc="left")
r = (df.groupby(["neighbourhood_group"])["rpm_missing"].mean() * 100).sort_values()
axes[2].bar(r.index, r.values, color=BLUE, width=0.7)
axes[2].set_xlabel("borough"); axes[2].set_title("By borough", loc="left"); axes[2].tick_params(axis="x", rotation=20)
for ax in axes:
    ax.axhline(df["rpm_missing"].mean() * 100, color=INK2, lw=1, ls="--")
    ax.grid(axis="x", visible=False)
axes[0].text(0.6, df["rpm_missing"].mean() * 100 + 1.5, "overall rate", color=INK2, fontsize=8)
fig.suptitle("Share of listings with missing reviews_per_month / last_review", x=0.01, ha="left", fontweight="bold")
plt.tight_layout(); plt.show()
''')
takeaway("missing_drivers")
code(r'''
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import cross_val_score, StratifiedKFold

X_m = pd.DataFrame({
    "id": df["id"], "price": df["price"], "minimum_nights": df["minimum_nights"],
    "availability_365": df["availability_365"], "host_listings": df["calculated_host_listings_count"],
    "latitude": df["latitude"], "longitude": df["longitude"],
    "room_type": df["room_type"].astype("category").cat.codes,
    "borough": df["neighbourhood_group"].astype("category").cat.codes,
})
clf = HistGradientBoostingClassifier(random_state=SEED, categorical_features=["room_type", "borough"])
cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
auc_all = cross_val_score(clf, X_m, df["rpm_missing"], cv=cv, scoring="roc_auc")
auc_noid = cross_val_score(clf, X_m.drop(columns="id"), df["rpm_missing"], cv=cv, scoring="roc_auc")
print(f"Predicting missingness WITHOUT number_of_reviews: ROC AUC = {auc_all.mean():.3f} ± {auc_all.std():.3f}")
print(f"... also without listing id:                       ROC AUC = {auc_noid.mean():.3f} ± {auc_noid.std():.3f}")
print("(0.5 would mean missingness is unpredictable, i.e. consistent with MCAR)")
''')
md("""
### Verdict and imputation strategy
* **Mechanism.** The missingness is fully explained by `number_of_reviews == 0`: 100% overlap, both ways. It is structural, not random. The zero-review listings are also a systematically different group. They are newer (high `id`), more often have `availability_365 == 0` (inactive or just listed), and differ on price and minimum nights, so other columns predict them well. Dropping them would bias the sample toward older, active listings.
* **`reviews_per_month` → impute 0.** This is the true value, not a guess. Mean or median imputation would be wrong: it would invent review activity for listings that have none.
* **`last_review` → do not impute a date.** Keep it as `NaT`, add a `has_reviews` flag, and derive `days_since_last_review` (relative to the newest review date in the file). For the model, fill that with a sentinel (max + 365 days) and keep the flag, so a tree model can separate "never reviewed" from "reviewed long ago".
* **`name` / `host_name`** (16 and 21 rows) → fill with `"unknown"`. They are free text and not used as features.
""")
code(r'''
ref_date = df["last_review"].max()
df["has_reviews"] = df["number_of_reviews"] > 0
df["reviews_per_month"] = df["reviews_per_month"].fillna(0)
df["days_since_last_review"] = (ref_date - df["last_review"]).dt.days
sentinel = df["days_since_last_review"].max() + 365
df["days_since_last_review_filled"] = df["days_since_last_review"].fillna(sentinel)
df[["name", "host_name"]] = df[["name", "host_name"]].fillna("unknown")
df = df.drop(columns=["rpm_missing", "id_decile", "avail_bin"])
print("remaining missing values (last_review / days_since_last_review intentionally kept as NaT/NaN):")
df.isna().sum().loc[lambda s: s > 0]
''')

# ---------------------------------------------------------------- 4 univariate
md("## 4. Univariate distributions")
code(r'''
fig, axes = plt.subplots(1, 2, figsize=(12, 3.4))
axes[0].hist(df["price"], bins=200, color=BLUE)
axes[0].set_xlabel("price ($/night)"); axes[0].set_ylabel("listings"); axes[0].set_title("Price, raw scale", loc="left")
axes[1].hist(np.log10(df.loc[df.price > 0, "price"]), bins=80, color=BLUE)
ticks = [10, 30, 100, 300, 1000, 3000, 10000]
axes[1].set_xticks(np.log10(ticks), [f"${t:,}" for t in ticks])
axes[1].set_xlabel("price ($/night, log scale)"); axes[1].set_title("Price, log scale", loc="left")
for q, lab in [(0.5, "median"), (0.99, "p99")]:
    v = df["price"].quantile(q)
    axes[1].axvline(np.log10(v), color=INK2, lw=1, ls="--")
    axes[1].text(np.log10(v) * 1.01, axes[1].get_ylim()[1] * 0.9, f"{lab} ${v:,.0f}", color=INK2, fontsize=8)
for ax in axes: ax.grid(axis="x", visible=False)
plt.tight_layout(); plt.show()
print(df["price"].describe(percentiles=[.01, .05, .25, .5, .75, .95, .99]).round(1).to_frame().T)
''')
takeaway("price_hist")
code(r'''
num_cols = ["minimum_nights", "number_of_reviews", "reviews_per_month", "calculated_host_listings_count", "availability_365"]
fig, axes = plt.subplots(1, 5, figsize=(16, 3.1))
for ax, col in zip(axes, num_cols):
    x = df[col]
    if col == "availability_365":
        ax.hist(x, bins=73, color=BLUE)
    else:
        ax.hist(np.log10(x + 1), bins=60, color=BLUE)
        t = [0, 1, 3, 10, 30, 100, 300, 1000]
        t = [v for v in t if v <= x.max() * 1.5]
        ax.set_xticks(np.log10(np.array(t) + 1), [str(v) for v in t])
        ax.set_xlabel(f"{col} (log scale)")
    if col == "availability_365": ax.set_xlabel(col)
    ax.set_yscale("log"); ax.grid(axis="x", visible=False)
    ax.set_title(col, loc="left", fontsize=9.5)
axes[0].set_ylabel("listings (log scale)")
plt.tight_layout(); plt.show()
df[num_cols].describe(percentiles=[.5, .9, .99]).T
''')
takeaway("num_hists")
code(r'''
fig, axes = plt.subplots(1, 2, figsize=(12, 2.8))
for ax, col in zip(axes, ["room_type", "neighbourhood_group"]):
    vc = df[col].value_counts().sort_values()
    ax.barh(vc.index, vc.values, color=BLUE, height=0.6)
    for y, v in enumerate(vc.values):
        ax.text(v + vc.max() * 0.01, y, f"{v:,} ({v / len(df):.1%})", va="center", fontsize=8.5)
    ax.set_xlim(0, vc.max() * 1.3); ax.grid(axis="y", visible=False); ax.set_xlabel("listings")
    ax.set_title(f"Listings by {col}", loc="left")
plt.tight_layout(); plt.show()
''')
takeaway("cat_counts")

# ---------------------------------------------------------------- 5 bivariate
md("""
## 5. What drives price
Price is heavily right-skewed, so comparisons use medians and log scales.
""")
code(r'''
order_b = df.groupby("neighbourhood_group")["price"].median().sort_values(ascending=False).index
fig, ax = plt.subplots(figsize=(11, 4))
sns.boxplot(data=df[df.price > 0], x="neighbourhood_group", y="price", hue="room_type", order=order_b,
            hue_order=list(ROOM_COLORS), palette=ROOM_COLORS, showfliers=False, width=0.7, linewidth=1, ax=ax)
ax.set_yscale("log"); ax.set_yticks([10, 30, 100, 300, 1000], ["$10", "$30", "$100", "$300", "$1,000"])
ax.set_xlabel(""); ax.set_ylabel("price ($/night, log)"); ax.grid(axis="x", visible=False)
ax.set_title("Price by borough and room type (whiskers 1.5 IQR, outliers hidden)", loc="left")
ax.legend(title=None, loc="upper right", ncol=3)
plt.tight_layout(); plt.show()
pd.pivot_table(df, index="neighbourhood_group", columns="room_type", values="price", aggfunc="median").loc[order_b]
''')
takeaway("box_borough_room")
code(r'''
nb = (df.groupby(["neighbourhood", "neighbourhood_group"])["price"].agg(["median", "size"])
        .query("size >= 30").sort_values("median"))
show = pd.concat([nb.head(12), nb.tail(12)])
fig, ax = plt.subplots(figsize=(9, 7))
colors = [BLUE] * 12 + [ORANGE] * 12
labels = [f"{n} ({b})" for n, b in show.index]
ax.barh(labels, show["median"], color=colors, height=0.65)
for y, (m, n) in enumerate(zip(show["median"], show["size"])):
    ax.text(m + 2, y, f"${m:,.0f}  n={n}", va="center", fontsize=8)
ax.axhline(11.5, color=INK2, lw=1)
ax.set_xlabel("median price ($/night)"); ax.grid(axis="y", visible=False); ax.set_xlim(0, show["median"].max() * 1.25)
ax.set_title(f"Cheapest 12 (blue) and priciest 12 (orange) neighbourhoods, ≥30 listings ({len(nb)} qualify)", loc="left")
plt.tight_layout(); plt.show()
''')
takeaway("neigh_bars")
code(r'''
fig, axes = plt.subplots(1, 2, figsize=(14, 6.2))
for ax, rt in zip(axes, ["Entire home/apt", "Private room"]):
    d = df[(df.room_type == rt) & (df.price > 0)]
    hb = ax.hexbin(d["longitude"], d["latitude"], C=d["price"], reduce_C_function=np.median, gridsize=70,
                   mincnt=3, cmap=seq_cmap, norm=LogNorm(vmin=d.price.quantile(.05), vmax=d.price.quantile(.95)))
    nyc_map_axes(ax, f"Median price per hexagon: {rt} (n={len(d):,})")
    cb = fig.colorbar(hb, ax=ax, shrink=0.7); cb.set_label("median price ($, log)")
plt.tight_layout(); plt.show()
''')
takeaway("hex_map")
code(r'''
corr_cols = ["price", "minimum_nights", "number_of_reviews", "reviews_per_month", "calculated_host_listings_count",
             "availability_365", "days_since_last_review", "latitude", "longitude"]
tmp = df[corr_cols].copy()
tmp["is_entire_home"] = (df["room_type"] == "Entire home/apt").astype(int)
tmp["is_manhattan"] = (df["neighbourhood_group"] == "Manhattan").astype(int)
corr = tmp.corr(method="spearman")
fig, ax = plt.subplots(figsize=(9, 7))
mask = np.triu(np.ones_like(corr, dtype=bool), k=1)
sns.heatmap(corr, mask=mask, cmap=div_cmap, vmin=-1, vmax=1, center=0, annot=True, fmt=".2f", annot_kws={"size": 7.5},
            linewidths=1, linecolor="white", cbar_kws={"shrink": 0.7, "label": "Spearman ρ"}, ax=ax)
ax.set_title("Spearman correlations (rank-based, robust to skew)", loc="left"); ax.grid(False)
plt.tight_layout(); plt.show()
corr["price"].drop("price").sort_values(key=abs, ascending=False).to_frame("spearman_rho_with_price")
''')
takeaway("corr_heatmap")
code(r'''
def binned_median(d, col, bins, labels):
    b = pd.cut(d[col], bins=bins, labels=labels)
    return d.groupby([b, "room_type"], observed=True)["price"].median().unstack()

specs = [
    ("minimum_nights", [0, 1, 2, 3, 5, 7, 14, 29, 30, 2000], ["1", "2", "3", "4-5", "6-7", "8-14", "15-29", "30", ">30"]),
    ("number_of_reviews", [-1, 0, 2, 5, 10, 25, 50, 100, 1000], ["0", "1-2", "3-5", "6-10", "11-25", "26-50", "51-100", ">100"]),
    ("availability_365", [-1, 0, 30, 90, 180, 270, 364, 365], ["0", "1-30", "31-90", "91-180", "181-270", "271-364", "365"]),
]
fig, axes = plt.subplots(1, 3, figsize=(15, 3.6), sharey=True)
for ax, (col, bins, labels) in zip(axes, specs):
    m = binned_median(df[df.price > 0], col, bins, labels)
    for rt in ROOM_COLORS:
        ax.plot(range(len(m)), m[rt].values, color=ROOM_COLORS[rt], marker="o", ms=5, label=rt)
    ax.set_xticks(range(len(m)), m.index.astype(str), rotation=30)
    ax.set_xlabel(col); ax.set_title(f"Median price vs {col}", loc="left")
axes[0].set_ylabel("median price ($/night)")
axes[0].legend(loc="upper left")
plt.tight_layout(); plt.show()
''')
takeaway("binned_lines")

# ---------------------------------------------------------------- 6 anomalies
md("""
## 6. Anomalous listings
Three families of flags:
* **Price.** `price == 0` is impossible. High and low outliers are judged *within room type*, using Tukey fences (3 × IQR) on log price, because a $400 shared room is anomalous while a $400 entire home is not.
* **Minimum nights.** > 365 is implausible for a short-term-rental platform; > 30 is legal but means a monthly rental, a different product (and the NYC legal threshold).
* **Host listing count.** Hosts with more than 20 listings (about the 95th percentile of the listing-weighted `calculated_host_listings_count`; the 99th percentile, 232, would catch just one host) are effectively commercial operators. This is not an error, but they behave differently.
""")
code(r'''
df["log_price"] = np.log(df["price"].clip(lower=1))
q = df.groupby("room_type")["log_price"].quantile([.25, .75]).unstack()
q["iqr"] = q[0.75] - q[0.25]
q["low_fence_$"] = np.exp(q[0.25] - 3 * q["iqr"]); q["high_fence_$"] = np.exp(q[0.75] + 3 * q["iqr"])
display(q[["low_fence_$", "high_fence_$"]].round(0))
lo = df["room_type"].map(q["low_fence_$"]); hi = df["room_type"].map(q["high_fence_$"])
host_thr = 20  # ~p95 of the listing-weighted count (p95 = 15, p97 = 49); p99 (232) would flag a single host

df["flag_price_zero"] = df["price"] == 0
df["flag_price_high"] = df["price"] > hi
df["flag_price_low"] = (df["price"] < lo) & ~df["flag_price_zero"]
df["flag_price"] = df[["flag_price_zero", "flag_price_high", "flag_price_low"]].any(axis=1)
df["flag_min_nights_gt365"] = df["minimum_nights"] > 365
df["flag_min_nights_gt30"] = df["minimum_nights"] > 30
df["flag_host_many"] = df["calculated_host_listings_count"] > host_thr
flag_cols = ["flag_price_zero", "flag_price_low", "flag_price_high", "flag_min_nights_gt30", "flag_min_nights_gt365", "flag_host_many"]
print(f"host threshold: > {host_thr} listings -> {df.loc[df.flag_host_many, 'host_id'].nunique()} hosts")
summary = pd.DataFrame({"rows": df[flag_cols].sum(), "pct": (df[flag_cols].mean() * 100).round(2)})
summary.loc["any flag"] = [df[flag_cols].any(axis=1).sum(), round(df[flag_cols].any(axis=1).mean() * 100, 2)]
summary
''')
code(r'''
cols = ["id", "name", "host_name", "neighbourhood_group", "room_type", "price", "minimum_nights",
        "number_of_reviews", "availability_365", "calculated_host_listings_count"]
print("Most expensive listings:"); display(df.nlargest(8, "price")[cols])
print("Longest minimum stays:"); display(df.nlargest(8, "minimum_nights")[cols])
print("Largest hosts:")
display(df[df.flag_host_many].groupby(["host_id", "host_name"]).agg(listings=("id", "size"), median_price=("price", "median"),
        pct_min_nights_ge30=("minimum_nights", lambda s: (s >= 30).mean() * 100),
        median_reviews=("number_of_reviews", "median"), top_borough=("neighbourhood_group", lambda s: s.mode()[0]))
        .sort_values("listings", ascending=False).head(12))
print("Compare: all listings vs. commercial hosts")
df.groupby("flag_host_many").agg(median_price=("price", "median"), pct_min_nights_ge30=("minimum_nights", lambda s: (s >= 30).mean() * 100),
        pct_entire=("room_type", lambda s: (s == "Entire home/apt").mean() * 100), median_reviews=("number_of_reviews", "median"),
        pct_manhattan=("neighbourhood_group", lambda s: (s == "Manhattan").mean() * 100))
''')
code(r'''
panels = [
    ("Price anomaly (0, or beyond 3×IQR of log price in room type)", "flag_price", BLUE),
    ("minimum_nights > 30", "flag_min_nights_gt30", ORANGE),
    (f"Host with > {host_thr:.0f} listings", "flag_host_many", AQUA),
]
fig, axes = plt.subplots(1, 3, figsize=(17, 6.2), sharex=True, sharey=True)
for ax, (title, col, color) in zip(axes, panels):
    ax.scatter(df["longitude"], df["latitude"], s=0.6, color=GREY, alpha=0.5, linewidths=0, rasterized=True)
    d = df[df[col]]
    ax.scatter(d["longitude"], d["latitude"], s=9, color=color, edgecolors="white", linewidths=0.4, alpha=0.9)
    nyc_map_axes(ax, f"{title}\n{len(d):,} listings")
for ax in axes[1:]: ax.set_ylabel("")
fig.suptitle("Flagged listings (coloured) over all listings (grey)", x=0.01, y=0.99, ha="left", fontweight="bold")
plt.tight_layout(rect=[0, 0, 1, 0.94]); plt.show()
print("Share of flagged listings in Manhattan:",
      {c: f"{(df.loc[df[c], 'neighbourhood_group'] == 'Manhattan').mean():.0%}" for _, c, _ in panels},
      "| all listings:", f"{(df.neighbourhood_group == 'Manhattan').mean():.0%}")
''')
takeaway("anomaly_map")
md("""
### Proposed cleaning rules
| # | Rule | Action | Why |
|---|------|--------|-----|
| 1 | `price == 0` | **drop** | Impossible nightly price; a data-entry or placeholder error. |
| 2 | price beyond 3×IQR of log price *within room type* | **drop from price modelling**, keep in a separate "luxury / suspicious" table | Fences are $1,591 (entire home), $652 (private room) and $880 (shared room): 221 listings. The extreme ones ($8k–$10k) have ≤ 6 reviews and often 30–100-night minimums, which looks like placeholder pricing. They dominate squared-error metrics. |
| 3 | `minimum_nights > 365` | **drop** | Not a short-term rental; often a typo (e.g. 999, 1250). |
| 4 | `30 < minimum_nights ≤ 365` | **keep, add `long_stay` flag, cap the feature at 365** | A legitimate monthly-rental segment, priced differently per night. |
| 5 | hosts with > 20 listings | **keep, add `commercial_host` flag** | Real listings, but corporate operators (serviced apartments) behave differently. |
| 6 | `availability_365 == 0` | **keep, add `inactive` flag** | Probably inactive or calendar-blocked listings; their prices may be stale. |
| 7 | `reviews_per_month` missing | **impute 0** (see section 3) | Structural zero. |
""")
code(r'''
clean = df[~df["flag_price"] & ~df["flag_min_nights_gt365"]].copy()
clean["long_stay"] = clean["minimum_nights"] > 30
clean["commercial_host"] = clean["flag_host_many"]
clean["inactive"] = clean["availability_365"] == 0
print(f"raw: {len(df):,} rows -> clean: {len(clean):,} rows (removed {len(df) - len(clean):,}, {(len(df) - len(clean)) / len(df):.2%})")
print(f"price range after cleaning: ${clean.price.min()} - ${clean.price.max():,}")
''')

# ---------------------------------------------------------------- 7 clustering
md("""
## 7. Location clustering
KMeans on coordinates projected to kilometres (longitude scaled by cos(latitude)), so the distance is geographic. The number of clusters is chosen from inertia and silhouette, measured on a 10k sample.
""")
code(r'''
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

lat0 = clean["latitude"].mean()
XY = np.column_stack([(clean["longitude"] - clean["longitude"].mean()) * 111.32 * np.cos(np.deg2rad(lat0)),
                      (clean["latitude"] - lat0) * 110.57])
rng = np.random.default_rng(SEED)
sample_idx = rng.choice(len(XY), 10000, replace=False)
ks = list(range(2, 17))
inertia, sil = [], []
for k in ks:
    km = KMeans(k, n_init=4, random_state=SEED).fit(XY)
    inertia.append(km.inertia_)
    sil.append(silhouette_score(XY[sample_idx], km.labels_[sample_idx]))
fig, axes = plt.subplots(1, 2, figsize=(12, 3.2))
axes[0].plot(ks, np.array(inertia) / 1e3, color=BLUE, marker="o", ms=5)
axes[0].set_xlabel("k"); axes[0].set_ylabel("inertia (thousand km²)"); axes[0].set_title("Elbow", loc="left")
axes[1].plot(ks, sil, color=BLUE, marker="o", ms=5)
axes[1].set_xlabel("k"); axes[1].set_ylabel("silhouette"); axes[1].set_title("Silhouette (10k sample)", loc="left")
for ax in axes: ax.set_xticks(ks)
plt.tight_layout(); plt.show()
print(pd.DataFrame({"k": ks, "silhouette": np.round(sil, 3)}).set_index("k").T)
''')
takeaway("elbow")
code(r'''
K = __K__
km = KMeans(K, n_init=20, random_state=SEED).fit(XY)
clean["loc_cluster"] = km.labels_
# relabel clusters 0..K-1 in order of median price (0 = cheapest) so labels are interpretable
order = clean.groupby("loc_cluster")["price"].median().sort_values().index
remap = {old: new for new, old in enumerate(order)}
clean["loc_cluster"] = clean["loc_cluster"].map(remap)

cl = clean.groupby("loc_cluster").agg(
    n=("id", "size"), median_price=("price", "median"), mean_price=("price", "mean"),
    q25=("price", lambda s: s.quantile(.25)), q75=("price", lambda s: s.quantile(.75)),
    pct_entire_home=("room_type", lambda s: (s == "Entire home/apt").mean() * 100),
    main_borough=("neighbourhood_group", lambda s: s.mode()[0]),
    top_neighbourhoods=("neighbourhood", lambda s: ", ".join(s.value_counts().index[:3])),
    lat=("latitude", "mean"), lon=("longitude", "mean"))
cl
''')
code(r'''
med = clean["loc_cluster"].map(cl["median_price"])
fig, ax = plt.subplots(figsize=(10, 9.5))
norm = mpl.colors.Normalize(cl.median_price.min(), cl.median_price.max())
sc = ax.scatter(clean["longitude"], clean["latitude"], c=med, cmap=seq_cmap, norm=norm, s=1.2, linewidths=0, rasterized=True)
for c, r in cl.iterrows():
    ax.text(r.lon, r.lat, f"C{c}\n${r.median_price:,.0f}", ha="center", va="center", fontsize=8, fontweight="bold",
            color=INK, bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#9c9c9c", lw=0.6, alpha=0.9))
nyc_map_axes(ax, f"{K} location clusters (KMeans), coloured by cluster median price; labels = cluster id + median")
cb = fig.colorbar(sc, ax=ax, shrink=0.55); cb.set_label("cluster median price ($/night)")
plt.tight_layout(); plt.show()
''')
takeaway("cluster_map")
code(r'''
fig, axes = plt.subplots(1, 2, figsize=(15, 4.2), gridspec_kw={"width_ratios": [1.4, 1]})
sns.boxplot(data=clean, x="loc_cluster", y="price", color=BLUE, showfliers=False, width=0.6, linewidth=1,
            boxprops=dict(edgecolor="white"), medianprops=dict(color="white", lw=2), ax=axes[0])
axes[0].set_yscale("log"); axes[0].set_yticks([20, 50, 100, 200, 500], ["$20", "$50", "$100", "$200", "$500"])
axes[0].set_xticklabels([f"C{c}\n{cl.loc[c, 'main_borough'][:9]}" for c in cl.index], fontsize=8)
axes[0].set_xlabel("cluster (sorted by median price) / main borough"); axes[0].set_ylabel("price ($/night, log)")
axes[0].set_title("Price distribution by location cluster", loc="left"); axes[0].grid(axis="x", visible=False)

piv = pd.pivot_table(clean, index="loc_cluster", columns="room_type", values="price", aggfunc="median")
sns.heatmap(piv.T, cmap=seq_cmap, annot=True, fmt=".0f", annot_kws={"size": 8}, linewidths=1, linecolor="white",
            cbar_kws={"label": "median price ($)", "shrink": 0.8}, ax=axes[1])
axes[1].set_xticklabels([f"C{c}" for c in piv.index]); axes[1].set_xlabel("cluster"); axes[1].set_ylabel("")
axes[1].set_title("Median price: cluster × room type", loc="left"); axes[1].grid(False)
plt.tight_layout(); plt.show()

h = stats.kruskal(*[g["price"].values for _, g in clean.groupby("loc_cluster")])
print(f"Kruskal-Wallis across clusters: H = {h.statistic:,.0f}, p = {h.pvalue:.1e}")
for rt in ["Entire home/apt", "Private room"]:
    sub = clean[clean.room_type == rt]
    h = stats.kruskal(*[g["price"].values for _, g in sub.groupby("loc_cluster")])
    m = sub.groupby("loc_cluster")["price"].median()
    print(f"  within {rt:15s}: H = {h.statistic:,.0f}, p = {h.pvalue:.1e}; cluster medians ${m.min():.0f}-${m.max():.0f} ({m.max() / m.min():.1f}x)")
''')
takeaway("cluster_box")

# ---------------------------------------------------------------- 8 model
md("""
## 8. Baseline price model and feature importance
Target: `log(price)` on the cleaned data, where errors are proportional (a $20 miss matters more on a $60 room than on a $600 loft). There is a random 80/20 split. Three models are compared: a median baseline, Ridge on one-hot and scaled features, and gradient-boosted trees. Importance comes from **permutation importance on the test set** (model-based) and **mutual information** (model-free).
""")
code(r'''
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler, OrdinalEncoder
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import Ridge
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import r2_score, mean_absolute_error, median_absolute_error
from sklearn.inspection import permutation_importance
from sklearn.feature_selection import mutual_info_regression

clean["min_nights_capped"] = clean["minimum_nights"].clip(upper=365)
clean["loc_cluster_cat"] = clean["loc_cluster"].astype(str)
cat_feats = ["room_type", "neighbourhood_group", "loc_cluster_cat"]
num_feats = ["latitude", "longitude", "min_nights_capped", "number_of_reviews", "reviews_per_month",
             "calculated_host_listings_count", "availability_365", "days_since_last_review_filled", "has_reviews"]
features = cat_feats + num_feats
X = clean[features].copy(); X["has_reviews"] = X["has_reviews"].astype(int)
y = np.log(clean["price"])
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=SEED)

models = {
    "median baseline": DummyRegressor(strategy="median"),
    "Ridge (one-hot + scaled)": make_pipeline(ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), cat_feats),
        ("num", StandardScaler(), num_feats)]), Ridge(alpha=1.0)),
    "HistGradientBoosting": make_pipeline(ColumnTransformer([
        ("cat", OrdinalEncoder(), cat_feats), ("num", "passthrough", num_feats)]),
        HistGradientBoostingRegressor(max_iter=400, learning_rate=0.06, max_leaf_nodes=48, min_samples_leaf=40,
                                      categorical_features=[0, 1, 2], random_state=SEED)),
}
res = []
for name, m in models.items():
    m.fit(X_tr, y_tr); p = m.predict(X_te)
    res.append({"model": name, "R² (log price)": r2_score(y_te, p),
                "MAE ($)": mean_absolute_error(np.exp(y_te), np.exp(p)),
                "median abs error ($)": median_absolute_error(np.exp(y_te), np.exp(p))})
results = pd.DataFrame(res).set_index("model")
results
''')
code(r'''
best = models["HistGradientBoosting"]
pred = best.predict(X_te)
fig, axes = plt.subplots(1, 2, figsize=(12, 4.4))
hb = axes[0].hexbin(np.exp(y_te), np.exp(pred), gridsize=60, xscale="log", yscale="log", cmap=seq_cmap, mincnt=1, bins="log")
lims = [np.exp(y_te).min(), np.exp(y_te).max()]
axes[0].plot(lims, lims, color=ORANGE, lw=1.5)
axes[0].text(lims[1] * 0.6, lims[1] * 0.75, "perfect\nprediction", color=INK2, fontsize=8, ha="right")
axes[0].set_xlabel("actual price ($, log)"); axes[0].set_ylabel("predicted price ($, log)")
axes[0].set_title("HistGradientBoosting: predicted vs actual (test set)", loc="left"); axes[0].grid(False)
fig.colorbar(hb, ax=axes[0], label="listings (log)")
resid = y_te - pred
by_rt = pd.DataFrame({"rt": X_te["room_type"], "abs_pct_err": np.abs(np.exp(resid) - 1) * 100}).groupby("rt")["abs_pct_err"].median()
axes[1].barh(by_rt.index, by_rt.values, color=[ROOM_COLORS[r] for r in by_rt.index], height=0.55)
for yy, v in enumerate(by_rt.values): axes[1].text(v + 0.5, yy, f"{v:.0f}%", va="center", fontsize=8.5)
axes[1].set_xlabel("median absolute % error"); axes[1].grid(axis="y", visible=False)
axes[1].set_title("Typical error by room type", loc="left")
plt.tight_layout(); plt.show()
''')
takeaway("pred_vs_actual")
code(r'''
perm = permutation_importance(best, X_te, y_te, n_repeats=5, random_state=SEED, scoring="r2", n_jobs=1)
imp = pd.DataFrame({"perm_importance (ΔR²)": perm.importances_mean, "std": perm.importances_std}, index=features)

X_mi = X.copy()
for c in cat_feats: X_mi[c] = X_mi[c].astype("category").cat.codes
mi_idx = np.random.default_rng(SEED).choice(len(X_mi), 15000, replace=False)
mi = mutual_info_regression(X_mi.iloc[mi_idx], y.iloc[mi_idx], discrete_features=[X_mi.columns.get_loc(c) for c in cat_feats + ["has_reviews"]],
                            random_state=SEED)
imp["mutual_info (nats)"] = mi
imp = imp.sort_values("perm_importance (ΔR²)")

fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), sharey=True)
axes[0].barh(imp.index, imp["perm_importance (ΔR²)"], xerr=imp["std"], color=BLUE, height=0.6, error_kw=dict(ecolor=INK2, lw=1))
axes[0].set_xlabel("drop in test R² when shuffled"); axes[0].set_title("Permutation importance (HistGradientBoosting)", loc="left")
axes[1].barh(imp.index, imp["mutual_info (nats)"], color=BLUE, height=0.6)
axes[1].set_xlabel("mutual information with log price (nats)"); axes[1].set_title("Mutual information (model-free)", loc="left")
for ax in axes: ax.grid(axis="y", visible=False)
plt.tight_layout(); plt.show()
imp.sort_values("perm_importance (ΔR²)", ascending=False).round(4)
''')
takeaway("importance")
code(r'''
groups = {"room type": ["room_type"],
          "location (lat, lon, cluster, borough)": ["latitude", "longitude", "loc_cluster_cat", "neighbourhood_group"],
          "stay rules (minimum nights)": ["min_nights_capped"],
          "availability": ["availability_365"],
          "reviews (count, rate, recency, flag)": ["number_of_reviews", "reviews_per_month", "days_since_last_review_filled", "has_reviews"],
          "host size": ["calculated_host_listings_count"]}
base = r2_score(y_te, pred); rng = np.random.default_rng(SEED); out = {}
for g, cols in groups.items():
    drops = []
    for _ in range(5):
        Xp = X_te.copy(); perm_idx = rng.permutation(len(Xp))
        for c in cols: Xp[c] = Xp[c].values[perm_idx]   # shuffle the group jointly
        drops.append(base - r2_score(y_te, best.predict(Xp)))
    out[g] = np.mean(drops)
grouped = pd.Series(out).sort_values(ascending=False).to_frame("ΔR² when group is shuffled")
print(f"test R² of HistGradientBoosting = {base:.3f}")
grouped.round(3)
''')
md("""
The grouped permutation shuffles correlated features together (lat, lon, cluster and borough all encode "where"). This gives a fairer split of credit than single-feature importance, which understates correlated groups.
""")

nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, "agentic_eda_airbnb.ipynb")
print(f"wrote notebook with {len(cells)} cells")
