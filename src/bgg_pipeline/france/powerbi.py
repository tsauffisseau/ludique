"""Le rapport Power BI, généré en projet PBIP (fichiers texte, versionnables).

    python -m bgg_pipeline.france.powerbi        # -> powerbi/ludique.pbip, puis l'ouvrir

Le modèle sémantique (TMDL) est écrit à partir des Parquet du gold (types) et du
dictionnaire dbt (descriptions), avec les relations du modèle (docs/04_modele_donnees.md)
et les mesures DAX de la maquette. Le rapport (PBIR) décrit les pages et leurs visuels.

Ce qui n'est pas versionné (voir .gitignore) :
- expressions.tmdl : le paramètre DossierGold contient le chemin de cette machine ;
- .pbi/ : le cache de Power BI Desktop contient les données BGG (licence).

Après une modification dans Power BI Desktop, il faut reporter le changement ici, sinon la
prochaine génération l'écrase.
"""

from __future__ import annotations

import json
import logging
import shutil
import uuid
from dataclasses import dataclass, field
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import yaml

from ..config import PROJECT_ROOT, get_settings

logger = logging.getLogger(__name__)

OUT = PROJECT_ROOT / "powerbi"
NAME = "ludique"
SCHEMA = PROJECT_ROOT / "dbt" / "models" / "marts" / "schema.yml"
THEME = OUT / "theme_ludique.json"
NS = uuid.UUID("6f1c3a52-6a43-4d0e-9d7f-1a2b3c4d5e6f")
MS = "https://developer.microsoft.com/json-schemas/fabric"
TAB = "\t"


def _id(*parts: str) -> str:
    """Identifiant stable : une régénération ne change pas les noms."""
    return uuid.uuid5(NS, "/".join(parts)).hex[:20]


def q(name: str) -> str:
    """Nom TMDL, entre apostrophes s'il contient autre chose que lettres, chiffres et _."""
    if name.replace("_", "").isalnum() and name.isascii() and not name[0].isdigit():
        return name
    return "'" + name.replace("'", "''") + "'"


# ============================================================================ modèle sémantique
def dtype(t: pa.DataType) -> tuple[str, str | None]:
    """Type Power BI et format d'affichage d'une colonne Parquet."""
    if pa.types.is_boolean(t):
        return "boolean", None
    if pa.types.is_integer(t):
        return "int64", "0"
    if pa.types.is_floating(t):
        return "double", "#,0.##"
    if pa.types.is_date(t) or pa.types.is_timestamp(t):
        return "dateTime", "Short Date"
    return "string", None


# Colonnes à trier selon une autre (l'ordre alphabétique serait faux).
SORT_BY = {
    ("dim_periode", "libelle"): "periode_id",
    ("dim_epoque", "nom"): "epoque_id",
    ("dim_segment", "segment"): "segment_id",
    ("dim_cercle", "cercle"): "cercle_id",
    ("dim_mois", "libelle"): "mois_id",
    ("param_seuil_notes", "libelle"): "seuil",
}

# (plusieurs, un, double sens, active)
RELATIONSHIPS = [
    ("fait_sortie_fr.jeu_id", "dim_jeu.jeu_id", False, True),
    ("fait_prix.jeu_id", "dim_jeu.jeu_id", False, True),
    ("fait_ventes.jeu_id", "dim_jeu.jeu_id", False, True),
    ("fait_recherches.jeu_id", "dim_jeu.jeu_id", False, True),
    ("fait_attention_jeu.jeu_id", "dim_jeu.jeu_id", False, True),
    ("ref_vitrine_society.jeu_id", "dim_jeu.jeu_id", False, True),
    ("pont_jeu_mecanique.jeu_id", "dim_jeu.jeu_id", True, True),
    ("pont_jeu_editeur.jeu_id", "dim_jeu.jeu_id", True, True),
    ("pont_jeu_cercle.jeu_id", "dim_jeu.jeu_id", True, True),
    ("pont_jeu_mecanique.mecanique_id", "dim_mecanique.mecanique_id", False, True),
    ("pont_jeu_editeur.editeur_id", "dim_editeur.editeur_id", False, True),
    ("pont_jeu_cercle.cercle_id", "dim_cercle.cercle_id", False, True),
    ("fait_prix.prix_id", "dim_prix.prix_id", False, True),
    ("dim_jeu.segment_id", "dim_segment.segment_id", False, True),
    ("fait_sortie_fr.annee", "dim_annee.annee", False, True),
    ("fait_prix.annee", "dim_annee.annee", False, True),
    ("dim_mois.annee", "dim_annee.annee", False, True),
    ("fait_ventes.mois_id", "dim_mois.mois_id", False, True),
    ("fait_recherches.mois_id", "dim_mois.mois_id", False, True),
    ("fait_attention_jeu.mois_pic", "dim_mois.mois_id", False, False),
    ("dim_annee.periode_id", "dim_periode.periode_id", False, True),
    ("dim_annee.epoque_id", "dim_epoque.epoque_id", False, True),
    ("fait_couverture.epoque_id", "dim_epoque.epoque_id", False, True),
    ("ref_palette_epoque.epoque_id", "dim_epoque.epoque_id", False, True),
]

# Le seuil de notes BGG ne retire que des jeux du catalogue : un jeu du cœur reste toujours.
SEUIL = (
    "KEEPFILTERS(FILTER(ALL(dim_jeu[nb_notes_bgg], dim_jeu[dans_coeur]), "
    "dim_jeu[nb_notes_bgg] >= s || dim_jeu[dans_coeur]))"
)
PCT = "0%"
MESURABLE = "KEEPFILTERS(fait_attention_jeu[mesurable] = TRUE())"
SANS_CHOIX_PERSO = "KEEPFILTERS(fait_couverture[est_choix_perso] = FALSE())"


@dataclass
class Measure:
    name: str
    expr: str
    fmt: str | None = None
    folder: str | None = None
    desc: str | None = None
    category: str | None = None  # ImageUrl : Power BI affiche l'image de l'adresse


def _jeux(expr: str) -> str:
    """Une expression évaluée sur les jeux publiés en français, seuil de notes appliqué."""
    return f"VAR s = [Seuil de notes BGG]\nRETURN\n    CALCULATE(\n        {expr},\n        {SEUIL}\n    )"


def _mediane(column: str) -> str:
    """Médiane d'un attribut du jeu, sans les jeux où il manque (MEDIANX les compterait à 0)."""
    v = f"RELATED(dim_jeu[{column}])"
    return _jeux(f"MEDIANX(FILTER(fait_sortie_fr, NOT ISBLANK({v})), {v})")


def _part(cond: str, known: str | None = None) -> str:
    den = f"CALCULATE([Jeux], KEEPFILTERS({known}))" if known else "[Jeux]"
    return f"DIVIDE(\n    CALCULATE([Jeux], KEEPFILTERS({cond})),\n    {den}\n)"


def measures() -> list[Measure]:
    m = Measure
    profil, meca, att, vit, base = "Profil des jeux", "Mécaniques", "Attention", "Vitrine", "Base"
    duree_connue = "NOT ISBLANK(dim_jeu[duree_classe])"
    boite_connue = "NOT ISBLANK(dim_jeu[taille_boite])"
    return [
        m("Seuil de notes BGG", "SELECTEDVALUE(param_seuil_notes[seuil], 30)", "0", base,
          "Seuil choisi dans le filtre (30 par défaut). Ne retire que des jeux du catalogue."),
        m("Jeux", _jeux("DISTINCTCOUNT(fait_sortie_fr[jeu_id])"), "#,0", base,
          "Jeux publiés en français, dans le cercle et la période filtrés."),
        m("Jeux primés (année du palmarès)",
          "CALCULATE(DISTINCTCOUNT(fait_prix[jeu_id]), KEEPFILTERS(fait_prix[jeu_id] <> -1))", "#,0", base),
        m("Taux de percée", _part("dim_jeu[dans_coeur] = TRUE()"), PCT, base,
          "Part des jeux publiés en français qui entrent dans le cœur (primés ou vendus)."),
        m("Contexte", '"Jeux publiés en français : " & FORMAT([Jeux], "#,0") '
          '& " · sources : BGG, palmarès, meilleures ventes"', None, base),
        m("Durée médiane", _mediane("duree_min"), "0", profil),
        m("Complexité médiane", _mediane("complexite"),
          "0.00", profil),
        m("Âge minimum médian", _mediane("age_min"), "0", profil),
        m("Volume de boîte médian",
          _mediane("volume_boite_l"), "0.0", profil,
          "Volume médian de la boîte de l'édition française, en litres."),
        m("Volume de boîte médian (meilleures ventes)",
          "CALCULATE([Volume de boîte médian], KEEPFILTERS(dim_jeu[est_vendu] = TRUE()))", "0.0", profil,
          "Volume médian de la boîte, parmi les jeux entrés dans les meilleures ventes Philibert (depuis "
          "2011). Une seule source, donc des époques comparables entre elles."),
        m("Part petites boîtes (meilleures ventes)",
          "CALCULATE([Part petites boîtes], KEEPFILTERS(dim_jeu[est_vendu] = TRUE()))", PCT, profil,
          "Boîtes de moins d'un litre, parmi les meilleures ventes dont la boîte est mesurée."),
        m("Part 30 min ou moins", _part('dim_jeu[duree_classe] = "30 min ou moins"', duree_connue),
          PCT, profil),
        m("Part coopératifs", _part("dim_jeu[est_coop] = TRUE()"), PCT, profil),
        m("Part jouables en solo", _part("dim_jeu[est_solo] = TRUE()"), PCT, profil),
        m("Part financés en ligne", _part("dim_jeu[est_finance_participatif] = TRUE()"), PCT, profil),
        m("Part avec figurines", _part("dim_jeu[a_figurines] = TRUE()"), PCT, profil),
        m("Part petites boîtes", _part('dim_jeu[taille_boite] = "petite (moins d’un litre)"', boite_connue),
          PCT, profil, "Boîtes de moins d'un litre, parmi les jeux dont la boîte est mesurée."),
        m("Part grandes boîtes", _part('dim_jeu[taille_boite] = "grande (plus de 5 litres)"', boite_connue),
          PCT, profil),
        m("Part lancer et déplacer", _part('dim_mecanique[nom_bgg] = "Roll / Spin and Move"'), PCT, profil,
          "Part des jeux où l'on lance un dé pour avancer un pion (Monopoly, La Bonne Paye)."),
        m("Part avec dés", _part('dim_mecanique[nom_bgg] = "Dice Rolling"'), PCT, profil,
          "Part des jeux où l'on lance des dés, quel que soit l'usage."),
        m("Complexité médiane des primés",
          "MEDIANX(\n    FILTER(fait_prix, fait_prix[jeu_id] <> -1\n"
          "        && NOT ISBLANK(RELATED(dim_jeu[complexite]))),"
          "\n    RELATED(dim_jeu[complexite])\n)", "0.00", profil,
          "Complexité médiane des jeux lauréats ou nommés, selon l'année du palmarès."),
        m("Prix médian des meilleures ventes",
          "MEDIANX(\n    FILTER(fait_ventes, fait_ventes[type_ligne] = \"jeu\" "
          "&& NOT ISBLANK(fait_ventes[prix_public_constant])),\n    fait_ventes[prix_public_constant]\n)",
          "0.0", att,
          "Prix public médian des jeux du classement des ventes, en euros 2025 (inflation corrigée)."),
        m("Luminosité médiane des couvertures",
          f"CALCULATE(MEDIAN(fait_couverture[luminosite]), {SANS_CHOIX_PERSO})",
          PCT, "Beau", "Luminosité médiane des couvertures de l'échantillon (choix perso exclus)."),
        m("Indice de couleur médian",
          f"CALCULATE(MEDIAN(fait_couverture[indice_couleur]), {SANS_CHOIX_PERSO})",
          "0", "Beau", "Indice de Hasler et Süsstrunk : 0 = gris, plus de 100 = très vif."),
        m("Couverture", "SELECTEDVALUE(fait_couverture[image_url])", None, "Beau",
          "L'image de la couverture, pour le mur des couvertures.", "ImageUrl"),
        m("Couleur de palette", "SELECTEDVALUE(ref_palette_epoque[couleur])", None, "Beau"),
        m("Part de la palette", "SUM(ref_palette_epoque[part])", PCT, "Beau"),
        m("Part avec illustrateur crédité", _part("dim_jeu[nb_illustrateurs] >= 1"), PCT, profil),
        m("Part mécanique", "DIVIDE([Jeux], CALCULATE([Jeux], REMOVEFILTERS(dim_mecanique)))", PCT, meca,
          "Part des jeux qui utilisent la mécanique, parmi les jeux du contexte."),
        m("Part mécanique (période A)",
          "VAR a = SELECTEDVALUE('Période A'[periode_id], 7)\nRETURN\n    CALCULATE([Part mécanique], "
          "REMOVEFILTERS(dim_annee), REMOVEFILTERS(dim_periode), dim_annee[periode_id] = a)", PCT, meca),
        m("Part mécanique (période B)",
          "VAR b = SELECTEDVALUE('Période B'[periode_id], 10)\nRETURN\n    CALCULATE([Part mécanique], "
          "REMOVEFILTERS(dim_annee), REMOVEFILTERS(dim_periode), dim_annee[periode_id] = b)", PCT, meca),
        m("Évolution (points)",
          "VAR a = [Part mécanique (période A)]\nVAR b = [Part mécanique (période B)]\n"
          "RETURN IF(NOT ISBLANK(a) || NOT ISBLANK(b), (b - a) * 100)", "+0.0;-0.0;0.0", meca,
          "Écart de part entre la période B et la période A, en points de pourcentage."),
        m("Indice Dixit", "AVERAGE(fait_recherches[indice_dixit])", "0", att,
          "Intérêt Google en France, 100 = pic de Dixit."),
        m("Jeux mesurables",
          f"CALCULATE(COUNTROWS(fait_attention_jeu), {MESURABLE})", "0", att),
        m("Demi-vie médiane (mois)",
          f"CALCULATE(MEDIAN(fait_attention_jeu[demi_vie_mois]), {MESURABLE})",
          "0.0", att, "Mois pour que l'intérêt retombe à la moitié du pic."),
        m("Jeux par mois de pic",
          "CALCULATE(\n    COUNTROWS(fait_attention_jeu),\n"
          "    USERELATIONSHIP(fait_attention_jeu[mois_pic], dim_mois[mois_id]),\n"
          f"    {MESURABLE}\n)", "0", att),
        m("Part pics de Noël",
          "DIVIDE(\n    CALCULATE([Jeux mesurables],\n"
          "        KEEPFILTERS(MONTH(fait_attention_jeu[mois_pic]) IN {11, 12, 1})),"
          "\n    [Jeux mesurables]\n)", PCT, att, "Part des pics d'intérêt entre novembre et janvier."),
        m("Semaines en meilleures ventes", "DISTINCTCOUNT(fait_ventes[date_capture])", "0", att),
        m("Score de modernité", "AVERAGE(dim_jeu[score_modernite])", "0", vit),
        m("Score de visibilité", "AVERAGE(dim_jeu[score_visibilite])", "0", vit),
        m("Score de fraîcheur", "AVERAGE(dim_jeu[score_fraicheur])", "0", vit),
        m("Score de vitrine", "AVERAGE(dim_jeu[score_vitrine])", "0.0", vit),
        m("Raison vitrine", "SELECTEDVALUE(dim_jeu[raison_vitrine])", None, vit),
        m("Jeux en vitrine", "CALCULATE(COUNTROWS(dim_jeu), KEEPFILTERS(dim_jeu[score_vitrine] > 0))",
          "0", vit),
    ]


def _desc(text: str | None, indent: int) -> list[str]:
    if not text:
        return []
    return [TAB * indent + "/// " + line for line in " ".join(text.split()).split("\n")]


def _expr_lines(expr: str, indent: int) -> list[str]:
    return [TAB * indent + line for line in expr.split("\n")]


def table_tmdl(name: str, schema: pa.Schema, model: dict, hidden: set[str]) -> str:
    descs = {c["name"]: c.get("description") for c in model.get("columns", [])}
    out = _desc(model.get("description"), 0) + [f"table {q(name)}", ""]
    for f in schema:
        if f.name.startswith("_"):
            continue
        t, fmt = dtype(f.type)
        out += _desc(descs.get(f.name), 1)
        out.append(f"{TAB}column {q(f.name)}")
        out.append(f"{TAB * 2}dataType: {t}")
        if fmt:
            out.append(f"{TAB * 2}formatString: {fmt}")
        if f.name == "image_url":
            out.append(f"{TAB * 2}dataCategory: ImageUrl")
        if (name, f.name) in SORT_BY:
            out.append(f"{TAB * 2}sortByColumn: {q(SORT_BY[(name, f.name)])}")
        if f.name in hidden:
            out.append(f"{TAB * 2}isHidden")
        out.append(f"{TAB * 2}summarizeBy: none")
        out.append(f"{TAB * 2}sourceColumn: {f.name}")
        out.append("")
    out += [
        f"{TAB}partition {q(name)} = m",
        f"{TAB * 2}mode: import",
        f"{TAB * 2}source =",
        f"{TAB * 4}let",
        f'{TAB * 5}Source = Parquet.Document(File.Contents(DossierGold & "{name}.parquet"))',
        f"{TAB * 4}in",
        f"{TAB * 5}Source",
        "",
    ]
    return "\n".join(out)


def measures_tmdl() -> str:
    out = ["/// Les mesures du rapport, rangées par dossier.", "table Mesures", ""]
    for x in measures():
        out += _desc(x.desc, 1)
        out.append(f"{TAB}measure {q(x.name)} =")
        out += _expr_lines(x.expr, 3)
        if x.fmt:
            out.append(f"{TAB * 2}formatString: {x.fmt}")
        if x.folder:
            out.append(f"{TAB * 2}displayFolder: {x.folder}")
        if x.category:
            out.append(f"{TAB * 2}dataCategory: {x.category}")
        out.append("")
    out += [
        f"{TAB}column Valeur",
        f"{TAB * 2}dataType: int64",
        f"{TAB * 2}isHidden",
        f"{TAB * 2}isNameInferred",
        f"{TAB * 2}summarizeBy: none",
        f"{TAB * 2}sourceColumn: [Valeur]",
        "",
        f"{TAB}partition Mesures = calculated",
        f"{TAB * 2}mode: import",
        f'{TAB * 2}source = ROW("Valeur", 0)',
        "",
    ]
    return "\n".join(out)


def period_copy_tmdl(name: str) -> str:
    """Copie déconnectée de dim_periode, pour comparer deux périodes choisies librement."""
    return "\n".join([
        f"/// {name} : choisie dans le filtre de la page Les mécaniques (déconnectée).",
        f"table {q(name)}",
        "",
        f"{TAB}column periode_id",
        f"{TAB * 2}dataType: int64",
        f"{TAB * 2}isHidden",
        f"{TAB * 2}isNameInferred",
        f"{TAB * 2}summarizeBy: none",
        f"{TAB * 2}sourceColumn: [periode_id]",
        "",
        f"{TAB}column libelle",
        f"{TAB * 2}dataType: string",
        f"{TAB * 2}isNameInferred",
        f"{TAB * 2}sortByColumn: periode_id",
        f"{TAB * 2}summarizeBy: none",
        f"{TAB * 2}sourceColumn: [libelle]",
        "",
        f"{TAB}partition {q(name)} = calculated",
        f"{TAB * 2}mode: import",
        f'{TAB * 2}source = SELECTCOLUMNS(dim_periode, "periode_id", dim_periode[periode_id], '
        f'"libelle", dim_periode[libelle])',
        "",
    ])


def _col_ref(ref: str) -> str:
    table, col = ref.split(".")
    return f"{q(table)}.{q(col)}"


def relationships_tmdl() -> str:
    out = []
    for many, one, both, active in RELATIONSHIPS:
        out.append(f"relationship {_id('rel', many, one)}")
        if both:
            out.append(f"{TAB}crossFilteringBehavior: bothDirections")
        if not active:
            out.append(f"{TAB}isActive: false")
        out.append(f"{TAB}fromColumn: {_col_ref(many)}")
        out.append(f"{TAB}toColumn: {_col_ref(one)}")
        out.append("")
    return "\n".join(out)


def semantic_model(gold: Path, root: Path) -> list[str]:
    models = {m["name"]: m for m in yaml.safe_load(SCHEMA.read_text(encoding="utf-8"))["models"]}
    hidden = {r.split(".")[1] for rel in RELATIONSHIPS for r in rel[:1]}  # clés côté « plusieurs »
    sm = root / f"{NAME}.SemanticModel"
    tables_dir = sm / "definition" / "tables"
    tables_dir.mkdir(parents=True, exist_ok=True)
    names = []
    for name in models:
        f = gold / f"{name}.parquet"
        if not f.exists():
            raise FileNotFoundError(f"{f} : lancer d'abord python -m bgg_pipeline.france.elt")
        keys = hidden if name.startswith(("fait_", "pont_", "ref_")) else set()
        (tables_dir / f"{name}.tmdl").write_text(
            table_tmdl(name, pq.read_schema(f), models[name], keys), encoding="utf-8"
        )
        names.append(name)
    for extra in ("Période A", "Période B"):
        (tables_dir / f"{extra}.tmdl").write_text(period_copy_tmdl(extra), encoding="utf-8")
        names.append(extra)
    (tables_dir / "Mesures.tmdl").write_text(measures_tmdl(), encoding="utf-8")
    names.append("Mesures")

    d = sm / "definition"
    (d / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1567\n", encoding="utf-8")
    model = [
        "model Model",
        f"{TAB}culture: fr-FR",
        f"{TAB}defaultPowerBIDataSourceVersion: powerBI_V3",
        f"{TAB}sourceQueryCulture: fr-FR",
        f"{TAB}dataAccessOptions",
        f"{TAB * 2}legacyRedirects",
        f"{TAB * 2}returnErrorValuesAsNull",
        "",
    ] + [f"ref table {q(n)}" for n in names] + [""]
    (d / "model.tmdl").write_text("\n".join(model), encoding="utf-8")
    (d / "relationships.tmdl").write_text(relationships_tmdl(), encoding="utf-8")
    folder = str(gold.resolve()).rstrip("\\/") + "\\"
    (d / "expressions.tmdl").write_text(
        "/// Dossier des Parquet du gold (data/lake/gold). Fichier local, non versionné.\n"
        f'expression DossierGold = "{folder}" meta [IsParameterQuery=true, Type="Text", '
        "IsParameterQueryRequired=true]\n",
        encoding="utf-8",
    )
    _json(sm / "definition.pbism", {
        "$schema": f"{MS}/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.0",
        "settings": {},
    })
    return names


# ============================================================================ rapport
def col(table: str, column: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": column}}


def mes(name: str) -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "Mesures"}}, "Property": name}}


def _ref(field: dict) -> str:
    kind = next(iter(field))
    return f"{field[kind]['Expression']['SourceRef']['Entity']}.{field[kind]['Property']}"


def proj(field: dict) -> dict:
    kind = next(iter(field))
    return {"field": field, "queryRef": _ref(field), "nativeQueryRef": field[kind]["Property"]}


def lit(value) -> dict:
    if isinstance(value, bool):
        v = "true" if value else "false"
    elif isinstance(value, int | float):
        v = f"{value}D"
    else:
        v = "'" + str(value).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": v}}}


def _filter_literal(value) -> dict:
    if isinstance(value, bool):
        return {"Literal": {"Value": "true" if value else "false"}}
    if isinstance(value, int):
        return {"Literal": {"Value": f"{value}L"}}
    if isinstance(value, float):
        return {"Literal": {"Value": f"{value}D"}}
    return {"Literal": {"Value": "'" + str(value).replace("'", "''") + "'"}}


def flt(table: str, column: str, *, gte=None, lte=None, gt=None, values=None) -> dict:
    """Filtre de visuel : comparaison(s) ou liste de valeurs sur une colonne."""
    src = {"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": column}}
    conds = []
    for kind, v in ((2, gte), (4, lte), (1, gt)):
        if v is not None:
            conds.append({"Comparison": {"ComparisonKind": kind, "Left": src, "Right": _filter_literal(v)}})
    if values is not None:
        conds.append({"In": {"Expressions": [src], "Values": [[_filter_literal(v)] for v in values]}})
    cond = conds[0]
    for c in conds[1:]:
        cond = {"And": {"Left": cond, "Right": c}}
    return {
        "name": _id("filter", table, column, json.dumps([gte, lte, gt, values], default=str)),
        "field": col(table, column),
        "type": "Categorical" if values is not None else "Advanced",
        "filter": {
            "Version": 2,
            "From": [{"Name": "t", "Entity": table, "Type": 0}],
            "Where": [{"Condition": cond}],
        },
    }


@dataclass
class Visual:
    kind: str
    x: int
    y: int
    w: int
    h: int
    roles: dict[str, list[dict]] = field(default_factory=dict)
    title: str | None = None
    subtitle: str | None = None
    filters: list[dict] = field(default_factory=list)
    sort: tuple[dict, str] | None = None
    objects: dict = field(default_factory=dict)


def visual_json(v: Visual, page: str, i: int) -> dict:
    name = _id("visual", page, str(i))
    body: dict = {"visualType": v.kind}
    if v.roles:
        query: dict = {"queryState": {r: {"projections": [proj(f) for f in fs]} for r, fs in v.roles.items()}}
        if v.sort:
            query["sortDefinition"] = {"sort": [{"field": v.sort[0], "direction": v.sort[1]}]}
        body["query"] = query
    if v.objects:
        body["objects"] = v.objects
    vco: dict = {}
    if v.title:
        vco["title"] = [{"properties": {"show": lit(True), "text": lit(v.title)}}]
    if v.subtitle:
        vco["subTitle"] = [{"properties": {"show": lit(True), "text": lit(v.subtitle)}}]
    if vco:
        body["visualContainerObjects"] = vco
    out = {
        "$schema": f"{MS}/item/report/definition/visualContainer/1.4.0/schema.json",
        "name": name,
        "position": {"x": v.x, "y": v.y, "z": i * 1000, "width": v.w, "height": v.h, "tabOrder": i * 1000},
        "visual": body,
    }
    if v.filters:
        out["filterConfig"] = {"filters": v.filters}
    return out


def text(x: int, y: int, w: int, h: int, title: str, body: str) -> Visual:
    runs = [{"textRuns": [{"value": title, "textStyle": {"fontWeight": "bold", "fontSize": "16pt"}}]}]
    runs += [{"textRuns": [{"value": p, "textStyle": {"fontSize": "10pt"}}]} for p in body.split("\n")]
    return Visual("textbox", x, y, w, h, objects={"general": [{"properties": {"paragraphs": runs}}]})


def slicer(x: int, y: int, w: int, field_: dict, title: str, filters=None, single: bool = False,
           default: list[str] | None = None) -> Visual:
    """Segment en liste déroulante ; `default` = valeurs cochées à l'ouverture."""
    objects: dict = {"data": [{"properties": {"mode": lit("Dropdown")}}]}
    if single:
        objects["selection"] = [{"properties": {"singleSelect": lit(True)}}]
    if default:
        kind = next(iter(field_))
        table, column = field_[kind]["Expression"]["SourceRef"]["Entity"], field_[kind]["Property"]
        chosen = flt(table, column, values=default)["filter"]
        objects["general"] = [{"properties": {"filter": {"filter": chosen}}}]
    return Visual("slicer", x, y, w, 80, {"Values": [field_]}, title=title, filters=filters or [],
                  objects=objects)


PERIODE = col("dim_periode", "libelle")
CERCLE = col("dim_cercle", "cercle")
EPOQUE = col("dim_epoque", "nom")
CATALOGUE_ET_COEUR = flt("dim_cercle", "cercle", values=["Catalogue", "Cœur"])
COEUR = flt("dim_cercle", "cercle", values=["Cœur"])
DEPUIS_1995 = flt("dim_periode", "periode_id", gte=4)
SEGMENTS = flt("dim_segment", "segment", values=["Enfant", "Familial", "Initié", "Expert"])
VITRINE = flt("dim_jeu", "score_vitrine", gt=0.0)
MECANIQUES_SUIVIES = [
    "Roll / Spin and Move", "Open Drafting", "Tile Placement", "Cooperative Game", "Solo / Solitaire Game",
]


def pages() -> list[tuple[str, str, list[Visual], int]]:

    def line(x, y, w, h, measure, title, sub=None, series=CERCLE, cat=PERIODE, filters=(DEPUIS_1995,)):
        roles = {"Category": [cat], "Y": [mes(measure)]}
        if series:
            roles["Series"] = [series]
        return Visual("lineChart", x, y, w, h, roles, title=title, subtitle=sub, filters=list(filters))

    def par_epoque(x, y, w, h, measure, title, sub=None):
        """Catalogue et cœur côte à côte, époque par époque."""
        return Visual("clusteredColumnChart", x, y, w, h,
                      {"Category": [EPOQUE], "Series": [CERCLE], "Y": [mes(measure)]},
                      title=title, subtitle=sub, filters=[CATALOGUE_ET_COEUR])

    acte1 = [
        text(16, 16, 1248, 80, "40 ans de jeux de société en France",
             "Cinq époques, du Monopoly à Harmonies. La dernière, depuis 2023, est encore provisoire : "
             "elle n'a que trois ans de recul."),
        Visual("stackedAreaChart", 16, 110, 1248, 330,
               {"Category": [col("dim_annee", "annee")], "Series": [EPOQUE], "Y": [mes("Jeux")]},
               title="Jeux publiés en français chaque année",
               subtitle="Jeux documentés sur BoardGameGeek, à leur première édition française. "
                        "Ce n'est pas la taille du marché.",
               filters=[flt("dim_annee", "annee", gte=1970, lte=2026)]),
        Visual("multiRowCard", 16, 456, 1248, 528,
               {"Values": [EPOQUE, col("dim_epoque", "annees"), col("dim_epoque", "jeux_typiques"),
                           col("dim_epoque", "pourquoi"), mes("Part coopératifs"),
                           mes("Part jouables en solo"), mes("Part financés en ligne")]},
               title="Les cinq époques",
               subtitle="Chiffres : les jeux primés ou entrés dans les meilleures ventes",
               filters=[COEUR]),
    ]

    depuis_2005 = flt("dim_epoque", "epoque_id", gte=3)
    acte2 = [
        text(16, 16, 1248, 90, "Ce qui a changé depuis 2023",
             "La boîte et le prix se comparent sur les meilleures ventes Philibert, la seule source qui "
             "couvre les deux dernières époques de la même façon (depuis 2011). Pour les dés, en bleu tout "
             "ce qui sort en français, en orange les jeux primés ou bien vendus."),
        Visual("clusteredColumnChart", 16, 120, 620, 290,
               {"Category": [EPOQUE], "Y": [mes("Volume de boîte médian (meilleures ventes)")]},
               title="La boîte des meilleures ventes", subtitle="Volume médian, en litres",
               filters=[depuis_2005]),
        Visual("lineChart", 652, 120, 612, 290,
               {"Category": [col("dim_annee", "annee")], "Y": [mes("Prix médian des meilleures ventes")]},
               title="Le prix des meilleures ventes",
               subtitle="Prix public médian, en euros 2025 (inflation déduite). Peu de captures certaines "
                        "années.",
               filters=[flt("dim_annee", "annee", gte=2011, lte=2026)]),
        par_epoque(16, 420, 620, 290, "Part avec dés", "Les dés", "Part des jeux où l'on lance des dés"),
        par_epoque(652, 420, 612, 290, "Part lancer et déplacer", "Lance le dé, avance ton pion",
                   "Part des jeux « lancer et déplacer » (Monopoly, La Bonne Paye)"),
    ]

    couleur = {"solid": {"color": {"expr": mes("Couleur de palette")}}}
    acte3 = [
        text(16, 16, 1248, 110, "Ce qui date de 2015",
             "Le coopératif, le solo et les couvertures claires sont arrivés avec les grosses boîtes, et "
             "sont restés. Sur 125 couvertures (25 par époque), la luminosité passe de 58 % à 68 % en "
             "2015, puis 70 % depuis 2023. L'intensité des couleurs, elle, ne change pas nettement.\n"
             "Les illustrations, les dorures, le carton ne se mesurent pas : le mur des couvertures en bas "
             "de page les montre."),
        par_epoque(16, 140, 620, 290, "Part coopératifs", "Les jeux coopératifs",
                   "Part des jeux coopératifs"),
        par_epoque(652, 140, 612, 290, "Part jouables en solo", "Les jeux jouables seul",
                   "Part des jeux avec un mode solo"),
        Visual("pivotTable", 16, 446, 780, 300,
               {"Rows": [EPOQUE], "Columns": [col("ref_palette_epoque", "rang")],
                "Values": [mes("Part de la palette")]},
               title="La palette de chaque époque",
               subtitle="Les six couleurs dominantes des 25 couvertures, de la plus présente "
                        "à la moins présente",
               objects={
                   "values": [{"properties": {"backColor": couleur, "fontColor": couleur},
                               "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}],
                                            "metadata": "Mesures.Part de la palette"}}],
                   "subTotals": [{"properties": {"rowSubtotals": lit(False), "columnSubtotals": lit(False)}}],
               }),
        Visual("clusteredColumnChart", 812, 446, 452, 300,
               {"Category": [EPOQUE], "Y": [mes("Luminosité médiane des couvertures")]},
               title="Des couvertures plus claires", subtitle="Luminosité médiane des couvertures"),
        Visual("pivotTable", 16, 762, 1248, 528,
               {"Rows": [EPOQUE], "Columns": [col("fait_couverture", "rang")], "Values": [mes("Couverture")]},
               title="Le mur des couvertures",
               subtitle="Les 25 jeux les plus visibles en France de chaque époque "
                        "(classiques pour la première)",
               filters=[flt("fait_couverture", "est_choix_perso", values=[False])],
               objects={
                   "grid": [{"properties": {"imageHeight": lit(90)}}],
                   "subTotals": [{"properties": {"rowSubtotals": lit(False), "columnSubtotals": lit(False)}}],
               }),
    ]

    acte4 = [
        text(16, 16, 1248, 90, "L'As d'Or, et Noël",
             "Le Jeu de l'année de l'As d'Or devient plus simple pendant que le prix Expert devient plus "
             "lourd ; depuis 2022, la catégorie Initié occupe le milieu. Et on cherche toujours un jeu en "
             "décembre, ce qui n'a sans doute pas changé depuis le Monopoly."),
        Visual("clusteredColumnChart", 16, 120, 1248, 290,
               {"Category": [EPOQUE], "Series": [col("dim_prix", "categorie")],
                "Y": [mes("Complexité médiane des primés")]},
               title="Le grand écart de l'As d'Or",
               subtitle="Complexité médiane des primés (1 simple, 5 expert), selon l'année du palmarès",
               filters=[flt("dim_prix", "prix_id",
                            values=["as_dor__jeu_de_l_annee", "as_dor__initie", "as_dor__expert"])]),
        Visual("clusteredColumnChart", 16, 420, 820, 290,
               {"Category": [col("dim_mois", "mois")], "Y": [mes("Jeux par mois de pic")]},
               title="Le mois où l'on cherche le plus un jeu sur Google",
               subtitle="Nombre de jeux dont l'intérêt culmine ce mois-là (1 = janvier, 12 = décembre)"),
        Visual("card", 852, 420, 412, 290, {"Values": [mes("Part pics de Noël")]},
               title="Pics d'intérêt entre novembre et janvier"),
    ]

    p3 = [
        text(16, 16, 640, 90, "Les mécaniques",
             "Ce qu'on fait pendant une partie. Le lancer de dés et déplacement disparaît, la draft et "
             "la coopération deviennent la norme."),
        slicer(670, 16, 190, col("Période A", "libelle"), "Période A (2010-14 par défaut)"),
        slicer(870, 16, 190, col("Période B", "libelle"), "Période B (2023-26 par défaut)"),
        Visual("slicer", 1070, 16, 194, 80, {"Values": [CERCLE]}, title="Cercle",
               objects={"data": [{"properties": {"mode": lit("Dropdown")}}]}),
        line(16, 120, 700, 590, "Part mécanique", "Cinq mécaniques sur 30 ans",
             "Part des jeux publiés en français qui l'utilisent",
             series=col("dim_mecanique", "nom_affiche"),
             filters=(DEPUIS_1995, flt("dim_mecanique", "nom_bgg", values=MECANIQUES_SUIVIES))),
        Visual("tableEx", 732, 120, 532, 590,
               {"Values": [col("dim_mecanique", "nom_affiche"), mes("Part mécanique (période A)"),
                           mes("Part mécanique (période B)"), mes("Évolution (points)")]},
               title="Ce qui monte et ce qui recule", subtitle="Trié par évolution, de la période A à la B",
               sort=(mes("Évolution (points)"), "Descending")),
    ]

    p6 = [
        text(16, 16, 640, 90, "La vitrine Society",
             "Quels jeux mettre en avant, et pourquoi. Score de vitrine = modernité × visibilité "
             "(moyenne géométrique), avec un bonus de fraîcheur."),
        slicer(670, 16, 290, col("dim_segment", "segment"), "Public (segment As d'Or)"),
        slicer(970, 16, 294, col("dim_mecanique", "nom_affiche"), "Mécanique"),
        Visual("scatterChart", 16, 120, 520, 590,
               {"Category": [col("dim_jeu", "nom_affiche")], "X": [mes("Score de modernité")],
                "Y": [mes("Score de visibilité")]},
               title="Modernité et visibilité", subtitle="En haut à droite : les candidats",
               filters=[VITRINE]),
        Visual("tableEx", 552, 120, 712, 590,
               {"Values": [col("dim_jeu", "nom_affiche"), col("dim_jeu", "annee_ref"),
                           mes("Score de vitrine"), mes("Score de modernité"), mes("Score de visibilité"),
                           mes("Score de fraîcheur"), mes("Raison vitrine")]},
               title="Les candidats", subtitle="Triés par score de vitrine",
               sort=(mes("Score de vitrine"), "Descending"), filters=[VITRINE]),
    ]

    p7 = [
        text(16, 16, 640, 90, "Fiche jeu",
             "Choisir un jeu : sa carte d'identité, ses scores et sa vie dans les recherches."),
        slicer(670, 16, 594, col("dim_jeu", "nom_affiche"), "Jeu",
               filters=[flt("dim_jeu", "a_edition_fr", values=[True])], single=True,
               default=["Harmonies"]),
        Visual("tableEx", 16, 120, 1248, 120,
               {"Values": [col("dim_jeu", "nom_affiche"), col("dim_jeu", "annee_sortie"),
                           col("dim_jeu", "annee_edition_fr"), col("dim_jeu", "editeurs_fr"),
                           col("dim_jeu", "duree_min"), col("dim_jeu", "joueurs_min"),
                           col("dim_jeu", "joueurs_max"), col("dim_jeu", "age_min"),
                           col("dim_jeu", "epoque_naissance"), col("dim_segment", "segment"),
                           col("dim_jeu", "taille_boite")]},
               title="Carte d'identité"),
        Visual("card", 16, 256, 300, 120, {"Values": [mes("Score de vitrine")]}, title="Score de vitrine"),
        Visual("card", 332, 256, 300, 120, {"Values": [mes("Score de modernité")]}, title="Modernité"),
        Visual("card", 648, 256, 300, 120, {"Values": [mes("Score de visibilité")]}, title="Visibilité"),
        Visual("card", 964, 256, 300, 120, {"Values": [mes("Semaines en meilleures ventes")]},
               title="Captures en meilleures ventes"),
        Visual("card", 16, 392, 1248, 90, {"Values": [mes("Raison vitrine")]},
               title="La phrase affichée dans Society"),
        line(16, 498, 1248, 210, "Indice Dixit", "Intérêt Google en France", series=None,
             cat=col("dim_mois", "mois_id"), filters=()),
    ]
    # (nom, titre de l'onglet, visuels, hauteur de page) : les trois temps du récit, puis les annexes.
    return [
        ("epoques", "Les époques", acte1, 1000),
        ("boite", "1. Ce qui a changé depuis 2023", acte2, 720),
        ("beau", "2. Ce qui date de 2015", acte3, 1306),
        ("cadeau", "3. L'As d'Or, et Noël", acte4, 720),
        ("vitrine", "Annexe : la vitrine Society", p6, 720),
        ("mecaniques", "Annexe : les mécaniques", p3, 720),
        ("fiche_jeu", "Annexe : fiche jeu", p7, 720),
    ]


def report(root: Path) -> list[Path]:
    rp = root / f"{NAME}.Report"
    d = rp / "definition"
    written = []
    _json(rp / "definition.pbir", {
        "$schema": f"{MS}/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0",
        "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}},
    })
    res = rp / "StaticResources" / "RegisteredResources"
    res.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(THEME, res / THEME.name)
    _json(d / "version.json", {"$schema": f"{MS}/item/report/definition/versionMetadata/1.0.0/schema.json",
                               "version": "2.0.0"})
    _json(d / "report.json", {
        "$schema": f"{MS}/item/report/definition/report/1.2.0/schema.json",
        "themeCollection": {"customTheme": {"name": THEME.name, "reportVersionAtImport": "5.55",
                                            "type": "RegisteredResources"}},
        "layoutOptimization": "None",
        "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources",
                              "items": [{"name": THEME.name, "path": THEME.name, "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True},
    })
    ps = pages()
    _json(d / "pages" / "pages.json", {
        "$schema": f"{MS}/item/report/definition/pagesMetadata/1.0.0/schema.json",
        "pageOrder": [p[0] for p in ps],
        "activePageName": ps[0][0],
    })
    for page, title, visuals, height in ps:
        pd_ = d / "pages" / page
        written.append(_json(pd_ / "page.json", {
            "$schema": f"{MS}/item/report/definition/page/1.3.0/schema.json",
            "name": page, "displayName": title, "width": 1280, "height": height,
            "displayOption": "FitToPage" if height <= 720 else "FitToWidth",
        }))
        for i, v in enumerate(visuals, 1):
            vj = visual_json(v, page, i)
            written.append(_json(pd_ / "visuals" / vj["name"] / "visual.json", vj))
    return written


def _json(path: Path, data: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def run(root: Path = OUT) -> None:
    gold = get_settings().data_dir / "lake" / "gold"
    for sub in (f"{NAME}.SemanticModel/definition/tables", f"{NAME}.Report/definition/pages"):
        shutil.rmtree(root / sub, ignore_errors=True)  # une table ou une page retirée disparaît
    tables = semantic_model(gold, root)
    files = report(root)
    _json(root / f"{NAME}.pbip", {
        "$schema": f"{MS}/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0",
        "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
        "settings": {"enableAutoRecovery": True},
    })
    logger.info("%d tables, %d mesures, %d relations, %d fichiers de rapport -> %s",
                len(tables), len(measures()), len(RELATIONSHIPS), len(files), root / f"{NAME}.pbip")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    run()
