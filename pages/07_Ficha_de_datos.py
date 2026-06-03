import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import pydeck as pdk

from src.ui_state import get_current_dataset
from src.dataset_config import get_dataset_config
from src.lectura import load_dataframe
from src.validaciones import validar_coordenadas


st.set_page_config(
    page_title = "Ficha geografica",
    page_icon = "🌎",
    layout = "wide",
)

dataset_name = get_current_dataset(page_key = "ficha")
config = get_dataset_config(dataset_name)
id = config.get("id")
LAT = config.get("latitud")
LON = config.get("longitud")
CRITERIO = ["-----",config.get("pais"),config.get("observador"),config.get("provincia"),
            "scientificName", "kingdom", "family"]
INFO_TABLA = config.get("taxonomica") + config.get("fecha")
INFO_TABLA.append(config.get("pais"))

def extraer_multimedia(nombre, path,id_media):
    
    df_multimedia = load_dataframe(nombre,path)
    if nombre == 'inaturalist':
        mascara_media = (df_multimedia[config.get("id")].astype(str) == str(id_media))
    else:
        mascara_media = (df_multimedia[config.get('id_url')].astype(str) == id_media)
    df_multimedia_filtrado = df_multimedia[mascara_media]
    #st.write(df_multimedia_filtrado)
    if not df_multimedia_filtrado.empty:
       for indice, fila in df_multimedia_filtrado.iterrows():
            for columna, valor in fila.items():
                valor = str(valor).strip()
                if nombre == "xenocanto":
                    if ".mp3" in valor or ".wav" in valor:
                        return valor
                if nombre == "inaturalist":
                    if ".jpeg" in valor or ".jpg" in valor:
                        return valor
                

    return None

def crear_mapa(df):
    #Cambie a pydeck porque folium es una cagada
    mapa_inicial = pdk.ViewState(
                         latitude = df[LAT].mean(),
                         longitude = df[LON].mean(),
                         zoom = 3,
                         pitch = 0,
                    )
    puntos_mapa = pdk.Layer(
                        "ScatterplotLayer",
                        data=df,
                        id = "capa_puntos",
                        get_position=f"[{LON},{LAT}]",
                        get_fill_color = "COLOR",
                        get_radius = 5000,
                        radius_min_pixels=3.5,
                        auto_highlight=True,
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


if st.button("⬅️ Cambiar filtros del mapa"):
        st.switch_page("pages/03_Busqueda.py")

st.title("🌎 Visualizacion geografica")

try:
    df_full = load_dataframe(dataset_name)
    df_datos = st.session_state.get("df_datos")
except Exception:
    st.warning("No hay datos disponibles. Revisa que hayas generado los archivos procesados con `generar_processed.py`.")
    st.stop()

resultado_invalidos = validar_coordenadas(dataset_name, path = None)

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
        df_full[[id,LAT,LON,'kingdom']],
        on = id,
        how = 'left'
        )
    
# Elimino los registros invalidos
    df_filtrado = df_completo[~df_completo[config.get("id")].isin(resultado_invalidos["lista_invalidos"])]
    df_coor = df_filtrado[[id,LAT,LON]].copy()


seleccion = st.selectbox("Seleccionar criterio",criterio_disp(CRITERIO))

#Guardo los colores en la cache
@st.cache_data
def calcular_color(dato):
    color = tuple(sorted(dato))
    return pdk.data_utils.assign_random_colors(color)

if seleccion != "-----":
    columna_limpia = df_filtrado[seleccion].astype(str).str.strip().str.upper()

    color = calcular_color(columna_limpia)
    df_filtrado['COLOR'] = columna_limpia.map(color)

    df_coor = df_filtrado[[id,LAT, LON, 'COLOR']].copy()
 
else:
    df_coor['COLOR'] = [[51, 136, 255, 160]] * len(df_coor)

col_mapa, col_ficha = st.columns([0.6, 0.4])

with col_mapa:
    evento_punto = st.pydeck_chart(
                        crear_mapa(df_coor), 
                        width=1000, 
                        height=750,
                        on_select = "rerun",
                        selection_mode="single-object"
                        )

with col_ficha:
    if evento_punto is not None and "selection" in evento_punto:
        punto = evento_punto.selection
        objeto_punto = punto["objects"]
        datos_punto = None

        for nombre_capa, lista_puntos in objeto_punto.items():
            if len(lista_puntos) > 0:
                datos_punto = lista_puntos[0]
                break
        if datos_punto is not None:
            id_selec = datos_punto["id"]
            df_seleccionado = df_full.query("id == @id_selec")
            datos = df_seleccionado[INFO_TABLA].iloc[0]

            with st.container(border=True):
                st.subheader("🌿 Informacion taxonomica de la especie")
                st.divider()

                for columna, valor in datos.items():
                    nombre = str(columna).replace('_', ' ').title()
                    col_prop, col_valor = st.columns([1, 2])
                    with col_prop:
                            st.markdown(f"**{nombre}**")
                    with col_valor:
                        texto_valor = valor if valor and str(valor).lower() != 'none' else '-'
                        st.markdown(f"{texto_valor}")
                
                if dataset_name == "xenocanto":
                    url_audio = extraer_multimedia(dataset_name,config.get('multimedia'),id_selec)
                    #st.write(url_audio)
                    if url_audio is not None:
                        st.audio(url_audio, format="audio/mp3")
                    else:
                        st.info("No se encontro audio para esta observacion")
        
                if dataset_name == "inaturalist":
                    url_imagen = extraer_multimedia(dataset_name,config.get('multimedia'),id_selec)
                    if url_imagen is not None:
                        #st.write(url_imagen)
                        with st.expander("📷 Ver fotografía del espécimen"):
                            st.image(url_imagen,width=300)
                    else:
                        st.info("No se encontro imagen para esta observacion")
        else:
            st.info("👆 Haz clic sobre un punto del mapa para desplegar su información.")
        
    else:
        st.info("👆 Haz clic sobre un punto del mapa para desplegar su información.")

st.caption(f"Se han excluido {resultado_invalidos['cantidad_invalidos']} registros del mapa por coordenadas inválidas.")
