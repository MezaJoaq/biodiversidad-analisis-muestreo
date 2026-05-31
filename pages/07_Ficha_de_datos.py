import streamlit as st
import pandas as pd
import folium
from src.ui_state import get_current_dataset
from src.dataset_config import get_dataset_config
from src.lectura import load_dataframe
from src.validaciones import validar_coordenadas
from streamlit_folium import st_folium

dataset_name = get_current_dataset(page_key = "ficha")
config = get_dataset_config(dataset_name)
LAT = config.get("latitud")
LON = config.get("longitud")

try:
    df_full = load_dataframe(dataset_name)
   
except Exception:
    st.warning("No hay datos disponibles. Revisa que hayas generado los archivos procesados con `generar_processed.py`.")
    st.stop()

resultado = validar_coordenadas(dataset_name, path = None)
#Elimino los registros invalidos
df_filtrado = df_full[~df_full[config.get("id")].isin(resultado["lista_invalidos"])]

st.set_page_config(
    page_title = "Ficha geografica",
    page_icon = "🌎",
    layout = "wide",
)
df_coor = df_filtrado[[LAT,LON]]
st.title("🌎 Visualizacion geografica")

st.subheader(F"Cantidad de registros eliminados {resultado["cantidad_invalidos"]}")
mapa_darwin = folium.Map(location=[df_coor[LAT].mean(), df_coor[LON].mean()], zoom_start = 10)

st_folium(mapa_darwin, width=800, height=500)