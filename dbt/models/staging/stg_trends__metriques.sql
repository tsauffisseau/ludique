select
    cast(game_id as bigint)          as jeu_id,
    measurable                       as mesurable_brut,
    pic_avant_sortie,
    {{ month_start('peak_month') }}  as mois_pic,
    cast(peak_index as double)       as indice_pic,
    cast(half_life as double)        as demi_vie_mois,
    cast(retention as double)        as retention,
    cast(attention as double)        as attention_totale,
    cast(last12_index as double)     as indice_12_mois,
    strategy                         as strategie_requete,
    ambiguous                        as ambigu
from {{ source('landing', 'trends_metriques') }}
