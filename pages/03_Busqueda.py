import streamlit as st
from datetime import date
from src.ui_state import get_current_dataset
from src.lectura import load_dataframe
from src.busquedas import buscar_en_dataframe
from src.dataset_config import get_dataset_config, MAX_FILAS

st.set_page_config(
    page_title="Búsqueda",
    page_icon=":mag:",
    layout="wide",
)

dataset_name = get_current_dataset(page_key="busqueda")

try:
    df_full = load_dataframe(dataset_name, max_filas=st.session_state.get("max_filas", MAX_FILAS))
except Exception:
    st.warning("No hay datos disponibles. Revisa que hayas generado los archivos procesados con `generar_processed.py`.")
    st.stop()

st.title("Búsqueda de registros")
st.divider()

config = get_dataset_config(dataset_name)

# --- Ejercicio 2.A ---
st.subheader("Búsqueda por texto libre")

col_texto, col_valor = st.columns([1, 2])
with col_texto:
    col_seleccionada = st.selectbox("Columna", options=df_full.columns.tolist())
with col_valor:
    texto_buscado = st.text_input("Texto a buscar (substring, sin distinción de mayúsculas)")

# --- Ejercicio 2.B ---
st.subheader("Filtros combinados")

col_sci_candidatas = ['scientificName', 'specificEpithet', 'genus', 'family', 'order', 'class']
col_sci = next((c for c in col_sci_candidatas if c in df_full.columns), None)

col_obs   = config.get("observador")
col_pais  = config.get("pais")
col_prov  = config.get("provincia")

col_fecha_raw = config.get("fecha")
if isinstance(col_fecha_raw, list):
    col_fecha = next((col for col in col_fecha_raw if col in df_full.columns), None)
else:
    col_fecha = col_fecha_raw if col_fecha_raw in df_full.columns else None


def _opciones(col):
    """Devuelve valores únicos no nulos de una columna, o lista vacía si no existe."""
    if not col or col not in df_full.columns:
        return []
    # key=str evita TypeError si la columna mezcla str y números (datos reales)
    return sorted(df_full[col].dropna().unique().tolist(), key=str)


c1, c2 = st.columns(2)
with c1:
    sel_sci  = st.multiselect("Nombre científico", _opciones(col_sci),
                               disabled=not col_sci)
    sel_pais = st.multiselect("País",              _opciones(col_pais),
                               disabled=not col_pais)
    sel_prov = st.multiselect("Provincia",         _opciones(col_prov),
                               disabled=not (col_prov and col_prov in df_full.columns))

with c2:
    obs_deshabilitado = not (col_obs and col_obs in df_full.columns)
    txt_obs = st.text_input("Observador (substring)", disabled=obs_deshabilitado)

    fecha_disponible = bool(col_fecha and col_fecha in df_full.columns)
    if fecha_disponible:
        st.caption("Filtro por rango de fechas")
        fecha_desde = st.date_input("Fecha desde", value=None, key="fecha_desde")
        fecha_hasta = st.date_input("Fecha hasta", value=None, key="fecha_hasta")
        rango_disp = (fecha_desde is not None) or (fecha_hasta is not None)
    else:
        st.info("Este dataset no tiene columna de fecha disponible.")
        rango_disp = False
        fecha_desde = fecha_hasta = None

# --- Aplicar todos los filtros vía buscar_en_dataframe ---
filtros_isin = {}
if sel_sci:                      filtros_isin[col_sci]  = sel_sci
if sel_pais:                     filtros_isin[col_pais] = sel_pais
if sel_prov and col_prov:        filtros_isin[col_prov] = sel_prov

filtros_substring = {}
if txt_obs and col_obs:          filtros_substring[col_obs] = txt_obs

if rango_disp and fecha_desde is not None and fecha_hasta is not None and fecha_desde > fecha_hasta:
    st.warning("La fecha 'desde' es posterior a 'hasta'; se ignora el rango de fechas.")
    rango_disp = False

df = buscar_en_dataframe(
    df_full,
    dataset=dataset_name,
    texto_libre=(col_seleccionada, texto_buscado) if texto_buscado else None,
    isin=filtros_isin or None,
    substring=filtros_substring or None,
    rango_fecha=(col_fecha, fecha_desde, fecha_hasta) if rango_disp else None,
)

# --- Ejercicio 2.C ---
# Columnas a mostrar: ID + nombre científico + ubicación (país/provincia) +
# observador + fecha primaria + nivel taxonómico (taxonRank, family, genus).
# Se excluyen coordenadas (reservadas para el mapa en P4) y taxonomía alta
# (kingdom, phylum, class, order) que no aportan valor en una búsqueda puntual.
_CANDIDATE_DISPLAY = [
    config['id'],
    'scientificName',
    col_pais,
    col_prov,
    col_obs,
    col_fecha,
    'taxonRank',
    'family',
    'genus',
]
display_cols = [c for c in _CANDIDATE_DISPLAY if c and c in df.columns]

st.markdown(f"**{len(df):,} registros encontrados**")

# --- Ejercicio 2.C — Ordenamiento global ---
# Ordena TODO el resultado filtrado ANTES de paginar, para que el orden abarque
# el conjunto completo y no solo las 50 filas visibles de la página actual.
if display_cols:
    ord_col_w, ord_dir_w = st.columns([2, 1])
    with ord_col_w:
        orden_col = st.selectbox("Ordenar por", options=display_cols, key="orden_col")
    with ord_dir_w:
        orden_dir = st.radio("Sentido", ["Asc", "Desc"], horizontal=True, key="orden_dir")
    df = df.sort_values(by=orden_col, ascending=(orden_dir == "Asc"),
                        kind="stable", na_position="last")
else:
    orden_col = orden_dir = None

# --- Ejercicio 2.D ---
nombre_archivo = f"{dataset_name}_busqueda_{date.today().strftime('%Y-%m-%d')}.csv"

btn1, btn2, vacio = st.columns([1, 1, 4], gap="small")
with btn1:
    st.download_button(
        label="Exportar todo (CSV)",
        data=df[display_cols].to_csv(index=False).encode("utf-8"),
        file_name=nombre_archivo,
        mime="text/csv",
        use_container_width=True,
    )
with btn2:
    if st.button("Ver ficha", use_container_width=True):
        st.session_state["df_datos"] = df
        st.session_state["limite_al_buscar"] = st.session_state.get("max_filas")
        st.session_state["nombre_dataset"] = dataset_name
        st.session_state["nombre_pagina"] = "busqueda"
        st.switch_page("pages/07_Ficha_de_datos.py")

if st.session_state.get("cambio_dataset"):
    st.toast("Dataset modificado volviendo a la pagina de busqueda", icon="🔄")
    st.session_state["cambio_dataset"] = False

PAGE_SIZE = 50
page_key  = f"busqueda_pagina_{dataset_name}"
total_key = f"busqueda_total_{dataset_name}"
sig_key   = f"busqueda_sig_{dataset_name}"

if page_key not in st.session_state:
    st.session_state[page_key] = 0

# Firma de los filtros activos: si cambian, volvemos a la primera página
# (no alcanza con mirar el conteo: dos filtros distintos pueden dar el mismo total)
filtros_sig = (
    tuple(sel_sci), tuple(sel_pais), tuple(sel_prov),
    texto_buscado, txt_obs, bool(rango_disp),
    str(fecha_desde), str(fecha_hasta), col_seleccionada,
    orden_col, orden_dir,
)

# Volver a la primera página cuando cambian los resultados o los filtros
if st.session_state.get(total_key) != len(df) or st.session_state.get(sig_key) != filtros_sig:
    st.session_state[page_key] = 0
    st.session_state[total_key] = len(df)
    st.session_state[sig_key] = filtros_sig

pagina        = st.session_state[page_key]
total_paginas = max(1, (len(df) + PAGE_SIZE - 1) // PAGE_SIZE)
inicio        = pagina * PAGE_SIZE
fin           = inicio + PAGE_SIZE

bc1, bc2, bc3 = st.columns([1, 4, 1])
with bc1:
    if st.button("← Anterior", disabled=(pagina == 0)):
        st.session_state[page_key] -= 1
        st.rerun()
with bc2:
    st.caption(f"Página {pagina + 1} de {total_paginas}")
with bc3:
    if st.button("Siguiente →", disabled=(pagina >= total_paginas - 1)):
        st.session_state[page_key] += 1
        st.rerun()

st.dataframe(
    df[display_cols].iloc[inicio:fin].reset_index(drop=True),
    use_container_width=True,
    hide_index=True,
)

st.download_button(
    label="Exportar página actual (CSV)",
    data=df[display_cols].iloc[inicio:fin].to_csv(index=False).encode("utf-8"),
    file_name=nombre_archivo,
    mime="text/csv",
)

id_col = config['id']
# dict.fromkeys deduplica conservando el orden (evita opciones repetidas si hay IDs duplicados)
ids_pagina = list(dict.fromkeys(df[id_col].iloc[inicio:fin].astype(str).tolist()))
id_seleccionado = st.selectbox("Ver detalle de un registro", options=["—"] + ids_pagina)
if id_seleccionado != "—":
    fila = df[df[id_col].astype(str) == id_seleccionado].iloc[0]
    with st.expander(f"Detalle del registro {id_seleccionado}", expanded=True):
        st.dataframe(
            fila.to_frame("Valor").reset_index().rename(columns={"index": "Campo"}),
            use_container_width=True,
            hide_index=True,
        )

# --- Ejercicio 2.E ---
st.divider()
st.subheader("Resumen estadístico del subconjunto filtrado")

if len(df) == 0:
    st.info("No hay registros que coincidan con los filtros aplicados.")
else:
    num_especies     = df[col_sci].nunique()  if col_sci  and col_sci  in df.columns else "—"
    num_paises       = df[col_pais].nunique() if col_pais and col_pais in df.columns else "—"
    num_provincias   = df[col_prov].nunique() if col_prov and col_prov in df.columns else "—"
    num_observadores = df[col_obs].nunique()  if col_obs  and col_obs  in df.columns else "—"

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.metric("Especies únicas", num_especies)
    with m2:
        st.metric("Países representados", num_paises)
    with m3:
        st.metric("Provincias representadas", num_provincias)
    with m4:
        st.metric("Observadores", num_observadores)

    if not col_prov:
        st.caption("Este dataset no registra provincias.")
