-- Une ligne par édition et par langue : une édition multilingue apparaît une fois par langue.
select
    cast(game_id as bigint)                  as jeu_id,
    cast(version_id as bigint)               as version_id,
    cast(version_year as integer)            as annee_version,
    publishers                               as editeurs,
    cast(n_languages_in_version as integer)  as nb_langues_version,
    language                                 as langue
from {{ source('landing', 'bgg_versions') }}
