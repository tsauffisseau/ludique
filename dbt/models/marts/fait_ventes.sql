-- Une ligne par jeu ou extension et par capture du classement des ventes.
select
    cast(row_number() over (order by date_capture, rang, produit_id) as bigint) as vente_ligne_id,
    date_capture,
    {{ month_start('date_capture') }}     as mois_id,
    rang,
    coalesce(bgg_id, cast(-1 as bigint))  as jeu_id,
    titre                                 as titre_source,
    type_ligne,
    produit_id
from {{ ref('int_ventes_rapprochees') }}
where type_ligne in ('jeu', 'extension')
