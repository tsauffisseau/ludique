"""Détection de ruptures dans le profil des jeux, année par année (H1, H10).

Pour chaque indicateur (taille de boîte, financement participatif, durée…) et chaque cercle
(catalogue en français, cœur, primés, meilleures ventes), on cherche l'année k qui explique
le mieux un saut de niveau, en plus de la tendance de fond :

    y = a + b × année + c × [année >= k]

L'année retenue minimise l'erreur. Le rééchantillonnage des jeux (bootstrap) dit si elle est
stable : une vraie rupture retombe sur la même année d'un tirage à l'autre, un artefact se
promène. Le saut c est exprimé dans l'unité de l'indicateur (points de pourcentage pour une
part, litres pour une boîte).

    python -m bgg_pipeline.france.ruptures
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import duckdb
import numpy as np
import pandas as pd

from bgg_pipeline.config import get_settings

logger = logging.getLogger(__name__)

PREMIERE, DERNIERE = 2005, 2026
CANDIDATES = range(2010, 2025)  # au moins deux ans de données de chaque côté
TIRAGES = 300

INDICATEURS = {
    "volume_boite_l": "Volume de la boîte (litres)",
    "petite_boite": "Petite boîte, moins d'un litre (%)",
    "grande_boite": "Grande boîte, plus de 5 litres (%)",
    "est_finance_participatif": "Financé en ligne (%)",
    "a_figurines": "Avec figurines (%)",
    "duree_min": "Durée (minutes)",
    "complexite": "Complexité (1 à 5)",
    "age_min": "Âge minimum",
    "est_coop": "Coopératif (%)",
    "est_solo": "Jouable en solo (%)",
    "initie": "Profil Initié (%)",
}
POURCENT = {k for k, v in INDICATEURS.items() if v.endswith("(%)")}
CERCLES = {
    "catalogue": "a_edition_fr",
    "cœur": "dans_coeur",
    "primés": "est_prime",
    "ventes": "est_vendu",
}


@dataclass
class Rupture:
    indicateur: str
    cercle: str
    n: int
    annee: int
    saut: float
    stabilite: float  # part des tirages qui retombent à un an près
    avant: float
    apres: float


def load() -> pd.DataFrame:
    gold = get_settings().data_dir / "lake" / "gold"
    q = f"""
        select s.annee, j.*, (j.segment_id = 3) as initie
        from '{gold / "fait_sortie_fr.parquet"}' s
        join '{gold / "dim_jeu.parquet"}' j using (jeu_id)
        where s.annee between {PREMIERE} and {DERNIERE}
    """
    df = duckdb.sql(q).df()
    df["petite_boite"] = (df["volume_boite_l"] < 1).where(df["volume_boite_l"].notna())
    df["grande_boite"] = (df["volume_boite_l"] > 5).where(df["volume_boite_l"].notna())
    return df


def _sse(year: np.ndarray, y: np.ndarray, k: int) -> float:
    x = np.column_stack([np.ones_like(year), year - PREMIERE, year >= k]).astype(float)
    beta, _, rank, _ = np.linalg.lstsq(x, y, rcond=None)
    if rank < 3:
        return np.inf
    r = y - x @ beta
    return float(r @ r)


def best_break(year: np.ndarray, y: np.ndarray) -> int:
    errors = [_sse(year, y, k) for k in CANDIDATES]
    return list(CANDIDATES)[int(np.argmin(errors))]


def shift(year: np.ndarray, y: np.ndarray, k: int) -> float:
    x = np.column_stack([np.ones_like(year), year - PREMIERE, year >= k]).astype(float)
    return float(np.linalg.lstsq(x, y, rcond=None)[0][2])


def detect(df: pd.DataFrame, rng: np.random.Generator | None = None) -> list[Rupture]:
    rng = rng or np.random.default_rng(42)
    out = []
    for cercle, flag in CERCLES.items():
        sub = df[df[flag].fillna(False).astype(bool)]
        for ind in INDICATEURS:
            d = sub[["annee", ind]].dropna()
            year = d["annee"].to_numpy(int)
            y = d[ind].astype(float).to_numpy() * (100 if ind in POURCENT else 1)
            if len(y) < 50:
                continue
            k = best_break(year, y)
            boots = []
            for _ in range(TIRAGES):
                i = rng.integers(0, len(y), len(y))
                boots.append(best_break(year[i], y[i]))
            stab = float(np.mean(np.abs(np.array(boots) - k) <= 1))
            window = 4  # moyenne sur les quatre ans de part et d'autre
            avant = y[(year >= k - window) & (year < k)].mean()
            apres = y[(year >= k) & (year < k + window)].mean()
            out.append(Rupture(ind, cercle, len(y), k, shift(year, y, k), stab, avant, apres))
    return out


@dataclass
class Ecart:
    indicateur: str
    cercle: str
    n_apres: int
    attendu: float  # prolongement de la tendance d'avant
    observe: float
    ecart: float
    bas: float  # intervalle à 90 % (bootstrap)
    haut: float


def trend_gap(year: np.ndarray, y: np.ndarray, coupure: int, depuis: int) -> tuple[float, float]:
    """Moyenne attendue après la coupure si la tendance linéaire d'avant continuait, et observée."""
    avant = (year >= depuis) & (year < coupure)
    apres = year >= coupure
    b = np.polyfit(year[avant] - depuis, y[avant], 1)
    attendu = float(np.polyval(b, year[apres] - depuis).mean())
    return attendu, float(y[apres].mean())


def gaps(df: pd.DataFrame, coupure: int = 2023, depuis: int = 2010,
         rng: np.random.Generator | None = None) -> list[Ecart]:
    """H10 : depuis la coupure, le profil s'écarte-t-il de la tendance des années d'avant ?"""
    rng = rng or np.random.default_rng(42)
    out = []
    for cercle, flag in CERCLES.items():
        sub = df[df[flag].fillna(False).astype(bool) & (df["annee"] >= depuis)]
        for ind in INDICATEURS:
            d = sub[["annee", ind]].dropna()
            year = d["annee"].to_numpy(int)
            y = d[ind].astype(float).to_numpy() * (100 if ind in POURCENT else 1)
            n_apres = int((year >= coupure).sum())
            if n_apres < 20 or (year < coupure).sum() < 50:
                continue
            attendu, observe = trend_gap(year, y, coupure, depuis)
            boots = []
            for _ in range(TIRAGES):
                i = rng.integers(0, len(y), len(y))
                a, o = trend_gap(year[i], y[i], coupure, depuis)
                boots.append(o - a)
            bas, haut = np.percentile(boots, [5, 95])
            out.append(Ecart(ind, cercle, n_apres, attendu, observe, observe - attendu, bas, haut))
    return out


def table(ruptures: list) -> pd.DataFrame:
    df = pd.DataFrame([r.__dict__ for r in ruptures])
    df["indicateur"] = df["indicateur"].map(INDICATEURS)
    return df.round({"saut": 1, "stabilite": 2, "avant": 1, "apres": 1})


def run() -> tuple[pd.DataFrame, pd.DataFrame]:
    df = load()
    res = table(detect(df))
    h10 = table(gaps(df)).round({"attendu": 1, "observe": 1, "ecart": 1, "bas": 1, "haut": 1})
    out = get_settings().data_dir / "analyses"
    out.mkdir(parents=True, exist_ok=True)
    res.to_csv(out / "ruptures.csv", index=False)
    h10.to_csv(out / "h10_ecart_tendance.csv", index=False)
    return res, h10


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    pd.set_option("display.width", 200)
    ruptures, h10 = run()
    print(ruptures.to_string(index=False))
    print()
    print("H10 : écart à la tendance 2010-2022, depuis 2023")
    print(h10.to_string(index=False))
