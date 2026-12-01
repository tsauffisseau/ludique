-- Une ligne par édition française et par éditeur : « Asmodee | Gigamic » donne deux lignes.
with fr as (
    select jeu_id, version_id, annee_version, nb_langues_version, {{ explode_publishers('editeurs') }} as editeur
    from {{ ref('stg_bgg__versions') }}
    where langue = 'French'
)
select jeu_id, version_id, annee_version, nb_langues_version, trim(editeur) as editeur
from fr
where trim(coalesce(editeur, '')) <> ''
