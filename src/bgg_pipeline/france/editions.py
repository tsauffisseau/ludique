"""Fiches BGG des jeux de l'univers France, et leurs éditions par langue.

BGG décrit chaque jeu (``parse.parse_item``, le parseur du pipeline principal) et, avec
``versions=1``, chacune de ses éditions : langue, éditeur, année, dimensions de la boîte.
C'est la donnée la plus factuelle de BGG, et la seule qui parle de la France :

* le jeu a-t-il une édition française, et en quelle année ?
* qui l'édite en France ?
* en combien de langues existe-t-il (un indicateur de diffusion internationale) ?
"""

from __future__ import annotations

import html
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

from ..parse import parse_item


def _val(node: ET.Element, path: str) -> str | None:
    n = node.find(path)
    return n.attrib.get("value") if n is not None else None


def _num(raw: str | None) -> float | None:
    try:
        v = float(raw) if raw not in (None, "") else None
    except ValueError:
        return None
    return v if v else None  # BGG écrit 0 quand il ne sait pas


def parse_versions(item: ET.Element) -> list[dict]:
    game_id = int(item.attrib["id"])
    rows = []
    for v in item.findall("versions/item"):
        langs = [html.unescape(x.attrib.get("value", "")) for x in v.findall("link[@type='language']")]
        pub_links = v.findall("link[@type='boardgamepublisher']")
        pubs = [html.unescape(x.attrib.get("value", "")) for x in pub_links]
        name = v.find("name[@type='primary']")
        year = _num(_val(v, "yearpublished"))
        base = {
            "game_id": game_id,
            "version_id": int(v.attrib["id"]),
            "version_name": name.attrib.get("value") if name is not None else None,
            "version_year": int(year) if year else None,
            "publishers": " | ".join(pubs) or None,
            # Dimensions en pouces côté BGG, converties en centimètres
            "width_cm": round(w * 2.54, 1) if (w := _num(_val(v, "width"))) else None,
            "length_cm": round(x * 2.54, 1) if (x := _num(_val(v, "length"))) else None,
            "depth_cm": round(d * 2.54, 1) if (d := _num(_val(v, "depth"))) else None,
            "n_languages_in_version": len(langs),
        }
        for lang in langs or [None]:  # grain : une édition × une langue
            rows.append({**base, "language": lang})
    return rows


def load_games(thing_dir: Path, ids: list[int]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """-> (jeux, liens jeu-mécanique/catégorie/auteur/éditeur, éditions × langue)."""
    games, links, versions = [], [], []
    for gid in sorted(set(ids)):
        path = thing_dir / f"{gid}.xml"
        if not path.exists():
            continue
        item = ET.fromstring(path.read_text(encoding="utf-8")).find("item")
        if item is None or item.attrib.get("type") != "boardgame":
            continue
        record, item_links = parse_item(item)
        record.pop("description", None)
        games.append(record)
        links.extend(item_links)
        versions.extend(parse_versions(item))
    return pd.DataFrame(games), pd.DataFrame(links), pd.DataFrame(versions)


def french_edition_summary(versions: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par jeu : édition française, première année en français, éditeurs français."""
    if versions.empty:
        return pd.DataFrame(columns=["game_id"])
    all_langs = versions.dropna(subset=["language"]).groupby("game_id")["language"].nunique()
    fr = versions[versions["language"] == "French"]

    def distinct_publishers(s: pd.Series) -> str:
        return " | ".join(sorted({p for x in s.dropna() for p in x.split(" | ")}))

    fr_summary = fr.groupby("game_id").agg(
        n_fr_versions=("version_id", "nunique"),
        first_fr_year=("version_year", "min"),
        fr_publishers=("publishers", distinct_publishers),
    )
    # Une édition multilingue (français, allemand, néerlandais...) vise aussi la France,
    # mais son éditeur est souvent étranger (Schmidt, HABA...). L'éditeur « français » au
    # sens strict est celui d'une édition en français seulement.
    fr_only = (
        fr[fr["n_languages_in_version"] == 1]
        .groupby("game_id")
        .agg(
            n_fr_only_versions=("version_id", "nunique"),
            fr_only_publishers=("publishers", distinct_publishers),
        )
    )
    out = pd.DataFrame({"n_languages": all_langs}).join(fr_summary, how="left").join(fr_only, how="left")
    out["n_fr_only_versions"] = out["n_fr_only_versions"].fillna(0).astype(int)
    out["n_fr_versions"] = out["n_fr_versions"].fillna(0).astype(int)
    out["has_fr_edition"] = out["n_fr_versions"] > 0
    out["first_fr_year"] = out["first_fr_year"].astype("Int64")
    return out.reset_index()
