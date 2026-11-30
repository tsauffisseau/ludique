"""Profilage Google Trends : que dit la recherche en France sur les jeux primés ?

python -m bgg_pipeline.france.trends_profile controls   # courbes des témoins (classiques, non primés)
python -m bgg_pipeline.france.trends_profile report     # rapport + graphiques (docs/img/fr_trends_*.png)

Indicateurs par jeu (courbe mensuelle lissée sur 3 mois, en indice Dixit)
-----------------------------------------------------------------------
* ``measurable``  : au moins 12 mois non nuls et un pic brut d'au moins 5 (sous ce seuil,
  la courbe n'est que de l'arrondi)
* ``peak_index``  : hauteur du pic (100 = moyenne mensuelle de Dixit sur 2004-2026)
* ``peak_month``  : mois du pic
* ``half_life``   : mois écoulés entre le pic et le premier mois sous la moitié du pic
  (vide si la courbe n'est pas encore redescendue : donnée censurée)
* ``retention``   : intérêt des 12 derniers mois / pic : le jeu est-il encore cherché ?
* ``attention``   : somme de l'indice sur toute la période (« mois-Dixit »)
"""

from __future__ import annotations

import argparse
import logging
import sys

import numpy as np
import pandas as pd

from ..config import PROJECT_ROOT, get_settings
from .trends import ANCHOR, CachedTrends, TrendsBlocked, choose_query

logger = logging.getLogger(__name__)

IMG = PROJECT_ROOT / "docs" / "img"
REPORT = PROJECT_ROOT / "reports" / "france_trends.md"
SEEDS = PROJECT_ROOT / "seeds"

# Témoins : les classiques de l'enfance, et des succès populaires jamais primés.
CONTROLS = [
    "La Bonne Paye",
    "Mastermind",
    "Mille Bornes",
    "Uno",
    "Monopoly",
    "Cluedo",
    "Skyjo",
    "Dobble",
    "Jungle Speed",
    "Loups-Garous de Thiercelieux",
    "Les Aventuriers du Rail",
    "Catan",
]
# En France, on cherche le nom français ; « Catane » seul est aussi une ville de Sicile.
CONTROL_QUERIES = {"Catan": "Catane jeu", "Loups-Garous de Thiercelieux": "loup garou jeu"}
GENERATIONS = [2003, 2009, 2014, 2018, 2022, 2026]
GEN_LABELS = ["2004-09", "2010-14", "2015-18", "2019-22", "2023-26"]
END = pd.Timestamp("2026-11-01")


# --------------------------------------------------------------------------- témoins


def fetch_controls(trends: CachedTrends) -> pd.DataFrame:
    rows = []
    for name in CONTROLS:
        sugg = trends.suggestions(name)
        if sugg is None:
            raise TrendsBlocked("témoins : suggestions indisponibles, relancer plus tard")
        choice = choose_query(name, sugg)
        if name in CONTROL_QUERIES:
            choice |= {
                "strategy": "override",
                "query": CONTROL_QUERIES[name],
                "query_label": CONTROL_QUERIES[name],
            }
        rows.append({"name": name, **choice})
    q = pd.DataFrame(rows)
    frames = []
    for i in range(0, len(q), 4):
        b = q.iloc[i : i + 4]
        df = trends.interest(b["query"].tolist() + [ANCHOR])
        if df is None:
            continue
        a = df[ANCHOR].mean()
        for r in b.itertuples():
            frames.append(
                pd.DataFrame(
                    {
                        "name": r.name,
                        "query": r.query,
                        "month": df.index,
                        "raw": df[r.query].values,
                        "dixit_index": (100 * df[r.query] / a).round(2).values,
                        "anchor_mean_raw": a,
                    }
                )
            )
    out = pd.concat(frames, ignore_index=True)
    q.to_csv(SEEDS / "trends_controls.csv", index=False, encoding="utf-8")
    return out


# --------------------------------------------------------------------------- indicateurs


def game_metrics(curves: pd.DataFrame, key: str = "game_id") -> pd.DataFrame:
    out = []
    for k, g in curves.sort_values("month").groupby(key):
        s = g.set_index("month")["dixit_index"].rolling(3, center=True, min_periods=1).mean()
        raw = g.set_index("month")["raw"]
        peak_month = s.idxmax()
        peak = s.max()
        after = s[s.index > peak_month]
        below = after[after < peak / 2]
        half_life = (
            (below.index[0].year - peak_month.year) * 12 + below.index[0].month - peak_month.month
            if len(below)
            else np.nan
        )
        nonzero = raw[raw > 0]
        out.append(
            {
                key: k,
                "measurable": bool((raw > 0).sum() >= 12 and raw.max() >= 5),
                "first_month": nonzero.index.min() if len(nonzero) else pd.NaT,
                "peak_month": peak_month,
                "peak_index": round(peak, 1),
                "half_life": half_life,
                "retention": round(s.iloc[-12:].mean() / peak, 2) if peak > 0 else np.nan,
                "attention": round(g["dixit_index"].sum(), 0),
                "last12_index": round(s.iloc[-12:].mean(), 1),
            }
        )
    return pd.DataFrame(out)


def aligned_curves(curves: pd.DataFrame, metrics: pd.DataFrame, before: int = 12, after: int = 48):
    """Courbes normalisées par leur pic et alignées sur le mois du pic (mois 0)."""
    rows = []
    peaks = metrics.set_index("game_id")
    for gid, g in curves.groupby("game_id"):
        if gid not in peaks.index or not peaks.loc[gid, "measurable"]:
            continue
        s = g.set_index("month")["dixit_index"].sort_index().rolling(3, center=True, min_periods=1).mean()
        p = peaks.loc[gid, "peak_month"]
        rel = (s.index.year - p.year) * 12 + s.index.month - p.month
        keep = (rel >= -before) & (rel <= after)
        rows.append(
            pd.DataFrame({"game_id": gid, "rel_month": rel[keep], "share_of_peak": (s / s.max())[keep]})
        )
    return pd.concat(rows, ignore_index=True)


# --------------------------------------------------------------------------- rapport


def run_report() -> None:
    from .profile import entries, game_table, load

    d = get_settings().data_dir / "france"
    curves = pd.read_parquet(d / "trends_monthly.parquet")
    queries = pd.read_csv(SEEDS / "trends_queries.csv")
    t = load()
    e = entries(t)
    g_all = game_table(t, e, family_only=False)
    fam_ids = set(game_table(t, e, family_only=True).index)

    m = game_metrics(curves).merge(
        queries[["game_id", "bgg_name", "title_used", "strategy", "ambiguous"]], on="game_id"
    )
    m = m.merge(
        g_all[["first_award_year", "year_published", "playing_time"]],
        left_on="game_id",
        right_index=True,
        how="left",
    )
    # Un pic plus d'un an avant la sortie du jeu mesure un homonyme (Luxor 2018 : pic en 2005)
    m["pic_avant_sortie"] = m["peak_month"].dt.year < m["year_published"] - 1
    m["measurable"] = m["measurable"] & ~m["pic_avant_sortie"]
    m["family"] = m["game_id"].isin(fam_ids)
    m["generation"] = pd.cut(m["first_award_year"], GENERATIONS, labels=GEN_LABELS)
    # La demi-vie n'est comparable que si le jeu a eu le temps de redescendre (pic il y a 2 ans ou plus)
    m["mature"] = m["peak_month"] <= END - pd.DateOffset(months=24)

    cov = m.groupby("strategy").agg(jeux=("game_id", "count"), mesurables=("measurable", "sum"))
    cov["mesurables_pct"] = (100 * cov["mesurables"] / cov["jeux"]).round(0)

    mm = m[m["measurable"]]
    gen = (
        mm.groupby("generation", observed=True)
        .agg(
            jeux_mesurables=("game_id", "count"),
            pic_median=("peak_index", "median"),
            attention_mediane=("attention", "median"),
            demi_vie_mediane_mois=("half_life", lambda s: s[mm.loc[s.index, "mature"]].median()),
            redescendus_pct=("half_life", lambda s: round(100 * s[mm.loc[s.index, "mature"]].notna().mean())),
            retention_mediane=("retention", "median"),
        )
        .round(2)
    )
    gen.insert(
        1,
        "mesurables_pct",
        (
            100
            * mm.groupby("generation", observed=True).size()
            / m.groupby("generation", observed=True).size()
        ).round(0),
    )

    cols = [
        "title_used",
        "first_award_year",
        "peak_month",
        "peak_index",
        "last12_index",
        "retention",
        "strategy",
    ]
    top_now = mm.sort_values("last12_index", ascending=False).head(20)[cols]
    top_peak = mm.sort_values("peak_index", ascending=False).head(20)[cols]

    parts = [
        "# Google Trends France (généré, ne pas éditer)\n\n",
        f"Jeux cités depuis 2004 : {len(m)} ; mesurables : {int(m['measurable'].sum())}\n\n",
        "## 1. Couverture par stratégie de requête\n",
        cov.to_markdown(),
        "\n\n## 2. Par génération (année de première citation), jeux mesurables\n",
        gen.to_markdown(),
        "\n\n## 3. Les plus cherchés sur les 12 derniers mois (indice Dixit)\n",
        top_now.to_markdown(index=False),
        "\n\n## 4. Les plus hauts pics\n",
        top_peak.to_markdown(index=False),
        "\n\n## 5. Non mesurables, échantillon\n",
        m[~m["measurable"]]
        .sort_values("first_award_year", ascending=False)
        .head(25)[["title_used", "first_award_year", "strategy", "peak_index"]]
        .to_markdown(index=False),
        "\n\n### Écartés : pic plus d'un an avant la sortie du jeu (homonyme probable)\n",
        m[m["pic_avant_sortie"] & (m["peak_index"] >= 5)][
            ["title_used", "year_published", "peak_month", "peak_index", "strategy"]
        ].to_markdown(index=False),
    ]

    ctrl_path = d / "trends_controls.parquet"
    if ctrl_path.exists():
        ctrl = pd.read_parquet(ctrl_path)
        cm = game_metrics(ctrl, key="name")
        parts += [
            "\n\n## 6. Témoins (classiques et succès non primés)\n",
            cm[["name", "peak_month", "peak_index", "last12_index", "retention", "attention"]]
            .sort_values("last12_index", ascending=False)
            .to_markdown(index=False),
        ]

    REPORT.write_text("".join(parts), encoding="utf-8")
    m.to_parquet(d / "trends_game_metrics.parquet", index=False)

    IMG.mkdir(parents=True, exist_ok=True)
    plot_lifecycle(curves, m, IMG / "fr_trends_cycle_de_vie.png")
    if ctrl_path.exists():
        plot_controls(
            pd.read_parquet(ctrl_path), curves, queries, IMG / "fr_trends_classiques_vs_modernes.png"
        )
    logger.info("Rapport -> %s", REPORT)


def plot_lifecycle(curves: pd.DataFrame, m: pd.DataFrame, path) -> None:
    import matplotlib.pyplot as plt

    al = aligned_curves(curves, m).merge(m[["game_id", "generation"]], on="game_id")
    fig, ax = plt.subplots(figsize=(9, 4.5))
    colors = {
        "2004-09": "#bcbddc",
        "2010-14": "#9e9ac8",
        "2015-18": "#6a51a3",
        "2019-22": "#3f007d",
        "2023-26": "#e6550d",
    }
    for gen_label, grp in al.groupby("generation", observed=True):
        med = grp.groupby("rel_month")["share_of_peak"].agg(["median", "count"])
        med = med[med["count"] >= 5]
        n = grp["game_id"].nunique()
        ax.plot(
            med.index,
            100 * med["median"],
            label=f"{gen_label} (n={n})",
            color=colors.get(gen_label),
            linewidth=2,
        )
    ax.axvline(0, color="#999", linewidth=0.8)
    ax.set_xlabel("Mois avant / après le pic de recherche")
    ax.set_ylabel("% du pic (médiane)")
    ax.set_title("Cycle de vie de l'intérêt en France, par génération de jeux primés", fontsize=11)
    ax.legend(fontsize=8, frameon=False)
    ax.grid(alpha=0.3)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_controls(ctrl: pd.DataFrame, curves: pd.DataFrame, queries: pd.DataFrame, path) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(10, 5))
    yearly = (
        ctrl.assign(year=ctrl["month"].dt.year).groupby(["name", "year"])["dixit_index"].mean().unstack(0)
    )
    yearly = yearly[yearly.index < 2026 + 1]
    for name in ["Uno", "Monopoly", "Mille Bornes", "La Bonne Paye", "Mastermind", "Skyjo", "Dobble"]:
        if name in yearly:
            classic = name not in ("Skyjo", "Dobble")
            ax.plot(
                yearly.index,
                yearly[name],
                label=name,
                linewidth=2 if not classic else 1.3,
                linestyle="--" if classic else "-",
            )
    q = queries.set_index("game_id")
    for gid, label in [(352515, "Trio"), (420087, "Flip 7")]:
        if gid in q.index:
            c = curves[curves["game_id"] == gid]
            y = c.groupby(c["month"].dt.year)["dixit_index"].mean()
            ax.plot(y.index, y.values, label=f"{label} ({q.loc[gid, 'query']})", linewidth=2)
    ax.set_yscale("log")
    ax.set_ylabel("Indice Dixit (échelle log, 100 = Dixit moyen)")
    ax.set_title("Recherches Google en France : classiques de l'enfance contre jeux récents", fontsize=11)
    ax.legend(fontsize=8, ncol=2, frameon=False)
    ax.grid(alpha=0.3, which="both")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="bgg_pipeline.france.trends_profile")
    p.add_argument("command", choices=["controls", "report"])
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", stream=sys.stdout)
    s = get_settings()
    if args.command == "controls":
        ctrl = fetch_controls(CachedTrends(s.data_dir / "raw"))
        ctrl.to_parquet(s.data_dir / "france" / "trends_controls.parquet", index=False)
        logger.info("%d lignes témoins", len(ctrl))
    else:
        run_report()


if __name__ == "__main__":
    main()
