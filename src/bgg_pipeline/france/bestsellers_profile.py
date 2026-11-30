"""Profilage des meilleures ventes Philibert (2011-2026).

python -m bgg_pipeline.france.bestsellers_profile   # rapport + graphique (docs/img/fr_ventes_*.png)

Grain de base : un produit × un instantané (mois). Un jeu présent dans 10 instantanés compte
10 fois dans les parts « des lignes » : c'est voulu, il a été vendu longtemps. Les indicateurs
« par jeu » le comptent une fois.
"""

from __future__ import annotations

import logging
import re

import numpy as np
import pandas as pd

from ..config import PROJECT_ROOT, get_settings
from .editions import load_games
from .matching import norm

logger = logging.getLogger(__name__)

SEEDS = PROJECT_ROOT / "seeds"
IMG = PROJECT_ROOT / "docs" / "img"
REPORT = PROJECT_ROOT / "reports" / "france_bestsellers.md"
TRUSTED = {"high", "override"}
EXACT_NAME = 0.999
PERIODS = [2010, 2014, 2018, 2022, 2026]
PERIOD_LABELS = ["2011-14", "2015-18", "2019-22", "2023-26"]


def load() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    d = get_settings().data_dir
    best = pd.read_parquet(d / "france" / "bestsellers.parquet")
    links = pd.read_csv(SEEDS / "bestseller_bgg_links.csv")
    ok = trusted_links(links)
    best = best.merge(ok[["title", "bgg_id"]], on="title", how="left")
    best["kind"] = flag_expansions(best)
    ids = ok["bgg_id"].astype(int).unique().tolist()
    games, game_links, _ = load_games(d / "raw" / "bgg_thing_versions", ids)
    return best, games, game_links


def trusted_links(links: pd.DataFrame) -> pd.DataFrame:
    """Les rapprochements titre Philibert → BGG qu'on garde.

    high et override, plus les medium dont le titre est identique au nom BGG (Skyjo, Mysterium,
    Pandemic…), sauf ceux que la relecture écarte (seeds/bestseller_bgg_rejects.csv). Les autres
    medium restent écartés : ce sont souvent des extensions prises pour leur jeu de base.
    """
    rejects = pd.read_csv(SEEDS / "bestseller_bgg_rejects.csv", comment="#")
    key = links["title"] + "|" + links["bgg_id"].astype("Int64").astype("string")
    rejected = key.isin(rejects["title"] + "|" + rejects["bgg_id"].astype(str))
    exact = (links["confidence"] == "medium") & (links["name_sim"] >= EXACT_NAME)
    ok = (links["confidence"].isin(TRUSTED) | exact) & ~rejected & links["bgg_id"].notna()
    return links[ok]


_SEP = re.compile(r"\s+[-–:]\s+")


def flag_expansions(best: pd.DataFrame) -> pd.Series:
    """Philibert nomme ses extensions « Jeu de base - Sous-titre ».

    Une ligne « jeu » sans rapprochement sûr dont le préfixe est lui-même un titre du
    classement devient « extension ». Les lignes rapprochées avec confiance restent des jeux :
    « Dune : Imperium - Insurrection » est un jeu autonome.
    """
    titles = {norm(t) for t in best.loc[best["kind"] == "jeu", "title"]}

    def prefix_known(title: str) -> bool:
        parts = _SEP.split(title)
        return any(norm(" - ".join(parts[:i])) in titles for i in range(1, len(parts)))

    candidate = (best["kind"] == "jeu") & best["bgg_id"].isna()
    known = best.loc[candidate, "title"].map(prefix_known)
    kind = best["kind"].copy()
    kind[known[known].index] = "extension"
    return kind


def run() -> None:
    best, games, game_links = load()
    best["period"] = pd.cut(best["year"], PERIODS, labels=PERIOD_LABELS)
    coop = set(game_links.query(COOP_QUERY)["game_id"])

    # 1. Composition du classement
    comp = pd.crosstab(best["period"], best["kind"], normalize="index").mul(100).round(0)
    comp["lignes"] = best.groupby("period", observed=True).size()

    # 2. Rapprochement des lignes « jeu »
    jeux = best[best["kind"] == "jeu"]
    rappro = jeux.groupby("period", observed=True)["bgg_id"].apply(lambda s: round(100 * s.notna().mean()))

    # 3. Profil des jeux vendus (lignes rapprochées)
    g = games.set_index("game_id")
    m = jeux.dropna(subset=["bgg_id"]).copy()
    m["bgg_id"] = m["bgg_id"].astype(int)
    m = m[m["bgg_id"].isin(g.index)]
    m = m.join(
        g[["game_name", "year_published", "playing_time", "weight_complexity", "num_weights"]], on="bgg_id"
    )
    m["age_du_jeu"] = m["year"] - m["year_published"]
    m["coop"] = m["bgg_id"].isin(coop)
    m["weight"] = m["weight_complexity"].where(m["num_weights"] >= 10)
    prof = (
        m.groupby("period", observed=True)
        .agg(
            lignes=("bgg_id", "count"),
            jeux_distincts=("bgg_id", "nunique"),
            duree_mediane=("playing_time", "median"),
            part_30min_ou_moins=("playing_time", lambda s: round(100 * (s.dropna() <= 30).mean())),
            complexite_mediane=("weight", "median"),
            cooperatifs_pct=("coop", lambda s: round(100 * s.mean())),
            age_median_du_jeu=("age_du_jeu", "median"),
            nouveautes_pct=("age_du_jeu", lambda s: round(100 * (s.dropna() <= 1).mean())),
        )
        .round(2)
    )

    # 4. Jeux les plus durables (nombre de mois présents)
    durable = (
        m.groupby(["bgg_id", "game_name"])
        .agg(
            mois_presents=("snapshot", "nunique"),
            premier=("year", "min"),
            dernier=("year", "max"),
            meilleur_rang=("rank", "min"),
        )
        .sort_values("mois_presents", ascending=False)
        .head(25)
        .reset_index()
    )

    # 5. Recoupement avec les palmarès
    aw_links = pd.read_csv(SEEDS / "award_bgg_links.csv")
    aw_ok = aw_links[aw_links["confidence"].isin({"high", "medium", "override"}) & (aw_links["bgg_id"] > 0)]
    # Par identifiant, ou par nom : le palmarès et la boutique pointent parfois vers deux éditions
    # BGG distinctes du même jeu (Love Letter 2012 primé, réédition 2019 vendue).
    aw_names = {norm(x) for x in aw_ok["bgg_name"].dropna()}
    awarded = set(aw_ok["bgg_id"].astype(int)) | set(m.loc[m["game_name"].map(norm).isin(aw_names), "bgg_id"])
    per_game = m.drop_duplicates("bgg_id").assign(prime=lambda x: x["bgg_id"].isin(awarded))
    recoup = per_game.groupby("period", observed=True)["prime"].agg(["count", "mean"])
    recoup["mean"] = (100 * recoup["mean"]).round(0)
    recoup.columns = ["jeux_vendus", "dont_primes_ou_nommes_pct"]
    never = (
        m[~m["bgg_id"].isin(awarded)]
        .groupby("game_name")["snapshot"]
        .nunique()
        .sort_values(ascending=False)
        .head(15)
    )

    parts = [
        "# Meilleures ventes Philibert (généré, ne pas éditer)\n\n",
        f"{best['snapshot'].nunique()} instantanés, {len(best)} lignes, de {best['year'].min()} à "
        f"{best['year'].max()}\n\n",
        "## 1. Composition du classement (% des lignes)\n",
        comp.to_markdown(),
        "\n\n## 2. Lignes « jeu » rapprochées de BGG (confiance haute, %)\n",
        rappro.to_markdown(),
        "\n\n## 3. Profil des jeux vendus\n",
        prof.to_markdown(),
        "\n\n## 4. Les plus durables\n",
        durable.to_markdown(index=False),
        "\n\n## 5. Recoupement avec les palmarès (par jeu)\n",
        recoup.to_markdown(),
        "\n\n### Jamais primés ni nommés, mais souvent dans les ventes (mois présents)\n",
        never.to_markdown(),
    ]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("".join(parts), encoding="utf-8")
    m.to_parquet(get_settings().data_dir / "france" / "bestsellers_games.parquet", index=False)
    cmp = awards_vs_sales(m, coop)
    REPORT.write_text(
        REPORT.read_text(encoding="utf-8")
        + "\n\n## 6. Primés contre vendus (un jeu compte une fois par période)\n"
        + cmp.round(2).to_markdown(),
        encoding="utf-8",
    )
    plot_profile(cmp, IMG / "fr_ventes_profil.png")
    logger.info("Rapport -> %s", REPORT)


def _period_profile(df: pd.DataFrame) -> pd.DataFrame:
    """Un jeu compte une fois par période où il apparaît."""
    return df.groupby("period", observed=True).agg(
        n=("bgg_id", "nunique"),
        court=("playing_time", lambda s: 100 * (s.dropna() <= 30).mean()),
        coop=("coop", lambda s: 100 * s.mean()),
        complexite=("weight", "median"),
    )


def awards_vs_sales(m: pd.DataFrame, coop: set[int]) -> pd.DataFrame:
    """Profil des jeux primés (prix « famille ») et des jeux vendus, sur les mêmes périodes."""
    from . import profile as awp

    t = awp.load()
    aw = awp.game_table(t, awp.entries(t), family_only=True).reset_index(names="bgg_id")
    aw = aw[aw["first_award_year"] >= 2010].copy()
    aw["period"] = pd.cut(aw["first_award_year"], [2009, *PERIODS[1:]], labels=PERIOD_LABELS)
    aw["coop"] = aw["bgg_id"].isin(coop | set(t["game_links"].query(COOP_QUERY)["game_id"]))
    sales = _period_profile(m.drop_duplicates(["period", "bgg_id"]))
    return pd.concat({"primés": _period_profile(aw), "ventes": sales}, axis=1)


COOP_QUERY = "link_type == 'mechanic' and link_name == 'Cooperative Game'"


def plot_profile(cmp: pd.DataFrame, path) -> None:
    import matplotlib.pyplot as plt

    colors = {"primés": "#257de0", "ventes": "#f47230"}  # palette catégorielle validée, créneaux 1 et 2
    names = {
        "primés": "Primés et nommés (As d'Or, Spiel des Jahres)",
        "ventes": "Meilleures ventes Philibert",
    }
    panels = [
        ("court", "Jeux de 30 min ou moins (%)"),
        ("coop", "Jeux coopératifs (%)"),
        ("complexite", "Complexité médiane (BGG, 1 à 5)"),
    ]
    x = np.arange(len(cmp))
    w = 0.38
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    for ax, (col, title) in zip(axes, panels, strict=True):
        for i, src in enumerate(colors):
            ax.bar(x + (i - 0.5) * (w + 0.02), cmp[(src, col)], w, color=colors[src], label=names[src])
        ax.set_title(title, fontsize=11, loc="left")
        ax.set_xticks(
            x,
            [
                f"{p}\n{a} / {v} jeux"
                for p, a, v in zip(cmp.index, cmp[("primés", "n")], cmp[("ventes", "n")], strict=True)
            ],
            fontsize=8,
        )
        ax.grid(axis="y", color="#e4e4e4", linewidth=0.8)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0, labelcolor="#555555")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(
        handles, labels, frameon=False, fontsize=9.5, ncol=2, loc="upper left", bbox_to_anchor=(0.005, 0.93)
    )
    fig.suptitle(
        "Ce que les jurys distinguent et ce que les joueurs achètent", fontsize=13, x=0.01, ha="left"
    )
    fig.text(
        0.01,
        0.01,
        "Sous chaque période : nombre de jeux primés / vendus. Ventes : instantanés archivés "
        "de la page « Meilleures ventes » de Philibert (Wayback Machine). Attributs : BoardGameGeek.",
        fontsize=7.5,
        color="#555555",
    )
    fig.tight_layout(rect=(0, 0.04, 1, 0.88))
    fig.savefig(path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    np.seterr(all="ignore")
    run()
