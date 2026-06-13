# waze_ur_ubicaciones

Aplicación Streamlit para visualizar ubicaciones de UR y PUR desde archivos CSV.

## Qué hace `mapa.py`

- Carga archivos CSV desde la carpeta `entradacsv`
- Muestra datos de UR y PUR en un mapa interactivo
- Ofrece tres tipos de visualización: `HexagonLayer`, `HeatmapLayer` y `ScatterplotLayer`
- Permite filtrar por rango de fechas con un slider de selección horizontal
- Muestra por defecto los últimos 14 días disponibles
- Descarga los datos filtrados en CSV
- Usa OpenStreetMap como capa base gratuita si no hay token de Mapbox
- Admite token de Mapbox desde `MAPBOX_API_KEY` o `DECKGL_MAPBOX_KEY`

## Ejemplo de archivos CSV

Coloca tus archivos CSV en `entradacsv/`. Los nombres pueden ser similares a:

- `ur.csv`
- `pur.csv`
- `20260601_ur.csv`
- `20260314_pur.csv`

Los archivos de UR deben incluir al menos las columnas:
- `coordinates` (lat lon)
- `Open on`

Los archivos de PUR deben incluir al menos las columnas:
- `latitude`
- `longitude`
- `Added on`

## Cómo ejecutar

1. Coloca los CSV en `entradacsv/`
2. Instala dependencias:

```bash
pip install streamlit pandas pydeck
```

3. Ejecuta:

```bash
streamlit run mapa.py
```

4. Si tienes token de Mapbox, configura la variable de entorno:

```bash
export MAPBOX_API_KEY="tu_token_mapbox"
```

Si no, la aplicación seguirá mostrando el mapa usando OpenStreetMap.
