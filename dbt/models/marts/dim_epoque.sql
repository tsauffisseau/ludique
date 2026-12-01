select epoque_id, nom, annee_debut, annee_fin, jeux_typiques, statut
from {{ ref('epoques') }}
