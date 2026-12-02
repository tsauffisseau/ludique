# Reprendre le projet : Les époques du jeu de société

*Synthèse du 2026-12-01, pour quelqu'un qui reprend le projet sans avoir suivi les échanges.*

## L'idée en une phrase

En quarante ans, le jeu de société est passé de la boîte qu'on sort du placard à Noël à un bel objet qu'on choisit, qu'on offre et qu'on prend plaisir à ouvrir. Ce projet raconte ce passage en cinq époques, avec des données françaises, et montre **ce qui a changé dans la boîte** : sa taille, sa durée, ses mécaniques, son allure.

## Pourquoi

Deux raisons, une pratique et une plus large.

1. **Un besoin concret : la vitrine de Society.** Society est une application de recommandation de jeux de société (environ 300 jeux choisis à la main). Sa vitrine met en avant des jeux « modernes », mais la règle actuelle est arbitraire : une case cochée à la main et un bonus de récence en escalier. Mettre en avant un Cluedo y fait bizarre. C'est un classique que tout le monde a, et il ne ressemble pas aux jeux d'aujourd'hui. Il fallait une définition du jeu moderne qui s'explique.
2. **Une histoire à raconter au grand public.** Il n'y a jamais eu autant de beaux jeux sur le marché. On s'offre des jeux à Noël, on prend le temps de les ouvrir : personne ne parlait ainsi il y a quinze ans. Le marché a suivi : 624 M€ de jeux de société en France en 2025, et un tiers du marché du jouet pour les adultes (chiffres Circana).

## La question

**Qu'est-ce qui fait qu'un jeu paraît « de son époque » pour le public français, et comment cela a-t-il changé depuis quarante ans ?**

La réponse attendue est multifactorielle :

| Facteur | Ce qu'il recouvre | Mesurable ici ? |
|---|---|---|
| Le format | Taille de la boîte, durée, âge, nombre de joueurs | **Oui** (fiches BGG, éditions françaises) |
| Ce qu'on fait en jouant | Mécaniques : dés, draft, coopération, solo | **Oui** (étiquettes BGG) |
| L'objet | Matériel, figurines, financement en ligne | **En partie** (étiquettes BGG, incomplètes) |
| Le beau | Direction artistique, couleurs, couverture | **Pas encore** : la couleur des couvertures est prête à être mesurée (décision D3) |
| Le plaisir de jouer | Est-ce que c'est drôle, malin, tendu | **Non.** On mesure ce que le public *choisit* (prix, ventes, recherches), pas ce qu'il ressent |
| Le marché | Où on achète, qui achète, à quel prix | **Hors données** : sources sectorielles (Circana, Xerfi), à citer |

## Le principe de méthode

**La France choisit les jeux, BGG les décrit.** BoardGameGeek (BGG) est la base mondiale de référence, mais ses notes reflètent le goût de passionnés surtout américains. On ne s'en sert donc pas pour juger un jeu. On n'y prend que des faits : durée, âge, mécaniques, éditions françaises, dimensions des boîtes.

Les jeux qui comptent sont choisis par des sources françaises :
- les palmarès (As d'Or, et les prix allemands pour comparer) ;
- les meilleures ventes (Philibert, via les archives de la Wayback Machine) ;
- les recherches Google en France.

Deux cercles sont comparés :
- **le catalogue** : tout ce qui sort en français et que BGG décrit, environ 10 300 jeux ;
- **le cœur** : les jeux que le public choisit, environ 900 jeux.

**L'année qui compte est celle de la première édition française**, pas la sortie mondiale.

## Ce qu'on a trouvé

### Les cinq époques

| Époque | Années | Jeux typiques | Ce qui la marque (jeux du cœur) |
|---|---|---|---|
| Les jeux de placard | jusqu'à 1994 | La Bonne Paye, Mille Bornes, Uno | Grandes boîtes (5,3 L), hasard, presque pas de coopération |
| La vague allemande | 1995-2004 | Catan, Carcassonne, Les Aventuriers du Rail | Le jeu de gestion arrive ; parties de 30 minutes |
| Les jeux passerelles | 2005-2014 | Dixit, Dobble, 7 Wonders, Splendor | Des jeux pour initier ; la draft décolle ; les illustrateurs sont désormais crédités (95 %) |
| Les grosses boîtes | 2015-2022 | Scythe, Gloomhaven, Dune: Imperium, Ark Nova | Financement en ligne (23 %), figurines, coopération et solo explosent (28 % et 24 %) |
| **Les beaux petits jeux** | depuis 2023 | Faraway, Harmonies, Trio, Flip 7, Sky Team | Boîte médiane de 1,9 L ; 37 % de petites boîtes ; le financement en ligne et les figurines reculent |

Les quatre premières frontières sont des hypothèses de travail. La dernière, en 2023, a été **testée** (H10, [docs/06_analyses.md](06_analyses.md)). Depuis 2023, les jeux choisis par le public s'écartent nettement de la tendance 2010-2022 : moins de financement en ligne, aucune figurine chez les jeux primés, une montée du coopératif et du solo qui s'arrête, beaucoup plus de petites boîtes. La complexité et la durée, elles, ne bougent pas. **L'époque actuelle change par le format et l'objet, pas par la difficulté.**

### Les autres résultats solides

- **Le lancer de dés et déplacement disparaît** : 23 % des jeux avant 1995, 1 % depuis 2023.
- **Le marché se coupe en deux.** Le jeu de l'année de l'As d'Or s'allège (complexité 1,9 → 1,3) pendant que la catégorie Expert s'alourdit (2,8 → 3,4). En 2022, l'As d'Or a créé une catégorie Initié pour le milieu, autour de 2,0 de complexité et 45 minutes. C'est le jeu « néofamilial ».
- **Le jeu est un cadeau** : 76 % des pics d'intérêt Google tombent entre novembre et janvier.
- **Les jeux lourds n'ont jamais dominé en France** : 5 à 16 % des jeux choisis, selon l'époque. Ce qu'on lit parfois vient du classement BGG.

## Ce qui existe déjà

| Travail | Ce qu'il fait | Ce qui manque pour notre question |
|---|---|---|
| Herrero et al., *From Monopoly to Ark Nova* (*Simulation & Gaming*, 2026) | Histoire des mécaniques sur 104 640 fiches BGG, six périodes | Tout BGG, sans regard français ; rien sur le format ni l'esthétique |
| Vincent Berry, Coavoux et Gerber, revue *Sciences du jeu* n°14 (2021) | Sociologie du jeu de société en France : offre, publics, jeu en famille | Qualitatif, peu de chiffres sur les jeux eux-mêmes |
| Circana, Xerfi | Taille du marché, part des adultes (« kidultes ») | Le marché, pas les jeux |
| Études des couvertures (représentation des genres sur les boîtes) | Qui est dessiné sur les boîtes | Pas les couleurs ni le style, pas l'évolution dans le temps |

**Aucune étude chiffrée ne suit le format et l'allure des jeux choisis par le public français.** C'est la place de ce projet.

## Ce que la donnée peut montrer honnêtement

| On peut montrer | Avec cette précaution |
|---|---|
| Les époques et leurs jeux typiques | Le nombre de sorties par an suit la couverture de BGG, qui progresse avec le temps et oublie les jeux pour enfants et de grande surface. Il faut parler de « jeux documentés », jamais de « taille du marché ». |
| Le format qui change (boîte, durée, âge) | Les dimensions de boîte manquent pour environ 40 % des jeux ; les années avant 1995 reposent sur peu de jeux (40 dans le cœur) |
| Les mécaniques qui montent et descendent | Les étiquettes BGG sont posées par des bénévoles, parfois avec retard pour les jeux récents |
| Le beau | Pas mesuré aujourd'hui. La couleur des couvertures mesurera un **style** (clair, coloré, sombre), pas la beauté. |
| Le plaisir de jouer | Non mesuré. On montre ce que le public choisit. |
| Des images de jeux pour illustrer | Les couvertures appartiennent aux éditeurs. Utiliser les kits presse des éditeurs, ou **photographier ses propres boîtes** (cohérent avec le sujet, et sans problème de droits). Ne pas republier les images de BGG. |

## Le récit retenu : les époques, puis trois histoires

*Arrêté le 2026-12-01 : une étude simple, qui tient en une vidéo et un post LinkedIn.*

**Les époques.** La frise des sorties en français, colorée par époque. Un jeu illustre chaque époque : Monopoly, Catan, Dixit, Scythe, Harmonies.

Ensuite viennent trois histoires qui expliquent l'époque actuelle face à celles d'avant, chacune avec ses preuves.

| Histoire | Ce qu'elle dit | Les preuves |
|---|---|---|
| **1. La boîte a fondu** | Plus petite, moins de hasard, plus souvent ensemble, et un marché coupé en deux | Boîte médiane du cœur : 4,8 L (2005-14) → 1,9 L (depuis 2023). Lancer et déplacer : 23 % → 1 %. Coopératifs : 2 % → 27 %. As d'Or : le Jeu de l'année passe de 1,9 à 1,3-1,4 de complexité, l'Expert de 2,8 à 3,75 |
| **2. L'ère du beau** | Des couvertures plus claires, une vraie direction artistique, un objet soigné (illustrations, dorures, matériaux). La donnée mesure la lumière ; le reste se montre, avec le mur des couvertures | 125 couvertures, 25 par époque : luminosité de 58 % (1995-2014) à 70 % (depuis 2023), un blanc cassé lumineux sur 16 % des boîtes. L'indice de couleur, lui, ne progresse pas nettement. Illustrateur crédité sur 95 % des jeux depuis 2005 |
| **3. Le jeu se cadeaute** | On cherche un jeu en décembre, et on l'offre autour de 20 € | 76 % des pics de recherche Google entre novembre et janvier. Prix médian des meilleures ventes, en euros 2025 : environ 32 € en 2015-2016, 21 € en 2025 |

**L'échantillon des couvertures** suit une règle, pour que le choix ne dépende pas du goût de celui qui mesure. Pour les époques 2 à 5, ce sont les 25 jeux les plus visibles en France (prix, ventes, recherches). Pour l'époque 1, où ces sources sont trop minces, ce sont 25 classiques des placards. Des jeux récents ajoutés à la main sont mesurés à part. La liste : `python -m bgg_pipeline.france.couvertures --liste`.

Le rapport Power BI suit ce récit, avec trois annexes : la vitrine Society, les mécaniques, la fiche jeu.

## La conclusion

**En quarante ans, le jeu de société français est passé de la boîte de grande surface qu'on sort à Noël au bel objet qu'on choisit et qu'on offre.**

Les données le montrent sur trois plans :
1. **La boîte a fondu, et on joue autrement.** La boîte médiane des jeux choisis passe de 4,8 L à 1,9 L. Le lancer de dés pour avancer disparaît, le jeu coopératif s'installe. Les jeux primés pour les familles s'allègent, ceux pour les experts s'alourdissent.
2. **Les boîtes sont plus lumineuses.** La luminosité médiane des couvertures passe de 58 % à 70 %. Le reste du beau ne se mesure pas : direction artistique, illustrations, dorures, qualité du carton. Il se voit au premier coup d'œil sur le mur des couvertures.
3. **Le jeu est devenu un cadeau.** Les recherches culminent en décembre, et le jeu qui se vend coûte autour de 20 €.

C'est l'époque des **beaux petits jeux**. Society existe pour être à leur hauteur : une app aussi soignée que les jeux qu'elle recommande, et une vitrine qui met en avant les jeux de cette époque plutôt que les classiques que tout le monde a déjà.

**Pour aller plus loin, si l'on veut :**
- mesurer les couvertures de tout le catalogue (environ 10 000 jeux), avec PySpark sur Databricks ;
- comparer la même boîte avant et après relooking (Dixit, Carcassonne, Monopoly) ;
- mesurer dans Society si les couvertures les plus lumineuses attirent plus de clics.

## Où en est le projet

| Phase | État |
|---|---|
| 1. Cadrage | Fait ([01_note_de_cadrage.md](01_note_de_cadrage.md)) |
| 2. Profilage des sources | Fait ([02](02_profilage_sources.md), [02b](02b_profilage_ventes.md), [02c](02c_cercle_elargi.md)) |
| 3. Maquette du rapport | Faite ([03](03_maquette_rapport.md)), puis recentrée ([03b](03b_cible_rapport.md)) |
| 4. Modèle de données | Fait ([04](04_modele_donnees.md), dictionnaire [04b](04b_dictionnaire.md)) |
| 5. Construction | ELT local, scores et prix faits ; Power BI généré selon le récit ; Databricks écrit mais jamais lancé ([05](05_construction.md)) |
| Analyses | H10 testée ([06](06_analyses.md)) ; H1 à H9 en partie, dans les profilages |
| 6. README et contenus | À faire |

### Lancer

```bash
python -m bgg_pipeline.france.landing      # extractions brutes -> data/lake/landing
python -m bgg_pipeline.france.elt --compare  # dbt -> data/lake/gold (+ contrôle avec le prototype)
python -m bgg_pipeline.france.ruptures     # tests de rupture (H10)
python -m bgg_pipeline.france.powerbi      # projet Power BI -> powerbi/ludique.pbip
```

Les données brutes ne sont pas dans Git (licence BGG, usage non commercial) : il faut les collecter à nouveau avec les scripts de la phase 2 et un jeton de l'API BGG dans `.env`.

### Les décisions déjà prises

| | Décision |
|---|---|
| D1 | La vitrine de Society est le client principal. Les créateurs et le grand public viennent ensuite. |
| D2 | Le score de vitrine a un bonus de fraîcheur continu (moitié tous les 6 ans), pas une marche. |
| D3 | Mesurer la couleur des couvertures : validé. La collecte attend la relecture des conditions d'utilisation des images BGG. |
| D4 | Une cinquième époque commence en 2023. Les grosses boîtes vont de 2015 à 2022. |
| D5 | Son nom : **Les beaux petits jeux**. |
| — | Notes BGG écartées comme mesure de qualité ; MyLudo, Amazon et plusieurs enseignes écartés (conditions d'utilisation) |

### Ce qui reste ouvert

- Relire les conditions BGG, puis lancer la mesure des couvertures (environ 3 heures).
- Le rapport est resserré en trois temps (2026-12-01), mais pas encore revu dans Power BI Desktop. Il reste à y ajouter les photos de jeux.
- Fournir la liste des jeux déjà en vitrine dans Society (`seeds/society_showcase.csv`).
- Lancer Databricks une première fois, si l'on veut montrer la partie cloud.
- Écrire le README et les contenus (phase 6).
