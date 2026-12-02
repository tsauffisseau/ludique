select
    epoque_id, nom, annee_debut, annee_fin, jeux_typiques, statut, pourquoi,
    case
        when annee_debut is null then 'jusqu''à ' || cast(annee_fin as varchar(4))
        when annee_fin >= {{ var('annee_fin_calendrier') }} then 'depuis ' || cast(annee_debut as varchar(4))
        else cast(annee_debut as varchar(4)) || '-' || cast(annee_fin as varchar(4))
    end as annees
from {{ ref('epoques') }}
