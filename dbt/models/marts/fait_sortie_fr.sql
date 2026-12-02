select jeu_id, annee, annee_connue_par
from {{ ref('int_sorties_fr') }}
