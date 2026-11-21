select
    list_id,
    ad_id,
    subject,
    price,
    price_million_per_m2,
    size,
    region_name,
    area_name,
    ward_name,
    street_name,
    latitude,
    longitude,
    rooms,
    toilets,
    floors,
    category_name,
    case house_type
        when 'Nhà hẻm' then 'Nhà ngõ, hẻm'
        when 'Nhà mặt tiền' then 'Nhà mặt phố, mặt tiền'
        when 'Nhà liền kề' then 'Nhà phố liền kề'
        when 'Biệt thự' then 'Nhà biệt thự'
        else house_type
    end as house_type,
    property_group,
    case property_subtype
        when 'Nhà hẻm' then 'Nhà ngõ, hẻm'
        when 'Nhà mặt tiền' then 'Nhà mặt phố, mặt tiền'
        when 'Nhà liền kề' then 'Nhà phố liền kề'
        when 'Biệt thự' then 'Nhà biệt thự'
        else property_subtype
    end as property_subtype,
    legal_document,
    furnishing,
    direction,
    posted_at_estimated,
    scraped_at,
    first_seen_at,
    updated_at
from {{ source('staging', 'listings') }}