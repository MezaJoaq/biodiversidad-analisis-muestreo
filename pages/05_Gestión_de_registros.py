import streamlit as st
import csv
import os
import random
from src.ui_state import get_current_dataset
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