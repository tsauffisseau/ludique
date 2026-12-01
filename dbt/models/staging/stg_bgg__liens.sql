select distinct
    cast(game_id as bigint) as jeu_id,
    link_type               as type_lien,
    cast(link_id as bigint) as lien_id,
    link_name               as nom_lien
from {{ source('landing', 'bgg_liens') }}
