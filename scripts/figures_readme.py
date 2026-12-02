"""Les trois figures du README (docs/img/readme_*.png), à partir du gold.

    python scripts/figures_readme.py

Seuls des agrégats sont dessinés (comptes, médianes, couleurs moyennes) : aucune donnée BGG
ni aucune couverture n'est republiée.
"""

from __future__ import annotations

import duckdb
import matplotlib.pyplot as plt

from bgg_pipeline.config import PROJECT_ROOT, get_settings

GOLD = get_settings().data_dir / "lake" / "gold"
OUT = PROJECT_ROOT / "docs" / "img"
COULEURS = {1: "#9A8F80", 2: "#C08A3E", 3: "#3A86C8", 4: "#3B3F5C", 5: "#E4572E"}
FOND, ENCRE, GRIS = "#FBF6EE", "#1F2340", "#5E6278"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 12, "axes.facecolor": FOND, "figure.facecolor": FOND,
    "axes.edgecolor": "#D9D4CB", "axes.labelcolor": GRIS, "xtick.color": GRIS, "ytick.color": GRIS,
    "axes.spines.top": False, "axes.spines.right": False,
})


def epoques():
    return duckdb.sql(f"select epoque_id, nom from '{GOLD / 'dim_epoque.parquet'}' order by 1").fetchall()


def frise() -> None:
    d = duckdb.sql(f"""
        select s.annee, a.epoque_id, count(*) as n
        from '{GOLD / 'fait_sortie_fr.parquet'}' s join '{GOLD / 'dim_annee.parquet'}' a using (annee)
        where s.annee between 1970 and 2026 group by 1, 2 order by 1
    """).df()
    fig, ax = plt.subplots(figsize=(11, 4.2))
    for e, nom in epoques():
        x = d[d.epoque_id == e]
        ax.fill_between(x.annee, x.n, color=COULEURS[e], alpha=0.85, linewidth=0, step="mid")
        # Les deux dernières époques sont étroites et hautes : nom calé à droite, l'un au-dessus.
        if e in (4, 5):
            x_txt, ha = x.annee.max(), "right"
        else:
            x_txt, ha = x.iloc[len(x) // 2].annee, "center"
        ax.text(x_txt, x.n.max() + (75 if e == 5 else 18), nom, ha=ha, fontsize=10.5, color=ENCRE)
    ax.set_xlim(1970, 2026.5)
    ax.set_ylim(0, 700)
    ax.set_ylabel("jeux publiés en français")
    ax.set_title("Jeux publiés en français chaque année, par époque", loc="left", color=ENCRE, fontsize=14)
    ax.text(1970, -0.17 * ax.get_ylim()[1], "Jeux documentés sur BoardGameGeek, à leur première édition "
            "française. Ce n'est pas la taille du marché.", fontsize=9.5, color=GRIS)
    fig.tight_layout()
    fig.savefig(OUT / "readme_epoques.png", dpi=150)


def boite() -> None:
    d = duckdb.sql(f"""
        select a.epoque_id, median(j.volume_boite_l) as litres
        from '{GOLD / 'fait_sortie_fr.parquet'}' s join '{GOLD / 'dim_jeu.parquet'}' j using (jeu_id)
        join '{GOLD / 'dim_annee.parquet'}' a on a.annee = s.annee
        where j.est_vendu and a.epoque_id >= 3 and j.volume_boite_l is not null group by 1 order by 1
    """).df()
    # Une seule source (les meilleures ventes Philibert, depuis 2011) : avant 2011 les jeux retenus
    # sont surtout des primés, et comparer primés et meilleures ventes gonflerait l'écart.
    noms = dict(epoques())
    fig, ax = plt.subplots(figsize=(9, 4))
    etiquettes = [" ".join(noms[e].split()[:-1]) + "\n" + noms[e].split()[-1] for e in d.epoque_id]
    bars = ax.bar(etiquettes, d.litres,
                  color=[COULEURS[e] for e in d.epoque_id], width=0.62)
    for b, v in zip(bars, d.litres, strict=True):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.08, f"{v:.1f} L".replace(".", ","), ha="center",
                color=ENCRE, fontsize=12, fontweight="bold")
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_title("Volume médian de la boîte des meilleures ventes Philibert", loc="left", color=ENCRE,
                 fontsize=13)
    fig.tight_layout()
    fig.savefig(OUT / "readme_boite.png", dpi=150)


def palettes() -> None:
    pal = duckdb.sql(f"select * from '{GOLD / 'ref_palette_epoque.parquet'}' order by epoque_id, rang").df()
    lum = dict(duckdb.sql(f"""
        select epoque_id, median(luminosite) from '{GOLD / 'fait_couverture.parquet'}'
        where not est_choix_perso group by 1
    """).fetchall())
    fig, ax = plt.subplots(figsize=(10, 4))
    for i, (e, nom) in enumerate(epoques()):
        y = 4 - i
        x = 0.0
        for r in pal[pal.epoque_id == e].itertuples():
            ax.barh(y, r.part, left=x, color=r.couleur, height=0.72, edgecolor=FOND, linewidth=2)
            x += r.part
        ax.text(-0.02, y, nom, ha="right", va="center", color=ENCRE, fontsize=11.5)
        ax.text(x + 0.02, y, f"luminosité {lum[e]:.0%}".replace("%", " %"), va="center", color=GRIS,
                fontsize=11)
    ax.set_xlim(-0.42, 1.26)
    ax.axis("off")
    ax.set_title("Couleurs dominantes de 25 couvertures par époque", loc="left", color=ENCRE, fontsize=13)
    fig.tight_layout()
    fig.savefig(OUT / "readme_palettes.png", dpi=150)


if __name__ == "__main__":
    frise()
    boite()
    palettes()
