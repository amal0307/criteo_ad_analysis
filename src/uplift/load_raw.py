import duckdb
from pathlib import Path

RAW_CSV = Path("data/raw/criteo-uplift-v2.1.csv.gz")
DB_PATH = Path("data/processed/criteo.duckdb")

DB_PATH.parent.mkdir(parents=True, exist_ok=True)

con = duckdb.connect(str(DB_PATH))

con.sql("CREATE SCHEMA IF NOT EXISTS raw")

con.sql(f"""
    CREATE OR REPLACE TABLE raw.criteo_uplift AS
    SELECT
        ROW_NUMBER() OVER () AS row_id,   -- original file order, used as user ID
        *
    FROM read_csv_auto('{RAW_CSV.as_posix()}')
""")
n = con.execute("SELECT COUNT(*) FROM raw.criteo_uplift").fetchone()[0]
print(f"Loaded {n:,} rows into raw.criteo_uplift")

con.close()