select m.n as tong_mart, s.n as tong_staging
from (select coalesce(sum(so_tin), 0) as n from {{ ref('mart_price_by_district') }}) m,
     (select count(*) as n from {{ ref('stg_listings') }}
      where price is not null and area_name is not null) s
where m.n <> s.n