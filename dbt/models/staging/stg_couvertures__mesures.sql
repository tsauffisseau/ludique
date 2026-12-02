-- Les mesures de couleur de chaque couverture de l'échantillon (couvertures.py --dossier).
select
    cast(jeu_id as bigint)           as jeu_id,
    cast(epoque_id as integer)       as epoque_id,
    cast(rang as integer)            as rang,
    nom_affiche,
    regle,
    image_url,
    cast(luminosite_moy as double)   as luminosite,
    cast(saturation_moy as double)   as saturation,
    cast(colorfulness as double)     as indice_couleur,
    cast(part_claire as double)      as part_claire,
    cast(part_sombre as double)      as part_sombre
from {{ source('landing', 'couvertures') }}
