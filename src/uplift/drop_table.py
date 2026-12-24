import duckdb

con = duckdb.connect("data/processed/criteo.duckdb")
con.execute("DROP TABLE IF EXISTS marts.mart_segement_effects")
print("Dropped marts.mart_segement_effects")
con.close()