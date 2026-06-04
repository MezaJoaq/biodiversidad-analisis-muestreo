import streamlit as st
from pathlib import Path
import datetime as dt
from src.ui_state import get_current_dataset

LOG_FILE = Path(__file__).resolve().parents[1] / "logs" / "operations.log"

st.set_page_config(
    page_title="Estado del sistema",
    page_icon=":satellite_antenna:",
    layout="wide",
)

get_current_dataset(page_key="estado")

st.title("🛰️ Estado del sistema")
st.caption(f"Lectura del archivo `{LOG_FILE.relative_to(LOG_FILE.parents[1])}`")
st.divider()


def parsear_linea(linea):
    """
    Convierte una línea del log en un dict con las columnas pedidas.
    Formato esperado:
        fecha | dataset | operacion | N registros [| ERROR]
    Retorna None si la línea no respeta el formato o la cantidad no es un entero.
    """
    partes = [p.strip() for p in linea.strip().split("|")]
    if len(partes) < 4:
        return None

    cantidad_txt = partes[3].replace("registros", "").strip()
    try:
        cantidad = int(cantidad_txt)
    except ValueError:
        return None

    estado = "ERROR" if len(partes) >= 5 and partes[4].upper() == "ERROR" else "OK"

    return {
        "fecha": partes[0],
        "dataset": partes[1],
        "operacion": partes[2],
        "registros": cantidad,
        "estado": estado,
    }


def leer_log(path):
    """Lee operations.log y devuelve una lista de dicts (uno por línea válida)."""
    if not path.exists() or path.stat().st_size == 0:
        return []
    filas = []
    try:
        with open(path, encoding="utf-8") as f:
            for linea in f:
                registro = parsear_linea(linea)
                if registro is not None:
                    filas.append(registro)
    except OSError as e:
        st.error(f"No se pudo leer el archivo de log: {e}")
        return []
    return filas


col_recargar, _ = st.columns([1, 5])
with col_recargar:
    if st.button("🔄 Recargar log"):
        st.rerun()

filas = leer_log(LOG_FILE)

if not filas:
    st.info("Todavía no hay operaciones registradas en `logs/operations.log`.")
    st.stop()

total_ops = len(filas)
total_errores = sum(1 for f in filas if f["estado"] == "ERROR")
total_afectados = sum(f["registros"] for f in filas)
ultima_fecha = filas[-1]["fecha"]

m1, m2, m3, m4 = st.columns(4)
m1.metric("Operaciones", total_ops)
m2.metric("Con ERROR", total_errores)
m3.metric("Registros afectados (suma)", total_afectados)
m4.metric("Última operación", ultima_fecha)

st.divider()

# Inyección de CSS para diseño premium y micro-animaciones en las métricas
st.markdown(
    """
    <style>
    div[data-testid="stMetric"] {
        background-color: rgba(28, 131, 225, 0.05);
        border: 1px solid rgba(28, 131, 225, 0.15);
        padding: 15px;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05);
        transition: all 0.3s ease;
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 12px rgba(0,0,0,0.1);
        border-color: rgba(28, 131, 225, 0.4);
        background-color: rgba(28, 131, 225, 0.08);
    }
    </style>
    """,
    unsafe_allow_html=True
)

datasets = sorted({f["dataset"] for f in filas})

# Parsear fechas de los logs para obtener límites de rango
fechas_dates = []
for f in filas:
    try:
        d_obj = dt.datetime.strptime(f["fecha"], "%Y-%m-%d %H:%M:%S").date()
        fechas_dates.append(d_obj)
    except ValueError:
        pass

if fechas_dates:
    min_date = min(fechas_dates)
    max_date = max(fechas_dates)
else:
    min_date = dt.date.today()
    max_date = dt.date.today()

f1, f2, f3 = st.columns(3)
with f1:
    sel_datasets = st.multiselect("Filtrar por dataset", datasets, default=datasets)
with f2:
    sel_op_types = st.multiselect(
        "Filtrar por tipo de operación",
        options=["INSERT", "UPDATE", "DELETE", "ERROR"],
        default=["INSERT", "UPDATE", "DELETE", "ERROR"]
    )
with f3:
    sel_dates = st.date_input(
        "Filtrar por rango de fechas",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )

# Resolver rango de fechas a filtrar
start_date = end_date = None
if isinstance(sel_dates, (tuple, list)):
    if len(sel_dates) == 2:
        start_date, end_date = sel_dates
    elif len(sel_dates) == 1:
        start_date = end_date = sel_dates[0]
elif isinstance(sel_dates, dt.date):
    start_date = end_date = sel_dates

def row_matches_date(f, start, end):
    if start is None or end is None:
        return True
    try:
        row_date = dt.datetime.strptime(f["fecha"], "%Y-%m-%d %H:%M:%S").date()
        return start <= row_date <= end
    except ValueError:
        return False

# Aplicar filtros
filas_filtradas = []
for f in filas:
    if f["dataset"] not in sel_datasets:
        continue
    
    matches_op = False
    if f["operacion"].upper() in sel_op_types:
        matches_op = True
    if "ERROR" in sel_op_types and f["estado"] == "ERROR":
        matches_op = True
    
    if not matches_op:
        continue
        
    if not row_matches_date(f, start_date, end_date):
        continue
        
    filas_filtradas.append(f)

# Calcular métricas sobre datos filtrados
total_insert = sum(1 for f in filas_filtradas if f["operacion"].upper() == "INSERT")
total_update = sum(1 for f in filas_filtradas if f["operacion"].upper() == "UPDATE")
total_delete = sum(1 for f in filas_filtradas if f["operacion"].upper() == "DELETE")
total_error = sum(1 for f in filas_filtradas if f["estado"].upper() == "ERROR")

st.write("### 📊 Métricas resumidas (filtradas)")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Inserciones (INSERT)", total_insert)
m2.metric("Actualizaciones (UPDATE)", total_update)
m3.metric("Eliminaciones (DELETE)", total_delete)
m4.metric("Errores (ERROR)", total_error)

st.divider()

st.subheader(f"Operaciones registradas ({len(filas_filtradas)} de {total_ops})")

if not filas_filtradas:
    st.warning("Ninguna operación coincide con los filtros aplicados.")
else:
    st.dataframe(
        list(reversed(filas_filtradas)),
        width="stretch",
        hide_index=True,
        column_config={
            "fecha": st.column_config.TextColumn("Fecha"),
            "dataset": st.column_config.TextColumn("Dataset"),
            "operacion": st.column_config.TextColumn("Operación"),
            "registros": st.column_config.NumberColumn("Registros", format="%d"),
            "estado": st.column_config.TextColumn("Estado"),
        },
    )
