-- Une couverture mesurée par ligne : l'échantillon « L'ère du beau » (docs/06_analyses.md).
-- est_choix_perso : jeu ajouté à la main, à écarter des comparaisons entre époques.
select
    jeu_id,
    epoque_id,
    rang,
    nom_affiche,
    regle = 'choix perso'          as est_choix_perso,
    image_url,
    round(luminosite, 4)           as luminosite,
    round(saturation, 4)           as saturation,
    round(indice_couleur, 2)       as indice_couleur,
    round(part_claire, 4)          as part_claire,
    round(part_sombre, 4)          as part_sombre
from {{ ref('stg_couvertures__mesures') }}
