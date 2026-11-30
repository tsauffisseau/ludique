"""Profilage du cercle élargi : les jeux classés sur BGG qui ont une édition française.

python -m bgg_pipeline.france.wide_profile   # -> reports/france_wide.md + docs/img/fr_elargi_*.png

Année de référence : celle de la première édition française connue (note de cadrage), à
défaut l'année de sortie. Un jeu allemand de 1995 traduit en 2005 compte pour 2005 : c'est
l'année où le public français l'a découvert.
"""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from ..config import PROJECT_ROOT, get_settings

logger = logging.getLogger(__name__)

IMG = PROJECT_ROOT / "docs" / "img"
REPORT = PROJECT_ROOT / "reports" / "france_wide.md"
BINS = [1969, 1979, 1989, 1994, 1999, 2004, 2009, 2014, 2018, 2022, 2026]
LABELS = [
    "1970-79",
    "1980-89",
    "1990-94",
    "1995-99",
    "2000-04",
    "2005-09",
    "2010-14",
    "2015-18",
    "2019-22",
    "2023-26",
]
MIN_WEIGHT_VOTES = 10
COOP = "Cooperative Game"


def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    d = get_settings().data_dir / "france"
    games = pd.read_parquet(d / "wide_games.parquet")
    fr = pd.read_parquet(d / "wide_fr_editions.parquet")
    links = pd.read_parquet(d / "wide_game_links.parquet")
    g = games.merge(fr, on="game_id", how="left")
    g["has_fr_edition"] = g["has_fr_edition"].fillna(False).astype(bool)
    g["ref_year"] = g["first_fr_year"].astype("Float64").fillna(g["year_published"]).astype(float)
    g["fr_lag"] = g["first_fr_year"].astype("Float64") - g["year_published"]
    g["weight"] = g["weight_complexity"].where(g["num_weights"] >= MIN_WEIGHT_VOTES)
    coop = set(links.query("link_type == 'mechanic' and link_name == @COOP")["game_id"])
    g["coop"] = g["game_id"].isin(coop)
    return g, links


def _pct(s: pd.Series) -> float:
    return round(100 * s.mean(), 1) if len(s) else float("nan")


def share_by_publication(g: pd.DataFrame) -> pd.DataFrame:
    """Parmi les jeux classés sortis une année donnée, combien ont été publiés en français ?"""
    x = g[g["year_published"].between(1970, 2025)].copy()
    x["period"] = pd.cut(x["year_published"], BINS, labels=LABELS)
    return x.groupby("period", observed=True).agg(
        jeux_classes=("game_id", "count"),
        avec_edition_fr_pct=("has_fr_edition", _pct),
        delai_median_ans=("fr_lag", lambda s: s.dropna().clip(lower=0).median()),
        traduits_la_meme_annee_pct=("fr_lag", lambda s: _pct(s.dropna() <= 0)),
    )


def profile_fr(fr: pd.DataFrame) -> pd.DataFrame:
    return (
        fr.groupby("period", observed=True)
        .agg(
            jeux=("game_id", "count"),
            duree_mediane=("playing_time", "median"),
            part_30min_ou_moins=("playing_time", lambda s: _pct(s.dropna() <= 30)),
            complexite_mediane=("weight", "median"),
            cooperatifs_pct=("coop", _pct),
            age_min_median=("min_age", "median"),
            joueurs_max_median=("max_players", "median"),
            votes_bgg_median=("users_rated", "median"),
        )
        .round(2)
    )


def mechanics(fr: pd.DataFrame, links: pd.DataFrame, top: int = 16) -> pd.DataFrame:
    m = links.query("link_type == 'mechanic'")[["game_id", "link_name"]]
    m = m.merge(fr[["game_id", "period"]], on="game_id")
    sizes = fr.groupby("period", observed=True).size()
    share = m.groupby(["link_name", "period"], observed=True)["game_id"].nunique().unstack(fill_value=0)
    share = (100 * share.div(sizes, axis=1)).round(0)
    keep = m["link_name"].value_counts().head(top).index
    return share.loc[keep].sort_values(share.columns[-1], ascending=False)


def publishers(fr: pd.DataFrame, since: int = 2015, top: int = 20) -> pd.Series:
    recent = fr[(fr["ref_year"] >= since) & fr["fr_only_publishers"].notna()]
    return recent["fr_only_publishers"].str.split(" | ", regex=False).explode().value_counts().head(top)


def run() -> None:
    g, links = load()
    fr = g[g["has_fr_edition"] & g["ref_year"].between(1970, 2026)].copy()
    fr["period"] = pd.cut(fr["ref_year"], BINS, labels=LABELS)
    pub = share_by_publication(g)
    prof = profile_fr(fr)
    mech = mechanics(fr, links)
    pubs = publishers(fr)

    parts = [
        "# Cercle élargi : jeux classés sur BGG avec une édition française (généré, ne pas éditer)\n\n",
        f"{len(g)} jeux classés lus, dont {int(g['has_fr_edition'].sum())} avec une édition française "
        f"({_pct(g['has_fr_edition'])} %).\n\n",
        "## 1. Part des jeux classés publiés en français, par année de sortie\n",
        pub.round(1).to_markdown(),
        "\n\n## 2. Profil des jeux publiés en français, par année d'édition française\n",
        prof.to_markdown(),
        "\n\n## 3. Mécaniques (% des jeux de la période)\n",
        mech.to_markdown(),
        "\n\n## 4. Éditeurs des éditions purement françaises depuis 2015 (nombre de jeux)\n",
        pubs.to_markdown(),
    ]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("".join(parts), encoding="utf-8")
    plot_profile(prof, IMG / "fr_elargi_profil.png")
    plot_share(pub, IMG / "fr_elargi_part_traduite.png")
    logger.info("Rapport -> %s", REPORT)


def _style(ax) -> None:
    ax.grid(axis="y", color="#e4e4e4", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0, labelcolor="#555555")


def plot_profile(p: pd.DataFrame, path) -> None:
    import matplotlib.pyplot as plt

    panels = [
        ("part_30min_ou_moins", "Jeux de 30 min ou moins (%)"),
        ("cooperatifs_pct", "Jeux coopératifs (%)"),
        ("complexite_mediane", "Complexité médiane (BGG, 1 à 5)"),
    ]
    x = np.arange(len(p))
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    for ax, (col, title) in zip(axes, panels, strict=True):
        ax.plot(x, p[col], marker="o", markersize=6, color="#257de0", linewidth=2)
        ax.set_title(title, fontsize=11, loc="left")
        ax.set_xticks(x, [f"{i[2:]}\n{n}" for i, n in zip(p.index, p["jeux"], strict=True)], fontsize=7)
        ax.set_ylim(bottom=0)
        _style(ax)
    fig.suptitle(
        "Tout ce qui a été publié en français, par année d'édition française", fontsize=13, x=0.01, ha="left"
    )
    fig.text(
        0.01,
        0.01,
        "Sous chaque période : nombre de jeux. Jeux classés sur BoardGameGeek (au moins 30 notes) "
        "ayant au moins une édition en français.",
        fontsize=7.5,
        color="#555555",
    )
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_share(pub: pd.DataFrame, path) -> None:
    import matplotlib.pyplot as plt

    x = np.arange(len(pub))
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(x, pub["avec_edition_fr_pct"], 0.7, color="#257de0")
    ax.set_xticks(
        x, [f"{i}\n{n} jeux" for i, n in zip(pub.index, pub["jeux_classes"], strict=True)], fontsize=7.5
    )
    ax.set_title(
        "Part des jeux classés sur BGG qui existent en français, par année de sortie (%)",
        fontsize=11,
        loc="left",
    )
    _style(ax)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    run()
