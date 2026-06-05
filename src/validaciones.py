from datetime import datetime
import csv
import pycountry
from src.dataset_config import get_dataset_config, RAW_DATASETS
from src.lectura import count_records

LATITUD_NORTE = 13
LATITUD_SUR = -56.5
LONGITUD_ESTE = -34.5
LONGITUD_OESTE = -92

# Evaluar error de medicion de coordenada 
def evaluar_error(valor, parametro_neg, parametro_pos):
    """
    Retorna True si el valor es inválido para el rango dado.
    """

    #Ahora los campos vacios se consideran error, consultar a la hora de sanitizar
    if valor == '' or valor is None :
        return True
    
    try:
        coord = float(valor)
        return coord < parametro_neg or coord > parametro_pos
    except (ValueError, TypeError):
        return True

# Evaluar errores taxonomicos
def errores_taxonomicos(dataset, path):
    """
    Cuenta los registros que tienen algún campo taxonómico obligatorio vacío.

    Returns:
        int: Cantidad de registros con datos taxonómicos incompletos.
    """
    cant_errores = 0
    print("Buscando errores en los datos taxonomicos...")
 
    colum_dataset = get_dataset_config(dataset)
    
    with open(path, "r", encoding="utf-8") as file:
        csv_reader = csv.DictReader(file, delimiter=colum_dataset['delimitador'])
        for fila in csv_reader:
            for campo in colum_dataset["taxonomica"]:
                if campo not in fila:
                    continue
                if fila[campo] == "":
                    cant_errores += 1
                    break

    return cant_errores

# 3.A
def validar_coordenadas(dataset, path=None, lat=False, lon=False):
    """
    Ejercicio 3.A
    Detecta registros con coordenadas geográficas inválidas.

    Args:
        dataset (str): Nombre del dataset ('iadiza', 'inaturalist', 'xenocanto')
        path (str | Path): Ruta al archivo CSV
        delimitador (str): Separador de campos del archivo

    Returns:
        dict:
            - exist_error (bool): True si hay al menos un registro inválido
            - cant_inv (int): Cantidad de REGISTROS inválidos
            - list_inv (list[str]): IDs de los registros inválidos

    Raises:
        ValueError: Si el dataset no está en TRADUCTOR_DATASETS
        ValueError: Si el delimitador no es un string de un carácter
    """
    if path is None:
        path = RAW_DATASETS[dataset]

    colum_dataset = get_dataset_config(dataset)
    
    cant_inv = 0
    list_inv = []
    exist_error = False
    result = {}

    with open(path, "r", encoding="utf-8") as file:
        csv_reader = csv.DictReader(file, delimiter=colum_dataset['delimitador'])
        for fila in csv_reader:
            valor_lat = fila[colum_dataset["latitud"]]
            valor_lon = fila[colum_dataset["longitud"]]
            if not lat and not lon:
                lat_invalida = evaluar_error(valor_lat, -90, 90)
                lon_invalida = evaluar_error(valor_lon, -180, 180)
            if lat:
                lat_invalida = evaluar_error(valor_lat, -90, 90)
                lon_invalida = False
            elif lon:
                lon_invalida = evaluar_error(valor_lon, -180, 180)
                lat_invalida = False

            if lat_invalida or lon_invalida:
                cant_inv += 1
                exist_error = True
                list_inv.append(fila[colum_dataset["id"]])
    result ={
        'cantidad_invalidos' : cant_inv,
        'lista_invalidos' : list_inv,
        'existe_error' : exist_error
    }
    return result

#3.B
def constatar_coordenadas(dataset, path):
    """
    Detecta inconsistencias de coordenadas: una de lat/lon vacía y la otra no.

    Returns:
        dict: cantidad_inconsistencias, lista_ids y existe_error.
    """
    exist_error = False
    cant_inconsistentes = 0
    list_ids = []
    print("Evaluando inconsistencias en las coordenadas...")

    colum_dataset = get_dataset_config(dataset)

    with open(path, "r", encoding="utf-8") as file:
        csv_reader = csv.DictReader(file, delimiter=colum_dataset['delimitador'])
        for fila in csv_reader:
            lat = fila[colum_dataset["latitud"]]
            lon = fila[colum_dataset["longitud"]]
            if (lat == '') != (lon == ''):  # XOR: inconsistencia solo si UNA está vacía
                cant_inconsistentes +=1
                exist_error = True
                list_ids.append(fila[colum_dataset["id"]])
    result = {
        'cantidad_inconsistencias' : cant_inconsistentes,
        'lista_ids' : list_ids,
        'existe_error' : exist_error
    }
    return result

#3.C
def validar_fechas(dataset, path):
    """
    Valida los campos de fecha: detecta formatos no ISO 8601 y años > 2026.

    Returns:
        dict: anios_posteriores, fechas_invalidas y existe_error.
    """
    anio_post = 0
    fecha_inv = 0
    exist_error = False
    print("Evaluando fechas del dataset...")

    colum_dataset = get_dataset_config(dataset)

    with open(path, "r", encoding="utf-8") as file:
        csv_reader = csv.DictReader(file, delimiter=colum_dataset['delimitador'])

        for fila in csv_reader:
            for columna_fecha in colum_dataset["fecha"]:
                if columna_fecha not in fila:
                    continue
                valor = fila[columna_fecha]
                if not valor:
                    continue
                try:
                    # 'Z' (UTC) solo es soportado por fromisoformat desde Python 3.11
                    fecha = datetime.fromisoformat(valor.replace('Z', '+00:00'))
                    if fecha.year > 2026:
                        anio_post += 1
                        exist_error = True
                #Si la fecha no concuerda con el formate ISO significa que es una fecha invalida
                except (ValueError,TypeError):
                    fecha_inv += 1
                    exist_error = True
    result = {
        'anios_posteriores' : anio_post,
        'fechas_invalidas' : fecha_inv,
        'existe_error' : exist_error
    }
    return result

#3.D
def verificar_duplicados(dataset, path):
    """
    Detecta registros con identificador (ID) repetido.

    Returns:
        dict: cantidad_duplicados, id_duplicados y existe_error.
    """
    duplicados = []
    cant_dupli = 0
    exist_error = False
    set_id = set()

    print("Evaluando registros repetidos del dataset...")

    colum_dataset = get_dataset_config(dataset)

    with open(path, "r", encoding="utf-8") as file:
        csv_reader = csv.DictReader(file, delimiter=colum_dataset['delimitador'])

        for fila in csv_reader:
            if fila[colum_dataset["id"]] in set_id:
                duplicados.append(fila[colum_dataset["id"]])
                cant_dupli += 1
                exist_error = True
            else:
                set_id.add(fila[colum_dataset["id"]])
    result = {
        'cantidad_duplicados' : cant_dupli,
        'id_duplicados' : duplicados,
        'existe_error' : exist_error
    }
    return result

#3.E
def verificar_countryCode(dataset, path):
    """
    Valida el campo de país contra pycountry (alpha_2 o nombre, según dataset).

    Returns:
        dict: lista_ids de registros con país inválido y existe_error.
    """
    exist_error = False
    list_ids = []
    print("Evaluando errores en el campo 'countryCode' del dataset...")

    colum_dataset = get_dataset_config(dataset)

    with open(path, "r", encoding="utf-8") as file:
        csv_reader = csv.DictReader(file, delimiter=colum_dataset['delimitador'])

        for fila in csv_reader:
            valor = fila[colum_dataset["pais"]]
            if not valor:
                continue
            if colum_dataset['tipo_pais'] == 'alpha_2':
                pais = pycountry.countries.get(alpha_2=valor)
            else:
                pais = pycountry.countries.get(name=valor)
            if pais is None:
                print(f"El pais '{valor}' no es valido")
                exist_error = True
                list_ids.append(fila[colum_dataset["id"]])
    result = {
        'lista_ids' : list_ids,
        'existe_error' : exist_error
    }
    return result

#3.F
def verificar_incertidumbre(dataset, path):
    """
    Valida que coordinateUncertaintyInMeters sea numérico y esté entre 0 y 100.
    Si el dataset no declara esa columna, no reporta error.

    Returns:
        dict: dato_invalido, no_dato, lista_ids y existe_error.
    """
    fuera_rango = 0
    no_dato = 0
    exist_error = False
    list_ids = []
    print("Evaluando errores en el campo 'coordinateUncertaintyInMeters' del dataset...")

    colum_dataset = get_dataset_config(dataset)

    if not colum_dataset['coordenada_rango']:
        return {
            'dato_invalido': 0,
            'no_dato': 0,
            'lista_ids': [],
            'existe_error': False
        }

    with open(path, "r", encoding="utf-8") as file:
        csv_reader = csv.DictReader(file, delimiter=colum_dataset['delimitador'])

        for fila in csv_reader:
            valor = fila[colum_dataset["coordenada_rango"]]
            if not valor:
                continue
            try:
                rango = float(valor)
                if rango < 0 or rango > 100:
                    fuera_rango += 1
                    exist_error = True
                    list_ids.append(fila[colum_dataset["id"]])
            except ValueError:
                no_dato += 1
                exist_error = True
                list_ids.append(fila[colum_dataset["id"]])
    result = {
        'dato_invalido' : fuera_rango,
        'no_dato' : no_dato,
        'lista_ids' : list_ids,
        'existe_error' : exist_error
    }
    return result

#3.G
def resumen_calidad(dataset, path):
    """
    Agrega todas las validaciones de calidad del dataset, imprime un resumen por
    consola y retorna un diccionario con los conteos de cada tipo de error.
    """
    colum_dataset = get_dataset_config(dataset)

    cant_regist = count_records(path, delimiter=colum_dataset['delimitador'])
    result_coor = validar_coordenadas(dataset, path)
    result_consist = constatar_coordenadas(dataset, path)
    result_fechas = validar_fechas(dataset, path)
    result_dupli = verificar_duplicados(dataset, path)
    result_taxo = errores_taxonomicos(dataset, path)
    total_fechas = result_fechas['anios_posteriores'] + result_fechas['fechas_invalidas']
    resumen = {
            'registro' : cant_regist,
            'error_coordenadas' : result_coor['cantidad_invalidos'],
            'inconsistencias_coordenadas' : result_consist['cantidad_inconsistencias'],
            'error_fechas' : total_fechas,
            'duplicados' : result_dupli['cantidad_duplicados'],
            'error_taxonomico' : result_taxo
    }

    # TITULO
    print("\n" + "*" * 50)
    print(f"RESUMEN DE CALIDAD DEL DATASET {dataset}")
    print("*" * 50)
       # INFORMACION DE ERRORES
    print(f"Cantidad total de registros analizados: {cant_regist}")
    print("-" * 50)
    print(f"Cantidad de errores en las coordenadas 'latitud' y 'longitud': {resumen['error_coordenadas']}")
    print(f"Cantidad de inconsistencias en coordenadas (lat sin lon o viceversa): {resumen['inconsistencias_coordenadas']}")
    print(f"Cantidad de errores en las fechas: {total_fechas}")
    print(f"Cantidad de datos duplicados: {resumen['duplicados']}")
    print(f"Cantidad de registros con informacion taxonomica incompleta: {result_taxo}")

    
    return resumen

#3.H
def evaluar_cotas_america(dataset, path=None, lat=False, lon=False):
    """
    Verifica que las coordenadas caigan dentro de las cotas de América del Sur.

    Returns:
        dict: conteos de latitudes/longitudes inválidas, lista_ids y existe_error.
    """
    lat_inv = 0
    lon_inv = 0
    list_ids = []
    exist_error = False
    print("Evaluando cotas de coordenadas (America del sur) del dataset...")

    if path is None:
        path = RAW_DATASETS[dataset]


    colum_dataset = get_dataset_config(dataset)
    
    with open(path, "r", encoding="utf-8") as file:
        csv_reader = csv.DictReader(file, delimiter=colum_dataset['delimitador'])

        for fila in csv_reader:
            valor_lat = fila[colum_dataset["latitud"]]
            valor_lon = fila[colum_dataset["longitud"]]
            id_fila = fila[colum_dataset["id"]]
            lat_invalida = evaluar_error(valor_lat, LATITUD_SUR, LATITUD_NORTE) and not lon
            lon_invalida = evaluar_error(valor_lon, LONGITUD_OESTE, LONGITUD_ESTE) and not lat
            if lat_invalida:
                lat_inv += 1
                exist_error = True
            if lon_invalida:
                lon_inv += 1
                exist_error = True
            if lat_invalida or lon_invalida:
                if id_fila not in list_ids:
                    list_ids.append(id_fila)
    if lat:
        return {
            'latitudes_invalidas' : lat_inv,
            'lista_ids' : list_ids,
            'existe_error' : exist_error
        }
    elif lon:
        return {
            'longitudes_invalidas' : lon_inv,
            'lista_ids' : list_ids,
            'existe_error' : exist_error
        }
    else:
        return {
            'latitudes_invalidas' : lat_inv,
            'longitudes_invalidas' : lon_inv,
            'lista_ids' : list_ids,
            'existe_error' : exist_error
        }

#3.I 
def validar_longitud(dataset, path):
    """
    Combina la validación de cotas y de coordenadas para la longitud.

    Returns:
        dict: resultado_cotas y resultado_coordenadas.
    """
    result_cotas = evaluar_cotas_america(dataset, path, lon=True)
    result_coor = validar_coordenadas(dataset, path, lon=True)
    resultado_lon = {
        'resultado_cotas' : result_cotas,
        'resultado_coordenadas' : result_coor
    }
    return resultado_lon

def validar_latitud(dataset, path):
    """
    Combina la validación de cotas y de coordenadas para la latitud.

    Returns:
        dict: resultado_cotas y resultado_coordenadas.
    """
    result_cotas = evaluar_cotas_america(dataset, path, lat=True)
    result_coor = validar_coordenadas(dataset, path, lat=True)
    resultado_lat = {
        'resultado_cotas' : result_cotas,
        'resultado_coordenadas' : result_coor
    }
    return resultado_lat

# Bloque para probar manualmente las funciones de validación.
if __name__ == "__main__":
    dataset = input(
        "Ingrese qué dataset quiere verificar (iadiza - inaturalist - xenocanto): "
    ).strip()

    if dataset not in RAW_DATASETS:
        print(f"Dataset '{dataset}' no reconocido.")
    else:
        file_route = RAW_DATASETS[dataset]

        resultado_latitud = validar_latitud(dataset, file_route)
        if resultado_latitud['resultado_cotas']['existe_error']:
            print("Se detectaron errores de cotas en latitud.")
        if resultado_latitud['resultado_coordenadas']['existe_error']:
            print("Se detectaron errores de coordenadas en latitud.")

        resultado_longitud = validar_longitud(dataset, file_route)
        if resultado_longitud['resultado_cotas']['existe_error']:
            print("Se detectaron errores de cotas en longitud.")
        if resultado_longitud['resultado_coordenadas']['existe_error']:
            print("Se detectaron errores de coordenadas en longitud.")
