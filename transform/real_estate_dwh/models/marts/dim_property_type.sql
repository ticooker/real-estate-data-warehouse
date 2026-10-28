
SELECT DISTINCT
    {{ dbt_utils.generate_surrogate_key([
        'house_type',
        'category_name',
        'legal_document',
        'furnishing'
    ]) }} AS property_type_key,
    house_type,
    category_name,
    legal_document,
    furnishing
FROM {{ ref('stg_listings') }}
