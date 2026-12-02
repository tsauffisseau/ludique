-- Une ligne par jeu ayant au moins une édition de langue connue : édition française,
-- première année en français, éditeurs français (toutes éditions en français, multilingues comprises).
with v as (select * from {{ ref('stg_bgg__versions') }}),
langues as (
    select jeu_id, count(distinct langue) as nb_langues
    from v
    where langue is not null
    group by jeu_id
),
fr as (
    select jeu_id, count(distinct version_id) as nb_versions_fr, min(annee_version) as premiere_annee_fr
    from v
    where langue = 'French'
    group by jeu_id
),
editeurs as (
    select jeu_id, {{ string_agg_sorted('editeur', ' | ') }} as editeurs_fr
    from {{ ref('int_editeurs_fr') }}
    group by jeu_id
)
select
    l.jeu_id,
    l.nb_langues,
    coalesce(f.nb_versions_fr, 0)     as nb_versions_fr,
    f.premiere_annee_fr,
    e.editeurs_fr,
    coalesce(f.nb_versions_fr, 0) > 0 as a_edition_fr
from langues l
left join fr f on f.jeu_id = l.jeu_id
left join editeurs e on e.jeu_id = l.jeu_id
