-- Les quatre publics de l'As d'Or (Enfant, Jeu de l'année, Initié, Expert) et le profil
-- médian de leurs lauréats et nommés depuis 2016 (2022 pour Initié, catégorie créée cette
-- année-là). Ce sont les centres des segments : chaque jeu rejoint le plus proche
-- (int_segments_jeux). Le découpage vient d'un jury français, pas de seuils choisis par nous.
with ref_jeux as (
    select distinct p.categorie_code, p.bgg_id as jeu_id
    from {{ ref('int_prix_rapproches') }} p
    where p.fiable and p.prix_code = 'as_dor' and p.annee >= {{ var('annee_segments') }}
        and p.categorie_code in ('enfant', 'jeu_de_l_annee', 'initie', 'expert')
)
select
    case r.categorie_code
        when 'enfant' then 1 when 'jeu_de_l_annee' then 2 when 'initie' then 3 else 4
    end                                         as segment_id,
    case r.categorie_code
        when 'enfant' then 'Enfant' when 'jeu_de_l_annee' then 'Familial'
        when 'initie' then 'Initié' else 'Expert'
    end                                         as segment,
    r.categorie_code                            as categorie_as_dor,
    count(*)                                    as nb_jeux_reference,
    round(median(j.complexite), 2)              as centre_complexite,
    round(median(j.duree_min), 0)               as centre_duree_min,
    round(median(j.age_min), 0)                 as centre_age_min,
    median(ln(j.duree_min) / ln(2))             as centre_log2_duree
from ref_jeux r
join {{ ref('int_jeux') }} j using (jeu_id)
where j.complexite is not null and j.duree_min > 0 and j.age_min > 0
group by r.categorie_code
