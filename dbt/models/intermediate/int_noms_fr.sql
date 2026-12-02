-- Le titre français d'un jeu, par ordre de priorité : As d'Or le plus récent, titre le plus
-- fréquent des meilleures ventes, requête Google choisie à la main, jeu témoin.
-- Les prix allemands sont exclus : leurs palmarès donnent le titre allemand.
with as_dor as (
    select bgg_id as jeu_id, titre_source as nom, 1 as priorite,
           row_number() over (partition by bgg_id order by annee desc, prix_entree_id desc) as rang
    from {{ ref('int_prix_rapproches') }}
    where fiable and prix_code = 'as_dor'
),
ventes as (
    select bgg_id as jeu_id, titre as nom, 2 as priorite,
           row_number() over (partition by bgg_id order by count(*) desc, min(date_capture), titre) as rang
    from {{ ref('int_ventes_rapprochees') }}
    where bgg_id is not null
    group by bgg_id, titre
),
requetes as (
    select cast(game_id as bigint) as jeu_id, title_used as nom, 3 as priorite, 1 as rang
    from {{ ref('trends_queries') }}
    where title_source <> 'bgg'
),
temoins as (
    select jeu_id, nom_temoin as nom, 4 as priorite, 1 as rang from {{ ref('int_temoins') }}
),
candidats as (
    select * from as_dor where rang = 1
    union all select * from ventes where rang = 1
    union all select * from requetes
    union all select * from temoins
)
select jeu_id, nom as nom_fr
from (
    select jeu_id, nom, row_number() over (partition by jeu_id order by priorite) as r
    from candidats
) c
where r = 1
