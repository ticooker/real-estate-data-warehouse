select distinct
    {{ dbt_utils.generate_surrogate_key(['house_type', 'category_name']) }} as property_type_key,
    house_type,
    category_name,
    legal_document,
    furnishing
from {{ ref('stg_listings') }}