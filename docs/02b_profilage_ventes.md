# Phase 2 : profilage des sources (2/2), les ventes et les recherches

> Suite de [02_profilage_sources.md](02_profilage_sources.md) (les palmarès). Ce volet ajoute ce que le public achète (meilleures ventes, sections 1 à 4) et ce qu'il cherche (Google Trends, section 5).

## En bref

- **Aucune grande enseigne française n'autorise la collecte automatique** de ses classements. On reconstitue donc les meilleures ventes de **Philibert** à partir des copies archivées par la Wayback Machine : **65 instantanés mensuels, de 2011 à 2026**, soit 1 746 lignes de classement.
- **80 à 86 % des lignes « jeu » sont rapprochées de BGG de façon fiable** depuis 2015 (60 % en 2011-14, quand le site affichait des titres plus bruités).
- **Les jurys et les acheteurs ne racontent pas la même histoire.** Chez les primés, la part des jeux de 30 minutes ou moins double en dix ans (42 % → 81 %). Dans les ventes Philibert, elle bouge à peine (39 % → 47 %), et la complexité médiane y reste nettement plus haute (2,0 contre 1,4).
- **La coopération, elle, monte des deux côtés** : de 7 % à 30 % des jeux vendus entre 2011-14 et 2019-22. Elle confirme H7 sur une seconde source.
- **Le classement se renouvelle vite** : environ 6 jeux vendus sur 10 sont sortis l'année même ou la précédente. Seuls quelques titres tiennent des années (Splendor, 7 Wonders Duel, Codenames, Skyjo).
- **Google Trends ne voit que les jeux grand public** : 41 des 129 jeux primés ou nommés au prix principal depuis 2004 ont un volume de recherche mesurable en France. C'est un signal de notoriété, pas de qualité.
- **Les jeux modernes rejoignent les classiques de l'enfance.** Dobble depuis 2013, puis Skyjo, Trio et Flip 7 sont aujourd'hui autant cherchés que La Bonne Paye ou les Mille Bornes. Uno et Monopoly restent dix fois au-dessus.

![Primés contre vendus](img/fr_ventes_profil.png)

## 1. Où lire les ventes ? Le tri juridique

Avant toute capture, on a lu le `robots.txt` et les conditions d'utilisation des enseignes qui publient un classement.

| Enseigne | Ce qu'elle dit | Décision |
|---|---|---|
| Amazon | `robots.txt` interdit explicitement les agents d'IA | écartée |
| Joué Club | `robots.txt` interdit les agents d'IA | écartée |
| Cultura, Fnac, King Jouet, Agorajeux | bloquent les robots | écartées |
| Esprit Jeu | les mentions légales interdisent l'extraction | écartée |
| **Philibert** | les mentions légales demandent une autorisation pour toute reproduction | **pas de capture directe** ; lecture des copies de la Wayback Machine, titre et rang seulement, rien n'est redistribué |

Philibert est la première boutique spécialisée en ligne en France, et sa page « Meilleures ventes » est archivée depuis 2011. C'est la seule source de ventes à la fois française, longue et consultable sans enfreindre de règle.

**Pour un usage durable** (un suivi hebdomadaire pour la vitrine de Society), la bonne voie est de **demander l'autorisation à Philibert**, ou un export. Le portfolio n'en a pas besoin, l'application si.

## 2. La source : ce qu'elle mesure, et ses limites

**Ce que c'est.** Le classement du moment sur la page, c'est-à-dire les ventes récentes et pas un cumul. Il mélange jeux, extensions, cartes à collectionner et accessoires. Le rang est l'ordre d'apparition sur la page.

**La couverture est irrégulière.** Elle dépend de ce que l'archive a capturé :

| Année | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Instantanés | 3 | 8 | 3 | 3 | 8 | 11 | 3 | 1 | 5 | 2 | 3 | 1 | 3 | 1 | 9 | 1 |
| Produits lus (médiane) | 26 | 23 | 25 | 10 | 20 | 20 | 20 | 12 | 12 | 12 | 48 | 48 | 48 | 48 | 48 | 48 |

On raisonne donc **par période de quatre ans**, jamais par année : une année représentée par un seul instantané de 12 produits ne dit rien seule.

**Ce que le classement ne voit pas.** Philibert vend surtout à des joueurs déjà passionnés. Les jeux de grande surface (Skyjo, Dobble, Uno) y sont sous-représentés par rapport à leurs ventes réelles en France. C'est **le classement d'une boutique spécialisée**, pas du marché. C'est précisément pour ça qu'on le croise avec Google Trends, qui capte le grand public.

## 3. Du libellé de boutique au jeu BGG

Les libellés de la boutique ne sont pas des titres : « Fief - Occasion », « Schotten Totten VF (Iello) », « Aventuriers du Rail - Asie (Les) », « 20-12-2011 : Petits meurtres et faits divers » (une date de sortie annoncée). Le nettoyage retire ces mentions, puis chaque produit est classé :

| Type | Règle | Part des lignes |
|---|---|---|
| hors jeu | boosters, protège-cartes, figurines, tapis, coffrets Pokémon… | 2 à 16 % selon la période |
| extension | mot « extension », ou nom « Jeu de base - Sous-titre » dont le préfixe est lui-même vendu | 7 à 16 % |
| jeu | le reste | 75 à 89 % |

Le rapprochement réutilise celui des palmarès (similarité du nom, cohérence de l'année, popularité sur BGG). Sur 868 titres distincts : 460 en confiance haute, 156 moyenne, 57 faible, 195 sans candidat.

**On garde la confiance haute, et la confiance moyenne seulement quand le titre est identique au nom BGG.** En confiance moyenne, l'erreur typique est une extension prise pour son jeu de base (« Marvel Champions - La Guêpe » rattachée à Marvel Champions). Mais à titre identique, les liens sont presque tous justes : Skyjo, Mysterium, Schotten Totten, Pandemic, Agricola. Ils étaient écartés dans la première version de ce profilage, ce que le prototype du modèle de données (phase 4) a révélé. La relecture de ces 65 liens en écarte 8, listés avec leur raison dans `seeds/bestseller_bgg_rejects.csv` (« Heat » rattaché à un jeu de 2015 au lieu de *Heat: Pedal to the Metal*, par exemple). Un sondage de 25 titres en confiance haute n'a montré aucune erreur. Le nom français est bien retrouvé : *L'Île des Prédateurs* → *Food Chain Island*, *Les Tavernes de la Vallée Profonde* → *The Taverns of Tiefenthal*.

**Le recoupement avec les palmarès se fait par identifiant BGG, puis par nom.** Le palmarès et la boutique pointent parfois vers deux éditions BGG du même jeu (Love Letter primé en 2014 : fiche de 2012 ; Love Letter vendu : réédition de 2019).

## 4. Première lecture

### Les jurys anticipent, les acheteurs suivent de loin

| Période | Jeux primés | ≤ 30 min (primés) | ≤ 30 min (vendus) | Coop. (primés) | Coop. (vendus) | Complexité (primés) | Complexité (vendus) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2011-14 | 19 / 117 vendus | 42 % | 39 % | 16 % | 8 % | 1,69 | 2,32 |
| 2015-18 | 20 / 110 | 45 % | 39 % | 30 % | 13 % | 1,61 | 2,07 |
| 2019-22 | 24 / 134 | 67 % | 41 % | 38 % | 30 % | 1,31 | 1,97 |
| 2023-26 | 21 / 196 | 81 % | 47 % | 33 % | 23 % | 1,41 | 2,03 |

Trois lectures, à confirmer :

1. **Le jeu court est un choix de jury avant d'être un choix de client spécialisé.** Les prix « famille » récompensent de plus en plus des jeux de 15-30 minutes, alors que la clientèle de Philibert continue d'acheter des jeux d'une heure. Il faudra vérifier avec Google Trends si le grand public, lui, suit les jurys.
2. **La coopération est la tendance la mieux partagée.** Les jurys la repèrent dès 2015-18, les ventes la rattrapent en 2019-22 (The Crew, The Mind, Sky Team, Bomb Busters).
3. **La complexité vendue baisse un peu** (2,32 → 2,03), sans rejoindre celle des primés.

### Nouveautés et jeux qui durent

Environ 6 jeux vendus sur 10 (58 à 66 % selon la période) sont sortis l'année même ou la précédente : le classement d'une boutique spécialisée est d'abord un classement de nouveautés. Ceux qui reviennent sur plusieurs années sont rares et parlants pour une vitrine :

| Jeu | Mois présents | Années |
|---|---:|---|
| Splendor | 19 | 2014-2021 |
| 7 Wonders Duel | 16 | 2015-2023 |
| Codenames | 16 | 2016-2023 |
| Colt Express | 15 | 2015-2016 |
| Skyjo | 14 | 2021-2025 |
| Mysterium | 14 | 2015-2017 |
| Patchwork | 13 | 2015-2017 |
| Odin | 11 | 2024-2026 |
| Castle Combo | 11 | 2024-2026 |
| Sea Salt & Paper | 10 | 2022-2025 |

### Ce que les prix ont manqué

Un jeu vendu sur quatre seulement a été primé ou nommé (18 % sur 2023-26). Parmi les plus présents sans aucune distinction : **Skyjo, Patchwork, Castle Combo, Sea Salt & Paper, Agent Avenue, Celestia, Codex Naturalis, Moustache**. Pour la vitrine de Society, c'est une seconde porte d'entrée : « le jeu que les joueurs rachètent », à côté de « le jeu que le jury a primé ».

## 5. Google Trends : ce que le grand public cherche

### La méthode

Google Trends ne donne jamais de volume : chaque courbe est ramenée à 100 sur son propre maximum, et seules cinq requêtes peuvent être comparées à la fois. Pour comparer des centaines de jeux, chaque lot contient **Dixit**, le même étalon partout : toutes les valeurs sont exprimées en **indice Dixit** (100 = la moyenne mensuelle des recherches de Dixit en France, 2004-2026).

Choisir la bonne requête est l'essentiel du travail :

| Stratégie | Quand | Exemple |
|---|---|---|
| sujet Google (`/m/…`) | Google connaît le jeu comme sujet ancien, avec son historique | Dixit, Splendor, Qwirkle |
| terme exact | nom sans homonyme connu | Akropolis, Flamme rouge |
| « nom + jeu » | homonyme typé (ville, film, enceinte…) ou mot courant | « Trio jeu », « Flip 7 jeu », « Odin jeu » |
| correction manuelle | cas que la règle rate ([seeds/trends_overrides.csv](../seeds/trends_overrides.csv)) | « Azul jeu », « Diam jeu » (sinon : la rappeuse Diam's), « Las Vegas jeu » |

Les sujets récents (`/g/…`) n'ont pas d'historique avant leur création : on ne les utilise pas. Une courbe est **mesurable** si elle a au moins 12 mois non nuls et un pic d'au moins 5 (en brut). Une courbe dont le pic précède de plus d'un an la sortie du jeu mesure un homonyme ou du bruit : elle est écartée (Luxor, jeu de 2018, culmine en 2005).

**Contrainte pratique.** L'API n'est pas officielle et Google bloque après une centaine d'appels. La collecte a pris deux jours, par passages successifs avec un cache. Trois titres déclenchent une erreur systématique côté Google (« Azul », « Las Vegas », « FITS ») : la collecte les contourne au lieu de s'arrêter. Pour un suivi régulier, il faudra passer par l'API officielle de Google Trends (accès sur demande).

### Ce qu'on mesure

| Génération (première citation) | Jeux | Mesurables | Pic médian (indice Dixit) |
|---|---:|---:|---:|
| 2004-09 | 96 | 11 % | 30 |
| 2010-14 | 26 | 42 % | 27 |
| 2015-18 | 21 | 52 % | 23 |
| 2019-22 | 24 | 38 % | 19 |
| 2023-26 | 21 | 43 % | 55 |

Avant 2010, presque rien n'est mesurable : peu de joueurs cherchaient un jeu de société sur Google. Depuis, environ **un jeu primé sur deux** laisse une trace. La dernière génération a les pics les plus hauts depuis vingt ans (Trio, Flip 7, Akropolis, Odin, For a Crown) : c'est cohérent avec l'idée d'une nouvelle époque, à confirmer quand ces jeux auront vieilli.

**Les recherches suivent Noël.** 76 % des pics tombent entre novembre et janvier (45 % en décembre). Le « cycle de vie » d'un jeu se lit donc de Noël en Noël : la génération 2019-22 retombe plus bas entre deux fêtes (20 à 30 % de son pic, contre 40 % pour les précédentes). C'est un indice pour H4 (des cycles plus courts), mais sur 9 à 11 jeux par génération.

![Cycle de vie de l'intérêt](img/fr_trends_cycle_de_vie.png)

### Les classiques de l'enfance contre les jeux d'aujourd'hui

| Jeu | Indice Dixit, 12 derniers mois | Pic |
|---|---:|---|
| Uno | 1 066 | 2020 |
| Monopoly | 817 | 2023 |
| Cluedo | 162 | 2006 |
| **Dobble** | 110 | 2014 |
| Les Aventuriers du Rail | 79 | 2020 |
| Loups-Garous (« loup garou jeu ») | 75 | 2024 |
| **Skyjo** | 75 | 2024 |
| Mastermind | 70 | 2020 |
| La Bonne Paye | 64 | 2020 |
| **Trio** | 55 | 2025 |
| **Flip 7** | 45 | 2026 |
| Mille Bornes | 43 | 2014 |

C'est l'histoire de l'intro du README en chiffres : les jeux qu'on achète aujourd'hui pour un repas de famille (Dobble, Skyjo, Trio, Flip 7) sont autant cherchés que La Bonne Paye et les Mille Bornes. Uno et Monopoly restent hors catégorie.

![Classiques contre jeux récents](img/fr_trends_classiques_vs_modernes.png)

### Les limites à garder en tête

- **Un indice de notoriété, pas de ventes ni de qualité.** Un jeu de spécialistes très vendu chez Philibert peut être invisible sur Google.
- **Les homonymes gonflent certains témoins** : « Uno » attrape aussi la Fiat Uno et l'italien. La courbe du sujet Mastermind démarre brutalement en 2016 (artefact probable du sujet Google). Sous 5 d'indice brut, les valeurs sont du bruit d'échantillonnage (« Trio jeu » avant 2023).
- **Les témoins ne sont pas tous mesurés de la même façon** (sujet, terme, nom + jeu) : on compare des ordres de grandeur, pas des écarts de 10 %.

## 6. Ce que ça change pour la suite

- **Trois signaux, trois publics.** Les palmarès disent ce qu'un jury juge moderne, les ventes Philibert ce que les joueurs passionnés achètent, Google Trends ce que le grand public connaît. 30 jeux sont présents dans les trois, avec une courbe de recherche mesurable (Odin, Flip 7, Trio, Akropolis, The Mind, Mysterium…) : ce sont des candidats solides pour la vitrine de Society.
- **H1 (jeux plus courts) se nuance** : vrai chez les primés, beaucoup moins dans les ventes spécialisées. Ce décalage est en soi un résultat à montrer.
- **H7 (coopération) sort renforcée**, visible dans les deux sources.
- **Modèle de données** : le grain des ventes est « produit × instantané », avec un rang et un type de produit. Il rejoindra le schéma en étoile comme fait à part entière, relié à la dimension jeu par l'identifiant BGG.

## Fichiers produits

| Fichier | Contenu | Versionné |
|---|---|---|
| `seeds/bestseller_bgg_links.csv` | titre de boutique → identifiant BGG, score, confiance | oui |
| `data/raw/wayback/philibert/` | pages archivées brutes, index CDX | non |
| `data/france/bestsellers.parquet` | une ligne par produit × instantané : rang, titre, type | non |
| `data/france/bestsellers_games.parquet` | lignes rapprochées, avec les attributs BGG | non (licence BGG) |
| `reports/france_bestsellers.md` | tous les chiffres de cette section, générés | non |
| `docs/img/fr_ventes_profil.png` | primés contre vendus, par période | oui |
| `seeds/trends_queries.csv` | jeu → requête Google choisie, stratégie, suggestions | oui |
| `seeds/trends_overrides.csv` | requêtes corrigées à la main | oui |
| `seeds/trends_controls.csv` | requêtes des témoins (classiques, succès non primés) | oui |
| `data/france/trends_monthly.parquet` | une ligne par jeu × mois : valeur brute, indice Dixit | non |
| `data/france/trends_game_metrics.parquet` | une ligne par jeu : pic, rétention, attention, mesurable | non |
| `reports/france_trends.md` | tous les chiffres de la section 5, générés | non |
| `docs/img/fr_trends_*.png` | cycle de vie, classiques contre récents | oui |

Code : [bestsellers.py](../src/bgg_pipeline/france/bestsellers.py) (archive → classement → rapprochement), [bestsellers_profile.py](../src/bgg_pipeline/france/bestsellers_profile.py) (rapport et graphique).

---

Classements : copies de [philibertnet.com/fr/meilleures-ventes](https://www.philibertnet.com/fr/meilleures-ventes) conservées par la [Wayback Machine](https://web.archive.org) (Internet Archive) ; seuls les titres et les rangs sont exploités, aucune page n'est redistribuée. Fiches de jeux : [BoardGameGeek](https://boardgamegeek.com), XML API, usage non commercial.
