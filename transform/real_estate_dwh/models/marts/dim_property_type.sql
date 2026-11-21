SELECT DISTINCT
    {{ dbt_utils.generate_surrogate_key([
        'property_group',
        'property_subtype',
        'house_type',
        'category_name',
        'legal_document',
        'furnishing'
    ]) }} AS property_type_key,
    property_group,
    property_subtype,
    house_type,
    category_name,
    legal_document,
    furnishing
FROM {{ ref('stg_listings') }}