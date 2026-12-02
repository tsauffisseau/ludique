-- Qui a édité quel jeu en français, et depuis quand. edition_fr_seule : au moins une
-- édition en français seulement (l'éditeur vise la France, pas une boîte multilingue).
select
    f.jeu_id,
    d.editeur_id,
    min(f.annee_version) as premiere_annee,
    bool_or(f.nb_langues_version = 1) as edition_fr_seule
from {{ ref('int_editeurs_fr') }} f
join {{ ref('int_jeux_retenus') }} r on r.jeu_id = f.jeu_id
join {{ ref('dim_editeur') }} d on d.nom = f.editeur
group by f.jeu_id, d.editeur_id
