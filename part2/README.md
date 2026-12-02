# Part 2: Agentic EDA with Databricks Agent Mode

Instead of writing EDA code by hand (Part 1), here an **AI agent** does the exploratory data analysis. We describe what we want in plain English, and the agent:

1. makes a plan,
2. finds the data,
3. writes and runs the code,
4. draws charts,
5. fixes its own errors,
6. returns insights and a notebook we can rerun.

**Tool:** Databricks Assistant in **Agent mode** (the Data Science Agent), as covered in the class slides.
Reference walkthrough: https://www.youtube.com/watch?v=E-TC-rj7t0Q

**Dataset:** the same NYC Airbnb 2019 data as Part 1 (i), so the agent's findings can be compared directly with the manual EDA in [`../part1/01_tabular_nyc_airbnb.ipynb`](../part1/01_tabular_nyc_airbnb.ipynb).

---

## Steps

1. **Get a workspace:** sign up for Databricks Free Edition (or use your existing workspace).
2. **Load the data:** download `AB_NYC_2019.csv` from [Kaggle](https://www.kaggle.com/datasets/dgomonov/new-york-city-airbnb-open-data). In Databricks, go to **Catalog → Add data → Create or modify table**, upload the CSV, and save it as a table (e.g. `workspace.default.ab_nyc_2019`).
3. **Open a new notebook** and open the **Assistant** side panel. Switch it to **Agent mode**. Use **Planner** mode if available, so the plan is shown for approval before anything runs. That's the best practice from the slides.
4. **Run the prompts below in order.** Approve or edit the agent's plan at each step.
5. **Export the notebook:** File → Export → **IPython Notebook (.ipynb)** and **HTML**. Save both into this folder as `agentic_eda_airbnb.ipynb` / `agentic_eda_airbnb.html`.
6. **Fill in the comparison table** at the bottom of this file.

## Prompts

> 1. *Explore the table `workspace.default.ab_nyc_2019`. Make a plan for a complete exploratory data analysis: data quality, missing values, distributions, outliers, and what drives `price`. Show me the plan before running anything.*

> 2. *Run the plan. For every chart, add a one-sentence takeaway.*

> 3. *Investigate missing values. Is the missingness in `reviews_per_month` and `last_review` random or explained by another column? Recommend an imputation strategy.*

> 4. *Find anomalous listings (price, minimum_nights, host listing counts). Show them on a map and propose cleaning rules.*

> 5. *Cluster listings by location and show the clusters on a map. How does price differ across clusters?*

> 6. *Which features are most associated with price? Build a quick baseline model and report feature importance.*

> 7. *Summarize the 7 most important insights as a markdown cell at the top of the notebook.*

*Optional:* repeat prompts 1–2 on `PJME_hourly.csv` (the Part 1 time series) and ask about seasonality, missing hours and anomalies.

## What to show in the video

- The **user journey**: upload the data → open Agent mode → prompt → review the plan → watch the agent run → see an error it fixes on its own → final insights.
- The **generated code**: scroll through the cells the agent wrote and explain what each one does.
- **Agent vs manual:** what the agent found that matches Part 1, what it missed, and what it found that Part 1 didn't.

## Agent vs. manual EDA (fill in after running)

| Aspect | Manual (Part 1) | Agent (Part 2) |
|---|---|---|
| Time to first insights | | |
| Missing-value cause found? | yes: missing ⇔ `number_of_reviews == 0` | |
| Outliers / anomalies | IQR + Isolation Forest | |
| Clustering | KMeans on lat/lon | |
| Errors the agent fixed by itself | n/a | |
| Insights it missed / added | | |

## Files in this folder

| File | Contents |
|---|---|
| `README.md` | this guide |
| `agentic_eda_airbnb.ipynb` | *(add)* notebook exported from Databricks |
| `agentic_eda_airbnb.html` | *(add)* HTML export, with charts, viewable without Databricks |
| `screenshots/` | *(optional)* screenshots of the plan and the agent's error fixes |
