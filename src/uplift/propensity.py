"""Train a propensity model on the train split and save inverse propensity
weights (IPW) for the test split.

The dataset pools several experiments, so P(treated | features) varies slightly
by user. These weights correct for that in all downstream evaluation.

Run from the project root:  python src/uplift/propensity.py
"""

from pathlib import Path

import duckdb
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT     = Path(__file__).resolve().parents[2]
DB_PATH  = ROOT / "data" / "processed" / "criteo.duckdb"
OUT_PATH = ROOT / "data" / "processed" / "test_ipw_weights.parquet"
FEATURES = [f"f{i}" for i in range(12)]
feature_sql = ", ".join(f"CAST({f} AS FLOAT) AS {f}" for f in FEATURES)

con = duckdb.connect(str(DB_PATH), read_only=True)

# ~1/3 of the train split (~3.3M users)
train = con.execute(f"""
    SELECT {feature_sql}, is_treated::TINYINT AS t
    FROM intermediate.int_users__experiment
    WHERE data_split = 'train'
      AND md5_number(CAST(user_id AS VARCHAR)) % 3 = 0
""").df()

test = con.execute(f"""
    SELECT user_id, {feature_sql}, is_treated::TINYINT AS t
    FROM intermediate.int_users__experiment
    WHERE data_split = 'test'
""").df()
con.close()

model = lgb.LGBMClassifier(
    n_estimators=300, learning_rate=0.05, num_leaves=63,
    min_child_samples=1000, n_jobs=-1, verbose=-1, random_state=42,
).fit(train[FEATURES].to_numpy(), train.t.to_numpy())

e = np.clip(model.predict_proba(test[FEATURES].to_numpy())[:, 1], 0.01, 0.99)
t = test.t.to_numpy()
w = np.where(t == 1, 1 / e, 1 / (1 - e))

pd.DataFrame({"user_id": test.user_id, "propensity": e, "ipw": w}).to_parquet(OUT_PATH, index=False)

print(f"Propensity AUC on test: {roc_auc_score(t, e):.4f}")
print(f"Saved weights for {len(test):,} test users -> {OUT_PATH}")