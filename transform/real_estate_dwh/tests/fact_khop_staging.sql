select f.n as so_dong_fact, s.n as so_dong_staging
from (select count(*) as n from {{ ref('fact_listings') }}) f,
     (select count(*) as n from {{ ref('stg_listings') }}) s
where f.n <> s.n