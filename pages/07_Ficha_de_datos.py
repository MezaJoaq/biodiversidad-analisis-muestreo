import streamlit as st
import pandas as pd
import folium
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import pydeck as pdk

from src.ui_state import get_current_dataset
from src.dataset_config import get_dataset_config
from src.lectura import load_dataframe
from src.validaciones import validar_coordenadas
from streamlit_folium import st_folium
from folium.plugins import MarkerCluster, FastMarkerCluster

st.set_page_config(
    page_title = "Ficha geografica",
    page_icon = "🌎",
    layout = "wide",
)

st.title("🌎 Visualizacion geografica")

dataset_name = get_current_dataset(page_key = "ficha")
config = get_dataset_config(dataset_name)
id = config.get("id")
LAT = config.get("latitud")
LON = config.get("longitud")
CRITERIO = ["-----",config.get("pais"),config.get("observador"),config.get("provincia"),config.get("id"),
            "scientificName", "kingdom", "family"]

codigo_js = """
    function (row) {
        var marker = L.circleMarker(new L.LatLng(row[0], row[1]), {
            radius: 7,
            color: '#ffffff',
            weight: 1.5,
            fillColor: row[2], 
            fillOpacity: 0.9
        });
        return marker;
    }
"""

def crear_criterio(seleccion):
    valores_unicos = df_full[seleccion].dropna().unique()
    cant_unico = len(valores_unicos)
    mapa_colores = plt.get_cmap('hsv', cant_unico)
    dict_color = {
        valor : list(mapa_colores(i, bytes=True)[:3]) + [160]
        for i, valor in enumerate(valores_unicos)
    }
    return dict_color


def crear_mapa(df):
    #Cambie a pydeck porque folium es una cagada
    mapa_inicial = pdk.ViewState(
                         latitude = df[LAT].mean(),
                         longitude = df[LON].mean(),
                         zoom = 10,
                         pitch = 0,
                    )
    puntos_mapa = pdk.Layer(
                        "ScatterplotLayer",
                        data=df,
                        get_position=f"[{LON},{LAT}]",
                        get_fill_color = "COLOR",
                        get_radius = 50000,
                        pickable = True,
                        stroked = True,
                        get_line_color = [255,255,255],
                        line_width_min_pixels=1,
                    )
    mapa_darwin = pdk.Deck(
                        layers=[puntos_mapa],
                        initial_view_state=mapa_inicial,
                        map_style="road",
                     )
    
    return mapa_darwin


def criterio_disp(opciones):
    opciones_disponibles = []
    for opc in opciones:
        if opc in df_full.columns or opc == "-----":
            opciones_disponibles.append(opc)
    return opciones_disponibles


try:
    df_full = load_dataframe(dataset_name)
    df_datos = st.session_state.get("df_datos")
except Exception:
    st.warning("No hay datos disponibles. Revisa que hayas generado los archivos procesados con `generar_processed.py`.")
    st.stop()

resultado = validar_coordenadas(dataset_name, path = None)

#Vuelve a la pagina de busqueda si se cambia el dataset
if st.session_state.get("nombre_dataset") != dataset_name:
    st.session_state.pop("df_datos", None)
    st.session_state["cambio_dataset"] = True
    st.switch_page("pages/03_Busqueda.py")  

#Aseguro que no tire error al refrescar la pagina
if df_datos is None or df_datos.empty:
    st.error("⚠️ No se encontraron los datos para generar al grafico")
    if st.button("Volver a busqueda"):
        st.switch_page("pages/03_Busqueda.py")
    st.stop()
else:
    df_completo = df_datos.merge(
        df_full[[id,LAT,LON]],
        on = id,
        how = 'left'
        )
    
# Elimino los registros invalidos
    df_filtrado = df_completo[~df_completo[config.get("id")].isin(resultado["lista_invalidos"])]
    df_coor = df_filtrado[[LAT,LON]]

st.subheader(F"Cantidad de registros eliminados {resultado["cantidad_invalidos"]}")

seleccion = st.selectbox("Seleccionar criterio",criterio_disp(CRITERIO))

if seleccion != "-----":
    colores = crear_criterio(seleccion)
    valores_seleccion = df_coor[id].map(df_full.set_index(id)[seleccion])
    df_coor['COLOR'] = valores_seleccion.map(colores)
    df_coor['COLOR'] = df_coor['COLOR'].apply(lambda x: x if isinstance(x, list) else [[128, 128, 128, 160]])
else:
    df_coor['COLOR'] = [[51, 136, 255, 160]] * len(df_coor)

st.pydeck_chart(crear_mapa(df_coor), 
          width=800, 
          height=500
          )

if st.button("Cambiar filtros del mapa"):
        st.switch_page("pages/03_Busqueda.py")