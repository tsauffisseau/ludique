-- Les jeux témoins de Google Trends (classiques et jeux d'ambiance) et leur identifiant BGG.
select cast(bgg_id as bigint) as jeu_id, name as nom_temoin
from {{ ref('trends_controls_bgg') }}
