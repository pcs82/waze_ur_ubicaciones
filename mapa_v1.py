import streamlit as st
import pandas as pd
import pydeck as pdk

#csventrada = pd.read_csv("entradacsv/ur.csv")
#print (csventrada)

def from_data_file(filename):
    #    url = (        "https://raw.githubusercontent.com/streamlit/"        "example-data/master/hello/v1/%s" % filename    )
    csventrada = "entradacsv/%s" % filename
    return pd.read_csv(csventrada)

try:
    ALL_LAYERS = {
        "URs": pdk.Layer(
            "HexagonLayer",
            # data=from_data_file("/entradacsv/ur.csv"),
            data = from_data_file("ur.csv"),
            get_position=["lon", "lat"],
            radius = 800,
            elevation_scale=100,
            elevation_range=[0, 1000],
            extruded=True,
        ),
        "PURs": pdk.Layer(
            "HexagonLayer",
            # data=from_data_file("/entradacsv/ur.csv"),
            data = from_data_file("pur.csv"),
            get_position=["longitude", "latitude"],
            radius = 800,
            elevation_scale=100,
            elevation_range=[0, 1000],
            extruded=True,
        )
    }
    st.sidebar.markdown("### Capas de Mapa")
    selected_layers = [
        layer
        for layer_name, layer in ALL_LAYERS.items()
        if st.sidebar.checkbox(layer_name, True)
    ]
    if selected_layers:
        st.pydeck_chart(
            pdk.Deck(
                map_style=None,
                initial_view_state={
                    "latitude": 37.76,
                    "longitude": -4,
                    "zoom": 7,
                    "pitch": 50,
                },
                layers=selected_layers,
            )
        )
    else:
        st.error("Elige al menos una capa")
except KeyError as e:
    st.error(
        """
        **This demo requires internet access.**
        Connection error: %s
    """
        % e.reason
    )