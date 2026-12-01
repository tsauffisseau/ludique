# Ce qu'on veut obtenir : le rapport Gemini face à nos données

*Rédigé le 2026-12-01, avant de construire le rapport Power BI.*

## En bref

- **Le cadrage s'élargit.** Le rapport devient une **analyse grand public** : comment le jeu de société a changé en France, pour ceux qui offrent des jeux à Noël. La vitrine Society devient une utilisation parmi d'autres, sur la dernière page.
- **Le rapport Gemini a été confronté à nos données.** Sur huit affirmations, trois sont confirmées, trois sont nuancées et deux sont démenties pour la France.
- **Le beau ne se mesure pas directement, mais deux traces se mesurent.** Les boîtes du cœur ont fondu de moitié depuis 2019. Les illustrateurs sont crédités sur presque tous les jeux depuis 2005. Une troisième trace, la couleur des couvertures, demande une collecte d'images que tu dois valider.
- **Une sixième époque se dessine depuis 2022-2023.** Le cœur quitte les grosses boîtes, et l'As d'Or crée la catégorie Initié. Les données vont dans le sens de ton intuition, mais elles sont encore jeunes (H10).

## 1. Le rapport Gemini, affirmation par affirmation

Le périmètre du tableau : les jeux sortis en français et décrits sur BGG, soit 10 298 jeux. Le « cœur » est le sous-ensemble choisi par le public français, c'est-à-dire les jeux primés, vendus ou recherchés.

| Affirmation de Gemini | Ce que disent nos données | Verdict |
|---|---|---|
| Le lancer de dés et déplacement (*Roll / Spin and Move*) s'effondre | 23 % des sorties avant 1995, 1 % depuis 2023. Mais le plus gros de la chute a lieu avant 2015. | Confirmé |
| La draft (*Open Drafting*) monte | 2 % avant 1995, 15 % en 2019-22 ; 24 % dans le cœur | Confirmé |
| La pose de tuiles et la construction de motifs (*Tile Placement*, *Pattern Building*) montent | Pose de tuiles : 9-10 % pendant 30 ans, 13 % depuis 2023. Motifs : stable vers 6 %. | Nuancé : faible pour la pose de tuiles, rien pour les motifs |
| En 2005-2015, les jeux lourds (complexité > 3) dominent le haut des classements | Vrai sur le classement BGG (des passionnés américains), faux en France : 5 à 16 % des jeux du cœur selon les époques, jamais plus | Démenti pour la France |
| Depuis 2018, les succès grand public ont une complexité de 1,6 à 2,1 | La médiane du cœur est à 2,0, mais elle y est depuis 2005. Le Jeu de l'année de l'As d'Or s'allège (1,89 avant 2005, 1,29 depuis 2019) pendant que l'Expert s'alourdit (2,81 → 3,36). | Nuancé : c'est le grand écart (H8), pas un glissement général |
| L'As d'Or crée la catégorie Initié en 2022 | Confirmé par le palmarès. Profil médian de ses lauréats : complexité 2,0, 45 minutes, exactement le « néofamilial » décrit par Gemini. | Confirmé |
| Les illustrateurs sont maintenant crédités | Jeux avec un illustrateur crédité : 47 % avant 1995, 80 % en 2005-14, 89 % depuis 2023. Dans le cœur, 95 à 98 % dès 2005. | Nuancé : le basculement date de 1995-2014, pas de 2018 |
| Le matériel monte en gamme | Les étiquettes matériel de BGG ne le montrent pas. Les figurines du cœur retombent de 7 % à 2 % depuis 2023. La mention « bois » est trop rare pour conclure. La taille des boîtes, elle, baisse nettement (section 2). | Non mesurable tel quel ; l'inverse pour le volume |

**Les chiffres de marché du rapport.**
- **624 M€ de jeux de société en 2025** : le chiffre est de Circana, repris par [CB News](https://www.cbnews.fr/node/99112). Ne pas le confondre avec le 1,1 Md€ cité ailleurs, qui inclut les puzzles ([Republik Retail](https://www.republik-retail.fr/strategie-retail/enseignes/pratiques/jeux-et-jouets-pourquoi-le-marche-francais-signe-une-annee-record-en-2025.html)).
- **33 % du jouet pour les kidultes** : chiffre de Circana repris par [Xerfi](https://www.xerfi.com/blog/les-kidultes-tirent-la-croissance-du-marche-des-jeux-et-jouets_2396), contre 26 % en 2021.
- **1 200 nouveautés par an** : non vérifié. BGG décrit environ 500 sorties en français par an en 2019-22, soit à peu près 40 % de ce volume.

**Les découpages d'époque comparés.** Gemini place l'explosion thématique et le financement participatif en 2010. Nos données placent ce basculement en 2015 : les jeux financés en ligne passent de 5 % des sorties (2005-14) à 17 % (2015-18). Nos dates tiennent donc mieux pour la France. Le reste des deux frises se recoupe.

**Ce qu'on ne reprend pas.**
- La note BGG (`bayesaverage`) et le nombre de possesseurs BGG (`owned`) : c'est le goût des passionnés américains, ce qui est exclu dès le cadrage.
- Le nuage de points « complexité contre note BGG » est gardé, mais avec la **visibilité française** à la place de la note.

## 2. Le beau : ce qui se mesure

Le beau lui-même ne se mesure pas, mais il laisse des traces.

| Trace | Mesure | Ce qu'on voit |
|---|---|---|
| **La boîte rapetisse** | Volume de la boîte de l'édition française (dimensions des versions BGG) | Cœur : médiane 4,3 L en 2015-18, 3,2 L en 2019-22, **1,9 L depuis 2023**. Les petites boîtes (moins d'un litre) passent de 17 % à 37 %, les grosses (plus de 5 L) de 43 % à 24 %. La baisse se voit sur les jeux primés (5,0 → 3,4 L) comme sur les meilleures ventes (4,0 → 1,1 L). |
| **L'illustration devient un métier crédité** | Part des jeux avec un illustrateur sur BGG | Déjà générale dans le cœur depuis 2005 (95 % et plus) : ce n'est pas un marqueur de l'époque actuelle |
| **La couleur des couvertures** | Teinte, saturation, luminosité, part d'espace clair, calculées sur les vignettes | Pas encore mesuré : il faut télécharger environ 10 000 vignettes BGG (voir la décision D3) |
| **Le jeu, objet qu'on offre** | Ventes de fin d'année, recherches Google en décembre | Déjà dans nos données (H4, page « L'attention du public ») |

**L'idée qui se dessine.** Le jeu actuel n'est pas « plus de matériel », c'est « plus beau dans moins de place » : une petite boîte soignée, qu'on offre et qu'on ouvre. C'est l'opposé de l'époque des grosses boîtes (2015-18). Ça rejoint ce que Society veut montrer.

## 3. Une sixième époque ? (H10)

**H10 : vers 2022-2023, le jeu qui perce devient petit et soigné.** Les données vont dans le sens de ton intuition (« post 2022 ») :

| Signal | 2019-22 | 2023-26 |
|---|---|---|
| Boîte médiane du cœur | 3,2 L | 1,9 L |
| Jeux financés en ligne dans le cœur | 26 % | 19 % (alors que le catalogue monte à 27 %) |
| Figurines dans le cœur | 7 % | 2 % |
| As d'Or | — | catégorie Initié (2022) |

**Les réserves.**
- Les années 2023-26 sont récentes : les étiquettes BGG s'ajoutent avec retard.
- Le cœur récent repose davantage sur les meilleures ventes, une source qui n'existe que depuis peu.

La rupture sera vérifiée par la détection automatique prévue pour H1, avant d'être inscrite dans la frise.

**Les noms possibles.** « L'ère néofamiliale » est le terme de Gemini ; il est proche du vocabulaire de l'As d'Or (Initié). « Les beaux petits jeux » est plus parlant pour le grand public, et « Le jeu-cadeau » est une autre piste.

## 4. Le rapport visé

Titre de travail : **« 40 ans de jeux de société en France »**. Les six pages de la [maquette](03_maquette_rapport.md) restent, réordonnées pour raconter une histoire grand public.

| Page | Question | Visuels principaux | Nouveau par rapport à la maquette |
|---|---|---|---|
| 1. Les époques | Quelles grandes périodes, avec quels jeux emblématiques ? | Frise des époques, sorties en français par an, jeux typiques | Sixième époque si H10 tient |
| 2. Ce qui a changé dans la boîte | Plus court, plus petit, plus accessible ? | Durée, âge, joueurs, **taille de boîte**, illustrateurs crédités, par époque | Taille de boîte, illustrateurs |
| 3. Les mécaniques | Qu'est-ce qu'on fait pendant une partie ? | Aires empilées à 100 % sur 40 ans (dés et déplacement, draft, coopération, solo, plis) | Le visuel de Gemini, sur nos données |
| 4. Le grand écart | Le marché se coupe-t-il en deux ? | Nuage complexité × visibilité française par époque (lecture animée), **segments As d'Or** | Segments tirés des catégories de l'As d'Or (Enfant, Jeu de l'année, Initié, Expert) au lieu de seuils inventés |
| 5. L'attention du public | Qu'est-ce qui intéresse les Français, et combien de temps ? | Recherches Google, présence dans les ventes, pics de décembre | — |
| 6. La vitrine Society | Quels jeux mettre en avant, et pourquoi ? | Classement de la vitrine, phrase affichée, fiche jeu | Bonus de fraîcheur (D2) |

**Les segments As d'Or.** Les jurés de l'As d'Or découpent déjà le marché en quatre publics. Le profil médian de leurs lauréats et nommés depuis 2019 :
- Enfant : complexité 1,1, 20 minutes ;
- Jeu de l'année : 1,3, 30 minutes ;
- Initié : 2,0, 45 minutes ;
- Expert : 3,4, 2 heures.

Classer chaque jeu dans le segment dont il est le plus proche donne une segmentation française, fondée sur un jury, plutôt que les seuils inventés par Gemini.

**Le modèle de données change peu.** Pour couvrir ces pages, il faut ajouter :
- la taille de boîte de l'édition française dans `dim_jeu` ;
- le nombre d'illustrateurs crédités dans `dim_jeu` ;
- une table `dim_segment` et le segment de chaque jeu ;
- plus tard, une table de couleurs des couvertures si D3 est validée.

## Décisions à prendre

*Mise à jour du 2026-12-01.*
- **D3 est validée.** Le code est prêt, mais la collecte attend la relecture des conditions d'utilisation des images BGG.
- **H10 est testée** ([résultat](06_analyses.md)) : partiellement confirmée, D4 et D5 restent ouvertes.

| | Question | Recommandation |
|---|---|---|
| D3 | Analyser la couleur des couvertures ? Cela veut dire télécharger environ 10 000 vignettes BGG et calculer teinte, saturation, luminosité et espace clair en local. Seuls les chiffres seraient gardés et publiés, jamais les images. | Oui, après vérification des conditions d'utilisation des images BGG. C'est la seule mesure directe de l'esthétique. |
| D4 | Ajouter une sixième époque à partir de 2022-2023 ? | La tester (H10) avant de l'inscrire dans la frise |
| D5 | Le nom de l'époque actuelle | À choisir parmi « L'ère néofamiliale », « Les beaux petits jeux », « Le jeu-cadeau » ou une autre idée |
