-- Le segment de chaque jeu : le centre As d'Or le plus proche (int_segments_centres).
-- Distance sur trois axes de même poids : un point de complexité = un doublement de la
-- durée = deux ans d'âge minimum (l'âge sépare le mieux les jeux pour enfants). Jeux sans complexité, durée ou âge : pas de segment.
with distances as (
    select
        j.jeu_id,
        c.segment_id,
        sqrt(
            power(j.complexite - c.centre_complexite, 2)
            + power(ln(j.duree_min) / ln(2) - c.centre_log2_duree, 2)
            + power((j.age_min - c.centre_age_min) / 2.0, 2)
        ) as distance
    from {{ ref('int_jeux') }} j
    cross join {{ ref('int_segments_centres') }} c
    where j.complexite is not null and j.duree_min > 0 and j.age_min > 0
)
select jeu_id, segment_id
from (
    select *, row_number() over (partition by jeu_id order by distance, segment_id) as r
    from distances
) x
where r = 1
