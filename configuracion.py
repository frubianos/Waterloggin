"""# Configuración central del análisis de encharcamientos H3.

Modificar solo este archivo para actualizar las rutas, ponderaciones,
resoluciones o la versión de los productos generados.
"""

# Configuración original de la V9
RUTA_GDB = "C:/Users/frubiano/Documents/ArcGIS/Projects/MyProject/MyProject.gdb"
NOMBRE_CAPA = "MergeTotal2026"
COL_FECHA = "CREATION_DATE_LTC"
COL_LOCALIDAD = "LOCALITIE_DESC"
COL_VIA = "FCLAS2"

# Modifica la carpeta según el equipo. No se crea al importar este módulo.
OUTPUT_DIR = r"C:/Rutinas/PEST/DITG/Encharcamientos/2. Seasonal_x_4/Modular"

# Nombre de salida diferente para no sobrescribir los productos originales V9.
VERSION_SALIDA = "V9_MODULAR"

RESOLUCIONES = [7, 8, 9, 10]
RES_ESTACIONAL = 10

# Ponderaciones para la exposición potencial de la movilidad según FCLAS2.
PESOS_VIAS = {
    "PRINCIPAL": 10,
    "SECUNDARIA": 4,
    "LOCAL": 2,
    "TRANS PUBLICO": 8,
    "CICLORUTA": 1,
    "PEATONAL": 1,
    "RURAL": 1,
    "DESCONOCIDO": 1,
}

MESES_NOMBRES = {
    1: "Ene", 2: "Feb", 3: "Mar", 4: "Abr", 5: "May", 6: "Jun",
    7: "Jul", 8: "Ago", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dic"
}

# Estaciones climatológicas y columnas del CSV
RUTA_CSV_ESTACIONES = r"C:\Rutinas\PEST\F.Rutinas\CPTIDEAM\estaciones_valores_raster.csv"
CAMPO_ESTACION = "CODIGO"
CAMPO_NOMBRE_ESTACION = "NOMBRE DE"
