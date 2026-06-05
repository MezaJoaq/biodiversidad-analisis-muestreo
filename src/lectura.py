import csv
from pathlib import Path
import pandas as pd
import streamlit as st
from src.dataset_config import get_dataset_filepath, get_dataset_config, MAX_FILAS


@st.cache_data
def load_dataframe(dataset_name, filepath=None, encoding='utf-8', max_filas=MAX_FILAS):
    """
    Ejercicio 1.A (Parte II)
    Carga un dataset completo en memoria como DataFrame de pandas.

    Si no se pasa filepath, usa el archivo de processed_datasets/ de la etapa 1.
    Respeta delimitador y encoding del traductor.
    max_filas controla cuántas filas se cargan (None = todas).
    """

    config = get_dataset_config(dataset_name)

    if filepath is None:
        filepath = get_dataset_filepath(dataset_name)

    delimiter = config['delimitador']
    dataset_encoding = config.get('encoding', encoding)

    return pd.read_csv(filepath, sep=delimiter, encoding=dataset_encoding, nrows=max_filas, low_memory=False)


def print_first_rows(filepath, n=10, encoding='utf-8', delimiter='\t'):
    """
    Ejercicio 2.A
    Imprime las primeras n filas del dataset.
    """
    with open(filepath, encoding=encoding) as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        for i, row in enumerate(reader):
            if i >= n:
                break
            print(f"--- Registro {i + 1} ---")
            for clave, valor in row.items():
                print(f"  {clave}: {valor}")

def get_columns(filepath, encoding='utf-8', delimiter='\t'):
    """
    Ejercicio 2.B
    Retorna la lista de columnas del dataset.
    """
    with open(filepath, encoding=encoding) as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        return reader.fieldnames
    
def get_column_indices(filepath, encoding='utf-8', delimiter='\t'):
    """
    Ejercicio 2.C
    Retorna un diccionario {nombre_columna: índice} de cada columna.
    """
    with open(filepath, encoding=encoding) as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        if not reader.fieldnames:
            return {}
        return {nombre: indice for indice, nombre in enumerate(reader.fieldnames)}    
    
def count_records(filepath, encoding='utf-8', delimiter='\t'):
    """
    Ejercicio 2.D
    Retorna la cantidad total de registros del dataset.
    """
    count = 0
    with open(filepath, encoding=encoding) as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        for row in reader:
            count += 1
    return count    

def get_columns_with_nulls(filepath, encoding='utf-8', delimiter='\t'):
    """
    Ejercicio 2.E
    Retorna una lista con las columnas que tienen al menos un valor vacío.
    """
    with open(filepath, encoding=encoding) as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        if not reader.fieldnames:
            return []
        tiene_nulo = {col: False for col in reader.fieldnames}
        for row in reader:
            for col in reader.fieldnames:
                if not row.get(col):
                    tiene_nulo[col] = True
    return [col for col, tiene in tiene_nulo.items() if tiene]


def get_null_percentage(filepath, encoding='utf-8', delimiter='\t'):
    """
    Ejercicio 2.F
    Retorna un diccionario {columna: porcentaje_de_nulos} para cada columna.
    """
    with open(filepath, encoding=encoding) as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        if not reader.fieldnames:
            return {}
        nulos = {col: 0 for col in reader.fieldnames}
        total = 0
        for row in reader:
            total += 1
            for col in reader.fieldnames:
                if not row.get(col):
                    nulos[col] += 1
    if total == 0:
        return {col: 0.0 for col in nulos}
    return {col: round((nulos[col] / total) * 100, 2) for col in nulos}

def get_distinct_count(filepath, column, encoding='utf-8', delimiter='\t'):
    """
    Ejercicio 2.G
    Retorna la cantidad de valores distintos en una columna.
    Si la columna no existe informa el error.
    """
    with open(filepath, encoding=encoding) as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        if not reader.fieldnames or column not in reader.fieldnames:
            print(f"La columna '{column}' no existe en el dataset.")
            return None
        valores = set()
        for row in reader:
            valor = row.get(column)
            if valor:
                valores.add(valor)
    return len(valores)

def get_value_frequency(filepath, column, encoding='utf-8', delimiter='\t'):
    """
    Ejercicio 2.H
    Retorna un diccionario {valor: frecuencia} para cada valor de una columna.
    Si la columna no existe informa el error.
    """
    with open(filepath, encoding=encoding) as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        if not reader.fieldnames or column not in reader.fieldnames:
            print(f"La columna '{column}' no existe en el dataset.")
            return None
        frecuencia = {}
        for row in reader:
            valor = row.get(column)
            if valor:
                frecuencia[valor] = frecuencia.get(valor, 0) + 1
    return frecuencia


def get_column_stats(filepath, column, col_type, encoding='utf-8', delimiter='\t'):
    """
    Ejercicio 2.I
    Retorna estadísticas de una columna según su tipo:
    - numeric: mínimo, máximo y promedio
    - coordinate: mínimo y máximo
    - text: longitud del texto más corto y más largo
    Si la columna no existe informa el error.
    """
    with open(filepath, encoding=encoding) as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        if not reader.fieldnames or column not in reader.fieldnames:
            print(f"La columna '{column}' no existe en el dataset.")
            return None

        valores = []
        for row in reader:
            valor = row.get(column)
            if valor:
                valores.append(valor)

    if not valores:
        print(f"La columna '{column}' está completamente vacía.")
        return None

    if col_type in ('numeric', 'coordinate'):
        numeros = []
        for v in valores:
            try:
                numeros.append(float(v))
            except (ValueError, TypeError):
                continue
        if not numeros:
            print(f"La columna '{column}' no contiene valores numéricos válidos.")
            return None
        if col_type == 'numeric':
            return {
                'min': min(numeros),
                'max': max(numeros),
                'promedio': round(sum(numeros) / len(numeros), 2)
            }
        return {
            'min': min(numeros),
            'max': max(numeros)
        }

    elif col_type == 'text':
        longitudes = [len(v) for v in valores]
        return {
            'texto_mas_corto': min(longitudes),
            'texto_mas_largo': max(longitudes)
        }

    else:
        print(f"Tipo '{col_type}' no válido. Usá 'numeric', 'coordinate' o 'text'.")
        return None


def get_empty_columns(filepath, encoding='utf-8', delimiter='\t'):
    """
    Ejercicio 2.J
    Retorna una lista con las columnas completamente vacías.
    """
    with open(filepath, encoding=encoding) as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        if not reader.fieldnames:
            return []
        tiene_dato = {col: False for col in reader.fieldnames}
        for row in reader:
            for col in reader.fieldnames:
                if row.get(col):
                    tiene_dato[col] = True
    return [col for col, tiene in tiene_dato.items() if not tiene]