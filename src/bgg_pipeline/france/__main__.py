"""Ligne de commande de l'univers France.

python -m bgg_pipeline.france awards     # palmarès -> seeds/awards.csv
python -m bgg_pipeline.france match      # titres -> identifiants BGG (long : ~2 s par appel)
python -m bgg_pipeline.france enrich     # fiches + éditions -> data/france/*.parquet
python -m bgg_pipeline.france all        # les trois à la suite
"""

from __future__ import annotations

import argparse
import logging
import sys

import pandas as pd

from ..config import PROJECT_ROOT, get_settings
from ..extract import BGGClient
from .awards import build_awards
from .editions import french_edition_summary, load_games
from .matching import CachedBGG, match_titles

SEEDS = PROJECT_ROOT / "seeds"
AWARDS_CSV = SEEDS / "awards.csv"
OVERRIDES_CSV = SEEDS / "award_bgg_overrides.csv"
LINKS_CSV = SEEDS / "award_bgg_links.csv"

logger = logging.getLogger("bgg_pipeline.france")


def _raw_dir():
    return get_settings().data_dir / "raw"


def _out_dir():
    d = get_settings().data_dir / "france"
    d.mkdir(parents=True, exist_ok=True)
    return d


def step_awards(refresh: bool) -> None:
    df = build_awards(_raw_dir() / "wikipedia", refresh)
    SEEDS.mkdir(exist_ok=True)
    df.to_csv(AWARDS_CSV, index=False, encoding="utf-8")
    logger.info("%d lignes de palmarès -> %s", len(df), AWARDS_CSV)


def step_match(offline: bool) -> None:
    s = get_settings()
    awards = pd.read_csv(AWARDS_CSV)
    pairs = awards[["title", "award_year"]].drop_duplicates().reset_index(drop=True)
    client = None if offline else BGGClient(s.api_token, min_interval_s=s.min_request_interval_s)
    overrides = pd.read_csv(OVERRIDES_CSV, comment="#") if OVERRIDES_CSV.exists() else None
    links = match_titles(pairs, CachedBGG(client, _raw_dir()), overrides)
    links.to_csv(LINKS_CSV, index=False, encoding="utf-8")
    logger.info("Rapprochement :\n%s", links["confidence"].value_counts().to_string())


def step_enrich() -> None:
    links = pd.read_csv(LINKS_CSV)
    ids = links["bgg_id"].dropna().astype(int).tolist()
    games, game_links, versions = load_games(_raw_dir() / "bgg_thing_versions", ids)
    fr = french_edition_summary(versions)
    out = _out_dir()
    games.to_parquet(out / "games.parquet", index=False)
    game_links.to_parquet(out / "game_links.parquet", index=False)
    versions.to_parquet(out / "game_versions.parquet", index=False)
    fr.to_parquet(out / "game_fr_editions.parquet", index=False)
    logger.info(
        "%d jeux, %d liens, %d éditions × langue, %d jeux avec une édition française -> %s",
        len(games),
        len(game_links),
        len(versions),
        int(fr["has_fr_edition"].sum()),
        out,
    )


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="bgg_pipeline.france")
    p.add_argument("command", choices=["awards", "match", "enrich", "all"])
    p.add_argument("--refresh", action="store_true", help="awards : retélécharger les pages Wikipedia")
    p.add_argument("--offline", action="store_true", help="match : n'utiliser que le cache")
    p.add_argument("-v", "--verbose", action="store_true")
    args = p.parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        stream=sys.stdout,
    )
    if args.command in ("awards", "all"):
        step_awards(args.refresh)
    if args.command in ("match", "all"):
        step_match(args.offline)
    if args.command in ("enrich", "all"):
        step_enrich()


if __name__ == "__main__":
    main()
