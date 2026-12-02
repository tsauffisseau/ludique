# Dictionnaire des données

> Généré par `python -m bgg_pipeline.france.star` à partir de [dbt/models/marts/schema.yml](../dbt/models/marts/schema.yml). Ne pas éditer à la main : modifier le YAML, puis relancer. Le contexte et les choix sont dans [04_modele_donnees.md](04_modele_donnees.md).

**127 tests exécutés sur la vraie donnée, 0 en échec.**

| Table | Grain | Lignes |
|---|---|---:|
| [`dim_jeu`](#dim_jeu) | un jeu BGG | 31 843 |
| [`dim_segment`](#dim_segment) | un segment | 4 |
| [`dim_cercle`](#dim_cercle) | un cercle | 4 |
| [`pont_jeu_cercle`](#pont_jeu_cercle) | un jeu dans un cercle | 12 280 |
| [`fait_couverture`](#fait_couverture) | une couverture | 138 |
| [`ref_palette_epoque`](#ref_palette_epoque) | une couleur d'une époque | 30 |
| [`dim_epoque`](#dim_epoque) | une époque | 5 |
| [`dim_annee`](#dim_annee) | une année | 303 |
| [`dim_periode`](#dim_periode) | une période | 11 |
| [`dim_mois`](#dim_mois) | un mois | 276 |
| [`dim_mecanique`](#dim_mecanique) | une mécanique BGG | 197 |
| [`dim_editeur`](#dim_editeur) | un éditeur (nom tel qu'écrit sur BGG) | 2 048 |
| [`dim_prix`](#dim_prix) | un prix × une catégorie | 11 |
| [`pont_jeu_mecanique`](#pont_jeu_mecanique) | un jeu × une mécanique | 108 288 |
| [`pont_jeu_editeur`](#pont_jeu_editeur) | un jeu × un éditeur français | 14 687 |
| [`fait_sortie_fr`](#fait_sortie_fr) | un jeu publié en français (sa première édition française) | 10 298 |
| [`fait_prix`](#fait_prix) | une citation d'un jeu à un prix une année (lauréat, nommé, recommandé) | 689 |
| [`fait_ventes`](#fait_ventes) | une ligne d'un classement capturé (une date × un rang) | 1 592 |
| [`fait_recherches`](#fait_recherches) | un jeu × un mois | 54 725 |
| [`fait_attention_jeu`](#fait_attention_jeu) | un jeu suivi dans Google Trends | 188 |
| [`ref_vitrine_society`](#ref_vitrine_society) | un jeu en vitrine | 0 |
| [`param_seuil_notes`](#param_seuil_notes) | un seuil | 3 |

## dim_jeu

Un jeu de société, identifié par son identifiant BoardGameGeek. Réunit le cercle élargi (jeux classés sur BGG), le cœur (jeux primés ou vendus en France) et les jeux témoins de Google Trends. Une ligne -1 « Jeu non rapproché » reçoit les faits sans jeu identifié.

*Grain* : un jeu BGG. *Sources* : BGG XML API (thing, versions), palmarès, meilleures ventes, Google Trends.

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `jeu_id` | bigint | Identifiant BGG du jeu. -1 pour le membre inconnu. | 100 % | unique, not_null |
| `nom_bgg` | string | Nom principal sur BGG, souvent anglais. | 100 % | not_null |
| `nom_fr` | string | Titre français tel que les sources françaises l'écrivent : As d'Or le plus récent, sinon meilleures ventes, sinon requête Google Trends. Vide hors du cœur et pour les jeux primés seulement en Allemagne. | 2 % |  |
| `nom_affiche` | string | Le nom français s'il existe, sinon le nom BGG. C'est le nom montré dans le rapport. | 100 % | not_null |
| `annee_sortie` | int | Année de première publication, tous pays confondus (BGG). | 99 % |  |
| `annee_edition_fr` | int | Année de la première édition française connue de BGG (versions en français). Une année plus de deux ans avant la sortie est tenue pour une erreur de saisie et ignorée. | 31 % |  |
| `annee_ref` | int | Année de référence pour le public français : l'édition française si elle est connue, sinon l'année de sortie (note de cadrage, « L'année qui compte »). | 99 % |  |
| `delai_traduction_ans` | int | Années entre la sortie et la première édition française. Négatif ou nul si le jeu est sorti d'abord en France. | 31 % |  |
| `periode_naissance` | string | Période d'analyse de l'année de référence, en texte (fiche jeu). Attribut descriptif : les visuels par période passent par dim_annee et l'année de chaque fait. | 99 % |  |
| `epoque_naissance` | string | Époque nommée de l'année de référence, en texte (fiche jeu, score de vitrine). | 99 % |  |
| `a_edition_fr` | boolean | Vrai si BGG recense au moins une édition en français. Définit le catalogue en français. | 100 % | not_null |
| `est_prime` | boolean | Vrai si le jeu est lauréat, nommé ou recommandé à l'As d'Or ou à un prix allemand (rapprochement fiable). | 100 % | not_null |
| `est_vendu` | boolean | Vrai si le jeu apparaît au moins une fois dans les meilleures ventes capturées (rapprochement fiable). | 100 % | not_null |
| `dans_coeur` | boolean | Primé ou vendu. Le cœur = les jeux que le public français a vus. | 100 % | not_null |
| `est_temoin` | boolean | Jeu témoin de Google Trends (classiques et repères modernes). | 100 % | not_null |
| `duree_min` | double | Durée de partie annoncée par l'éditeur, en minutes (BGG playing_time). | 96 % |  |
| `duree_classe` | string | Classe de durée. | 96 % | accepted_values |
| `joueurs_min` | int | Nombre minimum de joueurs. | 100 % |  |
| `joueurs_max` | int | Nombre maximum de joueurs. | 99 % |  |
| `age_min` | int | Âge minimum annoncé. | 94 % |  |
| `complexite` | double | Complexité moyenne votée sur BGG (1 à 5), seulement si au moins 10 votes. Un vote de passionnés, tiré vers le haut : à comparer entre jeux, pas à lire dans l'absolu. | 45 % |  |
| `nb_votes_complexite` | int | Nombre de votes de complexité sur BGG. | 100 % |  |
| `nb_notes_bgg` | int | Nombre de notes BGG. Sert au filtre de seuil (30, 100, 500) du cercle élargi, pas à juger le jeu. | 100 % |  |
| `rang_bgg` | int | Rang BGG du jour de collecte. Comparaison seulement (H5), jamais une mesure de qualité. | 100 % |  |
| `est_coop` | boolean | Mécanique BGG « Cooperative Game ». | 100 % | not_null |
| `est_solo` | boolean | Mécanique BGG « Solo / Solitaire Game ». | 100 % | not_null |
| `nb_langues` | int | Nombre de langues dans lesquelles BGG recense une édition. | 99 % |  |
| `editeurs_fr` | string | Éditeurs des éditions françaises, séparés par « | » (affichage ; l'analyse passe par pont_jeu_editeur). | 32 % |  |
| `url_bgg` | string | Lien vers la fiche BGG. | 100 % |  |
| `volume_boite_l` | double | Volume de la boîte de l'édition française, en litres (médiane des éditions mesurées sur BGG ; hors de 0,05 à 60 litres, erreur de saisie ignorée). Vide si aucune édition française n'est mesurée. | phase 5 |  |
| `taille_boite` | string | Classe de volume de la boîte. | phase 5 | accepted_values |
| `nb_illustrateurs` | bigint | Nombre d'illustrateurs crédités sur BGG (« (Uncredited) » exclu). | phase 5 |  |
| `est_finance_participatif` | boolean | Le jeu appartient à une famille BGG « Crowdfunding » (Kickstarter, Gamefound…). | phase 5 |  |
| `a_figurines` | boolean | Le jeu appartient à la famille BGG « Components - Miniatures ». | phase 5 |  |
| `segment_id` | int | Public visé, d'après le centre As d'Or le plus proche (complexité, durée, âge). Vide si l'un des trois manque. | phase 5 | → dim_segment |
| `est_suivi_recherches` | boolean | Le jeu a une courbe Google Trends (fait_attention_jeu), pour la page L'attention du public. | phase 5 |  |
| `prix_median_constant` | double | Prix public médian du jeu dans les captures des meilleures ventes, en euros 2025 (corrigé de l'inflation, indice INSEE). Vide si le jeu n'est jamais apparu avec un prix lisible. | phase 5 |  |
| `score_modernite` | double | Ressemblance aux jeux qui percent depuis 2019 plutôt qu'à ceux d'avant, de 0 à 100 (50 = neutre). Somme des poids de ses critères (int_modernite_poids), passée dans une sigmoïde. Vide si moins de deux attributs connus. | phase 5 | dbt_utils.accepted_range |
| `score_visibilite` | double | Le plus fort des trois signaux français, de 0 à 100 : prix (pondéré par le statut, le pays et l'ancienneté), captures de ventes et pic Google (échelle logarithmique). | phase 5 | dbt_utils.accepted_range |
| `score_fraicheur` | double | Récence de l'année de référence, de 0 à 100 : 100 pour l'année en cours, divisée par deux tous les 6 ans (2020 : 50, 2014 : 25). | phase 5 | dbt_utils.accepted_range |
| `score_vitrine` | double | Moyenne géométrique de la modernité et de la visibilité, multipliée par un bonus de fraîcheur continu (0,6 + 0,4 x fraîcheur / 100). Seulement pour les jeux publiés en français depuis 2005 : avant, ce sont des classiques déjà connus. | phase 5 | dbt_utils.accepted_range |
| `raison_vitrine` | string | Phrase affichée dans Society, par exemple « Jeu de l’époque actuelle : 20 minutes, coopératif, As d'Or 2021 ». Vide si le score de vitrine est nul. | phase 5 |  |

## dim_segment

Les quatre publics de l'As d'Or (Enfant, Jeu de l'année, Initié, Expert), avec le profil médian de leurs lauréats et nommés depuis 2016. Chaque jeu rejoint le plus proche.

*Grain* : un segment. *Sources* : palmarès As d'Or, attributs BGG.

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `segment_id` | int | 1 Enfant, 2 Familial, 3 Initié, 4 Expert. | 100 % | unique, not_null |
| `segment` | string | Nom affiché du segment. | 100 % |  |
| `categorie_as_dor` | string | Catégorie de l'As d'Or qui définit le segment. | 100 % |  |
| `nb_jeux_reference` | bigint | Lauréats et nommés qui définissent le centre. | 100 % |  |
| `centre_complexite` | double | Complexité médiane des jeux de référence. | 100 % |  |
| `centre_duree_min` | double | Durée médiane des jeux de référence, en minutes. | 100 % |  |
| `centre_age_min` | double | Âge minimum médian des jeux de référence. | 100 % |  |

## dim_cercle

Les cercles de jeux que le rapport compare : catalogue, cœur, primés, meilleures ventes.

*Grain* : un cercle. *Sources* : règles du rapport.

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `cercle_id` | int | 1 Catalogue, 2 Cœur, 3 Primés, 4 Meilleures ventes. | 100 % | unique, not_null |
| `cercle` | string | Nom affiché. | 100 % |  |
| `description` | string | Ce que contient le cercle. | 100 % |  |

## pont_jeu_cercle

Les cercles de chaque jeu publié en français. Un jeu primé et vendu a trois lignes (catalogue, cœur, primés, ventes). Filtre les jeux dans les deux sens dans Power BI.

*Grain* : un jeu dans un cercle. *Sources* : dim_jeu.

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `jeu_id` | bigint | Le jeu. | 100 % | not_null, → dim_jeu |
| `cercle_id` | int | Le cercle. | 100 % | not_null, → dim_cercle |

## fait_couverture

Les couvertures mesurées pour « L'ère du beau » : 25 jeux par époque choisis par une règle (les plus visibles en France ; classiques pour l'époque 1), plus des choix perso à écarter des comparaisons. Image : catalogue Society, sinon vignette BoardGameGeek.

*Grain* : une couverture. *Sources* : couvertures Society et BoardGameGeek, mesurées par couvertures.py.

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `jeu_id` | bigint | Identifiant BGG du jeu (pas toujours dans dim_jeu pour les choix perso récents). | 100 % | unique, not_null |
| `epoque_id` | int | Époque du jeu dans l'échantillon. | 100 % | not_null, → dim_epoque |
| `rang` | int | Rang dans l'époque (visibilité décroissante ; ordre de la liste pour les classiques). | 100 % |  |
| `nom_affiche` | string | Nom du jeu. | 100 % |  |
| `est_choix_perso` | boolean | Jeu ajouté à la main, hors de la règle de choix. | 100 % |  |
| `image_url` | string | Adresse de l'image de la couverture. | 100 % |  |
| `luminosite` | double | Luminosité moyenne des pixels visibles, de 0 à 1. | 100 % | dbt_utils.accepted_range |
| `saturation` | double | Saturation moyenne des pixels visibles, de 0 à 1. | 100 % |  |
| `indice_couleur` | double | Indice de couleur de Hasler et Süsstrunk (0 = gris, plus de 100 = très vif). | 100 % |  |
| `part_claire` | double | Part des pixels presque blancs. | 100 % |  |
| `part_sombre` | double | Part des pixels presque noirs. | 100 % |  |

## ref_palette_epoque

La palette de chaque époque : les six couleurs dominantes des 25 couvertures de la règle, chacune pesant autant, de la plus présente à la moins présente.

*Grain* : une couleur d'une époque. *Sources* : fait_couverture (images).

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `epoque_id` | int | L'époque. | 100 % | → dim_epoque |
| `rang` | int | 1 = la couleur la plus présente. | 100 % |  |
| `couleur` | string | Code hexadécimal de la couleur. | 100 % |  |
| `part` | double | Part des pixels de l'époque proche de cette couleur. | 100 % |  |

## dim_epoque

Les époques nommées. Dates et noms provisoires (note de cadrage, section 12) : la détection de ruptures (H1) remplacera les dates, sans changer la structure.

*Grain* : une époque. *Sources* : seed (à la main).

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `epoque_id` | int | Identifiant, dans l'ordre chronologique. | 100 % | unique, not_null |
| `nom` | string | Nom de l'époque. | 100 % | unique, not_null |
| `annee_debut` | int | Première année incluse. Vide pour la première époque (« avant 1995 »). | 80 % |  |
| `annee_fin` | int | Dernière année incluse. | 100 % | not_null |
| `jeux_typiques` | string | Exemples pour les légendes. | 100 % |  |
| `statut` | string | provisoire, ou validée par un test de rupture (H1, H10). | 100 % | accepted_values |
| `pourquoi` | string | Une phrase sur ce qui explique l'époque (marché, distribution, format). Récit, à étayer par des sources. | phase 5 |  |
| `annees` | string | Les années en clair (« 1995-2004 », « depuis 2023 »), pour les cartes du rapport. | phase 5 |  |

## dim_annee

Le calendrier annuel commun à tous les faits. Chaque fait relie sa propre année (parution française, palmarès, capture des ventes, mois de recherche) à cette table, ce qui permet de comparer les sources période par période sans chemin de filtre ambigu.

*Grain* : une année. *Sources* : généré.

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `annee` | int | L'année. | 100 % | unique, not_null |
| `periode_id` | int | Période d'analyse. | 100 % | not_null, → dim_periode |
| `epoque_id` | int | Époque nommée. | 100 % | not_null, → dim_epoque |

## dim_periode

Les périodes d'analyse, plus fines que les époques, communes à toutes les sources.

*Grain* : une période. *Sources* : seed (à la main).

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `periode_id` | int | Identifiant, dans l'ordre chronologique (sert au tri dans Power BI). | 100 % | unique, not_null |
| `libelle` | string | Libellé court, par exemple « 2019-22 ». | 100 % | unique, not_null |
| `annee_debut` | int | Première année incluse. Vide pour « avant 1970 ». | 91 % |  |
| `annee_fin` | int | Dernière année incluse. | 100 % | not_null |

## dim_mois

Calendrier mensuel, de janvier 2004 (début de Google Trends) à décembre 2026.

*Grain* : un mois. *Sources* : généré.

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `mois_id` | date | Premier jour du mois. | 100 % | unique, not_null |
| `annee` | int | Année (relie le mois au calendrier annuel). | 100 % | not_null, → dim_annee |
| `mois` | int | Numéro du mois (1 à 12). | 100 % | not_null |
| `libelle` | string | Libellé court, par exemple « déc. 2024 ». | 100 % | not_null |
| `saison_fetes` | boolean | Vrai de novembre à janvier, quand tombent 76 % des pics de recherche. | 100 % | not_null |

## dim_mecanique

Les mécaniques de jeu de BGG, avec un nom français pour les plus fréquentes.

*Grain* : une mécanique BGG. *Sources* : BGG (liens mechanic), seed mecaniques_fr.csv.

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `mecanique_id` | bigint | Identifiant BGG de la mécanique. | 100 % | unique, not_null |
| `nom_bgg` | string | Nom anglais sur BGG. | 100 % | not_null |
| `nom_affiche` | string | Nom français s'il est traduit, sinon le nom BGG. | 100 % | not_null |

## dim_editeur

Les éditeurs des éditions françaises recensées sur BGG.

*Grain* : un éditeur (nom tel qu'écrit sur BGG). *Sources* : BGG (versions en français).

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `editeur_id` | int | Identifiant technique, attribué par ordre alphabétique. | 100 % | unique, not_null |
| `nom` | string | Nom de l'éditeur. | 100 % | unique, not_null |

## dim_prix

Un prix et sa catégorie (As d'Or Jeu de l'année, Kennerspiel des Jahres…).

*Grain* : un prix × une catégorie. *Sources* : seeds/awards.csv.

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `prix_id` | string | Code du prix et de la catégorie. | 100 % | unique, not_null |
| `prix` | string | Nom du prix. | 100 % | not_null |
| `categorie` | string | Nom de la catégorie. | 100 % | not_null |
| `pays` | string | Pays du prix. | 100 % | accepted_values |
| `public` | string | Public visé par la catégorie. | 100 % | accepted_values |

## pont_jeu_mecanique

Les mécaniques de chaque jeu (un jeu en a plusieurs).

*Grain* : un jeu × une mécanique. *Sources* : BGG (liens mechanic).

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `jeu_id` | bigint | Le jeu. | 100 % | not_null, → dim_jeu |
| `mecanique_id` | bigint | La mécanique. | 100 % | not_null, → dim_mecanique |

## pont_jeu_editeur

Les éditeurs français de chaque jeu.

*Grain* : un jeu × un éditeur français. *Sources* : BGG (versions en français).

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `jeu_id` | bigint | Le jeu. | 100 % | not_null, → dim_jeu |
| `editeur_id` | int | L'éditeur. | 100 % | not_null, → dim_editeur |
| `premiere_annee` | int | Année de sa première édition française de ce jeu. | 93 % |  |
| `edition_fr_seule` | boolean | Vrai si l'éditeur a publié une édition uniquement en français (localisation), pas une boîte multilingue. | 100 % | not_null |

## fait_sortie_fr

La parution en français : une ligne par jeu du catalogue en français, datée de sa première édition française. C'est le fait qui compte « ce que les éditeurs ont proposé » chaque année.

*Grain* : un jeu publié en français (sa première édition française). *Sources* : BGG (versions en français).

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `jeu_id` | bigint | Le jeu. | 100 % | unique, not_null, → dim_jeu |
| `annee` | int | Année de la première édition française, à défaut année de sortie. | 100 % | not_null, → dim_annee |
| `annee_connue_par` | string | D'où vient l'année. | 100 % | accepted_values |

## fait_prix

Les palmarès de l'As d'Or et des prix allemands, une ligne par jeu cité.

*Grain* : une citation d'un jeu à un prix une année (lauréat, nommé, recommandé). *Sources* : seeds/awards.csv, seeds/award_bgg_links.csv.

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `prix_entree_id` | int | Identifiant de la citation (seed). | 100 % | unique, not_null |
| `prix_id` | string | Le prix et sa catégorie. | 100 % | not_null, → dim_prix |
| `jeu_id` | bigint | Le jeu, ou -1 si le rapprochement n'est pas fiable (confiance low ou none). | 100 % | not_null, → dim_jeu |
| `annee` | int | Année du palmarès. | 100 % | not_null, → dim_annee |
| `statut` | string | Rang obtenu. | 100 % | accepted_values |
| `titre_source` | string | Titre tel qu'écrit dans le palmarès. | 100 % | not_null |
| `confiance_rapprochement` | string | Confiance du rapprochement titre → BGG. | 100 % | accepted_values |

## fait_ventes

Les meilleures ventes de Philibert, capturées par la Wayback Machine. Seules les lignes « jeu » et « extension » sont gardées ; les accessoires et cartes à collectionner sont écartés.

*Grain* : une ligne d'un classement capturé (une date × un rang). *Sources* : data/france/bestsellers.parquet, seeds/bestseller_bgg_links.csv.

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `vente_ligne_id` | bigint | Identifiant technique. | 100 % | unique, not_null |
| `date_capture` | date | Date de la capture Wayback Machine. | 100 % | not_null |
| `mois_id` | date | Mois de la capture. | 100 % | not_null, → dim_mois |
| `rang` | int | Rang dans le classement du jour (1 = meilleure vente). | 100 % | not_null |
| `jeu_id` | bigint | Le jeu, ou -1 si le rapprochement n'est pas fiable (seuls high et override sont gardés). | 100 % | not_null, → dim_jeu |
| `titre_source` | string | Titre nettoyé tel que Philibert l'affiche. | 100 % | not_null |
| `type_ligne` | string | jeu ou extension. | 100 % | accepted_values |
| `produit_id` | bigint | Identifiant produit de Philibert. | 100 % |  |
| `prix_public` | double | Prix affiché avant remise, en euros courants (le plus haut du bloc produit). Vide si illisible ou sous 5 €. | phase 5 |  |
| `prix_paye` | double | Prix remisé s'il y en a un, sinon le prix public, en euros courants. | phase 5 |  |
| `prix_public_constant` | double | Prix public en euros 2025, corrigé de l'inflation (indice INSEE de l'année de capture). | phase 5 |  |

## fait_recherches

L'intérêt Google en France, mois par mois, en indice Dixit (Dixit à son pic = 100), pour les jeux suivis et les jeux témoins. Un jeu témoin garde sa requête française soignée.

*Grain* : un jeu × un mois. *Sources* : data/france/trends_monthly.parquet, data/france/trends_controls.parquet.

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `jeu_id` | bigint | Le jeu. | 100 % | not_null, → dim_jeu |
| `mois_id` | date | Le mois. | 100 % | not_null, → dim_mois |
| `indice_dixit` | double | Intérêt du mois, ramené à l'échelle de Dixit à son pic (= 100). | 100 % | not_null |
| `valeur_brute` | double | Valeur 0-100 rendue par Google pour la requête, avant mise à l'échelle. | 100 % |  |
| `requete` | string | Terme ou sujet (/m/…) demandé à Google. | 100 % | not_null |
| `serie` | string | jeu (suivi parce que primé) ou témoin. | 100 % | accepted_values |

## fait_attention_jeu

Le résumé de la courbe de recherche de chaque jeu suivi (pic, demi-vie, rétention).

*Grain* : un jeu suivi dans Google Trends. *Sources* : data/france/trends_game_metrics.parquet.

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `jeu_id` | bigint | Le jeu. | 100 % | unique, not_null, → dim_jeu |
| `mesurable` | boolean | Faux si la courbe ne mesure pas le jeu (trop faible, homonyme, pic plus d'un an avant la sortie). | 100 % | not_null |
| `pic_avant_sortie` | boolean | Vrai si le pic précède la sortie de plus d'un an (homonyme ou bruit). | 100 % | not_null |
| `mois_pic` | date | Mois du plus fort intérêt. | 100 % | → dim_mois |
| `indice_pic` | double | Indice Dixit au pic. | 100 % |  |
| `demi_vie_mois` | double | Mois écoulés entre le pic et le premier mois sous la moitié du pic. Vide si l'intérêt n'est pas encore redescendu. | 79 % |  |
| `retention` | double | Intérêt des 12 derniers mois rapporté au pic. | 83 % |  |
| `attention_totale` | double | Somme des indices mensuels depuis 2004. | 100 % |  |
| `indice_12_mois` | double | Indice moyen des 12 derniers mois. | 100 % |  |
| `strategie_requete` | string | Comment la requête a été choisie. | 100 % | accepted_values |
| `requete` | string | Terme ou sujet demandé à Google. | 100 % |  |
| `ambigu` | boolean | Vrai si le nom du jeu est aussi un mot courant ou un autre sujet. | 100 % |  |

## ref_vitrine_society

Les jeux que Society met déjà en vitrine (case showcase de l'app). Fourni par l'app ; vide en attendant.

*Grain* : un jeu en vitrine. *Sources* : seeds/society_showcase.csv.

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `jeu_id` | bigint | Le jeu. | – | unique, not_null, → dim_jeu |
| `en_vitrine_depuis` | date | Date de mise en vitrine, si connue. | – |  |

## param_seuil_notes

Les seuils de notes BGG proposés par le filtre du cercle élargi (table déconnectée dans Power BI).

*Grain* : un seuil. *Sources* : généré.

| Colonne | Type | Description | Remplie | Tests |
|---|---|---|---:|---|
| `seuil` | int | Nombre minimum de notes BGG pour qu'un jeu du catalogue compte. | 100 % | unique, not_null |
| `libelle` | string | Libellé affiché dans le filtre. | 100 % | not_null |
