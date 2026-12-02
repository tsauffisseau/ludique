-- Les jeux du modèle : le classement public BGG, plus les jeux du cœur qui n'y sont pas
-- (primés, vendus ou suivis sur Google avec peu de notes BGG).
with cites as (
    select bgg_id as jeu_id from {{ ref('int_prix_rapproches') }} where fiable
    union
    select bgg_id from {{ ref('int_ventes_rapprochees') }} where bgg_id is not null
    union
    select jeu_id from {{ ref('stg_trends__mensuel') }}
    union
    select jeu_id from {{ ref('int_temoins') }}
)
select j.jeu_id
from {{ ref('stg_bgg__jeux') }} j
where j.dans_classement or j.jeu_id in (select jeu_id from cites)
