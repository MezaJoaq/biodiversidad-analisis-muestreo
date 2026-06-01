import streamlit as st
import pandas as pd
import folium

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
CRITERIO = [config.get("pais"),config.get("observador"),config.get("provincia"),"scientificName"
            ,"kingdom","family"]


try:
    df_full = load_dataframe(dataset_name)
    df_datos = st.session_state.get("df_datos")
except Exception:
    st.warning("No hay datos disponibles. Revisa que hayas generado los archivos procesados con `generar_processed.py`.")
    st.stop()

resultado = validar_coordenadas(dataset_name, path = None)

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

def crear_mapa(df):
    mapa_darwin = folium.Map(location=[df[LAT].mean(), df[LON].mean()], zoom_start = 10)

    #Utilizo FastMarkerCluster para optimizar el grafico
    coordenadas = df.values.tolist()
    FastMarkerCluster(data = coordenadas, control = True).add_to(mapa_darwin)

    if coordenadas:
        mapa_darwin.fit_bounds(coordenadas)

    return mapa_darwin


st_folium(crear_mapa(df_coor), 
          width=800, 
          height=500
          )

def criterio_disp(opciones):
    opciones_disponibles = []
    for opc in opciones:
        if opc in df_full.columns:
            opciones_disponibles.append(opc)
    return opciones_disponibles

seleccion = st.selectbox("Seleccionar criterio",df_full[criterio_disp(CRITERIO)].columns)

if st.button("Cambiar filtros del mapa"):
        st.switch_page("pages/03_Busqueda.py")