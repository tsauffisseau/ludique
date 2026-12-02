# Phase 3 : la maquette du rapport Power BI

> On dessine le rapport avant de le construire. Chaque page répond à une question de la [note de cadrage](01_note_de_cadrage.md), et chaque visuel dit de quelle donnée il a besoin. Le modèle de données (phase 4) se déduit de cette maquette, pas l'inverse.

## En bref

- **Six pages, pour trois lecteurs.**
  - Le grand public lit l'histoire : *Les époques*, *Le grand écart*, *L'attention du public*.
  - Un créateur regarde ce qui monte : *Les mécaniques*.
  - Society décide : *La vitrine*, puis la *Fiche jeu* d'un candidat.
- **Une couleur par source, la même sur toutes les pages** :
  - bleu pour le catalogue en français ;
  - orange pour les jeux primés ;
  - vert pour les meilleures ventes.
- **Le seuil de notes BGG devient un filtre du rapport** (30, 100 ou 500 notes). Le biais de sélection du cercle élargi se teste à l'écran, au lieu d'être caché dans le code.
- **Les deux scores de la vitrine sont définis ici**, à valider en phase 5 :
  - le score de modernité : la distance d'un jeu au profil des jeux qui percent aujourd'hui ;
  - le score de vitrine : modernité et visibilité en France combinées.

Les images sont des **maquettes fil de fer**. Les formes et les « xx » ne sont pas des chiffres. Les numéros entourés renvoient au tableau sous chaque page. Script : [draw_mockup.py](../scripts/draw_mockup.py).

## Le parcours

| Lecteur | Il arrive sur | Il repart avec |
|---|---|---|
| Society (la vitrine de l'app) | La vitrine → Fiche jeu | Une liste de jeux à mettre en avant, une raison lisible pour chacun, un export pour la case `showcase` |
| Un créateur ou un éditeur | Les mécaniques → La vitrine filtrée sur une mécanique | Ce qui est devenu la norme, ce qui recule, des jeux récents qui l'illustrent |
| Le grand public (Instagram, LinkedIn) | Les époques → Le grand écart → L'attention du public | Une histoire en trois images |

## Règles communes

- **Les filtres sont en haut à droite**, sur une ligne. Ils ne s'appliquent qu'à la page, sauf le seuil de notes BGG, qui est synchronisé entre les pages.
- **Couleurs fixes par entité** : catalogue `#257de0`, primés `#f47230`, ventes `#00b894`. Une source garde sa couleur même quand un filtre en retire une autre. Les quantités sont en dégradé d'un seul bleu. Thème Power BI : [theme_ludique.json](../powerbi/theme_ludique.json).
- **Lisibilité** :
  - au moins deux séries → une légende, et une étiquette au bout de chaque courbe ;
  - pas de double axe ;
  - une infobulle sur chaque visuel ;
  - chaque visuel est consultable en tableau (« Afficher comme tableau »).
- **Le contexte est rappelé sur chaque visuel** : la source et le nombre de jeux, pour qu'une capture d'écran reste honnête une fois sortie du rapport.

## Page 1 : Les époques

*Peut-on découper l'histoire du jeu de société en périodes, et qu'est-ce qui les distingue ?* Hypothèses H1, H2 et H7.

![Maquette, page Les époques](img/maquette_p1.png)

| N° | Visuel | Ce qu'il montre | Mesures |
|---|---|---|---|
| 1 | Aire annuelle, bandes d'époques, triangles | Le volume de jeux publiés en français chaque année, les époques nommées en fond, les jeux primés en repère | `Jeux publiés`, `Jeux primés` |
| 2 | Quatre cartes | L'époque sélectionnée face à la précédente : durée médiane, part des jeux courts, coopératifs, solo | `Durée médiane`, `Part 30 min ou moins`, `Part coop`, `Part solo`, et leurs écarts |
| 3 | Trois petits graphiques, trois séries | Le même indicateur dans les trois sources, période par période | les mêmes, par source |

Les bandes d'époques viennent d'une table `dim_epoque`. Au départ, ce sont les noms de travail de la note de cadrage. Quand la détection de ruptures (H1) aura parlé, seules les dates de cette table changeront : la page restera la même.

## Page 2 : Le grand écart

*Le catalogue en français s'alourdit-il pendant que les jeux qui percent s'allègent ?* Hypothèse H8.

![Maquette, page Le grand écart](img/maquette_p2.png)

| N° | Visuel | Ce qu'il montre | Mesures |
|---|---|---|---|
| 1 | Courbes, trois sources | La complexité (ou la durée, au choix du filtre *Mesure*) par période, et l'écart entre catalogue et primés | `Complexité médiane`, `Durée médiane`, `Écart catalogue - primés` |
| 2 | Barres empilées à 100 % | La répartition des durées par période, catalogue contre cœur (primés et ventes) | `Part par classe de durée` |
| 3 | Barres | Le taux de percée : la part des jeux sortis en français qui entrent dans le cœur | `Taux de percée` |
| 4 | Texte généré | Trois phrases recalculées selon les filtres. La phrase sur le seuil dit si la tendance **tient ou s'inverse** à 500 notes | mesures texte (DAX) |

C'est la page du test de robustesse. Changer le seuil de notes BGG redessine le catalogue sans toucher aux primés ni aux ventes. La règle de la note de cadrage s'y voit : une tendance qui change de sens selon le seuil n'est pas publiée.

## Page 3 : Les mécaniques

*Quelles mécaniques sont devenues la norme, lesquelles reculent ?* Hypothèses H3, H7 et H9, décision D4.

![Maquette, page Les mécaniques](img/maquette_p3.png)

| N° | Visuel | Ce qu'il montre | Mesures |
|---|---|---|---|
| 1 | Haltères (deux points par ligne) | La part de chaque mécanique en période A (gris) et B (bleu), triée par évolution | `Part mécanique`, `Évolution (points)` |
| 2 | Carte de chaleur | Toutes les périodes d'un coup, pour voir si une hausse est régulière ou un pic | `Part mécanique` |
| 3 | Deux cartes | La mécanique qui monte le plus, celle qui recule le plus | `Mécanique en tête de l'évolution` |
| 4 | Lien | Un clic sur une mécanique ouvre la vitrine filtrée sur les jeux récents qui l'utilisent | extraction (*drill-through*) |

Le filtre *Cercle* bascule entre le catalogue et le cœur. C'est la question laissée ouverte par H9 : le solo monte dans le catalogue, mais le public le choisit-il ?

## Page 4 : L'attention du public

*Combien de temps un jeu reste-t-il dans les recherches des Français ?* Hypothèse H4.

![Maquette, page L'attention du public](img/maquette_p4.png)

| N° | Visuel | Ce qu'il montre | Mesures |
|---|---|---|---|
| 1 | Courbes mensuelles, trois jeux au plus | L'intérêt Google en indice Dixit, avec un classique en pointillé pour repère (Mille Bornes par défaut) | `Indice Dixit` |
| 2 | Barres par génération | La demi-vie médiane de l'intérêt après le pic. Si H4 tient, elle raccourcit | `Demi-vie médiane (mois)` |
| 3 | Barres par mois | Le mois du pic. Novembre et décembre sont mis en avant | `Jeux par mois de pic` |
| 4 | Deux cartes | La part des pics entre novembre et janvier ; le nombre de jeux mesurables sur le total | `Part pics de Noël`, `Jeux mesurables` |

Trois courbes au plus : au-delà, on ne distingue plus les couleurs. Les jeux non mesurables (trop peu cherchés, homonymes, pic avant la sortie) sont exclus des visuels et comptés dans la carte 4.

## Page 5 : La vitrine

*Quels jeux Society doit-il mettre en avant, et pourquoi ?* Décisions D1, D2 et D3.

![Maquette, page La vitrine](img/maquette_p5.png)

| N° | Visuel | Ce qu'il montre | Mesures |
|---|---|---|---|
| 1 | Nuage de points en quatre zones | Chaque jeu placé selon sa modernité (horizontal) et sa visibilité en France (vertical). En haut à droite : les candidats. En haut à gauche : les classiques que tout le monde connaît. En bas à droite : les jeux modernes encore peu vus | `Score de modernité`, `Score de visibilité` |
| 2 | Tableau trié | Les candidats : année de l'édition française, durée, trois signaux (prix, ventes, recherches), score, et la raison en une phrase | `Score de vitrine`, `Raison vitrine` |

Le filtre *Déjà en vitrine* demande la liste des jeux que Society met déjà en avant. C'est un fichier de référence de l'app, pas des données d'usage. Sans ce filtre, la décision D3 (les jeux récents qui manquent) n'est pas possible. Un clic droit sur un jeu ouvre sa fiche.

## Page 6 : Fiche jeu (extraction)

*Ce jeu est-il de son époque, de la nôtre, et pourquoi le montrer ?*

![Maquette, page Fiche jeu](img/maquette_p6.png)

| N° | Visuel | Ce qu'il montre | Mesures |
|---|---|---|---|
| 1 | Carte d'identité | Les premières éditions française et mondiale, l'éditeur français, la durée, les joueurs, l'âge, l'époque de naissance, les mécaniques | attributs de `dim_jeu` |
| 2 | Barres à repères | Le jeu face à la norme de son époque (gris) et à la norme actuelle (noir), sur quatre critères | `Norme de l'époque`, `Norme actuelle` |
| 3 | Frise | Sa vie en France : les recherches, les prix (triangles) et les semaines en meilleures ventes (carrés) | `Indice Dixit`, `Prix`, `Semaines en meilleures ventes` |
| 4 | Texte | La raison affichée dans l'app, et les deux scores | `Raison vitrine`, scores |

## Les deux scores, première définition

C'est la proposition qui remplacera le bonus de récence en escalier (D2). Elle sera calibrée en phase 5 sur les jeux du cœur.

**Score de modernité (0 à 100).** Il mesure à quel point un jeu ressemble aux jeux qui percent depuis 2019, quelle que soit sa date de sortie. Un jeu de 2015 peut donc déjà être « moderne ».

1. La norme actuelle est le profil médian des jeux du cœur sortis en français depuis 2019. Il tient compte de la durée (en échelle logarithmique), de la complexité, de l'âge minimum et du nombre de joueurs maximum.
2. On mesure l'écart du jeu à cette norme, critère par critère, en unités d'écart type.
3. On ajoute un bonus pour chaque mécanique en forte hausse (page 3) que le jeu utilise.
4. Score = 100 × (1 − distance ramenée entre 0 et 1).

**Score de visibilité (0 à 100).** Il mesure si le public français a vu le jeu. Il retient le plus fort de trois signaux, chacun ramené entre 0 et 1 :

- un prix ou une nomination, pondéré par l'ancienneté ;
- les semaines passées dans les meilleures ventes ;
- le pic de recherche Google en indice Dixit.

**Score de vitrine.** Il combine les deux. Les classiques déjà connus de tous en sont exclus : un jeu publié en français avant 2005 et très recherché aujourd'hui (Uno, Mille Bornes) n'a pas besoin de vitrine.

La raison affichée est fabriquée à partir des signaux les plus forts, par exemple : « Jeu de l'époque actuelle : 20 minutes, coopératif, primé en 2024. »

## Ce que la maquette demande au modèle de données

Ces besoins sont l'entrée de la phase 4 (schéma en étoile).

| Table | Grain | Sert aux pages |
|---|---|---|
| `dim_jeu` | Un jeu (cercle élargi et cœur) : attributs BGG, première édition française, éditeur français, indicateur « dans le cœur », nombre de notes BGG, scores | toutes |
| `dim_epoque` | Une époque nommée, avec ses dates de début et de fin, et les périodes d'analyse | 1, 2, 3, 6 |
| `dim_mecanique` + `pont_jeu_mecanique` | Une mécanique, avec son nom français ; une ligne par couple jeu-mécanique | 1, 3, 6 |
| `dim_editeur` + `pont_jeu_editeur` | Un éditeur français ; une ligne par couple jeu-éditeur | 6, et une future page Éditeurs |
| `dim_date` | Un mois | 4, 6 |
| `fait_prix` | Un jeu × un prix × une année, avec le statut (lauréat ou nommé) | 1, 2, 5, 6 |
| `fait_ventes` | Un jeu × une capture de la page des meilleures ventes, avec le rang | 1, 2, 5, 6 |
| `fait_recherches` | Un jeu × un mois, en indice Dixit | 4, 6 |
| `fait_recherches_jeu` | Un jeu : pic, mois du pic, demi-vie, mesurable ou non | 4, 5 |
| `ref_vitrine_society` | Un jeu déjà en vitrine dans l'app | 5 |
| `param_seuil_notes` | Les valeurs 30, 100 et 500 (paramètre de champ) | 1, 2, 3 |

Deux choix sont déjà faits :

- **les mécaniques et les éditeurs passent par des tables de pont**, car un jeu en a plusieurs ;
- **le seuil de notes ne filtre que le catalogue**. Les jeux primés, vendus ou recherchés restent dans le cœur, quel que soit leur nombre de notes sur BGG.

## L'outil : Power BI sans licence payante

- **Power BI Desktop est gratuit**, sur Windows, et ne demande pas de compte. Il suffit pour construire tout le rapport.
- **Le fichier versionné sera un modèle `.pbit`**, sans données, et pas un `.pbix`. Un `.pbix` embarque les données importées, donc des données BGG, que la licence interdit de redistribuer. Le `.pbit` contient le modèle, les mesures et les pages. Quiconque reconstruit les données avec le pipeline peut l'ouvrir.
- **Le portfolio montre le rapport en captures et en courte vidéo** dans le README. Pas besoin du service en ligne.
- **Publier en ligne** demande un compte professionnel ou scolaire : Microsoft refuse les adresses Gmail ou Outlook.com à l'inscription au service Power BI. Le plus simple serait alors un essai Microsoft 365, qui crée une adresse en `onmicrosoft.com`. « Publier sur le web » rend le rapport public, sans connexion. C'est à éviter ici, toujours à cause de la licence BGG.

## Hors maquette, pour plus tard

- Une page **Éditeurs** : la concentration des succès, et les éditeurs français face aux localisations de jeux financés en ligne. Elle ne répond à aucune décision de Society, donc elle n'est pas prioritaire.
- Des visuels pour **Instagram et LinkedIn**, au format carré ou vertical. Ils seront tirés des pages 1, 2 et 4 en phase 6, pas faits dans Power BI.
