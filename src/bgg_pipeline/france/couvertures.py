"""La couleur des couvertures (H6, décision D3) : mesurer une trace du « beau ».

Pour chaque jeu sorti en français, la vignette BGG (200 × 150 pixels) est lue en mémoire,
mesurée, puis oubliée : aucune image n'est écrite sur le disque ni publiée. Seuls les
chiffres sont gardés, dans data/lake/landing/couvertures/data.parquet.

    python -m bgg_pipeline.france.couvertures --conditions-bgg-verifiees   # tout le catalogue
    python -m bgg_pipeline.france.couvertures --liste      # les 50 jeux de l'échantillon
    python -m bgg_pipeline.france.couvertures --dossier    # mesurer les captures déposées

Deux façons de mesurer :
- l'échantillon : 10 jeux par époque, dont on dépose une capture d'écran de la couverture
  (de face, sans fond) dans data/couvertures/images/, nommée comme dans la liste. Les
  époques 2 à 5 prennent les 10 jeux les plus visibles en France (score de visibilité : prix,
  ventes, recherches), pour que le choix ne dépende pas du goût de celui qui mesure ;
  l'époque 1, où ces sources sont trop minces, prend dix classiques des placards ;
- tout le catalogue, à partir des vignettes BGG, si leurs conditions d'utilisation le permettent.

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
import json
import logging
import time
from datetime import UTC, datetime
from pathlib import Path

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


def _opaques(img: Image.Image) -> Image.Image:
    """Les pixels visibles de l'image réduite, en une ligne RGB.

    Une couverture détourée (PNG à fond transparent) serait lue avec un fond noir : seuls
    les pixels à plus de 50 % d'opacité comptent.
    """
    small = np.asarray(img.convert("RGBA").resize((TAILLE, TAILLE), Image.Resampling.BILINEAR))
    px = small[small[..., 3] >= 128][:, :3]
    if not len(px):
        px = small[..., :3].reshape(-1, 3)
    return Image.fromarray(np.ascontiguousarray(px.reshape(1, -1, 3)), "RGB")


def metrics(img: Image.Image) -> dict[str, float]:
    """Les mesures de couleur d'une couverture (voir la docstring du module)."""
    line = _opaques(img)
    rgb = np.asarray(line, dtype=float)[0] / 255
    hsv = np.asarray(line.convert("HSV"), dtype=float)[0] / 255
    h, s, v = hsv[:, 0] * 360, hsv[:, 1], hsv[:, 2]

    r, g, b = rgb[:, 0] * 255, rgb[:, 1] * 255, rgb[:, 2] * 255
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


def palette(img: Image.Image, n: int = 5) -> list[tuple[str, float]]:
    """Les n couleurs dominantes (hexadécimal) et leur part de l'image, de la plus présente à la moins."""
    q = _opaques(img).quantize(colors=n, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()
    counts = sorted(q.getcolors(), reverse=True)
    total = sum(c for c, _ in counts)
    return [("#{:02x}{:02x}{:02x}".format(*pal[3 * i:3 * i + 3]), c / total) for c, i in counts]


# Époque 1 : les sources françaises (As d'Or des années 1980) n'y désignent pas les jeux que
# le public connaît ; on prend les classiques des placards.
CLASSIQUES = [
    "Monopoly", "Cluedo", "Mille Bornes", "Scrabble", "La Bonne Paye",
    "Uno", "Mastermind", "Risk", "Pictionary", "Abalone",
]
# Un jeu par époque, pour l'illustrer (pas forcément dans l'échantillon mesuré).
EMBLEMES = {1: "Monopoly", 2: "Catan", 3: "Dixit", 4: "Scythe", 5: "Harmonies"}


def _slug(name: str) -> str:
    import unicodedata

    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return "-".join("".join(c if c.isalnum() else " " for c in s).split())


def echantillon(par_epoque: int = 10) -> pd.DataFrame:
    """Les jeux de l'échantillon et le nom attendu de leur capture."""
    gold = get_settings().data_dir / "lake" / "gold"
    jeux = duckdb.sql(f"""
        with v as (
            select jeu_id, count(distinct date_capture) as captures
            from '{gold / "fait_ventes.parquet"}' where jeu_id > 0 group by jeu_id
        )
        select a.epoque_id, j.jeu_id, j.nom_affiche, j.annee_ref, j.score_visibilite,
               coalesce(v.captures, 0) as captures, j.est_temoin
        from '{gold / "dim_jeu.parquet"}' j
        join '{gold / "dim_annee.parquet"}' a on a.annee = j.annee_ref
        left join v using (jeu_id)
        where j.a_edition_fr
    """).df()
    visibles = (
        jeux[jeux["epoque_id"].ge(2) & jeux["score_visibilite"].gt(0)]
        .sort_values(["epoque_id", "score_visibilite", "captures", "nom_affiche"],
                     ascending=[True, False, False, True])
        .groupby("epoque_id").head(par_epoque)
        .assign(regle="les plus visibles en France")
    )
    classiques = (
        jeux[jeux["nom_affiche"].isin(CLASSIQUES) & jeux["epoque_id"].eq(1)]
        .sort_values("annee_ref").drop_duplicates("nom_affiche")
        .assign(regle="classique des placards")
    )
    out = pd.concat([classiques, visibles], ignore_index=True)
    out["rang"] = out.groupby("epoque_id").cumcount() + 1
    triplets = zip(out.epoque_id, out.rang, out.nom_affiche, strict=True)
    out["fichier"] = [f"{e}-{r:02d}-{_slug(n)}" for e, r, n in triplets]
    return out[["epoque_id", "rang", "jeu_id", "nom_affiche", "annee_ref", "regle", "fichier"]]


def depuis_society(catalogue: Path) -> list[str]:
    """Télécharge les couvertures de l'échantillon présentes dans le catalogue Society (JSONL).

    Rapprochement par identifiant BGG. Seules les images hébergées par Society (Cloudinary)
    sont prises ; une capture déjà déposée n'est jamais écrasée. Renvoie les jeux manquants.
    """
    base = get_settings().data_dir / "couvertures"
    liste = pd.read_csv(base / "liste.csv")
    cat = {}
    for line in catalogue.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            cat[int(r["bgg_id"])] = (r.get("images") or {}).get("cover") or ""
    deja = {f.stem for f in (base / "images").glob("*")}
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    manquants = []
    for r in liste.itertuples():
        if any(s.startswith(r.fichier) for s in deja):
            continue
        url = cat.get(int(r.jeu_id), "")
        if not url.startswith("https://res.cloudinary.com/"):
            manquants.append(r.nom_affiche)
            continue
        resp = session.get(url, timeout=30)
        resp.raise_for_status()
        ext = url.rsplit(".", 1)[-1].lower()
        ext = ext if ext in {"png", "jpg", "jpeg", "webp"} else "png"
        (base / "images" / f"{r.fichier}.{ext}").write_bytes(resp.content)
        time.sleep(PAUSE_S / 2)
    logger.info("%d couvertures manquantes : %s", len(manquants), ", ".join(manquants))
    return manquants


def mesurer_dossier() -> pd.DataFrame:
    """Mesure chaque capture de data/couvertures/images dont le nom commence par celui de la liste."""
    base = get_settings().data_dir / "couvertures"
    liste = pd.read_csv(base / "liste.csv")
    formats = {".png", ".jpg", ".jpeg", ".webp"}
    images = {f.stem: f for f in (base / "images").glob("*") if f.suffix.lower() in formats}
    rows = []
    for r in liste.itertuples():
        f = next((images[s] for s in images if s.startswith(r.fichier)), None)
        if f is None:
            continue
        with Image.open(f) as img:
            m, pal = metrics(img), palette(img)
        rows.append({"epoque_id": r.epoque_id, "jeu_id": r.jeu_id, "nom_affiche": r.nom_affiche, **m,
                     "palette": " ".join(h for h, _ in pal), "parts": " ".join(f"{s:.2f}" for _, s in pal)})
    out = pd.DataFrame(rows)
    target = get_settings().data_dir / "lake" / "landing" / "couvertures_echantillon" / "data.parquet"
    target.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(target, index=False)
    logger.info("%d captures mesurées sur %d jeux de la liste -> %s", len(out), len(liste), target)
    return out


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
    parser.add_argument("--liste", action="store_true", help="écrit la liste des 50 jeux à capturer")
    parser.add_argument("--dossier", action="store_true", help="mesure les captures déposées")
    parser.add_argument("--society", type=Path, help="catalogue Society (JSONL) : télécharge ses couvertures")
    args = parser.parse_args()
    if args.liste:
        out = get_settings().data_dir / "couvertures" / "liste.csv"
        out.parent.mkdir(parents=True, exist_ok=True)
        (out.parent / "images").mkdir(exist_ok=True)
        echantillon().to_csv(out, index=False)
        logger.info("liste -> %s ; déposer les captures dans %s", out, out.parent / "images")
        return
    if args.society:
        depuis_society(args.society)
        return
    if args.dossier:
        res = mesurer_dossier()
        if len(res):
            print(res.groupby("epoque_id")[["colorfulness", "saturation_moy", "luminosite_moy",
                                            "part_sombre"]].median().round(2).to_string())
        return
    if not args.conditions_bgg_verifiees:
        raise SystemExit(
            "Collecte bloquée : relire les conditions d'utilisation des images BGG "
            "(boardgamegeek.com/xmlapi/termsofuse), puis relancer avec --conditions-bgg-verifiees."
        )
    run(args.limite)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    main()
