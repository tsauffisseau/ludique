# Phase 5 : la construction (ELT)

> Comment les données passent des collecteurs au rapport. Le [modèle](04_modele_donnees.md) et le [dictionnaire](04b_dictionnaire.md) disent *quoi* construire ; ce document dit *comment*, et ce que la construction a appris.

## En bref

- **Un seul projet dbt, deux moteurs.** En local, duckdb lit des fichiers Parquet et écrit les tables finales en Parquet. Sur Databricks, le même code SQL lit les tables bronze et écrit des tables Delta. Seul le profil change.
- **Les 17 tables dbt sont identiques au prototype de la phase 4**, ligne à ligne et colonne par colonne. Une commande le vérifie à chaque exécution.
- **180 tests passent** : les 127 du dictionnaire, plus ceux des scores et des étapes intermédiaires.
- **Les trois scores de la vitrine sont calculés.** La définition de la modernité a changé en route, parce que la première version ne tenait pas sur les données. La vitrine a un bonus de fraîcheur continu (décision D2, section 5).
- **Le côté Databricks est écrit mais pas encore exécuté.** Le job PySpark, le bundle et le profil dbt sont prêts. Il faut un espace Databricks pour les lancer (section 6).

## 1. Le chemin des données

```mermaid
flowchart LR
    C[Collecteurs Python<br/>phase 2] --> L[landing<br/>7 fichiers Parquet]
    L -->|local| D[(duckdb)]
    L -->|--s3| S3[S3 ou volume<br/>Unity Catalog]
    S3 --> B[PySpark<br/>bronze Delta]
    B --> DB[(Databricks SQL)]
    D --> T[dbt<br/>staging → intermediate → marts]
    DB --> T
    T --> G[gold<br/>17 tables]
    G --> P[Power BI]
```

| Étape | Outil | Ce qu'elle fait | Où |
|---|---|---|---|
| Extract-Load | Python | Dépose les extractions brutes, sans règle métier | [landing.py](../src/bgg_pipeline/france/landing.py) |
| Bronze (cloud) | PySpark | Copie la zone d'atterrissage en tables Delta, avec le fichier source et l'heure de chargement | [bronze_ingest.py](../spark/bronze_ingest.py) |
| Transform | dbt | Toutes les règles : rapprochements fiables, années, scores, puis les 17 tables et leurs tests | [dbt/](../dbt) |
| Orchestration (cloud) | Bundle Databricks | Enchaîne bronze puis dbt dans un job | [databricks.yml](../databricks.yml) |

**La frontière entre Python et dbt.** Python extrait, dbt décide. La zone d'atterrissage garde donc *tous* les jeux cités par une source, même avec un rapprochement douteux : 78 fiches hors classement, quand le modèle n'en retient que 58. C'est dbt qui applique la règle de confiance. Il y a deux exceptions, qui relèvent de l'extraction : la lecture du XML de BGG, et la normalisation des titres de ventes (accents, ponctuation), qui donne une colonne `prefixe_connu` dont dbt tire la règle « extension ».

## 2. Lancer en local

```bash
pip install -e ".[elt]"                          # dbt-core + dbt-duckdb
python -m bgg_pipeline.france.elt                # landing + dbt build
python -m bgg_pipeline.france.elt --skip-landing --compare   # sans ré-extraire, avec la parité
```

Les tables finales arrivent dans `data/lake/gold/*.parquet` (3 Mo), prêtes pour Power BI. Tout reste local, comme le demande la licence BGG. Le build complet prend environ une minute.

## 3. Ce que contient le projet dbt

| Couche | Modèles | Rôle |
|---|---:|---|
| Seeds | 13 | Corrections humaines (rapprochements, rejets), références (époques, périodes, libellés des prix), vitrine Society |
| `staging` | 7 | Une vue par source : renommée en français, typée, les « 0 » de BGG passés à vide |
| `intermediate` | 13 | Les règles : liens fiables, éditions françaises, titre français, années, tendance des mécaniques, scores |
| `marts` | 17 | Le schéma en étoile du dictionnaire, en Parquet (local) ou Delta (Databricks) |

**Les époques sont maintenant un seed** ([epoques.csv](../seeds/epoques.csv)). Pour renommer « Le grand écart » ou déplacer une date, on modifie ce fichier, puis on relance : `dim_epoque`, `dim_annee` et `dim_jeu` suivent. C'est aussi par là que passera la détection de ruptures (H1).

**Les réglages des scores sont des variables** de [dbt_project.yml](../dbt/dbt_project.yml) : année de la norme actuelle, seuil des classiques, échelles des signaux. Ils sont commentés un par un.

**Quatre fonctions SQL diffèrent entre duckdb et Databricks** : éclater une liste d'éditeurs, joindre des valeurs triées, générer une suite d'entiers, couper une date au mois. Elles sont isolées dans [cross_db.sql](../dbt/macros/cross_db.sql), une version par moteur. Le reste du SQL est commun.

## 4. Parité avec le prototype

`python -m bgg_pipeline.france.parity` joint chaque table dbt à celle du prototype sur sa clé, puis compare chaque colonne.

| Résultat | |
|---|---|
| Tables identiques | **17 sur 17** |
| Lignes comparées | 31 843 jeux, 108 288 liens jeu-mécanique, 54 725 mois de recherches… |
| Écart toléré | un centième, pour l'arrondi : 2,785 donne 2,78 en pandas et 2,79 en SQL |

Pour arriver à 17 sur 17, j'ai corrigé trois écarts. À chaque fois, c'est la règle de dbt qui était la bonne, et j'ai aligné le prototype dessus :
- **19 jeux sans année de sortie connue** perdaient leur année d'édition française dans le prototype. Ils l'ont gardée, et entrent donc dans la frise (`fait_sortie_fr` : 10 298 jeux au lieu de 10 279).
- **Les éditeurs vides** valent maintenant « inconnu », au lieu d'un texte vide.
- **Les espaces en trop** dans les noms d'éditeurs sont retirés.

Il y a aussi un piège de dbt-duckdb, contourné : une table finale vide (la vitrine Society, tant que la liste n'est pas fournie) est écrite avec une ligne nulle, pour garder son schéma. Le lanceur réécrit ce fichier à zéro ligne, sinon Power BI compterait un jeu fantôme.

## 5. Les scores

### Modernité : la première définition ne tenait pas

La maquette proposait une **distance au profil médian** des jeux du cœur sortis depuis 2019. Calculée, elle donne Flip 7 à 23, Trio à 38 et Skyjo à 47 sur 100. Elle ne voit pas que ce sont les jeux qui percent. La cause, c'est le grand écart (H8) : depuis 2019, le cœur a deux pôles, les jeux coopératifs de 20 à 90 minutes d'un côté, les jeux de cartes légers de l'autre. Le profil médian tombe entre les deux, là où il y a peu de jeux.

J'ai testé une deuxième idée, **la ressemblance aux 10 jeux récents les plus proches**. Elle ne départage plus rien : Brass et Gloomhaven deviennent les jeux les plus modernes, et Mille Bornes passe devant Skyjo.

**La version retenue compare deux époques.** Pour chaque critère, on compare la part des jeux du cœur publiés depuis 2019 à celle des jeux publiés avant. Le poids d'une classe est le logarithme de ce rapport ([int_modernite_poids](../dbt/models/intermediate/int_modernite_poids.sql)). Le score additionne les poids des classes du jeu et passe le total dans une sigmoïde : 50 veut dire neutre, plus de 50 veut dire plutôt de l'époque actuelle.

| Ce qui signe l'époque actuelle | Poids | Ce qui signe le passé | Poids |
|---|---:|---|---:|
| Jeu en solo (30 % des récents, 8 % avant) | +1,35 | Moins de 8 ans | −0,58 |
| Déduction | +1,31 | 7 joueurs ou plus | −0,56 |
| Campagne et scénarios | +1,30 | Complexité sous 1,5 | −0,26 |
| Temps réel | +1,27 | Pas de solo | −0,27 |
| Coopération (30 % contre 10 %) | +1,07 | Pas de coopération | −0,25 |
| 10-11 ans | +0,46 | | |

La durée ne pèse presque rien : la part des jeux de 30 minutes ou moins est la même avant et après 2019 (49 % et 48 %).

**Le score tient hors de son échantillon.** Il est appris sur les 909 jeux du cœur. Sur tout le catalogue français (10 344 jeux, que le score n'a pas vus), la modernité moyenne monte d'époque en époque : 26 avant 2005, 32 de 2005 à 2018, 48 depuis 2019.

**Sa limite est aussi un résultat.** Flip 7 (11), Trio (15), Skyjo (11) et Dobble (8) ont une modernité basse : par leurs attributs, ce sont des jeux de la famille d'Uno. L'époque actuelle a donc deux visages, que les attributs ne réconcilient pas : *le jeu moderne* (coopératif, solo, déduction) et *le retour des jeux de cartes simples*, qui ressemblent aux classiques. C'est H3, qu'on ne voyait pas en phase 2 dans les mécaniques et qui apparaît ici dans les scores.

### Visibilité

Le plus fort de trois signaux français, chacun entre 0 et 1 :

| Signal | Calcul |
|---|---|
| Prix | Lauréat 1, prix spécial 0,8, nommé 0,6, recommandé 0,4 ; un prix allemand compte 0,6 fois un As d'Or ; le poids est divisé par deux tous les 8 ans |
| Ventes | Nombre de captures dans les meilleures ventes, en échelle logarithmique : 20 captures = 1, 4 captures = 0,53 |
| Recherches | Pic Google en indice Dixit, en échelle logarithmique : 250 (Dixit) = 1, 100 (Trio) = 0,83 |

L'échelle logarithmique évite que la moitié du cœur sature à 100 : en version linéaire, au moins 25 jeux étaient à 100, à égalité en tête.

### Vitrine

La vitrine est la moyenne géométrique de la modernité et de la visibilité, multipliée par un **bonus de fraîcheur** (décision D2, ci-dessous). Elle ne concerne que les jeux publiés en français depuis 2005 : avant, ce sont des classiques déjà connus. 765 jeux ont un score non nul. En tête : Civolution, Behind, Bomb Busters, Take Time, Mon puzzle aventure, Château Combo, Ark Nova, Faraway, Harmonies, Akropolis. Mysterium, premier avant le bonus, passe 15ᵉ.

La raison affichée est construite à partir des signaux les plus forts. Exemples :
- *« Jeu de l’époque actuelle : 20 minutes, coopératif, As d'Or 2021 »* (The Crew) ;
- *« En avance sur son époque : 42 minutes, coopératif, 14 fois dans les meilleures ventes »* (Mysterium) ;
- *« Valeur sûre : 30 minutes, 19 fois dans les meilleures ventes »* (Splendor).

### Le bonus de fraîcheur (décision D2, prise le 2026-12-01)

Trois options étaient sur la table : garder le score tel quel, ajouter un bonus de récence continu, ou faire deux vitrines. **Le bonus continu est retenu.** C'est l'esprit du bonus en escalier actuel de Society, sans les marches.

| | Calcul | Exemples |
|---|---|---|
| Fraîcheur | 100 l'année en cours, divisée par deux tous les 6 ans | 2026 : 100 · 2020 : 50 · 2014 : 25 |
| Bonus | vitrine × (0,6 + 0,4 × fraîcheur / 100) | un jeu de 2026 garde 100 % de son score, un jeu de 2015 71 %, un jeu de 2005 64 % |

Résultat : sur les 50 premiers de la vitrine, 46 sont sortis en français depuis 2019, 4 entre 2015 et 2018, aucun avant. Les deux réglages sont des variables dbt (`demi_vie_fraicheur_ans`, `poids_fraicheur`).

Ce que le bonus ne change pas : Flip 7, Trio et Skyjo restent loin (rangs 307 à 464). Ils sont récents, mais leur profil ressemble aux jeux de cartes d'avant : le bonus les aide autant que leurs voisins de 2023. C'est le constat de H3, et ils relèvent du segment « familial et ambiance » plutôt que de la vitrine.

## 6. Sur Databricks

Ce qui est prêt :
- le job PySpark d'ingestion bronze ([bronze_ingest.py](../spark/bronze_ingest.py)), avec deux contrôles avant écriture : une table vide ou une clé dupliquée arrête le job ;
- le bundle ([databricks.yml](../databricks.yml)) qui enchaîne bronze et dbt sur un SQL warehouse serverless ;
- le profil `databricks` de dbt ([profiles.yml](../dbt/profiles.yml)), sans secret : l'hôte, le chemin du warehouse et le jeton viennent de variables d'environnement.

Ce qui manque pour lancer :
1. **Un espace Databricks.** L'édition gratuite (Free Edition) suffit : serverless, Unity Catalog, SQL warehouse.
2. **Un catalogue `ludique`**, et la zone d'atterrissage à un endroit que Databricks lit. Le plus simple avec l'édition gratuite est un volume Unity Catalog :
   `databricks fs cp -r data/lake/landing dbfs:/Volumes/ludique/landing/fichiers`.
   Avec un compte AWS, ce serait un bucket S3 privé (`python -m bgg_pipeline.france.landing --s3`), déclaré comme *external location* dans Unity Catalog.
3. **Le déploiement** : `databricks bundle deploy --var landing_path=… --var warehouse_id=…`, puis `databricks bundle run ludique_elt`.

**Rien de ce côté n'a encore tourné** : ni Databricks ni Docker n'étaient disponibles sur ce poste. Les tests unitaires vérifient seulement que le job lit bien les 7 tables de la zone d'atterrissage. J'ai écrit le SQL pour les deux moteurs, mais seul duckdb l'a exécuté. Il faut s'attendre à quelques corrections au premier lancement.

**Licence BGG.** Sur S3 ou Databricks, les données restent dans un espace privé, non public, comme en local. Le rapport Power BI se partage en `.pbit` (le modèle sans les données).

## 7. Le rapport Power BI

```bash
python -m bgg_pipeline.france.elt          # les Parquet du gold
python -m bgg_pipeline.france.powerbi      # le projet powerbi/ludique.pbip
```

Puis ouvrir `powerbi/ludique.pbip` dans Power BI Desktop et cliquer sur **Actualiser**.

**Un projet PBIP plutôt qu'un `.pbix`.** Le rapport est un dossier de fichiers texte, versionnable dans Git comme le reste :
- le modèle sémantique est en TMDL : une table par fichier, les relations, les mesures DAX ;
- les pages et les visuels sont en JSON (format PBIR).

Le tout est **généré** par [powerbi.py](../src/bgg_pipeline/france/powerbi.py), à partir des Parquet (pour les types) et du [dictionnaire dbt](../dbt/models/marts/schema.yml) (pour les descriptions, qui apparaissent en info-bulle dans Power BI). Un changement fait dans Desktop doit être reporté dans le générateur, sinon la génération suivante l'écrase.

**Ce qui reste hors de Git :**
- `expressions.tmdl`, qui contient le chemin des Parquet sur la machine ;
- le dossier `.pbi/` de Desktop, dont le cache contient les données BGG.

| Contenu | Détail |
|---|---|
| 25 tables | les 22 tables du gold, deux copies de la table des périodes (comparer une période A à une période B) et une table de mesures |
| 24 relations | celles du [modèle](04_modele_donnees.md), plus les segments et les cercles. Les trois ponts (mécaniques, éditeurs, cercles) filtrent dans les deux sens. Le mois du pic d'intérêt est une relation inactive, activée par une seule mesure. |
| 44 mesures | en six dossiers : base, profil des jeux, beau, mécaniques, attention, vitrine |
| 7 pages | Les époques, puis 1. Ce qui a changé depuis 2023 (boîte et prix des meilleures ventes, dés), 2. Ce qui date de 2015 (coopératif, solo, palettes, mur des couvertures), 3. L'As d'Or, et Noël ; puis trois annexes : la vitrine Society, les mécaniques, la fiche jeu |

**Les cercles en légende.** Un jeu appartient à un ou plusieurs cercles : catalogue, cœur, primés, meilleures ventes (`dim_cercle`, `pont_jeu_cercle`). Mettre le cercle en légende d'une courbe donne directement une courbe par cercle, sans mesure par source.

**Le seuil de notes BGG** ne retire que des jeux du catalogue : un jeu du cœur reste toujours, quel que soit son nombre de notes.

**Ce qui est vérifié, et ce qui ne l'est pas :**
- Le JSON du rapport est validé contre les schémas officiels de Microsoft ([microsoft/json-schemas](https://github.com/microsoft/json-schemas)) : 53 fichiers, 0 erreur.
- Le TMDL est relu sans erreur par la bibliothèque TMDL fournie avec Power BI Desktop (25 tables, 24 relations, 44 mesures).
- Un test vérifie que chaque champ d'un visuel, d'une relation ou d'une mesure existe dans le dictionnaire.
- **L'affichage a été revu dans Desktop sur une version précédente** (médianes corrigées). La version du 2026-12-03 (pages refaites, boîte sur les meilleures ventes) n'y a pas encore été rouverte ; les couleurs de la palette et la hauteur des images du mur restent à vérifier.

## Ce qui reste dans la phase 5

- **Ouvrir le rapport dans Power BI Desktop**, corriger ce qui casse, reporter les retouches dans le générateur.
- **La couleur des couvertures (D3)** : le code est prêt ([couvertures.py](../src/bgg_pipeline/france/couvertures.py)), la collecte attend la relecture des conditions d'utilisation des images BGG.
- **Les décisions D4 et D5** : sixième époque à partir de 2023 et son nom (voir [H10](06_analyses.md)).
- **Le premier lancement sur Databricks**, quand un espace existe.
