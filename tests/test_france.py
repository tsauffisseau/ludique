"""Univers France : lecture des palmarès, rapprochement BGG, éditions françaises (sans réseau)."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd

from bgg_pipeline.france.awards import _as_dor_category, parse_as_dor, parse_sdj
from bgg_pipeline.france.editions import french_edition_summary, parse_versions
from bgg_pipeline.france.matching import name_similarity, query_variants, year_score
from bgg_pipeline.france.wikitable import clean, parse_tables

# --------------------------------------------------------------------------- wikitable


def test_clean_removes_wiki_markup():
    assert clean("'''''[[Abalone (jeu)|Abalone]]'''''") == "Abalone"
    assert clean("{{PersonZelle|Antoine|Bauza|fett=1}}") == "Antoine Bauza"
    assert clean("'''[[Intelli]]/[[Arxon]]''' <small>Neuauflage bei Jumbo</small>") == "Intelli/Arxon"
    assert clean("ab {{0}}7") == "ab 7"
    assert clean("[[Datei:Logo.jpg|15px|Kennerspiel]] Gewinner") == "Gewinner"


def test_rowspan_is_carried_down():
    text = """
{| class="wikitable"
! Jahr !! Spiel
|-
|rowspan="2"| '''2022''' || [[Cascadia]]
|-
| [[Scout (Spiel)|Scout]]
|}
"""
    (table,) = parse_tables(text)
    assert table.headers == ["Jahr", "Spiel"]
    assert [[clean(c) for c in row] for row in table.rows] == [["2022", "Cascadia"], ["2022", "Scout"]]


def test_pipe_inside_link_is_not_a_cell_separator():
    text = '{|\n! Jeu\n|-\n|style="x"| [[Akropolis (jeu)|Akropolis]]\n|}'
    (table,) = parse_tables(text)
    assert clean(table.rows[0][0]) == "Akropolis"


def test_references_are_dropped():
    text = "{|\n|+As d'Or 2023<ref>{{Lien web |titre=a|b}}</ref>\n! Jeu\n|-\n|Akropolis\n|}"
    (table,) = parse_tables(text)
    assert table.caption == "As d'Or 2023"


# --------------------------------------------------------------------------- palmarès

AS_DOR = """
== Éditions ==
=== Depuis 2022 ===
{| class="wikitable"
|+As d’Or – Jeu de l’année 2024
! Jeu
! Auteurs
! Illustrateurs
! Éditeurs
! Récompense
|-
|'''''Trio'''''
|Kaya Miyano
|Laura Michaud
|[[Cocktail Games]]
|As d’Or — Jeu de l’année
|-
|'''''Faraway'''''
|Johannes Goupy
|
|Catch Up Games
|As d’Or — Jeu de l’année Initié
|}
{| class="wikitable mw-collapsible"
|+Les autres jeux nommés en 2024
! Catégorie
! Jeu
! Auteurs
! Illustrateurs
! Éditeurs
|-
|As d’Or — Jeu de l’année
|'''''Perfect Words'''''
|Jean
|
|Tiki Éditions
|}
==== Composition des jurys ====
{| class="wikitable"
! Membre du jury !! 2024
|-
! scope="row" | Quelqu'un
| x
|}
"""


def test_parse_as_dor_winners_and_nominees():
    rows = {(r.title, r.status, r.category) for r in parse_as_dor(AS_DOR, "src")}
    assert rows == {
        ("Trio", "winner", "jeu_de_l_annee"),
        ("Faraway", "winner", "initie"),
        ("Perfect Words", "nominee", "jeu_de_l_annee"),
    }


def test_as_dor_category_mapping():
    assert _as_dor_category("Super As d’Or", 1995) == "jeu_de_l_annee"
    assert _as_dor_category("As d’Or — Jeu de l’année Expert", 2023) == "expert"
    assert _as_dor_category("As d’Or Jeu Junior", 1998) == "enfant"
    assert _as_dor_category("Prix du jury", 2010) == "prix_du_jury"
    assert _as_dor_category("As d’Or", 2003) == "as_dor_2003_2005"
    assert _as_dor_category("As d’Or Jeu de Stratégie", 1990) == "autre"


SDJ = """
{| class="wikitable sortable"
! Jahr !! Preis !! Spiel !! Autor !! Verlag !! Spieleranzahl !! Alter
|-
|rowspan="3"| '''2011''' ||style="text-align:center"| Gewinner || '''[[7 Wonders]]''' || {{PersonZelle|Antoine|Bauza|fett=1}} || '''[[Repos Production]]''' || '''2–7''' || '''ab 10'''
|-
| Nominierung || [[Strasbourg (Spiel)|Strasbourg]] || {{PersonZelle|Stefan|Feld}} || [[Pegasus Spiele]] || 3–5 || ab 12
|-
| Empfehlung || [[Freitag (Spiel)|Freitag]] || [[Friedemann Friese]] || [[2F]] || 1 || ab 10
|}
"""


def test_parse_sdj_statuses_and_facts():
    rows = parse_sdj(SDJ, "kennerspiel", "src")
    got = [(r.award_year, r.status, r.title, r.designers, r.players, r.min_age) for r in rows]
    assert got == [
        (2011, "winner", "7 Wonders", "Antoine Bauza", "2–7", 10),
        (2011, "nominee", "Strasbourg", "Stefan Feld", "3–5", 12),
        (2011, "recommended", "Freitag", "Friedemann Friese", "1", 10),
    ]


# --------------------------------------------------------------------------- rapprochement


def test_name_similarity_ignores_case_accents_and_articles():
    assert name_similarity("Les Aventuriers du Rail", "les aventuriers du rail") == 1.0
    assert name_similarity("Time’s Up !", "Time's Up!") == 1.0
    assert name_similarity("Andor", "Die Legenden von Andor") >= 0.85
    assert name_similarity("Trio", "Triomino") < 0.85


def test_year_score_prefers_recent_releases():
    assert year_score(2024, 2023) == 1.0
    assert year_score(2024, 2021) == 0.6  # édition française plus tardive
    assert year_score(2024, 1972) == 0.0  # homonyme ancien
    assert year_score(2024, None) == 0.3


def test_query_variants_strip_subtitles():
    assert query_variants("MicroMacro: Crime City") == ["MicroMacro: Crime City", "MicroMacro"]
    assert "Dorfromantik" in query_variants("Dorfromantik – Das Brettspiel")


# --------------------------------------------------------------------------- Google Trends


def test_trends_query_prefers_old_game_topic():
    from bgg_pipeline.france.trends import choose_query

    sugg = [
        {"title": "Madhuri Dixit", "type": "Actrice", "mid": "/m/01wttr1"},
        {"title": "Dixit", "type": "Jeu", "mid": "/m/0cn_gq3"},
    ]
    assert choose_query("Dixit", sugg)["query"] == "/m/0cn_gq3"


def test_trends_query_avoids_recent_topics_and_flags_ambiguity():
    from bgg_pipeline.france.trends import choose_query

    # Sujet récent (/g/) : pas d'historique -> on garde le terme exact
    skyjo = [{"title": "Magilano Skyjo", "type": "Jeu de cartes", "mid": "/g/11ybl7n6xz"}]
    assert choose_query("Skyjo", skyjo) | {"suggestions": ""} == {
        "strategy": "term",
        "query": "Skyjo",
        "query_label": "Skyjo",
        "ambiguous": False,
        "suggestions": "",
    }
    # « Trio » est d'abord un sujet général, « Odin » un dieu
    trio = [{"title": "Trio", "type": "Sujet", "mid": "/m/0b_stsk"}]
    assert choose_query("Trio", trio)["query"] == "Trio jeu"
    assert choose_query("Trio", trio)["ambiguous"]
    flip = [
        {"title": "JBL Flip 7", "type": "Enceinte sans fil", "mid": "/g/1"},
        {"title": "Flip 7", "type": "Jeu de société", "mid": "/g/2"},
    ]
    assert choose_query("Flip 7", flip)["query"] == "Flip 7 jeu"
    # Un sujet générique du même nom n'est pas un homonyme quand Google connaît aussi le jeu
    times_up = [
        {"title": "Time's Up! ", "type": "Jeu", "mid": "/g/3"},
        {"title": "Time's Up", "type": "Sujet", "mid": "/m/4"},
    ]
    assert choose_query("Time’s Up !", times_up)["query"] == "Time's Up"
    # Un studio de jeux vidéo n'est pas le jeu de société
    pandemic = [{"title": "Pandemic Studios", "type": "Développeur de jeux vidéo", "mid": "/m/5"}]
    assert choose_query("Pandemic", pandemic)["query"] == "Pandemic jeu"
    # Un homonyme typé (ville) rend le nom ambigu
    marrakech = [{"title": "Marrakech", "type": "Ville au Maroc", "mid": "/m/6"}]
    assert choose_query("Marrakech", marrakech)["strategy"] == "term_jeu"


# --------------------------------------------------------------------------- meilleures ventes


def test_bestseller_titles_are_cleaned():
    from bgg_pipeline.france.bestsellers import clean_title, product_kind

    assert clean_title("• Splendor VF") == "Splendor"
    assert clean_title("More about Rune Age VF") == "Rune Age"
    assert clean_title("Schotten Totten VF (Iello)") == "Schotten Totten"
    assert clean_title("Tahiti - Occasion") == "Tahiti"
    assert clean_title("Aventuriers du Rail - Asie (Les)") == "Les Aventuriers du Rail - Asie"
    assert clean_title("20-12-2011 : Petits meurtres et faits divers") == "Petits meurtres et faits divers"
    assert product_kind("Boîte de 36 Boosters Gatecrash") == "hors_jeu"
    assert product_kind("Pokémon EV09 - Coffret Dresseur d'Élite") == "hors_jeu"
    assert product_kind("Deck Protector Sleeves: Platinum") == "hors_jeu"
    assert product_kind("Sky Team - Extension") == "extension"
    assert product_kind("Harmonies") == "jeu"


def test_bestseller_page_rank_and_label_choice():
    from bgg_pipeline.france.bestsellers import parse_snapshot

    page = """
    <a href="https://www.philibertnet.com/fr/jeux/101-concept.html"><img></a>
    <a href="https://www.philibertnet.com/fr/jeux/101-concept.html">+ d'infos sur : Concept VF</a>
    <a href="/fr/jeux/102-patchwork.html" title="Patchwork">Plus d'infos</a>
    <a href="/fr/jeux/103-skyjo.html">Plus d'infos</a>
    <a href="/fr/jeux/101-concept.html">Concept</a>
    """
    rows = parse_snapshot(page)
    assert [(r["rank"], r["title"]) for r in rows] == [(1, "Concept"), (2, "Patchwork"), (3, "Skyjo")]


# --------------------------------------------------------------------------- éditions

THING = """<items><item type="boardgame" id="1"><versions>
<item type="boardgameversion" id="10"><name type="primary" value="French edition"/>
 <link type="boardgamepublisher" id="5" value="Cocktail Games"/><yearpublished value="2022"/>
 <width value="4"/><length value="6"/><depth value="1"/><link type="language" id="1" value="French"/></item>
<item type="boardgameversion" id="11"><name type="primary" value="Multilingual"/>
 <link type="boardgamepublisher" id="6" value="Kosmos"/><yearpublished value="2021"/>
 <link type="language" id="1" value="French"/><link type="language" id="2" value="German"/></item>
<item type="boardgameversion" id="12"><name type="primary" value="English"/>
 <yearpublished value="0"/><link type="language" id="3" value="English"/></item>
</versions></item></items>"""


def test_versions_and_french_summary():
    item = ET.fromstring(THING).find("item")
    versions = pd.DataFrame(parse_versions(item))
    assert len(versions) == 4  # grain : édition × langue
    assert versions.loc[versions.version_id == 10, "width_cm"].item() == 10.2
    assert versions.loc[versions.version_id == 12, "version_year"].isna().item()  # 0 -> inconnu

    (row,) = french_edition_summary(versions).to_dict("records")
    assert row["has_fr_edition"] and row["n_fr_versions"] == 2 and row["n_fr_only_versions"] == 1
    assert row["first_fr_year"] == 2021
    assert row["n_languages"] == 3
    assert row["fr_publishers"] == "Cocktail Games | Kosmos"
    assert row["fr_only_publishers"] == "Cocktail Games"  # Kosmos : édition multilingue


# --------------------------------------------------------------------------- schéma en étoile


def test_trusted_links_keeps_exact_medium_and_drops_rejects():
    from bgg_pipeline.france.bestsellers_profile import trusted_links

    links = pd.DataFrame(
        {
            "title": ["Odin", "Skyjo", "Faraway - Le Peuple du Dessous", "Heat", "Mystère"],
            "bgg_id": [406854, 204135, 385761, 157815, None],
            "confidence": ["high", "medium", "medium", "medium", "none"],
            "name_sim": [1.0, 1.0, 0.85, 1.0, None],
        }
    )
    # Heat : titre identique mais rejeté par seeds/bestseller_bgg_rejects.csv
    assert trusted_links(links)["title"].tolist() == ["Odin", "Skyjo"]


def test_star_checks_follow_the_dictionary():
    from bgg_pipeline.france.star import load_schema, run_checks

    schema = load_schema()
    # Toute relation pointe vers une table et une colonne du dictionnaire.
    for model in schema.values():
        for col in model["columns"]:
            for t in col.get("data_tests", []):
                if isinstance(t, dict) and "relationships" in t:
                    rel = t["relationships"]["arguments"]
                    target = schema[rel["to"].split("'")[1]]
                    assert rel["field"] in [c["name"] for c in target["columns"]]

    mini = {"dim_prix": schema["dim_prix"], "fait_prix": schema["fait_prix"]}
    prix = pd.DataFrame(
        {"prix_id": ["a", "a"], "prix": ["x", "x"], "categorie": ["c", "c"], "pays": ["France", "Suisse"]}
    )
    prix["public"] = "famille"
    checks = run_checks(
        {"dim_prix": prix, "fait_prix": pd.DataFrame(), "dim_jeu": pd.DataFrame()},
        {"dim_prix": mini["dim_prix"]},
    )
    failed = {(c.test, c.column): c.failures for c in checks if not c.ok}
    assert failed == {("unique", "prix_id"): 1, ("accepted_values", "pays"): 1}


# ---------------------------------------------------------------------------- phase 5 : ELT
def test_dbt_project_has_one_model_per_dictionary_table():
    from bgg_pipeline.config import PROJECT_ROOT
    from bgg_pipeline.france.star import load_schema

    marts = PROJECT_ROOT / "dbt" / "models" / "marts"
    assert {p.stem for p in marts.glob("*.sql")} == set(load_schema())


def test_bronze_job_reads_every_landing_table():
    import importlib.util

    from bgg_pipeline.config import PROJECT_ROOT
    from bgg_pipeline.france.landing import TABLES

    spec = importlib.util.spec_from_file_location("bronze", PROJECT_ROOT / "spark" / "bronze_ingest.py")
    bronze = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bronze)
    assert bronze.TABLES == TABLES
    assert bronze.source_path("s3://b/p/landing/", "bgg_jeux") == "s3://b/p/landing/bgg_jeux/"
    assert bronze.target_table("ludique", "bgg_jeux") == "ludique.bronze.bgg_jeux"


def test_prefix_known_flags_expansions_by_their_base_game():
    from bgg_pipeline.france.landing import prefix_known

    sales = pd.DataFrame(
        {
            "title": [
                "Les Aventuriers du Rail",
                "Les Aventuriers du Rail - Europe",
                "Dune : Imperium",
                "Trio",
            ],
            "kind": ["jeu", "jeu", "jeu", "jeu"],
        }
    )
    assert prefix_known(sales).tolist() == [False, True, False, False]


def test_parity_tolerates_rounding_but_not_missing_rows():
    from bgg_pipeline.france.parity import compare

    model = {"name": "t", "columns": [{"name": "k", "data_tests": ["unique"]}, {"name": "x"}]}
    proto = pd.DataFrame({"k": [1, 2, 3], "x": [2.78, 1.0, None]})
    same = compare("t", model, proto, pd.DataFrame({"k": [1, 2, 3], "x": [2.79, 1.0, None], "score": 1}))
    assert same.ok
    diff = compare("t", model, proto, pd.DataFrame({"k": [1, 2], "x": [2.78, 1.5]}))
    assert not diff.ok and diff.missing_keys == 1 and diff.columns == {"x": 1}


def test_empty_gold_tables_drops_the_null_row(tmp_path):
    import pyarrow as pa
    import pyarrow.parquet as pq

    from bgg_pipeline.france.elt import empty_gold_tables

    pq.write_table(
        pa.table({"jeu_id": pa.array([None], pa.int64()), "d": pa.array([None], pa.date32())}),
        tmp_path / "vide.parquet",
    )
    pq.write_table(pa.table({"jeu_id": [1]}), tmp_path / "plein.parquet")
    assert empty_gold_tables(tmp_path) == ["vide"]
    t = pq.read_table(tmp_path / "vide.parquet")
    assert t.num_rows == 0 and t.schema.field("d").type == pa.date32()
    assert pq.read_table(tmp_path / "plein.parquet").num_rows == 1


def test_cover_metrics_separate_airy_pastel_from_dark_dense():
    from PIL import Image

    from bgg_pipeline.france.couvertures import metrics

    airy = Image.new("RGB", (200, 150), (250, 250, 250))
    airy.paste((190, 225, 205), (60, 40, 140, 110))  # vert pastel sur fond blanc
    dark = Image.new("RGB", (200, 150), (20, 15, 40))
    dark.paste((150, 20, 20), (60, 40, 140, 110))  # rouge sombre
    a, d = metrics(airy), metrics(dark)
    assert a["part_claire"] > 0.5 > d["part_claire"]
    assert d["part_sombre"] > 0.5 > a["part_sombre"]
    assert a["part_pastel"] > 0.1 and d["part_pastel"] == 0
    assert a["luminosite_moy"] > d["luminosite_moy"]
    assert 0 <= d["teinte_dominante"] < 30  # rouge
    gray = metrics(Image.new("RGB", (64, 64), (128, 128, 128)))
    assert gray["colorfulness"] < 1 and np.isnan(gray["teinte_dominante"])


def test_trend_gap_sees_a_break_but_not_a_steady_trend():
    from bgg_pipeline.france.ruptures import trend_gap

    year = np.repeat(np.arange(2010, 2027), 40)
    steady = (year - 2010) * 2.0
    attendu, observe = trend_gap(year, steady, 2023, 2010)
    assert abs(observe - attendu) < 1e-6
    broken = steady - 15 * (year >= 2023)
    attendu, observe = trend_gap(year, broken, 2023, 2010)
    assert round(observe - attendu) == -15


def test_powerbi_report_only_uses_fields_that_exist():
    import re

    import yaml

    from bgg_pipeline.france import powerbi as pbi

    models = yaml.safe_load(pbi.SCHEMA.read_text(encoding="utf-8"))["models"]
    columns = {(m["name"], c["name"]) for m in models for c in m["columns"]}
    columns |= {(t, c) for t in ("Période A", "Période B") for c in ("periode_id", "libelle")}
    names = {x.name for x in pbi.measures()}

    def check(f):
        kind = next(iter(f))
        ref = (f[kind]["Expression"]["SourceRef"]["Entity"], f[kind]["Property"])
        assert (ref[1] in names) if kind == "Measure" else (ref in columns), ref

    for page in pbi.pages():
        for v in page[2]:
            for fields in v.roles.values():
                for f in fields:
                    check(f)
            for flt in v.filters:
                check(flt["field"])
    for many, one, *_ in pbi.RELATIONSHIPS:
        assert tuple(many.split(".")) in columns and tuple(one.split(".")) in columns
    for x in pbi.measures():
        for ref in re.findall(r"(?<![\w'\]])\[([^\]]+)\]", x.expr):
            assert ref in names, (x.name, ref)
        for table, column in re.findall(r"(\w+|'[^']+')\[([^\]]+)\]", x.expr):
            assert (table.strip("'"), column) in columns, (x.name, table, column)


def test_prices_are_read_per_product_block():
    from bgg_pipeline.france.bestsellers import parse_prices

    html_page = (
        '<a href="https://x/fr/jeux/101-skyjo.html">Skyjo</a> <s>19,90 €</s> 15,50 &euro; 0,00 €'
        '<a href="https://x/fr/jeux/202-trio.html">Trio</a> 11,90 €'
    )
    rows = {r["product_id"]: r for r in parse_prices(html_page)}
    assert rows[101]["prix_min"] == 15.5 and rows[101]["prix_max"] == 19.9 and rows[101]["nb_prix"] == 2
    assert rows[202]["prix_min"] == rows[202]["prix_max"] == 11.9


def test_palette_finds_the_dominant_colours():
    from PIL import Image

    from bgg_pipeline.france.couvertures import palette

    img = Image.new("RGB", (100, 100), (255, 0, 0))
    img.paste((0, 0, 255), (0, 0, 100, 25))  # un quart de bleu
    (first, share1), (second, share2) = palette(img, n=2)
    rgb = [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in (first, second)]
    assert rgb[0][0] > 200 and rgb[0][2] < 50 and abs(share1 - 0.75) < 0.05  # rouge, 3/4
    assert rgb[1][2] > 200 and rgb[1][0] < 50 and abs(share2 - 0.25) < 0.05  # bleu, 1/4


def test_transparent_background_is_not_read_as_black():
    from PIL import Image

    from bgg_pipeline.france.couvertures import metrics

    img = Image.new("RGBA", (100, 100), (0, 0, 0, 0))  # fond détouré
    img.paste((240, 200, 40, 255), (25, 25, 75, 75))  # boîte jaune au centre
    m = metrics(img)
    assert m["part_sombre"] < 0.05 and m["luminosite_moy"] > 0.8
