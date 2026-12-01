-- Une ligne par jeu publié en français, datée de sa première édition française. Sans année
-- d'édition française, l'année de sortie la remplace, sauf avant 1900 (go, échecs, mancala…) :
-- leur « parution en français » n'a pas de date, ils restent dans dim_jeu, hors de la frise.
select
    jeu_id,
    annee_ref as annee,
    case when annee_edition_fr is not null then 'édition française' else 'sortie' end as annee_connue_par
from {{ ref('int_jeux') }}
where a_edition_fr
  and annee_ref is not null
  and (annee_edition_fr is not null or annee_ref >= {{ var('premiere_annee') }})
