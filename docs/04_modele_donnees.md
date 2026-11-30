# Phase 4 : le modèle de données

> Le schéma en étoile qui alimentera le rapport Power BI. Il se déduit de la [maquette](03_maquette_rapport.md) : chaque table existe parce qu'un visuel en a besoin. Le détail colonne par colonne est dans le [dictionnaire des données](04b_dictionnaire.md), généré à partir du fichier dbt.

## En bref

- **17 tables** : 8 dimensions, 2 tables de pont, 5 faits, 1 référence et 1 paramètre.
- **Le jeu est au centre**, identifié par son numéro BGG. Il est décrit une seule fois, et chaque source française y attache ses faits : parutions, prix, ventes, recherches.
- **Chaque fait garde sa propre année.** C'est l'année de la parution française, du palmarès, de la capture des ventes ou du mois de recherche, reliée à un calendrier commun. On peut donc comparer les sources période par période, sans chemin de filtre ambigu dans Power BI.
- **Le dictionnaire est déjà au format dbt** ([schema.yml](../dbt/models/marts/schema.yml)), avec ses tests. Un prototype en pandas a construit les 17 tables sur la vraie donnée et passé les **127 tests sans échec**.
- **Le prototype a trouvé quatre défauts de la phase 2**, corrigés depuis (section 5) :
  - des jeux en double dans le cercle élargi ;
  - des ventes Skyjo et Mysterium mal écartées ;
  - des titres allemands pris pour des titres français ;
  - une édition française datée de l'an 223.

## 1. Le schéma

```mermaid
erDiagram
    dim_jeu ||--o{ fait_sortie_fr : "paraît en français"
    dim_jeu ||--o{ fait_prix : "est cité"
    dim_jeu ||--o{ fait_ventes : "est vendu"
    dim_jeu ||--o{ fait_recherches : "est cherché"
    dim_jeu ||--o| fait_attention_jeu : "résumé de courbe"
    dim_jeu ||--o| ref_vitrine_society : "est en vitrine"
    dim_jeu ||--o{ pont_jeu_mecanique : ""
    dim_mecanique ||--o{ pont_jeu_mecanique : ""
    dim_jeu ||--o{ pont_jeu_editeur : ""
    dim_editeur ||--o{ pont_jeu_editeur : ""
    dim_prix ||--o{ fait_prix : ""
    dim_annee ||--o{ fait_sortie_fr : "année"
    dim_annee ||--o{ fait_prix : "année"
    dim_annee ||--o{ dim_mois : ""
    dim_mois ||--o{ fait_ventes : "mois"
    dim_mois ||--o{ fait_recherches : "mois"
    dim_periode ||--o{ dim_annee : ""
    dim_epoque ||--o{ dim_annee : ""

    dim_jeu {
        bigint jeu_id PK
        string nom_affiche
        int annee_ref
        bool a_edition_fr
        bool dans_coeur
        double duree_min
        double complexite
        int nb_notes_bgg
    }
    fait_sortie_fr {
        bigint jeu_id FK
        int annee FK
    }
    fait_prix {
        int prix_entree_id PK
        string prix_id FK
        bigint jeu_id FK
        int annee FK
        string statut
    }
    fait_ventes {
        bigint vente_ligne_id PK
        date mois_id FK
        bigint jeu_id FK
        int rang
    }
    fait_recherches {
        bigint jeu_id FK
        date mois_id FK
        double indice_dixit
    }
```

| Rôle | Tables | Lignes |
|---|---|---:|
| Le jeu | `dim_jeu` | 31 843 |
| Le temps | `dim_annee`, `dim_mois`, `dim_periode`, `dim_epoque` | 303 ans, 276 mois, 11 périodes, 5 époques |
| Ce que contient un jeu | `dim_mecanique` + `pont_jeu_mecanique`, `dim_editeur` + `pont_jeu_editeur` | 197 mécaniques, 2 048 éditeurs |
| Ce que les éditeurs proposent | `fait_sortie_fr` | 10 279 jeux publiés en français |
| Ce que les jurys choisissent | `fait_prix`, `dim_prix` | 689 citations, 11 prix et catégories |
| Ce que les passionnés achètent | `fait_ventes` | 1 592 lignes, 65 captures |
| Ce que le grand public cherche | `fait_recherches`, `fait_attention_jeu` | 54 725 mois, 188 jeux résumés |
| Ce que Society montre déjà | `ref_vitrine_society` | à fournir par l'app |
| Le filtre de seuil | `param_seuil_notes` | 30, 100, 500 notes |

## 2. Les choix, et pourquoi

**Le numéro BGG comme clé du jeu.** Il est stable, unique et partagé par toutes les sources une fois le rapprochement fait. Une clé technique n'apporterait rien. Les faits dont le jeu n'a pas été rapproché de façon fiable pointent vers une ligne -1 « Jeu non rapproché », au lieu de disparaître : 39 citations de prix sur 689, 533 lignes de ventes sur 1 592. Les comptes par source restent justes, et la part non rapprochée reste visible.

**Une seule table des jeux pour les deux cercles.** Un jeu peut être à la fois au catalogue et dans le cœur. Deux tables obligeraient à les recoller pour les comparer. Ici, deux indicateurs suffisent :
- `a_edition_fr` : le catalogue en français, 10 344 jeux ;
- `dans_coeur` : primé ou vendu, 973 jeux.

Comparer les deux cercles revient à poser un filtre.

**La parution en français est un fait, pas un attribut.** C'est l'événement « un éditeur propose ce jeu au public français », daté de sa première édition française. En faire un fait (`fait_sortie_fr`) range le catalogue au même niveau que les prix, les ventes et les recherches : chacun avec son année, sur le même calendrier. La page *Le grand écart* compare ainsi les trois sources sans astuce.

**Un calendrier commun, et pas de lien direct entre le jeu et le temps.** Si `dim_jeu` était aussi reliée au calendrier par son année de naissance, un filtre « 2019-22 » aurait deux chemins pour atteindre les prix. Power BI refuse ce cas, ou en choisit un en silence. L'époque de naissance reste donc un attribut texte du jeu, pour la fiche jeu et le score de vitrine. Elle ne sert pas de filtre.

**Des ponts pour les mécaniques et les éditeurs.** Un jeu a plusieurs mécaniques et plusieurs éditeurs français. Dans Power BI, la relation entre chaque pont et `dim_jeu` filtre dans les deux sens. Choisir « Coopération » filtre ainsi les jeux, puis leurs faits.

**Le seuil de notes BGG est une table déconnectée.** Le filtre choisit 30, 100 ou 500. Seules les mesures du catalogue l'appliquent (`dim_jeu[nb_notes_bgg] >= seuil`) : les jeux primés, vendus ou cherchés restent dans le cœur quel que soit leur nombre de notes sur BGG. C'est le test de robustesse de H8, rendu visible.

**Le résumé des courbes de recherche est calculé en amont.** Le pic, la demi-vie, la rétention et la règle « pic plus d'un an avant la sortie » sont calculés dans le pipeline (`fait_attention_jeu`), pas en DAX. Ce sont des règles métier avec des seuils : elles doivent être testées et versionnées, pas cachées dans une mesure.

**Les notes BGG restent hors du modèle**, conformément à la note de cadrage. Seuls entrent :
- le nombre de notes, pour le filtre de seuil ;
- le rang, pour H5, en comparaison seulement.

## 3. Les relations dans Power BI

| De (1) | Vers (plusieurs) | Clé | Sens du filtre | Active |
|---|---|---|---|---|
| `dim_jeu` | chaque fait, `ref_vitrine_society` | `jeu_id` | simple | oui |
| `dim_jeu` | `pont_jeu_mecanique`, `pont_jeu_editeur` | `jeu_id` | **double** | oui |
| `dim_mecanique` | `pont_jeu_mecanique` | `mecanique_id` | simple | oui |
| `dim_editeur` | `pont_jeu_editeur` | `editeur_id` | simple | oui |
| `dim_prix` | `fait_prix` | `prix_id` | simple | oui |
| `dim_annee` | `fait_sortie_fr`, `fait_prix`, `dim_mois` | `annee` | simple | oui |
| `dim_mois` | `fait_ventes`, `fait_recherches` | `mois_id` | simple | oui |
| `dim_mois` | `fait_attention_jeu` | `mois_pic` → `mois_id` | simple | **non** : activée par `USERELATIONSHIP` dans la seule mesure « jeux par mois de pic » |
| `dim_periode`, `dim_epoque` | `dim_annee` | `periode_id`, `epoque_id` | simple | oui |
| `param_seuil_notes` | aucune | | | déconnectée |

Les profils « par jeu » (durée médiane, part coopérative…) se calculent en parcourant le fait de la source. `RELATED` lit les attributs du jeu, et chaque jeu ne compte qu'une fois par période. C'est la même règle qu'en phase 2.

## 4. Le prototype et ses tests

Le dictionnaire est écrit au format dbt ([schema.yml](../dbt/models/marts/schema.yml)) : description, type et tests de chaque colonne. En phase 5, le projet dbt le reprendra tel quel.

En attendant, un prototype pandas ([star.py](../src/bgg_pipeline/france/star.py)) fait trois choses :
1. il construit les 17 tables à partir des fichiers de la phase 2 ;
2. il vérifie qu'elles ont exactement les colonnes du dictionnaire ;
3. il exécute ses tests : unicité, valeurs non nulles, relations, valeurs admises, unicité d'une combinaison de colonnes.

**Résultat : 127 tests, aucun échec.**

Le prototype sert aussi de référence pour la phase 5 : les modèles dbt devront produire les mêmes tables. Le [dictionnaire lisible](04b_dictionnaire.md) est généré à chaque exécution, avec le taux de remplissage de chaque colonne.

## 5. Ce que la construction a révélé

Construire le modèle sur la vraie donnée a fait remonter quatre défauts de la phase 2. Ils sont tous corrigés.

| Défaut | Effet | Correction |
|---|---|---|
| La liste publique des jeux classés répète 71 jeux | Le cercle élargi comptait 31 855 jeux au lieu de 31 784 | Dédoublonnage à la lecture. Les tendances ne bougent pas à un dixième de point près ; la doc 02c est mise à jour |
| Les rapprochements de ventes en confiance moyenne étaient tous écartés | Skyjo, Mysterium, Schotten Totten, Pandemic, Agricola manquaient aux ventes | Ces liens sont gardés quand le titre est identique au nom BGG. La relecture de ces 65 liens en écarte 8, listés avec leur raison ([bestseller_bgg_rejects.csv](../seeds/bestseller_bgg_rejects.csv)). Les lignes « jeu » rapprochées passent de 49-76 % à 60-86 % selon la période. Skyjo entre parmi les jeux qui durent ; la doc 02b est mise à jour |
| Le titre « français » venait aussi des prix allemands | « Rebirth: Aufbruch in eine neue Zeit » affiché comme nom français | Le nom français ne vient que de sources françaises : As d'Or, Philibert, requêtes Google |
| Une édition française datée de l'an 223 (Zimbbos!, 2004) | Un calendrier qui commençait en l'an 223 | Une édition française datée plus de deux ans avant la sortie est ignorée (26 jeux) |

Il reste deux limites connues, sans correction automatique :
- **22 % des lignes « jeu » des ventes restent sans jeu rapproché.** Ce sont surtout des confiances faibles ou des titres absents de BGG. La relecture des titres les plus fréquents est la prochaine amélioration du rapprochement.
- **65 jeux du catalogue n'ont pas de date de parution française exploitable.** Ce sont surtout des jeux antiques (go, mancala) sans édition datée. Ils restent dans `dim_jeu`, hors de la frise.

## 6. Pour la phase 5

| Couche dbt | Contenu |
|---|---|
| `staging` | Une vue par fichier source, renommée et typée : fiches BGG, palmarès, ventes, Trends, seeds |
| `intermediate` | Les rapprochements fiables, le dédoublonnage, les règles d'année |
| `marts` | Les 17 tables de ce document, avec `schema.yml` et ses tests |

Les scores de modernité, de visibilité et de vitrine sont déjà dans le dictionnaire (colonnes marquées « phase 5 »), avec la définition de la maquette.

## Hors modèle, pour plus tard

- **Les thèmes et catégories BGG** (fantastique, animaux…). Ils sont collectés, mais aucun visuel ne les demande encore.
- **Les auteurs**, pour une future page Éditeurs et auteurs.
- **Les dimensions des boîtes**, pour H6 (« beau se mesure »), qui reste exploratoire.
- **Les images des boîtes.** Elles sont hébergées par BGG, sous licence : le rapport fera un lien vers la fiche, pas une copie.
