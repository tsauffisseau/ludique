"""Prototype du schéma en étoile (phase 4), en pandas.

python -m bgg_pipeline.france.star   # -> data/star/*.parquet + docs/04b_dictionnaire.md

Le dictionnaire des données est dbt/models/marts/schema.yml : il sera repris tel quel par dbt
en phase 5. Ce prototype construit les tables à partir des fichiers de la phase 2, vérifie
qu'elles ont exactement les colonnes du dictionnaire, puis exécute ses tests (unique,
not_null, relationships, accepted_values, unique_combination_of_columns). Il sert ensuite de
référence pour vérifier que les modèles dbt donnent les mêmes tables.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from ..config import PROJECT_ROOT, get_settings
from .bestsellers_profile import flag_expansions, trusted_links
from .editions import french_edition_summary, load_games
from .profile import TRUSTED as AWARD_TRUSTED

logger = logging.getLogger(__name__)

SEEDS = PROJECT_ROOT / "seeds"
SCHEMA = PROJECT_ROOT / "dbt" / "models" / "marts" / "schema.yml"
DICTIONARY = PROJECT_ROOT / "docs" / "04b_dictionnaire.md"
UNKNOWN = -1
FIRST_YEAR = 1900
MAX_EARLY_FR = 2  # années
MIN_WEIGHT_VOTES = 10
COOP, SOLO = 2023, 2819  # identifiants BGG des mécaniques

EPOQUES = [
    (1, "Les jeux de placard", None, 1994, "La Bonne Paye, Mille Bornes, Uno, Mastermind", "provisoire"),
    (2, "La vague allemande", 1995, 2004, "Catan, Carcassonne, Les Aventuriers du Rail", "provisoire"),
    (3, "Les jeux passerelles", 2005, 2014, "Dixit, Dobble, 7 Wonders, Splendor", "provisoire"),
    (4, "Les grosses boîtes", 2015, 2022,
     "Scythe, Terraforming Mars, Gloomhaven, Dune: Imperium, Ark Nova", "provisoire"),
    # Frontière 2023 et nom choisis le 2026-12-01 après le test de H10 (docs/06_analyses.md).
    (5, "Les beaux petits jeux", 2023, 2099, "Faraway, Harmonies, Trio, Flip 7, Sky Team", "validée"),
]
PERIODES = [
    (None, 1969),
    (1970, 1979),
    (1980, 1989),
    (1990, 1994),
    (1995, 1999),
    (2000, 2004),
    (2005, 2009),
    (2010, 2014),
    (2015, 2018),
    (2019, 2022),
    (2023, 2099),
]
PRIX = {
    "as_dor": ("As d'Or", "France"),
    "spiel_des_jahres": ("Spiel des Jahres", "Allemagne"),
    "kennerspiel": ("Kennerspiel des Jahres", "Allemagne"),
    "kinderspiel": ("Kinderspiel des Jahres", "Allemagne"),
}
CATEGORIES = {
    "jeu_de_l_annee": ("Jeu de l'année", "famille"),
    "enfant": ("Enfant", "enfant"),
    "expert": ("Expert", "expert"),
    "initie": ("Initié", "initié"),
    "prix_du_jury": ("Prix du jury", "non classé"),
    "as_dor_2003_2005": ("As d'Or 2003-2005", "non classé"),
    "autre": ("Autre", "non classé"),
    "non_precisee": ("Non précisée", "non classé"),
    "spiel_des_jahres": ("Jeu de l'année", "famille"),
    "kennerspiel": ("Jeu de l'année, initiés", "initié"),
    "kinderspiel": ("Jeu de l'année, enfants", "enfant"),
}
STATUTS = {"winner": "lauréat", "nominee": "nommé", "recommended": "recommandé", "special": "prix spécial"}
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def _seed(name: str) -> pd.DataFrame:
    return pd.read_csv(SEEDS / name, comment="#")


def _lookup(years: pd.Series, bounds: list[tuple[int | None, int]], ids: list[int]) -> pd.Series:
    out = pd.Series(pd.NA, index=years.index, dtype="Int64")
    for i, (lo, hi) in zip(ids, bounds, strict=True):
        hit = years.le(hi) & (years.ge(lo) if lo is not None else True)
        out[hit.fillna(False).astype(bool)] = i
    return out


# ---------------------------------------------------------------------------- entrées
@dataclass
class Inputs:
    awards: pd.DataFrame
    sales: pd.DataFrame
    trends: pd.DataFrame
    controls: pd.DataFrame
    metrics: pd.DataFrame
    games: pd.DataFrame
    links: pd.DataFrame
    versions: pd.DataFrame
    fr: pd.DataFrame
    queries: pd.DataFrame


def load_inputs() -> Inputs:
    data = get_settings().data_dir
    d = data / "france"
    awards = _seed("awards.csv").merge(
        _seed("award_bgg_links.csv")[["title", "award_year", "bgg_id", "confidence"]],
        on=["title", "award_year"],
        how="left",
    )
    sales = pd.read_parquet(d / "bestsellers.parquet")
    links = _seed("bestseller_bgg_links.csv")
    sales = sales.merge(links[["title", "bgg_id", "confidence"]], on="title", how="left")
    ok = sales["title"].isin(trusted_links(links)["title"])
    sales["bgg_id"] = sales["bgg_id"].where(ok)
    sales["kind"] = flag_expansions(sales)

    controls = pd.read_parquet(d / "trends_controls.parquet").merge(
        _seed("trends_controls_bgg.csv")[["name", "bgg_id"]], on="name", how="left"
    )
    trends = pd.read_parquet(d / "trends_monthly.parquet")
    metrics = pd.read_parquet(d / "trends_game_metrics.parquet")

    award_ids = awards.loc[awards["confidence"].isin(AWARD_TRUSTED), "bgg_id"].dropna()
    wanted = set(award_ids.astype(int)) | set(sales["bgg_id"].dropna().astype(int))
    wanted |= set(trends["game_id"]) | set(controls["bgg_id"].astype(int))
    wide = pd.read_parquet(d / "wide_games.parquet").drop(columns=["bgg_rank_list"])
    extra = sorted(wanted - set(wide["game_id"]))
    g_x, l_x, v_x = load_games(data / "raw" / "bgg_thing_versions", extra)
    logger.info("%d jeux du cercle élargi, %d jeux du cœur hors classement", len(wide), len(g_x))
    return Inputs(
        awards=awards,
        sales=sales,
        trends=trends,
        controls=controls,
        metrics=metrics,
        games=pd.concat([wide, g_x], ignore_index=True),
        links=pd.concat([pd.read_parquet(d / "wide_game_links.parquet"), l_x], ignore_index=True),
        versions=pd.concat([pd.read_parquet(d / "wide_game_versions.parquet"), v_x], ignore_index=True),
        fr=pd.concat(
            [pd.read_parquet(d / "wide_fr_editions.parquet"), french_edition_summary(v_x)], ignore_index=True
        ),
        queries=_seed("trends_queries.csv"),
    )


# ---------------------------------------------------------------------------- dimensions
def dim_epoque() -> pd.DataFrame:
    cols = ["epoque_id", "nom", "annee_debut", "annee_fin", "jeux_typiques", "statut"]
    df = pd.DataFrame(EPOQUES, columns=cols)
    df["annee_debut"] = df["annee_debut"].astype("Int64")
    return df


def _periode(years: pd.Series) -> pd.Series:
    return _lookup(years, PERIODES, list(range(len(PERIODES))))


def _epoque(years: pd.Series) -> pd.Series:
    return _lookup(years, [(e[2], e[3]) for e in EPOQUES], [e[0] for e in EPOQUES])


def dim_annee(first: int, last: int = 2026) -> pd.DataFrame:
    years = pd.Series(range(first, last + 1), dtype="Int64")
    return pd.DataFrame(
        {"annee": years.astype(int), "periode_id": _periode(years), "epoque_id": _epoque(years)}
    )


def dim_periode() -> pd.DataFrame:
    rows = []
    for i, (lo, hi) in enumerate(PERIODES):
        label = "avant 1970" if lo is None else f"{lo}-{str(min(hi, 2026))[2:]}"
        rows.append((i, label, lo, hi))
    df = pd.DataFrame(rows, columns=["periode_id", "libelle", "annee_debut", "annee_fin"])
    df["annee_debut"] = df["annee_debut"].astype("Int64")
    return df


def dim_mois() -> pd.DataFrame:
    m = pd.date_range("2004-01-01", "2026-12-01", freq="MS")
    return pd.DataFrame(
        {
            "mois_id": m.date,
            "annee": m.year,
            "mois": m.month,
            "libelle": [f"{MOIS[x.month - 1]} {x.year}" for x in m],
            "saison_fetes": m.month.isin([11, 12, 1]),
        }
    )


def _french_names(inp: Inputs) -> pd.Series:
    """Titre français : As d'Or le plus récent, puis meilleures ventes, puis requête Trends.

    Les prix allemands sont exclus : leurs palmarès donnent le titre allemand.
    """
    a = inp.awards
    aw = a[a["confidence"].isin(AWARD_TRUSTED) & a["bgg_id"].notna() & (a["award"] == "as_dor")]
    aw = aw.sort_values("award_year").groupby(aw["bgg_id"].astype(int))["title"].last()
    sa = inp.sales.dropna(subset=["bgg_id"])
    sa = sa.groupby(sa["bgg_id"].astype(int))["title"].agg(lambda s: s.value_counts().index[0])
    q = inp.queries[inp.queries["title_source"] != "bgg"].set_index("game_id")["title_used"]
    ctrl = _seed("trends_controls_bgg.csv").set_index("bgg_id")["name"]
    return aw.combine_first(sa).combine_first(q).combine_first(ctrl)


def _publishers(s: object) -> object:
    """« B | A  | A » -> « A | B » ; vide -> nul."""
    names = sorted({p.strip() for p in str(s).split(" | ") if p.strip()}) if isinstance(s, str) else []
    return " | ".join(names) if names else None


def dim_jeu(inp: Inputs) -> pd.DataFrame:
    g = inp.games.drop_duplicates("game_id").merge(inp.fr, on="game_id", how="left")
    mech = inp.links[inp.links["link_type"] == "mechanic"]
    awarded = inp.awards.loc[inp.awards["confidence"].isin(AWARD_TRUSTED), "bgg_id"].dropna().astype(int)
    sold = inp.sales["bgg_id"].dropna().astype(int)
    controls = inp.controls["bgg_id"].astype(int)

    out = pd.DataFrame({"jeu_id": g["game_id"].astype("int64"), "nom_bgg": g["game_name"]})
    out["nom_fr"] = out["jeu_id"].map(_french_names(inp))
    out["nom_affiche"] = out["nom_fr"].fillna(out["nom_bgg"])
    out["annee_sortie"] = g["year_published"].astype("Int64")
    # Une édition française datée plus de deux ans avant la sortie est une erreur de saisie BGG
    # (Zimbbos!, sorti en 2004 : édition française « en 223 ») : on l'ignore.
    fr_year = g["first_fr_year"].astype("Int64")
    out["annee_edition_fr"] = fr_year.mask((fr_year < out["annee_sortie"] - MAX_EARLY_FR).fillna(False))
    out["annee_ref"] = out["annee_edition_fr"].fillna(out["annee_sortie"])
    out["delai_traduction_ans"] = out["annee_edition_fr"] - out["annee_sortie"]
    periodes = dim_periode().set_index("periode_id")["libelle"]
    epoques = dim_epoque().set_index("epoque_id")["nom"]
    out["periode_naissance"] = _periode(out["annee_ref"]).map(periodes).astype("string")
    out["epoque_naissance"] = _epoque(out["annee_ref"]).map(epoques).astype("string")
    out["a_edition_fr"] = g["has_fr_edition"].fillna(False).astype(bool)
    out["est_prime"] = out["jeu_id"].isin(awarded)
    out["est_vendu"] = out["jeu_id"].isin(sold)
    out["dans_coeur"] = out["est_prime"] | out["est_vendu"]
    out["est_temoin"] = out["jeu_id"].isin(controls)
    out["duree_min"] = g["playing_time"].where(g["playing_time"] > 0)
    out["duree_classe"] = pd.cut(
        out["duree_min"], [0, 30, 60, np.inf], labels=["30 min ou moins", "31 à 60 min", "plus d’une heure"]
    ).astype("string")
    out["joueurs_min"] = g["min_players"].where(g["min_players"] > 0).astype("Int64")
    out["joueurs_max"] = g["max_players"].where(g["max_players"] > 0).astype("Int64")
    out["age_min"] = g["min_age"].where(g["min_age"] > 0).astype("Int64")
    out["complexite"] = g["weight_complexity"].where(g["num_weights"] >= MIN_WEIGHT_VOTES).round(2)
    out["nb_votes_complexite"] = g["num_weights"].astype("Int64")
    out["nb_notes_bgg"] = g["users_rated"].astype("Int64")
    out["rang_bgg"] = g["bgg_rank"].where(g["bgg_rank"] > 0).astype("Int64")
    out["est_coop"] = out["jeu_id"].isin(mech.loc[mech["link_id"] == COOP, "game_id"])
    out["est_solo"] = out["jeu_id"].isin(mech.loc[mech["link_id"] == SOLO, "game_id"])
    out["nb_langues"] = g["n_languages"].astype("Int64")
    out["editeurs_fr"] = g["fr_publishers"].map(_publishers)
    out["url_bgg"] = "https://boardgamegeek.com/boardgame/" + out["jeu_id"].astype(str)

    unknown = {c: None for c in out.columns} | {
        "jeu_id": UNKNOWN,
        "nom_bgg": "Jeu non rapproché",
        "nom_affiche": "Jeu non rapproché",
        "url_bgg": None,
    }
    for c in ("a_edition_fr", "est_prime", "est_vendu", "dans_coeur", "est_temoin", "est_coop", "est_solo"):
        unknown[c] = False
    unk = pd.DataFrame({c: pd.array([v], dtype=out[c].dtype) for c, v in unknown.items()})
    return pd.concat([unk, out], ignore_index=True)


def dim_mecanique(inp: Inputs) -> pd.DataFrame:
    m = inp.links.loc[inp.links["link_type"] == "mechanic", ["link_id", "link_name"]].drop_duplicates(
        "link_id"
    )
    m = m.rename(columns={"link_id": "mecanique_id", "link_name": "nom_bgg"}).astype(
        {"mecanique_id": "int64"}
    )
    fr = _seed("mecaniques_fr.csv").set_index("mecanique_id")["nom_fr"]
    m["nom_affiche"] = m["mecanique_id"].map(fr).fillna(m["nom_bgg"])
    return m.sort_values("mecanique_id").reset_index(drop=True)


def pont_jeu_mecanique(inp: Inputs) -> pd.DataFrame:
    m = inp.links.loc[inp.links["link_type"] == "mechanic", ["game_id", "link_id"]].drop_duplicates()
    return m.rename(columns={"game_id": "jeu_id", "link_id": "mecanique_id"}).astype("int64")


def _fr_versions(inp: Inputs) -> pd.DataFrame:
    v = inp.versions[inp.versions["language"] == "French"].copy()
    v["editeur"] = v["publishers"].str.split(" | ", regex=False)
    v = v.explode("editeur")
    v["editeur"] = v["editeur"].str.strip()
    return v[v["editeur"].fillna("").ne("")]


def dim_editeur(inp: Inputs) -> pd.DataFrame:
    names = sorted(_fr_versions(inp)["editeur"].unique())
    return pd.DataFrame({"editeur_id": range(1, len(names) + 1), "nom": names})


def pont_jeu_editeur(inp: Inputs, editeurs: pd.DataFrame) -> pd.DataFrame:
    v = _fr_versions(inp).merge(editeurs, left_on="editeur", right_on="nom")
    v["seule"] = v["n_languages_in_version"] == 1
    out = v.groupby(["game_id", "editeur_id"], as_index=False).agg(
        premiere_annee=("version_year", "min"), edition_fr_seule=("seule", "any")
    )
    out["premiere_annee"] = out["premiere_annee"].astype("Int64")
    return out.rename(columns={"game_id": "jeu_id"}).astype({"jeu_id": "int64"})


def dim_prix(inp: Inputs) -> pd.DataFrame:
    a = inp.awards[["award", "category"]].drop_duplicates()
    return pd.DataFrame(
        {
            "prix_id": a["award"] + "__" + a["category"],
            "prix": a["award"].map(lambda x: PRIX[x][0]),
            "categorie": a["category"].map(lambda x: CATEGORIES[x][0]),
            "pays": a["award"].map(lambda x: PRIX[x][1]),
            "public": a["category"].map(lambda x: CATEGORIES[x][1]),
        }
    ).reset_index(drop=True)


# ---------------------------------------------------------------------------- faits
def _game_or_unknown(ids: pd.Series, ok: pd.Series | None = None) -> pd.Series:
    out = ids.where(ok) if ok is not None else ids
    return out.fillna(UNKNOWN).astype("int64")


def fait_sortie_fr(jeux: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par jeu du catalogue en français, datée de sa première édition française.

    Sans année d'édition française, l'année de sortie la remplace, sauf pour les jeux d'avant
    1900 (go, échecs, mancala…) : leur « parution en français » n'a pas de date, ils restent
    dans dim_jeu mais hors de la frise.
    """
    known = jeux["annee_edition_fr"].notna() | (jeux["annee_ref"] >= FIRST_YEAR)
    j = jeux[jeux["a_edition_fr"] & jeux["annee_ref"].notna() & known.fillna(False)]
    return pd.DataFrame(
        {
            "jeu_id": j["jeu_id"],
            "annee": j["annee_ref"].astype(int),
            "annee_connue_par": np.where(j["annee_edition_fr"].notna(), "édition française", "sortie"),
        }
    ).reset_index(drop=True)


def fait_prix(inp: Inputs) -> pd.DataFrame:
    a = inp.awards
    return pd.DataFrame(
        {
            "prix_entree_id": a["award_entry_id"].astype(int),
            "prix_id": a["award"] + "__" + a["category"],
            "jeu_id": _game_or_unknown(a["bgg_id"], a["confidence"].isin(AWARD_TRUSTED) & (a["bgg_id"] > 0)),
            "annee": a["award_year"].astype(int),
            "statut": a["status"].map(STATUTS),
            "titre_source": a["title"],
            "confiance_rapprochement": a["confidence"].fillna("none"),
        }
    )


def fait_ventes(inp: Inputs) -> pd.DataFrame:
    s = inp.sales[inp.sales["kind"].isin(["jeu", "extension"])].sort_values(["snapshot", "rank"])
    snap = s["snapshot"].dt.normalize()
    return pd.DataFrame(
        {
            "vente_ligne_id": np.arange(1, len(s) + 1, dtype="int64"),
            "date_capture": snap.dt.date,
            "mois_id": snap.dt.to_period("M").dt.start_time.dt.date,
            "rang": s["rank"].astype(int),
            "jeu_id": _game_or_unknown(s["bgg_id"]),
            "titre_source": s["title"],
            "type_ligne": s["kind"],
            "produit_id": s["product_id"].astype("int64"),
        }
    ).reset_index(drop=True)


def fait_recherches(inp: Inputs) -> pd.DataFrame:
    t = inp.trends.rename(columns={"game_id": "jeu_id", "raw": "valeur_brute"})
    t["serie"] = "jeu"
    c = inp.controls.rename(columns={"bgg_id": "jeu_id", "raw": "valeur_brute"})
    c["serie"] = "témoin"
    # Un jeu témoin suivi aussi comme jeu primé garde sa série « jeu » : c'est elle qui a servi aux métriques.
    c = c[~c["jeu_id"].isin(t["jeu_id"])]
    cols = ["jeu_id", "month", "dixit_index", "valeur_brute", "query", "serie"]
    out = pd.concat([t[cols], c[cols]], ignore_index=True)
    out = out.rename(columns={"month": "mois_id", "dixit_index": "indice_dixit", "query": "requete"})
    out["mois_id"] = out["mois_id"].dt.date
    return out.astype({"jeu_id": "int64", "valeur_brute": "float64"})


def fait_attention_jeu(inp: Inputs) -> pd.DataFrame:
    m = inp.metrics
    q = inp.queries.set_index("game_id")
    return pd.DataFrame(
        {
            "jeu_id": m["game_id"].astype("int64"),
            "mesurable": m["measurable"] & ~m["pic_avant_sortie"],
            "pic_avant_sortie": m["pic_avant_sortie"].astype(bool),
            "mois_pic": m["peak_month"].dt.date,
            "indice_pic": m["peak_index"],
            "demi_vie_mois": m["half_life"],
            "retention": m["retention"],
            "attention_totale": m["attention"],
            "indice_12_mois": m["last12_index"],
            "strategie_requete": m["strategy"],
            "requete": m["game_id"].map(q["query"]),
            "ambigu": m["ambiguous"].astype(bool),
        }
    )


def ref_vitrine_society() -> pd.DataFrame:
    path = SEEDS / "society_showcase.csv"
    df = pd.read_csv(path, comment="#") if path.exists() else pd.DataFrame()
    return pd.DataFrame(
        {
            "jeu_id": df.get("jeu_id", pd.Series(dtype="int64")).astype("int64"),
            "en_vitrine_depuis": pd.to_datetime(
                df.get("en_vitrine_depuis", pd.Series(dtype="object"))
            ).dt.date,
        }
    )


def param_seuil_notes() -> pd.DataFrame:
    s = [30, 100, 500]
    return pd.DataFrame({"seuil": s, "libelle": [f"{x} notes BGG ou plus" for x in s]})


def build() -> dict[str, pd.DataFrame]:
    inp = load_inputs()
    editeurs = dim_editeur(inp)
    jeux = dim_jeu(inp)
    sorties = fait_sortie_fr(jeux)
    return {
        "dim_jeu": jeux,
        "dim_epoque": dim_epoque(),
        "dim_annee": dim_annee(int(sorties["annee"].min()), max(int(sorties["annee"].max()), 2026)),
        "dim_periode": dim_periode(),
        "dim_mois": dim_mois(),
        "dim_mecanique": dim_mecanique(inp),
        "dim_editeur": editeurs,
        "dim_prix": dim_prix(inp),
        "pont_jeu_mecanique": pont_jeu_mecanique(inp),
        "pont_jeu_editeur": pont_jeu_editeur(inp, editeurs),
        "fait_sortie_fr": sorties,
        "fait_prix": fait_prix(inp),
        "fait_ventes": fait_ventes(inp),
        "fait_recherches": fait_recherches(inp),
        "fait_attention_jeu": fait_attention_jeu(inp),
        "ref_vitrine_society": ref_vitrine_society(),
        "param_seuil_notes": param_seuil_notes(),
    }


# ---------------------------------------------------------------------------- tests du dictionnaire
@dataclass
class Check:
    model: str
    test: str
    column: str
    failures: int

    @property
    def ok(self) -> bool:
        return self.failures == 0


def load_schema(path: Path = SCHEMA) -> dict[str, dict]:
    return {m["name"]: m for m in yaml.safe_load(path.read_text(encoding="utf-8"))["models"]}


def _later(col: dict) -> bool:
    """Colonne prévue pour la phase 5, absente du prototype."""
    return col.get("config", {}).get("meta", {}).get("phase") == 5


def _meta(model: dict) -> dict:
    return model.get("config", {}).get("meta", {})


def _expected_columns(model: dict) -> list[str]:
    return [c["name"] for c in model["columns"] if not _later(c)]


def run_checks(tables: dict[str, pd.DataFrame], schema: dict[str, dict]) -> list[Check]:
    checks = []
    for name, model in schema.items():
        df = tables[name]
        expected = _expected_columns(model)
        diff = sorted(set(expected) ^ set(df.columns))
        checks.append(Check(name, "colonnes du dictionnaire", ", ".join(diff) or "toutes", len(diff)))
        for t in model.get("data_tests", []):
            cols = t["dbt_utils.unique_combination_of_columns"]["arguments"]["combination_of_columns"]
            checks.append(
                Check(name, "unique (combinaison)", " + ".join(cols), int(df.duplicated(cols).sum()))
            )
        for col in model["columns"]:
            if col["name"] not in df.columns:
                continue
            s = df[col["name"]]
            for t in col.get("data_tests", []):
                if t == "unique":
                    n = int(s.dropna().duplicated().sum())
                elif t == "not_null":
                    n = int(s.isna().sum())
                elif "relationships" in t:
                    rel = t["relationships"]["arguments"]
                    target = rel["to"].split("'")[1]
                    n = int((~s.dropna().isin(tables[target][rel["field"]])).sum())
                    t = f"relationships → {target}"
                elif "accepted_values" in t:
                    n = int((~s.dropna().isin(t["accepted_values"]["arguments"]["values"])).sum())
                    t = "accepted_values"
                else:
                    raise ValueError(f"test inconnu : {t}")
                checks.append(Check(name, str(t), col["name"], n))
    return checks


# ---------------------------------------------------------------------------- dictionnaire lisible
def write_dictionary(tables: dict[str, pd.DataFrame], schema: dict[str, dict], checks: list[Check]) -> None:
    failed = [c for c in checks if not c.ok]
    parts = [
        "# Dictionnaire des données\n\n",
        "> Généré par `python -m bgg_pipeline.france.star` à partir de "
        "[dbt/models/marts/schema.yml](../dbt/models/marts/schema.yml). Ne pas éditer à la main : "
        "modifier le YAML, puis relancer. Le contexte et les choix sont dans "
        "[04_modele_donnees.md](04_modele_donnees.md).\n\n",
        f"**{len(checks)} tests exécutés sur la vraie donnée, {len(failed)} en échec.**\n\n",
        "| Table | Grain | Lignes |\n|---|---|---:|\n",
    ]
    for name, model in schema.items():
        rows = f"{len(tables[name]):,}".replace(",", " ")
        parts.append(f"| [`{name}`](#{name}) | {_meta(model)['grain']} | {rows} |\n")
    for name, model in schema.items():
        df = tables[name]
        parts.append(f"\n## {name}\n\n{model['description'].strip()}\n\n")
        parts.append(f"*Grain* : {_meta(model)['grain']}. *Sources* : {_meta(model)['sources']}.\n\n")
        parts.append("| Colonne | Type | Description | Remplie | Tests |\n|---|---|---|---:|---|\n")
        for col in model["columns"]:
            c = col["name"]
            later = _later(col)
            filled = (
                f"{100 * df[c].notna().mean():.0f} %" if c in df.columns and len(df)
                else "phase 5" if later else "–"
            )
            tests = []
            for t in col.get("data_tests", []):
                if isinstance(t, str):
                    tests.append(t)
                elif "relationships" in t:
                    tests.append("→ " + t["relationships"]["arguments"]["to"].split("'")[1])
                else:
                    tests.append(next(iter(t)))
            desc = " ".join(col["description"].split())
            parts.append(f"| `{c}` | {col['data_type']} | {desc} | {filled} | {', '.join(tests)} |\n")
    if failed:
        parts.append(
            "\n## Tests en échec\n\n| Table | Test | Colonne | Lignes en échec |\n|---|---|---|---:|\n"
        )
        parts += [f"| {c.model} | {c.test} | {c.column} | {c.failures} |\n" for c in failed]
    DICTIONARY.write_text("".join(parts), encoding="utf-8")


def run() -> list[Check]:
    tables = build()
    full = load_schema()
    # Tables ajoutées en phase 5 : dbt seul les calcule. Elles entrent au dictionnaire
    # (lues dans le gold s'il existe), pas dans les tests du prototype.
    schema = {k: v for k, v in full.items() if _meta(v).get("phase") != 5}
    missing = set(schema) ^ set(tables)
    if missing:
        raise SystemExit(f"Tables absentes du dictionnaire ou du prototype : {sorted(missing)}")
    checks = run_checks(tables, schema)
    gold = get_settings().data_dir / "lake" / "gold"
    documented = dict(tables)
    for name in set(full) - set(schema):
        f = gold / f"{name}.parquet"
        documented[name] = pd.read_parquet(f) if f.exists() else pd.DataFrame()
    out = get_settings().data_dir / "star"
    out.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df.to_parquet(out / f"{name}.parquet", index=False)
        logger.info("%-22s %9d lignes", name, len(df))
    write_dictionary(documented, full, checks)
    for c in checks:
        if not c.ok:
            logger.warning("ÉCHEC %s · %s · %s : %d lignes", c.model, c.test, c.column, c.failures)
    logger.info("%d tests, %d en échec -> %s", len(checks), sum(not c.ok for c in checks), DICTIONARY)
    return checks


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    run()
