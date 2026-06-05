import streamlit as st
import pandas as pd
from src.ui_state import get_current_dataset
from src.lectura import load_dataframe, get_null_percentage, count_records
from src.dataset_config import get_dataset_config, get_dataset_filepath, DATASET_PROCESSED_FILES, MAX_FILAS
from src.validaciones import validar_coordenadas, validar_fechas
import altair as alt

st.set_page_config(
    page_title="Visualización",
    page_icon="📊",
    layout="wide",
)

# ---------------------------------------------------------
# Funciones Optimizadas con Cache
# ---------------------------------------------------------

@st.cache_data
def get_cached_dataframe(name, max_filas):
    return load_dataframe(name, max_filas=max_filas)

@st.cache_data
def get_cached_metrics(d_name, path, delim, enc):
    # Cantidad de registros sobre el archivo completo (no el DF capado por MAX_FILAS),
    # para que el % sea consistente con los errores que validar_* cuentan sobre todo el archivo.
    cant_registros = count_records(str(path), encoding=enc, delimiter=delim)
    
    # Porcentaje registros con coordenadas válidas
    res_coor = validar_coordenadas(d_name, str(path))
    err_coor = res_coor['cantidad_invalidos']
    porc_coor_val = round(((cant_registros - err_coor) / cant_registros) * 100, 2) if cant_registros > 0 else 0
    
    # Porcentaje registros con fecha válida
    res_fecha = validar_fechas(d_name, str(path))
    err_fecha = res_fecha['anios_posteriores'] + res_fecha['fechas_invalidas']
    porc_fecha_val = round(((cant_registros - err_fecha) / cant_registros) * 100, 2) if cant_registros > 0 else 0
    
    # Porcentaje de campos completados en promedio
    dict_nulos = get_null_percentage(str(path), encoding=enc, delimiter=delim)
    avg_completitud = round(sum(100 - v for v in dict_nulos.values()) / len(dict_nulos), 2)
    
    return {
        "Dataset": d_name.upper(),
        "Registros": cant_registros,
        "% Coordenadas Válidas": porc_coor_val,
        "% Fechas Válidas": porc_fecha_val,
        "% Completitud Promedio": avg_completitud
    }

# 1. Obtener el dataset seleccionado en el sidebar
dataset_name = get_current_dataset("visualizacion")

st.title("📊 Análisis Visual de Biodiversidad")
st.caption(f"Explorando el dataset: **{dataset_name.upper()}**")
st.divider()

# 2. Cargar el DataFrame y su configuración específica
try:
    with st.spinner("Cargando datos..."):
        df = get_cached_dataframe(dataset_name, st.session_state.get("max_filas", MAX_FILAS))
        config = get_dataset_config(dataset_name)
except Exception as e:
    st.error(f"Error al cargar el dataset: {e}")
    st.stop()

# ---------------------------------------------------------
# Ejercicio 3.A: Gráfico de Barras (País / Provincia)
# ---------------------------------------------------------
st.header("📍 Distribución Geográfica")

col_pais = config.get('pais')
col_provincia = config.get('provincia')

# Verificamos si la columna de país existe en el DF
if col_pais and col_pais in df.columns:
    paises_presentes = df[col_pais].dropna().unique()
    
    if len(paises_presentes) > 1:
        col_a_graficar_geo = col_pais
        titulo_geo = "Cantidad de registros por País"
        label_slider_geo = "países"
    else:
        if col_provincia and col_provincia in df.columns:
            col_a_graficar_geo = col_provincia
        elif 'locality' in df.columns:
            col_a_graficar_geo = 'locality'
        elif 'verbatimLocality' in df.columns:
            col_a_graficar_geo = 'verbatimLocality'
        else:
            # Si no hay sub-regiones, volvemos a usar el país para mostrar al menos un gráfico
            col_a_graficar_geo = col_pais
        
        nombre_pais = paises_presentes[0] if len(paises_presentes) > 0 else "el dataset"
        titulo_geo = f"Cantidad de registros en {nombre_pais}"
        label_slider_geo = "ubicaciones"
else:
    col_a_graficar_geo = None
    st.warning(f"La columna de país '{col_pais}' no se encontró en el dataset.")

if col_a_graficar_geo and col_a_graficar_geo in df.columns:
    st.subheader(titulo_geo)
    frecuencias_geo = df[col_a_graficar_geo].value_counts()
    
    if not frecuencias_geo.empty:
        # Si hay más de un elemento, permitimos elegir cuántos mostrar
        if len(frecuencias_geo) > 1:
            n_mostrar_geo = st.slider(
                f"Seleccioná cuántos {label_slider_geo} mostrar",
                min_value=1,
                max_value=min(len(frecuencias_geo), 50),
                value=min(len(frecuencias_geo), 10),
                key="slider_3a"
            )
        else:
            n_mostrar_geo = 1
            
        st.bar_chart(frecuencias_geo.head(n_mostrar_geo))
    else:
        st.info("No hay datos de ubicación para graficar.")
else:
    st.warning("No se encontraron columnas de ubicación compatibles.")

st.divider()

# ---------------------------------------------------------
# Ejercicio 3.B: Gráfico de Líneas (Evolución Temporal)
# ---------------------------------------------------------
st.header("📅 Evolución Temporal")

col_fecha = 'eventDate'

if col_fecha in df.columns:
    st.subheader("Cantidad de registros por Año")
    
    fechas_limpias = pd.to_datetime(df[col_fecha], errors='coerce', utc=True)
    registros_excluidos = fechas_limpias.isna().sum()
    anios = fechas_limpias.dropna().dt.year.astype(int)
    
    if not anios.empty:
        conteo_por_anio = anios.value_counts().sort_index()
        
        if registros_excluidos > 0:
            st.warning(f"⚠️ Se excluyeron **{registros_excluidos}** registros debido a fechas nulas o formatos inconsistentes.")
        else:
            st.success("✅ Todos los registros tienen fechas válidas.")

        st.line_chart(conteo_por_anio)
        
        with st.expander("Ver detalle por año"):
            st.table(conteo_por_anio.rename("Cantidad de Registros").rename_axis("Año"))
    else:
        st.info("No hay registros con fechas válidas para mostrar la evolución temporal.")
else:
    st.error(f"La columna '{col_fecha}' no existe en este dataset.")

st.divider()

# ---------------------------------------------------------
# Ejercicio 3.C: Distribución Taxonómica
# ---------------------------------------------------------
st.header("🧬 Análisis Taxonómico")

# Opciones de nivel taxonómico según la consigna
opciones_taxo = {
    "Clase": "class",
    "Orden": "order",
    "Familia": "family"
}

st.subheader("Distribución por nivel taxonómico")

# Selector para que el usuario elija el nivel (Requisito 3.C)
nivel_seleccionado = st.selectbox(
    "Seleccioná el nivel taxonómico a visualizar",
    options=list(opciones_taxo.keys()),
    index=0,
    help="Elige qué nivel de la jerarquía taxonómica quieres analizar."
)

# Obtenemos el nombre real de la columna en el DataFrame
col_taxo = opciones_taxo[nivel_seleccionado]

if col_taxo in df.columns:
    # Calculamos frecuencias ignorando nulos
    frecuencias_taxo = df[col_taxo].value_counts()
    
    if not frecuencias_taxo.empty:
        # Si hay más de un elemento, permitimos elegir cuántos mostrar
        if len(frecuencias_taxo) > 1:
            n_mostrar_taxo = st.slider(
                f"Mostrar los {nivel_seleccionado.lower()} más frecuentes",
                min_value=1,
                max_value=min(len(frecuencias_taxo), 30),
                value=min(len(frecuencias_taxo), 10),
                key="slider_3c"
            )
        else:
            n_mostrar_taxo = 1
        
        # Graficamos
        st.bar_chart(frecuencias_taxo.head(n_mostrar_taxo))
        
        with st.expander(f"Ver lista completa de {nivel_seleccionado}"):
            st.dataframe(frecuencias_taxo, use_container_width=True)
    else:
        st.info(f"No hay datos disponibles para el nivel: {nivel_seleccionado}.")
else:
    st.error(f"La columna '{col_taxo}' no fue encontrada en este dataset.")

st.divider()

# ---------------------------------------------------------
# Ejercicio 3.D: Completitud de los Datos
# ---------------------------------------------------------
st.header("📊 Calidad de Datos (Completitud)")

with st.spinner("Analizando completitud..."):
    # Obtenemos la ruta del archivo y configuración
    filepath = get_dataset_filepath(dataset_name)
    encoding = config.get('encoding', 'utf-8')
    delimiter = config.get('delimitador', ',')
    
    # Reutilizamos la función del Ejercicio 2.F (Requisito 3.D)
    dict_nulos = get_null_percentage(filepath, encoding=encoding, delimiter=delimiter)
    
    # Convertimos a completitud (100 - nulos)
    dict_completitud = {col: 100 - val for col, val in dict_nulos.items()}
    
    # Creamos DataFrame para graficar
    df_comp = pd.DataFrame(list(dict_completitud.items()), columns=['Columna', 'Porcentaje'])
    df_comp = df_comp.sort_values(by='Porcentaje', ascending=False)

if not df_comp.empty:
    st.subheader("Porcentaje de registros no nulos por columna")
    
    # Usamos Altair para gráfico de barras horizontales (Requisito 3.D)
    chart = alt.Chart(df_comp).mark_bar().encode(
        x=alt.X('Porcentaje:Q', title='Completitud (%)', scale=alt.Scale(domain=[0, 100])),
        y=alt.Y('Columna:N', sort='-x', title='Columna'),
        color=alt.Color('Porcentaje:Q', scale=alt.Scale(scheme='greens'), legend=None),
        tooltip=['Columna', 'Porcentaje']
    ).properties(
        width='container',
        height=max(300, len(df_comp) * 20)  # Ajuste dinámico de altura según cantidad de columnas
    )
    
    st.altair_chart(chart, use_container_width=True)
    
    with st.expander("Ver tabla de completitud"):
        st.dataframe(
            df_comp.rename(columns={'Porcentaje': '% Completitud'}), 
            use_container_width=True, 
            hide_index=True
        )
else:
    st.info("No se pudo calcular la completitud de las columnas.")

st.divider()

# ---------------------------------------------------------
# Ejercicio 3.E: Tabla Comparativa de Datasets
# ---------------------------------------------------------
st.header("🔄 Comparativa entre Datasets")

# Obtenemos la lista de datasets que realmente existen en processed_datasets/
datasets_existentes = []
for d_name in DATASET_PROCESSED_FILES.keys():
    try:
        path = get_dataset_filepath(d_name)
        if path.exists():
            datasets_existentes.append(d_name)
    except Exception:
        continue

if len(datasets_existentes) > 1:
    st.subheader("Resumen estadístico comparado")
    
    data_comparativa = []
    
    with st.spinner("Generando comparativa..."):
        for d_name in datasets_existentes:
            try:
                # Cargamos configuración y ruta
                cfg = get_dataset_config(d_name)
                path = get_dataset_filepath(d_name)
                delim = cfg['delimitador']
                enc = cfg.get('encoding', 'utf-8')
                
                # Usamos la función con caché (Requisito 3.E optimizado)
                metricas = get_cached_metrics(d_name, str(path), delim, enc)
                data_comparativa.append(metricas)
            except Exception as e:
                st.error(f"Error procesando '{d_name}': {e}")

    df_comp_final = pd.DataFrame(data_comparativa)
    
    # Mostramos la tabla (Requisito 3.E)
    st.dataframe(
        df_comp_final,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Registros": st.column_config.NumberColumn(format="%d"),
            "% Coordenadas Válidas": st.column_config.ProgressColumn(format="%.2f%%", min_value=0, max_value=100),
            "% Fechas Válidas": st.column_config.ProgressColumn(format="%.2f%%", min_value=0, max_value=100),
            "% Completitud Promedio": st.column_config.ProgressColumn(format="%.2f%%", min_value=0, max_value=100),
        }
    )
else:
    st.info("Se requiere más de un dataset en `processed_datasets/` para mostrar la comparativa.")
