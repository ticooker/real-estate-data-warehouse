select distinct
    {{ dbt_utils.generate_surrogate_key(['region_name', 'area_name', 'ward_name']) }} as location_key,
    region_name,
    area_name,
    ward_name
from {{ ref('stg_listings') }}