-- Le prix de chaque ligne du classement des ventes, en euros courants et en euros constants.
-- Prix public = le plus haut affiché (avant remise), prix payé = le plus bas. Sous 5 € c'est
-- un déstockage ou une erreur de lecture : écarté. Euros constants : indice INSEE des prix
-- (seeds/ipc_insee.csv), ramené à l'année var('annee_euros_constants').
with ipc as (select annee, ipc from {{ ref('ipc_insee') }}),
ref_ipc as (select ipc from ipc where annee = {{ var('annee_euros_constants') }}),
derniere as (select max(annee) as annee from ipc)
select
    v.date_capture,
    v.produit_id,
    v.bgg_id,
    v.type_ligne,
    p.prix_max                                            as prix_public,
    p.prix_min                                            as prix_paye,
    round(p.prix_max * r.ipc / i.ipc, 2)                  as prix_public_constant
from {{ ref('int_ventes_rapprochees') }} v
join {{ ref('stg_ventes__prix') }} p
    on p.date_capture = v.date_capture and p.produit_id = v.produit_id
cross join ref_ipc r
cross join derniere d
join ipc i on i.annee = least(year(v.date_capture), d.annee)
where p.prix_max >= {{ var('prix_min_valide') }}
