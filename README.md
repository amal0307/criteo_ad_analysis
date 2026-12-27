# Who Should See Our Ads? Incrementality & Uplift Targeting at Scale

Causal analysis of a **13.98M-user randomized advertising experiment** (Criteo Uplift v2.1): measuring what ads actually *cause*, finding the users they persuade, and turning that into a profit-maximizing targeting policy.

![Dashboard](reports/figures/dashboard.png)

## TL;DR

- **Ads work, but standard analyses overstate them.** Seeing an ad raises conversion by **2.5 pp** (95% CI 2.1–2.9) among reachable users. The naive "exposed vs. control" comparison **doubles** this (5.2 pp), and even the textbook treated-vs-control ITT is inflated **30–45%** by hidden imbalance in the pooled experiment data.
- **A propensity AUC of 0.509 looked like clean randomization, but it wasn't safe.** The small imbalance was concentrated among the most ad-responsive users. Correcting it (Lin regression adjustment, post-stratification, IPW) moved the visit ITT from 1.03 pp to **0.70–0.79 pp**.
- **Targeting ~20% of users earns 2.8× the profit of targeting everyone.** A simple rule ("target if predicted uplift > break-even") achieves **99.4%** of the hindsight-optimal profit.
- **Uplift modeling only pays off when ads are expensive.** Below a ~0.6 pp break-even, a plain "likely visitor" model performs the same. Above ~1 pp, the uplift model earns **7% to 200% more**, because only true persuadables are worth paying for.

📄 **[One-page decision memo](reports/memo/decision_memo.md)** for a non-technical audience.

---

## The business question

An advertiser can't show ads to everyone profitably. Most ad-targeting systems pick users **most likely to convert**, but many of those users would have converted anyway. The question that matters is causal: **whose behavior does the ad actually change, and is it worth the cost?**

## Data

[Criteo Uplift Prediction Dataset v2.1](https://ailab.criteo.com/criteo-uplift-prediction-dataset/): 13,979,592 users from incrementality tests in which 15% of users were randomly held out from ads.

| Field | Meaning |
|---|---|
| `f0`–`f11` | 12 anonymized pre-treatment features |
| `treatment` | assigned to the ad-eligible group (85%) |
| `exposure` | actually saw an ad (only **3.6%** of treated users) |
| `visit`, `conversion` | outcomes (4.7% and 0.29% overall) |

## Approach

### 1. Analytics engineering: DuckDB + dbt
`staging → intermediate → marts`, with **31 automated data tests**, including experiment-integrity checks that run with every build:
- control users must never be exposed (holdout leakage)
- sample-ratio mismatch (SRM) χ² test
- covariate balance (standardized mean differences)
- a deterministic, hash-based 70/30 train/test split, tested to preserve the treatment ratio

### 2. Experiment readout
| Check | Result |
|---|---|
| SRM (target 85/15) | χ² = 0.000002, pass; an exact match suggests resampling to 85/15 |
| Holdout leakage | 0 control users exposed |
| Covariate balance | max \|SMD\| 0.049: passes the 0.1 rule but is ~50× larger than chance |
| Propensity AUC | 0.509: near-random, but **the imbalance sits in the highest-uplift segments** |

The ITT is diluted ~28× by non-compliance, so the **complier average causal effect (CACE)** is estimated via the Wald estimator, which is valid because non-compliance is one-sided (control users can never be exposed).

**How each methodological choice changes the answer:**

| Method | Visit | Conversion |
|---|---|---|
| Naive: exposed vs. control *(biased)* | 37.6 pp | 5.18 pp |
| CACE, unadjusted | 28.7 pp | 3.20 pp |
| **CACE, Lin-adjusted** | **22.2 pp** | **2.51 pp** |
| ITT, unadjusted | 1.03 pp | 0.115 pp |
| ITT, post-stratified | 0.93 pp | 0.101 pp |
| ITT, Lin (2013) adjusted | 0.79 pp | 0.089 pp |
| ITT, inverse propensity weighted | 0.70 pp | — |

**Power:** the conversion MDE is 4.8% relative lift; the average effect would have been detectable with ~151K users. The full 14M sample is what makes *segment-level* targeting possible. The 85/15 split needs **1.96×** the users of a 50/50 split for equal precision.

### 3. Uplift modeling
S-, T- and X-learners (LightGBM) vs. a **response-model baseline** (predicting who visits if shown an ad, the common industry approach). Models predict visit uplift; conversion is too rare to model per user. Evaluation uses **IPW-adjusted Qini curves** with **Poisson-bootstrap** confidence intervals.

![Qini curves](reports/figures/03_qini_curves.png)

| Model | Qini gain (95% CI) | Top-10% capture |
|---|---|---|
| **S-learner** | **0.889** (0.845–0.926) | **82.9%** |
| Response model | 0.834 (0.808–0.863) | 71.6% |
| X-learner | 0.751 (0.693–0.807) | 78.7% |
| T-learner | 0.681 (0.610–0.740) | 74.1% |

The S-learner beats the response model by +0.055 Qini gain (95% CI +0.021 to +0.090; better in 99% of bootstrap replicates). The X- and T-learners are significantly *worse* than the baseline: a poorly suited uplift model can underperform simple response targeting.

**Where the models disagree (top 10%):**

| Picked only by… | Visit rate without ad | Uplift from ad |
|---|---|---|
| Response model | 33.5% | +0.82 pp |
| Uplift model | 5.3% | **+3.06 pp** |

The response model picks **sure things**; the uplift model picks **persuadables**.

### 4. Decision layer
Costs and values aren't public, so profit is expressed relative to a **break-even uplift** (cost per user ÷ value per visit) and tested across a 100× range.

![Sensitivity](reports/figures/06_sensitivity.png)

| Break-even uplift | Optimal share targeted | Uplift vs. response model | Target everyone |
|---|---|---|---|
| 0.05–0.6 pp | 16–52% | tied (±0.6%) | profitable |
| 1.08 pp | 12% | **+7%** | loses money |
| 2.32 pp | 8% | **+31%** | loses money |
| 5.0 pp | 4% | **+197%** | loses money |

## What I got wrong first

My first profit curves compared treated and control users across each *cumulative* targeted group. Checking them against my decile-level results showed the totals didn't add up: the curve implied a 1.03 pp overall effect, while the sum of within-decile effects was 0.75 pp. The cumulative comparison was reintroducing the same pooled-experiment imbalance (a Simpson's-paradox effect) that I had already found in the readout. I fixed it with inverse propensity weighting across all Qini and profit evaluations. The fix changed the conclusions: the X-learner went from "tied with baseline" to "significantly worse," and the optimal targeting share dropped from ~40% to ~19%.

## Limitations

- **Original test IDs aren't available.** Imbalance correction relies on the 12 features and may be incomplete; estimates are reported as a range across three adjustment methods.
- **CACE applies to compliers**, the users the campaign can reach, and shouldn't be extrapolated to all users.
- **Economics are hypothetical**; the sensitivity analysis shows where conclusions change.
- **Profit comparisons lack confidence intervals**, and bootstrap CIs reflect evaluation noise, not retraining variance.
- **No sleeping dogs detected:** the lowest-uplift decile was not significantly below zero.

## Reproduce

Requires Python 3.12 or 3.13 and ~5 GB of disk.

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# data (official link is offline; this mirror is byte-identical, SHA-256 2716e1bf...616dc)
curl -L -o data/raw/criteo-uplift-v2.1.csv.gz \
  https://github.com/jszymon/uplift_sklearn_data/releases/download/Criteo/criteo-research-uplift-v2.1.csv.gz

python src/uplift/load_raw.py            # CSV -> DuckDB
cd dbt_project && dbt run && dbt test && cd ..
python src/uplift/propensity.py          # IPW weights for evaluation

# then run in order: notebooks/01_experiment_readout, 02_uplift_models, 03_targeting_decision
python src/uplift/collect_results.py     # -> reports/key_results.json
streamlit run app/app.py
```

## Project structure

```
├── dbt_project/          # staging → intermediate → marts, 31 data tests
├── src/uplift/
│   ├── load_raw.py       # CSV → DuckDB
│   ├── propensity.py     # IPW weights
│   ├── learners.py       # response model, S/T/X-learners
│   ├── evaluation.py     # Qini, bootstrap, profit curves (IPW-aware)
│   └── collect_results.py
├── notebooks/            # 01 readout · 02 uplift models · 03 targeting decision
├── app/app.py            # Streamlit dashboard
└── reports/              # figures, decision memo, key_results.json
```

**Stack:** Python · SQL · DuckDB · dbt · pandas · statsmodels · LightGBM · scikit-learn · Plotly · Streamlit

---

*Dataset © Criteo AI Lab; see the dataset page for license terms. Data is not redistributed in this repository.*