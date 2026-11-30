"""Google Trends France : l'intérêt du public pour chaque jeu, mois par mois depuis 2004.

python -m bgg_pipeline.france.trends queries   # choisir la requête de chaque jeu -> seeds/trends_queries.csv
python -m bgg_pipeline.france.trends fetch     # courbes mensuelles -> data/france/trends_monthly.parquet

Trois difficultés, et ce qu'on en fait
--------------------------------------
1. **Quoi chercher.** Google propose des « sujets » (une entité, toutes orthographes
   confondues) et des termes (le texte exact). Les sujets récents (``/g/...``) n'ont de
   données que depuis leur création : le sujet « Skyjo » est vide avant 2025, alors que le
   terme « Skyjo » montre la montée depuis 2019. Règle retenue :

   * un sujet ancien (``/m/...``) de type jeu s'il existe : il agrège les orthographes ;
   * sinon le terme exact, si le nom n'est pas ambigu ;
   * sinon « nom + jeu » (Trio, Odin, Flip 7 et l'enceinte JBL), signalé ``ambiguous``.
     Cette requête sous-estime le jeu (personne ne tape « Trio jeu » à chaque fois).

2. **Quel nom.** Le titre français quand un palmarès français le donne (« Les Aventuriers du
   Rail »), sinon le nom BGG principal, souvent anglais. Beaucoup de jeux gardent leur nom
   anglais en France (Azul, Codenames, Sky Team), mais pas tous : la colonne
   ``title_source`` le dit, et ``seeds/trends_overrides.csv`` corrige.

3. **Comparer des requêtes séparées.** Google renvoie un indice de 0 à 100 propre à chaque
   requête (5 termes au plus). Chaque requête contient donc un jeu étalon, **Dixit**
   (sujet ``/m/0cn_gq3``) : connu, stable depuis 15 ans, ni trop gros ni trop petit.
   Toutes les valeurs sont ramenées à l'**indice Dixit** : 100 = la moyenne mensuelle de
   Dixit sur 2004-2026.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import random
import re
import sys
import time
from pathlib import Path

import pandas as pd

from ..config import PROJECT_ROOT, get_settings
from .matching import name_similarity

logger = logging.getLogger(__name__)

SEEDS = PROJECT_ROOT / "seeds"
QUERIES_CSV = SEEDS / "trends_queries.csv"
OVERRIDES_CSV = SEEDS / "trends_overrides.csv"

ANCHOR = "/m/0cn_gq3"  # Dixit, sujet « Jeu »
GEO = "FR"
TIMEFRAME = "2004-01-01 2026-11-26"
START_YEAR = 2004  # Google Trends commence en 2004
BATCH = 4  # 4 jeux + l'étalon = le maximum de 5 par requête
PAUSE_S = 10.0  # à 6 s, Google bloque après une centaine d'appels


class TrendsBlocked(RuntimeError):
    """Google refuse les requêtes (429 / 500) : on s'arrête, le cache garde l'acquis."""


def _is_game_type(kind: str) -> bool:
    """« Jeu », « Jeu de société », « Carte à jouer »… mais pas « Jeu vidéo »."""
    k = kind.lower()
    if "vidéo" in k or "video" in k or "développeur" in k:
        return False
    return "jeu" in k or "carte à jouer" in k or "board game" in k or "card game" in k


GENERIC_TYPE = "sujet"  # sujet sans type : souvent la requête elle-même, pas un homonyme


# --------------------------------------------------------------------------- client avec cache


class CachedTrends:
    def __init__(self, raw_dir: Path, online: bool = True) -> None:
        self.dir = raw_dir / "google_trends"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.online = online
        self._pt = None
        self._last = 0.0

    def _client(self):
        if self._pt is None:
            from pytrends.request import TrendReq

            self._pt = TrendReq(hl="fr-FR", tz=-60, timeout=(10, 30))
        return self._pt

    def _call(self, fn):
        for attempt in range(3):
            wait = PAUSE_S + random.uniform(0, 4) - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            try:
                return fn()
            except Exception as exc:  # pytrends lève des exceptions variées sur un 429 / 500
                if attempt == 2:
                    break
                delay = 60 * (attempt + 1)
                logger.warning("Google Trends : %s, nouvel essai dans %ds", type(exc).__name__, delay)
                time.sleep(delay)
        self.online = False  # la suite de l'exécution ne lit plus que le cache
        raise TrendsBlocked("Google Trends refuse les requêtes : relancer plus tard, le cache garde l'acquis")

    def _path(self, kind: str, key: str) -> Path:
        return self.dir / f"{kind}_{hashlib.sha1(key.encode()).hexdigest()[:16]}.json"

    def _google_alive(self) -> bool:
        """Un appel témoin, hors cache : Google répond-il à une requête ordinaire ?"""
        try:
            self._client().suggestions("Dixit")
            return True
        except Exception:
            return False

    def _cached(self, kind: str, key: str, fn):
        path = self._path(kind, key)
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        if not self.online:
            return None
        data = self._call(fn)
        path.write_text(json.dumps({"key": key, "data": data}, ensure_ascii=False), encoding="utf-8")
        return {"key": key, "data": data}

    def cached_suggestions(self, text: str) -> list[dict] | None:
        """Comme ``suggestions``, sans jamais appeler Google."""
        online, self.online = self.online, False
        try:
            return self.suggestions(text)
        finally:
            self.online = online

    def suggestions(self, text: str) -> list[dict] | None:
        """None = pas encore demandé (bloqué ou hors ligne), [] = Google ne suggère rien."""
        try:
            res = self._cached("sugg", text, lambda: self._client().suggestions(text))
        except TrendsBlocked:
            # Certains titres échouent à coup sûr (« Azul » : erreur 500 à chaque fois) alors
            # que Google répond au reste. Sans ce test, la collecte s'arrêterait toujours là.
            if not self._google_alive():
                return None
            self.online = True
            logger.warning("Suggestions refusées pour %r alors que Google répond : on s'en passe", text)
            self._path("sugg", text).write_text(
                json.dumps({"key": text, "data": [], "error": "refus systématique"}, ensure_ascii=False),
                encoding="utf-8",
            )
            return []
        return res["data"] if res else None

    def interest(self, keywords: list[str]) -> pd.DataFrame | None:
        key = "|".join(keywords) + f"|{GEO}|{TIMEFRAME}"

        def fetch():
            pt = self._client()
            pt.build_payload(keywords, timeframe=TIMEFRAME, geo=GEO)
            df = pt.interest_over_time()
            if df.empty:
                return {}
            df = df.drop(columns="isPartial", errors="ignore")
            return {"index": [d.strftime("%Y-%m-%d") for d in df.index], "columns": df.to_dict("list")}

        res = self._cached("iot", key, fetch)  # lève TrendsBlocked si Google refuse
        if not res or not res["data"]:
            return None
        d = res["data"]
        return pd.DataFrame(d["columns"], index=pd.to_datetime(d["index"]))


# --------------------------------------------------------------------------- choix des requêtes


def search_base(title: str) -> str:
    """« Time’s Up ! » -> « Time's Up » ; « MicroMacro: Crime City » -> « MicroMacro »."""
    t = re.sub(r"\s*[!?]+$", "", title.replace("’", "'")).strip()
    head = t.split(":")[0].strip()
    return head if len(head) >= 4 else t


def choose_query(title: str, sugg: list[dict]) -> dict:
    """Sujet ancien de type jeu, sinon terme exact, sinon « nom + jeu ».

    * sujet : un sujet ``/m/`` de type jeu (pas jeu vidéo) au nom identique ;
    * « nom + jeu » si un homonyme typé existe (ville, film, groupe, entreprise...),
      ou si Google ne connaît le nom que comme un sujet générique et jamais comme un jeu
      (« Trio ») ;
    * sinon le terme exact.
    """
    base = search_base(title)
    top = "; ".join(f"{s['title']} ({s['type']})" for s in sugg[:4])

    def same(s: dict) -> bool:  # même nom, à la casse, aux accents et aux articles près
        return name_similarity(base, s["title"]) >= 0.95

    def close(s: dict) -> bool:  # même nom ou nom qui le contient (« JBL Flip 7 »)
        return name_similarity(base, s["title"]) >= 0.85

    for s in sugg:
        if s["mid"].startswith("/m/") and _is_game_type(s["type"]) and same(s):
            return {
                "strategy": "topic",
                "query": s["mid"],
                "query_label": s["title"],
                "ambiguous": False,
                "suggestions": top,
            }
    known_game = any(_is_game_type(s["type"]) and close(s) for s in sugg)
    typed_conflict = any(
        not _is_game_type(s["type"]) and s["type"].lower() != GENERIC_TYPE and close(s) for s in sugg
    )
    generic_only = any(s["type"].lower() == GENERIC_TYPE and same(s) for s in sugg) and not known_game
    if typed_conflict or generic_only:
        return {
            "strategy": "term_jeu",
            "query": f"{base} jeu",
            "query_label": f"{base} jeu",
            "ambiguous": True,
            "suggestions": top,
        }
    return {"strategy": "term", "query": base, "query_label": base, "ambiguous": False, "suggestions": top}


def build_queries(trends: CachedTrends, scope: str = "family") -> pd.DataFrame:
    """Une requête par jeu cité depuis 2004.

    ``scope="family"`` : on n'interroge Google que pour les jeux du prix principal (la
    population analysée) ; les autres ne sont résolus que si leur réponse est déjà en cache.
    Google limite fortement l'API non officielle (une réponse toutes les 2 à 3 minutes une
    fois le quota dépassé) : viser les 446 jeux d'un coup prendrait plus d'une journée.
    """
    from .profile import entries, load

    t = load()
    e = entries(t)
    e = e[e["trusted"]].copy()
    e["bgg_id"] = e["bgg_id"].astype(int)
    first = e.groupby("bgg_id")["award_year"].min()
    # Titre français : celui de l'As d'Or quand le jeu y figure (la citation la plus récente).
    fr_titles = e[e["award"] == "as_dor"].sort_values("award_year").groupby("bgg_id")["title"].last()
    games = t["games"].set_index("game_id")
    family = set(e.loc[e["family"] & e["status"].isin(["winner", "nominee"]), "bgg_id"])
    ids = [i for i in first.index if first[i] >= START_YEAR and i in games.index]
    # Ordre de priorité fixe (prix principal, puis du plus récent au plus ancien) : si Google
    # bloque en route, on a déjà les jeux les plus utiles, et une relance reprend au même point.
    ids.sort(key=lambda i: (i not in family, -first[i], i))

    rows = []
    for k, gid in enumerate(ids, start=1):
        if gid in fr_titles.index:
            title, source = fr_titles[gid], "as_dor"
        else:
            title, source = games.loc[gid, "game_name"], "bgg"
        ask_google = scope == "all" or gid in family
        sugg = trends.suggestions(title) if ask_google else trends.cached_suggestions(title)
        if sugg is None:
            choice = {
                "strategy": "pending",
                "query": None,
                "query_label": None,
                "ambiguous": None,
                "suggestions": None,
            }
        else:
            choice = choose_query(title, sugg)
        rows.append(
            {
                "game_id": gid,
                "bgg_name": games.loc[gid, "game_name"],
                "first_award_year": first[gid],
                "in_scope": ask_google,
                "title_used": title,
                "title_source": source,
                **choice,
            }
        )
        if k % 25 == 0:
            logger.info("Suggestions : %d / %d", k, len(ids))
    q = pd.DataFrame(rows)

    if OVERRIDES_CSV.exists():
        ov = pd.read_csv(OVERRIDES_CSV, comment="#")
        for r in ov.itertuples():
            mask = q["game_id"] == int(r.game_id)
            q.loc[mask, ["strategy", "query", "query_label", "ambiguous"]] = [
                "override",
                r.query,
                r.query,
                False,
            ]
    return q


# --------------------------------------------------------------------------- courbes


def _curve_path(trends: CachedTrends, query: str) -> Path:
    d = trends.dir / "curves"
    d.mkdir(exist_ok=True)
    return d / f"{hashlib.sha1(f'{query}|{GEO}|{TIMEFRAME}'.encode()).hexdigest()[:16]}.json"


def fetch_curves(trends: CachedTrends, queries: pd.DataFrame) -> pd.DataFrame:
    """-> une ligne par jeu × mois, en indice Dixit (100 = moyenne mensuelle de Dixit).

    Chaque courbe est gardée seule, avec l'étalon du lot où elle a été mesurée : un passage
    interrompu ne perd rien, et le passage suivant ne demande que les courbes manquantes.
    """
    q = queries[queries["strategy"] != "pending"].drop_duplicates("query")
    if "in_scope" in q:  # la cible d'abord, le reste tant que Google répond
        q = q.sort_values("in_scope", ascending=False, kind="stable")
    todo = [x for x in q["query"] if x != ANCHOR and not _curve_path(trends, x).exists()]
    batches = [todo[i : i + BATCH] for i in range(0, len(todo), BATCH)]
    for k, batch in enumerate(batches, start=1):
        if not trends.online:
            break
        try:
            df = trends.interest(batch + [ANCHOR])
        except TrendsBlocked:
            logger.warning("Bloqué au lot %d / %d : relancer plus tard", k, len(batches))
            break
        if df is None:
            logger.warning("Lot %d : aucune donnée (%s)", k, batch)
            continue
        for kw in [*batch, ANCHOR]:
            if kw in df.columns:
                payload = {
                    "query": kw,
                    "month": [d.strftime("%Y-%m-%d") for d in df.index],
                    "raw": df[kw].tolist(),  # 0-100 propre au lot
                    "anchor_raw": df[ANCHOR].tolist(),
                }
                path = _curve_path(trends, kw)
                if kw != ANCHOR or not path.exists():
                    path.write_text(json.dumps(payload), encoding="utf-8")
        logger.info("Courbes : lot %d / %d", k, len(batches))

    frames = []
    for kw in q["query"]:
        path = _curve_path(trends, kw)
        if not path.exists():
            continue
        c = json.loads(path.read_text(encoding="utf-8"))
        raw, anchor = pd.Series(c["raw"], dtype=float), pd.Series(c["anchor_raw"], dtype=float)
        if anchor.mean() == 0:
            continue
        frames.append(
            pd.DataFrame(
                {
                    "query": kw,
                    "month": pd.to_datetime(c["month"]),
                    "raw": raw.values,
                    "dixit_index": (100 * raw / anchor.mean()).round(2).values,
                    "anchor_raw": anchor.values,
                }
            )
        )
    cols = ["query", "month", "raw", "dixit_index", "anchor_raw"]
    curves = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=cols)
    return queries[["game_id", "query"]].merge(curves, on="query")


def migrate_batch_cache(trends: CachedTrends) -> int:
    """Reprend les lots déjà téléchargés (ancien cache par lot) dans le cache par courbe."""
    n = 0
    for path in trends.dir.glob("iot_*.json"):
        d = json.loads(path.read_text(encoding="utf-8"))
        if not d.get("data"):
            continue
        cols, index = d["data"]["columns"], d["data"]["index"]
        if ANCHOR not in cols:
            continue
        for kw, values in cols.items():
            target = _curve_path(trends, kw)
            if not target.exists():
                payload = {"query": kw, "month": index, "raw": values, "anchor_raw": cols[ANCHOR]}
                target.write_text(json.dumps(payload), encoding="utf-8")
                n += 1
    return n


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="bgg_pipeline.france.trends")
    p.add_argument("command", choices=["queries", "fetch", "all"])
    p.add_argument("--offline", action="store_true", help="n'utiliser que le cache")
    p.add_argument("--scope", choices=["family", "all"], default="family")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", stream=sys.stdout)
    s = get_settings()
    trends = CachedTrends(s.data_dir / "raw", online=not args.offline)
    logger.info("Courbes reprises de l'ancien cache : %d", migrate_batch_cache(trends))

    def fetch() -> bool:
        q = pd.read_csv(QUERIES_CSV)
        curves = fetch_curves(trends, q)
        out = s.data_dir / "france"
        out.mkdir(parents=True, exist_ok=True)
        curves.to_parquet(out / "trends_monthly.parquet", index=False)
        target = q if args.scope == "all" or "in_scope" not in q else q[q["in_scope"]]
        pending = int((target["strategy"] == "pending").sum())
        missing = int((~target.loc[target["strategy"] != "pending", "game_id"].isin(curves["game_id"])).sum())
        logger.info(
            "%d courbes de jeux ; dans la cible : %d sans requête, %d sans courbe",
            curves["game_id"].nunique(),
            pending,
            missing,
        )
        return not (pending or missing)

    # Les courbes d'abord : c'est la donnée utile, les suggestions ne servent qu'à les demander.
    if args.command == "all" and QUERIES_CSV.exists():
        fetch()
    if args.command in ("queries", "all"):
        q = build_queries(trends, args.scope)
        q.to_csv(QUERIES_CSV, index=False, encoding="utf-8")
        logger.info("%d requêtes -> %s\n%s", len(q), QUERIES_CSV, q["strategy"].value_counts().to_string())
    if args.command in ("fetch", "all") and not fetch():
        sys.exit(3)  # incomplet : relancer plus tard (le cache garde l'acquis)


if __name__ == "__main__":
    main()
