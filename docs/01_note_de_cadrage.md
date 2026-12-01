# Note de cadrage : les époques du jeu de société

> Phase 1 du projet : le recueil du besoin. Cette note fixe la question, le client, ce qu'on décide grâce à l'analyse et ce qu'on laisse de côté.
> Elle passe avant tout le reste : le choix des sources, la maquette du rapport, le schéma en étoile et le code.

## 1. Le point de départ

Petit, je jouais à La Bonne Paye, au Mastermind, au Uno et au Mille Bornes. Ces jeux sont toujours là, dans tous les placards.

Depuis quelques années, quelque chose a changé. Des jeux comme Trio, Harmonies ou Flip 7 sortent en masse. Ils sont beaux, s'expliquent en deux minutes et font rire autour de la table. Ce ne sont plus les « jeux de société » de notre enfance, et ce ne sont pas non plus les gros jeux experts des passionnés.

Je développe **Society**, une application qui recommande des jeux de société. Elle bute sur un problème précis :

> **Je ne peux pas tout mettre en vitrine.** Tout le monde connaît déjà les classiques. Certains jeux ont mal vieilli, d'autres sont moches. Je veux montrer les jeux de *maintenant*. Mais « de maintenant », ça veut dire quoi, et comment le décider autrement qu'au feeling ?

Aujourd'hui, Society tranche avec deux outils assez grossiers : une case `showcase` cochée à la main, et un bonus de récence en escalier (×1 depuis 2020, ×0,9 de 2015 à 2019, ×0,8 avant). Ça marche, mais c'est arbitraire et impossible à expliquer.

## 2. La question

**Qu'est-ce qui caractérise un jeu de société « moderne » aux yeux du public français, et comment cette définition a-t-elle changé au fil des époques ?**

Trois sous-questions :

1. **Les époques.** Peut-on découper l'histoire du jeu de société en périodes, à partir de la donnée et pas de l'intuition ? Qu'est-ce qui distingue chaque période ?
2. **Le présent.** Quel est le profil des jeux qui marchent en France depuis environ 2019 : durée, nombre de joueurs, mécaniques, thèmes, éditeurs ?
3. **La vitrine.** Pour un jeu donné, peut-on dire à quelle époque il appartient et s'il mérite d'être mis en avant, avec une raison lisible ?

### Ce qui existe déjà

Une étude universitaire est parue en juillet 2026 : *From Monopoly to Ark Nova: An Empirical and Cultural History of Modern Board Game Design (1930-2025)*, de Herrero, Rodríguez-Álvarez et leurs coauteurs (Universidad Europea Miguel de Cervantes et Université de Valladolid), dans la revue *Simulation & Gaming*. Elle découpe en six périodes 104 640 fiches BGG publiées de 1930 à 2025. D'après les comptes rendus ([BoardGameWire](https://boardgamewire.com/index.php/2026/07/17/solo-play-is-now-one-of-board-gamings-defining-mechanisms-analysis-of-104000-titles-finds/)) :

- le solo est la troisième mécanique des jeux sortis de 2020 à 2025, derrière les dés et la gestion de main ;
- la coopération entre dans le top 10 pour la première fois dans les années 2010 ;
- le lancer-et-déplacer, un jeu sur quatre des années 1930 à 1960, sort du top 10 en 2020-2025 ;
- le nombre de joueurs maximum médian reste à 4 sur toute la période ;
- la complexité et la durée augmentent légèrement ;
- les notes BGG montent, ce que les auteurs refusent de lire comme « les jeux sont meilleurs ».

Le texte intégral n'est pas en accès libre. Les noms et les dates des six périodes restent à lire dans l'article.

**Ce que ce projet fait de différent** :

| | L'étude de 2026 | Ce projet |
|---|---|---|
| Les jeux étudiés | Tout BGG, sans tri | La France choisit les jeux (prix, ventes, recherches) ; le catalogue en français sert à comparer |
| L'année | La sortie mondiale | La première édition française |
| Le succès | Notes BGG | Prix, ventes et recherches en France ; les notes BGG sont écartées |
| Les époques | Découpage historique posé à l'avance | Ruptures cherchées dans la donnée (H1) |
| Pour quoi faire | Une histoire du design | Une décision : la vitrine de Society |

Les ordres de grandeur ne se comparent pas directement. L'étude compte la coopération dans 3,7 % des fiches de 2020-2025. Ce projet en trouve 19 % dans les jeux en français. L'étude compte toutes les fiches, la plupart obscures et sans aucune note. Ce projet ne compte que des jeux classés, et traduits.

## 3. Pour qui

| Utilisateur | Ce qu'il en fait | Priorité |
|---|---|---|
| **Society (la vitrine de l'app)** | Choisir les jeux mis en avant, et pouvoir dire pourquoi | Principal |
| Un créateur ou un éditeur | Voir si son projet est dans son époque, et ce qui monte ou s'essouffle | Secondaire |
| Le grand public (contenu Instagram et LinkedIn) | « Les époques du jeu de société », « Deviner le futur du jeu de société » | Retombée |

## 4. Ce que l'analyse doit permettre de décider

- **D1.** Quels critères placent un jeu dans la vitrine de Society, avec quels seuils ?
- **D2.** Par quoi remplacer le bonus de récence en escalier : un score de modernité qu'on peut expliquer ?
- **D3.** Quels jeux récents, pourtant visibles en France, manquent au catalogue de Society ?
- **D4.** Pour un créateur, quelles caractéristiques sont devenues la norme aujourd'hui, et lesquelles sont en recul ?

## 5. Hors périmètre

| Écarté | Pourquoi |
|---|---|
| La rentabilité d'un jeu | Il n'existe ni données de ventes ni données de coûts accessibles. On mesure si un jeu trouve son public, pas s'il rapporte. |
| Les notes BGG comme mesure de qualité | Elles reflètent le goût des membres de BGG, surtout des Américains passionnés de gros jeux. Quelqu'un qui joue aux Aventuriers du Rail chaque semaine et ne connaît pas Skyjo ne dit rien du public français. Les notes restent disponibles, mais elles ne servent qu'à comparer, jamais de référence. |
| MyLudo | Pas d'API, et les conditions d'utilisation interdisent l'extraction. Dommage : c'est la base la plus française. |
| Le scraping d'Instagram et la veille quotidienne par IA | Pas d'accès légal stable, et un coût disproportionné à ce stade. |
| Les données de l'app Society | 100 inscrits, et l'app n'est pas encore sur les stores. Le volume est trop faible pour peser. |

## 6. Le principe : la France choisit les jeux, BGG les décrit

C'est la décision structurante du projet.

```mermaid
flowchart LR
    subgraph FR["Sources françaises : QUELS jeux comptent"]
        A[Prix<br/>As d'Or, Spiel des Jahres]
        V[Meilleures ventes<br/>enseignes françaises]
        T[Recherches<br/>Google Trends France]
    end
    FR --> R{{"Rapprochement<br/>nom français vers identifiant BGG"}}
    R --> U[Univers France]
    B[BGG : COMMENT sont ces jeux<br/>année, durée, joueurs, mécaniques,<br/>auteurs, éditeurs, éditions par langue] --> U
    U --> E[Époques, profils, score de vitrine]
```

On ne demande pas à BGG ce qui plaît. On lui demande seulement de décrire les jeux que les sources françaises ont désignés.

Toutes les données BGG ne se valent pas pour autant :

| Fiable (un fait) | À manier avec prudence (un vote de la communauté BGG) |
|---|---|
| Année, durée, nombre de joueurs, âge minimum | Complexité (*weight*) : un vote, tiré vers le haut par les joueurs experts |
| Auteurs, éditeurs | Mécaniques et catégories : saisies par les membres, souvent incomplètes sur les petits jeux |
| **Éditions par langue** (`versions=1`) : édition française, éditeur français, nombre de langues | Note moyenne, classement |

### Deux cercles de jeux

- **Le cœur** : les jeux que le public français a vus, c'est-à-dire primés, présents dans les meilleures ventes, ou ayant un volume de recherche notable en France.
- **L'élargi** : tous les jeux qui ont une édition française sur BGG, qu'ils aient marché ou non.

Comparer les deux cercles est en soi un résultat : parmi tout ce qui sort en français, qu'est-ce qui perce ?

### L'année qui compte

L'année BGG est celle de la première sortie, quel que soit le pays. Pour le public français, l'année de référence sera **celle de l'édition française** quand elle est connue (BGG la donne pour chaque version).

## 7. Les sources candidates

À profiler en phase 2 : volume, couverture, qualité, et ce que chaque source rapporte vraiment.

| Source | Ce qu'elle apporte | Historique | Accès | Risque principal |
|---|---|---|---|---|
| **BGG XML API** (`thing` + `versions`) | Les attributs, les éditions par langue | Toute la base | Token déjà en place | Usage non commercial uniquement |
| **As d'Or** (Festival international des jeux de Cannes) | Le goût grand public en France, catégorie par catégorie | Depuis 1988 | Saisie manuelle, une centaine de lignes | Les catégories ont changé au fil des ans |
| **Spiel des Jahres**, Kennerspiel, Kinderspiel | Le prescripteur européen, qui influence les éditions françaises | Depuis 1979 | Saisie manuelle | Prix allemand, pas français |
| **Meilleures ventes** (Philibert, Cultura, Fnac, Amazon.fr…) | L'indicateur le plus proche des ventes réelles | Aucun : il commence le jour où on capture. Rattrapage partiel possible via la Wayback Machine, à tester | Capture hebdomadaire de pages publiques | Conditions d'utilisation à vérifier enseigne par enseigne |
| **Google Trends France** | L'intérêt du public dans le temps : les pics et la durée de vie d'un jeu | Depuis 2004 | API non officielle, quotas | Indice relatif (0 à 100) et noms ambigus (« Trio », « Harmonies ») |
| *Plus tard* : Board Game Arena, Ulule, Tric Trac | Ce qu'on joue en ligne, le financement participatif français, la communauté française | Variable | À étudier | À étudier |

**Le point dur : le rapprochement.** Passer de « Les Aventuriers du Rail » ou « Skyjo » au bon identifiant BGG, sans tomber sur une extension ni sur un homonyme. La pipeline de Society le fait déjà avec relecture humaine. On reprend la même méthode : recherche automatique, puis validation d'un fichier de correspondances versionné.

## 8. Les hypothèses à tester

Ce sont des hypothèses, pas des conclusions. Le projet doit pouvoir les casser.

| # | Hypothèse | Comment la tester |
|---|---|---|
| H1 | Les époques existent et se voient dans la donnée : jeux de masse, vague allemande (Catan, Carcassonne), jeux d'initiation (Dixit, 7 Wonders), Kickstarter et gros jeux, puis un « néo-familial » depuis 2019 à 2022 | Profil moyen des jeux du cœur par année, puis regroupement automatique (clustering, détection de ruptures). Les dates de rupture doivent sortir de la donnée. |
| H2 | Depuis 2019, les jeux qui percent en France sont plus courts, plus accessibles et jouables à plus de joueurs | Évolution de la durée médiane, de l'âge minimum et du nombre de joueurs maximum dans le cœur |
| H3 | Les jeux de cartes simples font leur retour : plis, stop ou encore, petites boîtes | Dynamique de chaque mécanique dans les sorties du cœur (part sur 3 ans contre part sur les 5 ans d'avant) |
| H4 | Les jeux récents vivent moins longtemps dans l'attention du public (effet réseaux sociaux) | Demi-vie de l'intérêt Google Trends après le pic, par génération de jeux |
| H5 | Ce que prime ou achète le public français s'éloigne de ce que note BGG | Écart de rang entre les jeux du cœur et le classement BGG, par année |
| H6 | « Beau » se mesure en partie | Exploratoire : couleur et saturation des couvertures, taille des boîtes (dimensions des éditions BGG), comparées d'une époque à l'autre |
| H7 | La coopération (ou le jeu d'équipe contre le jeu) est un marqueur de l'époque actuelle | Ajoutée après la phase 2 : presque absente des jeux primés avant 2005, un jeu sur trois depuis 2015. Confirmée sur le cercle élargi (6 % → 19 % du catalogue en français depuis 2010) |
| H8 | Le marché se polarise : le catalogue en français s'alourdit pendant que les jeux qui percent s'allègent | Ajoutée après le [cercle élargi](02c_cercle_elargi.md) : depuis 2010, complexité médiane du catalogue 1,87 → 2,16, des primés 1,69 → 1,41. Écart entre cercle élargi et cœur, par période. À tester avec plusieurs seuils de notes BGG (voir risques) |
| H9 | Le jeu en solo est un marqueur des années 2020 | Ajoutée après le cercle élargi : 3 % du catalogue en 2010-14, 22 % en 2023-26. Une étude mondiale de 2026 (voir section 2) le classe troisième mécanique de 2020-2025. Reste à savoir si le public français le choisit (cœur) ou s'il le subit (catalogue) |

## 9. Les indicateurs envisagés

À préciser lors de la maquette du rapport (phase 3).

- **Volume** : jeux sortis en français par année, cœur contre élargi, et taux de percée (part de l'élargi qui entre dans le cœur).
- **Profil** : durée médiane, part des jeux de 30 minutes ou moins, âge minimum médian, nombre de joueurs maximum.
- **Mécaniques et thèmes** : part dans les sorties, dynamique sur 3 ans, mécaniques montantes et descendantes.
- **Succès** : présence aux prix, semaines passées dans les meilleures ventes, pic et demi-vie des recherches.
- **Éditeurs et auteurs** : concentration des succès (part des 5 premiers), éditeurs français contre localisations.
- **Pour Society** : époque de chaque jeu, score de modernité, score de vitrine, avec la raison affichée (« jeu de l'époque actuelle, 20 minutes, primé en 2024 »).

## 10. Les risques et les biais connus

- **Pas de passé pour les ventes** : les meilleures ventes ne donnent que le présent. Les époques passées reposeront sur les prix et les recherches.
- **Google Trends** commence en 2004 et donne un indice relatif. Il faut un jeu étalon pour comparer des requêtes séparées, et désambiguïser les noms.
- **Effet de survie** : les vieux jeux encore vendus aujourd'hui sont les meilleurs de leur époque. On compare donc chaque jeu à sa génération.
- **Les prix ont leurs propres biais** : un jury, des catégories qui changent, une préférence pour certains éditeurs.
- **Conditions d'utilisation** : BGG en non commercial, et les pages des enseignes à vérifier avant toute capture.
- **Le seuil de notes du cercle élargi** : on ne lit que les jeux classés sur BGG (au moins 30 notes), ce qui favorise les jeux de passionnés. Chaque tendance du cercle élargi sera recalculée avec plusieurs seuils (30, 100, 500 notes) ; une tendance qui change de sens selon le seuil n'est pas publiée. Le seuil devient un paramètre du rapport, pas une constante cachée.

## 11. La suite

| Phase | Livrable | Statut |
|---|---|---|
| 1. Recueil du besoin | Cette note | Fait |
| 2. Choix et profilage des données | Un rapport par source : volume, couverture, qualité, ce qu'elle rapporte | Fait : [palmarès](02_profilage_sources.md), [ventes et Google Trends](02b_profilage_ventes.md), [cercle élargi](02c_cercle_elargi.md) |
| 3. Maquette du rapport BI | Les pages du rapport Power BI, dessinées avant d'être construites | Fait : [maquette](03_maquette_rapport.md) |
| 4. Modèle de données | Schéma en étoile et dictionnaire des colonnes | Fait : [modèle](04_modele_donnees.md), [dictionnaire](04b_dictionnaire.md) |
| 5. Construction | ELT (Databricks, PySpark, dbt), Parquet sur S3, mesures DAX, Power BI | En cours : [ELT et scores](05_construction.md) faits en local ; Power BI et Databricks à venir |
| 6. Restitution | README en français, publications Instagram et LinkedIn | À faire |

## 12. Questions encore ouvertes

- Quelles enseignes retenir pour les meilleures ventes, selon ce que permettent leurs conditions d'utilisation ?
- Quel seuil de recherche Google pour dire qu'un jeu a été « vu par le public » ?
- L'époque d'un jeu : la date de sa sortie française, ou son profil (un jeu de 2015 peut déjà être « moderne ») ? Probablement les deux : une époque de naissance et une distance au profil actuel.
- **Le nom des époques.** Les dates sortiront de la donnée (H1). Les noms suivants servent en attendant :

| Période (provisoire) | Nom de travail | Jeux typiques |
|---|---|---|
| Avant 1995 | Les jeux de placard | La Bonne Paye, Mille Bornes, Uno, Mastermind |
| 1995-2004 | La vague allemande | Catan, Carcassonne, Puerto Rico |
| 2005-2014 | Les jeux passerelles | Les Aventuriers du Rail, Dixit, Dobble, 7 Wonders |
| 2015-2018 | Les grosses boîtes | Jeux financés en ligne, localisés en masse |
| Depuis 2019 | **Le grand écart**, ou l'ère apéro | Skyjo, Trio, Flip 7, The Crew |

**Le grand écart** décrit le marché si H8 tient : un catalogue de plus en plus lourd, et des jeux de plus en plus légers qui percent. Si H8 ne résiste pas au test des seuils de notes, il ne reste que l'autre moitié de l'histoire, et le nom devient « l'ère apéro » : des jeux courts, en cartes, qui se jouent entre deux verres.
