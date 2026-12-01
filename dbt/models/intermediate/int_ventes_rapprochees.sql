-- Les lignes du classement des ventes et leur jeu BGG, quand le lien est sûr :
-- confiance haute ou corrigée, ou moyenne avec un titre identique au nom BGG (Skyjo,
-- Mysterium…), sauf les liens écartés à la relecture (seeds/bestseller_bgg_rejects.csv).
with liens_fiables as (
    select l.title, cast(l.bgg_id as bigint) as bgg_id
    from {{ ref('bestseller_bgg_links') }} l
    left join {{ ref('bestseller_bgg_rejects') }} r
        on r.title = l.title and r.bgg_id = cast(l.bgg_id as bigint)
    where l.bgg_id is not null
      and r.title is null
      and (l.confidence in ('high', 'override') or (l.confidence = 'medium' and l.name_sim >= 0.999))
)
select
    v.date_capture,
    v.produit_id,
    v.rang,
    v.titre,
    f.bgg_id,
    -- « Jeu de base - Sous-titre » sans lien sûr, dont le préfixe est un jeu du classement :
    -- c'est une extension. Les lignes rapprochées restent des jeux (Dune : Imperium - Insurrection).
    case
        when v.type_produit = 'jeu' and f.bgg_id is null and v.prefixe_connu then 'extension'
        else v.type_produit
    end as type_ligne
from {{ ref('stg_ventes__captures') }} v
left join liens_fiables f on f.title = v.titre
