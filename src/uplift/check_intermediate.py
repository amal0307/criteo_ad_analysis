import duckdb

con = duckdb.connect("data/processed/criteo.duckdb", read_only=True)

print("Users per experiment arm:")
print(con.execute("""
    SELECT
        experiment_arm,
        COUNT(*)                                          AS n_users,
        ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_users
    FROM intermediate.int_users__experiment
    GROUP BY experiment_arm
    ORDER BY n_users DESC
""").df())

print("\nTrain/test split by treatment:")
print(con.execute("""
    SELECT
        data_split,
        COUNT(*)                                       AS n_users,
        ROUND(AVG(CASE WHEN is_treated THEN 1.0 ELSE 0 END), 4) AS treatment_ratio
    FROM intermediate.int_users__experiment
    GROUP BY data_split
""").df())

print("\nDecile sizes for f0 (uneven buckets = repeated values):")
print(con.execute("""
    SELECT f0_decile, COUNT(*) AS n_users
    FROM intermediate.int_users__feature_deciles
    GROUP BY f0_decile
    ORDER BY f0_decile
""").df())

con.close()