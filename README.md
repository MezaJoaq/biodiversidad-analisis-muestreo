<div align="center">
  <img src="icon.png" alt="Darwinite Logo" width="128"/>
</div>

# **Darwinite - Procesamiento de Datasets Darwin Core**

Este proyecto provee herramientas de Python para interactuar, validar, buscar, insertar y eliminar registros de datasets biológicos bajo el estándar Darwin Core (DwC). Está configurado específicamente para trabajar con los datasets de la **Colección Ornitológica del IADIZA-CCT**, **iNaturalist** y **Xeno-canto**.

## **Integrantes del Equipo**

- **Josías Emanuel Segovia**
- **Felipe Joaquín Borrazas**
- **Joaquín Meza**
- **Rocco Milito**
- **Valentino Perazzo**

---

## **Requisitos y Configuración Inicial**

El proyecto hace uso de bibliotecas estándar de Python, pero requiere dependencias externas para funciones específicas de validación geográfica, ejecución de libretas interactivas y la interfaz web.

### **1. Crear un Entorno Virtual**

Se recomienda utilizar un entorno virtual (`venv`) para aislar las dependencias del proyecto y evitar conflictos. Abrí la terminal en la raíz del proyecto (la carpeta `code/`) y ejecutá, según tu sistema operativo:

- **Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

- **Windows**

```bash
python -m venv .venv
.venv\Scripts\activate
```

### **2. Instalación de dependencias**

Con el entorno virtual activado, instalá las dependencias ejecutando el siguiente comando:

```bash
pip install -r requirements.txt
```

_Las bibliotecas requeridas actualmente son:_

- **`pycountry`**: Para validaciones robustas de los códigos de países (ISO 3166-1 alpha-2).
- **`jupyter`**: Para la ejecución interactiva de los Notebooks (`.ipynb`).
- **`streamlit`**: Para ejecutar la aplicación web y visualización de datos.
- **`pandas`**: Para el manejo y análisis de datos tabulares.
- **`matplotlib`**: Para la generación de gráficos estadísticos.
- **`pydeck`**: Para la visualización de mapas interactivos.
- **`altair`**: Para gráficos declarativos en la interfaz Streamlit.

---

## **Estructura del Proyecto**

```
code/
├── app.py                    # Punto de entrada de la aplicación Streamlit
├── generar_processed.py      # Script de sanitización de datasets crudos
├── requirements.txt          # Dependencias del proyecto
├── icon.png                  # Logo de la aplicación
│
├── src/                      # Código fuente y lógica principal
│   ├── dataset_config.py     # Configuración centralizada de datasets y constantes
│   ├── lectura.py            # Funciones de lectura y estadísticas de archivos CSV
│   ├── validaciones.py       # Validaciones de coordenadas, fechas, países y taxonomía
│   ├── insercion.py          # Creación, validación y escritura de nuevos registros
│   ├── busquedas.py          # Búsqueda y actualización de registros
│   ├── eliminaciones.py      # Eliminación y sanitización de registros
│   ├── log_operaciones.py    # Registro de operaciones en logs/operations.log
│   └── ui_state.py           # Estado compartido del sidebar (dataset activo, límite de filas)
│
├── pages/                    # Páginas de la aplicación Streamlit
│   ├── 01_Inicio.py          # Página de bienvenida y descripción del proyecto
│   ├── 02_Estado_del_sistema.py  # Historial de operaciones y métricas de logs
│   ├── 03_Busqueda.py        # Búsqueda y filtrado de registros
│   ├── 04_Visualizacion.py   # Gráficos y análisis visual de datos
│   ├── 05_Gestion_de_registros.py  # Inserción, edición y eliminación de registros
│   ├── 06_Exploracion_de_datasets.py  # Vista general comparativa de datasets
│   └── 07_Ficha_de_datos.py  # Mapa interactivo con fichas por punto
│
├── notebooks/                # Jupyter Notebooks de la Parte 1
├── raw_datasets/             # Archivos originales en formato crudo
│   ├── iadiza/               # Dataset IADIZA (occurrence.txt)
│   ├── inaturalist/          # Dataset iNaturalist (observations.csv, media.csv)
│   └── xeno_canto/           # Dataset Xeno-canto (Occurrence.txt, Multimedia.txt)
├── processed_datasets/       # Archivos sanitizados generados por generar_processed.py
├── logs/                     # Archivo de log de operaciones (operations.log)
└── documentation/            # Documentación de cada dataset
```

---

## **Instrucciones de Ejecución**

### **Parte 1 — Notebooks**

Las operaciones de la primera etapa están organizadas en Jupyter Notebooks dentro de `notebooks/`.

1. Abrí tu terminal en la carpeta principal del proyecto (`code/`).
2. Iniciá el servidor de Jupyter ejecutando:
   ```bash
   jupyter notebook
   ```
3. En tu navegador, navegá hasta la carpeta `notebooks/`.
4. Abrí el notebook que corresponda y ejecutá las celdas secuencialmente con `Shift + Enter`.

### **Parte 2 — Aplicación Streamlit**

#### 1. Generar los datasets procesados

Antes de iniciar la aplicación es necesario generar los archivos limpios en `processed_datasets/`. Este paso aplica las validaciones de la Parte 1 sobre los datasets crudos.

> **Nota:** `raw_datasets/` debe tener los datasets descargados antes de ejecutar este paso. El proceso puede tardar varios minutos dependiendo del tamaño del dataset (iNaturalist es el más pesado, con más de 1.2 millones de registros).

```bash
python generar_processed.py
```

El script procesará los tres datasets en orden y mostrará un resumen de registros analizados, eliminados y conservados por cada uno. Los archivos resultantes son:

- `processed_datasets/iadiza_insertado.txt`
- `processed_datasets/inaturalist_insertado.csv`
- `processed_datasets/xenocanto_insertado.txt`

Si un dataset crudo no se encuentra en `raw_datasets/`, el script lo informa y continúa con los demás.

#### 2. Iniciar la aplicación

Desde la carpeta raíz del proyecto, ejecutá:

```bash
streamlit run app.py
```

Streamlit va a abrir una ventana del navegador donde podés navegar por los distintos módulos de la plataforma.

---

## **Páginas de la Aplicación**

| Página | Descripción |
|--------|-------------|
| **Inicio** | Página de bienvenida, descripción del proyecto y del estándar Darwin Core. |
| **Estado del sistema** | Historial de operaciones (INSERT, UPDATE, DELETE) con filtros por dataset, tipo y rango de fechas. |
| **Búsqueda** | Búsqueda por texto libre, filtros combinados (especie, país, provincia, observador, rango de fechas), paginación y exportación a CSV. |
| **Visualización** | Gráficos estadísticos sobre los datos de biodiversidad. |
| **Gestión de registros** | Inserción de nuevos registros (con validación completa), búsqueda y edición por ID, y eliminación por identificador, lista de valores o condición. |
| **Exploración de datasets** | Vista general y comparativa de todos los datasets disponibles. |

### **Sidebar**

El sidebar (menú lateral) está presente en todas las páginas e incluye:

- **Selector de dataset**: Permite alternar entre iadiza, inaturalist y xenocanto. La elección se persiste entre páginas.
- **Máx. filas a cargar**: Control numérico para limitar la cantidad de registros cargados en memoria (útil para iNaturalist que tiene 650k+ filas tras la sanitización). Valor por defecto: 10.000. Poner 0 para cargar todo.
- **Cantidad de filas**: Muestra cuántas filas tiene el dataset actualmente cargado.
- **Fecha de selección**: Muestra la fecha y hora en que se seleccionó el dataset activo.

---

## **Configuración**

El archivo `src/dataset_config.py` centraliza toda la configuración:

- **`MAX_FILAS`**: Cantidad máxima de filas a cargar por dataset (default: `10000`). Cambiar a `None` para cargar todo el dataset.
- **`TRADUCTOR_DATASETS`**: Diccionario con la configuración de cada dataset (delimitador, nombres de columnas, rutas de multimedia, etc.).
- **`RAW_DATASETS`**: Rutas a los archivos crudos originales.
- **`DATASET_PROCESSED_FILES`**: Nombres de los archivos procesados de salida.

---

## **Licencia**

Este proyecto está licenciado bajo la **Licencia MIT**. Podés ver los detalles en el archivo [LICENSE](LICENSE).
