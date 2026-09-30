import streamlit as st
import pandas as pd
from sqlalchemy import create_engine
import os
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="Thị trường BĐS TP.HCM", layout="wide")

@st.cache_resource
def get_engine():
    if "DATABASE_URL" in st.secrets:
        database_url = st.secrets["DATABASE_URL"]
    else:
        database_url = os.environ["DATABASE_URL"]
    database_url = database_url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return create_engine(database_url)

@st.cache_data(ttl=3600)
def load_data(query: str) -> pd.DataFrame:
    return pd.read_sql(query, get_engine())

st.title("🏠 Thị trường Bất động sản TP.HCM")
st.sidebar.header("Bộ lọc")

areas = load_data("SELECT DISTINCT area_name FROM marts.stg_listings WHERE area_name IS NOT NULL ORDER BY area_name")
selected_areas = st.sidebar.multiselect("Khu vực", areas["area_name"].tolist(), default=[])

price_range = st.sidebar.slider(
    "Khoảng giá (tỷ VNĐ)",
    min_value=0.0, max_value=200.0, value=(0.0, 200.0), step=1.0
) 

df_district = load_data("SELECT * FROM marts.mart_price_by_district ORDER BY so_tin DESC")
df_type = load_data("SELECT * FROM marts.mart_listing_by_type ORDER BY so_tin DESC")

col1, col2 = st.columns(2)
with col1:
    st.metric("Tổng số tin", int(df_district["so_tin"].sum()))
with col2:
    st.metric("Giá trung bình toàn TP", f"{df_district['gia_trung_binh'].mean():,.0f} VNĐ")

st.subheader("Giá trung bình theo khu vực")
st.bar_chart(df_district.set_index("area_name")["gia_trung_binh"])

st.subheader("Phân phối theo loại nhà")
st.dataframe(df_type)
import plotly.express as px

where_clauses = ["latitude IS NOT NULL", "longitude IS NOT NULL"]
if selected_areas:
    areas_str = "', '".join(selected_areas)
    where_clauses.append(f"area_name IN ('{areas_str}')")
where_clauses.append(f"price BETWEEN {price_range[0] * 1e9} AND {price_range[1] * 1e9}")

df_map = load_data(f"""
    SELECT list_id, subject, price, size, latitude, longitude,
           area_name, price_million_per_m2
    FROM marts.stg_listings
    WHERE {' AND '.join(where_clauses)}
""")

st.subheader("Bản đồ phân bố tin đăng")
st.caption(f"Đang hiển thị {len(df_map)} tin đăng")
st.map(df_map, latitude="latitude", longitude="longitude", size=100)