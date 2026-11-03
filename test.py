import polars as pl

df_28 = pl.read_parquet("raw_listings_2026-10-28.parquet")
df_29 = pl.read_parquet("raw_listings_2026-10-29.parquet")

ids_28 = set(df_28["list_id"].drop_nulls().to_list())
ids_29 = set(df_29["list_id"].drop_nulls().to_list())

print("Số dòng ngày 28:", df_28.height)
print("Số dòng ngày 29:", df_29.height)

print("ID trùng nhau:", len(ids_28 & ids_29))
print("ID mới ngày 29:", len(ids_29 - ids_28))
print("ID không còn xuất hiện ngày 29:", len(ids_28 - ids_29))