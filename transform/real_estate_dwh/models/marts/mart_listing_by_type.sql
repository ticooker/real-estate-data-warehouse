select
    house_type,
    category_name,
    count(*) as so_tin,
    round(avg(price)::numeric, 0) as gia_trung_binh,
    round(avg(size)::numeric, 1) as dien_tich_trung_binh
from {{ ref('stg_listings') }}
where house_type is not null
group by house_type, category_name
order by so_tin desc