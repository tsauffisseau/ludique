-- Les attributs d'un jeu, sans les scores (int_scores_jeu) : dim_jeu les réunit.
with j as (
    select b.*
    from {{ ref('stg_bgg__jeux') }} b
    join {{ ref('int_jeux_retenus') }} r using (jeu_id)
),
fr as (select * from {{ ref('int_editions_fr') }}),
mecaniques as (
    select
        jeu_id,
        bool_or(lien_id = {{ var('mecanique_coop') }}) as est_coop,
        bool_or(lien_id = {{ var('mecanique_solo') }}) as est_solo
    from {{ ref('stg_bgg__liens') }}
    where type_lien = 'mechanic'
    group by jeu_id
),
familles as (
    select
        jeu_id,
        bool_or(nom_lien like 'Crowdfunding:%')        as est_finance_participatif,
        bool_or(nom_lien = 'Components: Miniatures')   as a_figurines
    from {{ ref('stg_bgg__liens') }}
    where type_lien = 'family'
    group by jeu_id
),
illustrateurs as (
    select jeu_id, count(distinct lien_id) as nb_illustrateurs
    from {{ ref('stg_bgg__liens') }}
    where type_lien = 'artist' and nom_lien <> '(Uncredited)'
    group by jeu_id
),
primes as (select distinct bgg_id as jeu_id from {{ ref('int_prix_rapproches') }} where fiable),
vendus as (select distinct bgg_id as jeu_id from {{ ref('int_ventes_rapprochees') }} where bgg_id is not null),
temoins as (select distinct jeu_id from {{ ref('int_temoins') }}),
annees as (
    select
        j.*,
        fr.nb_langues,
        fr.editeurs_fr,
        coalesce(fr.a_edition_fr, false) as a_edition_fr,
        -- Une édition française datée bien avant la sortie est une erreur de saisie BGG
        -- (Zimbbos!, sorti en 2004 : édition française « en 223 ») : on l'ignore.
        case
            when fr.premiere_annee_fr < j.annee_sortie - {{ var('avance_max_edition_fr') }} then null
            else fr.premiere_annee_fr
        end as annee_edition_fr
    from j
    left join fr using (jeu_id)
),
base as (
    select a.*, coalesce(a.annee_edition_fr, a.annee_sortie) as annee_ref
    from annees a
)
select
    b.jeu_id,
    b.nom_bgg,
    n.nom_fr,
    coalesce(n.nom_fr, b.nom_bgg)                         as nom_affiche,
    b.annee_sortie,
    b.annee_edition_fr,
    b.annee_ref,
    b.annee_edition_fr - b.annee_sortie                   as delai_traduction_ans,
    p.libelle                                             as periode_naissance,
    e.nom                                                 as epoque_naissance,
    b.a_edition_fr,
    pr.jeu_id is not null                                 as est_prime,
    ve.jeu_id is not null                                 as est_vendu,
    pr.jeu_id is not null or ve.jeu_id is not null        as dans_coeur,
    t.jeu_id is not null                                  as est_temoin,
    b.duree_min,
    case
        when b.duree_min <= 30 then '30 min ou moins'
        when b.duree_min <= 60 then '31 à 60 min'
        when b.duree_min > 60 then 'plus d’une heure'
    end                                                   as duree_classe,
    b.joueurs_min,
    b.joueurs_max,
    b.age_min,
    case
        when b.nb_votes_complexite >= {{ var('votes_complexite_min') }} then round(b.complexite_brute, 2)
    end                                                   as complexite,
    b.nb_votes_complexite,
    b.nb_notes_bgg,
    b.rang_bgg,
    coalesce(m.est_coop, false)                           as est_coop,
    coalesce(m.est_solo, false)                           as est_solo,
    b.nb_langues,
    b.editeurs_fr,
    bx.volume_boite_l,
    case
        when bx.volume_boite_l < 1 then 'petite (moins d’un litre)'
        when bx.volume_boite_l <= 5 then 'moyenne (1 à 5 litres)'
        when bx.volume_boite_l > 5 then 'grande (plus de 5 litres)'
    end                                                   as taille_boite,
    coalesce(il.nb_illustrateurs, 0)                      as nb_illustrateurs,
    coalesce(f.est_finance_participatif, false)           as est_finance_participatif,
    coalesce(f.a_figurines, false)                        as a_figurines,
    'https://boardgamegeek.com/boardgame/' || cast(b.jeu_id as varchar(20)) as url_bgg
from base b
left join {{ ref('int_noms_fr') }} n using (jeu_id)
left join {{ ref('periodes') }} p
    on b.annee_ref <= p.annee_fin and (p.annee_debut is null or b.annee_ref >= p.annee_debut)
left join {{ ref('epoques') }} e
    on b.annee_ref <= e.annee_fin and (e.annee_debut is null or b.annee_ref >= e.annee_debut)
left join mecaniques m using (jeu_id)
left join familles f using (jeu_id)
left join illustrateurs il using (jeu_id)
left join {{ ref('int_boites_fr') }} bx using (jeu_id)
left join primes pr on pr.jeu_id = b.jeu_id
left join vendus ve on ve.jeu_id = b.jeu_id
left join temoins t on t.jeu_id = b.jeu_id
