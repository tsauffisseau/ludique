-- Une ligne par produit et par capture du classement. type_produit vient de l'extraction
-- (jeu, extension, accessoire…) ; prefixe_connu sert à repérer les extensions mal typées.
select
    cast(snapshot as date)      as date_capture,
    cast(product_id as bigint)  as produit_id,
    cast(rank as integer)       as rang,
    title                       as titre,
    kind                        as type_produit,
    prefixe_connu
from {{ source('landing', 'ventes_captures') }}
