import streamlit as st
import pandas as pd
from pathlib import Path
from datetime import datetime
from src.ui_state import get_current_dataset
from src.dataset_config import PROCESSED_DATASETS_DIR

st.set_page_config(
    page_title="Exploración de datasets",
    page_icon="📂",
    layout="wide",
)

get_current_dataset(page_key="exploracion")

st.title("📂 Exploración de datasets")
st.subheader("P6 - Datasets")
st.write("Vista general de todos los datasets disponibles.")
st.divider()

# Ej 5.A: Tabla de datasets disponibles
st.write("### Datasets en processed_datasets")

def obtener_metadatos_datasets():
    datasets_info = []
    if PROCESSED_DATASETS_DIR.exists():
        for item in PROCESSED_DATASETS_DIR.iterdir():
            if item.is_file():
                tamanio_mb = item.stat().st_size / (1024 * 1024)
                fecha_mod = datetime.fromtimestamp(item.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                datasets_info.append({
                    "Nombre del archivo": item.name,
                    "Tamaño (MB)": round(tamanio_mb, 2),
                    "Última modificación": fecha_mod
                })
    return sorted(datasets_info, key=lambda x: x["Nombre del archivo"])

info = obtener_metadatos_datasets()
