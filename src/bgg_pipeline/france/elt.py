"""L'ELT de bout en bout, en local (phase 5).

python -m bgg_pipeline.france.elt              # landing + dbt seed/run/test -> data/lake/gold/*.parquet
python -m bgg_pipeline.france.elt --skip-landing
python -m bgg_pipeline.france.elt --compare    # + comparaison au prototype pandas (data/star)

1. Extract-Load : bgg_pipeline.france.landing dépose les extractions dans data/lake/landing.
2. Transform : dbt (projet dans dbt/) construit staging, intermediate, puis les 17 tables du
   schéma en étoile, et exécute les tests du dictionnaire (dbt/models/marts/schema.yml).
   En local, le moteur est duckdb et les tables finales sont des Parquet (data/lake/gold),
   que Power BI lit directement. Sur Databricks, c'est le même projet avec le profil
   `databricks` (voir docs/05_construction.md).
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

import pyarrow.parquet as pq

from ..config import PROJECT_ROOT
from . import landing

logger = logging.getLogger(__name__)

DBT_DIR = PROJECT_ROOT / "dbt"


def dbt(*args: str) -> None:
    from dbt.cli.main import dbtRunner

    os.environ.setdefault("LUDIQUE_LAKE", landing.lake_dir().as_posix())
    cli = [*args, "--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR)]
    cwd = os.getcwd()
    os.chdir(DBT_DIR)  # les chemins relatifs de dbt (target/, logs/) restent dans dbt/
    try:
        result = dbtRunner().invoke(cli)
    finally:
        os.chdir(cwd)
    if not result.success:
        raise SystemExit(f"dbt {' '.join(args)} a échoué")


def empty_gold_tables(gold: Path) -> list[str]:
    """dbt-duckdb écrit une ligne nulle quand une table externe est vide (pour garder le schéma).

    Power BI lirait cette ligne : on réécrit le fichier avec zéro ligne et le même schéma.
    """
    fixed = []
    for f in sorted(gold.glob("*.parquet")):
        t = pq.read_table(f)
        if t.num_rows == 1 and all(c.null_count == 1 for c in t.columns):
            pq.write_table(t.slice(0, 0), f)
            fixed.append(f.stem)
    return fixed


def run(skip_landing: bool = False, compare: bool = False) -> None:
    if not skip_landing:
        landing.run()
    gold = landing.lake_dir() / "gold"
    gold.mkdir(parents=True, exist_ok=True)
    if not (DBT_DIR / "dbt_packages").exists():
        dbt("deps")
    # --full-refresh : une graine dont les colonnes changent est rechargée en entier, sinon
    # dbt-duckdb refuse le fichier. Aucun modèle n'est incrémental : rien d'autre ne change.
    dbt("build", "--fail-fast", "--full-refresh")
    for name in empty_gold_tables(gold):
        logger.info("gold/%s : table vide, ligne nulle de dbt-duckdb retirée", name)
    if compare:
        from .parity import report

        sys.exit(0 if report() else 1)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--skip-landing", action="store_true", help="réutiliser data/lake/landing")
    parser.add_argument("--compare", action="store_true", help="comparer au prototype pandas (data/star)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    run(skip_landing=args.skip_landing, compare=args.compare)


if __name__ == "__main__":
    main()
