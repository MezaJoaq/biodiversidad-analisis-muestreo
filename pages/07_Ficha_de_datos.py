import streamlit as st
import pandas as pd
from src.ui_state import get_current_dataset

get_current_dataset("ficha")

st.set_page_config(
    page_title = "Ficha geografica",
    page_icon = "🌎",
    layout = "wide",
)

st.title("🌎 Visualizacion geografica")