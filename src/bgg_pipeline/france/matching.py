"""Rapprochement : titre d'un palmarès (« Les Aventuriers du Rail », « Zug um Zug ») -> jeu BGG.

C'est le point dur du projet : un titre français ou allemand, des homonymes (une dizaine
de jeux s'appellent « Trio »), des extensions et des rééditions.

Méthode, pour chaque couple (titre, année du prix) :

1. Recherche BGG, exacte puis approchée, sur le titre et quelques variantes
   (sans sous-titre, sans parenthèses).
2. Chaque candidat reçoit un score :
   ``0,65 × ressemblance du nom + 0,20 × cohérence de l'année + 0,15 × notoriété``.
   La notoriété (nombre de votes BGG, en log) départage les homonymes : un jeu primé
   a presque toujours beaucoup plus de votes qu'un homonyme obscur.
3. Les extensions sont écartées.
4. Une confiance est attribuée (high, medium, low). Tout ce qui n'est pas « high » est à
   relire, et les corrections humaines vont dans ``seeds/award_bgg_overrides.csv``,
   qui passe avant l'algorithme.

Toutes les réponses BGG sont gardées telles quelles dans ``data/raw/`` : relancer ne
refait aucun appel déjà fait.
"""

from __future__ import annotations

import hashlib
import logging
import math
import re
import unicodedata
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd

from ..extract import MAX_IDS_PER_REQUEST, BGGClient, chunked

logger = logging.getLogger(__name__)

W_NAME, W_YEAR, W_POP = 0.65, 0.20, 0.15
POOL_SIZE = 6  # candidats gardés par titre avant de télécharger leurs fiches


# --------------------------------------------------------------------------- cache BGG


class CachedBGG:
    """Client BGG avec cache disque : une recherche = un fichier, une fiche = un fichier."""

    def __init__(self, client: BGGClient | None, raw_dir: Path) -> None:
        self.client = client
        self.search_dir = raw_dir / "bgg_search"
        self.thing_dir = raw_dir / "bgg_thing_versions"
        self.search_dir.mkdir(parents=True, exist_ok=True)
        self.thing_dir.mkdir(parents=True, exist_ok=True)

    def search(self, query: str, exact: bool) -> list[dict]:
        key = hashlib.sha1(f"{query}|{int(exact)}".encode()).hexdigest()[:16]
        path = self.search_dir / f"{key}.xml"
        if path.exists():
            text = path.read_text(encoding="utf-8")
        else:
            if self.client is None:
                return []
            params = {"query": query, "type": "boardgame"}
            if exact:
                params["exact"] = "1"
            text = self.client.get("search", params).text
            path.write_text(text, encoding="utf-8")
        out = []
        for item in ET.fromstring(text).iter("item"):
            name = item.find("name")
            year = item.find("yearpublished")
            out.append(
                {
                    "bgg_id": int(item.attrib["id"]),
                    "matched_name": name.attrib.get("value", "") if name is not None else "",
                    "name_type": name.attrib.get("type", "") if name is not None else "",
                    "bgg_year": int(year.attrib["value"]) if year is not None else None,
                }
            )
        return out

    def thing_path(self, bgg_id: int) -> Path:
        return self.thing_dir / f"{bgg_id}.xml"

    def fetch_things(self, ids: list[int]) -> None:
        """Télécharge (stats + éditions) les fiches absentes du cache, 20 par appel."""
        missing = sorted({i for i in ids if not self.thing_path(i).exists()})
        if not missing or self.client is None:
            return
        logger.info("Fiches BGG à télécharger : %d (%d appels)", len(missing), math.ceil(len(missing) / 20))
        for batch in chunked(missing, MAX_IDS_PER_REQUEST):
            text = self.client.get(
                "thing", {"id": ",".join(map(str, batch)), "stats": "1", "versions": "1"}
            ).text
            root = ET.fromstring(text)
            seen = set()
            for item in root.findall("item"):
                bgg_id = int(item.attrib["id"])
                seen.add(bgg_id)
                self.thing_path(bgg_id).write_text(
                    '<?xml version="1.0" encoding="utf-8"?><items>'
                    + ET.tostring(item, encoding="unicode")
                    + "</items>",
                    encoding="utf-8",
                )
            for bgg_id in set(batch) - seen:  # identifiant supprimé côté BGG
                self.thing_path(bgg_id).write_text("<items/>", encoding="utf-8")

    def thing_summary(self, bgg_id: int) -> dict | None:
        path = self.thing_path(bgg_id)
        if not path.exists():
            return None
        item = ET.fromstring(path.read_text(encoding="utf-8")).find("item")
        if item is None:
            return None
        rated = item.find("statistics/ratings/usersrated")
        primary = item.find("name[@type='primary']")
        return {
            "type": item.attrib.get("type"),
            "primary_name": primary.attrib.get("value") if primary is not None else "",
            "names": [n.attrib.get("value", "") for n in item.findall("name")],
            "users_rated": int(rated.attrib.get("value", 0)) if rated is not None else 0,
        }


# --------------------------------------------------------------------------- scores

_EDITION_RE = re.compile(
    r"(?<!\w)(edici[oó]n|edition|édition|ausgabe|deluxe|anniversary|anniversaire|jubil[aä]um|big box|"
    r"second edition|revised|junior|kids|duel)(?!\w)",
    re.I,
)
_ARTICLES = re.compile(r"^(le|la|les|l|un|une|des|the|a|an|der|die|das|ein|eine)\s+")


def norm(title: str) -> str:
    t = unicodedata.normalize("NFKD", title.replace("’", "'").replace("&", " et "))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    t = re.sub(r"[^a-z0-9]+", " ", t).strip()
    return _ARTICLES.sub("", t)


def name_similarity(a: str, b: str) -> float:
    na, nb = norm(a), norm(b)
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    ratio = SequenceMatcher(None, na, nb).ratio()
    # « Andor » / « Die Legenden von Andor » : un titre contenu dans l'autre
    if f" {na} " in f" {nb} " or f" {nb} " in f" {na} ":
        ratio = max(ratio, 0.85)
    return ratio


def year_score(award_year: int, bgg_year: int | None) -> float:
    """Un prix récompense en général un jeu sorti dans les 2 ans (édition française parfois plus tard)."""
    if not bgg_year:
        return 0.3
    delta = award_year - bgg_year
    if 0 <= delta <= 2:
        return 1.0
    if 3 <= delta <= 5 or delta == -1:
        return 0.6
    if 6 <= delta <= 10:
        return 0.3
    return 0.0


def popularity_score(users_rated: int) -> float:
    return min(1.0, math.log10(users_rated + 1) / 4)  # 10 000 votes -> 1


def query_variants(title: str) -> list[str]:
    variants = [title]
    base = re.split(r"\s*[:–—]\s+|\s+-\s+", title)[0]
    variants.append(base)
    variants.append(re.sub(r"\s*\(.*?\)", "", title))
    variants.append(re.sub(r"[!?.]+$", "", title).strip())
    seen, out = set(), []
    for v in variants:
        v = v.strip()
        if v and v.lower() not in seen:
            seen.add(v.lower())
            out.append(v)
    return out


# --------------------------------------------------------------------------- rapprochement


@dataclass
class Match:
    title: str
    award_year: int
    bgg_id: int | None
    bgg_name: str
    bgg_year: int | None
    matched_name: str
    name_sim: float
    score: float
    runner_up_score: float
    n_candidates: int
    confidence: str  # high | medium | low | none | override
    method: str


def _candidates(bgg: CachedBGG, title: str) -> list[dict]:
    found: dict[int, dict] = {}
    for query in query_variants(title):
        for exact in (True, False):
            hits = bgg.search(query, exact)
            for h in hits:
                prev = found.get(h["bgg_id"])
                sim = name_similarity(title, h["matched_name"])
                if prev is None or sim > prev["name_sim"]:
                    found[h["bgg_id"]] = {**h, "name_sim": sim}
            if any(c["name_sim"] >= 0.95 for c in found.values()):
                return list(found.values())
    return list(found.values())


def match_titles(pairs: pd.DataFrame, bgg: CachedBGG, overrides: pd.DataFrame | None = None) -> pd.DataFrame:
    """``pairs`` : colonnes title, award_year (couples distincts)."""
    ov = {}
    if overrides is not None and len(overrides):
        for r in overrides.itertuples():
            year = int(r.award_year) if pd.notna(r.award_year) else None
            ov[(r.title, year)] = int(r.bgg_id)

    pools: dict[tuple[str, int], list[dict]] = {}
    for n, r in enumerate(pairs.itertuples(), start=1):
        key = (r.title, int(r.award_year))
        if key in ov or (r.title, None) in ov:
            continue
        cands = _candidates(bgg, r.title)
        for c in cands:
            c["pre"] = W_NAME * c["name_sim"] + W_YEAR * year_score(key[1], c["bgg_year"])
        pools[key] = sorted(cands, key=lambda c: c["pre"], reverse=True)[:POOL_SIZE]
        if n % 50 == 0:
            logger.info("Recherche : %d / %d titres", n, len(pairs))

    ids = [c["bgg_id"] for pool in pools.values() for c in pool] + list(ov.values())
    bgg.fetch_things([i for i in ids if i > 0])

    out: list[Match] = []
    for r in pairs.itertuples():
        key = (r.title, int(r.award_year))
        forced = ov.get(key, ov.get((r.title, None)))
        if forced is not None:
            info = bgg.thing_summary(forced) if forced > 0 else None
            out.append(
                Match(
                    r.title,
                    key[1],
                    forced if forced > 0 else None,
                    info["primary_name"] if info else "",
                    None,
                    "",
                    1.0,
                    1.0,
                    0.0,
                    0,
                    "override",
                    "override" if forced > 0 else "override: absent de BGG",
                )
            )
            continue
        scored = []
        for c in pools.get(key, []):
            info = bgg.thing_summary(c["bgg_id"])
            if info is None or info["type"] != "boardgame":  # extension ou fiche disparue
                continue
            # La fiche donne tous les noms : on garde la meilleure ressemblance.
            sim = max([c["name_sim"]] + [name_similarity(r.title, n) for n in info["names"]])
            score = (
                W_NAME * sim
                + W_YEAR * year_score(key[1], c["bgg_year"])
                + W_POP * popularity_score(info["users_rated"])
            )
            scored.append((score, sim, c, info))
        scored.sort(key=lambda x: x[0], reverse=True)
        if not scored:
            out.append(Match(r.title, key[1], None, "", None, "", 0.0, 0.0, 0.0, 0, "none", "aucun candidat"))
            continue
        best, second = scored[0], (scored[1][0] if len(scored) > 1 else 0.0)
        score, sim, c, info = best
        y = year_score(key[1], c["bgg_year"])
        # « Time's Up! Edición Azul » pour « Time's Up ! » : une réédition a pris la place
        # de l'original. On ne l'accepte pas sans relecture.
        reedition = bool(_EDITION_RE.search(info["primary_name"])) and not _EDITION_RE.search(r.title)
        if sim >= 0.95 and y >= 0.6 and score - second >= 0.08 and not reedition:
            conf = "high"
        elif sim >= 0.85 and score >= 0.75:
            conf = "medium"
        else:
            conf = "low"
        out.append(
            Match(
                r.title,
                key[1],
                c["bgg_id"],
                info["primary_name"],
                c["bgg_year"],
                c["matched_name"],
                round(sim, 3),
                round(score, 3),
                round(second, 3),
                len(scored),
                conf,
                "search",
            )
        )
    return pd.DataFrame([m.__dict__ for m in out])
