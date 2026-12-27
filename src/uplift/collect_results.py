"""Merge per-notebook results into reports/key_results.json and print headlines."""

import json
from pathlib import Path

RESULTS_DIR = Path("reports/results")
OUT_PATH    = Path("reports/key_results.json")

parts = {
    "experiment_readout": "01_experiment_readout.json",
    "uplift_models":      "02_uplift_models.json",
    "targeting_decision": "03_targeting_decision.json",
}

results = {}
for key, filename in parts.items():
    path = RESULTS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}: run the matching notebook's final cell first.")
    results[key] = json.loads(path.read_text())

OUT_PATH.write_text(json.dumps(results, indent=2))

# ---- headline check -------------------------------------------------------
r  = results["experiment_readout"]
v  = r["outcomes"]["visit"]
c  = r["outcomes"]["conversion"]
m  = results["uplift_models"]
d  = results["targeting_decision"]
pp = lambda x: f"{x * 100:.3f} pp"

print(f"Saved {OUT_PATH}\n")
print(f"Users: {r['n_users']:,}  |  treated share {r['treatment_ratio']:.4f}  |  "
      f"SRM chi2 {r['srm_chi2']:.6f}  |  compliance {r['compliance_rate']:.4f}")
print(f"Propensity AUC: {d['propensity_auc']:.4f}\n")

print("VISIT")
print(f"  ITT raw {pp(v['itt_unadjusted'])}  |  Lin {pp(v['itt_lin_adjusted'])}  |  "
      f"IPW {pp(d['itt_visit_ipw'])}")
print(f"  CACE raw {pp(v['cace_unadjusted'])}  |  CACE Lin {pp(v['cace_lin_adjusted'])}")
print(f"  Naive exposed-vs-control {pp(v['naive_exposed_vs_control'])}\n")

print("CONVERSION")
print(f"  ITT raw {pp(c['itt_unadjusted'])}  |  Lin {pp(c['itt_lin_adjusted'])}")
print(f"  CACE Lin {pp(c['cace_lin_adjusted'])}  "
      f"(95% CI {pp(c['cace_lin_adjusted_ci'][0])} to {pp(c['cace_lin_adjusted_ci'][1])})")
print(f"  Naive exposed-vs-control {pp(c['naive_exposed_vs_control'])}\n")

s_vs_r = m["bootstrap_vs_response"]["S-learner"]
print("UPLIFT MODELS (IPW)")
print(f"  S-learner vs response, Qini gain diff: {s_vs_r['mean_diff']:+.3f} "
      f"(95% CI {s_vs_r['ci_low']:+.3f} to {s_vs_r['ci_high']:+.3f})")
print(f"  Top-10% capture: S-learner {m['summary']['S-learner']['capture_top_10pct']:.1%}  |  "
      f"response {m['summary']['Response model (baseline)']['capture_top_10pct']:.1%}\n")

pol = d["policies_base_case"]
print(f"DECISION (break-even {d['assumptions']['break_even_uplift']*100:.2f} pp)")
print(f"  S-learner best profit {pol['S-learner (uplift)']['max_profit_per_million']:,.0f} "
      f"targeting {pol['S-learner (uplift)']['best_share_targeted']:.1%}")
print(f"  Target everyone       {pol['Target everyone']['max_profit_per_million']:,.0f}")
print(f"  Threshold rule        {pol['S-learner threshold rule (score > break-even)']['pct_of_best_profit']:.1f}% of best")