select periode_id, libelle, annee_debut, annee_fin
from {{ ref('periodes') }}
