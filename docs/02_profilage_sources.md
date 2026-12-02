# Phase 2 : profilage des sources (1/2), les palmarès

> Suite de la [note de cadrage](01_note_de_cadrage.md). La question de cette phase : **que rapporte vraiment chaque source, une fois rapprochée de BGG ?**
> Ce premier volet traite la source la plus sûre, les prix. Google Trends et les meilleures ventes suivront dans le second volet.

## En bref

- **689 lignes de palmarès** (As d'Or, Spiel des Jahres, Kennerspiel, Kinderspiel, de 1979 à 2026) donnent **579 jeux distincts** retrouvés sur BGG. 193 d'entre eux viennent du prix principal grand public.
- **Le rapprochement fonctionne** : depuis 2010, 98 % des titres primés ou nommés sont retrouvés sur BGG, presque tous automatiquement (13 corrections humaines au total). Avant 1990, la couverture tombe à 58 % : beaucoup de jeux français des années 1980 n'existent pas sur BGG.
- **Les données factuelles de BGG sont complètes** : la durée, l'âge et le nombre de joueurs sont connus pour 99,7 % des jeux, l'édition française pour 93 %.
- **Une première tendance se dessine**, encore à confirmer. Depuis 2019, les jeux remarqués par les jurys sont plus courts, plus simples, et beaucoup plus souvent coopératifs. Les jeux de moins de 30 minutes passent de 45 % des jeux cités en 2015-2018 à 81 % en 2023-2026.
- **Limite principale** : 20 à 25 jeux par période. Les prix suffisent pour une première lecture, pas pour découper des époques année par année. Il faut d'autres sources pour élargir.

## 1. Ce qui a été fait

```mermaid
flowchart LR
    W[Wikipedia<br/>wikitexte brut] -->|awards| A[seeds/awards.csv<br/>689 lignes]
    A -->|match| L[seeds/award_bgg_links.csv<br/>titre vers identifiant BGG]
    O[seeds/award_bgg_overrides.csv<br/>corrections humaines] --> L
    L -->|enrich| G[data/france/*.parquet<br/>fiches + éditions par langue]
    G -->|profile| R[reports/france_profile.md<br/>+ graphiques]
```

```bash
python -m bgg_pipeline.france all        # palmarès, rapprochement, fiches (≈ 1 h la première fois)
python -m bgg_pipeline.france.profile    # rapport et graphiques
```

Toutes les réponses brutes (pages Wikipedia, recherches et fiches BGG) sont gardées dans `data/raw/`. Une relance ne refait aucun appel déjà fait. Comme dans le reste du projet, la donnée BGG reste en local (licence non commerciale, pas de redistribution). Le dépôt ne contient que les palmarès et les correspondances titre → identifiant.

## 2. Source par source

### Les palmarès (Wikipedia)

| Prix | Années | Lauréats | Nommés | Autres | Jeux distincts |
|---|---|---:|---:|---:|---:|
| As d'Or (Cannes) | 1988-2026 | 184 | 197 | | 375 |
| Spiel des Jahres | 1979-2026 | 48 | 70 | | 118 |
| Kennerspiel des Jahres (connaisseurs) | 2011-2026 | 16 | 32 | 49 recommandés, 1 prix spécial | 98 |
| Kinderspiel des Jahres (enfants) | 2001-2026 | 26 | 66 | | 92 |

Un tableau ne suffit pas à juger une source. Ce qu'il faut savoir avant d'utiliser celle-ci :

- **L'As d'Or a changé de forme quatre fois.** De 1988 à 2002, une dizaine de catégories thématiques par an (stratégie, lettres, convivialité, jeu vidéo…). De 2003 à 2005, deux prix ont coexisté (l'As d'Or et le Jeu de l'année). Depuis 2006, il y a un prix « Jeu de l'année », avec des catégories Enfant, Expert et, depuis 2022, Initié. Pour comparer les périodes, chaque libellé est ramené à une catégorie normalisée (`category`). Le libellé d'origine reste dans `category_raw`.
- **La catégorie des nommés manque de 2006 à 2015** sur la page Wikipedia (81 lignes, catégorie `non_precisee`). Ils comptent dans l'univers, mais pas dans la population « prix principal ».
- **Avant 1999, le Spiel des Jahres ne liste que ses lauréats**, sans les nommés.
- **Les pages allemandes donnent en plus le nombre de joueurs et l'âge**, tels que les a retenus le jury. C'est une deuxième source pour vérifier BGG.
- **Une page Wikipedia peut changer.** Le wikitexte est donc mis en cache avec sa date de lecture, et le palmarès se reconstruit à l'identique avec `awards` sans `--refresh`.

### Le rapprochement titre → BGG

C'était le point dur annoncé dans la note de cadrage. Pour chaque couple (titre, année du prix), on lance une recherche BGG exacte puis approchée. Chaque candidat reçoit un score : 65 % pour la ressemblance du nom, 20 % pour la cohérence de l'année et 15 % pour la notoriété, qui départage les homonymes. Il y a par exemple dix jeux appelés « Trio » sur BGG, mais un seul a plus de 13 000 votes et date de 2021.

| Confiance | Couples | Ce qu'on en fait |
|---|---:|---|
| haute | 560 | acceptés |
| moyenne | 61 | acceptés après relecture : ce sont presque tous des titres traduits (« Der Kartograph » donne Cartographers, « Cache Moutons » donne Hide the Kids!) |
| correction humaine | 13 | voir `seeds/award_bgg_overrides.csv` |
| basse | 11 | écartés de l'analyse |
| aucun candidat | 26 | écartés : 19 datent d'avant 2000, souvent des jeux français absents de BGG |

Les erreurs corrigées à la main sont instructives : une réédition qui prend la place de l'original (Time's Up! rattaché à sa version espagnole), un homonyme plus ancien (Vegas, Detective, Battlestar Galactica), ou un titre allemand ambigu (Klong!, c'est-à-dire Clank!, pris pour sa suite dans l'espace). Une règle envoie maintenant en relecture tout rapprochement qui tombe sur une réédition.

| Décennie du prix | Titres | Retrouvés |
|---|---:|---:|
| 1980 | 24 | 58 % |
| 1990 | 86 | 80 % |
| 2000 | 175 | 95 % |
| 2010 | 220 | 99,5 % |
| 2020 | 165 | 98 % |

### Ce que BGG rapporte sur ces jeux

| Attribut | Renseigné | Fiabilité |
|---|---:|---|
| Durée, âge minimum, joueurs max | 99,7 % | des faits, issus de la boîte |
| Note moyenne | 99,8 % | un vote de la communauté BGG : comparaison seulement |
| Au moins une mécanique | 93,8 % | saisi par les membres, parfois incomplet |
| Édition française connue | 93,4 % | un fait (fiche de chaque édition) |
| Année de l'édition française | 92,1 % | parfois approximative |
| Complexité (10 votes ou plus) | 83,2 % | un vote : comparaison seulement |

Les éditions BGG donnent aussi **les dimensions de chaque boîte**. C'est une piste factuelle pour l'hypothèse H6 (« beau », « petite boîte »), à exploiter plus tard.

**Les éditeurs français.** Un jeu publié dans une édition multilingue (Schmidt, HABA…) n'a pas forcément d'éditeur français. On distingue donc `fr_publishers` (toute édition qui contient le français) de `fr_only_publishers` (édition en français seulement). Depuis 2015, les éditeurs français les plus présents dans les palmarès sont Iello (21 jeux), Gigamic (15), Scorpion Masqué et Matagot (8 chacun), puis Cocktail Games et Libellud (7 chacun).

**Le délai de traduction.** La médiane est de 0 an à chaque période : un jeu primé est disponible en français l'année de sa sortie. C'est logique pour l'As d'Or, qui prime des jeux disponibles en France. Mais cela veut dire que pour ces jeux, **l'année française n'apporte presque rien de plus que l'année BGG**. Elle comptera davantage pour le cercle élargi.

## 3. Première lecture : ce que les jurys ont remarqué

Population : les 193 jeux lauréats ou nommés au prix principal grand public (Spiel des Jahres, As d'Or Jeu de l'année). Chaque jeu est compté une seule fois, à l'année de sa première citation.

![Profil des jeux par période](img/fr_profil_par_periode.png)

| Période | Jeux | Durée médiane | 30 min ou moins | Complexité médiane | Coopératifs |
|---|---:|---:|---:|---:|---:|
| 2005-09 | 28 | 45 min | 29 % | 1,87 | 4 % |
| 2010-14 | 19 | 45 min | 42 % | 1,69 | 16 % |
| 2015-18 | 20 | 40 min | 45 % | 1,61 | 30 % |
| 2019-22 | 24 | 30 min | 67 % | 1,31 | 38 % |
| 2023-26 | 21 | 30 min | **81 %** | 1,41 | 33 % |

Trois signaux, en lien avec les hypothèses de la note de cadrage :

1. **Plus court (H2).** Depuis 2023, quatre jeux remarqués sur cinq durent 30 minutes ou moins : Trio, Flip 7, Odin, Akropolis, Sky Team, Captain Flip… La durée est une donnée factuelle. Ce n'est pas un biais de BGG.
2. **Plus simple (H2).** La complexité médiane passe de 1,9 à 1,3-1,4. C'est un vote BGG, donc à prendre avec prudence, mais il va dans le même sens que la durée.
3. **Coopératif (nouveau).** La coopération était presque absente des jeux primés avant 2005 : un seul sur 81, Sherlock Holmes Détective Conseil. Elle concerne aujourd'hui un jeu sur trois : The Mind, Just One, MicroMacro, Sky Team, Bomb Busters. Ce signal ne figurait pas dans nos hypothèses. Il mérite sa propre question : la coopération, ou le jeu d'équipe contre le jeu, est-elle une marque de l'époque actuelle ?

![Mécaniques par période](img/fr_mecaniques_par_periode.png)

Côté mécaniques, deux autres mouvements apparaissent. La **gestion de main** s'effondre (35 % en 2015-2018, 5 % depuis 2023), et la **collecte de séries** a connu son pic en 2005-2014 (plus de 40 %). En revanche, l'hypothèse H3, « retour des jeux de cartes simples », **n'est pas encore visible** dans les mécaniques BGG. Le pli (Trio, Odin) et le stop ou encore (Flip 7) sont trop rares parmi 21 jeux pour ressortir. Il faudra le cercle élargi pour trancher.

**À ne pas sur-interpréter.** Avec 20 jeux par période, un seul jeu pèse 5 points. La période 2000-2004 compte 49 jeux parce que l'As d'Or avait alors deux prix parallèles. Avant 2000, la couverture BGG est incomplète. Ces chiffres sont des pistes, pas encore des époques.

## 4. Ce que ça change pour la suite

- **Les prix forment un bon socle, mais un socle étroit.** Ils donnent ce qu'un jury a jugé remarquable, pas ce que le public a acheté ou cherché. Pour découper des époques et passer de 20 à quelques centaines de jeux par période, il faut le cercle élargi (tous les jeux avec une édition française) et les signaux de popularité : Google Trends et les meilleures ventes.
- **La méthode de rapprochement est réutilisable** telle quelle pour les meilleures ventes et pour Google Trends, puisque les titres y sont en français.
- **Les prix peuvent étiqueter un jeu dans la vitrine de Society** : « Primé à Cannes en 2024 » est une raison lisible et vérifiable.
- **Une nouvelle hypothèse à ajouter** à la note de cadrage : H7, la coopération comme marqueur de l'époque.

## 5. Prochaines étapes (second volet)

1. **Google Trends France** : tester sur les 579 jeux primés. Combien ont un volume de recherche mesurable ? Comment désambiguïser « Trio » ou « Odin » ? Quel jeu étalon choisir pour comparer des requêtes séparées ?
2. **Meilleures ventes** : fait, voir [02b_profilage_ventes.md](02b_profilage_ventes.md).
3. **Cercle élargi** : fait, voir [02c_cercle_elargi.md](02c_cercle_elargi.md).

## Fichiers produits

| Fichier | Contenu | Versionné |
|---|---|---|
| `seeds/awards.csv` | une ligne par jeu × prix × année × statut | oui |
| `seeds/award_bgg_links.csv` | titre et année → identifiant BGG, score, confiance | oui |
| `seeds/award_bgg_overrides.csv` | corrections humaines, prioritaires sur l'algorithme | oui |
| `data/raw/` | pages Wikipedia, réponses BGG brutes | non |
| `data/france/games.parquet` | fiches BGG (une ligne par jeu) | non (licence BGG) |
| `data/france/game_links.parquet` | mécaniques, catégories, auteurs, éditeurs | non |
| `data/france/game_versions.parquet` | éditions × langue, éditeur, année, dimensions | non |
| `data/france/game_fr_editions.parquet` | une ligne par jeu : édition française, éditeurs, langues | non |
| `reports/france_profile.md` | tous les chiffres de ce document, générés | non |

---

Palmarès issus de Wikipedia ([As d'or Jeu de l'année](https://fr.wikipedia.org/wiki/As_d%27or_Jeu_de_l%27ann%C3%A9e), [Spiel des Jahres](https://de.wikipedia.org/wiki/Spiel_des_Jahres), [Kennerspiel](https://de.wikipedia.org/wiki/Kennerspiel_des_Jahres), [Kinderspiel](https://de.wikipedia.org/wiki/Kinderspiel_des_Jahres)), licence CC BY-SA 4.0. Fiches de jeux : [BoardGameGeek](https://boardgamegeek.com), XML API, usage non commercial.
