import duckdb

RAW = "data/raw/criteo-uplift-v2.1.csv.gz"

con = duckdb.connect()

print("Columns:")
print(con.sql(f"DESCRIBE SELECT * FROM read_csv_auto('{RAW}')"))

print("\nOverall numbers:")
print(con.sql(f"""
    SELECT
        COUNT(*)                         AS n_rows,
        ROUND(AVG(treatment), 4)         AS treatment_ratio,
        ROUND(AVG(visit), 4)             AS visit_rate,
        ROUND(AVG(conversion), 5)        AS conversion_rate,
        ROUND(AVG(exposure), 4)          AS exposure_rate
    FROM read_csv_auto('{RAW}')
"""))