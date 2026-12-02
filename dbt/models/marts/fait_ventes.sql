-- Une ligne par jeu ou extension et par capture du classement des ventes.
select
    cast(row_number() over (order by v.date_capture, v.rang, v.produit_id) as bigint) as vente_ligne_id,
    v.date_capture,
    {{ month_start('v.date_capture') }}   as mois_id,
    v.rang,
    coalesce(v.bgg_id, cast(-1 as bigint)) as jeu_id,
    v.titre                               as titre_source,
    v.type_ligne,
    v.produit_id,
    p.prix_public,
    p.prix_paye,
    p.prix_public_constant
from {{ ref('int_ventes_rapprochees') }} v
left join {{ ref('int_prix_ventes') }} p using (date_capture, produit_id)
where v.type_ligne in ('jeu', 'extension')
