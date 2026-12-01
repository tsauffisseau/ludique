-- Les jeux que la vitrine de Society met déjà en avant (seeds/society_showcase.csv, fourni à la main).
select jeu_id, en_vitrine_depuis
from {{ ref('society_showcase') }}
where jeu_id is not null  -- un CSV sans ligne donne une ligne vide dans dbt
