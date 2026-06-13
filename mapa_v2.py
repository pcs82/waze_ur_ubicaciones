import streamlit as st
import pandas as pd
import pydeck as pdk
import os
import glob

st.set_page_config(page_title="Waze Location Viewer", layout="wide")
st.title("🗺️ Waze Location Viewer")

CSV_DIR = "entradacsv"

# --- Funciones de carga ---
@st.cache_data
def load_ur(filename):
    df = pd.read_csv(os.path.join(CSV_DIR, filename))
    # Parsear coordenadas "lat lon" en columnas separadas
    coords = df["coordinates"].str.strip().str.split(r"\s+", expand=True)
    df["lat"] = coords[0].astype(float)
    df["lon"] = coords[1].astype(float)
    df["Open on"] = pd.to_datetime(df["Open on"], errors="coerce")
    return df

@st.cache_data
def load_pur(filename):
    df = pd.read_csv(os.path.join(CSV_DIR, filename))
    df["lat"] = df["latitude"].astype(float)
    df["lon"] = df["longitude"].astype(float)
    df["Added on"] = pd.to_datetime(df["Added on"], errors="coerce")
    return df

# --- Listar archivos disponibles ---
all_files = sorted(os.listdir(CSV_DIR))
ur_files = [f for f in all_files if "ur" in f.lower() and "pur" not in f.lower() and f.endswith(".csv")]
pur_files = [f for f in all_files if "pur" in f.lower() and f.endswith(".csv")]

# --- Sidebar ---
st.sidebar.markdown("## ⚙️ Configuración")

# Selector de archivo
st.sidebar.markdown("### 📂 Archivos")
selected_ur = st.sidebar.selectbox("CSV de URs", ur_files, index=ur_files.index("ur.csv") if "ur.csv" in ur_files else 0)
selected_pur = st.sidebar.selectbox("CSV de PURs", pur_files, index=pur_files.index("pur.csv") if "pur.csv" in pur_files else 0)

# Comparar dos fechas
st.sidebar.markdown("### 🔀 Comparar")
compare_mode = st.sidebar.checkbox("Comparar con otro archivo UR")
if compare_mode:
    selected_ur2 = st.sidebar.selectbox("Segundo CSV de URs", ur_files, index=0, key="ur2")

# Tipo de visualización
st.sidebar.markdown("### 🎨 Visualización")
layer_type = st.sidebar.selectbox("Tipo de capa", ["HexagonLayer", "HeatmapLayer", "ScatterplotLayer"])

# Parámetros del mapa
st.sidebar.markdown("### 🎛️ Parámetros")
radius = st.sidebar.slider("Radio", 100, 5000, 800, step=100)
elevation_scale = st.sidebar.slider("Escala elevación", 10, 500, 100, step=10)
zoom = st.sidebar.slider("Zoom", 1, 15, 7)
pitch = st.sidebar.slider("Pitch", 0, 80, 50)

# Capas activas
st.sidebar.markdown("### 📍 Capas")
show_ur = st.sidebar.checkbox("URs", True)
show_pur = st.sidebar.checkbox("PURs", True)

# --- Cargar datos ---
df_ur = load_ur(selected_ur)
df_pur = load_pur(selected_pur)

# --- Filtros por fecha ---
st.sidebar.markdown("### 📅 Filtro de fecha")
if df_ur["Open on"].notna().any():
    min_date = df_ur["Open on"].min().date()
    max_date = df_ur["Open on"].max().date()
    date_range = st.sidebar.date_input("Rango fechas URs", value=(min_date, max_date), min_value=min_date, max_value=max_date)
    if len(date_range) == 2:
        df_ur = df_ur[(df_ur["Open on"].dt.date >= date_range[0]) & (df_ur["Open on"].dt.date <= date_range[1])]

if df_pur["Added on"].notna().any():
    min_date_p = df_pur["Added on"].min().date()
    max_date_p = df_pur["Added on"].max().date()
    date_range_p = st.sidebar.date_input("Rango fechas PURs", value=(min_date_p, max_date_p), min_value=min_date_p, max_value=max_date_p, key="pur_date")
    if len(date_range_p) == 2:
        df_pur = df_pur[(df_pur["Added on"].dt.date >= date_range_p[0]) & (df_pur["Added on"].dt.date <= date_range_p[1])]

# --- Construir capas ---
def make_layer(data, layer_type, color=[200, 30, 0, 160]):
    if layer_type == "HexagonLayer":
        return pdk.Layer(
            "HexagonLayer",
            data=data,
            get_position=["lon", "lat"],
            radius=radius,
            elevation_scale=elevation_scale,
            elevation_range=[0, 1000],
            extruded=True,
        )
    elif layer_type == "HeatmapLayer":
        return pdk.Layer(
            "HeatmapLayer",
            data=data,
            get_position=["lon", "lat"],
            radius_pixels=radius // 10,
            intensity=1,
            threshold=0.3,
        )
    else:  # ScatterplotLayer
        return pdk.Layer(
            "ScatterplotLayer",
            data=data,
            get_position=["lon", "lat"],
            get_color=color,
            get_radius=radius // 4,
            pickable=True,
        )

layers = []
if show_ur:
    layers.append(make_layer(df_ur[["lat", "lon"]], layer_type, [200, 30, 0, 160]))
if show_pur:
    layers.append(make_layer(df_pur[["lat", "lon"]], layer_type, [0, 100, 200, 160]))
if compare_mode:
    df_ur2 = load_ur(selected_ur2)
    layers.append(make_layer(df_ur2[["lat", "lon"]], layer_type, [0, 200, 50, 160]))

# --- Renderizar mapa ---
if layers:
    st.pydeck_chart(
        pdk.Deck(
            map_style="mapbox://styles/mapbox/dark-v10",
            initial_view_state=pdk.ViewState(
                latitude=37.76,
                longitude=-4,
                zoom=zoom,
                pitch=pitch,
            ),
            layers=layers,
        )
    )
else:
    st.error("Elige al menos una capa")

# --- Estadísticas ---
st.markdown("---")
st.markdown("## 📊 Estadísticas")
col1, col2 = st.columns(2)

with col1:
    st.markdown(f"**URs cargadas:** {len(df_ur)}")
    if "Type" in df_ur.columns:
        st.markdown("**Por tipo:**")
        st.dataframe(df_ur["Type"].value_counts().reset_index().rename(columns={"index": "Tipo", "Type": "Tipo", "count": "Cantidad"}), hide_index=True)
    if "State" in df_ur.columns:
        st.markdown("**Por comunidad:**")
        st.dataframe(df_ur["State"].value_counts().head(10).reset_index().rename(columns={"index": "Estado", "State": "Estado", "count": "Cantidad"}), hide_index=True)

with col2:
    st.markdown(f"**PURs cargadas:** {len(df_pur)}")
    if "Type" in df_pur.columns:
        st.markdown("**Por tipo:**")
        st.dataframe(df_pur["Type"].value_counts().reset_index().rename(columns={"index": "Tipo", "Type": "Tipo", "count": "Cantidad"}), hide_index=True)
    if "City" in df_pur.columns:
        st.markdown("**Por ciudad (top 10):**")
        st.dataframe(df_pur["City"].value_counts().head(10).reset_index().rename(columns={"index": "Ciudad", "City": "Ciudad", "count": "Cantidad"}), hide_index=True)

# --- Exportar CSV filtrado ---
st.markdown("---")
st.markdown("## 💾 Exportar datos filtrados")
col_exp1, col_exp2 = st.columns(2)
with col_exp1:
    st.download_button("⬇️ Descargar URs filtradas", df_ur.to_csv(index=False), file_name="ur_filtrado.csv", mime="text/csv")
with col_exp2:
    st.download_button("⬇️ Descargar PURs filtradas", df_pur.to_csv(index=False), file_name="pur_filtrado.csv", mime="text/csv")
