-- La palette de chaque époque : six couleurs, de la plus présente à la moins présente.
select epoque_id, rang, couleur, part
from {{ ref('stg_couvertures__palettes') }}
