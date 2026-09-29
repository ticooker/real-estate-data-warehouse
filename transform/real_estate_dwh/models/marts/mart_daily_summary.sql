select
    date_trunc('day', scraped_at) as ngay_cao,
    count(*) as so_tin,
    round(avg(price)::numeric, 0) as gia_trung_binh,
    min(price) as gia_thap_nhat,
    max(price) as gia_cao_nhat
from {{ ref('stg_listings') }}
where scraped_at is not null
group by date_trunc('day', scraped_at)
order by ngay_cao