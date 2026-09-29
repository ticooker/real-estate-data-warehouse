select
    region_name,
    area_name,
    count(*) as so_tin,
    round(avg(price)::numeric, 0) as gia_trung_binh,
    round(avg(price_million_per_m2)::numeric, 2) as gia_trieu_m2_trung_binh,
    round(avg(size)::numeric, 1) as dien_tich_trung_binh
from {{ ref('stg_listings') }}
where price is not null and area_name is not null
group by region_name, area_name
order by so_tin desc
