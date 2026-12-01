-- Les quatre publics, définis par les catégories de l'As d'Or (int_segments_centres).
select
    segment_id, segment, categorie_as_dor, nb_jeux_reference,
    centre_complexite, centre_duree_min, centre_age_min
from {{ ref('int_segments_centres') }}
