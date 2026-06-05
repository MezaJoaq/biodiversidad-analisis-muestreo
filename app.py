import streamlit as st

st.set_page_config(
    page_title = "DARWINITE",
    page_icon = ":herb:",
    layout = "wide"
)



nav = st.navigation([
    st.Page("pages/01_Inicio.py", title="Inicio"),
    st.Page("pages/02_Estado_del_sistema.py", title="Estado del sistema"),
    st.Page("pages/03_Busqueda.py", title="Busqueda"),
    st.Page("pages/04_Visualizacion.py", title="Visualizacion"),
    st.Page("pages/05_Gestion_de_registros.py", title="Gestión de registros"),
    st.Page("pages/06_Exploracion_de_datasets.py", title="Exploración de datasets"),
    st.Page("pages/07_Ficha_de_datos.py", title= "Ficha de datos")
])

#Se utiliza un pequeño codigo css para ocultar Ficha de datos
st.markdown(
    """
        <style>
            a[href$="Ficha_de_datos"]{
                display : none;
            }
        </style>
    """,
    unsafe_allow_html=True
)
nav.run()