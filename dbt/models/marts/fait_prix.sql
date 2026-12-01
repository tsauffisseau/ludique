-- Une ligne par jeu cité dans un palmarès. Sans rapprochement fiable : jeu -1.
select
    p.prix_entree_id,
    p.prix_id,
    case when p.fiable then p.bgg_id else cast(-1 as bigint) end as jeu_id,
    p.annee,
    s.statut,
    p.titre_source,
    p.confiance as confiance_rapprochement
from {{ ref('int_prix_rapproches') }} p
left join {{ ref('ref_statuts_prix') }} s on s.status = p.statut_code
