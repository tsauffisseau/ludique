-- Les cercles de chaque jeu publié en français (dim_cercle). Le seuil de notes BGG
-- (param_seuil_notes) s'applique dans les mesures, au catalogue seulement.
with j as (select * from {{ ref('int_jeux') }} where a_edition_fr)
select jeu_id, 1 as cercle_id from j
union all select jeu_id, 2 from j where dans_coeur
union all select jeu_id, 3 from j where est_prime
union all select jeu_id, 4 from j where est_vendu
