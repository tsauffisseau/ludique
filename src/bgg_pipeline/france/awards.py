"""Palmarès des prix de jeux de société -> une table à plat (``seeds/awards.csv``).

Sources (Wikipedia, licence CC BY-SA, lues en wikitexte brut pour être reproductibles) :

* As d'Or (Festival international des jeux de Cannes) : fr.wikipedia « As d'or Jeu de l'année »
* Spiel des Jahres, Kennerspiel des Jahres, Kinderspiel des Jahres : de.wikipedia

Grain de la table : une ligne = un jeu × un prix × une année × un statut
(lauréat, nommé, recommandé). Un même jeu peut donc avoir plusieurs lignes.
"""

from __future__ import annotations

import logging
import re
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd
import requests

from .wikitable import WikiTable, clean, parse_tables

logger = logging.getLogger(__name__)

USER_AGENT = "ludique-portfolio/0.1 (analyse de donnees, projet non commercial)"

PAGES = {
    "as_dor": ("fr", "As_d'or_Jeu_de_l'année"),
    "spiel_des_jahres": ("de", "Spiel_des_Jahres"),
    "kennerspiel": ("de", "Kennerspiel_des_Jahres"),
    "kinderspiel": ("de", "Kinderspiel_des_Jahres"),
}


@dataclass
class AwardRow:
    award: str  # as_dor | spiel_des_jahres | kennerspiel | kinderspiel | sdj_sonderpreis
    award_year: int
    year_label: str  # "2004/2005" quand une édition couvre deux années
    category_raw: str  # libellé tel qu'écrit sur la page
    category: str  # libellé normalisé (voir _as_dor_category)
    status: str  # winner | nominee | recommended (liste du jury) | special (prix spécial)
    title: str
    designers: str
    publishers: str
    players: str  # "2–4" (pages allemandes uniquement)
    min_age: int | None  # idem
    source: str


# --------------------------------------------------------------------------- téléchargement


def fetch_wikitext(lang: str, title: str, cache_dir: Path, refresh: bool = False) -> str:
    """Wikitexte brut d'une page, mis en cache (Bronze : la page telle que lue ce jour-là)."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    path = cache_dir / f"{lang}_{title.replace('/', '_')}.wiki"
    if path.exists() and not refresh:
        return path.read_text(encoding="utf-8")
    url = f"https://{lang}.wikipedia.org/w/index.php"
    resp = requests.get(
        url, params={"title": title, "action": "raw"}, headers={"User-Agent": USER_AGENT}, timeout=60
    )
    resp.raise_for_status()
    path.write_text(resp.text, encoding="utf-8")
    logger.info("Téléchargé %s (%d caractères)", resp.url, len(resp.text))
    return resp.text


def _source_url(lang: str, title: str) -> str:
    return f"https://{lang}.wikipedia.org/wiki/{title}"


# --------------------------------------------------------------------------- As d'Or


def _fold(text: str) -> str:
    """Minuscules, sans accents ni apostrophes typographiques."""
    text = unicodedata.normalize("NFKD", text.replace("’", "'"))
    return "".join(c for c in text if not unicodedata.combining(c)).lower()


def _as_dor_category(label: str, year: int) -> str:
    """Ramène les ~40 libellés historiques à quelques catégories comparables.

    * ``jeu_de_l_annee`` : le prix principal, familial (Super As d'Or avant 2003)
    * ``enfant``, ``initie`` (depuis 2022), ``expert`` : les prix par public
    * ``prix_du_jury`` : coup de cœur du jury
    * ``as_dor_2003_2005`` : l'As d'Or « historique » qui a coexisté avec le Jeu de l'année
    * ``non_precisee`` : nommés 2006-2015, catégorie absente de la page
    * ``autre`` : catégories thématiques des années 1988-2002 (stratégie, imagination...)
    """
    f = _fold(label)
    if "non precisee" in f:  # nommés 2006-2015 : la page ne donne pas la catégorie
        return "non_precisee"
    if "super as" in f:
        return "jeu_de_l_annee"
    if "jury" in f:
        return "prix_du_jury"
    if "enfant" in f or "junior" in f or "cadet" in f or "benjamin" in f:
        return "enfant"
    if "initie" in f:
        return "initie"
    if "expert" in f:
        return "expert"
    if "jeu de l'annee" in f:
        return "jeu_de_l_annee"
    if f.strip() == "as d'or" and 2003 <= year <= 2005:
        return "as_dor_2003_2005"
    return "autre"


def _col(table: WikiTable, *names: str) -> int | None:
    for i, h in enumerate(table.headers):
        if any(_fold(h).startswith(n) for n in names):
            return i
    return None


def parse_as_dor(wikitext: str, source: str) -> list[AwardRow]:
    rows: list[AwardRow] = []
    for t in parse_tables(wikitext):
        if not t.headers or "Membre du jury" in t.headers or _col(t, "jeu") is None:
            continue
        i_game, i_auth, i_pub = _col(t, "jeu"), _col(t, "auteur"), _col(t, "editeur")
        i_year, i_prize, i_cat = _col(t, "annee"), _col(t, "recompense"), _col(t, "categorie")
        nominee_table = "nomm" in _fold(t.caption)
        cap_year = re.search(r"(\d{4})(?:\s*/\s*(\d{4}))?", t.caption)

        for cells in t.rows:
            if len(cells) <= i_game:
                continue
            title = clean(cells[i_game])
            if not title or "non organis" in _fold(" ".join(cells)):  # 1991 : festival annulé
                continue
            if i_year is not None:
                label = clean(cells[i_year])
            elif cap_year:
                label = cap_year.group(0).replace(" ", "")
            else:
                logger.warning("As d'Or : année introuvable pour %r", title)
                continue
            year = int(label[:4])

            if i_prize is not None:
                cat_raw = clean(cells[i_prize])
            elif i_cat is not None:
                cat_raw = clean(cells[i_cat])
            elif nominee_table:  # 2003-2015 : la catégorie des nommés n'est pas indiquée
                cat_raw = re.sub(r"^.*?(?:à l'|au |en )", "", t.caption.replace("’", "'"))
                cat_raw = re.sub(r"\s*\d{4}(/\d{4})?$", "", cat_raw).strip() or "non précisée"
            else:
                cat_raw = re.sub(r"\s*\d{4}(/\d{4})?$", "", t.caption).strip()

            rows.append(
                AwardRow(
                    award="as_dor",
                    award_year=year,
                    year_label=label,
                    category_raw=cat_raw,
                    category=_as_dor_category(cat_raw, year),
                    status="nominee" if nominee_table else "winner",
                    title=title,
                    designers=clean(cells[i_auth]) if i_auth is not None else "",
                    publishers=clean(cells[i_pub]) if i_pub is not None else "",
                    players="",
                    min_age=None,
                    source=source,
                )
            )
    return rows


# --------------------------------------------------------------------------- Spiel des Jahres


def _age(text: str) -> int | None:
    m = re.search(r"(\d+)", text)
    return int(m.group(1)) if m else None


def _sdj_status(raw_prize: str) -> str | None:
    f = _fold(raw_prize)
    if "empfehlung" in f:
        return "recommended"
    if "sonderpreis" in f:
        return "special"
    if "gewinner" in f or "datei:" in f:
        return "winner"
    if "nominierung" in f or not clean(raw_prize):
        return "nominee"
    return None


def parse_sdj(wikitext: str, award: str, source: str) -> list[AwardRow]:
    """Tableaux « Jahr | Preis | Spiel | Autor | Verlag | Spieleranzahl | Alter »."""
    rows: list[AwardRow] = []
    for t in parse_tables(wikitext):
        heads = [_fold(h) for h in t.headers]
        if "spiel" not in heads or "jahr" not in heads:
            continue
        sonder = any("sonderpreis" in _fold(s) for s in t.sections)
        this_award = "sdj_sonderpreis" if sonder else award
        wanted = ("jahr", "preis", "spiel", "autor", "verlag")
        idx = {name: heads.index(name) for name in wanted if name in heads}
        i_players = next((i for i, h in enumerate(heads) if h.startswith("spieler")), None)
        i_age = next((i for i, h in enumerate(heads) if h.startswith("alter")), None)

        for cells in t.rows:
            if len(cells) < len(heads):
                logger.debug("%s : ligne incomplète ignorée %r", award, cells)
                continue
            year_m = re.search(r"\d{4}", clean(cells[idx["jahr"]]))
            title = clean(cells[idx["spiel"]])
            if not year_m or not title:
                continue
            raw_prize = cells[idx["preis"]] if "preis" in idx else ""
            status = "winner" if sonder else _sdj_status(raw_prize)
            if status is None:
                logger.warning("%s %s : statut inconnu %r", award, title, raw_prize)
                continue
            rows.append(
                AwardRow(
                    award=this_award,
                    award_year=int(year_m.group(0)),
                    year_label=year_m.group(0),
                    category_raw=clean(raw_prize) if sonder else this_award,
                    category=this_award,
                    status=status,
                    title=title,
                    designers=clean(cells[idx["autor"]]) if "autor" in idx else "",
                    publishers=clean(cells[idx["verlag"]]) if "verlag" in idx else "",
                    players=clean(cells[i_players]) if i_players is not None else "",
                    min_age=_age(clean(cells[i_age])) if i_age is not None else None,
                    source=source,
                )
            )
    return rows


# --------------------------------------------------------------------------- assemblage


def build_awards(cache_dir: Path, refresh: bool = False) -> pd.DataFrame:
    rows: list[AwardRow] = []
    for award, (lang, title) in PAGES.items():
        text = fetch_wikitext(lang, title, cache_dir, refresh)
        src = _source_url(lang, title)
        rows += parse_as_dor(text, src) if award == "as_dor" else parse_sdj(text, award, src)

    df = pd.DataFrame([asdict(r) for r in rows])
    df["min_age"] = df["min_age"].astype("Int64")
    # Une page peut lister un même jeu deux fois (lauréat d'un prix, nommé d'un autre).
    df = df.drop_duplicates(subset=["award", "award_year", "category", "status", "title"])
    status_order = {"winner": 0, "special": 1, "nominee": 2, "recommended": 3}
    df = df.sort_values(
        ["award", "award_year", "category", "status", "title"],
        key=lambda s: s.map(status_order) if s.name == "status" else s,
    ).reset_index(drop=True)
    df.insert(0, "award_entry_id", range(1, len(df) + 1))
    return df
