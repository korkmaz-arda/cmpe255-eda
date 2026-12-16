# CMPE 255: EDA, Data Preparation & AutoML + Agentic EDA

## 🎥 Videos

| Part 1 (i): Tabular (NYC Airbnb) | Part 1 (ii): Time series (PJM energy) | Part 2: Agentic EDA |
|:---:|:---:|:---:|
| [![Video 1](https://img.youtube.com/vi/Ojygq6yaHCc/hqdefault.jpg)](https://youtu.be/Ojygq6yaHCc) | [![Video 2](https://img.youtube.com/vi/l3WBCdiuQM8/hqdefault.jpg)](https://youtu.be/l3WBCdiuQM8) | [![Video 3](https://img.youtube.com/vi/-5dZdT3dtiA/hqdefault.jpg)](https://youtu.be/-5dZdT3dtiA) |
| **▶ https://youtu.be/Ojygq6yaHCc** | **▶ https://youtu.be/l3WBCdiuQM8** | **▶ https://youtu.be/-5dZdT3dtiA** |

Each video walks through the code cell by cell and the user journey end to end.

## Contents

| Part | What | Where | Video |
|---|---|---|---|
| **Part 1 (i)** | Tabular dataset (NYC Airbnb 2019): EDA, cleaning, imputation, anomaly removal, clustering, feature engineering and selection, AutoViML | [`part1/01_tabular_nyc_airbnb.ipynb`](part1/01_tabular_nyc_airbnb.ipynb) | [▶ YouTube](https://youtu.be/Ojygq6yaHCc) |
| **Part 1 (ii)** | Time-series dataset (PJM East hourly load): the same pipeline, adapted for time series | [`part1/02_timeseries_pjm_energy.ipynb`](part1/02_timeseries_pjm_energy.ipynb) | [▶ YouTube](https://youtu.be/l3WBCdiuQM8) |
| **Part 2** | Agentic EDA with an AI agent (Claude Code) | [`part2/`](part2/README.md) | [▶ YouTube](https://youtu.be/-5dZdT3dtiA) |

## Run it

Open a notebook in Colab and choose **Runtime → Run all**. The data downloads automatically from Kaggle via `kagglehub`, and no Kaggle login is needed.

| Notebook | Colab |
|---|---|
| Tabular | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/korkmaz-arda/cmpe255-eda/blob/main/part1/01_tabular_nyc_airbnb.ipynb) |
| Time series | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/korkmaz-arda/cmpe255-eda/blob/main/part1/02_timeseries_pjm_energy.ipynb) |

> If Colab asks to restart the runtime after the `pip install` cell, which AutoViML can trigger, restart and continue from the next cell.

Running locally needs Python 3.10–3.12 (AutoViML doesn't install on 3.13): `pip install -r requirements.txt`, then `jupyter lab`.

## Part 1: Datasets

| | Tabular | Time series |
|---|---|---|
| Dataset | [NYC Airbnb Open Data 2019](https://www.kaggle.com/datasets/dgomonov/new-york-city-airbnb-open-data) | [PJM Hourly Energy Consumption](https://www.kaggle.com/datasets/robikscube/hourly-energy-consumption) (`PJME_hourly.csv`) |
| Size | ~49k listings × 16 columns | ~145k hourly rows, 2002–2018 |
| Data types | numeric, categorical (low and high cardinality), geo (lat/lon), datetime, free text, IDs | datetime index + numeric load |
| Task | regression: predict `log(1 + price)` | day-ahead forecasting of hourly load (MW) |

## Part 1: Pipeline

Both notebooks follow the same steps, as the assignment requires:

| Step | Tabular (Airbnb) | Time series (PJM) |
|---|---|---|
| **a) EDA and visualization** | ydata-profiling report; distributions, price by borough/room type, price map, Spearman correlations, review recency, title word counts | ydata-profiling (ts mode); full/weekly/zoomed plots, hour × day-of-week × month seasonality, heatmap, seasonal decomposition, ACF/PACF |
| **Cleaning** | drop IDs/PII, remove `price = 0`, dedupe, fix dtypes, cap `minimum_nights` | sort, average duplicate DST hours, reindex to a full hourly grid |
| **b) Imputation** | rule-based (`reviews_per_month` = 0 when there are no reviews), median vs **KNN** for review recency, missingness flag | 4 methods compared on 500 masked known values; best one used |
| **Anomaly removal** | IQR on log-price + **Isolation Forest** (multivariate) | robust z-score spike detector for glitches; Isolation Forest shown as a contrast (it flags real extreme weather) |
| **Clustering** | **KMeans** on lat/lon (elbow + silhouette) → `geo_cluster` feature | **KMeans** on 24-h daily profiles → day types → lagged cluster feature |
| **Feature engineering** | distance to Times Square, title keyword flags, title length, multi-listing host, review recency | calendar, US holidays, cyclical sin/cos, lags ≥ 24 h, rolling stats |
| **Feature selection** | correlation filter → mutual information + random-forest importance | same, computed on the training period only |
| **c) Models** | Ridge, Random Forest, HistGradientBoosting baselines → **AutoViML** | seasonal-naive, Ridge, HistGradientBoosting baselines → **AutoViML**, with a time-based train/test split |

## Part 2: Agentic EDA

An AI agent (**Claude Code**, run headless) does the whole EDA from one plain-English prompt: it writes a plan, writes and runs the code, draws charts, checks its own outputs and fixes its own errors, and returns an executed notebook with 7 key insights. The same Airbnb dataset is used so the agent's findings can be compared with the manual EDA. See [`part2/README.md`](part2/README.md) for the prompt, the plan, the full transcripts, the notebook and the agent-vs-manual comparison.

## Repository layout

```
cmpe255-eda/
├── README.md
├── requirements.txt
├── data/README.md                  # dataset sources (data is downloaded at runtime)
├── part1/
│   ├── 01_tabular_nyc_airbnb.ipynb
│   └── 02_timeseries_pjm_energy.ipynb
├── part2/
│   ├── README.md                   # how the agent ran, agent vs manual comparison
│   └── agent_run/                  # prompt, plan, transcripts, the agent's executed notebook
└── reports/                        # ydata-profiling HTML reports (generated)
```
