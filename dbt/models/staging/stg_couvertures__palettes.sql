-- Les six couleurs dominantes des couvertures de chaque époque.
select
    cast(epoque_id as integer)  as epoque_id,
    cast(rang as integer)       as rang,
    couleur,
    cast(part as double)        as part
from {{ source('landing', 'couvertures_palettes') }}
