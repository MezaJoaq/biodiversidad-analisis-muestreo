import streamlit as st
from src.dataset_config import TRADUCTOR_DATASETS, MAX_FILAS
from src.log_operaciones import current_date
from src.lectura import load_dataframe

ACTIVE_DATASET_SESSION_KEY = "dataset_activo"
SELECTION_TIME_KEY = "fecha_seleccion"
LIMIT_KEY = "max_filas"

def handle_selection_change():
    """
    Función callback para ejecutar al cambiar el selectbox
    """
    st.session_state[SELECTION_TIME_KEY] = current_date()

def handle_limit_change():
    """
    Limpia la caché de datos al cambiar el límite de filas,
    para que load_dataframe se ejecute de nuevo con el nuevo valor.
    """
    st.cache_data.clear()

def get_current_dataset(page_key="default"):
    """
    Renderiza el selector de datasets en el sidebar y persiste la elección
    en el st.session_state, para que se comparta en las distintas páginas
    """
    datasets = sorted(TRADUCTOR_DATASETS.keys())
    if not datasets:
        raise ValueError("No hay datasets en TRADUCTOR_DATASETS.")

    if ACTIVE_DATASET_SESSION_KEY not in st.session_state:
        st.session_state[ACTIVE_DATASET_SESSION_KEY] = datasets[0]
        st.session_state[SELECTION_TIME_KEY] = current_date()

    if LIMIT_KEY not in st.session_state:
        st.session_state[LIMIT_KEY] = MAX_FILAS

    current_dataset = st.session_state[ACTIVE_DATASET_SESSION_KEY]
    if current_dataset not in datasets:
        current_dataset = datasets[0]
        st.session_state[ACTIVE_DATASET_SESSION_KEY] = current_dataset

    with st.sidebar:
        selected_dataset = st.selectbox(
        "Seleccioná un dataset",
        options=datasets,
        index=datasets.index(current_dataset),
        key=f"sidebar_dataset_selector_{page_key}",
        on_change=handle_selection_change
    )

        st.session_state[ACTIVE_DATASET_SESSION_KEY] = selected_dataset

        st.info(f'**DATASET ACTUAL:** {selected_dataset}')

        st.number_input(
            "Máx. filas a cargar (0 = todas)",
            min_value=0,
            value=st.session_state[LIMIT_KEY] if st.session_state[LIMIT_KEY] is not None else 0,
            step=1000,
            key=f"sidebar_limit_{page_key}",
            on_change=handle_limit_change,
            help="Limitá la cantidad de filas cargadas por dataset. Útil para inaturalist (650k+ filas). 0 = sin límite.",
        )
        # Sincronizar el valor del widget con session_state
        valor_widget = st.session_state.get(f"sidebar_limit_{page_key}", 0)
        st.session_state[LIMIT_KEY] = valor_widget if valor_widget > 0 else None

        df = load_dataframe(selected_dataset, max_filas=st.session_state[LIMIT_KEY])
        st.metric('**CANTIDAD DE FILAS:**', len(df))

        st.caption(f'Seleccionado el {st.session_state[SELECTION_TIME_KEY]}')

    return selected_dataset