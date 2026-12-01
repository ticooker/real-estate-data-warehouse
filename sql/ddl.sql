-- ============================================================
-- DDL cho Data Warehouse bất động sản (Supabase PostgreSQL)
-- Tạo các schema và bảng mà pipeline cần có sẵn trước lần chạy đầu.
-- Các schema/bảng khác do công cụ tự tạo:
--   * marts, marts_snapshots: do dbt tạo (dbt run, dbt snapshot)
--   * listings_temp_upload: bảng đệm do script_load.py tạo trong lúc nạp
-- Cấu trúc bên dưới lấy từ information_schema và pg_indexes của database thật (30/11/2026).
-- ============================================================

create schema if not exists staging;
create schema if not exists ops;

-- ------------------------------------------------------------
-- staging.listings: bảng nạp gia tăng bằng row_hash (script_load.py)
-- ------------------------------------------------------------
create table if not exists staging.listings (
    list_id              bigint primary key,
    ad_id                bigint,
    subject              text,
    price                bigint,
    price_million_per_m2 double precision,
    size                 double precision,
    region_name          text,
    area_name            text,
    ward_name            text,
    street_name          text,
    latitude             double precision,
    longitude            double precision,
    rooms                integer,
    toilets              integer,
    floors               integer,
    category_name        text,
    house_type           text,
    legal_document       text,
    furnishing           text,
    direction            text,
    raw_params_json      jsonb,
    account_name         text,
    posted_at_estimated  timestamp without time zone,
    scraped_at           timestamp without time zone,
    loaded_at            timestamp without time zone default now(),
    row_hash             text,
    first_seen_at        timestamp without time zone default now(),
    updated_at           timestamp without time zone default now(),
    property_group       text,
    property_subtype     text
);

-- ------------------------------------------------------------
-- ops.etl_run_log: nhật ký chạy pipeline (extract, load, dbt_run, dbt_snapshot, dbt_test)
-- ------------------------------------------------------------
create table if not exists ops.etl_run_log (
    run_id         bigserial primary key,
    stage          text not null,
    status         text not null,
    started_at     timestamp without time zone not null,
    finished_at    timestamp without time zone not null,
    duration_s     numeric,
    rows_in        integer,
    rows_new       integer,
    rows_changed   integer,
    rows_unchanged integer,
    error_message  text,
    github_run_id  text,
    details        jsonb
);

-- ------------------------------------------------------------
-- ops.v_pipeline_health: view giám sát pipeline
-- Mỗi stage lấy một dòng, là lần chạy gần nhất của stage đó.
-- ------------------------------------------------------------
create or replace view ops.v_pipeline_health as
select distinct on (stage)
    stage,
    status,
    started_at,
    finished_at,
    duration_s,
    rows_in,
    rows_new,
    rows_changed,
    rows_unchanged,
    error_message,
    github_run_id,
    details
from ops.etl_run_log
order by stage, started_at desc;
