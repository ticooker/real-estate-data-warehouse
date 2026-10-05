select distinct
    date(posted_at_estimated) as date_key,
    extract(year from posted_at_estimated) as nam,
    extract(month from posted_at_estimated) as thang,
    extract(quarter from posted_at_estimated) as quy,
    extract(dow from posted_at_estimated) as thu_trong_tuan
from {{ ref('stg_listings') }}
where posted_at_estimated is not null