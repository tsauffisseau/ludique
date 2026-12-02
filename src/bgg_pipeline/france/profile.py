"""Profilage de la phase 2 : que rapportent les palmarès, une fois rapprochés de BGG ?

python -m bgg_pipeline.france.profile    # -> reports/france_profile.md + docs/img/fr_*.png

Le rapport généré est brut (des tableaux). L'interprétation est écrite à la main dans
docs/02_profilage_sources.md.

Populations
-----------
* **toutes** : tout jeu présent dans un palmarès (lauréat, nommé, recommandé, prix spécial)
* **famille** : le prix principal grand public, lauréats et nommés. Spiel des Jahres, et
  As d'Or Jeu de l'année (Super As d'Or avant 2003, As d'Or « historique » de 2003-2005).
  C'est la population la plus proche de « ce qu'un public non expert a vu ».

Un jeu cité plusieurs fois (nommé à Cannes, primé en Allemagne) compte une seule fois,
à l'année de sa **première** citation : l'année où un jury l'a remarqué.
"""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import PROJECT_ROOT, get_settings

logger = logging.getLogger(__name__)

SEEDS = PROJECT_ROOT / "seeds"
IMG = PROJECT_ROOT / "docs" / "img"
REPORT = PROJECT_ROOT / "reports" / "france_profile.md"

FAMILY = {
    ("as_dor", "jeu_de_l_annee"),
    ("as_dor", "as_dor_2003_2005"),
    ("spiel_des_jahres", "spiel_des_jahres"),
}
TRUSTED = {"high", "medium", "override"}
BINS = [1978, 1989, 1994, 1999, 2004, 2009, 2014, 2018, 2022, 2026]
LABELS = ["1979-89", "1990-94", "1995-99", "2000-04", "2005-09", "2010-14", "2015-18", "2019-22", "2023-26"]
MIN_WEIGHT_VOTES = 10


def load() -> dict[str, pd.DataFrame]:
    d = get_settings().data_dir / "france"
    return {
        "awards": pd.read_csv(SEEDS / "awards.csv"),
        "links": pd.read_csv(SEEDS / "award_bgg_links.csv"),
        "games": pd.read_parquet(d / "games.parquet"),
        "game_links": pd.read_parquet(d / "game_links.parquet"),
        "fr": pd.read_parquet(d / "game_fr_editions.parquet"),
    }


def entries(t: dict[str, pd.DataFrame]) -> pd.DataFrame:
    e = t["awards"].merge(
        t["links"][["title", "award_year", "bgg_id", "confidence"]], on=["title", "award_year"], how="left"
    )
    e["family"] = [(a, c) in FAMILY for a, c in zip(e["award"], e["category"], strict=True)]
    e["trusted"] = e["confidence"].isin(TRUSTED) & e["bgg_id"].notna()
    return e


def game_table(t: dict[str, pd.DataFrame], e: pd.DataFrame, family_only: bool) -> pd.DataFrame:
    """Une ligne par jeu BGG : première année de citation + attributs BGG + édition française."""
    sel = e[e["trusted"] & (e["family"] if family_only else True)]
    if family_only:
        sel = sel[sel["status"].isin(["winner", "nominee"])]
    first = sel.groupby("bgg_id").agg(
        first_award_year=("award_year", "min"),
        n_citations=("award_entry_id", "count"),
        ever_winner=("status", lambda s: (s == "winner").any()),
    )
    first.index = first.index.astype(int)
    g = t["games"].set_index("game_id")
    mech = t["game_links"].query("link_type == 'mechanic'").groupby("game_id").size().rename("n_mechanics")
    out = first.join(g, how="inner").join(mech).join(t["fr"].set_index("game_id"))
    out["n_mechanics"] = out["n_mechanics"].fillna(0).astype(int)
    out["weight"] = out["weight_complexity"].where(out["num_weights"] >= MIN_WEIGHT_VOTES)
    out["period"] = pd.cut(out["first_award_year"], BINS, labels=LABELS)
    out["fr_lag"] = out["first_fr_year"] - out["year_published"]
    return out


def _pct(x: pd.Series) -> float:
    return round(100 * x.mean(), 1) if len(x) else float("nan")


def section_volume(e: pd.DataFrame) -> pd.DataFrame:
    v = e.pivot_table(index="award", columns="status", values="award_entry_id", aggfunc="count", fill_value=0)
    v["années"] = e.groupby("award")["award_year"].agg(lambda s: f"{s.min()}-{s.max()}")
    v["titres distincts"] = e.groupby("award")["title"].nunique()
    return v


def section_matching(e: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    pairs = e.drop_duplicates(["title", "award_year"])
    by_conf = pairs.pivot_table(
        index="award", columns="confidence", values="title", aggfunc="count", fill_value=0
    )
    e2 = pairs.assign(decade=(pairs["award_year"] // 10) * 10)
    by_decade = e2.groupby("decade").agg(titres=("title", "count"), rapproches_pct=("trusted", _pct))
    return by_conf, by_decade


def section_completeness(g: pd.DataFrame) -> pd.DataFrame:
    cols = {
        "playing_time": "durée",
        "min_age": "âge minimum",
        "max_players": "joueurs max",
        "weight": f"complexité (≥{MIN_WEIGHT_VOTES} votes)",
        "average_rating": "note moyenne",
    }
    rows = {label: _pct(g[c].notna()) for c, label in cols.items()}
    rows["au moins une mécanique"] = _pct(g["n_mechanics"] > 0)
    rows["édition française connue"] = _pct(g["has_fr_edition"].fillna(False).astype(bool))
    rows["année de l'édition française"] = _pct(g["first_fr_year"].notna())
    return pd.DataFrame({"% des jeux renseignés": rows})


def section_periods(g: pd.DataFrame) -> pd.DataFrame:
    p = g.groupby("period", observed=True).agg(
        jeux=("game_name", "count"),
        duree_mediane=("playing_time", "median"),
        part_30min_ou_moins=("playing_time", lambda s: _pct(s.dropna() <= 30)),
        age_min_median=("min_age", "median"),
        joueurs_max_median=("max_players", "median"),
        complexite_mediane=("weight", "median"),
        mecaniques_median=("n_mechanics", "median"),
        edition_fr_pct=("has_fr_edition", lambda s: _pct(s.fillna(False).astype(bool))),
        votes_bgg_median=("users_rated", "median"),
        note_bgg_mediane=("average_rating", "median"),
        rang_bgg_median=("bgg_rank", "median"),
    )
    return p.round(2)


def section_mechanics(t: dict[str, pd.DataFrame], g: pd.DataFrame, top: int = 14) -> pd.DataFrame:
    m = t["game_links"].query("link_type == 'mechanic'")[["game_id", "link_name"]]
    m = m[m["game_id"].isin(g.index)].merge(g[["period"]], left_on="game_id", right_index=True)
    sizes = g.groupby("period", observed=True).size()
    share = m.groupby(["link_name", "period"], observed=True)["game_id"].nunique().unstack(fill_value=0)
    share = (100 * share.div(sizes, axis=1)).round(0)
    keep = m["link_name"].value_counts().head(top).index
    return share.loc[share.index.intersection(keep)].sort_values(share.columns[-1], ascending=False)


def section_publishers(g: pd.DataFrame, since: int = 2015, top: int = 15) -> pd.Series:
    recent = g[(g["first_award_year"] >= since) & g["fr_only_publishers"].notna()]
    pubs = recent["fr_only_publishers"].str.split(" | ", regex=False).explode()
    return pubs.value_counts().head(top)


# --------------------------------------------------------------------------- graphiques


def plot_periods(p: pd.DataFrame, path: Path) -> None:
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(13, 3.8), sharex=True)
    series = [
        ("duree_mediane", "Durée médiane (min)"),
        ("part_30min_ou_moins", "Part des jeux de 30 min ou moins (%)"),
        ("complexite_mediane", "Complexité médiane (BGG, 1-5)"),
    ]
    x = np.arange(len(p))
    for ax, (col, title) in zip(axes, series, strict=True):
        ax.plot(x, p[col], marker="o", color="#2a6f97", linewidth=2)
        ax.set_title(title, fontsize=11)
        ticks = [f"{period}\nn={n}" for period, n in zip(p.index.astype(str), p["jeux"], strict=True)]
        ax.set_xticks(x, ticks, rotation=45, ha="right", fontsize=8)
        ax.grid(axis="y", alpha=0.3)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle(
        "Jeux primés ou nommés au prix principal (Spiel des Jahres, As d'Or), par période", fontsize=12
    )
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_mechanics(share: pd.DataFrame, path: Path) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(10, 0.45 * len(share) + 1.5))
    im = ax.imshow(share.values, cmap="Blues", aspect="auto", vmin=0)
    ax.set_xticks(range(share.shape[1]), share.columns.astype(str), fontsize=8)
    ax.set_yticks(range(share.shape[0]), share.index, fontsize=8)
    for i in range(share.shape[0]):
        for j in range(share.shape[1]):
            v = share.values[i, j]
            ax.text(
                j,
                i,
                f"{v:.0f}",
                ha="center",
                va="center",
                fontsize=7,
                color="white" if v > share.values.max() * 0.6 else "#333",
            )
    ax.set_title("Part des jeux de la période qui utilisent la mécanique (%)", fontsize=11)
    fig.colorbar(im, ax=ax, shrink=0.6)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


# --------------------------------------------------------------------------- rapport


def run() -> None:
    t = load()
    e = entries(t)
    g_all = game_table(t, e, family_only=False)
    g_fam = game_table(t, e, family_only=True)

    by_conf, by_decade = section_matching(e)
    periods = section_periods(g_fam)
    mechanics = section_mechanics(t, g_fam)
    lag = g_all.groupby("period", observed=True)["fr_lag"].describe()[["count", "50%", "mean"]].round(1)
    review = (
        e[~e["confidence"].isin(["high", "override"])]
        .drop_duplicates(["title", "award_year"])
        .merge(t["links"], on=["title", "award_year", "bgg_id", "confidence"])[
            [
                "award",
                "award_year",
                "status",
                "title",
                "bgg_id",
                "bgg_name",
                "bgg_year",
                "score",
                "confidence",
            ]
        ]
        .sort_values(["confidence", "award_year"])
    )

    parts = [
        "# Profilage des palmarès (généré, ne pas éditer)\n",
        "## 1. Volume des palmarès\n",
        section_volume(e).to_markdown(),
        "\n\n## 2. Rapprochement avec BGG (couples titre × année)\n",
        by_conf.to_markdown(),
        "\n\n",
        by_decade.to_markdown(),
        f"\n\n## 3. Univers obtenu\n\n- jeux BGG distincts, toutes citations : {len(g_all)}"
        f"\n- jeux BGG distincts, prix principal (famille) : {len(g_fam)}\n\n",
        "### Complétude des attributs BGG (toutes citations)\n",
        section_completeness(g_all).to_markdown(),
        "\n\n### Délai entre la sortie et l'édition française (années, toutes citations)\n",
        lag.to_markdown(),
        "\n\n## 4. Première lecture : prix principal, par période de première citation\n",
        periods.to_markdown(),
        "\n\n## 5. Mécaniques (prix principal, % des jeux de la période)\n",
        mechanics.to_markdown(),
        "\n\n## 6. Éditeurs français les plus présents depuis 2015 (toutes citations)\n",
        section_publishers(g_all).to_markdown(),
        f"\n\n## 7. À relire ({len(review)} couples)\n",
        review.to_markdown(index=False),
    ]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("".join(parts), encoding="utf-8")
    IMG.mkdir(parents=True, exist_ok=True)
    plot_periods(periods, IMG / "fr_profil_par_periode.png")
    plot_mechanics(mechanics, IMG / "fr_mecaniques_par_periode.png")
    logger.info("Rapport -> %s", REPORT)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    run()
