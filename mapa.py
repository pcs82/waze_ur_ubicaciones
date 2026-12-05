import datetime
import streamlit as st
import pandas as pd
import pydeck as pdk
import os
import glob

MAPBOX_TOKEN = os.getenv("MAPBOX_API_KEY") or os.getenv("DECKGL_MAPBOX_KEY")
if MAPBOX_TOKEN:
    pdk.settings.mapbox_api_key = MAPBOX_TOKEN

st.set_page_config(page_title="Waze Location Viewer", layout="wide")
st.title("🗺️ Waze Location Viewer")

CSV_DIR = "entradacsv"

# --- Funciones de carga ---
@st.cache_data
def load_ur(filename):
    df = pd.read_csv(os.path.join(CSV_DIR, filename), on_bad_lines='skip')

    # Auto-detectar formato por columnas presentes
    if "coordinates" in df.columns:
        # --- Formato antiguo: columna "coordinates" con "lat lon" ---
        coords = df["coordinates"].str.strip().str.split(r"\s+", expand=True)
        df["lat"] = pd.to_numeric(coords[0], errors="coerce")
        df["lon"] = pd.to_numeric(coords[1], errors="coerce")
        df["date"] = pd.to_datetime(df["Open on"], errors="coerce")
        # Normalizar nombre de tipo
        if "Type" in df.columns:
            df["type"] = df["Type"]
    elif "url" in df.columns:
        # --- Formato nuevo: coordenadas en la URL (lon=X&lat=Y) ---
        df["lat"] = df["url"].str.extract(r"lat=([-\d.]+)").astype(float)
        df["lon"] = df["url"].str.extract(r"lon=([-\d.]+)").astype(float)
        df["date"] = pd.to_datetime(df["date opened"], errors="coerce")
        # "type" ya existe en el CSV nuevo
    else:
        # Formato desconocido — devolver vacío
        return pd.DataFrame()

    return df

@st.cache_data
def load_pur(filename):
    df = pd.read_csv(os.path.join(CSV_DIR, filename), on_bad_lines='skip')
    if "latitude" not in df.columns or "longitude" not in df.columns:
        return pd.DataFrame()
    df["lat"] = pd.to_numeric(df["latitude"], errors="coerce")
    df["lon"] = pd.to_numeric(df["longitude"], errors="coerce")
    df["Added on"] = pd.to_datetime(df["Added on"], errors="coerce") if "Added on" in df.columns else pd.NaT
    return df


def get_csv_files(directory):
    if not os.path.isdir(directory):
        return []
    return sorted([os.path.basename(path) for path in glob.glob(os.path.join(directory, "*.csv"))], reverse=True)


# --- Listar archivos disponibles ---
all_files = get_csv_files(CSV_DIR)
ur_files = [f for f in all_files if "ur" in f.lower() and "pur" not in f.lower() and f.lower().endswith(".csv")]
pur_files = [f for f in all_files if "pur" in f.lower() and f.lower().endswith(".csv")]

if not all_files:
    st.error(f"No se encontraron archivos CSV en '{CSV_DIR}'. Añade archivos .csv en esa carpeta y recarga.")
    st.stop()

if not ur_files:
    st.warning("No se encontraron archivos UR en el directorio CSV.")
if not pur_files:
    st.warning("No se encontraron archivos PUR en el directorio CSV.")

# --- Sidebar ---
st.sidebar.markdown("## ⚙️ Configuración")

# Selector de archivo
st.sidebar.markdown("### 📂 Archivos")
selected_ur = st.sidebar.selectbox("CSV de URs", ur_files, index=ur_files.index("ur.csv") if "ur.csv" in ur_files else 0) if ur_files else None
selected_pur = st.sidebar.selectbox("CSV de PURs", pur_files, index=pur_files.index("pur.csv") if "pur.csv" in pur_files else 0) if pur_files else None

# Comparar dos fechas
st.sidebar.markdown("### 🔀 Comparar")
compare_mode = st.sidebar.checkbox("Comparar con otro archivo UR")
selected_ur2 = None
if compare_mode:
    if selected_ur and len(ur_files) > 1:
        second_choices = [f for f in ur_files if f != selected_ur]
        if second_choices:
            selected_ur2 = st.sidebar.selectbox("Segundo CSV de URs", second_choices, index=0, key="ur2")
        else:
            st.sidebar.warning("No hay otro archivo UR disponible para comparar.")
    else:
        st.sidebar.warning("Se necesita al menos dos archivos UR para comparar.")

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
show_pur = st.sidebar.checkbox("PURs", False)

# --- Cargar datos ---
df_ur = load_ur(selected_ur) if selected_ur else pd.DataFrame()
df_pur = load_pur(selected_pur) if selected_pur else pd.DataFrame()
if selected_ur and df_ur.empty:
    st.warning(f"No se pudo cargar UR desde '{selected_ur}'. Revisa el formato del CSV.")
if selected_pur and df_pur.empty:
    st.warning(f"No se pudo cargar PUR desde '{selected_pur}'. Revisa el formato del CSV.")

# --- Filtros por fecha ---
st.sidebar.markdown("### 📅 Filtro de fecha")
st.sidebar.markdown("Selecciona el rango de fechas. Por defecto se muestran los últimos 14 días disponibles.")
if "date" in df_ur.columns and df_ur["date"].notna().any():
    min_date = df_ur["date"].min().date()
    max_date = df_ur["date"].max().date()
    default_start = max(min_date, max_date - datetime.timedelta(days=14))
    date_range = st.sidebar.slider(
        "Rango fechas URs (últimos 14 días predeterminados)",
        min_value=min_date,
        max_value=max_date,
        value=(default_start, max_date),
        format="DD/MM/YYYY",
        key="ur_date_range",
    )
    if isinstance(date_range, tuple) and len(date_range) == 2:
        df_ur = df_ur[(df_ur["date"].dt.date >= date_range[0]) & (df_ur["date"].dt.date <= date_range[1])]

if df_pur["Added on"].notna().any():
    min_date_p = df_pur["Added on"].min().date()
    max_date_p = df_pur["Added on"].max().date()
    default_start_p = max(min_date_p, max_date_p - datetime.timedelta(days=14))
    date_range_p = st.sidebar.slider(
        "Rango fechas PURs (últimos 14 días predeterminados)",
        min_value=min_date_p,
        max_value=max_date_p,
        value=(default_start_p, max_date_p),
        format="DD/MM/YYYY",
        key="pur_date",
    )
    if isinstance(date_range_p, tuple) and len(date_range_p) == 2:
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
map_points_list = []

if show_ur and not df_ur.empty:
    ur_points = df_ur[["lat", "lon"]].dropna()
    if not ur_points.empty:
        layers.append(make_layer(ur_points, layer_type, [200, 30, 0, 160]))
        map_points_list.append(ur_points)

if show_pur and not df_pur.empty:
    pur_points = df_pur[["lat", "lon"]].dropna()
    if not pur_points.empty:
        layers.append(make_layer(pur_points, layer_type, [0, 100, 200, 160]))
        map_points_list.append(pur_points)

if compare_mode and selected_ur2:
    df_ur2 = load_ur(selected_ur2)
    if not df_ur2.empty:
        ur2_points = df_ur2[["lat", "lon"]].dropna()
        if not ur2_points.empty:
            layers.append(make_layer(ur2_points, layer_type, [0, 200, 50, 160]))
            map_points_list.append(ur2_points)

map_points = pd.concat(map_points_list, ignore_index=True) if map_points_list else pd.DataFrame(columns=["lat", "lon"])

# --- Renderizar mapa ---
if layers and not map_points.empty:
    center_lat = float(map_points["lat"].mean())
    center_lon = float(map_points["lon"].mean())
    initial_view = pdk.ViewState(
        latitude=center_lat,
        longitude=center_lon,
        zoom=zoom,
        pitch=pitch,
    )
    if MAPBOX_TOKEN:
        map_style = "mapbox://styles/mapbox/dark-v10"
        st.pydeck_chart(
            pdk.Deck(
                map_style=map_style,
                initial_view_state=initial_view,
                layers=layers,
            )
        )
    else:
        st.info("Usando capa gratuita de OpenStreetMap como fondo.")
        tile_layer = pdk.Layer(
            "TileLayer",
            data="https://c.tile.openstreetmap.org/{z}/{x}/{y}.png",
            min_zoom=0,
            max_zoom=19,
            tile_size=256,
            opacity=1,
            pickable=False,
        )
        st.pydeck_chart(
            pdk.Deck(
                map_style=None,
                initial_view_state=initial_view,
                layers=[tile_layer] + layers,
            )
        )
else:
    st.error("Elige al menos una capa con datos válidos")

# --- Estadísticas ---
st.markdown("---")
st.markdown("## 📊 Estadísticas")
col1, col2 = st.columns(2)

with col1:
    st.markdown(f"**URs cargadas:** {len(df_ur)}")
    if not df_ur.empty:
        if "type" in df_ur.columns:
            st.markdown("**Por tipo:**")
            st.dataframe(df_ur["type"].value_counts().reset_index().rename(columns={"type": "Tipo", "count": "Cantidad"}), hide_index=True)
        if "State" in df_ur.columns:
            st.markdown("**Por comunidad:**")
            st.dataframe(df_ur["State"].value_counts().head(10).reset_index().rename(columns={"State": "Estado", "count": "Cantidad"}), hide_index=True)
    else:
        st.info("No hay datos UR válidos para mostrar estadísticas.")

with col2:
    st.markdown(f"**PURs cargadas:** {len(df_pur)}")
    if not df_pur.empty:
        if "Type" in df_pur.columns:
            st.markdown("**Por tipo:**")
            st.dataframe(df_pur["Type"].value_counts().reset_index().rename(columns={"Type": "Tipo", "count": "Cantidad"}), hide_index=True)
        if "City" in df_pur.columns:
            st.markdown("**Por ciudad (top 10):**")
            st.dataframe(df_pur["City"].value_counts().head(10).reset_index().rename(columns={"City": "Ciudad", "count": "Cantidad"}), hide_index=True)
    else:
        st.info("No hay datos PUR válidos para mostrar estadísticas.")

# --- Exportar CSV filtrado ---
st.markdown("---")
st.markdown("## 💾 Exportar datos filtrados")
col_exp1, col_exp2 = st.columns(2)
with col_exp1:
    st.download_button("⬇️ Descargar URs filtradas", df_ur.to_csv(index=False), file_name="ur_filtrado.csv", mime="text/csv")
with col_exp2:
    st.download_button("⬇️ Descargar PURs filtradas", df_pur.to_csv(index=False), file_name="pur_filtrado.csv", mime="text/csv")