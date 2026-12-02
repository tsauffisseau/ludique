-- Les éditeurs d'une édition en français, numérotés dans l'ordre alphabétique.
with e as (
    select distinct f.editeur
    from {{ ref('int_editeurs_fr') }} f
    join {{ ref('int_jeux_retenus') }} r on r.jeu_id = f.jeu_id
)
select cast(row_number() over (order by editeur) as bigint) as editeur_id, editeur as nom
from e
