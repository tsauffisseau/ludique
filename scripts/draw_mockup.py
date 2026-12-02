"""Maquette fil de fer du rapport Power BI (phase 3).

python scripts/draw_mockup.py   # -> docs/img/maquette_p1.png ... maquette_p6.png

Les visuels sont des formes indicatives, sans axes chiffrés : la maquette fixe ce que chaque
page montre et à quelle question elle répond, pas les chiffres. Les numéros entourés renvoient
au tableau de chaque page dans docs/03_maquette_rapport.md.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, Rectangle

OUT = Path(__file__).resolve().parents[1] / "docs" / "img"

BG = "#f2f2f2"
CARD = "#ffffff"
INK = "#191919"
INK2 = "#666666"
GHOST = "#c9c9c9"
S1, S2, S3 = "#257de0", "#f47230", "#00b894"  # catalogue, primés, ventes (ordre fixe)
SEQ = ["#cce3fd", "#84b9f3", "#338ced", "#2370cd", "#0f4a96"]
PAGES = [
    "Les époques",
    "Le grand écart",
    "Les mécaniques",
    "L'attention du public",
    "La vitrine",
    "Fiche jeu",
]
NAV_W = 0.13
rng = np.random.default_rng(7)


def page(idx: int, title: str, question: str, slicers: list[str]):
    fig = plt.figure(figsize=(13.33, 7.5), dpi=120, facecolor=BG)
    fig.add_artist(Rectangle((0, 0), NAV_W, 1, transform=fig.transFigure, color="#1d2733", zorder=0))
    fig.text(
        0.012, 0.95, "Les époques\ndu jeu de société", color="white", fontsize=11, weight="bold", va="top"
    )
    for i, name in enumerate(PAGES):
        y = 0.80 - i * 0.055
        if i == idx:
            fig.add_artist(
                Rectangle((0, y - 0.018), NAV_W, 0.04, transform=fig.transFigure, color="#33475c", zorder=1)
            )
            fig.add_artist(
                Rectangle((0, y - 0.018), 0.004, 0.04, transform=fig.transFigure, color=S1, zorder=2)
            )
        fig.text(
            0.015, y, name, color="white" if i == idx else "#9fb0c2", fontsize=9.5, va="center", zorder=3
        )
    fig.text(0.012, 0.03, "Maquette fil de fer\nformes indicatives", color="#7f8fa0", fontsize=7.5)
    fig.text(NAV_W + 0.015, 0.955, title, fontsize=16, weight="bold", color=INK, va="center")
    fig.text(NAV_W + 0.015, 0.915, question, fontsize=9.5, color=INK2, va="center", style="italic")
    x = 0.985
    for s in reversed(slicers):
        w = 0.012 + 0.0062 * len(s)
        x -= w
        fig.add_artist(
            FancyBboxPatch(
                (x, 0.94),
                w,
                0.035,
                boxstyle="round,pad=0,rounding_size=0.008",
                transform=fig.transFigure,
                fc=CARD,
                ec="#d0d0d0",
                lw=0.8,
            )
        )
        fig.text(
            x + w / 2,
            0.9575,
            (s if s.startswith("←") else s + "  ▾"),
            fontsize=7.8,
            color=INK,
            ha="center",
            va="center",
        )
        x -= 0.008
    return fig


def card(fig, rect, title: str, badge: int | None = None, pad: float = 0.012):
    x, y, w, h = rect
    fig.add_artist(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0,rounding_size=0.006",
            transform=fig.transFigure,
            fc=CARD,
            ec="#e2e2e2",
            lw=0.8,
            zorder=-1,
        )
    )
    fig.text(x + pad, y + h - 0.025, title, fontsize=9.5, weight="bold", color=INK, va="center")
    if badge is not None:
        fig.text(
            x + w - 0.016,
            y + h - 0.025,
            str(badge),
            fontsize=8,
            color="white",
            ha="center",
            va="center",
            weight="bold",
            bbox=dict(boxstyle="circle,pad=0.25", fc=INK, ec="none"),
        )
    ax = fig.add_axes((x + pad + 0.01, y + 0.03, w - 2 * pad - 0.015, h - 0.075))
    ax.set_facecolor("none")
    _bare(ax)
    return ax


def _bare(ax, grid: bool = True) -> None:
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#bdbdbd")
    if grid:
        for g in (0.33, 0.66, 1.0):
            ax.axhline(g, color="#ececec", lw=0.8, zorder=0)
        ax.set_ylim(0, 1.08)


def _clear(ax) -> None:
    for ln in list(ax.lines):
        ln.remove()


def legend(ax, items, y: float | None = None) -> None:
    """Légende sur une ligne au-dessus du visuel : réduit l'axe pour lui faire la place."""
    fig = ax.figure
    x0, y0, w, h = ax.get_position().bounds
    ax.set_position((x0, y0, w, h - 0.03))
    x = x0
    for label, color in items:
        fig.add_artist(
            Rectangle((x, y0 + h - 0.012), 0.014, 0.006, transform=fig.transFigure, color=color, lw=0)
        )
        fig.text(x + 0.018, y0 + h - 0.009, label, fontsize=7.5, color=INK2, va="center")
        x += 0.03 + 0.0052 * len(label)


def kpi(fig, rect, title: str, value: str, delta: str, badge: int | None = None) -> None:
    ax = card(fig, rect, title, badge)
    _clear(ax)
    ax.axis("off")
    ax.text(0, 0.7, value, fontsize=17, weight="bold", color=INK, va="center", transform=ax.transAxes)
    ax.text(0, -0.25, delta, fontsize=7.5, color=INK2, va="center", transform=ax.transAxes)


def lines(ax, series, x=None, labels=True) -> None:
    for ys, color, name in series:
        xs = np.arange(len(ys)) if x is None else x
        ax.plot(xs, ys, color=color, lw=2, marker="o", markersize=3.5)
        if labels and name:
            ax.text(xs[-1] + 0.15, ys[-1], name, fontsize=7.5, color=INK2, va="center")
    ax.set_xlim(-0.3, len(series[0][0]) + 1.2)


def text_lines(ax, rows, size: float = 8.5, gap: float = 0.16) -> None:
    _clear(ax)
    ax.axis("off")
    for i, r in enumerate(rows):
        ax.text(0, 0.95 - i * gap, r, fontsize=size, color=INK, va="top", transform=ax.transAxes)


# --- Page 1 -------------------------------------------------------------------------------
def p1() -> plt.Figure:
    fig = page(
        0,
        "Les époques",
        "Peut-on découper l'histoire du jeu de société en périodes, et qu'est-ce qui les distingue ?",
        ["Source : toutes", "Seuil de notes BGG : 30", "Années 1970-2026"],
    )
    L = NAV_W + 0.015
    W = 0.985 - L
    ax = card(fig, (L, 0.53, W, 0.36), "Jeux publiés en français chaque année, et les époques", 1)
    years = np.arange(1970, 2027)
    vol = 0.04 + 0.9 / (1 + np.exp(-(years - 2012) / 4.5)) + rng.normal(0, 0.015, len(years))
    eras = [
        (1970, 1995, "Les jeux de placard"),
        (1995, 2005, "La vague allemande"),
        (2005, 2015, "Les jeux passerelles"),
        (2015, 2019, "Les grosses boîtes"),
        (2019, 2027, "Le grand écart"),
    ]
    for i, (a, b, name) in enumerate(eras):
        ax.axvspan(a, b, color="#f6f6f6" if i % 2 else "#ebebeb", zorder=0, lw=0)
        ax.text((a + b) / 2, 1.0, name, ha="center", fontsize=8, color=INK2, weight="bold")
    ax.fill_between(years, vol, color=S1, alpha=0.18, lw=0)
    ax.plot(years, vol, color=S1, lw=2)
    for yv in (1988, 1996, 2001, 2004, 2010, 2011, 2015, 2018, 2021, 2023, 2025):
        ax.plot(yv, 0.03, marker="^", color=S2, markersize=6)
    ax.set_xlim(1970, 2026.5)
    legend(ax, [("Jeux publiés en français", S1), ("Jeu primé", S2)], y=1.1)
    for i, (t, v, d) in enumerate(
        [
            ("Durée médiane", "xx min", "▼ x min face à l'époque précédente"),
            ("Jeux de 30 min ou moins", "xx %", "▲ x pts face à l'époque précédente"),
            ("Jeux coopératifs", "xx %", "▲ x pts face à l'époque précédente"),
            ("Jeux jouables en solo", "xx %", "▲ x pts face à l'époque précédente"),
        ]
    ):
        w = (W - 3 * 0.01) / 4
        kpi(fig, (L + i * (w + 0.01), 0.385, w, 0.13), t, v, d, 2 if i == 0 else None)
    panels = [
        (
            "Jeux de 30 min ou moins",
            ([0.55, 0.5, 0.45, 0.42], [0.4, 0.55, 0.7, 0.8], [0.4, 0.42, 0.45, 0.47]),
        ),
        ("Jeux coopératifs", ([0.06, 0.12, 0.22, 0.19], [0.16, 0.3, 0.35, 0.33], [0.07, 0.15, 0.2, 0.23])),
        ("Complexité médiane", ([0.45, 0.52, 0.58, 0.62], [0.42, 0.38, 0.35, 0.3], [0.62, 0.58, 0.55, 0.52])),
    ]
    w = (W - 2 * 0.01) / 3
    for i, (t, (c, p, v)) in enumerate(panels):
        ax = card(fig, (L + i * (w + 0.01), 0.03, w, 0.34), t, 3 if i == 0 else None)
        lines(ax, [(c, S1, "Catalogue"), (p, S2, "Primés"), (v, S3, "Ventes")])
        legend(ax, [("Catalogue", S1), ("Primés", S2), ("Ventes", S3)])
    return fig


# --- Page 2 -------------------------------------------------------------------------------
def p2() -> plt.Figure:
    fig = page(
        1,
        "Le grand écart",
        "Le catalogue en français s'alourdit-il pendant que les jeux qui percent s'allègent ? (H8)",
        ["Mesure : complexité", "Seuil de notes BGG : 30 · 100 · 500"],
    )
    L = NAV_W + 0.015
    ax = card(
        fig, (L, 0.3, 0.47, 0.59), "Ce que proposent les éditeurs, ce que retiennent jurys et public", 1
    )
    c = [0.4, 0.44, 0.5, 0.57, 0.63, 0.68]
    p = [0.48, 0.46, 0.42, 0.38, 0.33, 0.28]
    v = [0.7, 0.68, 0.64, 0.6, 0.57, 0.55]
    lines(ax, [(c, S1, "Catalogue"), (p, S2, "Primés"), (v, S3, "Ventes")])
    ax.annotate("", xy=(5, 0.66), xytext=(5, 0.3), arrowprops=dict(arrowstyle="<->", color=INK2, lw=1))
    ax.text(4.85, 0.48, "l'écart", fontsize=8, color=INK2, ha="right", style="italic")
    legend(ax, [("Catalogue en français", S1), ("Primés et nommés", S2), ("Ventes Philibert", S3)])
    R = L + 0.48
    RW = 0.985 - R
    ax = card(fig, (R, 0.6, RW, 0.29), "Durée des jeux, par période (100 %)", 2)
    periods = 5
    for g, off in ((0, 0), (1, periods + 1)):
        for i in range(periods):
            short = (0.6 - 0.04 * i) if g == 0 else (0.42 + 0.08 * i)
            mid = 0.25
            parts = [short, mid, 1 - short - mid]
            bottom = 0.0
            for k, part in enumerate(parts):
                ax.bar(off + i, part, 0.75, bottom=bottom, color=SEQ[1 + k], ec="white", lw=1)
                bottom += part
        ax.text(
            off + periods / 2 - 0.5,
            -0.09,
            ["Catalogue", "Cœur (primés et ventes)"][g],
            ha="center",
            fontsize=7.5,
        )
    ax.set_ylim(-0.12, 1.05)
    legend(ax, [("30 min ou moins", SEQ[1]), ("31 à 60 min", SEQ[2]), ("plus d'une heure", SEQ[3])], y=1.08)
    ax = card(fig, (R, 0.3, RW, 0.28), "Taux de percée, par période", 3)
    ax.bar(np.arange(6), [0.8, 0.6, 0.45, 0.3, 0.25, 0.22], 0.6, color=S1)
    for k, lab in enumerate(["95-04", "05-09", "10-14", "15-18", "19-22", "23-26"]):
        ax.text(k, -0.04, lab, ha="center", va="top", fontsize=7, color=INK2)
    ax.set_ylim(-0.12, 1.05)
    ax = card(fig, (L, 0.03, 0.985 - L, 0.25), "À retenir (texte généré selon les filtres)", 4)
    text_lines(
        ax,
        [
            "Depuis 2010, la complexité médiane du catalogue en français passe de x,xx à x,xx ;",
            "celle des jeux primés passe de x,xx à x,xx. L'écart se creuse de x,xx points.",
            "Avec un seuil de 500 notes BGG au lieu de 30, la tendance du catalogue [tient / s'inverse].",
            "Seuls x % des jeux sortis en français depuis 2019 entrent dans le cœur.",
        ],
        gap=0.22,
    )
    return fig


# --- Page 3 -------------------------------------------------------------------------------
MECHS = [
    "Jeu en solo",
    "Coopération",
    "Pouvoirs asymétriques",
    "Draft",
    "Plis",
    "Stop ou encore",
    "Gestion de main",
    "Collection",
    "Placement de tuiles",
    "Enchères",
    "Lancer de dés",
    "Mémoire",
]


def p3() -> plt.Figure:
    fig = page(
        2,
        "Les mécaniques",
        "Quelles mécaniques sont devenues la norme, lesquelles reculent ? (H3, H7, H9)",
        ["Cercle : catalogue · cœur", "Période A : 2010-14", "Période B : 2023-26"],
    )
    L = NAV_W + 0.015
    ax = card(fig, (L, 0.03, 0.42, 0.86), "Part des jeux de la période : A puis B", 1)
    _clear(ax)
    n = len(MECHS)
    a = np.array([0.05, 0.08, 0.15, 0.15, 0.1, 0.06, 0.35, 0.3, 0.22, 0.12, 0.38, 0.12])
    b = np.array([0.32, 0.27, 0.22, 0.2, 0.15, 0.1, 0.36, 0.3, 0.2, 0.08, 0.26, 0.04])
    order = np.argsort(a - b, kind="stable")
    a, b, mechs = a[order], b[order], [MECHS[k] for k in order]
    ys = np.arange(n)[::-1]
    for y, va, vb in zip(ys, a, b, strict=True):
        ax.plot([va, vb], [y, y], color="#d6d6d6", lw=2.5, zorder=1)
        ax.plot(va, y, "o", color="#9a9a9a", markersize=7, zorder=2)
        ax.plot(vb, y, "o", color=S1, markersize=7, zorder=3)
    for y, m in zip(ys, mechs, strict=True):
        ax.text(-0.01, y, m, ha="right", va="center", fontsize=8, color=INK)
    ax.set_xlim(-0.2, 0.45)
    ax.set_ylim(-0.7, n - 0.3)
    ax.text(0.42, n - 0.6, "triées par évolution", fontsize=7, color=INK2, ha="right")
    legend(ax, [("Période A", "#9a9a9a"), ("Période B", S1)], y=1.03)
    R = L + 0.43
    RW = 0.985 - R
    ax = card(fig, (R, 0.3, RW, 0.59), "Toutes les périodes : part des jeux (%)", 2)
    grid = np.clip(
        np.linspace(a, b, 5).T + rng.normal(0, 0.02, (n, 5)),
        0,
        0.4,
    )
    _clear(ax)
    ax.imshow(grid, cmap=plt.matplotlib.colors.ListedColormap(SEQ), aspect="auto", vmin=0, vmax=0.4)
    ax.set_ylim(n - 0.5, -0.5)
    ax.set_xlim(-2.6, 4.5)
    for y, m in enumerate(mechs):
        ax.text(-0.6, y, m, ha="right", va="center", fontsize=7.5, color=INK)
    for i, lab in enumerate(["05-09", "10-14", "15-18", "19-22", "23-26"]):
        ax.text(i, n - 0.2, lab, ha="center", va="top", fontsize=7, color=INK2)
    ax.spines["bottom"].set_visible(False)
    kpi(
        fig,
        (R, 0.165, RW / 2 - 0.005, 0.12),
        "Celle qui monte le plus",
        "Jeu en solo",
        "+xx pts entre A et B",
        3,
    )
    kpi(
        fig,
        (R + RW / 2 + 0.005, 0.165, RW / 2 - 0.005, 0.12),
        "Celle qui recule le plus",
        "Mémoire",
        "−xx pts",
        None,
    )
    ax = card(fig, (R, 0.03, RW, 0.12), "Pour un créateur", 4)
    text_lines(ax, ["Cliquer une mécanique filtre la liste des jeux récents qui l'utilisent (page Vitrine)."])
    return fig


# --- Page 4 -------------------------------------------------------------------------------
def p4() -> plt.Figure:
    fig = page(
        3,
        "L'attention du public",
        "Combien de temps un jeu reste-t-il dans les recherches des Français ? (H4)",
        ["Jeux : 3 au plus", "Génération : toutes", "Repère : Mille Bornes"],
    )
    L = NAV_W + 0.015
    W = 0.985 - L
    ax = card(
        fig, (L, 0.44, W, 0.45), "Recherches Google en France, en indice Dixit (Dixit à son pic = 100)", 1
    )
    t = np.arange(0, 264)

    def curve(start, height, decay):
        x = np.clip(t - start, 0, None)
        base = height * (x / 8) * np.exp(-x / decay) * (t >= start)
        season = 1 + 0.6 * np.exp(-(((t % 12) - 11) ** 2) / 2)
        return np.clip(base * season, 0, 1)

    ax.plot(t, 0.25 + 0.1 * np.exp(-(((t % 12) - 11) ** 2) / 2), color="#9a9a9a", lw=1.2, ls="--")
    ax.plot(t, curve(80, 0.35, 30), color=S1, lw=1.6)
    ax.plot(t, curve(170, 0.3, 22), color=S2, lw=1.6)
    ax.plot(t, curve(225, 0.45, 12), color=S3, lw=1.6)
    ax.set_xlim(0, 264)
    legend(ax, [("Jeu A (2010)", S1), ("Jeu B (2018)", S2), ("Jeu C (2023)", S3), ("Repère", "#9a9a9a")])
    w = (W - 2 * 0.01) / 3
    ax = card(fig, (L, 0.03, w, 0.39), "Demi-vie après le pic, par génération", 2)
    ax.bar(np.arange(5), [0.85, 0.7, 0.55, 0.4, 0.3], 0.6, color=S1)
    for i, g in enumerate(["04-09", "10-14", "15-18", "19-22", "23-26"]):
        ax.text(i, -0.06, g, ha="center", va="top", fontsize=7, color=INK2)
    ax.set_ylim(-0.12, 1.05)
    ax = card(fig, (L + w + 0.01, 0.03, w, 0.39), "Mois du pic de recherche", 3)
    h = [0.25, 0.08, 0.05, 0.04, 0.04, 0.03, 0.04, 0.04, 0.05, 0.08, 0.35, 0.9]
    ax.bar(np.arange(12), h, 0.7, color=["#c3c3c3"] * 10 + [S1, S1])
    for i, m in enumerate("JFMAMJJASOND"):
        ax.text(i, -0.06, m, ha="center", va="top", fontsize=7, color=INK2)
    ax.set_ylim(-0.12, 1.05)
    x0 = L + 2 * (w + 0.01)
    kpi(
        fig,
        (x0, 0.235, w, 0.185),
        "Pics entre novembre et janvier",
        "xx %",
        "Noël décide de la visibilité",
        4,
    )
    kpi(fig, (x0, 0.03, w, 0.185), "Jeux mesurables", "xx / xxx", "les autres sont trop peu cherchés", None)
    return fig


# --- Page 5 -------------------------------------------------------------------------------
def p5() -> plt.Figure:
    fig = page(
        4,
        "La vitrine",
        "Quels jeux Society doit-il mettre en avant, et pourquoi ? (D1, D2, D3)",
        ["Époque : actuelle", "Durée max : 45 min", "Joueurs : 4", "Déjà en vitrine : non"],
    )
    L = NAV_W + 0.015
    ax = card(fig, (L, 0.03, 0.38, 0.86), "Modernité et visibilité de chaque jeu", 1)
    n = 140
    x = rng.beta(2, 2, n)
    y = rng.beta(1.3, 3, n)
    cand = (x > 0.6) & (y > 0.4)
    ax.scatter(x[~cand], y[~cand], s=16, color="#c3c3c3", lw=0)
    ax.scatter(x[cand], y[cand], s=26, color=S1, lw=0)
    ax.axvline(0.6, color="#bdbdbd", lw=1, ls="--")
    ax.axhline(0.4, color="#bdbdbd", lw=1, ls="--")
    ax.text(0.98, 1.02, "Candidats vitrine", ha="right", fontsize=8, color=S1, weight="bold")
    ax.text(0.02, 1.02, "Classiques connus", fontsize=8, color=INK2)
    ax.text(0.98, 0.02, "Modernes, peu vus", ha="right", fontsize=8, color=INK2)
    ax.text(0.5, -0.04, "Score de modernité →", ha="center", va="top", fontsize=7.5, color=INK2)
    ax.text(
        -0.03, 0.5, "Visibilité en France →", rotation=90, ha="right", va="center", fontsize=7.5, color=INK2
    )
    ax.set_xlim(0, 1)
    R = L + 0.39
    RW = 0.985 - R
    ax = card(fig, (R, 0.03, RW, 0.86), "Candidats, du plus au moins prioritaire", 2)
    ax.axis("off")
    cols = [
        ("Jeu", 0.0),
        ("Année FR", 0.25),
        ("Durée", 0.36),
        ("Signaux", 0.46),
        ("Score", 0.68),
    ]
    cols.append(("Pourquoi", 0.77))
    for name, cx in cols:
        ax.text(cx, 0.98, name, fontsize=8, weight="bold", color=INK, transform=ax.transAxes, va="top")
    ax.plot([0, 1], [0.94, 0.94], color="#d0d0d0", lw=0.8, transform=ax.transAxes)
    reasons = ["primé 20xx, court", "top ventes, coop", "cherché à Noël", "solo et coop", "plis, 20 min"]
    for i in range(13):
        yy = 0.9 - i * 0.068
        ax.add_patch(
            Rectangle((0, yy - 0.022), 0.18 - 0.01 * (i % 3), 0.02, color="#dedede", transform=ax.transAxes)
        )
        ax.text(0.25, yy - 0.012, "20xx", fontsize=7.5, color=INK2, transform=ax.transAxes, va="center")
        ax.text(0.36, yy - 0.012, "xx min", fontsize=7.5, color=INK2, transform=ax.transAxes, va="center")
        for k in range(3):
            on = (i + k) % 3 != 2
            ax.plot(
                0.47 + k * 0.045,
                yy - 0.012,
                "o",
                color=S1 if on else "#e0e0e0",
                markersize=6,
                transform=ax.transAxes,
            )
        ax.add_patch(
            Rectangle((0.68, yy - 0.022), 0.07 * (1 - i / 16), 0.02, color=S1, transform=ax.transAxes)
        )
        ax.text(
            0.77, yy - 0.012, reasons[i % 5], fontsize=7.5, color=INK, transform=ax.transAxes, va="center"
        )
        ax.plot([0, 1], [yy - 0.04, yy - 0.04], color="#f0f0f0", lw=0.6, transform=ax.transAxes)
    ax.text(
        0,
        0.0,
        "Clic droit sur un jeu → Fiche jeu (extraction). Export CSV pour la case « showcase » de Society.",
        fontsize=7.5,
        color=INK2,
        transform=ax.transAxes,
    )
    return fig


# --- Page 6 -------------------------------------------------------------------------------
def p6() -> plt.Figure:
    fig = page(
        5,
        "Fiche jeu",
        "Ce jeu est-il de son époque, de la nôtre, et pourquoi le montrer ?",
        ["← Retour à la vitrine"],
    )
    L = NAV_W + 0.015
    ax = card(fig, (L, 0.5, 0.3, 0.39), "Nom du jeu", 1)
    text_lines(
        ax,
        [
            "Première édition française : 20xx (sortie 20xx)",
            "Éditeur français : xxxxx",
            "xx min · x à x joueurs · dès x ans",
            "Époque de naissance : Le grand écart",
            "Mécaniques : plis · coopération · solo",
        ],
        gap=0.19,
    )
    R = L + 0.31
    RW = 0.985 - R
    ax = card(fig, (R, 0.5, RW, 0.39), "Son profil face à la norme de son époque et d'aujourd'hui", 2)
    _clear(ax)
    metrics = ["Durée", "Âge minimum", "Joueurs max", "Complexité"]
    for i, m in enumerate(metrics):
        y = 3 - i
        ax.barh(y, [0.35, 0.5, 0.7, 0.3][i], 0.35, color=S1)
        ax.plot([0.55, 0.6, 0.55, 0.62][i], y, "|", color="#7a7a7a", markersize=16, mew=2)
        ax.plot([0.42, 0.45, 0.65, 0.38][i], y, "|", color=INK, markersize=16, mew=2)
        ax.text(-0.01, y, m, ha="right", va="center", fontsize=8, color=INK)
    ax.set_xlim(-0.2, 1)
    ax.set_ylim(-0.7, 4)
    legend(ax, [("Ce jeu", S1), ("Norme de son époque", "#7a7a7a"), ("Norme actuelle", INK)], y=1.04)
    ax = card(fig, (L, 0.03, 0.6, 0.45), "Sa vie en France : recherches, prix, meilleures ventes", 3)
    t = np.arange(120)
    yv = np.clip((t - 30).clip(0) / 10 * np.exp(-(t - 30).clip(0) / 25) * 0.55, 0, 1) * (
        1 + 0.5 * np.exp(-(((t % 12) - 11) ** 2) / 2)
    )
    ax.plot(t, yv, color=S1, lw=1.8)
    for m in (34, 46):
        ax.plot(m, 0.03, marker="^", color=S2, markersize=8)
    ax.bar(np.arange(36, 80, 3), 0.05, 2, bottom=0.08, color=S3)
    legend(ax, [("Recherches (indice Dixit)", S1), ("Prix", S2), ("Semaines en meilleures ventes", S3)])
    ax.set_xlim(0, 120)
    ax = card(fig, (L + 0.61, 0.03, 0.985 - L - 0.61, 0.45), "Pourquoi le mettre en vitrine", 4)
    text_lines(
        ax,
        [
            "« Jeu de l'époque actuelle :",
            "  20 minutes, coopératif,",
            "  primé en 20xx,",
            "  x semaines dans les",
            "  meilleures ventes. »",
            "",
            "Score de modernité : xx / 100",
            "Score de vitrine : xx / 100",
        ],
        size=9,
        gap=0.11,
    )
    return fig


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for i, f in enumerate((p1, p2, p3, p4, p5, p6), start=1):
        fig = f()
        fig.savefig(OUT / f"maquette_p{i}.png", facecolor=BG)
        plt.close(fig)
        print(OUT / f"maquette_p{i}.png")


if __name__ == "__main__":
    main()
