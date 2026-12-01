-- Les prix affichés dans chaque capture du classement des ventes, un produit par jour de
-- capture (deux captures le même jour : la plus large fourchette).
select
    cast(snapshot as date)        as date_capture,
    cast(product_id as bigint)    as produit_id,
    min(cast(prix_min as double)) as prix_min,
    max(cast(prix_max as double)) as prix_max,
    max(cast(nb_prix as integer)) as nb_prix
from {{ source('landing', 'ventes_prix') }}
group by 1, 2
