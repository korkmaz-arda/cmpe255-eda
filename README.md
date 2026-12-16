# CMPE 255: EDA, Data Preparation & AutoML + Agentic EDA

| Part | What | Where |
|---|---|---|
| **Part 1 (i)** | Tabular dataset (NYC Airbnb 2019): EDA, cleaning, imputation, anomaly removal, clustering, feature engineering and selection, AutoViML | [`part1/01_tabular_nyc_airbnb.ipynb`](part1/01_tabular_nyc_airbnb.ipynb) |
| **Part 1 (ii)** | Time-series dataset (PJM East hourly load): the same pipeline, adapted for time series | [`part1/02_timeseries_pjm_energy.ipynb`](part1/02_timeseries_pjm_energy.ipynb) |
| **Part 2** | Agentic EDA with an AI agent (Claude Code) | [`part2/`](part2/README.md) |

## 🎥 Video walkthroughs

Each video covers a **code walkthrough** (cell by cell: what it does and why) and the **user journey** (opening, running and reading the results end to end).

| # | Video | Link |
|---|---|---|
| 1 | Part 1 (i): Tabular (NYC Airbnb) | [cmpe255-eda-tabular-nyc-airbnb](https://youtu.be/Ojygq6yaHCc) |
| 2 | Part 1 (ii): Time series (PJM hourly energy) | [cmpe255-eda-timeseries-pjm-energy](https://youtu.be/l3WBCdiuQM8) |
| 3 | Part 2: Agentic EDA (Claude Code) | [cmpe255-eda-agentic-eda-claude-code](https://youtu.be/-5dZdT3dtiA) |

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

## Use of AI tools

A coding agent (Claude Code) was used to scaffold the Part 1 notebooks, and as the agent under study in Part 2. Every step is explained in the notebooks' markdown cells and in the walkthrough videos. Observations and conclusions were checked against the actual outputs. The videos are narrated with an AI voice (Kokoro TTS).
