# Phase 2 : le cercle élargi, tout ce qui a été publié en français

> Troisième volet du profilage, après [les palmarès](02_profilage_sources.md) puis [les ventes et Google Trends](02b_profilage_ventes.md). Les trois premières sources disent ce que la France a **choisi** (une vingtaine de jeux par période). Le cercle élargi dit ce qu'on lui a **proposé** : tous les jeux connus de BGG qui existent en français.

## En bref

- **31 784 jeux classés sur BGG**, tous lus avec leurs éditions par langue. **10 294 (32 %) ont une édition française.** Cette part a peu bougé en cinquante ans (27 % → 34 %), mais le volume a explosé : environ 300 nouveautés en français par an au début des années 2010, plus de 500 aujourd'hui.
- **Le catalogue français s'alourdit pendant que les jurys s'allègent.** Depuis 2010, la complexité médiane du catalogue monte (1,87 → 2,16), alors que celle des jeux primés baisse (1,69 → 1,41). Les ventes Philibert sont entre les deux.
- **La coopération est le seul marqueur commun aux quatre sources**, et elle est encore plus nette ici : 6 % des jeux publiés en français en 2010-14, 22 % en 2019-22. Le **jeu en solo** suit la même courbe (3 % → 22 %).
- **Les éditeurs des éditions françaises ont changé de profil** : à côté d'Iello, Matagot et Gigamic, on trouve les spécialistes de la localisation de jeux financés en ligne (Lucky Duck Games, Edge, Don't Panic Games).

![Tout ce qui a été publié en français](img/fr_elargi_profil.png)

## 1. La source

**La liste des jeux.** L'API de BGG ne permet ni de lister les jeux ni de filtrer par langue. Le dump officiel demande une session connectée sur le site. On part de la liste publique des jeux classés (au moins 30 notes, extensions exclues) que le dépôt GitHub [beefsack/bgg-ranking-historicals](https://github.com/beefsack/bgg-ranking-historicals) publie chaque jour. **On n'en garde que les identifiants** : toutes les données viennent ensuite de l'API officielle.

**La collecte.** Environ 1 600 appels de 20 fiches, avec les éditions par langue, du jeu le plus noté au moins noté, pour qu'une collecte interrompue serve déjà. Elle a pris une heure, sans interruption, et occupe 500 Mo en cache local (non versionné).

**L'année de référence** est celle de la première édition française connue, comme le prévoit la note de cadrage. Un jeu allemand de 1995 traduit en 2005 compte pour 2005, l'année où le public français l'a découvert.

## 2. Ce que le cercle élargi ne voit pas

- **Les jeux peu notés sur BGG.** Le seuil de 30 notes écarte les jeux français restés confidentiels sur un site anglophone : petits éditeurs, jeux d'ambiance vendus en grande surface, sorties de l'année. Comme les joueurs de BGG aiment les jeux exigeants, ce filtre favorise sans doute les jeux lourds, et de plus en plus avec le temps. La hausse de la complexité est donc en partie un effet de sélection : elle est à confirmer, pas à affirmer.
- **Les éditions non recensées.** Les éditions par langue sont saisies par les bénévoles de BGG. Un jeu sans édition française recensée n'est pas forcément absent du marché français, surtout avant 2000.
- **La note BGG** n'est pas utilisée, conformément à la note de cadrage. Seuls les attributs factuels comptent (durée, joueurs, âge, mécaniques, éditeurs, éditions).

## 3. Première lecture

### Ce que proposent les éditeurs, ce que choisissent les jurys, ce qu'achètent les passionnés

| Depuis 2010 | Primés et nommés | Ventes Philibert | Catalogue en français |
|---|---|---|---|
| Jeux de 30 min ou moins | 42 % → **81 %** | 39 % → 47 % | 59 % → **48 %** |
| Complexité médiane | 1,69 → **1,41** | 2,32 → 2,03 | 1,87 → **2,16** |
| Jeux coopératifs | 16 % → 33 % | 8 % → 23 % | 6 % → 19 % |

*Première période : 2010-14 (2011-14 pour les ventes). Dernière : 2023-26.*

Deux mouvements opposés en même temps :

1. **Le catalogue grossit par le haut.** Les jeux de plus d'une heure, souvent financés en ligne puis localisés, entrent en masse en français. La part des jeux courts recule (59 % → 44 % en 2019-22).
2. **Les jurys et le grand public vont vers le court.** Les prix « famille » récompensent des jeux de 15 à 30 minutes, et Google Trends montre que les jeux connus du grand public sont des jeux de cartes rapides (Skyjo, Trio, Flip 7).

C'est peut-être la vraie définition de l'époque actuelle : **un marché qui se polarise**. D'un côté une offre « passionnés » toujours plus riche, de l'autre des jeux courts, beaux et rapides à expliquer, qui sortent du cercle des joueurs. Pour la vitrine de Society, c'est un argument direct : le catalogue est trop vaste et trop hétérogène pour être présenté sans filtre.

### Les mécaniques qui montent

| Mécanique | 2005-09 | 2010-14 | 2015-18 | 2019-22 | 2023-26 |
|---|---:|---:|---:|---:|---:|
| Jeu en solo | 1 % | 3 % | 6 % | 16 % | **22 %** |
| Coopération | 3 % | 6 % | 12 % | 22 % | 19 % |
| Draft (choix ouvert) | 8 % | 11 % | 12 % | 15 % | 13 % |
| Pouvoirs asymétriques | 6 % | 11 % | 14 % | 15 % | 15 % |
| Gestion de main | 18 % | 24 % | 23 % | 22 % | 25 % |
| Lancer de dés | 24 % | 25 % | 23 % | 21 % | **17 %** |
| Mémoire | 10 % | 8 % | 7 % | 5 % | **3 %** |

Le solo est la mécanique qui progresse le plus. Les palmarès le montrent aussi, de façon moins régulière (4 % des primés en 2005-09, 21 % en 2019-22, 10 % en 2023-26), souvent comme variante d'un jeu coopératif. Les dés et la mémoire, mécaniques des jeux de l'enfance, reculent.

### Qui publie en français

Éditions purement françaises depuis 2015 (nombre de jeux) : **Iello** 329, **Matagot** 262, **Gigamic** 167, **Lucky Duck Games** 137, **Edge** 131, **Pixie Games** 101, **Origames** 94, **Don't Panic Games** 92, **Super Meeple** 87, **Space Cowboys** 81.

Les palmarès faisaient ressortir Iello, Gigamic, le Scorpion Masqué, Cocktail Games et Libellud. Le catalogue complet fait apparaître une autre famille : les éditeurs qui traduisent des jeux financés en ligne pour le marché français.

## 4. Ce que ça change pour la suite

- **Le cercle élargi devient la dimension « jeu » du schéma en étoile** : 10 294 jeux disponibles en français, avec leurs attributs. Les palmarès, les ventes et les recherches deviennent des faits qui pointent vers elle.
- **Les époques ne se découperont pas sur une seule source.** Le catalogue, les jurys et le public ne bougent ni au même rythme ni dans le même sens. Le rapport Power BI (phase 3) devra montrer les trois côte à côte.
- **Nouvelles hypothèses pour la note de cadrage** : H8, la polarisation du marché (le catalogue s'alourdit, les jeux qui percent s'allègent) ; H9, le solo comme marqueur des années 2020.
- **Le biais de sélection est le principal risque** : il faudra tester la robustesse des tendances avec un seuil plus haut (100 notes) et sans seuil sur les seuls jeux d'éditeurs français.

## Fichiers produits

| Fichier | Contenu | Versionné |
|---|---|---|
| `data/raw/bgg_ranks/2026-11-29.csv` | liste des jeux classés du jour (identifiants) | non |
| `data/raw/bgg_thing_versions/` | fiches BGG brutes, avec les éditions | non (licence BGG) |
| `data/france/wide_games.parquet` | une ligne par jeu classé | non |
| `data/france/wide_game_links.parquet` | mécaniques, catégories, auteurs, éditeurs | non |
| `data/france/wide_game_versions.parquet` | éditions × langue | non |
| `data/france/wide_fr_editions.parquet` | une ligne par jeu : édition française, année, éditeurs | non |
| `reports/france_wide.md` | tous les chiffres de ce document, générés | non |
| `docs/img/fr_elargi_*.png` | profil par période, part traduite | oui |

Code : [wide.py](../src/bgg_pipeline/france/wide.py) (liste, collecte, tables), [wide_profile.py](../src/bgg_pipeline/france/wide_profile.py) (rapport et graphiques).

---

Fiches de jeux : [BoardGameGeek](https://boardgamegeek.com), XML API, usage non commercial. Liste des jeux classés : [beefsack/bgg-ranking-historicals](https://github.com/beefsack/bgg-ranking-historicals) (identifiants seulement).
