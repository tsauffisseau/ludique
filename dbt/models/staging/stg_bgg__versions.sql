-- Une ligne par édition et par langue : une édition multilingue apparaît une fois par langue.
select
    cast(game_id as bigint)                  as jeu_id,
    cast(version_id as bigint)               as version_id,
    cast(version_year as integer)            as annee_version,
    publishers                               as editeurs,
    cast(n_languages_in_version as integer)  as nb_langues_version,
    language                                 as langue,
    cast(width_cm as double)                 as largeur_cm,
    cast(length_cm as double)                as longueur_cm,
    cast(depth_cm as double)                 as profondeur_cm
from {{ source('landing', 'bgg_versions') }}
