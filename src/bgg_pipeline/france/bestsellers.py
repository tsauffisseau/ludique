"""Meilleures ventes Philibert, reconstituées depuis la Wayback Machine (2011-2026).

python -m bgg_pipeline.france.bestsellers fetch   # instantanés archivés -> data/raw/wayback/philibert/
python -m bgg_pipeline.france.bestsellers parse   # classements -> data/france/bestsellers.parquet
python -m bgg_pipeline.france.bestsellers match   # titres -> BGG -> seeds/bestseller_bgg_links.csv

Pourquoi Philibert, et pourquoi l'archive
-----------------------------------------
Phase 2 (docs/02_profilage_sources.md) : Amazon et Joué Club interdisent les agents d'IA
dans leur robots.txt, Cultura, la Fnac, King Jouet et Agorajeux bloquent les robots,
Esprit Jeu interdit l'extraction dans ses mentions légales. Philibert, première boutique
spécialisée en ligne en France, publie une page « Meilleures ventes ». Ses mentions
légales demandent une autorisation pour toute reproduction : on ne capture donc pas le
site en direct. On lit les copies que la Wayback Machine (Internet Archive) en a faites,
on n'en garde que le titre et le rang, et rien n'est redistribué.

Ce que la source mesure
-----------------------
Le classement du moment sur la page (les ventes récentes, pas un cumul), tous produits
confondus : jeux, extensions, cartes à collectionner, accessoires. Le nombre de produits
lus varie selon l'époque du site (10 à 48), et les instantanés sont irréguliers.
"""

from __future__ import annotations

import argparse
import html
import json
import logging
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

from ..config import PROJECT_ROOT, get_settings

logger = logging.getLogger(__name__)

SEEDS = PROJECT_ROOT / "seeds"
LINKS_CSV = SEEDS / "bestseller_bgg_links.csv"
PAGE = "philibertnet.com/fr/meilleures-ventes"
CDX = "https://web.archive.org/cdx/search/cdx"
USER_AGENT = "ludique-portfolio/0.1 (analyse de donnees, projet non commercial)"
PAUSE_S = 3.0

_PRODUCT_RE = re.compile(
    r'<a\b[^>]*href="[^"]*?/fr/(?:[a-z0-9-]+/)*(\d+)-([a-z0-9-]+)\.html[^"]*"[^>]*>(.*?)</a>', re.S | re.I
)

# Produits qui ne sont pas des jeux de société : on les garde, étiquetés, pour mesurer leur poids.
_NOT_A_GAME = re.compile(
    r"\b(boosters?|display|deck protector|sleeves?|prot[eè]ge[- ]cartes|pathfinder|heroclix|tapis|"
    r"insert|organiseur|d[ée]s? (?:de|en)|puzzle|jcc|tcg|starter|bundle|coffret dresseur|"
    r"x-wing|warhammer|figurines? peintes?|calend'art|sac en|peinture|sachets?|gabarit|planeswalker|"
    r"magic the gathering|dice masters|bo[iî]te de \d+)\b",
    re.I,
)
_EXPANSION = re.compile(r"\b(extension|ext\.|add-?on|mini[- ]extension|promo)\b", re.I)


# --------------------------------------------------------------------------- Wayback


def list_snapshots(raw_dir: Path, refresh: bool = False) -> pd.DataFrame:
    """Un instantané par mois, de la page de base seulement, réponses 200 seulement.

    Le joker de l'archive renvoie aussi les pages 2, 3… et les pages filtrées par catégorie
    (« ?id_category=… » : un mois de 2022 ne montrait que des jeux de rôle). On ne garde
    que l'URL sans paramètre, ou avec le seul paramètre de la version mobile.
    """
    path = raw_dir / "cdx_all.json"
    if refresh or not path.exists():
        resp = requests.get(
            CDX,
            params={
                "url": PAGE + "*",
                "output": "json",
                "fl": "timestamp,statuscode,original",
                "filter": "statuscode:200",
            },
            headers={"User-Agent": USER_AGENT},
            timeout=180,
        )
        resp.raise_for_status()
        path.write_text(resp.text, encoding="utf-8")
    rows = json.loads(path.read_text(encoding="utf-8"))[1:]
    df = pd.DataFrame(rows, columns=["timestamp", "status", "url"])
    query = df["url"].str.partition("?")[2]
    df = df[query.isin(["", "switch_display=mobile"])].copy()
    df["mobile"] = df["url"].str.contains("switch_display=mobile")
    df["month"] = df["timestamp"].str[:6]
    # La version ordinaire d'abord, la version mobile seulement si c'est la seule du mois
    return df.sort_values(["month", "mobile", "timestamp"]).drop_duplicates("month").reset_index(drop=True)


def fetch_snapshots(snaps: pd.DataFrame, raw_dir: Path) -> None:
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    for r in snaps.itertuples():
        path = raw_dir / f"{r.timestamp}.html"
        if path.exists():
            continue
        url = f"https://web.archive.org/web/{r.timestamp}id_/{r.url}"  # id_ : la page d'origine, sans bandeau
        try:
            resp = session.get(url, timeout=90)  # requests décompresse gzip lui-même
            resp.raise_for_status()
            path.write_text(resp.text, encoding="utf-8")
        except requests.RequestException as exc:
            logger.warning("Instantané %s illisible : %s", r.timestamp, exc)
        time.sleep(PAUSE_S)
    logger.info("%d instantanés en cache", len(list(raw_dir.glob("*.html"))))


# --------------------------------------------------------------------------- classement


_GENERIC_LABEL = re.compile(
    r"^\W*((\+|plus) ?d'?infos?|en savoir plus|voir( le produit)?|d[ée]tails?|ajouter.*|acheter)\W*$", re.I
)
_LABEL_PREFIX = re.compile(r"^\W*((\+|plus) ?d'?infos? sur|more about|en savoir plus sur)\s*:?\s*", re.I)
MAX_TITLE_LEN = 90  # au-delà, c'est une phrase de description, pas un titre


_RELEASE_DATE = re.compile(r"^\d{2}-\d{2}-\d{4}\s*:\s*")  # « 20-12-2011 : X » : date de sortie annoncée
_ARTICLE_SUFFIX = re.compile(r"\s*\((les|le|la|l')\)\s*$", re.I)  # « Aventuriers du Rail (Les) »
# « Fief - Occasion », « Splendor VF », « Ninja All Stars (Anglais) », « Schotten Totten VF (Iello) »
_SUFFIX = re.compile(
    r"\s*(?:[-–]\s*)?"
    r"(?:\([^()]*\)|\b(?:occasion|VF|VO|FR|version fran[cç]aise|[ée]dition fran[cç]aise)\b)\s*$",
    re.I,
)


def clean_title(raw: str) -> str:
    t = re.sub(r"^[•·\-\s]+", "", raw.strip())
    t = re.sub(r"^(more about|en savoir plus sur)\s+", "", t, flags=re.I)
    t = _RELEASE_DATE.sub("", t)
    t = re.sub(r"\s*\.\.\.$|…$", "", t)
    if a := _ARTICLE_SUFFIX.search(t):
        art = a.group(1).capitalize()
        t = f"{art}{'' if art.endswith(chr(39)) else ' '}{t[: a.start()]}"
    while (shorter := _SUFFIX.sub("", t).strip(" -–")) != t and shorter:
        t = shorter
    return re.sub(r"\s+", " ", t).strip(" -–")


def product_kind(title: str) -> str:
    if _NOT_A_GAME.search(title):
        return "hors_jeu"
    if _EXPANSION.search(title):
        return "extension"
    return "jeu"


def parse_snapshot(text: str, max_items: int = 48) -> list[dict]:
    """Rang = ordre de première apparition du produit dans la page.

    Un produit a plusieurs liens (image, titre, « + d'infos sur : X », description) : on
    garde le premier libellé qui ressemble à un titre (ni générique, ni phrase), sinon
    l'attribut title, sinon le nom tiré de l'URL.
    """
    seen: dict[str, dict] = {}
    for m in _PRODUCT_RE.finditer(text):
        pid, slug, inner = m.group(1), m.group(2), m.group(3)
        label = html.unescape(re.sub(r"<[^>]+>", "", inner)).strip()
        attr = re.search(r'title="([^"]+)"', m.group(0))
        candidates = [label, html.unescape(attr.group(1)) if attr else ""]
        candidates = [_LABEL_PREFIX.sub("", x).strip() for x in candidates]
        candidates = [x for x in candidates if x and not _GENERIC_LABEL.match(x) and len(x) <= MAX_TITLE_LEN]
        if pid not in seen:
            if len(seen) >= max_items:
                break
            seen[pid] = {"product_id": int(pid), "slug": slug, "title_raw": ""}
        if not seen[pid]["title_raw"] and candidates:
            seen[pid]["title_raw"] = candidates[0]
    rows = []
    for item in seen.values():
        if not item["title_raw"]:
            item["title_raw"] = item["slug"].replace("-", " ").capitalize()
    for rank, item in enumerate(seen.values(), start=1):
        title = clean_title(item["title_raw"])
        rows.append({**item, "rank": rank, "title": title, "kind": product_kind(title)})
    return rows


_PRICE_RE = re.compile(r"(\d{1,4}),(\d{2})\s?(?:&euro;|€)")


def parse_prices(text: str, max_items: int = 48) -> list[dict]:
    """Les prix affichés dans le bloc de chaque produit, sans choisir entre eux.

    Le bloc d'un produit va de son premier lien au premier lien du produit suivant. Il peut
    contenir un prix barré et un prix remisé : on garde le plus bas et le plus haut, et dbt
    décide lequel compte. Les « 0,00 € » (panier, livraison) ne sont pas des prix.
    """
    firsts: dict[int, int] = {}
    for m in _PRODUCT_RE.finditer(text):
        firsts.setdefault(int(m.group(1)), m.start())
    items = sorted(firsts.items(), key=lambda x: x[1])[:max_items]
    rows = []
    for i, (pid, start) in enumerate(items):
        end = items[i + 1][1] if i + 1 < len(items) else start + 6000
        prices = [int(a) + int(b) / 100 for a, b in _PRICE_RE.findall(text[start:end])]
        prices = [p for p in prices if p > 0]
        if prices:
            rows.append({"product_id": pid, "prix_min": min(prices), "prix_max": max(prices),
                         "nb_prix": len(prices)})
    return rows


def prices_all(raw_dir: Path, snapshots: list[pd.Timestamp]) -> pd.DataFrame:
    """Les prix de chaque capture retenue, une ligne par produit."""
    frames = []
    for snap in sorted(set(snapshots)):
        path = raw_dir / f"{snap:%Y%m%d%H%M%S}.html"
        if path.exists():
            rows = parse_prices(path.read_text(encoding="utf-8", errors="replace"))
            if rows:
                frames.append(pd.DataFrame(rows).assign(snapshot=snap))
    cols = ["snapshot", "product_id", "prix_min", "prix_max", "nb_prix"]
    return pd.concat(frames, ignore_index=True)[cols] if frames else pd.DataFrame(columns=cols)


def parse_all(raw_dir: Path, timestamps: list[str]) -> pd.DataFrame:
    """Seuls les instantanés retenus par ``list_snapshots`` (le cache peut en contenir d'autres)."""
    frames = []
    for ts in sorted(timestamps):
        path = raw_dir / f"{ts}.html"
        if not path.exists():
            continue
        rows = parse_snapshot(path.read_text(encoding="utf-8", errors="replace"))
        if rows:
            df = pd.DataFrame(rows)
            df.insert(0, "snapshot", pd.to_datetime(path.stem, format="%Y%m%d%H%M%S"))
            frames.append(df)
    out = pd.concat(frames, ignore_index=True)
    out["year"] = out["snapshot"].dt.year
    return out


# --------------------------------------------------------------------------- rapprochement


def match(best: pd.DataFrame, raw_root: Path, online: bool) -> pd.DataFrame:
    from ..extract import BGGClient
    from .matching import CachedBGG, match_titles

    s = get_settings()
    games = best[best["kind"] == "jeu"]
    # Un titre est rapproché une fois, avec l'année de sa première apparition dans le classement
    pairs = (
        games.groupby("title")["year"]
        .min()
        .rename("award_year")
        .reset_index()
        .sort_values(["award_year", "title"])
        .reset_index(drop=True)
    )
    client = BGGClient(s.api_token, min_interval_s=s.min_request_interval_s) if online else None
    links = match_titles(pairs, CachedBGG(client, raw_root))
    return links.rename(columns={"award_year": "first_year"})


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="bgg_pipeline.france.bestsellers")
    p.add_argument("command", choices=["fetch", "parse", "match", "all"])
    p.add_argument("--refresh", action="store_true")
    p.add_argument("--offline", action="store_true")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", stream=sys.stdout)
    s = get_settings()
    raw = s.data_dir / "raw" / "wayback" / "philibert"
    raw.mkdir(parents=True, exist_ok=True)
    out = s.data_dir / "france"
    out.mkdir(parents=True, exist_ok=True)
    if args.command in ("fetch", "all"):
        snaps = list_snapshots(raw, args.refresh)
        logger.info(
            "%d mois avec un instantané (%s à %s)", len(snaps), snaps["month"].min(), snaps["month"].max()
        )
        fetch_snapshots(snaps, raw)
    if args.command in ("parse", "all"):
        best = parse_all(raw, list_snapshots(raw)["timestamp"].tolist())
        best.to_parquet(out / "bestsellers.parquet", index=False)
        logger.info(
            "%d lignes, %d instantanés\n%s",
            len(best),
            best["snapshot"].nunique(),
            best["kind"].value_counts().to_string(),
        )
    if args.command in ("match", "all"):
        best = pd.read_parquet(out / "bestsellers.parquet")
        links = match(best, s.data_dir / "raw", online=not args.offline)
        links.to_csv(LINKS_CSV, index=False, encoding="utf-8")
        logger.info("Rapprochement :\n%s", links["confidence"].value_counts().to_string())


if __name__ == "__main__":
    main()
