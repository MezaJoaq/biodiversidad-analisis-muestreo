import streamlit as st
import csv
import os
import random
import pandas as pd
from src.ui_state import get_current_dataset
from src.busquedas import buscar_registros, actualizar_registros
from src.eliminaciones import (
    eliminar_por_identificador,
    eliminar_por_lista,
    eliminar_por_condicion,
    cumple_condicion,
)
from src.dataset_config import get_dataset_config, get_dataset_filepath, TRADUCTOR_DATASETS
from src.insercion import create_record_structure, format_record_for_insertion
from src.log_operaciones import log
from src.validaciones import (
    validar_coordenadas,
    constatar_coordenadas,
    evaluar_cotas_america,
    validar_fechas,
    verificar_countryCode,
    verificar_incertidumbre,
    errores_taxonomicos
)

st.set_page_config(
    page_title="Gestión de registros",
    page_icon="📝",
    layout="wide"
)

dataset_name = get_current_dataset(page_key="gestion")
config = get_dataset_config(dataset_name)
out_filepath = get_dataset_filepath(dataset_name)

st.title("📝 Gestión de registros")
st.markdown("##### Inserción directa de nuevos registros biológicos en el dataset activo.")
st.divider()

st.caption(f"Operaciones sobre el archivo procesado actual: `{out_filepath.name}`")

# Acá hubo una gran mano de la IA
FIELD_INFO = {
    # Ubicación
    'decimalLatitude': {'label': 'Latitud decimal', 'help': 'Rango para América del Sur: [-56.5, 13]'},
    'latitudeDecimal': {'label': 'Latitud decimal', 'help': 'Rango para América del Sur: [-56.5, 13]'},
    'decimalLongitude': {'label': 'Longitud decimal', 'help': 'Rango para América del Sur: [-92, -34.5]'},
    'longitudeDecimal': {'label': 'Longitud decimal', 'help': 'Rango para América del Sur: [-92, -34.5]'},
    'countryCode': {'label': 'Código de País (alpha_2)', 'help': 'Código de país de 2 letras (ej: AR, BR)'},
    'country': {'label': 'País', 'help': 'Nombre del país (ej: Argentina)'},
    'stateProvince': {'label': 'Provincia o Estado', 'help': 'Provincia o estado de la observación'},
    'coordinateUncertaintyInMeters': {'label': 'Incertidumbre de coordenada (metros)', 'help': 'Rango permitido: 0 a 100 metros'},
    # Temporal
    'eventDate': {'label': 'Fecha del Evento', 'help': 'Formato ISO 8601 (ej. YYYY-MM-DD o YYYY-MM-DDTHH:MM:SSZ)'},
    'dateIdentified': {'label': 'Fecha de Identificación', 'help': 'Formato ISO 8601 (ej. YYYY-MM-DD)'},
    'modified': {'label': 'Fecha de Modificación', 'help': 'Formato ISO 8601 (ej. YYYY-MM-DD)'},
    'georeferencedDate': {'label': 'Fecha de Georreferenciación', 'help': 'Formato ISO 8601 (ej. YYYY-MM-DD)'},
    # Taxonomía
    'scientificName': {'label': 'Nombre Científico', 'help': 'Nombre científico completo de la especie'},
    'taxonRank': {'label': 'Rango Taxonómico', 'help': 'Nivel taxonómico (ej: species, genus, family)'},
    'kingdom': {'label': 'Reino (Kingdom)', 'help': 'Reino (ej: Animalia, Plantae)'},
    'phylum': {'label': 'Filo (Phylum)', 'help': 'Filo taxonómico'},
    'class': {'label': 'Clase (Class)', 'help': 'Clase taxonómica'},
    'order': {'label': 'Orden (Order)', 'help': 'Orden taxonómico'},
    'family': {'label': 'Familia (Family)', 'help': 'Familia taxonómica'},
    'genus': {'label': 'Género (Genus)', 'help': 'Género taxonómico'},
    'specificEpithet': {'label': 'Epíteto Específico', 'help': 'Segundo término del nombre científico binominal'},
    'infraspecificEpithet': {'label': 'Epíteto Infraespecífico', 'help': 'Designación infraespecífica'},
    'taxonID': {'label': 'ID de Taxón', 'help': 'Identificador único para el taxón'},
    'higherClassification': {'label': 'Clasificación Superior', 'help': 'Jerarquía taxonómica completa superior'},
    'nomenclaturalCode': {'label': 'Código Nomenclatural', 'help': 'Código de nomenclatura aplicable'},
    'vernacularName': {'label': 'Nombre Vernáculo / Común', 'help': 'Nombre común de la especie'},
    'identificationRemarks': {'label': 'Notas de Identificación', 'help': 'Comentarios sobre la identificación'},
    # Otros
    'recordedBy': {'label': 'Observador (recordedBy)', 'help': 'Nombre del observador o colector'}
}

def get_field_category(field_key, config_dict):
    """Clasifica un campo en una de las pestañas del formulario."""
    loc_keys = {config_dict['latitud'], config_dict['longitud'], config_dict['pais']}
    if config_dict.get('provincia'):
        loc_keys.add(config_dict['provincia'])
    if config_dict.get('coordenada_rango'):
        loc_keys.add(config_dict['coordenada_rango'])
        
    if field_key in loc_keys:
        return 'Ubicación'
        
    date_keys = config_dict['fecha']
    if isinstance(date_keys, list):
        if field_key in date_keys:
            return 'Temporal'
    elif field_key == date_keys:
        return 'Temporal'
        
    tax_keys = config_dict['taxonomica']
    if isinstance(tax_keys, list):
        if field_key in tax_keys:
            return 'Taxonomía'
    elif field_key == tax_keys:
        return 'Taxonomía'
        
    return 'Otros'

def validate_record_detailed(record, dataset):
    """
    Valida el registro utilizando las funciones de validaciones.py.
    Retorna un diccionario de {campo: mensaje_error} con los errores específicos detectados.
    """
    errors = {}
    temp_file = f"temp_val_p5_{random.randint(1000, 9999)}.csv"
    delim = TRADUCTOR_DATASETS[dataset]['delimitador']
    
    try:
        record_to_validate = record.copy()
        for k, v in TRADUCTOR_DATASETS[dataset].items():
            if k == 'delimitador':
                continue
            if isinstance(v, list):
                for campo in v:
                    if campo and campo not in record_to_validate:
                        record_to_validate[campo] = "N/A"
            else:
                if v and v not in record_to_validate:
                    record_to_validate[v] = "N/A"
                    
        with open(temp_file, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=record_to_validate.keys(), delimiter=delim)
            writer.writeheader()
            writer.writerow(record_to_validate)
            
        dataset_config = TRADUCTOR_DATASETS[dataset]
        lat_field = dataset_config['latitud']
        lon_field = dataset_config['longitud']
        
        # Validar formato de coordenadas individuales
        res_coord_lat = validar_coordenadas(dataset, temp_file, lat=True)
        if res_coord_lat.get('existe_error', False):
            errors[lat_field] = "Latitud inválida. Debe ser un número decimal entre -90 y 90."
            
        res_coord_lon = validar_coordenadas(dataset, temp_file, lon=True)
        if res_coord_lon.get('existe_error', False):
            errors[lon_field] = "Longitud inválida. Debe ser un número decimal entre -180 y 180."
            
        # Inconsistencia de coordenadas (una vacía y la otra completa)
        if lat_field not in errors and lon_field not in errors:
            res_inc = constatar_coordenadas(dataset, temp_file)
            if res_inc.get('existe_error', False):
                msg = "Inconsistencia: ambas coordenadas deben estar vacías o ambas completas."
                errors[lat_field] = msg
                errors[lon_field] = msg

        # Cotas de América del Sur
        if lat_field not in errors and lon_field not in errors:
            res_cotas_lat = evaluar_cotas_america(dataset, temp_file, lat=True)
            if res_cotas_lat.get('existe_error', False):
                errors[lat_field] = "Fuera de rango continental: la latitud debe estar entre -56.5 y 13."
            res_cotas_lon = evaluar_cotas_america(dataset, temp_file, lon=True)
            if res_cotas_lon.get('existe_error', False):
                errors[lon_field] = "Fuera de rango continental: la longitud debe estar entre -92 y -34.5."

        # Validar fechas
        res_fechas = validar_fechas(dataset, temp_file)
        if res_fechas.get('existe_error', False):
            for col_fecha in dataset_config['fecha']:
                val = record.get(col_fecha, '')
                if val:
                    try:
                        from datetime import datetime
                        fecha = datetime.fromisoformat(val.replace('Z', '+00:00'))
                        if fecha.year > 2026:
                            errors[col_fecha] = f"El año ({fecha.year}) no puede ser posterior a 2026."
                    except (ValueError, TypeError):
                        errors[col_fecha] = "Formato inválido. Debe ser ISO 8601 (ej. YYYY-MM-DD o YYYY-MM-DDTHH:MM:SSZ)."

        # Validar countryCode
        res_cc = verificar_countryCode(dataset, temp_file)
        if res_cc.get('existe_error', False):
            pais_field = dataset_config['pais']
            errors[pais_field] = f"Código o nombre de país inválido ('{record.get(pais_field, '')}'). Debe corresponder a un país registrado en pycountry."

        # Validar incertidumbre
        if dataset_config['coordenada_rango'] != '':
            res_incert = verificar_incertidumbre(dataset, temp_file)
            if res_incert.get('existe_error', False):
                unc_field = dataset_config['coordenada_rango']
                errors[unc_field] = "La incertidumbre debe ser un número flotante entre 0 y 100."

        # Validar datos taxonómicos obligatorios
        cant_errores = errores_taxonomicos(dataset, temp_file)
        if (isinstance(cant_errores, dict) and cant_errores.get('existe_error', False)) or (isinstance(cant_errores, int) and cant_errores > 0):
            for campo in dataset_config['taxonomica']:
                if record.get(campo, '') == '':
                    errors[campo] = "El campo taxonómico es obligatorio."
                    
    finally:
        if os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except Exception:
                pass
                
    return errors

essential_columns = []
for key, val in config.items():
    if key in ['delimitador', 'id', 'id_url', 'multimedia', 'tipo_pais']:
        continue
    if isinstance(val, list):
        essential_columns.extend(val)
    elif val:
        essential_columns.append(val)

if "validation_errors" not in st.session_state:
    st.session_state["validation_errors"] = {}

if "form_version" not in st.session_state:
    st.session_state["form_version"] = 0

if "registro_encontrado" not in st.session_state:
    st.session_state["registro_encontrado"] = None

if "busqueda_estado" not in st.session_state:
    st.session_state["busqueda_estado"] = None  # None | "found" | "not_found" | "empty"

if "busqueda_id_ultimo" not in st.session_state:
    st.session_state["busqueda_id_ultimo"] = ""

if "edit_form_version" not in st.session_state:
    st.session_state["edit_form_version"] = 0
version = st.session_state["form_version"]

# Acá usamos la función anterior, para clasificar los campos en categorías
cat_fields = {'Ubicación': [], 'Temporal': [], 'Taxonomía': [], 'Otros': []}
for col in essential_columns:
    cat = get_field_category(col, config)
    cat_fields[cat].append(col)

with st.form(key="insert_record_form"):
    tab_names = ["📍 Ubicación", "📅 Temporal", "🧬 Taxonomía", "📝 Otros"]
    tabs = st.tabs(tab_names)

    form_inputs = {}
    for tab, tab_name in zip(tabs, tab_names):
        cat_key = tab_name.split(" ")[1]
        with tab:
            cols_in_cat = cat_fields[cat_key]
            if not cols_in_cat:
                st.info("No hay campos configurados para esta sección en este dataset.")
            else:
                # Esta línea parte la lista de campos en grupos de 2, para que se muestren en dos columnas
                # Acá me dio una mano Antigravity, me costó la lógica
                col_chunks = [cols_in_cat[i:i + 2] for i in range(0, len(cols_in_cat), 2)]
                for row_cols in col_chunks:
                    grid_cols = st.columns(2)
                    for index, field in enumerate(row_cols):
                        with grid_cols[index]:
                            info = FIELD_INFO.get(field, {'label': field.capitalize(), 'help': ''})
                            label = info['label']
                            help_text = info['help']
                            
                            val = st.text_input(
                                label=label,
                                value=st.session_state.get(f"input_{field}_{version}", ""),
                                key=f"input_{field}_{version}",
                                help=help_text
                            )
                            form_inputs[field] = val
                            
                            # Muestra el error específico, si existe
                            err = st.session_state["validation_errors"].get(field)
                            if err:
                                st.error(err)

    # esto es un salto de línea en HTML
    st.markdown("<br>", unsafe_allow_html=True)
    col_btn_ins, col_btn_clear, _ = st.columns([1, 1, 4])

    with col_btn_ins:
        btn_ins = st.form_submit_button("Insertar registro", type="primary", use_container_width=True)
    with col_btn_clear:
        btn_clear = st.form_submit_button("Limpiar formulario", use_container_width=True)

if btn_ins:
    # 1. Crea estructura vacía del registro a partir del archivo base
    try:
        record = create_record_structure(out_filepath, id_column=config['id'], delimiter=config['delimitador'])
    except Exception:
        # Fallback en caso de que falle la lectura inicial del archivo
        record = {col: '' for col in config['taxonomica'] + config['fecha']}
        
    # 2. Rellena con los valores ingresados por el usuario
    for col in essential_columns:
        if col in record:
            record[col] = form_inputs[col].strip()
            
    # 3. Valida el registro
    errors = validate_record_detailed(record, dataset_name)
    
    if errors:
        st.session_state["validation_errors"] = errors
        st.error("Error de validación: Por favor revisá los campos indicados en las pestañas superiores.")
    else:
        st.session_state["validation_errors"] = {}
        
        try:
            # 4. Formatea el registro e inyecta el ID autoincremental
            formatted_record = format_record_for_insertion(record, dataset_name, filepath=out_filepath)
            
            # Obtiene las columnas reales en el orden correcto del CSV procesado
            with open(out_filepath, 'r', encoding='utf-8') as fin:
                reader = csv.DictReader(fin, delimiter=config['delimitador'])
                fieldnames = reader.fieldnames
            
            # Inyecta claves que no estén para evitar KeyErrors
            for field in fieldnames:
                if field not in formatted_record:
                    formatted_record[field] = ""
                    
            # 5. Escribe / Anexa el registro al archivo procesado
            with open(out_filepath, 'a', encoding='utf-8', newline='') as fout:
                writer = csv.DictWriter(fout, fieldnames=fieldnames, delimiter=config['delimitador'])
                writer.writerow(formatted_record)
                
            # 6. Registra en el log de operaciones
            log(dataset_name, "INSERT", 1)
            
            # 7. Limpia la caché de Streamlit para actualizar las métricas del dataset
            st.cache_data.clear()
            
            # 8. Limpia los campos del formulario incrementando la versión de claves
            st.session_state["form_version"] += 1
                
            st.success(f"Registro insertado con éxito. ID asignado: {formatted_record.get(config['id'])}")
            
            # Espera y rerunnea para actualizar el sidebar
            st.rerun()
            
        except Exception as e:
            log(dataset_name, "INSERT", 0, status="ERROR")
            st.error(f"Error al guardar el registro en el dataset: {e}")

if btn_clear:
    st.session_state["form_version"] += 1
    st.session_state["validation_errors"] = {}
    st.rerun()


st.divider()
st.subheader("Buscar registro por identificador")

id_col_busqueda = config['id']
id_buscado = st.text_input(
    f"Identificador a buscar ({id_col_busqueda})",
    key="busqueda_id_input",
)

if st.button("Buscar registro", key="btn_buscar_id"):
    if not id_buscado.strip():
        st.session_state["registro_encontrado"] = None
        st.session_state["busqueda_estado"] = "empty"
    else:
        resultados = buscar_registros(
            out_filepath,
            filtros={"id": id_buscado.strip()},
            dataset=dataset_name,
        )
        if resultados:
            st.session_state["registro_encontrado"] = resultados[0]
            st.session_state["busqueda_estado"] = "found"
            st.session_state["busqueda_multiples"] = len(resultados)
            st.session_state["edit_form_version"] += 1
        else:
            st.session_state["registro_encontrado"] = None
            st.session_state["busqueda_estado"] = "not_found"
            st.session_state["busqueda_id_ultimo"] = id_buscado.strip()

if st.session_state["busqueda_estado"] == "empty":
    st.warning("Ingresá un identificador para buscar.")
elif st.session_state["busqueda_estado"] == "not_found":
    st.warning(
        f"No se encontró ningún registro con "
        f"{id_col_busqueda} = '{st.session_state['busqueda_id_ultimo']}'."
    )

if st.session_state.get("registro_encontrado"):
    registro = st.session_state["registro_encontrado"]
    st.success(f"Registro encontrado: {id_col_busqueda} = {registro.get(id_col_busqueda)}")
    if st.session_state.get("busqueda_multiples", 1) > 1:
        st.warning(
            f"Se encontraron {st.session_state['busqueda_multiples']} registros con ese "
            f"identificador; se edita el primero, pero al guardar se actualizan todos."
        )
    df_ficha = pd.DataFrame(
        list(registro.items()),
        columns=["Campo", "Valor"],
    )
    st.dataframe(df_ficha, use_container_width=True, hide_index=True)

    st.markdown("#### Editar registro")
    edit_ver = st.session_state["edit_form_version"]
    with st.form(key=f"edit_record_form_{edit_ver}"):
        st.text_input(
            f"{id_col_busqueda} (no editable)",
            value=str(registro.get(id_col_busqueda, "")),
            disabled=True,
            key=f"edit_id_display_{edit_ver}",
        )
        edit_inputs = {}
        tab_names_edit = ["📍 Ubicación", "📅 Temporal", "🧬 Taxonomía", "📝 Otros"]
        tabs_edit = st.tabs(tab_names_edit)
        for tab, tab_name in zip(tabs_edit, tab_names_edit):
            cat_key = tab_name.split(" ")[1]
            with tab:
                cols_in_cat = cat_fields[cat_key]
                if not cols_in_cat:
                    st.info("No hay campos configurados para esta sección.")
                else:
                    col_chunks = [cols_in_cat[i:i+2] for i in range(0, len(cols_in_cat), 2)]
                    for row_cols in col_chunks:
                        grid_cols = st.columns(2)
                        for idx, field in enumerate(row_cols):
                            with grid_cols[idx]:
                                info = FIELD_INFO.get(field, {'label': field.capitalize(), 'help': ''})
                                edit_inputs[field] = st.text_input(
                                    label=info['label'],
                                    value=str(registro.get(field, "")),
                                    key=f"edit_{field}_{edit_ver}",
                                    help=info['help'],
                                )
        st.markdown("<br>", unsafe_allow_html=True)
        _, col_btn, _ = st.columns([3, 2, 3])
        with col_btn:
            btn_guardar = st.form_submit_button(
                "Guardar cambios", type="primary", use_container_width=True
            )

    if btn_guardar:
        # --- EJERCICIO 4.C ---
        # 1. Identificar campos realmente modificados para el resumen
        cambios = {}
        for field, new_val in edit_inputs.items():
            old_val = str(registro.get(field, ""))
            if new_val != old_val:
                cambios[field] = new_val

        if not cambios:
            st.info("No se detectaron cambios para guardar.")
        else:
            try:
                # 2. Invocar la función de actualización de la primera etapa (Ejercicio 4.D / 5.D)
                # Esta función ya valida internamente los datos.
                afectados = actualizar_registros(
                    ruta_archivo=out_filepath,
                    ruta_salida=out_filepath,
                    identificador=registro.get(id_col_busqueda),
                    columnaID=id_col_busqueda,
                    valores_nuevos=cambios,
                    dataset=dataset_name
                )

                if afectados > 0:
                    st.success(f"¡Registro actualizado con éxito! ({afectados} fila/s afectada/s)")
                    
                    # 3. Mostrar resumen de los campos modificados (Requisito 4.C)
                    st.markdown("##### Resumen de modificaciones:")
                    resumen_list = []
                    for field, new_val in cambios.items():
                        info = FIELD_INFO.get(field, {'label': field})
                        resumen_list.append({
                            "Campo": info['label'],
                            "Valor Anterior": registro.get(field, ""),
                            "Valor Nuevo": new_val
                        })
                    st.table(pd.DataFrame(resumen_list))

                    # 4. Actualizar el registro en sesión para que la UI se refresque
                    for field, new_val in cambios.items():
                        registro[field] = new_val
                    st.session_state["registro_encontrado"] = registro
                    
                    # Limpiar caché de Streamlit para que las métricas (Página 2) se actualicen
                    st.cache_data.clear()
                else:
                    # Si no hay afectados, la validación interna de actualizar_registros falló
                    st.error("No se pudo aplicar el cambio. Verifique que los valores ingresados sean válidos (fechas ISO 8601, coordenadas en rango, etc.).")
            
            except Exception as e:
                st.error(f"Error técnico al intentar actualizar: {e}")
        # ---------------------

# === EJERCICIO 4.D — Eliminación de registros ===
st.divider()
st.subheader("Eliminar registros")

PREVIEW_CAP = 200  # tope de filas que se muestran/guardan en la vista previa


@st.cache_data
def cargar_df_textual(nombre):
    """Carga el dataset como texto puro (igual que csv.DictReader): cada celda es el
    string exacto del CSV y las vacías quedan "". Garantiza que la vista previa coincida
    con lo que realmente borran las funciones de eliminación, que leen el CSV crudo
    (evita el desfasaje '10' vs '10.0' que introduce pandas al castear a float)."""
    cfg = get_dataset_config(nombre)
    ruta = get_dataset_filepath(nombre)
    return pd.read_csv(ruta, sep=cfg['delimitador'], dtype=str, keep_default_na=False)


if "elim_preview" not in st.session_state:
    st.session_state["elim_preview"] = {"modo": None, "registros": [], "params": {}}

_prev_cols = [c for c in [config['id'], 'scientificName', config.get('pais'), config.get('observador')] if c]

tab_elim_id, tab_elim_lista, tab_elim_cond = st.tabs([
    "🗑️ Por identificador",
    "📋 Por valor de columna",
    "🔢 Por condición",
])

with tab_elim_id:
    st.markdown(f"Eliminá el registro cuyo **{config['id']}** coincide exactamente con el valor ingresado.")
    elim_id_val = st.text_input(f"Identificador ({config['id']})", key="elim_id_val")

    if st.button("Vista previa", key="btn_elim_id_prev"):
        if not elim_id_val.strip():
            st.session_state["elim_preview"] = {"modo": "id_vacio", "registros": [], "params": {}}
        else:
            df_tmp = cargar_df_textual(dataset_name)
            mascara = df_tmp[config['id']] == elim_id_val.strip()
            total_match = int(mascara.sum())
            filas = df_tmp[mascara].head(PREVIEW_CAP).to_dict(orient="records")
            st.session_state["elim_preview"] = {
                "modo": "id",
                "registros": filas,
                "params": {"identificador": elim_id_val.strip(), "total": total_match},
            }

    prev = st.session_state["elim_preview"]
    if prev["modo"] == "id_vacio":
        st.warning("Ingresá un identificador para continuar.")
    elif prev["modo"] == "id":
        if not prev["registros"]:
            st.info(f"No se encontró ningún registro con {config['id']} = '{prev['params']['identificador']}'.")
        else:
            total = prev["params"]["total"]
            st.warning(f"Se eliminarán **{total}** registro/s. Revisalos antes de confirmar:")
            df_show = pd.DataFrame(prev["registros"])
            cols_show = [c for c in _prev_cols if c in df_show.columns]
            st.dataframe(df_show[cols_show], use_container_width=True, hide_index=True)
            if total > PREVIEW_CAP:
                st.caption(f"(se muestran los primeros {PREVIEW_CAP})")
            st.caption("La vista previa corresponde a la última vez que tocaste 'Vista previa'.")
            if st.button("⚠️ Confirmar eliminación", key="btn_elim_id_confirm", type="primary"):
                try:
                    borrados = eliminar_por_identificador(
                        ruta_entrada=str(out_filepath),
                        ruta_salida=str(out_filepath),
                        columnaID="id",
                        identificador=prev["params"]["identificador"],
                        dataset=dataset_name,
                    )
                    if borrados:
                        st.success(f"Se eliminaron {borrados} registro/s correctamente.")
                        st.cache_data.clear()
                        st.session_state["elim_preview"] = {"modo": None, "registros": [], "params": {}}
                        st.rerun()
                    else:
                        st.warning("No se eliminó ningún registro (puede que ya no exista).")
                except Exception as e:
                    st.error(f"Error al eliminar: {e}")

with tab_elim_lista:
    st.markdown("Eliminá todos los registros cuyo valor en una columna coincida con uno o varios valores ingresados.")
    col_lista_sel = st.selectbox(
        "Columna",
        options=[c for c in cargar_df_textual(dataset_name).columns if c],
        key="elim_lista_col",
    )
    elim_lista_vals = st.text_area(
        "Valores a eliminar (uno por línea)",
        key="elim_lista_vals",
        help="Ingresá un valor por línea. Se eliminarán todos los registros que coincidan con cualquiera de ellos.",
    )

    if st.button("Vista previa", key="btn_elim_lista_prev"):
        valores = [v.strip() for v in elim_lista_vals.splitlines() if v.strip()]
        if not col_lista_sel or not valores:
            st.session_state["elim_preview"] = {"modo": "lista_vacio", "registros": [], "params": {}}
        else:
            df_tmp = cargar_df_textual(dataset_name)
            mascara = df_tmp[col_lista_sel].isin(set(valores))
            total_match = int(mascara.sum())
            filas = df_tmp[mascara].head(PREVIEW_CAP).to_dict(orient="records")
            st.session_state["elim_preview"] = {
                "modo": "lista",
                "registros": filas,
                "params": {"columna": col_lista_sel, "valores": valores, "total": total_match},
            }

    prev = st.session_state["elim_preview"]
    if prev["modo"] == "lista_vacio":
        st.warning("Seleccioná una columna e ingresá al menos un valor.")
    elif prev["modo"] == "lista":
        if not prev["registros"]:
            st.info(f"No se encontró ningún registro con los valores indicados en '{prev['params']['columna']}'.")
        else:
            total = prev["params"]["total"]
            st.warning(f"Se eliminarán **{total}** registro/s. Revisalos antes de confirmar:")
            df_show = pd.DataFrame(prev["registros"])
            cols_show = [c for c in _prev_cols if c in df_show.columns]
            st.dataframe(df_show[cols_show], use_container_width=True, hide_index=True)
            if total > PREVIEW_CAP:
                st.caption(f"(se muestran los primeros {PREVIEW_CAP})")
            st.caption("La vista previa corresponde a la última vez que tocaste 'Vista previa'.")
            if st.button("⚠️ Confirmar eliminación", key="btn_elim_lista_confirm", type="primary"):
                try:
                    borrados = eliminar_por_lista(
                        ruta_entrada=str(out_filepath),
                        ruta_salida=str(out_filepath),
                        columnaID=prev["params"]["columna"],
                        identificador=prev["params"]["valores"],
                        dataset=dataset_name,
                    )
                    if borrados:
                        st.success(f"Se eliminaron {borrados} registro/s correctamente.")
                        st.cache_data.clear()
                        st.session_state["elim_preview"] = {"modo": None, "registros": [], "params": {}}
                        st.rerun()
                    else:
                        st.warning("No se eliminó ningún registro (puede que ya no exista).")
                except Exception as e:
                    st.error(f"Error al eliminar: {e}")

with tab_elim_cond:
    st.markdown("Eliminá todos los registros que cumplan una condición sobre una columna y un valor.")
    _cols_dataset = cargar_df_textual(dataset_name).columns.tolist()
    col_cond_sel = st.selectbox("Columna", options=_cols_dataset, key="elim_cond_col")
    operador_sel = st.selectbox(
        "Operador",
        options=["==", "!=", ">", ">=", "<", "<="],
        key="elim_cond_op",
    )
    elim_cond_val = st.text_input("Valor", key="elim_cond_val")

    if st.button("Vista previa", key="btn_elim_cond_prev"):
        if not col_cond_sel or not elim_cond_val.strip():
            st.session_state["elim_preview"] = {"modo": "cond_vacio", "registros": [], "params": {}}
        else:
            df_tmp = cargar_df_textual(dataset_name)
            mascara = df_tmp[col_cond_sel].apply(
                lambda v: cumple_condicion(v, operador_sel, elim_cond_val.strip())
            )
            total_match = int(mascara.sum())
            filas = df_tmp[mascara].head(PREVIEW_CAP).to_dict(orient="records")
            st.session_state["elim_preview"] = {
                "modo": "cond",
                "registros": filas,
                "params": {
                    "columna": col_cond_sel,
                    "operador": operador_sel,
                    "valor": elim_cond_val.strip(),
                    "total": total_match,
                },
            }

    prev = st.session_state["elim_preview"]
    if prev["modo"] == "cond_vacio":
        st.warning("Seleccioná una columna e ingresá un valor para continuar.")
    elif prev["modo"] == "cond":
        p = prev["params"]
        if not prev["registros"]:
            st.info(f"Ningún registro cumple la condición `{p['columna']} {p['operador']} '{p['valor']}'`.")
        else:
            total = p["total"]
            st.warning(
                f"Se eliminarán **{total}** registro/s donde "
                f"`{p['columna']} {p['operador']} '{p['valor']}'`. Revisalos antes de confirmar:"
            )
            df_show = pd.DataFrame(prev["registros"])
            cols_show = [c for c in _prev_cols if c in df_show.columns]
            st.dataframe(df_show[cols_show], use_container_width=True, hide_index=True)
            if total > PREVIEW_CAP:
                st.caption(f"(se muestran los primeros {PREVIEW_CAP})")
            st.caption("La vista previa corresponde a la última vez que tocaste 'Vista previa'.")
            if st.button("⚠️ Confirmar eliminación", key="btn_elim_cond_confirm", type="primary"):
                try:
                    borrados = eliminar_por_condicion(
                        ruta_entrada=str(out_filepath),
                        ruta_salida=str(out_filepath),
                        columnaID=p["columna"],
                        condicion=p["operador"],
                        valor=p["valor"],
                        dataset=dataset_name,
                    )
                    if borrados:
                        st.success(f"Se eliminaron {borrados} registro/s correctamente.")
                        st.cache_data.clear()
                        st.session_state["elim_preview"] = {"modo": None, "registros": [], "params": {}}
                        st.rerun()
                    else:
                        st.warning("No se eliminó ningún registro (puede que ya no exista).")
                except Exception as e:
                    st.error(f"Error al eliminar: {e}")