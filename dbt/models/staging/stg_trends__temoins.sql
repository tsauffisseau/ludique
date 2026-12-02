select
    name                          as nom_temoin,
    query                         as requete,
    {{ month_start('month') }}    as mois_id,
    cast(raw as double)           as valeur_brute,
    cast(dixit_index as double)   as indice_dixit
from {{ source('landing', 'trends_temoins') }}
