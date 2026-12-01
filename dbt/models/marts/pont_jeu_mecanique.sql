select distinct l.jeu_id, l.lien_id as mecanique_id
from {{ ref('stg_bgg__liens') }} l
join {{ ref('int_jeux_retenus') }} r on r.jeu_id = l.jeu_id
where l.type_lien = 'mechanic'
