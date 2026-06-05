import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import pydeck as pdk

from src.ui_state import get_current_dataset
from src.dataset_config import get_dataset_config
from src.lectura import load_dataframe
from src.validaciones import validar_coordenadas,evaluar_cotas_america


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
CRITERIO = [config.get("pais"),config.get("observador"),config.get("provincia"),
            "scientificName", "kingdom", "family"]
INFO_TABLA = config.get("taxonomica") + config.get("fecha")
INFO_TABLA.append(config.get("pais"))
PAGINA_ACTUAL = "ficha"

def extraer_multimedia(nombre,df_multimedia,id_media):
    imagenes = []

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
                    if ".mp3" in valor or ".wav" in valor or ".MP3" in valor:
                        return valor
                if nombre == "inaturalist":
                    if ".jpeg" in valor or ".jpg" in valor:
                        imagenes.append(valor)

    if nombre == "inaturalist":
        return imagenes
                
    return None

@st.cache_data
def preparar_mapa(dataset_name,path):
    cant_errores = 0
    if dataset_name != "iadiza":
        # Pendiente a revisar!!!!!!!!!!!!!!!
        cant_errores += validar_coordenadas(dataset_name).get("cantidad_invalidos")
        cant_errores += len(evaluar_cotas_america(dataset_name).get("lista_ids"))
    if path:
        df_multimedia = load_dataframe(dataset_name,path)
        return df_multimedia,cant_errores

@st.cache_resource
def crear_mapa(df,criterio_seleccionado,name,mapa_seleccionado):
    #Cambie a pydeck porque folium es una cagada
    df_coor = df[[id,LAT,LON]].copy()

    if criterio_seleccionado is not None:
        paleta = pdk.data_utils.assign_random_colors(df[criterio_seleccionado])
        df_coor['COLOR'] = df[criterio_seleccionado].map(paleta)
    else:
        # Asignación ultra rápida del color por defecto
        df_coor['COLOR'] = pd.Series([[51, 136, 255, 160]] * len(df_coor), index=df_coor.index)

   
    if mapa_seleccionado == "Ocurrencia":
        puntos = pdk.Layer(
                            "ScatterplotLayer",
                            data=df_coor,
                            id = "capa_puntos",
                            get_position=f"[{LON},{LAT}]",
                            get_fill_color = "COLOR",
                            get_radius = 5000,
                            radius_min_pixels=4,
                            radius_max_pixels=9,
                            auto_highlight=True,
                            pickable = True,
                            stroked = True,
                            get_line_color = [255,255,255],
                            line_width_min_pixels=1,
                        )
        inclinacion = 0
    elif mapa_seleccionado == "Densidad":
        puntos = pdk.Layer(
            "HexagonLayer",
            data=df_coor,
            get_position=f"[{LON}, {LAT}]",
            radius=15000,          
            elevation_scale=50,
            elevation_range=[0, 5000],
            extruded=True,      
            coverage=1
    )
        inclinacion = 45 
    mapa_inicial = pdk.ViewState(
                         latitude = df_coor[LAT].mean(),
                         longitude = df_coor[LON].mean(),
                         zoom = 3,
                         pitch = inclinacion,
                    )
    return pdk.Deck( layers=[puntos], initial_view_state=mapa_inicial, map_style="road")


def criterio_disp(opciones,df):
    opciones_disponibles = []
    for opc in opciones:
        if opc in df.columns or opc == "-----":
            opciones_disponibles.append(opc)
    return opciones_disponibles

@st.fragment
def renderizar_multimedia(url_imagen,id_selec):
 with st.expander("📷 Ver fotografía del espécimen"):
        if "punto_act" not in st.session_state or st.session_state["punto_act"] != id_selec:
            st.session_state["punto_act"] = id_selec
            st.session_state["pos_imagen"] = 0

        if st.session_state["pos_imagen"] >= len(url_imagen):
            st.session_state["pos_imagen"] = 0

        st.caption(f"Imagen {st.session_state['pos_imagen'] + 1} de {len(url_imagen)}")
        st.image(url_imagen[st.session_state["pos_imagen"] ],width=300)

        if len(url_imagen) > 1:
            col_izq, col_der, vacio = st.columns([1, 1, 3]) # Columnas para juntar los botones
            with col_izq:
                if st.session_state["pos_imagen"] > 0:
                    if st.button("←", key="btn_atras"):
                        st.session_state["pos_imagen"] -= 1  
                        st.rerun()   
            with col_der:
                if st.session_state["pos_imagen"] < len(url_imagen) - 1:
                    if st.button("→", key="btn_adelante"):
                        st.session_state["pos_imagen"] += 1
                        st.rerun() 

if st.button("⬅️ Cambiar filtros del mapa"):
        st.switch_page("pages/03_Busqueda.py")

st.title("🌎 Visualizacion geografica")

try:
    df_datos = st.session_state.get("df_datos")
except Exception:
        st.warning("No hay datos disponibles. Revisa que hayas generado los archivos procesados con `generar_processed.py`.")
        st.stop()

#Vuelve a la pagina de busqueda si se cambia el dataset
if st.session_state.get("nombre_dataset") != dataset_name or st.session_state.get("limite_al_buscar") != st.session_state.get("max_filas"):
    st.session_state.pop("df_datos", None)
    st.session_state["cambio_dataset"] = True
    st.switch_page("pages/03_Busqueda.py")  

if df_datos is None or df_datos.empty or st.session_state["nombre_dataset"] == "iadiza":
        st.error("⚠️ No se encontraron los datos para generar al grafico")
        if st.button("Volver a busqueda"):
            st.switch_page("pages/03_Busqueda.py")
        st.stop()

multimedia,errores = preparar_mapa(dataset_name,config.get('multimedia'))

#Me aseguro que solo se ejecute la primera vez que se entra a la pagina
if st.session_state["nombre_pagina"] != PAGINA_ACTUAL:
    st.toast(f"Se han excluido {errores} registros del mapa", icon = "⚠️", duration="infinite")
    st.session_state["nombre_pagina"] = PAGINA_ACTUAL

opciones_mapa = ["Ocurrencia","Densidad"]
seleccion_criterio = st.pills(
    "Filtrar por",
    options=criterio_disp(CRITERIO, df_datos),
    selection_mode="single"
)
seleccion_mapa = st.selectbox("Seleccione el tipo de mapa", opciones_mapa, index=0)



col_mapa, col_ficha = st.columns([0.6, 0.4])


with col_mapa:
    if seleccion_mapa == "Ocurrencia":
        evento_punto = st.pydeck_chart(
                            crear_mapa(df_datos,seleccion_criterio,dataset_name,seleccion_mapa), 
                            width=1200, 
                            height=750,
                            on_select = "rerun",
                            selection_mode="single-object",
                            key=f"mapa_ocurrencia_{dataset_name}"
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
                    #st.write(id_selec)
                    id_selec_str = str(id_selec)
                    df_indexado = df_datos.set_index(id)
                    df_seleccionado = df_indexado.loc[[id_selec]]
                    cols_presentes = [c for c in INFO_TABLA if c in df_seleccionado.columns]
                    datos = df_seleccionado[cols_presentes].iloc[0]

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
                            url_audio = extraer_multimedia(dataset_name,multimedia, id_selec)
                            #st.write(url_audio)
                            if url_audio is not None:
                                st.audio(url_audio, format="audio/mp3")
                            else:
                                st.info("No se encontro audio para esta observacion")
                
                        if dataset_name == "inaturalist":
                            url_imagen = extraer_multimedia(dataset_name,multimedia, id_selec)
                            if url_imagen is not None and len(url_imagen) != 0:
                                 #st.write(url_imagen)
                                 renderizar_multimedia(url_imagen,id_selec)        
                            else:
                                st.info("No se encontro imagen para esta observacion")
                else:
                    st.info("👆 Haz clic sobre un punto del mapa para desplegar su información.")
                
            else:
                st.info("👆 Haz clic sobre un punto del mapa para desplegar su información.")

    else:  
                        st.pydeck_chart(
                            crear_mapa(df_datos,seleccion_criterio,dataset_name,seleccion_mapa), 
                            width=1500, 
                            height=750,
                            key=f"mapa_densidad_{dataset_name}"
                            )

