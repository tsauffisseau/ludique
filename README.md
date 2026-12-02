# Les époques du jeu de société

**En quinze ans, la boîte de jeu de société a fondu de 60 %. Et les jeux n'ont jamais été aussi beaux.**

Ce projet raconte quarante ans de jeux de société en France, avec des données : cinq époques, puis trois histoires qui expliquent celle d'aujourd'hui. Il sert aussi à une application, [Society](#pourquoi-society), qui recommande des jeux et doit choisir lesquels mettre en avant.

![Jeux publiés en français chaque année, par époque](docs/img/readme_epoques.png)

## En bref

| Époque | Années | Jeu typique | Ce qui la marque |
|---|---|---|---|
| Les jeux de placard | jusqu'à 1994 | Monopoly | La grande surface, la pub télé de Noël, le hasard des dés |
| La vague allemande | 1995-2004 | Catan | Moins de hasard, plus de choix, des parties d'une demi-heure |
| Les jeux passerelles | 2005-2014 | Dixit | Des jeux faciles à expliquer, pour faire entrer tout le monde |
| Les grosses boîtes | 2015-2022 | Scythe | Financement en ligne, figurines, matériel à profusion |
| **Les beaux petits jeux** | depuis 2023 | Harmonies | Petite boîte, belle direction artistique, jeu offert |

La dernière frontière, 2023, n'est pas une intuition : elle a été testée sur les données (voir [H10](docs/06_analyses.md)).

## Trois histoires

### 1. La boîte a fondu, et on joue autrement

![Volume médian de la boîte par époque](docs/img/readme_boite.png)

- La boîte médiane des jeux que le public choisit passe de **4,8 L** (2005-2014) à **1,9 L** (depuis 2023). Une boîte de Scythe contient dix boîtes de Faraway.
- On ne lance plus un dé pour avancer un pion : **23 %** des jeux avant 1995, **1 %** depuis 2023.
- On joue ensemble : de **2 %** à **27 %** de jeux coopératifs parmi ceux qui percent.
- Le marché se coupe en deux. Le Jeu de l'année de l'As d'Or s'allège (complexité 1,9 → 1,3), l'Expert s'alourdit (2,8 → 3,75). Depuis 2022, la catégorie Initié occupe le milieu.

### 2. L'ère du beau

![Palette des couvertures par époque](docs/img/readme_palettes.png)

J'ai mesuré 125 couvertures, 25 par époque. Elles ont été choisies par le public, pas par moi : ce sont les plus visibles en France, et pour la première époque des classiques des placards.

Les boîtes ne sont pas devenues plus criardes : elles sont devenues **plus lumineuses** (58 % → 70 % de luminosité médiane). Depuis 2015, un blanc cassé couvre environ 16 % de leur surface.

Le reste du beau ne se mesure pas en pixels : la direction artistique, les illustrations, les dorures, la qualité du carton. Le rapport le montre autrement, avec un mur des 125 couvertures rangées par époque.

### 3. Le jeu se cadeaute

- **76 %** des pics de recherche Google pour un jeu de société tombent entre novembre et janvier.
- Le jeu qui se vend coûte **21 €** en 2025, contre 32 € en 2015-2016, en euros constants.
- Le litre de boîte, lui, coûte plus cher : 10 €/L pour les grosses boîtes, 14,50 €/L aujourd'hui. On paie l'objet, pas le carton.

## La méthode : la France choisit les jeux, BoardGameGeek les décrit

BoardGameGeek (BGG) est la base mondiale de référence, mais ses notes reflètent le goût de passionnés surtout américains. **Elles ne servent jamais à juger un jeu ici.** BGG apporte seulement des faits : durée, âge, mécaniques, éditions françaises, dimensions des boîtes.

Les jeux qui comptent sont choisis par quatre sources françaises :

| Source | Ce qu'elle apporte |
|---|---|
| Palmarès de l'As d'Or (et des prix allemands, pour comparer) | Les jeux distingués par un jury, de 1988 à 2026 |
| Meilleures ventes Philibert, archivées par la Wayback Machine | Les jeux qui se vendent, et leur prix, de 2011 à 2026 |
| Google Trends France | L'intérêt du public, mois par mois |
| Éditions françaises recensées sur BGG | Le catalogue : environ 10 300 jeux publiés en français |

L'année qui compte est celle de la **première édition française**, pas la sortie mondiale. Les prix sont corrigés de l'inflation avec l'indice INSEE.

## Comment c'est construit

```mermaid
flowchart LR
    A[Sources françaises<br>et API BGG] --> B[Python<br>collecte]
    B --> C[Zone d'atterrissage<br>Parquet]
    C --> D[dbt<br>49 modèles, 156 tests]
    D --> E[Gold<br>22 tables Parquet]
    E --> F[Power BI<br>projet PBIP généré]
    C -.-> G[PySpark sur Databricks<br>tables Delta bronze]
    G -.-> D
```

- **ELT** : Python dépose les extractions brutes, sans règle métier. dbt applique toutes les règles (rapprochements, années, scores) et les teste. En local, il tourne sur duckdb ; le même projet tourne sur Databricks en changeant de profil.
- **Parité** : les 17 tables du modèle d'origine sont comparées ligne à ligne à un prototype pandas écrit avant dbt. Elles sont identiques.
- **Power BI** : le modèle sémantique (TMDL) et les pages (PBIR) sont générés par du code, à partir du dictionnaire dbt. Ils sont donc versionnés dans Git comme le reste.
- **Statistiques** : la frontière de 2023 est testée par écart à la tendance, avec un intervalle de confiance par rééchantillonnage.
- **Databricks** : un job PySpark d'ingestion et un bundle sont prêts ([databricks.yml](databricks.yml)), mais n'ont pas encore été lancés.

## Lancer le projet

```bash
pip install -e ".[elt]"
python -m bgg_pipeline.france.elt --compare     # landing -> dbt -> gold, et contrôle de parité
python -m bgg_pipeline.france.ruptures          # tests de rupture (H10)
python -m bgg_pipeline.france.couvertures --liste        # l'échantillon de couvertures
python -m bgg_pipeline.france.couvertures --telecharger  # les images (Society, sinon BGG)
python -m bgg_pipeline.france.couvertures --dossier      # couleur, lumière, palettes
python -m bgg_pipeline.france.powerbi           # puis ouvrir powerbi/ludique.pbip
```

Les données brutes ne sont pas dans le dépôt : la licence de BGG est non commerciale et interdit de les redistribuer. Il faut les collecter avec les scripts de `src/bgg_pipeline/france/` et un jeton de l'API BGG dans `.env`. Les couvertures restent aussi en local.

## Ce que les données ne disent pas

- **Le volume de sorties n'est pas la taille du marché.** C'est le nombre de jeux documentés sur BGG, qui oublie beaucoup de jeux pour enfants et de grande surface.
- **Le beau ne se mesure pas.** La lumière et la couleur mesurent un style ; la qualité de l'objet se voit, elle ne se compte pas.
- **Le plaisir de jouer non plus.** On montre ce que le public choisit (prix, ventes, recherches), pas ce qu'il ressent.
- **Les années récentes manquent de recul** : 2023-2026 compte 168 jeux choisis par le public, et les étiquettes BGG arrivent parfois en retard.
- **Les prix viennent d'une seule enseigne**, avec des captures irrégulières selon les années.

## Pourquoi Society

Society est une application de recommandation de jeux de société que je construis. Sa vitrine mettait en avant des jeux avec une règle arbitraire, et un Cluedo y faisait bizarre : un classique que tout le monde a déjà, qui ne ressemble pas aux jeux d'aujourd'hui.

Ce projet lui donne un **score de vitrine explicable**. Il combine trois éléments :
- la modernité : à quel point un jeu ressemble à ceux qui percent depuis 2019 ;
- la visibilité en France ;
- un bonus de fraîcheur.

Chaque jeu reçoit aussi une phrase, par exemple « Jeu de l'époque actuelle : 20 minutes, coopératif, As d'Or 2021 ».

Les jeux sont devenus beaux. Les outils pour les choisir doivent être à leur hauteur.

## La documentation

| Document | Contenu |
|---|---|
| [Reprendre le projet](docs/00_reprise_du_projet.md) | L'idée, le pourquoi, la méthode, les résultats, la conclusion |
| [Note de cadrage](docs/01_note_de_cadrage.md) | La question, les sources, les hypothèses |
| [Profilage des sources](docs/02_profilage_sources.md) ([ventes](docs/02b_profilage_ventes.md), [catalogue](docs/02c_cercle_elargi.md)) | Ce que chaque source contient vraiment |
| [Maquette](docs/03_maquette_rapport.md) et [cible du rapport](docs/03b_cible_rapport.md) | Le rapport visé, et le rapport Gemini confronté aux données |
| [Modèle de données](docs/04_modele_donnees.md) et [dictionnaire](docs/04b_dictionnaire.md) | Le schéma en étoile, ses choix et ses tests |
| [Construction](docs/05_construction.md) | L'ELT, les scores, Databricks, Power BI |
| [Analyses](docs/06_analyses.md) | H10, les prix, la couleur des couvertures |

## Organisation du dépôt

```
src/bgg_pipeline/france/   collecte, zone d'atterrissage, tests de rupture, couvertures, Power BI
dbt/                       staging, intermediate, marts, macros (duckdb et Databricks)
seeds/                     palmarès, rapprochements corrigés à la main, époques, indice INSEE
spark/                     ingestion bronze sur Databricks
powerbi/                   projet Power BI (PBIP) généré
docs/                      la documentation ci-dessus, et les figures
tests/                     tests pytest
```

Le dépôt a commencé comme une analyse du marché mondial des jeux sur BGG : pipeline PostgreSQL, segmentation et tableau de bord Streamlit. Ce code reste dans `src/bgg_pipeline/`, `sql/` et `dashboard/`.

---

Données de [BoardGameGeek](https://boardgamegeek.com), utilisées selon les [conditions de l'API XML](https://boardgamegeek.com/xmlapi/termsofuse) pour un projet non commercial. Powered by BGG ; ce projet n'est pas affilié à BoardGameGeek. Palmarès issus de Wikipédia (CC BY-SA 4.0). Indice des prix : INSEE.
