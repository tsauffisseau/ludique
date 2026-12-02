# Les époques du jeu de société

Je joue beaucoup, et je connais par cœur les jeux sortis ces trois dernières années. Ceux d'avant, beaucoup moins. J'avais pourtant l'impression qu'un jeu de 2025 ne ressemble plus à un jeu de 2018, et encore moins au Monopoly qu'on sortait du placard à Noël. J'ai voulu vérifier avec des données, en me limitant aux jeux publiés en France.

Ce dépôt contient la collecte, le modèle de données, les analyses et un rapport Power BI. Il sert aussi à Society, l'appli de recommandation de jeux que je développe (j'en parle en bas).

![Jeux publiés en français chaque année, par époque](docs/img/readme_epoques.png)

## Cinq époques

J'ai découpé quarante ans en cinq périodes, chacune avec un jeu qui la résume.

- **Jusqu'en 1994, les jeux de placard** (Monopoly). Achetés en grande surface, vus à la pub télé avant Noël, avec beaucoup de dés.
- **1995-2004, la vague allemande** (Catan). Moins de hasard, plus de choix, des parties d'une demi-heure.
- **2005-2014, les jeux passerelles** (Dixit). Des règles qui s'expliquent en deux minutes, pour jouer avec des gens qui ne jouent pas.
- **2015-2022, les grosses boîtes** (Scythe). Financement participatif, figurines, du matériel plein la table.
- **Depuis 2023, les beaux petits jeux** (Harmonies). Une petite boîte, une jolie couverture, un prix de cadeau.

Les quatre premières coupures sont des repères que les joueurs connaissent. La dernière est la mienne, et je l'ai testée : 2023 sort bien de la tendance des années précédentes sur plusieurs signaux, mais avec trois ans de recul seulement, je la considère comme provisoire ([le détail](docs/06_analyses.md)).

## Ce qui a changé depuis 2023

Les meilleures ventes de Philibert sont la seule source qui couvre les deux dernières époques de la même façon, alors c'est là que je compare.

![Volume médian de la boîte des meilleures ventes, par époque](docs/img/readme_boite.png)

La boîte a rétréci. Entre 2015 et 2022, le jeu médian du classement tenait dans 3,5 litres. Depuis 2023, il tient dans 1,1 litre, et presque un jeu sur deux se range dans une boîte de moins d'un litre, comme Odin ou Pixies. Les jeux primés rétrécissent aussi, mais beaucoup moins (de 4,1 à 3,4 litres).

Le prix a suivi. La meilleure vente médiane coûte 21 € en 2025, contre 32 € en 2015-2016, inflation déduite.

Les dés reculent. Un jeu sur cinq en utilisait à l'époque des grosses boîtes, un sur dix aujourd'hui. Et le vieux « lance le dé, avance ton pion » a presque disparu : un jeu sur cinq avant 1995, moins d'un sur cent maintenant.

Les figurines et le financement participatif reculent aussi, après avoir porté la période précédente.

## Ce qui date de 2015 et qui est resté

Une partie de ce que j'attribuais à « aujourd'hui » était déjà là en 2015.

Un jeu sur quatre est coopératif, contre 2 % à l'époque de Catan. Un sur quatre se joue aussi en solo. Les deux ont grimpé pendant l'époque des grosses boîtes, puis se sont stabilisés.

Pour les couvertures, j'ai mesuré 25 boîtes par époque (les plus visibles en France, et des classiques pour la première). Je m'attendais à des couleurs plus vives. Ce n'est pas ce que montrent les chiffres : l'intensité des couleurs ne change pas de façon nette. Les couvertures sont surtout devenues plus claires, à partir de 2015 (58 % de luminosité médiane avant, 68 à 70 % depuis).

![Couleurs dominantes de 25 couvertures par époque](docs/img/readme_palettes.png)

Ce qui rend un jeu beau aujourd'hui, c'est aussi la direction artistique, l'illustrateur, une dorure sur la boîte, un carton plus épais. Ça, je ne sais pas le mesurer. Dans le rapport, j'ai posé les 125 couvertures côte à côte, rangées par époque, et la différence se voit mieux qu'elle ne se compte.

## Deux autres choses que j'ai trouvées

L'As d'Or tire dans deux directions. Le Jeu de l'année est de plus en plus simple (complexité 1,9 sur 5 dans les premières années, 1,3 aujourd'hui), pendant que le prix Expert récompense des jeux de plus en plus lourds (de 2,8 à 3,75). Depuis 2022, une catégorie Initié occupe le milieu.

Et le jeu reste un cadeau de Noël : 76 % des pics de recherche Google pour un jeu tombent entre novembre et janvier. Ça, je doute que ça ait beaucoup changé depuis le Monopoly.

## D'où viennent les données

BoardGameGeek (BGG) est la grande base mondiale des jeux de société. Je m'en sers pour décrire les jeux : durée, âge, mécaniques, taille de la boîte, date de la première édition française. Je n'utilise jamais ses notes, qui reflètent surtout le goût de passionnés américains.

Pour savoir quels jeux ont compté en France, je prends trois sources françaises :

- le palmarès de l'As d'Or depuis 1988 (et les prix allemands, pour comparer) ;
- les meilleures ventes de Philibert de 2011 à 2026, retrouvées dans les archives de la Wayback Machine, avec leurs prix ;
- l'intérêt de recherche Google Trends en France, mois par mois.

Ça donne environ 900 jeux, sur les 10 300 publiés en français que BGG recense. Les prix sont corrigés de l'inflation avec l'indice de l'INSEE.

Attention, avant 2011 ces 900 jeux sont presque tous des jeux primés, et après 2011 surtout des meilleures ventes. Comparer les époques sur l'ensemble mélange donc le choix d'un jury et celui des acheteurs. C'est pour ça que la partie sur la boîte ne regarde que les meilleures ventes.

## Comment c'est construit

```mermaid
flowchart LR
    A[As d'Or, Philibert,<br>Google Trends, API BGG] --> B[Python<br>collecte]
    B --> C[Parquet brut]
    C --> D[dbt<br>49 modèles, 156 tests]
    D --> E[22 tables Parquet]
    E --> F[Power BI]
    C -.-> G[PySpark sur Databricks]
    G -.-> D
```

Python collecte et dépose les données telles quelles. Toutes les règles (rapprocher un nom de jeu d'une fiche BGG, choisir l'année, calculer les scores) sont dans dbt, qui tourne en local sur duckdb et peut tourner sur Databricks en changeant de profil. Avant dbt, j'avais tout écrit en pandas ; les deux versions produisent les mêmes tables, ligne à ligne.

Le rapport Power BI est lui aussi généré par du code (format PBIP), donc versionné dans Git comme le reste. L'ingestion PySpark et le bundle Databricks sont écrits ([databricks.yml](databricks.yml)) mais je ne les ai pas encore lancés.

## Lancer le projet

```bash
pip install -e ".[elt]"
python -m bgg_pipeline.france.elt --compare     # collecte déposée -> dbt -> tables finales, puis comparaison avec pandas
python -m bgg_pipeline.france.ruptures          # le test de la coupure de 2023
python -m bgg_pipeline.france.couvertures --liste        # l'échantillon de couvertures
python -m bgg_pipeline.france.couvertures --telecharger  # les images
python -m bgg_pipeline.france.couvertures --dossier      # couleurs, luminosité, palettes
python -m bgg_pipeline.france.powerbi           # puis ouvrir powerbi/ludique.pbip
```

Les données ne sont pas dans le dépôt : la licence de BGG interdit de les redistribuer. Il faut les collecter avec les scripts de `src/bgg_pipeline/france/` et un jeton de l'API BGG dans `.env`. Les images de couvertures restent aussi en local.

## Ce que je ne peux pas dire

Le nombre de jeux publiés n'est pas la taille du marché : BGG oublie beaucoup de jeux pour enfants et de grande surface. Les prix viennent d'une seule boutique, capturée plus ou moins souvent selon les années. Les couvertures sont celles des éditions actuelles, donc un Catan d'aujourd'hui et pas celui de 1995. Et 2023-2026, c'est seulement 168 jeux.

## Pourquoi Society

Society recommande des jeux de société, et sa page d'accueil doit en mettre quelques-uns en avant. Avec ma règle de départ, un Cluedo s'y retrouvait à côté des nouveautés, ce qui n'avait aucun sens pour quelqu'un qui cherche un jeu à acheter aujourd'hui.

Ce projet lui donne un score que je peux expliquer jeu par jeu. Il regarde si un jeu ressemble à ceux qui marchent depuis 2019, s'il est visible en France (prix, ventes, recherches), et s'il est récent. Chaque jeu mis en avant vient avec sa raison, par exemple « 20 minutes, coopératif, As d'Or 2021 ».

## Pour aller plus loin

- [Reprendre le projet](docs/00_reprise_du_projet.md), le résumé complet ;
- [Analyses](docs/06_analyses.md), pour la coupure de 2023, les prix et les couvertures ;
- [Construction](docs/05_construction.md), pour la partie technique.

Le reste de `docs/` garde les étapes intermédiaires (cadrage, profilage des sources, maquette, modèle de données). Le dépôt a commencé comme une analyse du marché mondial sur BGG, avec PostgreSQL et Streamlit ; ce code est toujours dans `src/bgg_pipeline/`, `sql/` et `dashboard/`.

---

Données de [BoardGameGeek](https://boardgamegeek.com), utilisées selon les [conditions de l'API XML](https://boardgamegeek.com/xmlapi/termsofuse) pour un projet non commercial. Powered by BGG ; ce projet n'est pas affilié à BoardGameGeek. Palmarès issus de Wikipédia (CC BY-SA 4.0). Indice des prix : INSEE.
