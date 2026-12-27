"""Ad Incrementality & Uplift Targeting: results dashboard.

Run from the project root:
    streamlit run app/app.py
"""

import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT        = Path(__file__).resolve().parents[1]
RESULTS     = ROOT / "reports" / "key_results.json"
CURVES      = ROOT / "reports" / "results" / "profit_curves.csv"

st.set_page_config(page_title="Ad Incrementality & Uplift Targeting", layout="wide")

COLORS = {
    "S-learner (uplift)": "#534AB7",
    "X-learner (uplift)": "#AFA9EC",
    "Response model":     "#D85A30",
    "Random":             "#888888",
    "Target everyone":    "#222222",
}


@st.cache_data
def load():
    return json.loads(RESULTS.read_text()), pd.read_csv(CURVES)


R, curves = load()
exp = R["experiment_readout"]
mdl = R["uplift_models"]
dec = R["targeting_decision"]
v   = exp["outcomes"]["visit"]
c   = exp["outcomes"]["conversion"]
pol = dec["policies_base_case"]


def pp(x, d=2):
    return f"{x * 100:.{d}f} pp"


def bar_chart(labels, values, colors, title, y_title="Effect (percentage points)",
              err_plus=None, err_minus=None):
    fig = go.Figure(go.Bar(
        x=labels, y=values, marker_color=colors,
        text=[f"{val:.2f}" for val in values], textposition="outside",
        error_y=None if err_plus is None else dict(
            type="data", array=err_plus, arrayminus=err_minus, visible=True),
    ))
    fig.update_layout(title=title, yaxis_title=y_title, height=380,
                      margin=dict(t=60, b=40, l=40, r=20), showlegend=False)
    return fig


# --------------------------------------------------------------------------
# Header
# --------------------------------------------------------------------------
st.title("Who should see our ads?")
st.caption(
    "Incrementality analysis and uplift targeting on the Criteo Uplift v2.1 dataset: "
    f"{exp['n_users']:,} users from randomized ad experiments."
)

profit_ratio = (pol["S-learner (uplift)"]["max_profit_per_million"]
                / pol["Target everyone"]["max_profit_per_million"])
naive_ratio  = c["naive_exposed_vs_control"] / c["cace_lin_adjusted"]

m1, m2, m3, m4 = st.columns(4)
m1.metric("Users in experiment", f"{exp['n_users'] / 1e6:.2f}M")
m2.metric("Seeing an ad → conversion", f"+{pp(c['cace_lin_adjusted'])}",
          help="Lin-adjusted complier average causal effect (CACE), 95% CI "
               f"{pp(c['cace_lin_adjusted_ci'][0])} to {pp(c['cace_lin_adjusted_ci'][1])}")
m3.metric("Naive analysis overstates by", f"{naive_ratio:.1f}×",
          help="Exposed-vs-control comparison vs. the adjusted causal estimate")
m4.metric("Targeted vs. blanket profit", f"{profit_ratio:.1f}×",
          help="At the base-case assumption (break-even uplift 0.5 pp)")

tab1, tab2, tab3 = st.tabs(["Experiment readout", "Uplift models", "Profit calculator"])

# --------------------------------------------------------------------------
# Tab 1: experiment readout
# --------------------------------------------------------------------------
with tab1:
    st.subheader("Can we trust the experiment?")
    checks = pd.DataFrame([
        ["Sample ratio (target 85/15)",
         f"{exp['treatment_ratio']:.4f} treated, χ² = {exp['srm_chi2']:.6f}",
         "Pass. Exact match suggests the dataset was resampled to 85/15"],
        ["Holdout leakage",
         f"{exp['n_control_exposed']} control users exposed",
         "Pass"],
        ["Covariate balance (max |SMD|)",
         f"{exp['max_abs_smd_treated_vs_control']:.3f}",
         "Pass (< 0.1), but ~50× larger than chance alone"],
        ["Propensity AUC",
         f"{dec['propensity_auc']:.4f}",
         "Near-random, yet imbalance sits in the most responsive users → adjusted"],
        ["Compliance",
         f"{exp['compliance_rate']:.1%} of treated users saw an ad",
         "ITT is heavily diluted → estimate CACE"],
    ], columns=["Check", "Result", "Verdict"])
    st.dataframe(checks, hide_index=True, use_container_width=True)

    st.subheader("How the estimate changes with better methods")
    outcome = st.radio("Outcome", ["visit", "conversion"], horizontal=True)
    o = exp["outcomes"][outcome]

    left, right = st.columns(2)
    with left:
        st.plotly_chart(bar_chart(
            ["Naive<br>exposed vs control", "CACE<br>unadjusted", "CACE<br>Lin-adjusted"],
            [o["naive_exposed_vs_control"] * 100, o["cace_unadjusted"] * 100,
             o["cace_lin_adjusted"] * 100],
            ["#D85A30", "#AFA9EC", "#534AB7"],
            "Effect of actually seeing an ad"), use_container_width=True)
    with right:
        labels = ["ITT<br>unadjusted", "ITT<br>post-stratified", "ITT<br>Lin-adjusted"]
        values = [o["itt_unadjusted"] * 100, o["itt_post_stratified"] * 100,
                  o["itt_lin_adjusted"] * 100]
        colors = ["#D85A30", "#AFA9EC", "#534AB7"]
        if outcome == "visit":
            labels.append("ITT<br>IPW")
            values.append(dec["itt_visit_ipw"] * 100)
            colors.append("#3C3489")
        st.plotly_chart(bar_chart(labels, values, colors,
                                  "Effect of being assigned to ads"),
                        use_container_width=True)

    st.info(
        f"Only {exp['compliance_rate']:.1%} of treated users saw an ad, so the effect of "
        "*assignment* (right) is far smaller than the effect of *seeing* an ad (left). "
        "Both shrink once we correct for imbalance from pooled experiments."
    )

# --------------------------------------------------------------------------
# Tab 2: uplift models
# --------------------------------------------------------------------------
with tab2:
    st.subheader("Which model finds the persuadable users?")
    st.caption(f"Outcome: visit · trained on {mdl['train_rows']:,} users · "
               f"evaluated on {mdl['test_rows']:,} held-out users · IPW-adjusted")

    ci = pd.DataFrame(mdl["bootstrap_ci_ipw"]).T.sort_values("mean", ascending=False)
    bar_colors = ["#D85A30" if "Response" in name else "#534AB7" for name in ci.index]

    left, right = st.columns([3, 2])
    with left:
        st.plotly_chart(bar_chart(
            list(ci.index), list(ci["mean"]), bar_colors,
            "Qini gain over random targeting (95% bootstrap CI)",
            y_title="Qini gain",
            err_plus=list(ci["ci_high"] - ci["mean"]),
            err_minus=list(ci["mean"] - ci["ci_low"])), use_container_width=True)
    with right:
        summary = pd.DataFrame(mdl["summary"]).T
        cap = summary[[col for col in summary.columns if col.startswith("capture")]]
        cap.columns = [col.replace("capture_top_", "Top ").replace("pct", "%") for col in cap.columns]
        st.markdown("**Share of all incremental visits captured**")
        st.dataframe(cap.style.format("{:.1%}"), use_container_width=True)

    st.subheader("Likely visitors vs. persuadable visitors")
    dis = pd.DataFrame(mdl["top10_disagreement"]).T
    dis_view = pd.DataFrame({
        "Users":                 dis["n_users"].map("{:,.0f}".format),
        "Visit rate without ad": dis["visit_rate_control"].map("{:.1%}".format),
        "Uplift from ad":        dis["actual_uplift_pp"].map("{:+.2f} pp".format),
    })
    st.dataframe(dis_view, use_container_width=True)
    st.caption("Within each model's top 10%. Users picked only by the response model "
               "visit often anyway; users picked only by the uplift model respond most to the ad.")

    st.subheader("Are the uplift predictions accurate?")
    cal = pd.DataFrame(mdl["calibration_bins"])
    fig = go.Figure()
    fig.add_bar(x=cal["bin"], y=cal["actual_uplift"] * 100, name="Actual uplift",
                marker_color="#534AB7",
                error_y=dict(type="data", array=1.96 * cal["actual_uplift_se"] * 100))
    fig.add_scatter(x=cal["bin"], y=cal["predicted_uplift"] * 100, name="Predicted uplift",
                    mode="lines+markers", line=dict(color="#D85A30"))
    fig.update_layout(height=380, xaxis_title=f"{mdl['calibration_model']} decile (1 = highest)",
                      yaxis_title="Visit uplift (pp)", margin=dict(t=30, b=40, l=40, r=20))
    st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------------------------------
# Tab 3: profit calculator
# --------------------------------------------------------------------------
with tab3:
    st.subheader("How many users should we target, and with which model?")
    st.markdown(
        "Set the **break-even uplift**: the cost of targeting one user divided by the value "
        "of one incremental visit. A user is worth targeting only if the ad raises their "
        "visit probability by more than this."
    )
    be = st.slider("Break-even uplift (percentage points)",
                   min_value=0.05, max_value=5.0, value=0.50, step=0.05)

    cur = curves.copy()
    cur["profit"] = cur.incremental_per_million - (be / 100) * cur.targeted_per_million

    best = {}
    fig = go.Figure()
    for name in ["S-learner (uplift)", "Response model", "X-learner (uplift)", "Random"]:
        d = cur[cur.policy == name]
        i = d.profit.idxmax()
        best[name] = (max(d.profit.max(), 0.0), d.frac_targeted[i] if d.profit.max() > 0 else 0.0)
        fig.add_scatter(x=d.frac_targeted * 100, y=d.profit, name=name, mode="lines",
                        line=dict(color=COLORS[name], dash="dot" if name == "Random" else "solid"))

    everyone = cur[cur.policy == "Target everyone"].profit.iloc[0]
    fig.add_scatter(x=[100], y=[everyone], name="Target everyone", mode="markers",
                    marker=dict(color=COLORS["Target everyone"], size=10))
    fig.add_hline(y=0, line_color="#cccccc")
    fig.update_layout(height=420, xaxis_title="Share of users targeted (%)",
                      yaxis_title="Profit per 1M users (units: value of one visit)",
                      margin=dict(t=30, b=40, l=40, r=20))
    st.plotly_chart(fig, use_container_width=True)

    s_profit, s_share = best["S-learner (uplift)"]
    r_profit, _       = best["Response model"]
    gain_vs_resp = (s_profit / r_profit - 1) if r_profit > 0 else float("nan")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Optimal share to target", f"{s_share:.0%}")
    k2.metric("Uplift-model profit", f"{s_profit:,.0f}")
    k3.metric("vs. response model", f"{gain_vs_resp:+.1%}")
    k4.metric("Target-everyone profit", f"{everyone:,.0f}",
              delta="loses money" if everyone < 0 else None, delta_color="inverse")

    if abs(gain_vs_resp) < 0.02:
        st.success(f"At {be:.2f} pp, the uplift and response models perform about the same. "
                   "Use the simpler response model and target the top "
                   f"{s_share:.0%} of users.")
    else:
        st.success(f"At {be:.2f} pp, uplift targeting earns {gain_vs_resp:+.0%} vs. the response "
                   f"model. Target only the top {s_share:.0%} of users by predicted uplift.")

    st.caption("Costs and values are hypothetical (Criteo does not publish them). "
               "Profits are IPW-adjusted estimates on the held-out test set, scaled to 1M users.")

# --------------------------------------------------------------------------
# Footer
# --------------------------------------------------------------------------
with st.expander("Method and limitations"):
    st.markdown(
        "- **Data:** Criteo Uplift v2.1, a pool of randomized incrementality tests (85% treated / 15% control).\n"
        "- **Pipeline:** DuckDB + dbt (staging → intermediate → marts) with data-quality and experiment-validity tests.\n"
        "- **Causal estimates:** ITT, CACE via the Wald estimator, Lin (2013) regression adjustment, "
        "post-stratification, and inverse propensity weighting.\n"
        "- **Uplift models:** S-, T-, X-learners (LightGBM) vs. a response-model baseline, "
        "evaluated with IPW-adjusted Qini curves and Poisson-bootstrap CIs.\n"
        "- **Limitations:** original test IDs unavailable, so imbalance correction relies on features; "
        "CACE applies to reachable users only; economics are assumptions; "
        "profit comparisons lack confidence intervals."
    )