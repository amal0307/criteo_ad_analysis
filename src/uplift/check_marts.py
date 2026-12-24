import duckdb
import pandas as pd

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 30)
pd.set_option("display.float_format", lambda x: f"{x:.6f}")

con = duckdb.connect("data/processed/criteo.duckdb", read_only=True)

for table in [
    "mart_experiment_health",
    "mart_covariate_balance",
    "mart_experiment_effects",
]:
    print(f"\n===== {table} =====")
    print(con.execute(f"SELECT * FROM marts.{table}").df().T
          if table != "mart_covariate_balance"
          else con.execute(f"SELECT * FROM marts.{table}").df())

print("\n===== mart_segment_effects (f0 only) =====")
print(con.execute("""
    SELECT feature, decile, n_treated, n_control, visit_itt, visit_itt_se, conv_itt
    FROM marts.mart_segment_effects
    WHERE feature = 'f0'
""").df())

con.close()