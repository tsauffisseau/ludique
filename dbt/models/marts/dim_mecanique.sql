-- Les mécaniques des jeux du modèle. Nom français pour les plus fréquentes, anglais sinon.
with m as (
    select l.lien_id as mecanique_id, min(l.nom_lien) as nom_bgg
    from {{ ref('stg_bgg__liens') }} l
    join {{ ref('int_jeux_retenus') }} r on r.jeu_id = l.jeu_id
    where l.type_lien = 'mechanic'
    group by l.lien_id
)
select m.mecanique_id, m.nom_bgg, coalesce(f.nom_fr, m.nom_bgg) as nom_affiche
from m
left join {{ ref('mecaniques_fr') }} f on f.mecanique_id = m.mecanique_id
