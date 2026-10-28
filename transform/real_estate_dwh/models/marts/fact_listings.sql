select
    list_id,
    price,
    price_million_per_m2,
    size,
    rooms,
    toilets,
    floors,
    latitude,
    longitude,
    {{ dbt_utils.generate_surrogate_key(['region_name', 'area_name', 'ward_name']) }} as location_key,

    {{ dbt_utils.generate_surrogate_key([
        'house_type',
        'category_name',
        'legal_document',
        'furnishing'
    ]) }} AS property_type_key,
    date(posted_at_estimated) as date_key
from {{ ref('stg_listings') }}