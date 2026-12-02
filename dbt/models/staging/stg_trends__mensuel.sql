select
    cast(game_id as bigint)       as jeu_id,
    query                         as requete,
    {{ month_start('month') }}    as mois_id,
    cast(raw as double)           as valeur_brute,
    cast(dixit_index as double)   as indice_dixit
from {{ source('landing', 'trends_mensuel') }}
