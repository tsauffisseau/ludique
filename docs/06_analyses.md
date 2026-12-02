# Les analyses : ce que disent les hypothèses

Chaque hypothèse de la [note de cadrage](01_note_de_cadrage.md) est testée ici, avec sa méthode, son résultat et ses limites. Calculs : `python -m bgg_pipeline.france.ruptures` (sorties dans `data/analyses/`, non versionnées).

## H10 : une sixième époque depuis 2023 ?

*L'hypothèse : vers 2022-2023, le jeu qui perce devient petit et soigné, et rompt avec l'époque des grosses boîtes.*

### En bref

**Partiellement confirmée.** Depuis 2023, le cœur rompt avec la trajectoire 2015-2022, sur quatre signaux :
- les jeux financés en ligne reculent ;
- les figurines disparaissent ;
- la montée du coopératif et du solo s'arrête ;
- les petites boîtes bondissent.

Le dernier signal vient surtout des meilleures ventes : les jurys ne suivent pas. Les années 2023-26 ne comptent que 168 jeux du cœur, donc la frontière reste provisoire.

### La méthode

Une rupture n'est pas une tendance. Si la part des jeux coopératifs monte régulièrement depuis 2010, il est normal qu'elle soit plus haute en 2023 : ce n'est pas une nouvelle époque. Le test se fait en trois temps :
1. On prolonge la tendance des années 2010-2022, jeu par jeu, selon l'année de l'édition française.
2. On compare ce prolongement à ce qu'on observe depuis 2023.
3. On rééchantillonne les jeux 300 fois (bootstrap) pour obtenir un intervalle à 90 %.

Un écart dont l'intervalle ne contient pas zéro est une vraie rupture.

### Le résultat

Écart à la tendance 2010-2022, pour les jeux sortis en français depuis 2023. ✔ : l'intervalle à 90 % exclut zéro.

| Indicateur | Catalogue | Cœur | Primés | Meilleures ventes |
|---|---|---|---|---|
| Petite boîte, moins d'un litre | +3 pts | **+13 pts ✔** | +3 pts | **+20 pts ✔** |
| Grande boîte, plus de 5 litres | +4 pts ✔ | −9 pts | 0 | **−16 pts ✔** |
| Volume de la boîte | +0,3 L | **−0,9 L ✔** | −0,3 L | **−1,4 L ✔** |
| Financé en ligne | −6 pts ✔ | **−17 pts ✔** | −6 pts | **−18 pts ✔** |
| Avec figurines | −2 pts ✔ | −4 pts ✔ | **−6 pts ✔** (aucun depuis 2023) | −3 pts |
| Coopératif | −8 pts ✔ | **−15 pts ✔** | **−17 pts ✔** | **−14 pts ✔** |
| Jouable en solo | 0 | **−14 pts ✔** | −13 pts ✔ | **−19 pts ✔** |
| Complexité, durée, âge | stables | stables | stables | stables |

### Ce qu'on en retient

1. **L'époque des grosses boîtes s'arrête en 2022.** Les jeux financés en ligne et à figurines refluent dans le cœur, alors que le catalogue en compte encore 27 %. Le marché en produit toujours, mais le public français les choisit moins.
2. **La vague coopérative et solo plafonne.** Elle a porté les années 2015-2022. Depuis 2023, sa part ne monte plus : le coopératif et le solo sont devenus la norme, pas la nouveauté.
3. **La petite boîte est le fait des ventes, pas des jurys.** Les jeux primés gardent leur taille de boîte ; ce sont les meilleures ventes qui passent à près d'une petite boîte sur deux (45 %). C'est cohérent avec H3, le retour des jeux de cartes simples.
4. **Ni la complexité ni la durée ne bougent.** L'époque nouvelle ne se joue pas sur la difficulté, mais sur le format et l'objet. Le beau n'est pas mesuré directement ; la couleur des couvertures (D3) dira s'il accompagne ce changement de format.

**Ce que ça change à la frise (décisions D4 et D5, prises le 2026-12-01).**
- « Les grosses boîtes » couvrent désormais 2015-2022.
- Une cinquième époque commence en 2023 : **Les beaux petits jeux**.
- « Le grand écart » (H8) n'est plus une époque : il décrit le marché pendant les deux dernières.

### Les limites

- **Peu d'années.** 2023-26 ne fait que quatre ans : il manque du recul pour savoir si le changement dure.
- **Étiquettes BGG en retard.** Les mentions de financement et de figurines sont posées par des bénévoles, parfois avec retard. Une partie du recul pourrait combler son retard dans les mois qui viennent. La taille de boîte, elle, vient de la fiche de l'édition et n'a pas ce défaut.
- **Captures de ventes irrégulières.** Elles couvrent 2011-2026, avec une seule capture en 2024.
- **Une tendance qui plafonne compte comme une rupture.** Prolonger une droite suppose que la hausse continuerait sans fin. Un plafond est un vrai changement, mais il est plus doux qu'un retournement.

### La recherche libre de ruptures (H1, exploratoire)

Le même module cherche aussi, sans hypothèse de départ, l'année qui explique le mieux un saut de niveau en plus de la tendance. Les dates trouvées varient selon l'indicateur, et souvent d'un tirage à l'autre. Les plus stables :
- **2017-2018** pour le coopératif et le solo dans le cœur, retrouvées dans 75 à 80 % des tirages ;
- **2016** pour le profil Initié dans le cœur ;
- **2024** pour le recul du financement en ligne, dans 91 % des tirages.

Il n'y a donc pas une date unique de rupture, mais deux zones : 2016-2018, puis 2023-2024. C'est cohérent avec une frontière d'époque en 2015 et une autre en 2023.

## Le prix des jeux qui se vendent

*Le jeu de l'époque actuelle se vend autour de 20 €, et le litre de boîte coûte plus cher.*

**La source.** Les captures archivées du classement des meilleures ventes Philibert (2011-2026) affichent un prix pour chaque produit. On garde le prix public, c'est-à-dire le plus haut affiché, avant remise. Il est lisible sur 83 % des lignes ; sous 5 €, c'est un déstockage et la ligne est écartée. Les prix sont ramenés en euros 2025 avec l'indice INSEE des prix (série 001763852).

| Année de capture | 2015-2016 | 2021-2023 | 2025 |
|---|---|---|---|
| Prix médian des meilleures ventes (€ 2025) | 32 € | 24-25 € | 21 € |

| Époque du jeu | Prix médian (€ 2025) | Prix au litre de boîte |
|---|---|---|
| Les grosses boîtes (2015-2022) | 32 € | 10 €/L |
| Les beaux petits jeux (depuis 2023) | 22,50 € | 14,50 €/L |

**Les limites.**
- Le nombre de captures varie beaucoup d'une année à l'autre : une seule en 2024, 8 en 2013.
- Le prix est celui d'une seule enseigne.
- Les époques d'avant 2015 n'apparaissent dans les captures qu'à travers leurs jeux qui se vendent encore : 54 jeux pour 2005-2014, et seulement 6 avant 2005.

## La boîte : comparer sur une seule source

Le cœur ne se compose pas de la même façon selon les époques. Avant 2011, il est fait presque entièrement de jeux primés (95 %), car le classement des ventes n'existe pas encore. Depuis 2015, les trois quarts sont des meilleures ventes. Or les meilleures ventes ont des boîtes plus petites que les jeux primés. Mesurée sur tout le cœur, la boîte rétrécit donc en partie parce que la source change.

| Époque | Boîte médiane, primés | Boîte médiane, meilleures ventes | Meilleures ventes de moins d'un litre |
|---|---|---|---|
| Les jeux passerelles (2005-2014) | 5,0 L | 4,0 L | 22 % |
| Les grosses boîtes (2015-2022) | 4,1 L | 3,5 L | 23 % |
| Les beaux petits jeux (depuis 2023) | 3,4 L | 1,1 L | 45 % |

La baisse existe dans les deux sources, mais c'est dans les meilleures ventes qu'elle est forte : ce que les gens achètent depuis 2023 tient dans une boîte trois fois plus petite. Le récit et le rapport comparent donc la boîte sur les meilleures ventes seules. La boîte est connue pour environ deux tiers des jeux.

## Une correction du score de visibilité

Les recherches Google d'un nom ambigu comptaient dans la visibilité. « Fight » renvoyait aux jeux vidéo de combat, « A la carte » et « Linq » à autre chose. Depuis le 2026-12-01, seuls les noms non ambigus comptent. Un jeu comme Trio garde sa visibilité grâce à ses ventes et à ses prix.

## Le beau : la couleur des couvertures

*En bref : les couvertures sont plus claires depuis 2015, pas plus colorées. 2023 n'y change presque rien.*

**L'échantillon.** 125 couvertures, 25 par époque, choisies par une règle et non par goût :
- époques 2 à 5 : les 25 jeux les plus visibles en France (prix, ventes, recherches) ;
- époque 1 : 25 classiques des placards (Monopoly, Cluedo, Mille Bornes, Puissance 4…).

13 jeux récents choisis à la main (Longue Vie au Roi, Melodies, Citadelles Duel…) sont mesurés à part ; ils ne changent pas les résultats.

Les images viennent du catalogue Society quand le jeu y est, sinon de la vignette BoardGameGeek. Chaque image est mesurée sur ses seuls pixels visibles ; une couverture détourée n'est pas lue avec un fond noir.

`python -m bgg_pipeline.france.couvertures --liste`, puis `--telecharger --society <catalogue.jsonl>`, puis `--dossier`.

| Époque | Luminosité médiane | Indice de couleur médian | Couvertures très colorées (indice > 80) |
|---|---|---|---|
| Les jeux de placard | 61 % | 82 | 52 % |
| La vague allemande | 58 % | 57 | 36 % |
| Les jeux passerelles | 58 % | 70 | 32 % |
| Les grosses boîtes | 68 % | 80 | 48 % |
| Les beaux petits jeux | 70 % | 74 | 40 % |

**Ce qui tient.** Les boîtes gagnent environ 12 points de luminosité entre la vague allemande et aujourd'hui. L'intervalle à 90 % (bootstrap, 2 000 tirages) va de 0 à 19 points. Le saut a lieu en 2015 (58 % → 68 %) ; les beaux petits jeux n'ajoutent que 2 points, ce qui est dans le bruit. La couverture claire est donc un marqueur de l'après-2015, pas de l'époque actuelle seule. Depuis 2015, un blanc cassé lumineux occupe environ 16 % de la surface des couvertures ; avant, le bleu nuit et le brun dominaient.

**Ce qui ne tient pas.** L'indice de couleur (Hasler et Süsstrunk) ne progresse pas de façon nette : les écarts entre époques restent dans le bruit, avec 25 jeux par époque. Le récit qui colle aux données : les jeux de grande surface étaient déjà très colorés, la vague allemande a éteint les couleurs, et elles reviennent depuis, sur des fonds plus clairs.

**Ce que la donnée ne voit pas.** Une vraie direction artistique, des illustrations signées, des dorures, un vernis sélectif, un carton plus épais, un thermoformage pensé : rien de tout cela ne se lit dans des pixels. Le rapport et la vidéo le montrent autrement, avec le mur des 125 couvertures rangées par époque. La donnée apporte la preuve mesurable (la lumière) ; l'image apporte le reste.

**Les limites.**
- L'époque 1 est mesurée sur les éditions actuelles des classiques, souvent refaites : elle dit à quoi ressemblent ces jeux aujourd'hui, pas en 1985.
- Ailleurs, la couverture est celle du catalogue Society ou la principale de BGG, pas toujours l'édition française d'origine.
- La luminosité et la couleur mesurent un style, pas la beauté.
