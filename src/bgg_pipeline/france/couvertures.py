"""La couleur des couvertures (H6, décision D3) : mesurer une trace du « beau ».

Pour chaque jeu sorti en français, la vignette BGG (200 × 150 pixels) est lue en mémoire,
mesurée, puis oubliée : aucune image n'est écrite sur le disque ni publiée. Seuls les
chiffres sont gardés, dans data/lake/landing/couvertures/data.parquet.

    python -m bgg_pipeline.france.couvertures --conditions-bgg-verifiees

Le drapeau est obligatoire : la collecte ne démarre qu'une fois les conditions
d'utilisation des images BGG relues par une personne. Une relance reprend où elle s'était
arrêtée (les jeux déjà mesurés sont sautés). Une image par seconde au plus.

Les mesures, sur l'image réduite à 64 × 64 pixels, en teinte, saturation et luminosité :
- saturation_moy, luminosite_moy : moyennes de 0 à 1 ;
- part_claire : pixels presque blancs (fond aéré, beaucoup d'espace clair) ;
- part_sombre : pixels presque noirs (couvertures denses, « expert ») ;
- part_pastel : pixels clairs et peu saturés, sans être gris ;
- colorfulness : indice de Hasler et Süsstrunk (2003), 0 = gris, plus de 100 = très coloré ;
- teinte_dominante : la teinte (0 à 360°) la plus représentée parmi les pixels colorés.
"""

from __future__ import annotations

import argparse
import io
import logging
import time
from datetime import UTC, datetime

import duckdb
import numpy as np
import pandas as pd
import requests
from PIL import Image

from ..config import get_settings

logger = logging.getLogger(__name__)

USER_AGENT = "ludique/1.0 (projet portfolio non commercial)"
TAILLE = 64
PAUSE_S = 1.0
COLONNES = [
    "jeu_id", "saturation_moy", "luminosite_moy", "part_claire", "part_sombre",
    "part_pastel", "colorfulness", "teinte_dominante", "_mesure_le",
]


def metrics(img: Image.Image) -> dict[str, float]:
    """Les mesures de couleur d'une couverture (voir la docstring du module)."""
    small = img.convert("RGB").resize((TAILLE, TAILLE), Image.Resampling.BILINEAR)
    rgb = np.asarray(small, dtype=float) / 255
    hsv = np.asarray(small.convert("HSV"), dtype=float) / 255
    h, s, v = hsv[..., 0] * 360, hsv[..., 1], hsv[..., 2]

    r, g, b = rgb[..., 0] * 255, rgb[..., 1] * 255, rgb[..., 2] * 255
    rg, yb = r - g, 0.5 * (r + g) - b
    colorfulness = np.hypot(rg.std(), yb.std()) + 0.3 * np.hypot(rg.mean(), yb.mean())

    colored = (s > 0.25) & (v > 0.2)
    if colored.any():
        hist, edges = np.histogram(h[colored], bins=12, range=(0, 360))
        hue = float(edges[hist.argmax()] + 15)
    else:
        hue = float("nan")
    return {
        "saturation_moy": float(s.mean()),
        "luminosite_moy": float(v.mean()),
        "part_claire": float(((v > 0.9) & (s < 0.1)).mean()),
        "part_sombre": float((v < 0.2).mean()),
        "part_pastel": float(((v > 0.75) & (s >= 0.1) & (s < 0.45)).mean()),
        "colorfulness": float(colorfulness),
        "teinte_dominante": hue,
    }


def targets() -> pd.DataFrame:
    """Les jeux sortis en français et l'adresse de leur vignette."""
    lake = get_settings().data_dir / "lake"
    return duckdb.sql(f"""
        select distinct s.jeu_id, j.thumbnail_url
        from '{lake / "gold" / "fait_sortie_fr.parquet"}' s
        join '{lake / "landing" / "bgg_jeux" / "data.parquet"}' j on j.game_id = s.jeu_id
        where j.thumbnail_url is not null
        order by s.jeu_id
    """).df()


def run(limit: int | None = None) -> pd.DataFrame:
    out = get_settings().data_dir / "lake" / "landing" / "couvertures" / "data.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = pd.read_parquet(out) if out.exists() else pd.DataFrame(columns=COLONNES)
    todo = targets()
    todo = todo[~todo["jeu_id"].isin(done["jeu_id"])]
    if limit:
        todo = todo.head(limit)
    logger.info("%d couvertures à mesurer, %d déjà faites", len(todo), len(done))

    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    rows = []
    for i, (jeu_id, url) in enumerate(todo.itertuples(index=False), 1):
        try:
            resp = session.get(url, timeout=30)
            resp.raise_for_status()
            with Image.open(io.BytesIO(resp.content)) as img:
                m = metrics(img)
            rows.append({"jeu_id": int(jeu_id), **m, "_mesure_le": datetime.now(UTC)})
        except (requests.RequestException, OSError) as exc:
            logger.warning("jeu %s : %s", jeu_id, exc)
        if i % 200 == 0 or i == len(todo):
            done = pd.concat([done, pd.DataFrame(rows, columns=COLONNES)], ignore_index=True)
            done.to_parquet(out, index=False)
            rows = []
            logger.info("%d / %d", i, len(todo))
        time.sleep(PAUSE_S)
    return done


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--conditions-bgg-verifiees", action="store_true",
                        help="confirme que les conditions d'utilisation des images BGG ont été relues")
    parser.add_argument("--limite", type=int, help="nombre maximum de couvertures (essai)")
    args = parser.parse_args()
    if not args.conditions_bgg_verifiees:
        raise SystemExit(
            "Collecte bloquée : relire les conditions d'utilisation des images BGG "
            "(boardgamegeek.com/xmlapi/termsofuse), puis relancer avec --conditions-bgg-verifiees."
        )
    run(args.limite)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    main()
