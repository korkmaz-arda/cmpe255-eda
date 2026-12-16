# Part 2: Agentic EDA with an AI agent (Claude Code)

Instead of writing EDA code by hand (Part 1), an **AI agent** did the exploratory data analysis here. I gave it one plain-English prompt, and the agent:

1. wrote a plan ([`PLAN.md`](agent_run/PLAN.md)),
2. wrote the analysis code and ran it,
3. drew the charts and wrote a one-sentence takeaway under each one,
4. diagnosed and fixed its own problems (a 40× slowdown from multi-threading, a column-index bug, a host rule that caught only one host, an overlapping chart title),
5. returned a notebook that runs end to end, with the 7 key insights at the top.

**Tool:** Claude Code, run headless (`claude -p "<prompt>"`, model `claude-opus-5-5`). No analysis code was written by me.
**Dataset:** the same NYC Airbnb 2019 data as Part 1 (i), so the results can be compared with the manual EDA in [`../part1/01_tabular_nyc_airbnb.ipynb`](../part1/01_tabular_nyc_airbnb.ipynb).

## Files

| File | Contents |
|---|---|
| [`agent_run/PROMPT.txt`](agent_run/PROMPT.txt) | the prompt, my only input |
| [`agent_run/PLAN.md`](agent_run/PLAN.md) | the agent's plan, written before any code |
| [`agent_run/agentic_eda_airbnb.ipynb`](agent_run/agentic_eda_airbnb.ipynb) | the agent's executed notebook: 61 cells, 15 charts, 7 insights at the top |
| [`agent_run/build_notebook.py`](agent_run/build_notebook.py), [`agent_run/takeaways.py`](agent_run/takeaways.py) | the scripts the agent wrote to generate the notebook |
| [`agent_run/transcript_session1.md`](agent_run/transcript_session1.md) | full transcript, session 1: plan, first build, speed diagnosis (stopped by my 40-minute limit) |
| [`agent_run/transcript_session2.md`](agent_run/transcript_session2.md) | full transcript, session 2: the same session resumed, then final runs, chart checks, verification and the final answer |

The only change made to the agent's output: `$` signs in its markdown cells are escaped (`\$`), so that Jupyter and GitHub don't render text like "$191 vs $90" as math.

## How it ran

```bash
claude -p "$(cat PROMPT.txt)" --permission-mode acceptEdits \
  --allowedTools "Bash(python:*) Bash(jupyter:*) ... Read Write Edit Glob Grep TodoWrite" \
  --output-format stream-json --verbose > transcript.jsonl
# session 1 hit the 40-minute limit; resumed with:
claude -p "Continue from where you left off ..." --resume <session-id> ...
```

## Agent vs. manual EDA

| Aspect | Manual (Part 1) | Agent (Part 2) |
|---|---|---|
| Effort from me | wrote every cell | one prompt and one "continue" |
| Time | hours | about 70 minutes of agent time over 2 sessions |
| Cause of missing values found? | yes: missing ⇔ `number_of_reviews == 0` | yes, plus a formal test (a classifier predicts missingness with AUC 0.85, so the data is not MCAR) |
| Imputation | `reviews_per_month` = 0, KNN for review recency, `has_reviews` flag | `reviews_per_month` = 0, `has_reviews` flag, sentinel value for recency |
| Anomalies | IQR + Isolation Forest, 1,575 rows removed | rule-based flags within room type, shown on a map; drops only 262 rows, flags the rest |
| Clustering | KMeans k = 8 on lat/lon | KMeans k = 12; notes that the silhouette is flat (no natural k) |
| Model | AutoViML and baselines, R² 0.66–0.67 on log price | HistGradientBoosting, R² 0.66 on log price |
| Errors fixed by itself | n/a | slowdown from multi-threading, a column-index bug, a weak host rule, an overlapping chart title |
| Added insights | KNN vs median comparison | a commercial-host segment (38 hosts own 2,205 listings) and within-room-type price gaps |
| Missed or not done | n/a | no AutoML (not asked for); needed a person to set the limits and check the result |

## Video

See the main [README](../README.md#-video-walkthroughs).
