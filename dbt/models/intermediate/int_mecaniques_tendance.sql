-- Part de chaque mécanique parmi les jeux du cœur publiés en français, avant et depuis 2019.
-- Une mécanique « en forte hausse » gagne au moins 5 points de part : elle devient un critère
-- du score de modernité (int_modernite_poids). La page 3 du rapport fait le même calcul en DAX,
-- pour les périodes choisies.
with coeur as (
    select s.jeu_id, s.annee >= {{ var('annee_norme_actuelle') }} as actuel
    from {{ ref('int_sorties_fr') }} s
    join {{ ref('int_jeux') }} j using (jeu_id)
    where j.dans_coeur
),
effectifs as (
    select
        sum(case when actuel then 1 else 0 end)     as n_actuel,
        sum(case when not actuel then 1 else 0 end) as n_avant
    from coeur
),
usages as (
    select
        l.lien_id as mecanique_id,
        sum(case when c.actuel then 1 else 0 end)     as jeux_actuel,
        sum(case when not c.actuel then 1 else 0 end) as jeux_avant
    from coeur c
    join {{ ref('stg_bgg__liens') }} l on l.jeu_id = c.jeu_id and l.type_lien = 'mechanic'
    group by l.lien_id
)
select
    u.mecanique_id,
    u.jeux_avant,
    u.jeux_actuel,
    100.0 * u.jeux_avant / e.n_avant    as part_avant,
    100.0 * u.jeux_actuel / e.n_actuel  as part_actuelle,
    100.0 * u.jeux_actuel / e.n_actuel - 100.0 * u.jeux_avant / e.n_avant as evolution_points,
    100.0 * u.jeux_actuel / e.n_actuel - 100.0 * u.jeux_avant / e.n_avant
        >= {{ var('hausse_min_points') }} as en_forte_hausse
from usages u
cross join effectifs e
