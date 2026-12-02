"""Zone d'atterrissage de l'ELT (phase 5) : les extractions brutes, en Parquet.

python -m bgg_pipeline.france.landing          # -> data/lake/landing/<table>/data.parquet
python -m bgg_pipeline.france.landing --s3     # + copie vers s3://$BGG_S3_BUCKET/$BGG_S3_PREFIX/landing/

C'est le « EL » de l'ELT. Les fichiers déposés ici sont ce que les collecteurs de la phase 2
ont extrait, sans règle métier : pas de filtre de confiance, pas de calcul d'année ni de
score. Toutes les transformations sont dans dbt (dbt/models), qui lit cette zone en local
(duckdb) ou ses copies en tables bronze sur Databricks (spark/bronze_ingest.py).

Trois exceptions, assumées parce qu'elles relèvent de l'extraction et pas du métier :
- le XML des fiches BGG est lu ici (jeux du cœur hors du classement public) ;
- la normalisation de texte des titres de ventes (accents, ponctuation) donne la colonne
  `prefixe_connu`. dbt en tire la règle « extension » (voir int_ventes_rapprochees.sql).
- les prix affichés dans les captures des ventes (ventes_prix) : le plus bas et le plus haut
  de chaque produit ; dbt choisit lequel compte (voir int_prix_ventes.sql).
"""

from __future__ import annotations

import argparse
import logging
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from ..config import PROJECT_ROOT, get_settings
from .bestsellers import prices_all
from .bestsellers_profile import _SEP
from .editions import load_games
from .matching import norm

logger = logging.getLogger(__name__)

SEEDS = PROJECT_ROOT / "seeds"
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


def lake_dir() -> Path:
    return get_settings().data_dir / "lake"


def prefix_known(sales: pd.DataFrame) -> pd.Series:
    """Vrai si un préfixe du titre (« Jeu de base - Sous-titre ») est le titre d'un jeu du classement."""
    titles = {norm(t) for t in sales.loc[sales["kind"] == "jeu", "title"]}

    def known(title: str) -> bool:
        parts = _SEP.split(title)
        return any(norm(" - ".join(parts[:i])) in titles for i in range(1, len(parts)))

    return sales["title"].map(known)


def _cored_ids(d: Path) -> set[int]:
    """Tous les jeux que les sources françaises citent, quel que soit le niveau de confiance.

    dbt décidera lesquels garder ; on dépose ici toutes les fiches BGG disponibles en cache.
    """
    awards = pd.read_csv(SEEDS / "award_bgg_links.csv")["bgg_id"]
    sales = pd.read_csv(SEEDS / "bestseller_bgg_links.csv")["bgg_id"]
    controls = pd.read_csv(SEEDS / "trends_controls_bgg.csv", comment="#")["bgg_id"]
    trends = pd.read_parquet(d / "trends_game_metrics.parquet", columns=["game_id"])["game_id"]
    ids = pd.concat([awards, sales, controls, trends]).dropna().astype(int)
    return set(ids[ids > 0])


COUVERTURES_VIDES = {
    "couvertures": {"epoque_id": "int64", "rang": "int64", "jeu_id": "int64", "nom_affiche": "string",
                    "regle": "string", "image_url": "string", "saturation_moy": "float64",
                    "luminosite_moy": "float64", "part_claire": "float64", "part_sombre": "float64",
                    "part_pastel": "float64", "colorfulness": "float64", "teinte_dominante": "float64"},
    "couvertures_palettes": {"epoque_id": "int64", "rang": "int64", "couleur": "string", "part": "float64"},
}


def _couvertures(d: Path, name: str, fichier: str) -> pd.DataFrame:
    """Mesures des couvertures (python -m bgg_pipeline.france.couvertures --dossier).

    Pas encore mesurées : une table vide au bon schéma, pour que dbt tourne quand même.
    """
    f = d / fichier
    if f.exists():
        return pd.read_parquet(f)
    return pd.DataFrame({c: pd.Series(dtype=t) for c, t in COUVERTURES_VIDES[name].items()})


def build() -> dict[str, pd.DataFrame]:
    data = get_settings().data_dir
    d = data / "france"
    wide = pd.read_parquet(d / "wide_games.parquet").drop(columns=["bgg_rank_list"])
    extra = sorted(_cored_ids(d) - set(wide["game_id"]))
    g_x, l_x, v_x = load_games(data / "raw" / "bgg_thing_versions", extra)
    logger.info("%d jeux du classement public, %d fiches du cœur hors classement", len(wide), len(g_x))
    wide["dans_classement"] = True
    g_x["dans_classement"] = False
    games = pd.concat([wide, g_x[[c for c in wide.columns if c in g_x.columns]]], ignore_index=True)

    sales = pd.read_parquet(d / "bestsellers.parquet")
    sales["prefixe_connu"] = prefix_known(sales)

    return {
        "bgg_jeux": games.drop_duplicates("game_id"),
        "bgg_liens": pd.concat([pd.read_parquet(d / "wide_game_links.parquet"), l_x], ignore_index=True),
        "bgg_versions": pd.concat(
            [pd.read_parquet(d / "wide_game_versions.parquet"), v_x], ignore_index=True
        ),
        "ventes_captures": sales,
        "ventes_prix": prices_all(data / "raw" / "wayback" / "philibert", list(sales["snapshot"])),
        "couvertures": _couvertures(d, "couvertures", "couvertures_echantillon.parquet"),
        "couvertures_palettes": _couvertures(d, "couvertures_palettes", "couvertures_palettes.parquet"),
        "trends_mensuel": pd.read_parquet(d / "trends_monthly.parquet"),
        "trends_temoins": pd.read_parquet(d / "trends_controls.parquet"),
        "trends_metriques": pd.read_parquet(d / "trends_game_metrics.parquet"),
    }


def write(tables: dict[str, pd.DataFrame], root: Path) -> list[Path]:
    """Un dossier par table : c'est la forme que lisent duckdb, Spark et Athena."""
    stamp = datetime.now(UTC).replace(microsecond=0, tzinfo=None)
    written = []
    for name, df in tables.items():
        out = df.copy()
        for c in out.select_dtypes(include="category").columns:
            out[c] = out[c].astype("string")
        out["_ingere_le"] = stamp
        target = root / "landing" / name / "data.parquet"
        target.parent.mkdir(parents=True, exist_ok=True)
        out.to_parquet(target, index=False)
        written.append(target)
        logger.info("landing/%s : %d lignes", name, len(out))
    return written


def upload(files: list[Path], root: Path) -> int:
    """Copie la zone d'atterrissage sur S3. Les données BGG restent privées : bucket non public."""
    try:
        import boto3
    except ImportError as exc:  # pragma: no cover - dépendance optionnelle
        raise SystemExit('boto3 est nécessaire : pip install -e ".[aws]"') from exc
    s = get_settings()
    if not s.s3_bucket:
        raise SystemExit("BGG_S3_BUCKET n'est pas défini (voir .env.example)")
    client = boto3.client("s3")
    for f in files:
        key = f"{s.s3_prefix}/{f.relative_to(root).as_posix()}"
        client.upload_file(str(f), s.s3_bucket, key)
        logger.info("s3://%s/%s", s.s3_bucket, key)
    return len(files)


def run(s3: bool = False) -> list[Path]:
    root = lake_dir()
    files = write(build(), root)
    if s3:
        upload(files, root)
    return files


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--s3", action="store_true", help="copier aussi la zone d'atterrissage sur S3")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    run(s3=args.s3)


if __name__ == "__main__":
    main()
