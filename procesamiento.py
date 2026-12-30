"""1. Lectura, validación y normalización del inventario de eventos."""
import geopandas as gpd
import pandas as pd

from configuracion import RUTA_GDB, NOMBRE_CAPA, COL_FECHA, COL_VIA, COL_LOCALIDAD, PESOS_VIAS

# 1. Procesamiento de datos con la ponderación vial
def cargar_datos():

    print("\n[1] Cargando datos y procesando jerarquía vial...")

    gdf = gpd.read_file(RUTA_GDB, layer=NOMBRE_CAPA)

    # Validar los campos requeridos antes de iniciar el procesamiento.
    campos_requeridos = [COL_FECHA, COL_VIA, COL_LOCALIDAD]
    faltantes = [campo for campo in campos_requeridos if campo not in gdf.columns]
    if faltantes:
        raise ValueError(
            f"No se encontraron los campos {faltantes} en la capa '{NOMBRE_CAPA}'. "
            f"Campos disponibles: {list(gdf.columns)}"
        )
    if gdf.crs is None:
        raise ValueError("La capa de entrada no tiene un sistema de referencia definido.")

    gdf[COL_FECHA] = pd.to_datetime(gdf[COL_FECHA], errors="coerce")

    gdf.dropna(subset=[COL_FECHA, 'geometry'], inplace=True)
    gdf = gdf[~gdf.geometry.is_empty].copy()
    if gdf.empty:
        raise ValueError("No quedaron eventos con fecha y geometría válidas.")
    if not gdf.geometry.geom_type.eq("Point").all():
        raise ValueError("La capa debe contener puntos para asignarlos a celdas H3.")

    gdf = gdf.to_crs("EPSG:4326")



    # Estandarizar nombres de vías
    # Unificar mayúsculas, tildes y espacios; las categorías vacías son DESCONOCIDO.
    gdf[COL_VIA] = (
        gdf[COL_VIA].astype("string")
        .str.normalize("NFKD").str.encode("ascii", errors="ignore").str.decode("ascii")
        .str.upper().str.strip().str.replace(r"\s+", " ", regex=True)
        .replace({"": "DESCONOCIDO", "NAN": "DESCONOCIDO", "NONE": "DESCONOCIDO"})
        .fillna("DESCONOCIDO")
    )

    # No perder eventos si aparece una categoría diferente a las ocho esperadas.
    # Se informa y se clasifica como DESCONOCIDO, con el peso definido de 1.
    fuera_catalogo = sorted(set(gdf[COL_VIA]) - set(PESOS_VIAS))
    if fuera_catalogo:
        print(f"    ⚠ Categorías FCLAS2 no reconocidas: {fuera_catalogo}")
        print("      Se reclasificarán como DESCONOCIDO (peso 1).")
        gdf.loc[~gdf[COL_VIA].isin(PESOS_VIAS), COL_VIA] = "DESCONOCIDO"

    print("    → Eventos por categoría FCLAS2:")
    print(gdf[COL_VIA].value_counts().reindex(PESOS_VIAS, fill_value=0).to_string())

    gdf['MES'] = gdf[COL_FECHA].dt.month

    gdf['AÑO'] = gdf[COL_FECHA].dt.year

    return gdf
