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
    scraped_at,
    {{ dbt_utils.generate_surrogate_key(['region_name', 'area_name', 'ward_name']) }} as location_key,

    {{ dbt_utils.generate_surrogate_key([
        'property_group',
        'property_subtype',
        'house_type',
        'category_name',
        'legal_document',
        'furnishing'
    ]) }} AS property_type_key,
    date(posted_at_estimated) as date_key,

    coalesce(price between 100000000 and 1000000000000, false) as is_valid_price,
    coalesce(latitude between 10.3 and 11.2
             and longitude between 106.3 and 107.0, false)     as is_valid_coord
from {{ ref('stg_listings') }}