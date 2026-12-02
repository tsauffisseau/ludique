"""Ingestion bronze sur Databricks : zone d'atterrissage (S3 ou volume) -> tables Delta.

Première tâche du job `ludique-elt` (databricks.yml). Lit les Parquet déposés par
`python -m bgg_pipeline.france.landing --s3` et les charge, tels quels, dans
<catalogue>.bronze.<table>, avec deux colonnes de traçabilité. dbt (deuxième tâche)
transforme ensuite le bronze en staging, intermediate et marts.

    bronze_ingest.py --source s3://<bucket>/<prefix>/landing --catalog ludique
    bronze_ingest.py --source /Volumes/ludique/landing/fichiers --catalog ludique

Autonome (pas d'import du paquet bgg_pipeline) : Databricks l'exécute seul. La liste des
tables doit rester celle de bgg_pipeline.france.landing.TABLES (un test le vérifie).
"""

from __future__ import annotations

import argparse

TABLES = (
    "bgg_jeux",
    "bgg_liens",
    "bgg_versions",
    "ventes_captures",
    "ventes_prix",
    "couvertures",
    "couvertures_palettes",
    "trends_mensuel",
    "trends_temoins",
    "trends_metriques",
)
# Contrôles minimaux avant d'écraser le bronze : une extraction vide ou dupliquée s'arrête ici.
UNIQUE_KEYS = {"bgg_jeux": ["game_id"], "trends_metriques": ["game_id"]}
# Mesures des couvertures : vides tant que la mesure n'a pas tourné, ce n'est pas une erreur.
OPTIONAL = {"couvertures", "couvertures_palettes"}


def source_path(root: str, table: str) -> str:
    return f"{root.rstrip('/')}/{table}/"


def target_table(catalog: str, table: str) -> str:
    return f"{catalog}.bronze.{table}"


def ingest(spark, root: str, catalog: str) -> dict[str, int]:  # pragma: no cover - Spark
    from pyspark.sql import functions as F

    spark.sql(f"create schema if not exists {catalog}.bronze")
    counts = {}
    for table in TABLES:
        df = (
            spark.read.parquet(source_path(root, table))
            .withColumn("_fichier_source", F.col("_metadata.file_path"))
            .withColumn("_charge_le", F.current_timestamp())
        )
        n = df.count()
        if n == 0 and table not in OPTIONAL:
            raise ValueError(f"{table} : aucune ligne dans {source_path(root, table)}")
        for key in [UNIQUE_KEYS.get(table)] if table in UNIQUE_KEYS else []:
            dup = n - df.select(*key).distinct().count()
            if dup:
                raise ValueError(f"{table} : {dup} doublons sur {key}")
        (
            df.write.format("delta")
            .mode("overwrite")
            .option("overwriteSchema", "true")
            .saveAsTable(target_table(catalog, table))
        )
        counts[table] = n
        print(f"{target_table(catalog, table)} : {n} lignes")
    return counts


def main() -> None:  # pragma: no cover - Spark
    from pyspark.sql import SparkSession

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", required=True, help="dossier landing (s3://… ou /Volumes/…)")
    parser.add_argument("--catalog", default="ludique")
    args = parser.parse_args()
    ingest(SparkSession.builder.getOrCreate(), args.source, args.catalog)


if __name__ == "__main__":
    main()
