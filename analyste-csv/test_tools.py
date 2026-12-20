import main

CSV_SEMICOLON = """date;ville;produit;categorie;montant;quantite
2026-01-05;Paris;Laptop;Informatique;1200;1
2026-01-05;Lyon;Souris;Informatique;25;2
2026-01-06;Paris;Clavier;Informatique;80;1
2026-01-07;Marseille;Chaise;Bureau;150;3
2026-01-07;Lyon;Bureau;Bureau;299;1
2026-01-08;Paris;Écran;Informatique;250;2
"""

CSV_COMMA = """date,city,product,amount
2026-02-01,Paris,A,10.5
2026-02-02,Lyon,B,20
2026-02-03,Paris,C,not-a-number
"""

loaded = main.load_csv(CSV_SEMICOLON)
assert loaded["row_count"] == 6, loaded
assert loaded["columns"] == ["date", "ville", "produit", "categorie", "montant", "quantite"], loaded
assert len(loaded["preview"]) == 5
print("load_csv OK:", loaded["row_count"], "lignes,", len(loaded["columns"]), "colonnes")

described = main.describe_columns(CSV_SEMICOLON)
by_name = {c["column"]: c for c in described}
assert by_name["montant"]["type"] == "numerique", by_name["montant"]
assert by_name["montant"]["min"] == 25
assert by_name["montant"]["max"] == 1200
assert by_name["ville"]["type"] == "texte"
assert by_name["date"]["type"] == "date"
print("describe_columns OK:", [(c["column"], c["type"]) for c in described])

filtered = main.filter_rows(CSV_SEMICOLON, column="ville", operator="equals", value="Paris")
assert filtered["total"] == 3, filtered
filtered = main.filter_rows(CSV_SEMICOLON, column="montant", operator="gt", value="100")
assert filtered["total"] == 4, filtered
filtered = main.filter_rows(CSV_SEMICOLON, column="produit", operator="contains", value="sour")
assert filtered["total"] == 1, filtered
filtered = main.filter_rows(CSV_SEMICOLON, column="ville", operator="not_empty")
assert filtered["total"] == 6, filtered
print("filter_rows OK")

aggregated = main.aggregate_by_group(CSV_SEMICOLON, group_by="ville")
counts = {g["groupe"]: g["lignes"] for g in aggregated["groupes"]}
assert counts == {"Lyon": 2, "Marseille": 1, "Paris": 3}, counts
aggregated = main.aggregate_by_group(
    CSV_SEMICOLON, group_by="categorie", agg_column="montant", agg_function="sum"
)
sums = {g["groupe"]: g["valeur"] for g in aggregated["groupes"]}
assert sums == {"Bureau": 449, "Informatique": 1555}, sums
aggregated = main.aggregate_by_group(
    CSV_SEMICOLON, group_by="ville", agg_column="montant", agg_function="avg"
)
avgs = {g["groupe"]: g["valeur"] for g in aggregated["groupes"]}
assert avgs["Paris"] == (1200 + 80 + 250) / 3, avgs
print("aggregate_by_group OK:", sums)

loaded = main.load_csv(CSV_COMMA)
assert loaded["row_count"] == 3
aggregated = main.aggregate_by_group(CSV_COMMA, group_by="city", agg_column="amount", agg_function="sum")
sums = {g["groupe"]: g["valeur"] for g in aggregated["groupes"]}
assert sums == {"Lyon": 20.0, "Paris": 10.5}, sums
print("CSV à virgule + valeurs non numériques OK:", sums)

for fn, kwargs in [
    (main.load_csv, {"csv_content": ""}),
    (main.filter_rows, {"csv_content": CSV_SEMICOLON, "column": "inconnue"}),
    (main.filter_rows, {"csv_content": CSV_SEMICOLON, "column": "montant", "operator": "gt", "value": "abc"}),
    (main.aggregate_by_group, {"csv_content": CSV_SEMICOLON, "group_by": "ville", "agg_function": "sum"}),
]:
    try:
        fn(**kwargs)
    except main.agents.ToolError as exc:
        print("ToolError attendu:", exc)
    else:
        raise AssertionError(f"ToolError non levé par {fn.__name__} {kwargs}")

print("TOUS LES TESTS PASSENT")
