import streamlit as st
import pandas as pd
from pathlib import Path
from datetime import datetime
from src.ui_state import get_current_dataset
from src.dataset_config import PROCESSED_DATASETS_DIR, DATASET_PROCESSED_FILES
from src.dataset_config import get_dataset_filepath, get_dataset_config
from src.lectura import load_dataframe, get_null_percentage, count_records
from src.validaciones import validar_coordenadas, validar_fechas

st.set_page_config(
    page_title="Exploración de datasets",
    page_icon="📂",
    layout="wide",
)

get_current_dataset(page_key="exploracion")

st.title("📂Exploración de datasets")
st.subheader("P6 - Datasets")
st.write("Vista general de todos los datasets disponibles.")
st.divider()

# Ej 5.A: Tabla de datasets disponibles
st.write("### Datasets en processed_datasets")

def obtener_metadatos_datasets():
    datasets_info = []
    if PROCESSED_DATASETS_DIR.exists():
        for item in PROCESSED_DATASETS_DIR.iterdir():
            # Ignora archivos ocultos (pasa con .gitkeep)
            if item.is_file() and not item.name.startswith("."):
                tamanio_mb = item.stat().st_size / (1024 * 1024)
                fecha_mod = datetime.fromtimestamp(item.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                datasets_info.append({
                    "Nombre del archivo": item.name,
                    "Tamaño (MB)": round(tamanio_mb, 2),
                    "Última modificación": fecha_mod
                })
    return sorted(datasets_info, key=lambda x: x["Nombre del archivo"])

info = obtener_metadatos_datasets()

if not info:
    st.info("No se encontraron datasets en la carpeta `processed_datasets`.")
else:
    df_metadatos = pd.DataFrame(info)
    st.dataframe(
        df_metadatos,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Nombre del archivo": st.column_config.TextColumn("Nombre del archivo"),
            "Tamaño (MB)": st.column_config.NumberColumn("Tamaño (MB)", format="%.2f MB"),
            "Última modificación": st.column_config.TextColumn("Última modificación"),
        }
    )

# Ej 5.B: Detalle de un dataset seleccionado
st.divider()
st.write("### Detalle de un dataset")

MAP_FILE_TO_KEY = {v: k for k, v in DATASET_PROCESSED_FILES.items()}

if info:
    nombres_archivos = [x["Nombre del archivo"] for x in info]
    archivo_seleccionado = st.selectbox(
        "Seleccioná un archivo para ver su detalle:",
        options=nombres_archivos,
        key="selector_detalle_dataset"
    )
    
    dataset_key = MAP_FILE_TO_KEY.get(archivo_seleccionado)
    if dataset_key:
        try:
            df = load_dataframe(dataset_key)
            
            # Cantidad total de registros en una métrica
            st.metric(label="Cantidad total de registros", value=f"{len(df):,}")
            
            # Porcentaje de nulos por columna
            porcentaje_nulos = (df.isnull().mean() * 100).round(2)
            df_detalle = pd.DataFrame({
                "Columna": df.columns,
                "Porcentaje de nulos": porcentaje_nulos.values
            })
            
            st.write("#### Lista completa de columnas y porcentaje de valores nulos")
            st.dataframe(
                df_detalle,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Columna": st.column_config.TextColumn("Columna"),
                    "Porcentaje de nulos": st.column_config.NumberColumn(
                        "Porcentaje de nulos",
                        format="%.2f %%"
                    ),
                }
            )
        except Exception as e:
            st.error(f"Error al cargar el dataset '{archivo_seleccionado}': {e}")
    else:
        st.warning("El archivo seleccionado no coincide con ningún dataset configurado.")

# Ej 5.C: Comparativa entre datasets

@st.cache_data
def obtener_metricas_comparativas(d_name, path, delim, enc):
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

st.divider()
st.write("### Comparativa de todos los datasets")

datasets_existentes = []
if info:
    for item in info:
        d_name = MAP_FILE_TO_KEY.get(item["Nombre del archivo"])
        if d_name:
            datasets_existentes.append(d_name)

if datasets_existentes:
    data_comparativa = []
    
    with st.spinner("Generando tabla comparativa..."):
        for d_name in datasets_existentes:
            try:
                cfg = get_dataset_config(d_name)
                path = get_dataset_filepath(d_name)
                delim = cfg['delimitador']
                enc = cfg.get('encoding', 'utf-8')
                
                metricas = obtener_metricas_comparativas(d_name, path, delim, enc)
                data_comparativa.append(metricas)
            except Exception as e:
                st.error(f"Error procesando '{d_name}': {e}")

    if data_comparativa:
        df_comp_final = pd.DataFrame(data_comparativa)
        
        st.dataframe(
            df_comp_final,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Dataset": st.column_config.TextColumn("Dataset"),
                "Registros": st.column_config.NumberColumn("Registros", format="%d"),
                "% Coordenadas Válidas": st.column_config.ProgressColumn(
                    "% Coordenadas Válidas",
                    format="%.2f%%",
                    min_value=0,
                    max_value=100
                ),
                "% Fechas Válidas": st.column_config.ProgressColumn(
                    "% Fechas Válidas",
                    format="%.2f%%",
                    min_value=0,
                    max_value=100
                ),
                "% Completitud Promedio": st.column_config.ProgressColumn(
                    "% Completitud Promedio",
                    format="%.2f%%",
                    min_value=0,
                    max_value=100
                ),
            }
        )
else:
    st.info("No hay datasets procesados disponibles para comparar.")

# Ej 5.C: Documentación de los datasets
st.divider()
st.write("### Documentación de los datasets")

def obtener_documentos_disponibles():
    doc_dir = Path(__file__).resolve().parent.parent / "documentation"
    docs = []
    if doc_dir.exists():
        for item in doc_dir.iterdir():
            if item.is_file() and item.suffix == ".md" and not item.name.startswith("."):
                docs.append(item)
    return sorted(docs, key=lambda x: x.name)

docs = obtener_documentos_disponibles()

MAP_DOC_TO_PRETTY = {
    "dataset_iadiza.md": "🦉 Colección Ornitológica (IADIZA)",
    "dataset_inaturalist.md": "📸 Observaciones de iNaturalist",
    "dataset_xeno_canto.md": "🎵 Grabaciones de Xeno-canto"
}

if docs:
    col_sel, col_btn = st.columns([0.7, 0.3])
    
    with col_sel:
        doc_path = st.selectbox(
            "Seleccioná un archivo de documentación para visualizar:",
            options=docs,
            format_func=lambda x: MAP_DOC_TO_PRETTY.get(x.name, x.name),
            key="selector_documentacion"
        )
    
    if doc_path:
        try:
            with open(doc_path, "r", encoding="utf-8") as f:
                contenido_md = f.read()
            
            with col_btn:
                st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                st.download_button(
                    label="Descargar Documentación",
                    data=contenido_md,
                    file_name=doc_path.name,
                    mime="text/markdown",
                    use_container_width=True
                )
            
            with st.container(border=True):
                st.markdown(contenido_md)
        except Exception as e:
            st.error(f"Error al leer el archivo de documentación '{doc_path.name}': {e}")
else:
    st.info("No se encontraron archivos de documentación en formato Markdown en la carpeta `documentation/`.")
