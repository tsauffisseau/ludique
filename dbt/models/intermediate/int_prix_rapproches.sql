-- Les palmarès (As d'Or, prix allemands) et leur jeu BGG. Un rapprochement est fiable s'il
-- est de confiance haute, moyenne ou corrigé à la main, et vise un vrai jeu (bgg_id > 0 ;
-- 0 = « n'existe pas sur BGG »).
select
    cast(a.award_entry_id as bigint)  as prix_entree_id,
    a.award                           as prix_code,
    a.category                        as categorie_code,
    a.award || '__' || a.category     as prix_id,
    cast(a.award_year as integer)     as annee,
    a.status                          as statut_code,
    a.title                           as titre_source,
    cast(l.bgg_id as bigint)          as bgg_id,
    coalesce(l.confidence, 'none')    as confiance,
    coalesce(l.confidence in ('high', 'medium', 'override') and l.bgg_id > 0, false) as fiable
from {{ ref('awards') }} a
left join {{ ref('award_bgg_links') }} l
    on l.title = a.title and l.award_year = a.award_year
