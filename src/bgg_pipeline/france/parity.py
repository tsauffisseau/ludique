"""Parité dbt ↔ prototype : les tables de data/lake/gold sont-elles celles de data/star ?

python -m bgg_pipeline.france.parity

Le prototype pandas (star.py) a défini le schéma en phase 4 ; dbt le remplace en phase 5.
Pour chaque table du dictionnaire, on compare le nombre de lignes, puis chaque colonne du
prototype, ligne à ligne, en joignant sur la clé que déclarent les tests du dictionnaire
(colonne `unique`, ou combinaison `unique_combination_of_columns`). Les colonnes ajoutées
en phase 5 (scores) n'existent que côté dbt et ne sont pas comparées.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import pandas as pd

from ..config import get_settings
from .star import SCHEMA, load_schema

logger = logging.getLogger(__name__)
TOLERANCE = 0.011  # écart numérique accepté : un centième (arrondis)


@dataclass
class Diff:
    table: str
    rows_proto: int
    rows_dbt: int
    columns: dict[str, int]  # colonne -> lignes différentes
    missing_keys: int

    @property
    def ok(self) -> bool:
        return self.rows_proto == self.rows_dbt and not self.missing_keys and not any(self.columns.values())


def key_of(model: dict) -> list[str]:
    for t in model.get("data_tests", []):
        if "dbt_utils.unique_combination_of_columns" in t:
            return t["dbt_utils.unique_combination_of_columns"]["arguments"]["combination_of_columns"]
    for col in model["columns"]:
        if "unique" in col.get("data_tests", []):
            return [col["name"]]
    raise ValueError(f"{model['name']} : pas de clé déclarée dans le dictionnaire")


def _normal(s: pd.Series) -> pd.Series:
    """Une forme comparable : dates en texte ISO, nombres arrondis, valeurs nulles = None."""
    if pd.api.types.is_datetime64_any_dtype(s):
        s = s.dt.strftime("%Y-%m-%d")
    elif pd.api.types.is_bool_dtype(s):
        s = s.astype("boolean")
    elif pd.api.types.is_numeric_dtype(s):
        s = pd.to_numeric(s).astype("float64").round(6)
    else:
        s = s.map(lambda v: v.isoformat() if hasattr(v, "isoformat") else v)
    return s.astype(object).where(s.notna(), None)


def compare(name: str, model: dict, proto: pd.DataFrame, gold: pd.DataFrame) -> Diff:
    key = key_of(model)
    p = proto.assign(**{k: _normal(proto[k]) for k in key})
    g = gold.assign(**{k: _normal(gold[k]) for k in key})
    m = p.merge(g, on=key, how="outer", suffixes=("_p", "_g"), indicator=True)
    missing = int((m["_merge"] != "both").sum())
    both = m[m["_merge"] == "both"]
    cols = {}
    for c in proto.columns:
        if c in key:
            continue
        if c not in gold.columns:
            cols[c] = len(both)
            continue
        a, b = _normal(both[f"{c}_p"]), _normal(both[f"{c}_g"])
        same = (a == b) | (a.isna() & b.isna())
        if pd.api.types.is_numeric_dtype(proto[c]) and not pd.api.types.is_bool_dtype(proto[c]):
            # Arrondi au centième : 2,785 donne 2,78 en pandas (binaire), 2,79 en SQL.
            x, y = pd.to_numeric(a, errors="coerce"), pd.to_numeric(b, errors="coerce")
            same = same | ((x - y).abs() <= TOLERANCE)
        cols[c] = int((~same.astype(bool)).sum())
    return Diff(name, len(proto), len(gold), cols, missing)


def examples(name: str, model: dict, column: str, n: int = 5) -> pd.DataFrame:
    d = get_settings().data_dir
    key = key_of(model)
    p = pd.read_parquet(d / "star" / f"{name}.parquet")
    g = pd.read_parquet(d / "lake" / "gold" / f"{name}.parquet")
    m = p[key + [column]].merge(g[key + [column]], on=key, suffixes=("_proto", "_dbt"))
    a, b = _normal(m[f"{column}_proto"]), _normal(m[f"{column}_dbt"])
    same = (a == b) | (a.isna() & b.isna())
    if pd.api.types.is_numeric_dtype(p[column]) and not pd.api.types.is_bool_dtype(p[column]):
        same = same | (
            (pd.to_numeric(a, errors="coerce") - pd.to_numeric(b, errors="coerce")).abs() <= TOLERANCE
        )
    return m[~same.astype(bool)].head(n)


def dbt_only(model: dict) -> bool:
    """Table ajoutée en phase 5 : absente du prototype, donc pas comparée."""
    return (model.get("config") or {}).get("meta", {}).get("phase") == 5


def run() -> list[Diff]:
    d = get_settings().data_dir
    schema = {k: v for k, v in load_schema(SCHEMA).items() if not dbt_only(v)}
    out = []
    for name, model in schema.items():
        proto = pd.read_parquet(d / "star" / f"{name}.parquet")
        gold = pd.read_parquet(d / "lake" / "gold" / f"{name}.parquet")
        out.append(compare(name, model, proto, gold))
    return out


def report() -> bool:
    diffs = run()
    schema = load_schema(SCHEMA)
    for x in diffs:
        bad = {c: n for c, n in x.columns.items() if n}
        status = "identique" if x.ok else "DIFFÉRENT"
        print(f"{x.table:<22} {x.rows_proto:>7} / {x.rows_dbt:<7} {status}", end="")
        print(f"  clés absentes d'un côté : {x.missing_keys}" if x.missing_keys else "", end="")
        print(f"  colonnes : {bad}" if bad else "")
        for c in bad:
            print(examples(x.table, schema[x.table], c).to_string(index=False), "\n")
    ok = all(x.ok for x in diffs)
    print(f"\n{sum(x.ok for x in diffs)} tables identiques sur {len(diffs)}")
    return ok


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    raise SystemExit(0 if report() else 1)
