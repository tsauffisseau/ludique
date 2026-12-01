-- Les critères du score de modernité, une ligne par jeu et par critère, avec sa classe.
-- Quatre attributs en classes (durée, complexité, âge, joueurs) et la présence de chaque
-- mécanique en forte hausse (int_mecaniques_tendance). Un attribut inconnu n'a pas de ligne.
with j as (select * from {{ ref('int_jeux') }}),
attributs as (
    select jeu_id, 'durée' as critere,
        case when duree_min <= 30 then '30 min ou moins' when duree_min <= 60 then '31 à 60 min'
             when duree_min > 60 then 'plus d’une heure' end as classe
    from j
    union all
    select jeu_id, 'complexité',
        case when complexite < 1.5 then 'moins de 1,5' when complexite < 2.25 then '1,5 à 2,25'
             when complexite < 3 then '2,25 à 3' when complexite >= 3 then '3 ou plus' end
    from j
    union all
    select jeu_id, 'âge minimum',
        case when age_min < 8 then 'moins de 8 ans' when age_min < 10 then '8-9 ans'
             when age_min < 12 then '10-11 ans' when age_min >= 12 then '12 ans ou plus' end
    from j
    union all
    select jeu_id, 'joueurs maximum',
        case when joueurs_max <= 2 then '2' when joueurs_max <= 4 then '3-4'
             when joueurs_max <= 6 then '5-6' when joueurs_max > 6 then '7 ou plus' end
    from j
),
hausse as (
    select t.mecanique_id, coalesce(max(f.nom_fr), min(l.nom_lien)) as nom_affiche
    from {{ ref('int_mecaniques_tendance') }} t
    join {{ ref('stg_bgg__liens') }} l on l.lien_id = t.mecanique_id and l.type_lien = 'mechanic'
    left join {{ ref('mecaniques_fr') }} f on f.mecanique_id = t.mecanique_id
    where t.en_forte_hausse
    group by t.mecanique_id
),
mecaniques as (
    select
        j.jeu_id,
        'mécanique : ' || h.nom_affiche as critere,
        case when l.jeu_id is not null then 'oui' else 'non' end as classe
    from j
    cross join hausse h
    left join {{ ref('stg_bgg__liens') }} l
        on l.jeu_id = j.jeu_id and l.lien_id = h.mecanique_id and l.type_lien = 'mechanic'
)
select jeu_id, critere, classe, false as est_mecanique from attributs where classe is not null
union all
select jeu_id, critere, classe, true from mecaniques
