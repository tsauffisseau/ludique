"""Cercle élargi : tous les jeux classés sur BGG, et ceux qui ont une édition française.

python -m bgg_pipeline.france.wide fetch    # fiches + éditions, du plus noté au moins noté (long)
python -m bgg_pipeline.france.wide build    # -> data/france/wide_*.parquet
python -m bgg_pipeline.france.wide status   # où en est la collecte

Le cercle « cœur » part de ce que la France a choisi (palmarès, ventes, recherches). Le cercle
élargi répond à une autre question : parmi tout ce qui existe, qu'est-ce qui a été publié en
français ? Il donne des centaines de jeux par période au lieu de vingt.

D'où vient la liste des jeux
----------------------------
L'API de BGG ne permet pas de lister les jeux, ni de filtrer par langue. Le dump officiel
(boardgames_ranks.csv) demande une session connectée sur le site. On part donc de la liste
publique des jeux classés (au moins 30 notes) que publie chaque jour le dépôt GitHub
beefsack/bgg-ranking-historicals, et on n'en garde que les identifiants : tous les
attributs viennent ensuite de l'API officielle (fiche + éditions par langue).

Ce que « classé » veut dire : au moins 30 notes, extensions exclues. Un jeu français resté
confidentiel sur BGG (moins de 30 notes) n'y est pas ; c'est la limite de ce cercle, à
garder en tête pour les jeux très récents.
"""

from __future__ import annotations

import argparse
import logging
import sys
import time
from pathlib import Path

import pandas as pd
import requests

from ..config import get_settings
from ..extract import BGGApiError, BGGClient
from .editions import french_edition_summary, load_games
from .matching import CachedBGG

logger = logging.getLogger(__name__)

RANKS_URL = "https://raw.githubusercontent.com/beefsack/bgg-ranking-historicals/master/{day}.csv"
SLICE = 400  # identifiants par tranche : 20 appels, puis un point d'étape dans le journal


def _ranks_dir() -> Path:
    d = get_settings().data_dir / "raw" / "bgg_ranks"
    d.mkdir(parents=True, exist_ok=True)
    return d


def candidates(day: str | None = None) -> pd.DataFrame:
    """La liste du jour (ou la plus récente en cache), triée du plus noté au moins noté."""
    d = _ranks_dir()
    if day is None:
        cached = sorted(d.glob("*.csv"))
        if cached:
            path = cached[-1]
        else:
            day = pd.Timestamp.today().strftime("%Y-%m-%d")
    if day is not None:
        path = d / f"{day}.csv"
        if not path.exists():
            resp = requests.get(RANKS_URL.format(day=day), timeout=120)
            resp.raise_for_status()
            path.write_bytes(resp.content)
    r = pd.read_csv(path).rename(
        columns={
            "ID": "game_id",
            "Name": "name",
            "Year": "year",
            "Rank": "rank",
            "Users rated": "users_rated",
        }
    )
    # La liste publique répète parfois un jeu (71 doublons le 2026-11-29) : un jeu = une ligne.
    r = r[["game_id", "name", "year", "rank", "users_rated"]].drop_duplicates("game_id")
    r.attrs["source"] = path.name
    return r.sort_values(["users_rated", "game_id"], ascending=[False, True]).reset_index(drop=True)


def fetch(cands: pd.DataFrame, limit: int | None = None) -> None:
    s = get_settings()
    bgg = CachedBGG(BGGClient(s.api_token, min_interval_s=s.min_request_interval_s), s.data_dir / "raw")
    ids = cands["game_id"].tolist()[:limit]
    todo = [i for i in ids if not bgg.thing_path(i).exists()]
    logger.info("%d candidats, %d déjà en cache, %d à télécharger", len(ids), len(ids) - len(todo), len(todo))
    t0 = time.monotonic()
    for k in range(0, len(todo), SLICE):
        part = todo[k : k + SLICE]
        try:
            bgg.fetch_things(part)
        except (BGGApiError, requests.RequestException) as exc:
            logger.warning("Tranche %d interrompue (%s) : relancer, le cache garde l'acquis", k // SLICE, exc)
            raise SystemExit(3) from exc
        done = k + len(part)
        rate = done / max(time.monotonic() - t0, 1)
        logger.info(
            "%d / %d fiches (%.0f %%), reste ~%.0f min",
            done,
            len(todo),
            100 * done / len(todo),
            (len(todo) - done) / rate / 60,
        )


def build(cands: pd.DataFrame) -> None:
    s = get_settings()
    thing_dir = s.data_dir / "raw" / "bgg_thing_versions"
    games, links, versions = load_games(thing_dir, cands["game_id"].tolist())
    fr = french_edition_summary(versions)
    games = games.merge(
        cands[["game_id", "rank"]].rename(columns={"rank": "bgg_rank_list"}),
        on="game_id",
        how="left",
    )
    out = s.data_dir / "france"
    out.mkdir(parents=True, exist_ok=True)
    games.to_parquet(out / "wide_games.parquet", index=False)
    links.to_parquet(out / "wide_game_links.parquet", index=False)
    versions.to_parquet(out / "wide_game_versions.parquet", index=False)
    fr.to_parquet(out / "wide_fr_editions.parquet", index=False)
    n_fr = int(fr["has_fr_edition"].sum()) if "has_fr_edition" in fr else 0
    logger.info(
        "Liste %s : %d candidats, %d fiches lues, %d avec une édition française (%.0f %%)",
        cands.attrs.get("source"),
        len(cands),
        len(games),
        n_fr,
        100 * n_fr / max(len(games), 1),
    )


def status(cands: pd.DataFrame) -> None:
    thing_dir = get_settings().data_dir / "raw" / "bgg_thing_versions"
    have = cands["game_id"].map(lambda i: (thing_dir / f"{i}.xml").exists())
    floor = cands.loc[have, "users_rated"].min() if have.any() else None
    logger.info(
        "%d / %d fiches en cache ; tous les jeux de plus de %s notes sont couverts",
        int(have.sum()),
        len(cands),
        floor if have.all() else cands.loc[~have, "users_rated"].max(),
    )


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="bgg_pipeline.france.wide")
    p.add_argument("command", choices=["fetch", "build", "status", "all"])
    p.add_argument("--day", help="liste des jeux classés de ce jour (AAAA-MM-JJ) ; défaut : la plus récente")
    p.add_argument("--limit", type=int, help="seulement les N jeux les plus notés")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", stream=sys.stdout)
    cands = candidates(args.day)
    if args.command in ("fetch", "all"):
        fetch(cands, args.limit)
    if args.command in ("build", "all"):
        build(cands.head(args.limit) if args.limit else cands)
    if args.command == "status":
        status(cands)


if __name__ == "__main__":
    main()
