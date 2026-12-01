-- Volume de la boîte des éditions françaises, en litres (médiane si plusieurs éditions).
-- Les dimensions BGG sont en centimètres. Hors de 0,05 à 60 litres, c'est une erreur de
-- saisie (des millimètres, le plus souvent) : la mesure est ignorée.
select
    jeu_id,
    round(median(largeur_cm * longueur_cm * profondeur_cm) / 1000, 2) as volume_boite_l,
    count(*) as nb_editions_mesurees
from {{ ref('stg_bgg__versions') }}
where langue = 'French'
    and largeur_cm > 0 and longueur_cm > 0 and profondeur_cm > 0
    and largeur_cm * longueur_cm * profondeur_cm between {{ var('volume_boite_min_l') }} * 1000
        and {{ var('volume_boite_max_l') }} * 1000
group by jeu_id
